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
W, H = 1920, 1080
SS = 2  # views are drawn this many times larger, then shrunk
KEYS, LIB = '', ''
FAR = 3000.0
TOL = .012  # how big a jump in 1/depth counts as an edge
FLIP = np.diag([1.0, -1, -1, 1])  # Blender cameras look along -Z with Y up; pictures have Y down


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def resize(x, size, how=cv2.INTER_AREA):
    return cv2.resize(x, size, interpolation=how)


def blur(x, sigma):
    return cv2.GaussianBlur(x, (0, 0), sigma)


@functools.cache
def lib(name):
    so = ctypes.CDLL(os.path.join(LIB, name + '.so'))
    array, whole, real = np.ctypeslib.ndpointer(np.float32, flags='C'), ctypes.c_int, ctypes.c_float
    if name == 'warp':
        so.warp.argtypes = [array, array, ctypes.c_void_p, whole, whole, array, real, real, array, array, whole, whole, real]
        so.defringe.argtypes = [array, array, whole, whole, real, array]
    else:
        so.splat.argtypes = [array, whole, array, array, whole, whole]
    return so


@functools.lru_cache(maxsize=4)
def key(shot, k):
    """Loads one key view: its light groups, depth, object numbers and camera."""
    d = np.load(os.path.join(KEYS, f'{shot}-{k}.npz'))
    if not np.allclose(d['m'], matrix(SHOTS[shot], k / (SHOTS[shot]['keys'] - 1)), atol=1e-6):
        raise ValueError(f'{shot}-{k}.npz was rendered for another camera path. Render it again.')
    z = np.minimum(d['z'], FAR).astype(np.float32)
    iz = np.ascontiguousarray(1 / z)
    h, w = z.shape
    groups = {}
    for name in d.files:
        if name.startswith('c_'):
            c = np.ascontiguousarray(np.nan_to_num(d[name].astype(np.float32), posinf=60).clip(0, 60))
            clean = np.empty_like(c)
            lib('warp').defringe(c, iz, w, h, TOL, clean)
            groups[name[2:]] = clean
    return dict(groups=groups, iz=iz, z=z, idx=d['idx'], m=d['m'] @ FLIP, f=float(d['lens']) / 36 * w, w=w, h=h)


# ---------- fractal noise that tiles, used for smoke, mist and flicker ----------
@functools.cache
def noise_tile(seed):
    n = 512
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    for octave in range(6):
        cells = 4 * 2 ** octave
        s = n // cells
        grid = np.pad(rng.random((cells, cells)).astype(np.float32), 2, mode='wrap')
        big = cv2.resize(grid, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        out += .55 ** octave * big[2 * s:2 * s + n, 2 * s:2 * s + n]
    out -= out.min()
    return out / out.max()


def sample(tile, x, y):
    n = tile.shape[0]
    x, y = (x * n % n).astype(np.float32), (y * n % n).astype(np.float32)
    return cv2.remap(tile, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def wobble(t, seed, speed=1.0):
    """Smooth random value around 0, between about -1 and 1."""
    s = seed * 12.9898
    return math.sin(t * speed * 7.1 + s) * .5 + math.sin(t * speed * 12.7 + s * 2.3) * .3 + math.sin(t * speed * 23.3 + s * 4.1) * .2


def rgb(code):
    """'#rrggbb' as linear light."""
    v = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v], np.float32)


# ---------- the picture seen from the moving camera ----------
def view(shot, u, t, gains, sway=None):
    """The picture from a point u (0 to 1) along a shot's path: colours, 1/depth, camera matrix, focal length."""
    spec = SHOTS[shot]
    m = matrix(spec, u, t) @ FLIP
    x = min(max(u, 0), 1) * (spec['keys'] - 1)
    a = min(int(x), spec['keys'] - 2)
    frac = x - a
    views = [move(key(shot, k), m, spec['lens'], t, gains, sway)
             for k, weight in ((a, 1 - frac), (a + 1, frac)) if weight >= 1e-3]
    c, iz = views[0] if len(views) == 1 else mix(*views, frac)
    hole = iz <= 0
    if hole.any():
        c, iz = fill(c, iz, hole)
    c = resize(soften(c, iz), (W, H))
    c = c / np.maximum(1 - c, 1e-3)  # undo the squeeze in move()
    return c, np.ascontiguousarray(resize(iz, (W, H))), m, spec['lens'] / 36 * W


def move(K, m, lens, t, gains, sway):
    """One key view redrawn from camera m, with its highlights squeezed so that edges stay smooth."""
    w, h = W * SS, H * SS
    c = sum(group * np.float32(gains.get(name, 1)) for name, group in K['groups'].items())
    c = np.ascontiguousarray(c / (1 + c))
    to_camera = np.linalg.inv(m)
    off = None
    if sway:
        off = np.ascontiguousarray(sway(K, t) @ to_camera[:3, :3].T.astype(np.float32), np.float32)
    rel = np.ascontiguousarray((to_camera @ K['m'])[:3].astype(np.float32))
    out, iz = np.empty((h, w, 3), np.float32), np.empty((h, w), np.float32)
    if not lib('warp').warp(c, K['iz'], None if off is None else off.ctypes.data, K['w'], K['h'], rel,
                            K['f'], lens / 36 * w, out, iz, w, h, TOL):
        raise MemoryError('Not enough memory to redraw a key view')
    return out, iz


def mix(one, two, frac):
    """Blends two redrawn views. Where they disagree about depth, the nearer surface wins."""
    (c0, z0), (c1, z1) = one, two
    w = np.where(z0 > z1 * 1.03, 0, np.where(z1 > z0 * 1.03, 1, frac)).astype(np.float32)
    return c0 + (c1 - c0) * w[..., None], np.maximum(z0, z1)


def soften(c, iz):
    """Outlines come from whole pixels of a key view, so they are stepped. Blend just those pixels."""
    def jump(a, b):
        return np.abs(a - b) > .03 * np.maximum(a, b)
    step = np.zeros(iz.shape, bool)
    step[1:] |= jump(iz[1:], iz[:-1])
    step[:, 1:] |= jump(iz[:, 1:], iz[:, :-1])
    k = blur(cv2.dilate(step.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), 1)[..., None]
    return c + (blur(c, 1.5) - c) * k


def fill(c, iz, hole):
    """Any spot that no key view saw takes the colours around it."""
    good = (~hole).astype(np.float32)
    levels = [(c * good[..., None], iz * good, good)]
    while min(levels[-1][2].shape) > 8:
        levels.append(tuple(cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for x in levels[-1]))
    c, z, good = levels.pop()
    c, z = c / np.maximum(good, 1e-4)[..., None], z / np.maximum(good, 1e-4)
    for c1, z1, good in reversed(levels):  # from the coarsest to the finest
        size = good.shape[::-1]
        k, share = np.clip(good * 1.2, 0, 1), np.maximum(good, 1e-4)
        c = c1 / share[..., None] * k[..., None] + cv2.resize(c, size) * (1 - k[..., None])
        z = z1 / share * k + cv2.resize(z, size) * (1 - k)
    return c, np.maximum(z, 1 / FAR)


class Scene:
    """One frame while it is being finished."""

    def __init__(self, img, iz, m, f, t):
        self.img, self.iz, self.m, self.f, self.t = img, iz, m, f, t
        self.depth = 1 / np.maximum(iz, 1 / FAR)
        self.y, self.x = np.mgrid[0:H, 0:W].astype(np.float32)
        self.dx, self.dy = (self.x - (W - 1) / 2) / f, (self.y - (H - 1) / 2) / f

    def world(self):
        """Where each pixel is in the world: x, y and z."""
        R, o = self.m[:3, :3].astype(np.float32), self.m[:3, 3]
        d = np.minimum(self.depth, 400)
        cx, cy = self.dx * d, self.dy * d
        return [R[i, 0] * cx + R[i, 1] * cy + R[i, 2] * d + np.float32(o[i]) for i in range(3)]

    def project(self, P):
        """Where world points land in the picture: x, y and depth."""
        q = (np.asarray(P) - self.m[:3, 3]) @ self.m[:3, :3]
        z = np.where(q[..., 2] > .05, q[..., 2], np.nan)
        return q[..., 0] / z * self.f + (W - 1) / 2, q[..., 1] / z * self.f + (H - 1) / 2, z

    def fog(self, color, density, start=0, noise=.5, scale=.06, wind=(.02, .006), ceiling=None, top=1.0, sky=1.0):
        k = np.maximum(np.minimum(self.depth, 400) - start, 0) * density
        x, y, z = self.world()
        if noise:
            n = sample(noise_tile(3), (x + y * .6) * scale + self.t * wind[0], z * scale * 2.4 + self.t * wind[1]) * 2
            k = k * (1 - noise + noise * n)
        if ceiling is not None:
            k = k * np.exp(-np.maximum(z - ceiling, 0) / top)
        a = 1 - np.exp(-k)
        a = np.where(self.depth > 390, a * sky, a)
        self.img = self.img + (color - self.img) * a[..., None]

    def specks(self, P0, P1, size, color, alpha=0.0, blur=0.0, focus=5.0):
        """P0, P1: positions at shutter open and close."""
        n = len(P0)
        x0, y0, z0 = self.project(P0)
        x1, y1, _ = self.project(P1)
        r0 = size * self.f / z0
        r = np.sqrt(r0 ** 2 + (blur * np.abs(1 / z0 - 1 / focus) * self.f) ** 2 + .3)
        inside = (x0 > -60) & (x0 < W + 60) & (y0 > -60) & (y0 < H + 60)
        ok = np.isfinite(x0 + x1 + y0 + y1) & (r < 26) & inside
        k = np.minimum((r0 ** 2 + .15) / r ** 2, 1)[:, None]
        length = np.hypot(x1 - x0, y1 - y0)[:, None]
        k = k / (1 + length / (2 * r[:, None]) * .6)
        color = np.broadcast_to(color, (n, 3)) * k
        alpha = np.broadcast_to(np.float32(alpha), (n, 1)) * k
        p = np.concatenate([np.stack([x0, y0, x1, y1, r, 1 / z0], 1), color, alpha], 1)[ok].astype(np.float32)
        self.img = np.ascontiguousarray(self.img, np.float32)
        lib('splat').splat(np.ascontiguousarray(p), len(p), self.img, self.iz.astype(np.float32), W, H)

    def puffs(self, items, soft=.6):
        """Billows of smoke or steam. items: (position, radius, colour, opacity, turn, which)."""
        def distance(item):
            return (np.asarray(item[0]) - self.m[:3, 3]) @ self.m[:3, 2]

        for pos, rad, color, opacity, turn, which in sorted(items, key=lambda item: -distance(item)):
            x, y, z = (float(v) for v in self.project(pos))
            if not math.isfinite(x) or opacity < .004:
                continue
            r = rad * self.f / z
            if r < 1 or r > 4000:
                continue
            x0, x1 = max(int(x - r), 0), min(int(x + r) + 1, W)
            y0, y1 = max(int(y - r), 0), min(int(y + r) + 1, H)
            if x1 <= x0 or y1 <= y0:
                continue
            tex = puff(11 + which % 8)
            mid, zoom = tex.shape[0] / 2, tex.shape[0] / (2 * r)
            c, s = math.cos(turn) * zoom, math.sin(turn) * zoom
            M = np.array([[c, s, mid + c * (x0 - x) + s * (y0 - y)],
                          [-s, c, mid - s * (x0 - x) + c * (y0 - y)]], np.float32)
            a = cv2.warpAffine(tex, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            in_front = np.clip((self.depth[y0:y1, x0:x1] - z) / (rad * soft) + .5, 0, 1)
            a = a * opacity * in_front * min(1, max(0, (z - .25) / .8))  # and fade out close to the camera
            lit = 1 + .35 * (a / max(opacity, .01) - .4)
            self.img[y0:y1, x0:x1] += (color * lit[..., None] - self.img[y0:y1, x0:x1]) * a[..., None]

    def beam(self, base, direction, width, color, strength):
        """A searchlight: how closely each line of sight passes the beam."""
        dx, dy = self.dx[::4, ::4], self.dy[::4, ::4]  # a quarter of the size is enough
        v = np.stack([dx, dy, np.ones_like(dx)], -1)
        v = v / np.linalg.norm(v, axis=-1, keepdims=True) @ self.m[:3, :3].T.astype(np.float32)
        d = np.asarray(direction, float) / np.linalg.norm(direction)
        w0 = self.m[:3, 3] - np.asarray(base, float)
        b = v @ d
        den = np.maximum(1 - b * b, 1e-5)
        dv, dd = v @ w0, w0 @ d
        s = (dd - b * dv) / den      # along the beam
        q = (b * dd - dv) / den      # along the line of sight
        gap = np.linalg.norm(w0 + v * q[..., None] - d * s[..., None], axis=-1)
        r = width * (1 + np.maximum(s, 0) * .012)
        a = np.exp(-(gap / r) ** 2) * (s > 0) * (q > 0)
        a = a * np.exp(-np.maximum(s, 0) / 170) * smooth(0, 14, s) / np.sqrt(den) * (width / r)
        a = resize(a.astype(np.float32), (W, H), cv2.INTER_LINEAR)
        q = resize(q.astype(np.float32), (W, H), cv2.INTER_LINEAR)
        n = .55 + .9 * sample(noise_tile(5), self.x / 1500 + self.t * .012, self.y / 900 - self.t * .006)
        in_front = np.clip((self.depth - q) / 12 + .5, 0, 1)
        self.img = self.img + (a * n * in_front * strength)[..., None] * color

    def rays(self, mask, sun, color, strength, reach):
        """Shafts of light: bright parts smeared away from the sun."""
        k = 4
        s = resize(mask.astype(np.float32), (W // k, H // k))
        cx, cy = sun[0] / k, sun[1] / k
        q = 1 - reach / 2
        for _ in range(6):
            M = np.float32([[q, 0, cx * (1 - q)], [0, q, cy * (1 - q)]])
            nearer = cv2.warpAffine(s, M, s.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            s = .5 * (s + nearer)
            q = math.sqrt(q)
        n = .6 + .8 * sample(noise_tile(7), self.x / 1400 + self.t * .01, self.y / 1100 + self.t * .008)
        s = resize(blur(s, 2), (W, H), cv2.INTER_CUBIC).clip(0)
        self.img = self.img + (s * n * strength)[..., None] * color

    def focus(self, dist, aperture, limit):
        """Blurs what is nearer or further than dist, by up to limit pixels."""
        coc = aperture * (1 / dist - self.iz) * self.f  # size of the blur in pixels; positive behind the focus
        c = np.clip(np.abs(coc), 0, limit)
        img = self.img / (1 + self.img * .25)
        out = img
        for s in (2.0, 4.0, 8.0, limit):
            if c.max() < s / 2:
                break
            shrink = 1 if s < 4 else 2 if s < 8 else 4
            m = smooth(s * .25, s * .6, c).astype(np.float32)
            blurred = quick_blur(img * m[..., None], s * .55, shrink) / np.maximum(quick_blur(m, s * .55, shrink), 1e-3)[..., None]
            near = blur(np.where(coc < 0, m, 0).astype(np.float32), s * .5)
            k = np.maximum(smooth(s * .45, s * .95, c), near * .9)
            out = out + (blurred - out) * k[..., None]
        self.img = out / np.maximum(1 - out * .25, .05)


def quick_blur(x, sigma, shrink):
    """Blurs a smaller copy of a full-size picture, which is faster."""
    small = cv2.resize(x, None, fx=1 / shrink, fy=1 / shrink, interpolation=cv2.INTER_AREA)
    return resize(blur(small, sigma / shrink), (W, H), cv2.INTER_LINEAR)


@functools.cache
def puff(seed):
    """A ragged round cloud, used as a stamp."""
    n = 512
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n - .5
    r = np.sqrt(x * x + y * y) * 2
    bend = sample(noise_tile(seed + 40), x * .6 + .5, y * .6 + .5) - .5
    v = sample(noise_tile(seed), x * .55 + .5 + bend * .16, y * .55 + .5 - bend * .16)
    return (smooth(0, .75, 1 - r - .1) * smooth(.28, .78, v + .22 * (1 - r))).astype(np.float32)


# ---------- finishing ----------
def off_centre(n):
    """Squared distance from the middle of a side n pixels long."""
    return (np.arange(n, dtype=np.float32) / n - .5) ** 2


CORNERS = np.clip(off_centre(W) * 1.2 + off_centre(H)[:, None] - .08, 0, 1)
LIFT = np.array((.012, .013, .018), np.float32)  # the darkest black, slightly blue


def grade(x, exposure, sat, knee, glow, shadows, lights, vignette, redsat=1.0):
    """Linear light in, display colours from 0 to 1 out."""
    x = x * exposure
    bright = np.minimum(np.maximum(x - knee, 0), 12)
    halo = np.zeros_like(x)
    for scale, weight in ((4, .12), (8, .09), (16, .07), (32, .06)):
        small = resize(bright, (W // scale, H // scale))
        halo += weight * resize(blur(small, 2.4), (W, H), cv2.INTER_CUBIC)
    x = x + np.maximum(halo, 0) * glow
    lum = x @ np.array([.2126, .7152, .0722], np.float32)
    # The scarf keeps its red while the world around it is muted.
    red = np.clip((x[..., 0] - 1.9 * np.maximum(x[..., 1], x[..., 2])) / (x[..., 0] + 1e-3) * 3, 0, 1)
    keep = sat + (redsat - sat) * red
    x = np.maximum(lum[..., None] + (x - lum[..., None]) * keep[..., None], 0)
    k = (lum / (lum + .18))[..., None]
    x = x * (np.array(shadows, np.float32) * (1 - k) + np.array(lights, np.float32) * k)
    x = np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)  # film curve
    x = LIFT + x * (1 - LIFT)
    x = x * (1 - vignette * CORNERS)[..., None]
    return np.clip(x + (x - blur(x, 1.0)) * .35, 0, 1)  # sharpen


def finish(x, number):
    """Adds film grain and turns the picture into 8-bit RGB."""
    rng = np.random.default_rng(number)
    grain = blur(rng.normal(0, 1, (H, W)).astype(np.float32), .7)[..., None]
    lum = x.mean(-1, keepdims=True)
    x = x * 255 + grain * (3.4 - 1.6 * lum) + rng.random(x.shape, np.float32) - .5
    return np.clip(np.round(x), 0, 255).astype(np.uint8)


@functools.lru_cache(maxsize=6)
def words(text, size, x, y):
    """Caption as a mask, with a soft shadow so it reads on any picture."""
    k = 2
    im = Image.new('L', (W * k, H * k), 0)
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(os.path.join(LIB, 'garamond.ttf'), size * k)
    for i, line in enumerate(text.split('\n')):
        draw.text((x * k, (y + i * size * 1.28) * k), line, 255, font, 'mm')
    a = resize(np.asarray(im, np.float32) / 255, (W, H))
    light = 1
    for spread, gain, dark in ((40, 3.5, .45), (14, 2.4, .6), (4, 2, .55)):  # wide and faint, then close and dark
        light = light * (1 - dark * np.clip(blur(a, spread) * gain, 0, 1))
    return a, 1 - light


def frame(n):
    from looks import picture  # here, because looks imports this file
    t = n / FPS
    x = picture(t)
    for c in CAPTIONS:
        k = float(smooth(c['at'], c['at'] + .9, t) * (1 - smooth(c['to'] - .8, c['to'], t)))
        if k > 0:
            a, shadow = words(c['text'], c.get('size', 54), c.get('x', W // 2), c.get('y', 900))
            x = x * (1 - shadow * k)[..., None]
            x = x + (np.array([.965, .945, .9], np.float32) - x) * (a * k)[..., None]
    return finish(x, n)
