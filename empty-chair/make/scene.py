"""Builds a shot in Blender and renders its key views.

    python scene.py SHOT OUT_DIR [draft]

Each key view is saved as arrays: light split into groups (so lamps can flicker later), depth, and which
object each pixel belongs to. warp.c and film.py turn the key views into every frame of the shot.
"""
import ctypes
import glob
import os
import sys
import time

import numpy as np
import OpenEXR

import kit
from kit import *
from camera import matrix
from shots import BUILD
from timeline import SHOTS

W, H = 2112, 1188


class Denoiser:
    """Intel Open Image Denoise, using the copy that ships inside bpy."""

    def __init__(self):
        found = [p for d in sys.path for p in glob.glob(os.path.join(d, 'bpy', 'lib', 'libOpenImageDenoise.so.2'))]
        if not found:
            sys.exit('libOpenImageDenoise.so.2 was not found inside bpy')
        lib = found[0]
        self.o = o = ctypes.CDLL(lib)
        for n in ('oidnNewDevice', 'oidnNewFilter', 'oidnNewBuffer', 'oidnGetBufferData'):
            getattr(o, n).restype = ctypes.c_void_p
        o.oidnNewDevice.argtypes = [ctypes.c_int]
        self.dev = ctypes.c_void_p(o.oidnNewDevice(1))
        o.oidnCommitDevice(self.dev)

    def __call__(self, color, albedo, normal):
        o, (h, w) = self.o, color.shape[:2]
        out = np.zeros((h, w, 3), np.float32)
        f = ctypes.c_void_p(o.oidnNewFilter(self.dev, b'RT'))
        keep = []
        for name, a in ((b'color', color), (b'albedo', albedo), (b'normal', normal), (b'output', out)):
            a = a if name == b'output' else np.ascontiguousarray(a, np.float32)
            keep.append(a)
            o.oidnSetSharedFilterImage(f, name, a.ctypes.data_as(ctypes.c_void_p), 3, ctypes.c_size_t(w), ctypes.c_size_t(h),
                                       ctypes.c_size_t(0), ctypes.c_size_t(12), ctypes.c_size_t(w * 12))
        o.oidnSetFilterBool(f, b'hdr', ctypes.c_bool(True))
        o.oidnCommitFilter(f)
        o.oidnExecuteFilter(f)
        msg = ctypes.c_char_p()
        if o.oidnGetDeviceError(self.dev, ctypes.byref(msg)):
            raise RuntimeError(msg.value)
        o.oidnReleaseFilter(f)
        return out


def setup(shot, w, h, spp, thr):
    s = kit.reset(w, h, spp, thr, 4)
    s.cycles.use_denoising = False
    vl = s.view_layers[0]
    vl.use_pass_z = vl.use_pass_object_index = True
    vl.cycles.denoising_store_passes = True
    BUILD[shot]()
    for g in SHOTS[shot]['groups']:
        vl.lightgroups.add(name=g)
    st = s.render.image_settings
    try:
        st.media_type = 'MULTI_LAYER_IMAGE'
    except AttributeError:
        pass
    st.file_format, st.color_depth, st.exr_codec = 'OPEN_EXR_MULTILAYER', '32', 'ZIP'
    return s


def read(path):
    with OpenEXR.File(path, separate_channels=True) as f:
        return {k.removeprefix('ViewLayer.'): c.pixels for part in f.parts for k, c in part.channels.items()}


def stack(ch, name, parts):
    return np.stack([ch[f'{name}.{p}'] for p in parts], -1).astype(np.float32)


if __name__ == '__main__':
    shot, out = sys.argv[1:3]
    draft = 'draft' in sys.argv
    spec = SHOTS[shot]
    w, h = (800, 450) if draft else (W, H)
    s = setup(shot, w, h, 20 if draft else 36, .08 if draft else .05)
    cam = kit.camera((0, 0, 0), (0, 1, 0), spec['lens'])
    os.makedirs(out, exist_ok=True)
    denoise = Denoiser()
    keys = [0, 1] if draft else list(range(spec['keys']))
    for k in keys:
        dst = os.path.join(out, f'{shot}-{k}.npz')
        if os.path.exists(dst) and not draft:
            continue
        cam.matrix_world = Matrix(matrix(spec, k / (len(keys) - 1)))
        tmp = os.path.join(out, f'{shot}-{k}-raw.exr')
        s.render.filepath = tmp
        t = time.time()
        bpy.ops.render.render(write_still=True)
        ch = read(tmp)
        alb, nor = stack(ch, 'Denoising Albedo', 'RGB'), stack(ch, 'Denoising Normal', 'XYZ')
        layers = {'c_' + g: denoise(stack(ch, 'Combined_' + g, 'RGB'), alb, nor).astype(np.float16) for g in spec['groups']}
        z = next(ch[n] for n in ('Depth.V', 'Depth.Z', 'Depth.R') if n in ch).astype(np.float32)
        idx = next(ch[n] for n in ch if n.lower().replace(' ', '').startswith(('indexob', 'objectindex'))).astype(np.uint8)
        np.savez(dst[:-4] + '.part.npz', z=z, idx=idx, m=matrix(spec, k / (len(keys) - 1)), lens=spec['lens'], **layers)
        os.replace(dst[:-4] + '.part.npz', dst)
        os.remove(tmp)
        print(f'KEY {shot} {k} {time.time() - t:.0f}s', flush=True)
