"""The air, weather and colour of each shot, added on top of the rendered views."""
import functools
import math

import numpy as np

from frame import H, W, Scene, blur, grade, noise_tile, rgb, sample, smooth, view, wobble
from timeline import RETURN, SHOTS, progress

PAPER = np.array([1, .97, .92], np.float32)  # the warm white that some shots fade from or to


@functools.cache
def cloud(seed, n, lo, hi):
    """n random points in a box, with six random numbers for each."""
    r = np.random.default_rng(seed)
    return r.uniform(lo, hi, (n, 3)), r.random((n, 6))


def drift(P, R, t, v, lo, hi, swirl, speed):
    """Moves points with the wind, wrapping them round inside their box."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    p = P + np.asarray(v) * t * (.6 + .8 * R[:, :1])
    p = lo + np.mod(p - lo, hi - lo)
    a = R[:, 1:4] * 6.283
    x = np.sin(t * speed * (.7 + R[:, 4]) + a[:, 0])
    y = np.sin(t * speed * (.6 + R[:, 5]) + a[:, 1])
    z = .5 * np.sin(t * speed * (.9 + R[:, 4]) + a[:, 2])
    return p + swirl * np.stack([x, y, z], 1)


def streak(P, R, t, shutter, *wind):
    """Drifting points when the shutter opens and when it closes."""
    a, b = drift(P, R, t, *wind), drift(P, R, t + shutter, *wind)
    return a, np.where(np.abs(b - a) > .5, a, b)  # a point that has just wrapped round stays still


def specks(s, seed, n, lo, hi, v, size, color, alpha=0, swirl=.1, speed=1.0, shutter=.018, twinkle=0, **lens):
    P, R = cloud(seed, n, lo, hi)
    a, b = streak(P, R, s.t, shutter, v, lo, hi, swirl, speed)
    k = 1 - twinkle + twinkle * np.sin(s.t * (1 + 3 * R[:, 3:4]) + 6.28 * R[:, 2:3]) ** 2
    s.specks(a, b, size * (.45 + 1.1 * R[:, 0] ** 2), color * k, alpha, **lens)


def begin(shot, t, gains, sway=None, along=None):
    """The rendered view at time t, or from a fixed point along the camera path."""
    return Scene(*view(shot, progress(shot, t) if along is None else along, t, gains, sway), t)


def light_from(s, most):
    """How bright each pixel is, up to a limit."""
    return np.minimum(s.img @ np.array([.3, .5, .2], np.float32), most)


def home(t):
    # The bulb dips now and then, as if something heavy were passing far away.
    dips = ((5.9, .5), (6.12, .35), (7.5, .75), (7.68, .55), (8.05, .8))
    dip = sum(math.exp(-((t - at) / .07) ** 2) * depth for at, depth in dips)
    lamp = (1.12 + .02 * wobble(t, 1)) * (1 - min(dip, .85))
    s = begin('home', t, dict(lamp=lamp, dusk=1.25, radio=1.6 + .35 * wobble(t, 2, .8)))
    steam = rgb('#ffd9a4')
    pot = np.array([-.09, .97, .92])
    for i in range(30):  # steam from the spout and the cups: many faint puffs that merge into one thread
        a = (t * .22 + i / 30) % 1
        x = .045 * a * math.sin(a * 7 - t * 1.1) + .05 * a + .012 * math.sin(i * 2.4)
        y = .03 * a * math.sin(a * 5 - t)
        opacity = .115 * math.sin(math.pi * a) ** .8
        s.puffs([(pot + np.array([x, y, .5 * a]), .03 + .12 * a, steam * .55, opacity, i + a * 1.5, i)], soft=1)
    for j, (cx, cy) in enumerate(((.5, .81), (-.5, .77), (.04, 1.08))):
        for i in range(16):
            a = (t * .2 + i / 16 + j * .37) % 1
            x = cx + .035 * a * math.sin(a * 7 + j * 2 - t) + .008 * math.sin(i * 2.4)
            opacity = .085 * math.sin(math.pi * a) ** .8
            s.puffs([((x, cy, .86 + .28 * a), .022 + .06 * a, steam * .5, opacity, i * 2 + a, i + j)], soft=1)
    specks(s, 1, 150, (-1.6, -.9, .7), (1.7, 2.2, 2.2), (.02, .01, -.012), .0011, rgb('#ffc98a') * .55,
           swirl=.05, speed=.5, twinkle=.7, blur=.004, focus=2.6)
    lamplit_air(s)
    s.focus(2.9 - .5 * progress('home', t), .010, 9)
    return grade(s.img, exposure=2.0, sat=.80, knee=.9, glow=1.0, shadows=(.86, .95, 1.12), lights=(1.04, 1, .92), vignette=.85)


def lamplit_air(s):
    s.fog(rgb('#c98d50') * .12, .022, noise=.5, scale=.12, sky=0)


def platform(t):
    s = begin('platform', t, dict(sun=.52, sky=1.2, train=1.1 + .05 * wobble(t, 3)))
    steam = rgb('#ffd8ae')
    T = t - SHOTS['platform']['start']
    items = []
    for i in range(26):  # steam rolling out from under the carriage
        a = (T * .13 + i / 26) % 1
        pos = (-7 + (i * 2.63) % 11 + 1.5 * a, 2.25 - 1.5 * a - .3 * math.sin(i), .12 + 1.0 * a ** 1.3)
        opacity = .42 * math.sin(math.pi * a) ** .8
        items.append((pos, .4 + 1.1 * a, steam * (.20 + .12 * a), opacity, i * 1.7 + a * .8 * (-1) ** i, i))
    s.puffs(items)
    veil = .8 * max(0, 1 - T / 2.2)  # a cloud across the lens as the shot opens
    s.puffs([((-2.6 + i * .5 - T * .25, -.9 + .2 * i, .5 + .12 * i + T * .25), 1.1, steam * .6, veil, i + T * .1, i) for i in range(5)])
    specks(s, 2, 520, (-5, -2.4, .1), (3.5, 2, 2.6), (.05, .02, .015), .0015, rgb('#ffdca8') * .9,
           swirl=.12, speed=.6, twinkle=.8, blur=.006, focus=2.7)
    s.fog(rgb('#f0bf88') * .22, .030, start=1.5, noise=.7, scale=.1)
    s.focus(3.0 - .6 * progress('platform', t), .009, 9)
    return grade(s.img, exposure=1.0, sat=.62, redsat=.86, knee=.95, glow=.9, shadows=(.88, .97, 1.08), lights=(1.04, 1, .93), vignette=.6)


def blitz(t):
    T = t - SHOTS['blitz']['start']
    bombs = ((1.9, .5), (4.7, .8), (4.95, .5), (6.9, .7))
    flash = sum(math.exp(-(T - at) * 6) * power for at, power in bombs if T >= at)
    f1, f2 = 1 + .22 * wobble(t, 4, 1.1), 1 + .26 * wobble(t, 9, 1.4)  # the flicker of the two fires
    s = begin('blitz', t, dict(fire=2.5 * f1 + flash * 2, fire2=2.7 * f2 + flash, moon=2.4 + flash * 1.5, sky=1.7 + flash * 2.5))
    deepen_scarf(s)
    s.fog(rgb('#b04e22') * (.17 * f1 + .16 * flash), .011, start=6, noise=.8, scale=.03, wind=(.02, .01), sky=.35)
    searchlights(s, T)
    s.puffs(smoke(T, f1, f2, flash) + fire(T), soft=.9)
    sparks(s, T)
    s.focus(5.2 if T > 2.4 else 3.6 + 1.6 * smooth(.6, 2.4, T), .006, 7)
    x = grade(s.img, exposure=1.55, sat=.84, knee=.7, glow=1.35, shadows=(.86, .98, 1.18), lights=(1.05, 1, .9), vignette=.75)
    x = x * smooth(0, .7, T)
    return x + (PAPER - x) * smooth(8.05, 8.45, T)


def deepen_scarf(s):
    """So close to the fire the scarf washes out to pink. This brings back its red."""
    x, y, z = s.world()
    near = (x > -.15) & (x < 1.25) & (y > 1.0) & (y < 2.45) & (z > .012)  # above the cobbles
    r, g, b = np.moveaxis(s.img, -1, 0)
    k = blur((near * np.clip((.4 - np.maximum(g, b) / (r + 1e-3)) / .06, 0, 1)).astype(np.float32), .8)[..., None]
    s.img = s.img * (1 + (np.array([.62, .3, .34], np.float32) - 1) * k)


def searchlights(s, T):
    # x, y, starting angle, speed, how steeply it points up
    lamps = ((-26, 66, .3, .21, 1.05), (14, 80, 2.2, -.17, 1.2), (34, 72, 3.6, .25, .95), (-6, 105, 5.0, -.2, 1.25), (-44, 90, 1.2, .16, .9))
    for i, (x, y, angle, speed, up) in enumerate(lamps):
        direction = (.75 * math.sin(angle + T * speed), -.12 + .1 * math.sin(T * .3 + i), up)
        s.beam((x, y, 0), direction, 1.0, rgb('#a9c4ea'), .115)


def smoke(T, f1, f2, flash):
    items = []
    for i in range(30):  # climbing out of the broken house
        a = (T * .075 + i / 30) % 1
        pos = (6.4 + math.sin(i * 7.3) * 1.3 - 5.5 * a * a, 9.6 + 1.6 * math.cos(i * 3.1) + 6 * a, 2.2 + 13 * a)
        color = rgb('#5a3526') * (.42 * f1 * (1 - a) ** 1.6 + .035 + .25 * flash)
        opacity = .78 * math.sin(math.pi * min(1, a * 1.15 + .06)) ** .7
        items.append((pos, 1.5 + 4.2 * a, color, opacity, i * 2.1 + a * .7 * (-1) ** i, i))
    for i in range(18):  # and drifting across the far end of the street
        a = (T * .03 + i / 18) % 1
        pos = (-24 + 48 * a, 58 + (i * 5) % 22, 5 + 6 * math.sin(i) + 6 * a)
        items.append((pos, 9, rgb('#8a3f22') * (.17 * f2 + .18 * flash), .4 * math.sin(math.pi * a), i + a, i))
    return items


def fire(T):
    """Tongues of flame inside the house, each a chain of small licks that narrow as they climb."""
    items = []
    for i in range(90):
        a = (T * (.8 + .5 * ((i * .37) % 1)) + i * .618) % 1
        k = i % 9
        x = 5.0 + .27 * k + .3 * math.sin(k * 4.7) + (.10 + .20 * a) * math.sin(T * 5 + k * 2 + a * 5) - .25 * a * a
        y = 9.0 + 2.2 * math.sin(k * 2.9)
        tall = 1.5 + 1.3 * abs(math.sin(k * 1.7))
        opacity = .62 * math.sin(math.pi * min(1, a + .15)) ** 1.1
        items.append(((x, y, .7 + tall * a), .40 * (1 - .72 * a), rgb('#ff6a1c') * (4.2 - 3.4 * a), opacity, i * 3 + a * 2, i))
    return items


def sparks(s, T):
    P, R = cloud(21, 620, (0, 0, 0), (1, 1, 1))
    age = np.mod(R[:, 0] + T * (.12 + .16 * R[:, 1]), 1)

    def at(q):
        x = 6.2 + (P[:, 0] - .5) * 4 - 9 * q ** 1.4 + .5 * np.sin(q * 9 + 6 * R[:, 2])
        y = 9.2 + (P[:, 1] - .5) * 5 - 5 * q * (R[:, 3] - .2) + .4 * np.sin(q * 11 + 6 * R[:, 4])
        return np.stack([x, y, 1.2 + 11 * q * (.35 + R[:, 5])], 1)
    k = np.sin(math.pi * np.clip(age * 1.1, 0, 1)) ** .6 * (.6 + .4 * np.sin(s.t * 20 + 40 * R[:, 2]))
    s.specks(at(age), at(age + .006), .005 + .009 * R[:, 3], rgb('#ff6a1c') * 14 * k[:, None], blur=.004, focus=6)


def winter(t):
    T = t - SHOTS['winter']['start']
    s = begin('winter', t, dict(sun=1.0, sky=1.05, window=2.4 + .5 * wobble(t, 5, .7)))
    mist = rgb('#c9ccd6')
    s.fog(mist * .62, .0085, start=6, noise=.7, scale=.03, wind=(.05, 0), sky=.3)
    s.fog(mist * .8, .035, start=4, noise=1.0, scale=.12, wind=(.22, 0), ceiling=.35, top=.3)  # snow blowing along the ground
    white = rgb('#e8ecf4')
    specks(s, 31, 2600, (-9, 2.5, 0), (9, 34, 12), (1.5, -.9, -1.25), .016, white * .85, .85,
           swirl=.25, speed=.9, shutter=.02, blur=.004, focus=6)
    specks(s, 32, 900, (-3, -.9, .2), (3.4, 4, 3.4), (1.1, -.5, -.95), .0052, white * .9, .8,
           swirl=.14, speed=1.1, shutter=.02, blur=.011, focus=4.2)
    s.focus(4.4, .009, 8)
    x = grade(s.img, exposure=1.0, sat=.62, redsat=1.1, knee=.9, glow=.8, shadows=(.88, .98, 1.14), lights=(1.02, 1, .97), vignette=.55)
    x = x + (PAPER - x) * (1 - smooth(0, .9, T))
    return x * (1 - smooth(7.2, 7.95, T))


def world_points(K):
    """Where each pixel of a key view is in the world."""
    h, w, f, m = K['h'], K['w'], K['f'], K['m'].astype(np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    z = np.minimum(K['z'], 80)
    return np.stack([(x - (w - 1) / 2) / f * z, (y - (h - 1) / 2) / f * z, z], -1) @ m[:3, :3].T + m[:3, 3]


def flames(K, t):
    """Every flame leans a little as air moves through the field."""
    if 'points' not in K:
        K['points'] = world_points(K)
        K['hot'] = (smooth(6, 14, K['groups']['flames'][..., 0]) * (K['idx'] == 2)).astype(np.float32)
    X, hot = K['points'], K['hot']
    slow = sample(noise_tile(13), X[..., 0] * .05 + t * .09, X[..., 1] * .05 + t * .05) - .5
    quick = sample(noise_tile(14), X[..., 0] * .31 + t * .9, X[..., 1] * .31) - .5
    return np.stack([hot * (slow * .026 + quick * .010), np.zeros_like(hot), hot * quick * .006], -1)


def candles(t):
    T = t - SHOTS['candles']['start']
    s = begin('candles', t, dict(flames=1.0, night=1.5), flames)
    x, y, _ = s.world()
    # Light comes up from the nearest candles outwards; a slow breath of air passes over them.
    lit = smooth(0, 1, (T * 13 - np.hypot(x, y) + 2) / 9) * (s.depth < 390)
    slow = sample(noise_tile(13), x * .035 + t * .05, y * .035 + t * .03)
    quick = sample(noise_tile(14), x * .31 + t * .8, y * .31)
    breath = .74 + .62 * slow + .22 * (quick - .5)
    s.img = s.img * (lit * breath)[..., None]
    s.fog(rgb('#5b3211') * .10 * float(smooth(1, 4, T)), .035, start=1, noise=.7, scale=.05, sky=0)
    s.fog(rgb('#04060c'), .040, start=7, noise=0, sky=0)
    line = horizon(s)
    glow = np.exp(-((s.y - line) / 130.0) ** 2) * (s.y < line + 40)
    s.img = s.img + glow[..., None] * rgb('#c8691f') * .10 * float(smooth(1.5, 4.5, T))
    embers(s, T)
    s.focus(2.0 + 1.4 * progress('candles', t), .011, 11)
    x = grade(s.img, exposure=.60, sat=.86, knee=.75, glow=1.35, shadows=(.9, .97, 1.15), lights=(1.02, 1, .95), vignette=.6)
    return x * (1 - smooth(8.7, 9.35, T))


def embers(s, T):
    P, R = cloud(41, 260, (-4, .5, .2), (4, 13, .3))
    age = np.mod(R[:, 0] + T * .07 * (.6 + R[:, 1]), 1)

    def at(q):
        return P + np.stack([.3 * np.sin(q * 7 + 6 * R[:, 2]), .2 * np.sin(q * 5 + 6 * R[:, 3]), 3.0 * q], 1)
    k = np.sin(math.pi * age) * smooth(1.5, 4, T)
    s.specks(at(age), at(age + .002), .0035, rgb('#ff9a40') * 3.2 * k[:, None], blur=.006, focus=3)


def horizon(s):
    """How far down the picture the horizon is, in pixels."""
    f = s.m[:3, 2]  # forward
    return (H - 1) / 2 + s.f * f[2] / math.hypot(f[0], f[1])


def ruin(t):
    T = t - SHOTS['ruin']['start']
    now = smooth(1.3, RETURN, T)
    x = 0
    if now > 0:
        s = begin('ruin', t, dict(sun=1.0, sky=1.0))
        s.fog(rgb('#d9cfc0') * .34, .026, start=1, noise=.8, scale=.14, wind=(.03, .01), sky=0)
        s.fog(rgb('#d5cdc0') * .85, .012, start=5, noise=.5, sky=.15)
        opening = light_from(s, 2.5) * (s.depth > 5.2)
        s.rays(opening, sun_at(s, (.62, 1.35, .86)), rgb('#ffe2b8'), .15, .72)
        specks(s, 51, 420, (-1.5, -1.6, .1), (2.4, 2.8, 2.6), (-.02, -.03, -.03), .0012, rgb('#ffe6c0') * 1.1,
               swirl=.09, speed=.45, twinkle=.8, blur=.005, focus=2.5)
        s.focus(2.3 + .8 * progress('ruin', t), .010, 9)
        x = grade(s.img, exposure=1.55, sat=.66, redsat=1.2, knee=1.0, glow=.8, shadows=(.92, .98, 1.08), lights=(1.02, 1, .96), vignette=.6)
    if now < 1:  # the room as it was
        x = memory(t) * (1 - now) + x * now
    return x * smooth(0, .9, T)


def memory(t):
    """The 1939 kitchen from exactly where the 1945 shot begins."""
    s = begin('home', t, dict(lamp=1.12, dusk=1.25, radio=1.6 + .3 * wobble(t, 2, .8)), along=1.0)
    lamplit_air(s)
    s.focus(2.3, .010, 9)
    return grade(s.img, exposure=2.0, sat=.7, knee=.9, glow=1.2, shadows=(.9, .97, 1.06), lights=(1.04, 1, .92), vignette=.85)


def sun_at(s, direction):
    """Where the sun is in the picture, in pixels."""
    q = np.asarray(direction) @ s.m[:3, :3]
    z = max(q[2], .05)
    return q[0] / z * s.f + W / 2, q[1] / z * s.f + H / 2


def breeze(K, t):
    """Poppies nod in the wind: the higher the flower, the further it moves."""
    if 'points' not in K:
        K['points'] = world_points(K)
        K['loose'] = np.where(K['idx'] == 1, np.clip(K['points'][..., 2], 0, .7) ** 1.5, 0).astype(np.float32)
    x, y, loose = K['points'][..., 0], K['points'][..., 1], K['loose']
    along = np.sin(x * 1.1 + y * .7 - t * 1.7) * .6 + np.sin(x * 2.7 - t * 2.9 + y) * .3 + .3
    across = np.sin(x * 1.9 - t * 2.1)
    return np.stack([loose * along * .11, loose * across * .05, np.zeros_like(loose)], -1)


def field(t):
    T = t - SHOTS['field']['start']
    s = begin('field', t, dict(sun=1.0, sky=1.0), breeze)
    s.fog(rgb('#ffcf9a') * .95, .011, start=6, noise=.7, scale=.02, wind=(.008, 0), sky=0)
    s.fog(rgb('#ffdcb4'), .055, start=5, noise=1.0, scale=.03, wind=(.012, 0), ceiling=.5, top=.7, sky=0)  # mist lying between the rows
    sun = sun_at(s, (.36, 1, .2))
    s.rays(light_from(s, 3) * (s.depth > 60), sun, rgb('#ffd29a'), .08, .8)
    d2 = ((s.x - sun[0]) ** 2 + (s.y - sun[1]) ** 2) / W ** 2
    glare = np.exp(-d2 / .0009) * 5 * (s.depth > 300) + np.exp(-d2 / .02) * .5 + np.exp(-d2 / .16) * .06
    s.img = s.img + glare[..., None] * rgb('#ffc98c')
    specks(s, 61, 420, (-4, -1.5, .1), (4.5, 9, 2.2), (.10, -.04, .02), .0014, rgb('#ffdca6') * 1.3,
           swirl=.16, speed=.5, twinkle=.7, blur=.007, focus=3)
    petals(s)
    p = progress('field', t)
    s.focus(1.9 + 2.2 * p + 5 * smooth(.45, .9, p), .010 * (1 - .5 * p), 9)
    x = grade(s.img, exposure=.90, sat=.84, knee=.95, glow=1.0, shadows=(.93, .98, 1.08), lights=(1.03, 1, .95), vignette=.5)
    return x * (1 - smooth(10.6, 11.4, T))


def petals(s):
    """A few loose petals, turning as they fall."""
    P, R = cloud(62, 34, (-5, -.8, .1), (3, 7, 2.6))
    a, b = streak(P, R, s.t, .012, (.55, -.12, -.13), (-5, -.8, .02), (4.5, 7, 2.6), .2, 1.4)
    size = .011 * (.4 + .6 * np.abs(np.sin(s.t * 3 * (.5 + R[:, 1]) + 6 * R[:, 2])))
    s.specks(a, b, size, rgb('#c3170f') * .9, 1.0, blur=.006, focus=3)


PICTURES = dict(home=home, platform=platform, blitz=blitz, winter=winter, candles=candles, ruin=ruin, field=field)


def picture(t):
    """The finished picture at a moment, before captions. Where two shots overlap they dissolve."""
    first, *second = [name for name, shot in SHOTS.items() if shot['start'] <= t < shot['end']]
    x = PICTURES[first](t)
    if first == 'home':
        x = x * smooth(0, 1.4, t)
    for name in second:
        k = smooth(SHOTS[name]['start'], SHOTS[first]['end'], t)
        x = x * (1 - k) + PICTURES[name](t) * k
    return x
