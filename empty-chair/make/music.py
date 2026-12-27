"""Writes the score and every sound from scratch, timed to the picture: python music.py OUT.wav

A plain piano tune in D minor returns in each place, changed by what has happened, and resolves to D major at the end.
"""
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

from timeline import RETURN, SECONDS, SHOTS

if len(sys.argv) != 2:
    sys.exit(__doc__)

SR = 48000
TAU = 2 * np.pi
N = int(SR * SECONDS)
rng = np.random.default_rng(39)
dry, wet = np.zeros((N, 2)), np.zeros((N, 2))  # wet goes to the hall reverb
AT = {name: s['start'] for name, s in SHOTS.items()}


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def times(length):
    return np.arange(int(length * SR)) / SR


def add(sound, at, gain=1.0, pan=0.0, send=.4):
    i = int(at * SR)
    if i < 0:
        sound, i = sound[-i:], 0
    sound = sound[:max(0, N - i)] * gain
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    pair = np.stack([sound * np.cos(a), sound * np.sin(a)], 1)
    dry[i:i + len(sound)] += pair
    wet[i:i + len(sound)] += pair * send


def band(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def low(x, f, order=2):
    return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)


def hiss(length):
    return rng.normal(0, 1, int(length * SR))


def env(t, length, attack, release):
    """Loudness over time: up at the start, down at the end."""
    return np.clip(t / attack, 0, 1) ** 1.4 * np.clip((length - t) / release, 0, 1) ** 1.4


def saw(pitch, start=0.0):
    """A bright buzzing wave that follows a changing pitch."""
    return 2 * ((np.cumsum(pitch) / SR + start) % 1) - 1


# ---------- instruments ----------
def piano(note, at, gain, length, soft=1.0, send=.55):
    """Struck string: slightly sharp overtones that fade at their own rates, two strings a hair apart, felt on the hammer."""
    t = times(length)
    f = hz(note)
    x = np.zeros(len(t))
    for k in range(1, 15):
        fk = f * k * np.sqrt(1 + .00035 * k * k)
        if fk > 9000:
            break
        a = np.exp(-k * (.34 + .22 * soft)) * (1 - .6 * (k % 7 == 0)) * 1.7
        decay = .55 + .16 * k + f / 900
        phase = rng.random() * 6.28
        pair = np.sin(TAU * fk * t + phase) + .7 * np.sin(TAU * fk * 1.0009 * t + phase * 2)
        x += a * pair * (.72 * np.exp(-t * decay * 1.7) + .28 * np.exp(-t * decay * .45))
    x *= np.clip(t / .006, 0, 1) * np.clip((length - t) / .5, 0, 1)
    x += band(hiss(length), 180, 1400) * np.exp(-t * 55) * .035
    add(x, at, gain * .16, (note - 62) / 40, send)


def tune(notes, start, gain, length, **touch):
    """Piano notes, each given as (note, seconds after the start)."""
    for note, at in notes:
        piano(note, start + at, gain, length, **touch)


def strings(note, at, length, gain, attack=1.4, release=1.8, bright=1500, pan=0.0, send=.7):
    """A small section: seven players who never quite agree, breathing vibrato in late."""
    t = times(length)
    x = np.zeros(len(t))
    for _ in range(7):
        rate, depth = rng.uniform(4.6, 5.8), rng.uniform(.0022, .004)
        vib = depth * np.sin(TAU * rate * t + rng.random() * 6.3) * np.clip((t - .6) / 1.2, 0, 1)
        x += saw(hz(note) * 2 ** (rng.normal(0, 5) / 1200) * (1 + vib), rng.random())
    x = low(low(x, bright), bright * 1.8) + band(hiss(length), 1800, 5200) * .025
    add(x * env(t, length, attack, release), at, gain * .055, pan, send)


def cello(note, at, length, gain, attack=.35, release=.9, pan=-.12, bend=0.0):
    t = times(length)
    vib = .0052 * np.sin(TAU * 5.1 * t + 1) * np.clip((t - .45) / .8, 0, 1)
    glide = 2 ** (-bend * np.exp(-t * 14) / 12)
    x = saw(hz(note) * glide * (1 + vib))
    body = band(x, 90, 420) * 1.1 + band(x, 420, 1300) * .55 + band(x, 1300, 3200) * .20
    body += band(hiss(length), 1500, 4500) * .012  # the bow
    add(body * env(t, length, attack, release) * (1 + .1 * np.sin(TAU * 5.1 * t)), at, gain * .24, pan, .65)


def bell(note, at, gain, pan):
    t = times(6)
    parts = ((.5, .5, .5), (1, 1, .8), (1.19, .5, 1.1), (1.5, .35, 1.5), (2, .5, 1.6), (2.74, .25, 2.6), (3.76, .14, 4))  # pitch, gain, decay
    x = sum(a * np.sin(TAU * hz(note) * r * t) * np.exp(-t * d) for r, a, d in parts)
    add(x * np.clip(t / .003, 0, 1), at, gain * .12, pan, .9)


# ---------- sounds of each place ----------
def tick(at, gain, tone=2300, pan=.0, send=.3):
    t = times(.09)
    add((np.sin(TAU * tone * t) * .5 + band(hiss(.09), 1500, 7000)) * np.exp(-t * 95), at, gain, pan, send)


def thud(at, gain, pan=0.0, length=3.6):
    t = times(length)
    x = np.sin(TAU * (34 * t + 7 * (1 - np.exp(-t * 10)))) * np.exp(-t * 1.6)
    x += low(hiss(length), 210) * np.exp(-t * 2.1) * 5
    add(np.tanh(x * 1.5) * np.clip(t / .006, 0, 1), at, gain, pan, .6)


def wind(at, length, gain, lo=220, hi=900, attack=1.0, release=1.2, seed=0):
    t = times(length)
    n = hiss(length)
    a = .5 + .5 * np.sin(TAU * .13 * t + seed) * np.sin(TAU * .31 * t + seed * 2)
    x = band(n, lo, hi) * (1 - a) + band(n, lo * 1.9, hi * 1.9) * a * .8
    for p in (-.7, .7):
        add(np.roll(x, int(p * 900)) * (.35 + .65 * a) * env(t, length, attack, release), at, gain, p, .3)


def siren(at, length, gain):
    """Hand-cranked warning siren: rising and falling, heard over rooftops."""
    t = times(length)
    f = 235 + 215 * (.5 - .5 * np.cos(TAU * t / 4.3)) ** .8
    f *= np.clip(t / 1.6, .35, 1) ** .6
    ph = TAU * np.cumsum(f) / SR
    x = np.sin(ph) + .5 * np.sin(2 * ph) + .32 * np.sin(3 * ph) + .75 * np.sin(ph * 1.2) + .3 * np.sin(ph * 2.4)
    add(low(x, 1400) * env(t, length, 1.2, 2.2), at, gain, -.35, 1.1)


def crackle(at, length, gain):
    n = int(length * SR)
    x = np.zeros(n)
    for _ in range(int(length * 34)):
        i, k = rng.integers(0, n - 2400), rng.integers(200, 2000)
        x[i:i + k] += rng.normal(0, 1, k) * np.exp(-np.arange(k) / (k / 6)) * rng.random() ** 3
    t = times(length)
    roar = low(hiss(length), 260) * .55 * (1 + .4 * np.sin(t * 5) * np.sin(t * 3.1))
    add((band(x, 700, 6500) * 1.4 + roar) * env(t, length, .9, .3), at, gain, .4, .25)


def bird(at, gain, pan, base):
    for i in range(rng.integers(3, 7)):
        length = rng.uniform(.06, .15)
        t = times(length)
        f = base * rng.uniform(.85, 1.25) * (1 + rng.uniform(-.18, .25) * t / length + .03 * np.sin(TAU * 42 * t))
        chirp = np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * t / length) ** 1.5
        add(chirp, at + i * rng.uniform(.10, .17), gain * rng.uniform(.5, 1), pan, .5)


def steam(at, length, gain, pan):
    t = times(length)
    add(band(hiss(length), 900, 7000) * env(t, length, .25, length * .75), at, gain, pan, .3)


# ---------- 1939, the kitchen ----------
for i in range(18):
    tick(.45 + i * .5, .034 if i % 2 else .026, 2300 if i % 2 else 1850, -.5)
t = times(9.4)
dance = sum(np.sin(TAU * hz(n) * t + 3 * np.sin(TAU * 5.5 * t) * .02) * np.sin(np.pi * np.clip((t - a) / 1.1, 0, 1)) ** .7
            for n, a in ((69, .3), (72, 1.2), (77, 2.1), (76, 3.0), (72, 3.9), (74, 4.8), (69, 5.7), (70, 6.6)))
radio = band(np.tanh(dance * 1.5) * .5 + hiss(9.4) * .10, 420, 2100)  # a dance band, small and far away in the wireless
dip = 1 - .8 * np.exp(-((t - 7.6) / .35) ** 2)
add(radio * env(t, 9.4, 1.2, 1.4) * dip, 0, .036, -.3, .15)
for a, g in ((5.85, .10), (7.45, .17), (8.0, .13)):
    thud(a, g, .3)

tune(((74, 0), (77, .75), (76, 1.5), (74, 2.25), (69, 3.0), (70, 4.5), (74, 5.25), (72, 6.0), (69, 6.75)), 1.1, .60, 4.5)
tune(((50, 0), (57, .75), (62, 1.5), (46, 3.0), (53, 3.75), (58, 4.5), (45, 6.0), (52, 6.75)), 1.1, .36, 4.5)
strings(50, .6, 9, .30, 3, 2)
strings(57, 3, 7, .22, 3, 2)

# ---------- the platform ----------
P = AT['platform']
for a, L, g, pan in ((.2, 2.6, .055, -.5), (2.9, 2.2, .04, .5), (5.2, 2.6, .045, -.2)):
    steam(P + a, L, g, pan)
t = times(1.5)
for f in (622, 784, 932):  # the engine's whistle, a long way down the line
    x = np.sin(TAU * f * (1 - .03 * np.exp(-t * 9)) * t) + .3 * np.sin(TAU * 2 * f * t)
    add(x * env(t, 1.5, .08, .5) * (1 + .12 * np.sin(t * 60)), P + 5.9, .013, .5, 1.6)
for i in range(9):  # wheels begin to turn
    thud(P + 6.0 + sum(.52 * .93 ** k for k in range(i)), .05 + .008 * i, .2, .6)
for n, a in ((62, 0), (65, .75), (64, 1.5), (62, 2.25), (57, 3.0), (58, 4.5), (62, 5.25), (61, 6.0)):
    cello(n - 12, P + .7 + a, 1.5 if a != 3.0 else 2.0, .72, bend=.4 * (a > 0))
for ch, a, L in (((50, 57, 65), .3, 3.6), ((46, 58, 65), 3.3, 3.0), ((45, 57, 64), 6.0, 2.8)):
    for n in ch:
        strings(n, P + a, L + .8, .32)
for i, n in enumerate((74, 81, 77, 74, 76, 81, 77, 72, 74, 82, 77, 74)):
    piano(n, P + .7 + i * .55, .20, 3, soft=1.4)

# ---------- London ----------
B = AT['blitz']
siren(B - .2, 8.2, .048)
crackle(B + .1, 8.3, .10)
for a, g, p in ((1.9, .34, -.5), (4.7, .55, .4), (4.95, .3, -.3), (6.9, .48, .6)):
    thud(B + a, g, p)
t = times(8.3)
drone = sum(np.sin(TAU * f * t + 2 * np.sin(TAU * r * t)) for f, r in ((55, .9), (58.5, 1.1), (110.6, 1.3)))
add(low(np.tanh(drone), 300) * env(t, 8.3, 2.5, .5), B, .055, .1, .3)  # engines overhead
for i in range(15):  # low strings pushing forward
    strings((38, 38, 41, 38, 46, 45)[i // 3 % 6], B + .5 + i * .52, .62, .40 + .035 * i, .03, .3, 900)
for n, a, L in ((62, .5, 2.3), (65, 2.6, 2.2), (68, 4.6, 1.8), (69, 6.2, 2.2), (74, 6.2, 2.2)):
    strings(n, B + a, L + .5, .34 + .05 * a, .6, .4, 2200)
t = times(1.1)
add(band(hiss(1.1), 200, 4000) * (t / 1.1) ** 3, B + 7.35, .10, 0, .4)
W = AT['winter']
thud(W - .12, .95, 0, 4.5)

# ---------- Leningrad ----------
wind(W + .1, 8.6, .085, seed=1)
wind(W + .1, 8.6, .030, 900, 2600, seed=4)
for i in range(6):  # when the station had nothing to say, the city's radio sent out a metronome
    tick(W + 1.45 + i * 1.2, .085, 1250, .05, .9)
tune(((74, 1.4), (77, 2.9), (76, 4.4), (69, 5.9)), W, .30, 4, soft=1.7, send=1.0)
strings(81, W + 1.0, 7, .075, 2.5, 2, 3800)
strings(38, W + 1.0, 7.2, .28, 2, 2, 500)

# ---------- the candles ----------
C = AT['candles']
for n, a, L in ((50, .5, 2.6), (53, 2.7, 1.3), (52, 3.8, 1.3), (50, 4.9, 1.5), (45, 6.2, 2.7)):
    cello(n, C + a, L, 1.05, .5, 1.0, 0, .5 * (a > 1))
for ch, a, L in (((38, 53, 57), 2.4, 3.4), ((34, 53, 58), 4.8, 2.2), ((33, 52, 57, 61), 6.4, 2.4)):
    for n in ch:
        strings(n, C + a, L, .20, 1.2, 1.4, 800)
t = times(8.6)
add(band(hiss(8.6), 60, 240) * env(t, 8.6, 2, 2), C + .3, .03, 0, .4)

# ---------- 1945, the same kitchen ----------
K = AT['ruin']
for i in range(5):
    tick(K + .35 + i * .5, .034 * (1 - i * .12), 2300 if i % 2 else 1850, -.5)  # the clock, and then no clock
wind(K + 1.8, 8.2, .050, 160, 620, 1.6, 2, seed=2)
for a, g in ((3.3, .012), (5.4, .008), (7.3, .010)):
    x = band(hiss(.8), 1200, 6000) * np.exp(-times(.8) * 6)  # plaster falling
    add(x, K + a, g, .5, .5)
tune(((74, .5), (77, 1.25), (76, 2.0)), K, .46, 4.0)
tune(((74, 3.6), (69, 5.0), (70, 6.5), (74, 7.6)), K, .36, 5, soft=1.5, send=.95)
strings(50, K + RETURN, 6.8, .26, 2.6, 2)
strings(57, K + 4, 5.6, .20, 2.6, 2)
strings(58, K + 6.2, 3.6, .18, 1.6, 1.6)

# ---------- the cemetery ----------
G = AT['field']
for ch, a, L in (((38, 50, 57, 66), .9, 3.8), ((43, 50, 59, 67), 3.8, 3.0), ((45, 52, 61, 69), 5.9, 2.3), ((38, 50, 57, 66, 74), 7.4, 4.1)):
    for j, n in enumerate(ch):
        strings(n, G + a, L + .9, .36 + .04 * a, 1.3, 1.6, 1500 + 130 * a, (j - 2) * .25)
tune(((74, 1.3), (78, 2.05), (76, 2.8), (74, 3.55), (71, 4.3), (74, 5.05), (73, 5.9), (76, 6.6), (74, 7.5)), G, .58, 5)
tune(((50, 1.3), (57, 2.05), (43, 4.0), (50, 4.75), (45, 5.9), (38, 7.5), (50, 7.55), (62, 7.6), (66, 7.65)), G, .34, 5)
bell(62, G + 7.45, .30, .2)
wind(G + .4, 11, .014, 300, 1100, 2, 2.5, seed=3)
for i in range(13):
    bird(G + 1.0 + i * .74 + rng.uniform(-.2, .2), .011, rng.uniform(-.9, .9), rng.choice([2700, 3400, 4300]))

# A large, dark hall made from fading noise.
def echo():
    t = times(3.8)
    x = band(hiss(3.8), 140, 2600) * np.exp(-t * 1.5) + band(hiss(3.8), 2600, 7000) * .5 * np.exp(-t * 3.4)
    return x * np.clip(t / .025, 0, 1)


hall = np.stack([echo(), echo()], 1)  # left and right
hall /= np.sqrt((hall ** 2).sum(0))
out = dry + .42 * np.stack([fftconvolve(wet[:, c], hall[:, c])[:N] for c in range(2)], 1)
out -= np.stack([low(out[:, c], 24) for c in range(2)], 1)  # nothing too deep to hear
# Gentle levelling, so that quiet places can be heard and the loud ones do not hurt.
level = np.sqrt(np.maximum(low((out ** 2).mean(1), 1.2, 1), 1e-9))
out *= (np.maximum(level, .012) ** -.38)[:, None]
t = np.arange(N) / SR
out *= (np.clip(t / .6, 0, 1) * np.clip((SECONDS - t) / 1.6, 0, 1) ** 1.3)[:, None]
out = np.tanh(out / np.percentile(np.abs(out), 99.9) * .95)
out *= .84 / np.abs(out).max()
with wave.open(sys.argv[1], 'wb') as f:
    f.setnchannels(2)
    f.setsampwidth(2)
    f.setframerate(SR)
    f.writeframes((out * 32767).astype('<i2').tobytes())
