"""The air, weather and colour of each shot, added on top of the rendered views."""
import functools
import math

import numpy as np

from frame import H, W, Scene, grade, noise_tile, rgb, sample, smooth, view, wobble
from timeline import RETURN, SHOTS, progress


@functools.cache
def cloud(seed, n, lo, hi):
    """n random points in a box, with a random phase and size for each."""
    r = np.random.default_rng(seed)
    return r.uniform(lo, hi, (n, 3)), r.random((n, 6))


def drift(P, R, t, v, lo, hi, swirl=.1, speed=1.0):
    """Moves points with the wind, wrapping them round inside their box."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    p = P + np.asarray(v) * t * (.6 + .8 * R[:, :1])
    p = lo + np.mod(p - lo, hi - lo)
    a = R[:, 1:4] * 6.283
    return p + swirl * np.stack([np.sin(t * speed * (.7 + R[:, 4]) + a[:, 0]), np.sin(t * speed * (.6 + R[:, 5]) + a[:, 1]), .5 * np.sin(t * speed * (.9 + R[:, 4]) + a[:, 2])], 1)


def specks(s, seed, n, lo, hi, v, size, color, alpha=0, swirl=.1, speed=1.0, shutter=.018, twinkle=0, **kw):
    P, R = cloud(seed, n, tuple(lo), tuple(hi))
    a, b = drift(P, R, s.t, v, lo, hi, swirl, speed), drift(P, R, s.t + shutter, v, lo, hi, swirl, speed)
    b = np.where(np.abs(b - a) > .5, a, b)
    k = 1 - twinkle + twinkle * np.sin(s.t * (1 + 3 * R[:, 3:4]) + 6.28 * R[:, 2:3]) ** 2
    s.specks(a, b, size * (.45 + 1.1 * R[:, 0] ** 2), color * k, alpha, **kw)


def begin(shot, t, gains, sway=None):
    img, iz, m, f = view(shot, progress(shot, t), t, gains, sway)
    return Scene(img, iz, m, f, t)


def home(t):
    # The bulb dips now and then, as if something heavy were passing far away.
    dip = sum(math.exp(-((t - a) / .07) ** 2) * d for a, d in ((5.9, .5), (6.12, .35), (7.5, .75), (7.68, .55), (8.05, .8)))
    s = begin('home', t, dict(lamp=(1.12 + .02 * wobble(t, 1)) * (1 - min(dip, .85)), dusk=1.25, radio=1.6 + .35 * wobble(t, 2, .8)))
    pot = np.array([-.09, .97, .92])
    for i in range(30):  # steam from the spout and the cups: many faint puffs that merge into one thread
        a = (t * .22 + i / 30) % 1
        x = pot + np.array([.045 * a * math.sin(a * 7 - t * 1.1) + .05 * a + .012 * math.sin(i * 2.4), .03 * a * math.sin(a * 5 - t), .5 * a])
        s.puffs([(x, .03 + .12 * a, rgb('#ffd9a4') * .55, .115 * math.sin(math.pi * a) ** .8, i + a * 1.5, i)], soft=1)
    for j, (cx, cy) in enumerate(((.5, .81), (-.5, .77), (.04, 1.08))):
        for i in range(16):
            a = (t * .2 + i / 16 + j * .37) % 1
            s.puffs([((cx + .035 * a * math.sin(a * 7 + j * 2 - t) + .008 * math.sin(i * 2.4), cy, .86 + .28 * a), .022 + .06 * a, rgb('#ffd9a4') * .5, .085 * math.sin(math.pi * a) ** .8, i * 2 + a, i + j)], soft=1)
    specks(s, 1, 150, (-1.6, -.9, .7), (1.7, 2.2, 2.2), (.02, .01, -.012), .0011, rgb('#ffc98a') * .55, swirl=.05, speed=.5, twinkle=.7, blur=.004, focus=2.6)
    s.fog(rgb('#c98d50') * .12, .022, noise=.5, scale=.12, sky=0)
    s.focus(2.9 - .5 * progress('home', t), .010, 9)
    return grade(s.img, dict(exposure=2.0, sat=.80, knee=.9, glow=1.0, shadows=(.86, .95, 1.12), lights=(1.04, 1, .92), vignette=.85), t)


def platform(t):
    s = begin('platform', t, dict(sun=.52, sky=1.2, train=1.1 + .05 * wobble(t, 3)))
    steam = rgb('#ffd8ae')
    T = t - SHOTS['platform']['start']
    items = []
    for i in range(26):  # steam rolling out from under the carriage
        a = (T * .13 + i / 26) % 1
        x0 = -7 + (i * 2.63) % 11
        items.append(((x0 + 1.5 * a, 2.25 - 1.5 * a - .3 * math.sin(i), .12 + 1.0 * a ** 1.3), .4 + 1.1 * a, steam * (.20 + .12 * a), .42 * math.sin(math.pi * a) ** .8, i * 1.7 + a * .8 * (-1) ** i, i))
    s.puffs(items)
    veil = max(0, 1 - T / 2.2)
    s.puffs([((-2.6 + i * .5 - T * .25, -.9 + .2 * i, .5 + .12 * i + T * .25), 1.1, steam * .6, .8 * veil, i + T * .1, i) for i in range(5)])
    specks(s, 2, 520, (-5, -2.4, .1), (3.5, 2, 2.6), (.05, .02, .015), .0015, rgb('#ffdca8') * .9, swirl=.12, speed=.6, twinkle=.8, blur=.006, focus=2.7)
    s.fog(rgb('#f0bf88') * .22, .030, start=1.5, noise=.7, scale=.1)
    s.focus(3.0 - .6 * progress('platform', t), .009, 9)
    return grade(s.img, dict(exposure=1.0, sat=.62, redsat=.86, knee=.95, glow=.9, shadows=(.88, .97, 1.08), lights=(1.04, 1, .93), vignette=.6), t)


def blitz(t):
    T = t - SHOTS['blitz']['start']
    flash = sum(math.exp(-max(0, T - a) * 6) * (T >= a) * k for a, k in ((1.9, .5), (4.7, .8), (4.95, .5), (6.9, .7)))
    end = smooth(8.05, 8.45, T)
    f1, f2 = 1 + .22 * wobble(t, 4, 1.1), 1 + .26 * wobble(t, 9, 1.4)
    s = begin('blitz', t, dict(fire=2.5 * f1 + flash * 2, fire2=2.7 * f2 + flash, moon=2.4 + flash * 1.5, sky=1.7 + flash * 2.5))
    s.fog(rgb('#b04e22') * (.17 * f1 + .16 * flash), .011, start=6, noise=.8, scale=.03, wind=(.02, .01), sky=.35)
    blue = rgb('#a9c4ea')
    for i, (bx, by, a0, sp, tilt) in enumerate(((-26, 66, .3, .21, 1.05), (14, 80, 2.2, -.17, 1.2), (34, 72, 3.6, .25, .95), (-6, 105, 5.0, -.2, 1.25), (-44, 90, 1.2, .16, .9))):
        az = .75 * math.sin(a0 + T * sp)
        s.beam((bx, by, 0), (az, -.12 + .1 * math.sin(T * .3 + i), tilt), 1.0, blue, .115)
    fire, smoke = rgb('#ff6a1c'), rgb('#5a3526')
    items = []
    for i in range(30):  # smoke climbing out of the broken house
        a = (T * .075 + i / 30) % 1
        r = math.sin(i * 7.3)
        items.append(((6.4 + r * 1.3 - 5.5 * a * a, 9.6 + 1.6 * math.cos(i * 3.1) + 6 * a, 2.2 + 13 * a), 1.5 + 4.2 * a, smoke * (.42 * f1 * (1 - a) ** 1.6 + .035 + .25 * flash), .78 * math.sin(math.pi * min(1, a * 1.15 + .06)) ** .7, i * 2.1 + a * .7 * (-1) ** i, i))
    for i in range(18):  # and drifting across the far end of the street
        a = (T * .03 + i / 18) % 1
        items.append(((-24 + 48 * a, 58 + (i * 5) % 22, 5 + 6 * math.sin(i) + 6 * a), 9, rgb('#8a3f22') * (.17 * f2 + .18 * flash), .4 * math.sin(math.pi * a), i + a, i))
    for i in range(90):  # tongues of flame inside, each a chain of small licks that narrow as they climb
        a = (T * (.8 + .5 * ((i * .37) % 1)) + i * .618) % 1
        k = i % 9
        bx, by, tall = 5.0 + .27 * k + .3 * math.sin(k * 4.7), 9.0 + 2.2 * math.sin(k * 2.9), 1.5 + 1.3 * abs(math.sin(k * 1.7))
        x = bx + (.10 + .20 * a) * math.sin(T * 5 + k * 2 + a * 5) - .25 * a * a
        items.append(((x, by, .7 + tall * a), .40 * (1 - .72 * a), fire * (4.2 - 3.4 * a), .62 * math.sin(math.pi * min(1, a + .15)) ** 1.1, i * 3 + a * 2, i))
    s.puffs(items, soft=.9)
    P, R = cloud(21, 620, (0, 0, 0), (1, 1, 1))
    age = np.mod(R[:, 0] + T * (.12 + .16 * R[:, 1]), 1)  # sparks

    def at(q):
        return np.stack([6.2 + (P[:, 0] - .5) * 4 - 9 * q ** 1.4 + .5 * np.sin(q * 9 + 6 * R[:, 2]), 9.2 + (P[:, 1] - .5) * 5 - 5 * q * (R[:, 3] - .2) + .4 * np.sin(q * 11 + 6 * R[:, 4]), 1.2 + 11 * q * (.35 + R[:, 5])], 1)
    k = (np.sin(math.pi * np.clip(age * 1.1, 0, 1)) ** .6 * (.6 + .4 * np.sin(t * 20 + 40 * R[:, 2])))[:, None]
    s.specks(at(age), at(age + .006), .005 + .009 * R[:, 3], fire * 14 * k, 0, blur=.004, focus=6)
    s.focus(5.2 if T > 2.4 else 3.6 + 1.6 * smooth(.6, 2.4, T), .006, 7)
    x = grade(s.img, dict(exposure=1.55, sat=.84, knee=.7, glow=1.35, shadows=(.86, .98, 1.18), lights=(1.05, 1, .9), vignette=.75), t)
    x = x * smooth(0, .7, T)
    return x + (np.array([1, .97, .92], np.float32) - x) * end


def winter(t):
    T = t - SHOTS['winter']['start']
    s = begin('winter', t, dict(sun=1.0, sky=1.05, window=2.4 + .5 * wobble(t, 5, .7)))
    mist = rgb('#c9ccd6')
    s.fog(mist * .62, .0085, start=6, noise=.7, scale=.03, wind=(.05, .0), sky=.3)
    s.fog(mist * .8, .035, start=4, noise=1.0, scale=.12, wind=(.22, .0), ceiling=.35, top=.3)  # snow blowing along the ground
    white = rgb('#e8ecf4')
    specks(s, 31, 2600, (-9, 2.5, 0), (9, 34, 12), (1.5, -.9, -1.25), .016, white * .85, .85, swirl=.25, speed=.9, shutter=.02, blur=.004, focus=6)
    specks(s, 32, 900, (-3, -.9, .2), (3.4, 4, 3.4), (1.1, -.5, -.95), .0052, white * .9, .8, swirl=.14, speed=1.1, shutter=.02, blur=.011, focus=4.2)
    s.focus(4.4, .009, 8)
    x = grade(s.img, dict(exposure=1.0, sat=.62, redsat=1.1, knee=.9, glow=.8, shadows=(.88, .98, 1.14), lights=(1.02, 1, .97), vignette=.55), t)
    start, end = 1 - smooth(0, .9, T), smooth(7.2, 7.95, T)
    x = x + (np.array([1, .97, .92], np.float32) - x) * start
    return x * (1 - end)


def flames(K, t):
    """Every flame leans a little as air moves through the field."""
    if K.get('points') is None:
        h, w = K['z'].shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        z = np.minimum(K['z'], 80)
        X = np.stack([(x - (w - 1) / 2) / K['f'] * z, (y - (h - 1) / 2) / K['f'] * z, z], -1) @ K['m'][:3, :3].T.astype(np.float32) + K['m'][:3, 3].astype(np.float32)
        c = K['groups']['flames']
        hot = smooth(6, 14, c[..., 0]) * (K['idx'] == 2)
        K['points'], K['hot'] = X, hot.astype(np.float32)
    X = K['points']
    n = sample(noise_tile(13), X[..., 0] * .05 + t * .09, X[..., 1] * .05 + t * .05) - .5
    q = sample(noise_tile(14), X[..., 0] * .31 + t * .9, X[..., 1] * .31) - .5
    out = np.zeros_like(X)
    out[..., 0] = K['hot'] * (n * .026 + q * .010)
    out[..., 2] = K['hot'] * q * .006
    return out


def candles(t):
    T = t - SHOTS['candles']['start']
    s = begin('candles', t, dict(flames=1.0, night=1.5), flames)
    X = s.world()
    # Light comes up from the nearest candles outwards; a slow breath of air passes over them.
    far = np.hypot(X[0], X[1])
    lit = smooth(0, 1, (T * 13 - far + 2) / 9) * (s.depth < 390)
    breath = .74 + .62 * sample(noise_tile(13), X[0] * .035 + t * .05, X[1] * .035 + t * .03) + .22 * (sample(noise_tile(14), X[0] * .31 + t * .8, X[1] * .31) - .5)
    s.img = s.img * (lit * breath)[..., None]
    s.fog(rgb('#5b3211') * .10 * float(smooth(1, 4, T)), .035, start=1, noise=.7, scale=.05, sky=.0)
    s.fog(rgb('#04060c'), .040, start=7, noise=0, sky=0)
    glow = np.exp(-((s.y - horizon(s)) / 130.0) ** 2) * (s.y < horizon(s) + 40)
    s.img = s.img + glow[..., None] * rgb('#c8691f') * .10 * float(smooth(1.5, 4.5, T))
    P, R = cloud(41, 260, (-4, .5, .2), (4, 13, .3))
    age = np.mod(R[:, 0] + T * .07 * (.6 + R[:, 1]), 1)

    def at(q):
        return P + np.stack([.3 * np.sin(q * 7 + 6 * R[:, 2]), .2 * np.sin(q * 5 + 6 * R[:, 3]), 3.0 * q], 1)
    s.specks(at(age), at(age + .002), .0035, rgb('#ff9a40') * 3.2 * (np.sin(math.pi * age) * smooth(1.5, 4, T))[:, None], 0, blur=.006, focus=3)
    s.focus(2.0 + 1.4 * progress('candles', t), .011, 11)
    x = grade(s.img, dict(exposure=.60, sat=.86, knee=.75, glow=1.35, shadows=(.9, .97, 1.15), lights=(1.02, 1, .95), vignette=.6), t)
    return x * (1 - smooth(8.7, 9.35, T))


def horizon(s):
    f = s.m[:3, 2]  # forward
    return (H - 1) / 2 + s.f * f[2] / math.hypot(f[0], f[1])


def ruin(t):
    T = t - SHOTS['ruin']['start']
    now = smooth(1.3, RETURN, T)
    x = 0
    if now > 0:
        s = begin('ruin', t, dict(sun=1.0, sky=1.0))
        s.fog(rgb('#d9cfc0') * .34, .026, start=1, noise=.8, scale=.14, wind=(.03, .01), sky=.0)
        s.fog(rgb('#d5cdc0') * .85, .012, start=5, noise=.5, sky=.15)
        sx, sy = sun_at(s, (.62, 1.35, .86))
        opening = np.minimum(s.img @ np.array([.3, .5, .2], np.float32), 2.5) * (s.depth > 5.2)
        s.rays(opening, (sx, sy), rgb('#ffe2b8'), .15, .72)
        specks(s, 51, 420, (-1.5, -1.6, .1), (2.4, 2.8, 2.6), (-.02, -.03, -.03), .0012, rgb('#ffe6c0') * 1.1, swirl=.09, speed=.45, twinkle=.8, blur=.005, focus=2.5)
        s.focus(2.3 + .8 * progress('ruin', t), .010, 9)
        x = grade(s.img, dict(exposure=1.55, sat=.66, redsat=1.2, knee=1.0, glow=.8, shadows=(.92, .98, 1.08), lights=(1.02, 1, .96), vignette=.6), t)
    if now < 1:  # the room as it was
        past = memory(t)
        x = past * (1 - now) + x * now
    return x * smooth(0, .9, T)


def memory(t):
    """The 1939 kitchen from exactly where the 1945 shot begins."""
    img, iz, m, f = view('home', 1.0, t, dict(lamp=1.12, dusk=1.25, radio=1.6 + .3 * wobble(t, 2, .8)))
    s = Scene(img, iz, m, f, t)
    s.fog(rgb('#c98d50') * .12, .022, noise=.5, scale=.12, sky=0)
    s.focus(2.3, .010, 9)
    return grade(s.img, dict(exposure=2.0, sat=.7, knee=.9, glow=1.2, shadows=(.9, .97, 1.06), lights=(1.04, 1, .92), vignette=.85), t)


def sun_at(s, d):
    q = np.asarray(d) @ s.m[:3, :3]
    z = max(q[2], .05)
    return q[0] / z * s.f + W / 2, q[1] / z * s.f + H / 2


def breeze(K, t):
    """Poppies nod in the wind: the higher the flower, the further it moves."""
    if K.get('points') is None:
        h, w = K['z'].shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        z = np.minimum(K['z'], 80)
        X = np.stack([(x - (w - 1) / 2) / K['f'] * z, (y - (h - 1) / 2) / K['f'] * z, z], -1) @ K['m'][:3, :3].T.astype(np.float32) + K['m'][:3, 3].astype(np.float32)
        K['points'] = X
        K['hot'] = np.where(K['idx'] == 1, np.clip(X[..., 2], 0, .7) ** 1.5, 0).astype(np.float32)
    X = K['points']
    a = np.sin(X[..., 0] * 1.1 + X[..., 1] * .7 - t * 1.7) * .6 + np.sin(X[..., 0] * 2.7 - t * 2.9 + X[..., 1]) * .3 + .3
    out = np.zeros_like(X)
    out[..., 0], out[..., 1] = K['hot'] * a * .11, K['hot'] * np.sin(X[..., 0] * 1.9 - t * 2.1) * .05
    return out


def field(t):
    T = t - SHOTS['field']['start']
    s = begin('field', t, dict(sun=1.0, sky=1.0), breeze)
    s.fog(rgb('#ffcf9a') * .95, .011, start=6, noise=.7, scale=.02, wind=(.008, .0), sky=.0)
    s.fog(rgb('#ffdcb4') * 1.0, .055, start=5, noise=1.0, scale=.03, wind=(.012, .0), ceiling=.5, top=.7, sky=0)  # mist lying between the rows
    sun = sun_at(s, (.36, 1, .2))
    bright = np.minimum(s.img @ np.array([.3, .5, .2], np.float32), 3) * (s.depth > 60)
    s.rays(bright, sun, rgb('#ffd29a'), .08, .8)
    d2 = ((s.x - sun[0]) ** 2 + (s.y - sun[1]) ** 2) / W ** 2
    s.img = s.img + (np.exp(-d2 / .0009) * 5 * (s.depth > 300) + np.exp(-d2 / .02) * .5 + np.exp(-d2 / .16) * .06)[..., None] * rgb('#ffc98c')
    specks(s, 61, 420, (-4, -1.5, .1), (4.5, 9, 2.2), (.10, -.04, .02), .0014, rgb('#ffdca6') * 1.3, swirl=.16, speed=.5, twinkle=.7, blur=.007, focus=3)
    P, R = cloud(62, 34, (-5, -.8, .1), (3, 7, 2.6))  # a few loose petals
    lo, hi = (-5, -.8, .02), (4.5, 7, 2.6)
    a, b = drift(P, R, t, (.55, -.12, -.13), lo, hi, .2, 1.4), drift(P, R, t + .012, (.55, -.12, -.13), lo, hi, .2, 1.4)
    b = np.where(np.abs(b - a) > .5, a, b)
    s.specks(a, b, .011 * (.4 + .6 * np.abs(np.sin(t * 3 * (.5 + R[:, 1]) + 6 * R[:, 2]))), rgb('#c3170f') * .9, 1.0, blur=.006, focus=3)
    p = progress('field', t)
    s.focus(1.9 + 2.2 * p + 5 * smooth(.45, .9, p), .010 * (1 - .5 * p), 9)
    x = grade(s.img, dict(exposure=.90, sat=.84, knee=.95, glow=1.0, shadows=(.93, .98, 1.08), lights=(1.03, 1, .95), vignette=.5), t)
    return x * (1 - smooth(10.6, 11.4, T))


PICTURES = dict(home=home, platform=platform, blitz=blitz, winter=winter, candles=candles, ruin=ruin, field=field)


def picture(t):
    """The finished picture at a moment, before captions. Where two shots overlap they dissolve."""
    on = [n for n, s in SHOTS.items() if s['start'] <= t < s['end']]
    x = PICTURES[on[0]](t)
    if on[0] == 'home':
        x = x * smooth(0, 1.4, t)
    if len(on) == 2:
        a, b = SHOTS[on[1]]['start'], SHOTS[on[0]]['end']
        k = smooth(a, b, t)
        x = x * (1 - k) + PICTURES[on[1]](t) * k
    return x
