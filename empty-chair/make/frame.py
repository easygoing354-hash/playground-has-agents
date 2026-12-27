"""Makes any single frame of the film from the key views. film.py sets KEYS and LIB, then calls frame()."""
import ctypes
import functools
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from camera import matrix
from timeline import CAPTIONS, FPS, SHOTS

cv2.setNumThreads(1)
W, H, SS = 1920, 1080, 2
KEYS, LIB = '', ''
FAR = 3000.0
fp = np.ctypeslib.ndpointer(np.float32, flags='C')


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@functools.cache
def lib(name):
    so = ctypes.CDLL(os.path.join(LIB, name + '.so'))
    if name == 'warp':
        so.warp.argtypes = [fp, fp, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, fp, ctypes.c_float, ctypes.c_float, fp, fp, ctypes.c_int, ctypes.c_int, ctypes.c_float]
        so.defringe.argtypes = [fp, fp, ctypes.c_int, ctypes.c_int, ctypes.c_float, fp]
    else:
        so.splat.argtypes = [fp, ctypes.c_int, fp, fp, ctypes.c_int, ctypes.c_int]
    return so


FLIP = np.diag([1.0, -1, -1, 1])  # Blender cameras look along -Z with Y up; pictures have Y down
TOL = .012


@functools.lru_cache(maxsize=4)
def key(shot, k):
    d = np.load(os.path.join(KEYS, f'{shot}-{k}.npz'))
    if not np.allclose(d['m'], matrix(SHOTS[shot], k / (SHOTS[shot]['keys'] - 1)), atol=1e-6):
        raise ValueError(f'{shot}-{k}.npz was rendered for another camera path. Render it again.')
    z = np.minimum(d['z'], FAR).astype(np.float32)
    iz = np.ascontiguousarray(1 / z)
    h, w = z.shape
    groups = {}
    for n in d.files:
        if n.startswith('c_'):
            c = np.ascontiguousarray(np.nan_to_num(d[n].astype(np.float32), posinf=60).clip(0, 60))
            out = np.empty_like(c)
            lib('warp').defringe(c, iz, w, h, TOL, out)
            groups[n[2:]] = out
    return dict(groups=groups, iz=iz, z=z, idx=d['idx'], m=d['m'] @ FLIP, f=float(d['lens']) / 36 * w, w=w, h=h)


# ---------- fractal noise that tiles, used for smoke, mist and flicker ----------
@functools.cache
def noise_tile(seed, n=512, octaves=6, rough=.55):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    for o in range(octaves):
        c = 4 * 2 ** o
        g = rng.random((c, c)).astype(np.float32)
        g = np.pad(g, 2, mode='wrap')
        s = n // c
        big = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        out += rough ** o * big[2 * s:2 * s + n, 2 * s:2 * s + n]
    out -= out.min()
    return out / out.max()


def sample(tile, x, y):
    n = tile.shape[0]
    return cv2.remap(tile, (x * n % n).astype(np.float32), (y * n % n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def wobble(t, seed, speed=1.0):
    """Smooth random value around 0, between about -1 and 1."""
    s = seed * 12.9898
    return (math.sin(t * speed * 7.1 + s) * .5 + math.sin(t * speed * 12.7 + s * 2.3) * .3 + math.sin(t * speed * 23.3 + s * 4.1) * .2)


def rgb(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v], np.float32)


# ---------- the picture seen from the moving camera ----------
def view(shot, u, t, gains, sway=None):
    spec = SHOTS[shot]
    m = matrix(SHOTS[shot], u, t) @ FLIP
    x = min(max(u, 0), 1) * (spec['keys'] - 1)
    a = min(int(x), spec['keys'] - 2)
    frac = x - a
    TW, TH = W * SS, H * SS
    got = []
    for k, weight in ((a, 1 - frac), (a + 1, frac)):
        if weight < 1e-3:
            continue
        K = key(shot, k)
        c = sum(K['groups'][g] * np.float32(gains.get(g, 1)) for g in K['groups'])
        c = np.ascontiguousarray(c / (1 + c))  # squeeze highlights so that edges stay smooth
        rel = (np.linalg.inv(m) @ K['m'])[:3].astype(np.float32)
        off = None
        if sway is not None:
            o = sway(K, t)
            if o is not None:
                off = np.ascontiguousarray(o @ np.linalg.inv(m)[:3, :3].T.astype(np.float32), np.float32)
        out, zb = np.empty((TH, TW, 3), np.float32), np.empty((TH, TW), np.float32)
        lib('warp').warp(c, K['iz'], off.ctypes.data if off is not None else None, K['w'], K['h'], np.ascontiguousarray(rel), K['f'], spec['lens'] / 36 * TW, out, zb, TW, TH, TOL)
        got.append((out, zb, weight))
    if len(got) == 1:
        c, iz, _ = got[0]
    else:
        (c0, z0, w0), (c1, z1, w1) = got
        near = z0 > z1 * 1.03
        far = z1 > z0 * 1.03
        w = np.where(near, 0, np.where(far, 1, w1)).astype(np.float32)
        w = np.where(z0 <= 0, 1, np.where(z1 <= 0, 0, w)).astype(np.float32)
        c = c0 + (c1 - c0) * w[..., None]
        iz = np.maximum(z0, z1)
    hole = iz <= 0
    if hole.any():
        c, iz = fill(c, iz, hole)
    c = soften(c, iz)
    c = cv2.resize(c, (W, H), interpolation=cv2.INTER_AREA)
    c = c / np.maximum(1 - c, 1e-3)
    return c, np.ascontiguousarray(cv2.resize(iz, (W, H), interpolation=cv2.INTER_AREA)), m, spec['lens'] / 36 * W


def soften(c, iz):
    """Outlines come from whole pixels of a key view, so they are stepped. Blend just those pixels."""
    step = np.zeros(iz.shape, np.uint8)
    for ax in (0, 1):
        a, b = (iz[1:], iz[:-1]) if ax == 0 else (iz[:, 1:], iz[:, :-1])
        cut = (np.abs(a - b) > .03 * np.maximum(a, b)).astype(np.uint8)
        if ax == 0:
            step[1:] |= cut
        else:
            step[:, 1:] |= cut
    k = cv2.GaussianBlur(cv2.dilate(step, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1)[..., None]
    return c + (cv2.GaussianBlur(c, (0, 0), 1.5) - c) * k


def fill(c, iz, hole):
    """Any spot that no key view saw takes the colours around it."""
    good = (~hole).astype(np.float32)
    levels = [(c * good[..., None], iz * good, good)]
    while min(levels[-1][2].shape) > 8:
        levels.append(tuple(cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for x in levels[-1]))
    C, Z, G = levels[-1]
    C, Z = C / np.maximum(G, 1e-4)[..., None], Z / np.maximum(G, 1e-4)
    for cc, zz, gg in levels[-2::-1]:
        size = gg.shape[::-1]
        C, Z = cv2.resize(C, size), cv2.resize(Z, size)
        k = np.clip(gg * 1.2, 0, 1)
        C = np.where(gg[..., None] > 0, cc / np.maximum(gg, 1e-4)[..., None], 0) * k[..., None] + C * (1 - k[..., None])
        Z = np.where(gg > 0, zz / np.maximum(gg, 1e-4), 0) * k + Z * (1 - k)
    return C, np.maximum(Z, 1 / FAR)


class Scene:
    """One frame while it is being finished."""

    def __init__(self, img, iz, m, f, t):
        self.img, self.iz, self.m, self.f, self.t = img, iz, m, f, t
        self.depth = 1 / np.maximum(iz, 1 / FAR)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        self.dx, self.dy = (x - (W - 1) / 2) / f, (y - (H - 1) / 2) / f
        self.x, self.y = x, y

    def world(self):
        R, o = self.m[:3, :3].astype(np.float32), self.m[:3, 3]
        d = np.minimum(self.depth, 400)
        cx, cy = self.dx * d, self.dy * d
        return [R[i, 0] * cx + R[i, 1] * cy + R[i, 2] * d + np.float32(o[i]) for i in range(3)]

    def project(self, P):
        q = (np.asarray(P) - self.m[:3, 3]) @ self.m[:3, :3]
        z = q[..., 2]
        s = np.where(z > .05, z, np.nan)
        return q[..., 0] / s * self.f + (W - 1) / 2, q[..., 1] / s * self.f + (H - 1) / 2, s

    def fog(self, color, density, start=0, noise=.5, scale=.06, wind=(.02, .006), ceiling=None, top=1.0, sky=1.0):
        d = np.minimum(self.depth, 400) - start
        k = np.maximum(d, 0) * density
        X = self.world()
        if noise:
            n = sample(noise_tile(3), (X[0] + X[1] * .6) * scale + self.t * wind[0], X[2] * scale * 2.4 + self.t * wind[1]) * 2
            k = k * (1 - noise + noise * n)
        if ceiling is not None:
            k = k * np.exp(-np.maximum(X[2] - ceiling, 0) / top)
        a = 1 - np.exp(-k)
        a = np.where(self.depth > 390, a * sky, a)
        self.img = self.img + (color - self.img) * a[..., None]

    def specks(self, P0, P1, size, color, alpha=0.0, blur=0.0, focus=5.0, maxr=26):
        """P0, P1: positions at shutter open and close."""
        x0, y0, z0 = self.project(P0)
        x1, y1, z1 = self.project(P1)
        r0 = size * self.f / z0
        r = np.sqrt(r0 ** 2 + (blur * np.abs(1 / z0 - 1 / focus) * self.f) ** 2 + .3)
        ok = np.isfinite(x0 + x1 + y0 + y1) & (r < maxr) & (x0 > -60) & (x0 < W + 60) & (y0 > -60) & (y0 < H + 60)
        k = np.minimum((r0 ** 2 + .15) / r ** 2, 1)[:, None]
        length = np.hypot(x1 - x0, y1 - y0)[:, None]
        k = k / (1 + length / (2 * r[:, None]) * .6)
        color = np.broadcast_to(color, (len(P0), 3)) * k
        a = np.broadcast_to(np.asarray(alpha, np.float32).reshape(-1, 1), (len(P0), 1)) * k
        p = np.concatenate([np.stack([x0, y0, x1, y1, r, 1 / z0], 1), color, a], 1)[ok].astype(np.float32)
        self.img = np.ascontiguousarray(self.img, np.float32)
        if len(p):
            lib('splat').splat(np.ascontiguousarray(p), len(p), self.img, self.iz.astype(np.float32), W, H)

    def puffs(self, items, seed=11, soft=.6):
        """Billows of smoke or steam. items: (position, radius, colour, opacity, turn, which)."""
        order = sorted(items, key=lambda i: -((np.asarray(i[0]) - self.m[:3, 3]) @ self.m[:3, 2]))
        for pos, rad, color, op, turn, which in order:
            x, y, z = self.project(np.asarray(pos)[None])
            if not np.isfinite(x[0]) or op < .004:
                continue
            x, y, z = float(x[0]), float(y[0]), float(z[0])
            r = rad * self.f / z
            if r < 1 or x + r < 0 or y + r < 0 or x - r > W or y - r > H or r > 4000:
                continue
            tex = puff(seed + which % 8)
            n = tex.shape[0]
            x0, x1, y0, y1 = max(int(x - r), 0), min(int(x + r) + 1, W), max(int(y - r), 0), min(int(y + r) + 1, H)
            if x1 <= x0 or y1 <= y0:
                continue
            c, s = math.cos(turn) * n / (2 * r), math.sin(turn) * n / (2 * r)
            M = np.array([[c, s, n / 2 + c * (x0 - x) + s * (y0 - y)], [-s, c, n / 2 - s * (x0 - x) + c * (y0 - y)]], np.float32)
            a = cv2.warpAffine(tex, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            d = self.depth[y0:y1, x0:x1]
            a = a * op * np.clip((d - z) / (rad * soft) + .5, 0, 1) * min(1, max(0, (z - .25) / .8))
            lit = 1 + .35 * (a / max(op, .01) - .4)
            self.img[y0:y1, x0:x1] += (color * lit[..., None] - self.img[y0:y1, x0:x1]) * a[..., None]

    def beam(self, base, direction, width, color, strength):
        """A searchlight: how closely each line of sight passes the beam."""
        k = 4
        dx, dy = self.dx[::k, ::k], self.dy[::k, ::k]
        o = self.m[:3, 3]
        v = np.stack([dx, dy, np.ones_like(dx)], -1)
        v = v / np.linalg.norm(v, axis=-1, keepdims=True) @ self.m[:3, :3].T.astype(np.float32)
        d = np.asarray(direction, float) / np.linalg.norm(direction)
        w0 = o - np.asarray(base, float)
        b = v @ d
        den = np.maximum(1 - b * b, 1e-5)
        dv, dd = v @ w0, w0 @ d
        s = (dd - b * dv) / den      # along the beam
        q = (b * dd - dv) / den      # along the line of sight
        gap = np.linalg.norm(w0 + v * q[..., None] - d * s[..., None], axis=-1)
        r = width * (1 + np.maximum(s, 0) * .012)
        a = np.exp(-(gap / r) ** 2) * (s > 0) * (q > 0) * np.exp(-np.maximum(s, 0) / 170) * smooth(0, 14, s) / np.sqrt(den) * (width / r)
        a = cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        q = cv2.resize(q.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        n = .55 + .9 * sample(noise_tile(5), self.x / 1500 + self.t * .012, self.y / 900 - self.t * .006)
        self.img = self.img + (a * n * np.clip((self.depth - q) / 12 + .5, 0, 1) * strength)[..., None] * color

    def rays(self, mask, sun, color, strength, reach=.75):
        """Shafts of light: bright parts smeared away from the sun."""
        k = 4
        s = cv2.resize(mask.astype(np.float32), (W // k, H // k), interpolation=cv2.INTER_AREA)
        cx, cy = sun[0] / k, sun[1] / k
        q = 1 - reach / 2
        for _ in range(6):
            M = np.float32([[q, 0, cx * (1 - q)], [0, q, cy * (1 - q)]])
            s = .5 * (s + cv2.warpAffine(s, M, s.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE))
            q = math.sqrt(q)
        n = .6 + .8 * sample(noise_tile(7), self.x / 1400 + self.t * .01, self.y / 1100 + self.t * .008)
        self.img = self.img + (cv2.resize(cv2.GaussianBlur(s, (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC).clip(0) * n * strength)[..., None] * color

    def focus(self, dist, aperture, limit=16):
        coc = aperture * (1 / dist - self.iz) * self.f  # pixels; positive behind the focus
        c = np.clip(np.abs(coc), 0, limit)
        img = self.img / (1 + self.img * .25)
        out = img
        for s in (2.0, 4.0, 8.0, limit):
            if c.max() < s / 2:
                break
            q = 1 if s < 4 else 2 if s < 8 else 4
            m = smooth(s * .25, s * .6, c).astype(np.float32)
            a, mm = cv2.resize(img * m[..., None], None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA), cv2.resize(m, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA)
            a, mm = cv2.GaussianBlur(a, (0, 0), s * .55 / q), cv2.GaussianBlur(mm, (0, 0), s * .55 / q)
            a, mm = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR), cv2.resize(mm, (W, H), interpolation=cv2.INTER_LINEAR)
            blurred = a / np.maximum(mm, 1e-3)[..., None]
            near = cv2.GaussianBlur(np.where(coc < 0, m, 0).astype(np.float32), (0, 0), s * .5)
            k = np.maximum(smooth(s * .45, s * .95, c), near * .9)
            out = out + (blurred - out) * k[..., None]
        self.img = out / np.maximum(1 - out * .25, .05)


@functools.cache
def puff(seed):
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n - .5
    r = np.sqrt(x * x + y * y) * 2
    t1, t2 = noise_tile(seed), noise_tile(seed + 40)
    warp_ = sample(t2, x * .6 + .5, y * .6 + .5) - .5
    v = sample(t1, x * .55 + .5 + warp_ * .16, y * .55 + .5 - warp_ * .16)
    return (smooth(0, .75, 1 - r - .1) * smooth(.28, .78, v + .22 * (1 - r))).astype(np.float32)


# ---------- finishing ----------
def grade(x, look, number):
    """Linear light in, 8-bit RGB out."""
    x = x * look.get('exposure', 1)
    bright = np.minimum(np.maximum(x - look.get('knee', .8), 0), 12)
    glow = np.zeros_like(x)
    for scale, weight in ((4, .12), (8, .09), (16, .07), (32, .06)):
        small = cv2.resize(bright, (W // scale, H // scale), interpolation=cv2.INTER_AREA)
        glow += weight * cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.4), (W, H), interpolation=cv2.INTER_CUBIC)
    x = x + np.maximum(glow, 0) * look.get('glow', 1)
    lum = x @ np.array([.2126, .7152, .0722], np.float32)
    sat = look.get('sat', .82)
    # The scarf keeps its red while the world around it is muted.
    red = np.clip((x[..., 0] - 1.9 * np.maximum(x[..., 1], x[..., 2])) / (x[..., 0] + 1e-3) * 3, 0, 1)
    keep = sat + (look.get('redsat', 1.0) - sat) * red
    x = np.maximum(lum[..., None] + (x - lum[..., None]) * keep[..., None], 0)
    sh, hi = look.get('shadows', (1, 1, 1)), look.get('lights', (1, 1, 1))
    k = (lum / (lum + .18))[..., None]
    x = x * (np.array(sh, np.float32) * (1 - k) + np.array(hi, np.float32) * k)
    x = np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
    lift = np.array(look.get('lift', (.012, .013, .018)), np.float32)
    x = lift + x * (1 - lift)
    yy, xx = VIG
    x = x * (1 - look.get('vignette', .5) * np.clip(xx + yy - .08, 0, 1))[..., None]
    soft = cv2.GaussianBlur(x, (0, 0), 1.0)
    return np.clip(x + (x - soft) * .35, 0, 1)


VIG = np.meshgrid((np.arange(H, dtype=np.float32) / H - .5) ** 2, (np.arange(W, dtype=np.float32) / W - .5) ** 2 * 1.2, indexing='ij')


def finish(x, number):
    rng = np.random.default_rng(number)
    g = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7)[..., None]
    lum = x.mean(-1, keepdims=True)
    x = x * 255 + g * (3.4 - 1.6 * lum) + rng.random(x.shape, np.float32) - .5
    return np.clip(np.round(x), 0, 255).astype(np.uint8)


@functools.lru_cache(maxsize=6)
def words(text, size, x, y, anchor):
    """Caption as a mask, with a soft shadow so it reads on any picture."""
    k = 2
    im = Image.new('L', (W * k, H * k), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(LIB, 'garamond.ttf'), size * k)
    for i, line in enumerate(text.split('\n')):
        d.text((x * k, (y + i * size * 1.28) * k), line, 255, f, anchor)
    a = cv2.resize(np.asarray(im, np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
    light = 1
    for blur, gain, dark in ((40, 3.5, .45), (14, 2.4, .6), (4, 2, .55)):  # wide and faint, then close and dark
        light = light * (1 - dark * np.clip(cv2.GaussianBlur(a, (0, 0), blur) * gain, 0, 1))
    shadow = 1 - light
    return a, shadow


def frame(n):
    from looks import picture
    t = n / FPS
    x = picture(t)
    for c in CAPTIONS:
        k = float(smooth(c['at'], c['at'] + .9, t) * (1 - smooth(c['to'] - .8, c['to'], t)))
        if k > 0:
            a, shadow = words(c['text'], c.get('size', 54), c.get('x', W // 2), c.get('y', 900), c.get('anchor', 'mm'))
            x = x * (1 - shadow * k * c.get('shadow', 1))[..., None]
            x = x + (np.array([.965, .945, .9], np.float32) - x) * (a * k)[..., None]
    return finish(x, n)

