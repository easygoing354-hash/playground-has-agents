"""Shots 3 and 4: London in the Blitz, and Leningrad in the winter of the siege."""
from mathutils import noise

from props import *


def facade(w, floors, fh, wall, trim, glassm, bays, door=True, arch_=True, lit=None, seed=0, sills=None, snow=None, depth=6, cut=None):
    """A house front in the XZ plane facing -Y, bottom left at the origin."""
    rnd = random.Random(seed)
    o, holes = [], []
    H = floors * fh + .5
    bw = w / bays
    ww, wh = bw * .42, fh * .56
    for i in range(bays):
        cx = (i + .5) * bw
        for j in range(floors):
            z = j * fh + fh * .3
            isdoor = door and j == 0 and i == 0
            hh = fh * .82 if isdoor else wh
            z0 = .02 if isdoor else z
            if cut and z0 + hh > cut(cx) - .15:
                continue
            holes.append(arch(cx, z0, ww, hh, 10) if arch_ and j == 0 else rect(cx - ww / 2, z0, cx + ww / 2, z0 + hh))
            gm = glassm
            if lit and rnd.random() < lit[1]:
                gm = lit[0]
            if not cut:
                g = box(cx, .22, z0, ww, .02, hh, wood('#2f3b34', '#161d19', .5) if isdoor else gm)
                if not isdoor:
                    o.append(box(cx, .19, z0, .035, .03, hh, trim))
                    o.append(box(cx, .19, z0 + hh * .48, ww, .03, .04, trim))
                o.append(g)
            if not isdoor:
                o.append(box(cx, -.06, z0 - .1, ww + .2, .2, .08, trim, .006))
                if snow:
                    o.append(box(cx, -.07, z0 - .025, ww + .2, .19, .06, snow, .028))
                if j:
                    o.append(box(cx, -.03, z0 + hh + .02, ww + .16, .1, .12, trim, .006))
                    if snow:
                        o.append(box(cx, -.04, z0 + hh + .135, ww + .16, .1, .035, snow, .016))
    top = [(w, H), (0, H)] if not cut else [(w * k / 24, min(H, cut(w * k / 24))) for k in range(24, -1, -1)]
    o.append(shape([[(0, 0), (w, 0), *top], *holes], .3, wall, (0, .15, 0), (math.pi / 2, 0, 0)))
    if not cut:
        o.append(box(w / 2, -.08, H - .22, w, .34, .16, trim, .01))
        o.append(box(w / 2, -.02, H - .5, w, .14, .08, trim, .006))
        o.append(box(w / 2, -.02, fh + .02, w, .12, .12, trim, .006))
        if snow:
            o.append(box(w / 2, -.08, H - .06, w, .36, .1, snow, .045))
        o.append(box(w / 2, depth / 2 + .3, 0, w, depth, H - .02, wall))
    return o, H


def roof(w, H, m, brick, depth=6, chim=True, snow=None):
    mm = snow or m
    v = [(0, -.1, H), (w, -.1, H), (w, depth / 2, H + 1.5), (0, depth / 2, H + 1.5), (0, depth, H), (w, depth, H)]
    o = [mesh('roof', v, [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], mm)]
    if chim:
        o.append(box(w - .4, depth / 2 - .6, H + .5, .55, 1.1, 1.9, brick, .01))
        for k in (-.3, 0, .3):
            o.append(cyl(w - .4, depth / 2 - .6 + k, H + 2.4, .1, .4, mat('pot', '#7a4a35', .9), 14, r2=.08))
            if snow:
                pass
        if snow:
            o.append(box(w - .4, depth / 2 - .6, H + 2.38, .6, 1.15, .1, snow, .045))
    return o


def cobbles(x0, x1, y0, y1, m):
    """Worn granite setts: one large patch of uneven stones, repeated."""
    rnd = random.Random(1)
    v, f = [], []
    nx, ny, sx, sy, n = 16, 36, .2, .125, 9
    for j in range(ny):
        for i in range(nx):
            cx, cy = (i + .5 * (j % 2)) * sx + rnd.uniform(-.006, .006), j * sy + rnd.uniform(-.004, .004)
            a, b = sx * rnd.uniform(.44, .485), sy * rnd.uniform(.43, .48)
            turn, high, tipx, tipy = rnd.uniform(-.05, .05), rnd.uniform(-.007, .007), rnd.uniform(-.05, .05), rnd.uniform(-.06, .06)
            seed = Vector((rnd.uniform(0, 99), rnd.uniform(0, 99), 0))
            k = len(v)
            for q in range(n):
                for p in range(n):
                    u, w = (math.sin(math.pi / 2 * (c / (n - 1) * 2 - 1)) for c in (p, q))  # points gather at the edges, where it bends
                    side = max(0, 1 - abs(u) ** 5) ** .35 * max(0, 1 - abs(w) ** 5) ** .35
                    r = 1 - .12 * abs(u * w) ** 3  # corners knocked off
                    x, y = u * a * r, w * b * r
                    z = high - .05 * (1 - side) + x * tipx + y * tipy + .004 * noise.noise(seed + Vector((x * 22, y * 22, 0)))
                    v.append((cx + x - y * turn, cy + y + x * turn, z))
            f += [(k + q * n + p, k + q * n + p + 1, k + q * n + n + p + 1, k + q * n + n + p) for q in range(n - 1) for p in range(n - 1)]
    t = mesh('setts', v, f, m, True)
    W, D = nx * sx, ny * sy
    for i in range(int((x1 - x0) / W) + 1):
        for j in range(int((y1 - y0) / D) + 1):
            copy(t, (x0 + i * W, y0 + j * D, 0))
    t.location = (x0, y0 - D, 0)


def place(objs, loc, side):
    """Turn a front so that it lines the left (-1) or right (1) of a street running along +Y."""
    return group(objs, loc, side * -math.pi / 2)


def dome(loc, k, m):
    x, y, z = loc
    lathe([(8 * k, 0), (8 * k, 9 * k), (8.4 * k, 9.2 * k), (8.4 * k, 10 * k), (7.4 * k, 10.2 * k), (7.3 * k, 13 * k), (7.6 * k, 13.2 * k)]
          + [(7.2 * k * math.cos(a), 13.4 * k + 8 * k * math.sin(a)) for a in [math.pi / 2 * i / 24 * .93 for i in range(25)]]
          + [(1.1 * k, 21.4 * k), (1.1 * k, 24 * k), (1.4 * k, 24.1 * k), (.9 * k, 25.2 * k), (.25 * k, 26 * k), (.12 * k, 28.5 * k), (0, 28.6 * k)], m, 64, loc)
    for i in range(32):
        a = 2 * math.pi * i / 32
        cyl(x + 8.9 * k * math.cos(a), y + 8.9 * k * math.sin(a), z + 1 * k, .42 * k, 8 * k, m, 10)
    lathe([(9.6 * k, 9 * k), (9.6 * k, 10 * k), (8 * k, 10.1 * k)], m, 64, loc)
    for sx in (-1, 1):
        box(x + sx * 15 * k, y - 9 * k, z, 5 * k, 5 * k, 14 * k, m)
        lathe([(2.2 * k, 0), (2.2 * k, 4 * k), (1.7 * k, 5 * k), (.6 * k, 7 * k), (.1 * k, 8.5 * k), (0, 8.6 * k)], m, 24, (x + sx * 15 * k, y - 9 * k, z + 14 * k))
    box(x, y, z, 36 * k, 14 * k, 8 * k, m)


def blitz():
    s = bpy.context.scene
    bricks = [mat('b%d' % i, c, .88, bump=.6, bscale=24, var=.45, vscale=2) for i, c in enumerate(('#6b4234', '#5d4a3e', '#74564a'))]
    trim = mat('trim', '#8f8777', .8, bump=.3, bscale=20, var=.4)
    glassm = mat('win', '#0a0e16', .08, coat=1)
    slate = mat('slate', '#2c3038', .6, bump=.4, bscale=30)
    sett = mat('sett', '#3b3b3f', .36, var=.45, vscale=5, coat=.12, bump=.45, bscale=70)
    kerb = mat('kerb', '#5d5b58', .5, bump=.3, bscale=20, var=.3)
    cobbles(-3.2, 3.2, -4, 42, sett)
    box(0, 20, -.18, 14, 60, .16, mat('grit', '#1b1813', .7, bump=.8, bscale=120, var=.4, vscale=30))  # between the stones
    for sx in (-1, 1):
        for j in range(24):
            box(sx * 3.35, -4 + j * 2, -.06, .22, 1.985, .15, kerb, .015)
        for j in range(26):
            for i in range(2):
                box(sx * (3.95 + i * .95), -4 + j * 1.6, -.05, .94, 1.59, .12, kerb, .008)
    hw = 5.6
    cutw = lambda x: 5.4 + 2.2 * math.sin(x * 1.7 + 1) + 1.1 * math.sin(x * 5.3) + .5 * math.sin(x * 12) - .55 * x
    for side in (-1, 1):
        y = -4.5
        for i in range(8):
            w = hw
            hit = (side == 1 and i == 2) or (side == -1 and i == 5)
            o, H = facade(w, 3, 2.85, bricks[(i + side) % 3], trim, glassm, 3, seed=i * 7 + side, cut=cutw if hit else None)
            if not hit:
                o += roof(w, H, slate, bricks[i % 3])
            place(o, (side * 4.9, y + (w if side == 1 else 0), 0) if side == 1 else (side * 4.9, y, 0), side)
            y += w + .02
    # Inside and in front of the bombed houses
    rb = [bricks[0], bricks[2], trim, slate]
    heap = lambda x, y: 1.5 * math.exp(-((x - 5.0) / 1.9) ** 2 - ((y - 9.5) / 2.4) ** 2)
    rubble(2.4, 8.5, 5.6, 13.2, 900, rb, .3, 5, 0, heap)
    rubble(-3, 3, 1, 20, 170, rb, .07, 9)
    rubble(-8, -3, 23, 30, 260, rb, .4, 7, 0, lambda x, y: 1.2 * math.exp(-((x + 5) / 1.8) ** 2 - ((y - 26.5) / 2.4) ** 2))
    char = mat('char', '#120e0c', .8, bump=.5, bscale=20)
    rr = random.Random(12)
    for i in range(24):
        x, y = rr.uniform(4.2, 8), rr.uniform(6.5, 12.6)
        bar((x, y, heap(x, y)), (x + rr.uniform(-1.6, 1.6), y + rr.uniform(-1.6, 1.6), heap(x, y) + rr.uniform(.4, 2.6)), .06, char, seg=4)
    for z in (2.9, 5.7):
        for i in range(7):
            bar((5.2, 7 + i * .85, z), (9.5, 7 + i * .85 + rr.uniform(-.2, .2), z - rr.uniform(0, 1.2)), .06, char, seg=4)
    for (x, y, z, e, sz, g) in ((6.6, 9.6, 1.9, 1500, .7, 'fire'), (7.0, 11.6, 3.6, 700, .6, 'fire2'), (3.9, 7.4, 1.15, 260, .3, 'fire2'), (-6.6, 26.6, 2.6, 2200, .9, 'fire2'), (0, 62, 7, 26000, 6, 'fire')):
        l = light('POINT', (x, y, z), e, '#ff7a26', size=sz)
        l.lightgroup = g
        l.visible_camera = False
    # St Paul's stood above the smoke
    dome((-3.2, 118, -2), .98, mat('stone', '#4a4a52', .9))
    sil = mat('sil', '#17161c', 1)
    for i in range(26):
        rr = random.Random(i + 50)
        x = -46 + i * 3.7
        box(x, 74 + rr.uniform(-6, 10), -1, rr.uniform(3, 5.5), 4, rr.uniform(3.5, 7.5), sil)
        if i % 3 == 0:
            box(x + 1, 74, 4, .7, .7, 5, sil)
    # Sandbags and a lamp post, dark for the blackout
    bag = mat('bag', '#7c6c4c', .95, bump=.6, bscale=90, var=.3)
    for r in range(5):
        for i in range(7 - (r % 2)):
            b = ball(0, 0, 0, .2, bag, 20)
            b.location, b.scale, b.rotation_euler = (-4.15 + rr.uniform(-.02, .02) + .05 * (r % 2), 2.2 + i * .46 + .22 * (r % 2), .14 + r * .165), (.62, 1.2, .46), (0, 0, rr.uniform(-.1, .1))
    iron = mat('iron', '#1b211f', .45, bump=.15, bscale=40)
    for x, y in ((-3.6, 7.2), (3.62, 16.5), (-3.6, 25)):
        lathe([(.13, 0), (.13, .5), (.09, .6), (.05, .75), (.04, 3.2), (.07, 3.25), (.04, 3.3), (.03, 3.5)], iron, 20, (x, y, .07))
        bar((x - .28, y, 3.2), (x + .28, y, 3.2), .015, iron)
        lathe([(.09, 0), (.17, .34), (.19, .36), (.05, .52), (.02, .62), (0, .63)], mat('lantern', '#20262a', .15, coat=1), 6, (x, y, 3.55), smooth=False)
    # Barrage balloons
    bal = mat('balloon', '#5b606b', .6)
    for x, y, z, k in ((-17, 70, 32, 1), (15, 84, 38, 1), (30, 100, 33, 1), (-3, 96, 47, .9)):
        o = [lathe([(0, 0), (1.2, .4), (2.3, 1.6), (2.8, 3.6), (2.6, 6), (1.7, 8.6), (.6, 10.4), (0, 10.8)], bal, 32, rot=(math.pi / 2, 0, 0))]
        for a in (0, 2.1, 4.2):
            fin = ball(1.6 * math.sin(a), -9.6, 1.6 * math.cos(a), 1.0, bal, 20)
            fin.scale = (.9, 1.6, .9)
            o.append(fin)
        o.append(bar((0, -4, -2), (0, 0, -60), .035, iron, seg=5))
        group(o, (x, y, z), 1.2, scale=k)
    # The scarf, dropped in the road
    red = knit('#c0161c')
    pts = [(.05, 1.25, .035), (.25, 1.42, .05), (.42, 1.72, .04), (.35, 2.0, .06), (.62, 2.2, .045), (1.0, 2.18, .035)]
    scarf(pts, [(.8, -.5, .1), (.7, -.7, -.05), (1, -.1, .1), (1, .3, 0), (.2, 1, .1), (0, 1, 0)], red, .17, .02, 8)
    for loc, e, c, aim, sz, g in (((-14, -8, 22), 1900, '#6f8fd0', (0, 14, 0), 10, 'moon'), ((-1.6, -1.5, 3.2), 14, '#ffb27a', (.45, 1.8, 0), 1.2, 'fire')):
        l = light('AREA', loc, e * 5, c, aim=aim, size=sz)
        l.lightgroup = g

    def sky(n, co):
        zz = n('ShaderNodeSeparateXYZ', {'Vector': co}).outputs[2]
        t = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': co, 'Scale': (2, 2, 5)}).outputs[0], 'Scale': 1.6, 'Detail': 9, 'Roughness': .6})
        base = n.ramp(zz, [(0, col('#e0702a')[:3]), (.09, col('#8e3d22')[:3]), (.24, col('#33202c')[:3]), (.6, col('#0d1122')[:3])])
        return n.mix(n.ramp(t.outputs[0], [(.35, (0, 0, 0)), (.7, (.75, .75, .75))]), base, n.mix(n.ramp(zz, [(0, (1, 1, 1)), (.45, (0, 0, 0))]), col('#10131f'), col('#5a2a1c')))
    world(sky).inputs[1].default_value = .75
    s.world.lightgroup = 'sky'


def winter():
    s = bpy.context.scene

    def drift(n, b, co, rough=.7):
        t = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.1, 'Detail': 10, 'Roughness': .55})
        t2 = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 60, 'Detail': 3})
        h = n.math('ADD', n.math('MULTIPLY', t.outputs[0], 1.0), n.math('MULTIPLY', t2.outputs[0], .035))
        bn = n('ShaderNodeBump', {'Height': h, 'Strength': rough, 'Distance': .16})
        n.l.new(bn.outputs[0], b.inputs['Normal'])
    snow = mat('snow', '#dfe6ee', .75, sub=.12, fn=drift)
    settled = mat('settled', '#dfe6ee', .75, sub=.12, fn=lambda n, b, co: drift(n, b, co, .16))  # smoother, for the tram's edges
    walls = [mat('w%d' % i, c, .85, bump=.3, bscale=9, var=.4, vscale=.7) for i, c in enumerate(('#a8966c', '#96908a', '#94705f', '#8a928e'))]
    trim = mat('trim', '#cfc8b8', .75, bump=.2, bscale=20, var=.3)
    dark = mat('win', '#10151d', .12, coat=.8)
    lamp = mat('lamp', '#ffcf80', .5, emit='#ffab4a', es=3)
    # Ground: a trodden path between drifts
    v, f = [], []
    nx, ny = 150, 260
    for j in range(ny + 1):
        y = -6 + j * .26
        for i in range(nx + 1):
            x = -9.5 + i * 19 / nx
            px = .5 * math.sin(y * .16) + .15
            d = abs(x - px)
            z = .34 * (1 - math.exp(-(d / 1.15) ** 2)) + .55 * max(0, (abs(x) - 4.2) / 4) ** 1.2
            z += .09 * noise.noise((x * .5, y * .35, 0)) + .04 * noise.noise((x * 1.7, y * 1.5, 3)) + .012 * noise.noise((x * 7, y * 7, 9))
            v.append((x, y, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh('snowfield', v, f, snow, True)
    foot = [(.5 * math.sin((1.6 + i * .38) * .16) + .15 + (.11 if i % 2 else -.11) - .3, 1.6 + i * .38) for i in range(60)]
    fine_v, fine_f = [], []  # a finer strip of snow carries the prints and the sledge's runner marks
    ny2, nx2 = 900, 110
    for j in range(ny2 + 1):
        y = -3 + j * .024
        for i in range(nx2 + 1):
            u = i / nx2 * 2 - 1
            cx = .5 * math.sin(y * .16) + .15
            x = cx + u * 1.25
            d = abs(x - cx)
            z = .34 * (1 - math.exp(-(d / 1.15) ** 2)) + .09 * noise.noise((x * .5, y * .35, 0)) + .04 * noise.noise((x * 1.7, y * 1.5, 3)) + .012 * noise.noise((x * 7, y * 7, 9))
            z += .02 * (1 - abs(u) ** 8) - .06 * abs(u) ** 10
            for sx in (-.2, .2):
                if y < 3.35:  # the sledge has come this far
                    q = (x - cx - .18 - sx) / .022
                    z -= .03 * math.exp(-q * q) - .012 * math.exp(-(abs(q) - 2) ** 2)
            k = round((y - 1.6) / .38)
            for kk in (k - 1, k, k + 1):
                if 0 <= kk < 60:
                    fx, fy = foot[kk]
                    e = ((x - fx) / .055) ** 2 + ((y - fy) / .13) ** 2
                    if e < 6:
                        z -= .055 / (1 + e ** 3) - .012 * math.exp(-(e - 2.4) ** 2)
            fine_v.append((x, y, z))
    for j in range(ny2):
        for i in range(nx2):
            a = j * (nx2 + 1) + i
            fine_f.append((a, a + 1, a + nx2 + 2, a + nx2 + 1))
    mesh('path', fine_v, fine_f, snow, True)
    # Fronts on both sides
    for side in (-1, 1):
        y = -7
        for i in range(9):
            w = 7.2
            o, H = facade(w, 4, 3.3, walls[(i * 3 + (side > 0)) % 4], trim, dark, 4, door=False, seed=i * 5 + side, snow=snow, depth=7)
            for k in range(5):  # pilasters
                o.append(box(k * w / 4 + (.12 if k == 0 else -.12 if k == 4 else 0), -.05, 3.5, .28, .12, 9.4, trim, .01))
            o += roof(w, H, snow, walls[2], 7, i % 2 == 0, snow)
            place(o, (side * 8.4, y + (w if side == 1 else 0), .3), side)
            y += w + .02
    # One lit window
    b = box(8.33, 12.0, 8.0, .1, 1.0, 1.75, lamp)
    b.lightgroup = 'window'
    l = light('POINT', (7.6, 12.0, 8.7), 60, '#ffab4a', size=.4)
    l.lightgroup = 'window'
    # The Admiralty spire far off, dull under its camouflage
    sp = mat('spire', '#a39a78', .55, bump=.1, bscale=2)
    pale = mat('pale', '#b5ab8c', .9)
    box(2, 96, 0, 16, 9.5, 16, pale)
    group(facade(16, 4, 3.8, pale, trim, dark, 7, door=False, snow=snow, depth=1)[0], (-6, 90.6, .2))
    box(2, 96, 16, 10, 8, 8, pale)
    for i in range(6):
        cyl(2 - 4.4 + i * 1.76, 91.6, 16.2, .32, 6, trim, 12)
    box(2, 96, 24, 7, 7, 3, pale)
    lathe([(3.4, 27), (3.3, 29), (2.4, 30.5), (1.4, 32), (1.0, 33), (.06, 52), (0, 52.2)], sp, 8, (2, 96, 0), smooth=False)
    for i in range(14):
        rr = random.Random(i)
        x = -40 + i * 6
        if abs(x - 2) > 6:
            box(x, 88 + rr.uniform(0, 14), 0, 6.3, 6, rr.uniform(11, 17), walls[i % 4])
    # A tram, stopped where the power failed
    red = mat('tram', '#7d2f28', .45, coat=.3, bump=.12, bscale=9, var=.4)
    cream = mat('tcream', '#c2b28c', .5, coat=.2, var=.35)
    tx, ty = -3.9, 10.2
    T = [box(0, 0, .55, 2.2, 8.4, .95, red, .05), box(0, 0, 1.5, 2.16, 8.3, .12, cream, .02), box(0, 0, 2.55, 2.2, 8.4, .25, cream, .05), box(0, 0, 2.8, 1.9, 8.0, .2, cream, .08)]
    for sx in (-1, 1):
        for i in range(10):
            T.append(box(sx * 1.04, -4.05 + i * .9, 1.6, .07, .09, .97, cream, .008))
        T.append(box(sx * 1.0, 0, 1.6, .02, 8.2, .97, dark))
        T.append(box(sx * .95, 0, 1.6, .05, 8.2, .14, settled, .03))
    for i in range(4):
        T.append(box(-1.0 + i * .667, -4.12, 1.6, .07, .07, .97, cream, .008))
    T.append(box(0, -4.08, 1.6, 2.0, .02, .97, dark))
    T.append(cyl(0, -4.24, 1.08, .13, .08, mat('tl', '#8d8a80', .15, 1), 28, (math.pi / 2, 0, 0)))
    T.append(box(0, 0, 2.98, 2.0, 8.1, .2, settled, .09))
    T.append(box(0, 0, 0, 2.6, 8.8, .5, settled, .2))
    rnd = random.Random(8)
    for i in range(40):
        xx = rnd.uniform(-1.05, 1.05)
        L = rnd.uniform(.06, .3)
        T.append(lathe([(.012, 0), (.007, -L * .6), (0, -L)], mat('ice', '#cfe2f0', .05, trans=.7, coat=1), 8, (xx, -4.18, 2.56)))
    T += [bar((0, 1, 3.1), (0, -2.6, 5.4), .025, dark), bar((0, 1, 3.1), (0, 1, 3.4), .05, dark)]
    group(T, (tx, ty, .2), .05, (.0, .05))
    wire = mat('wire', '#1a1d22', .7)
    for x in (-3.9, 2.6):
        tube(smooth_path([(x, -8, 6), (x, 6, 5.6), (x + .5, 10, 4.2), (x, 22, 5.8), (x, 60, 6)], 60) if x < 0 else [(x, -8, 6), (x, 60, 6)], .014, wire, res=2)
    for y in (4, 19, 34, 49):
        tube(smooth_path([(-8.3, y, 7.4), (0, y, 6.05), (8.3, y, 7.4)], 20), .011, wire, res=2)
    tube(smooth_path([(-3.6, 9.5, 4.3), (-2.4, 8.2, 1.6), (-1.7, 7.0, .42), (-1.3, 6.2, .5)], 40), .014, wire, res=2)  # a broken wire
    # The sledge with its bucket and a bundle of wood
    pale_w = wood('#8b6a44', '#4d3820', .7)
    cx, cy = .5 * math.sin(3 * .16) + .33, 3.2
    S = []
    for sx in (-.2, .2):
        S.append(tube(smooth_path([(sx, -.42, .035), (sx, .3, .03), (sx, .46, .06), (sx, .54, .16), (sx, .5, .24)], 30), .016, pale_w))
        for yy in (-.3, 0, .28):
            S.append(bar((sx, yy, .04), (sx * .92, yy, .2), .012, pale_w))
    for i in range(5):
        S.append(box(-.18 + i * .09, -.02, .2, .075, .84, .016, pale_w, .003))
    S.append(bar((-.21, .5, .23), (.21, .5, .23), .014, pale_w))
    zinc = mat('zinc', '#8d949b', .35, .9, bump=.1, bscale=30)
    S.append(lathe([(.1, 0), (.14, .26), (.15, .262), (.146, .27), (.134, .262), (.1, .02)], zinc, 40, (0, .16, .216), cap=False))
    S.append(lathe([(0, .235), (.132, .235)], mat('ice2', '#c7dcea', .08, coat=1), 32, (0, .16, .216), cap=False))
    S.append(tube(smooth_path([(-.146, .16, .47), (-.13, .1, .56), (0, .06, .6), (.13, .1, .56), (.146, .16, .47)], 20), .005, zinc))
    rr = random.Random(5)
    for i in range(11):
        a, r = rr.uniform(0, 6.3), rr.uniform(0, .07)
        x, z = .09 * math.cos(a) * (i % 3 > 0), .26 + .05 * (i % 4)
        S.append(bar((-.2 + rr.uniform(-.03, .03), -.24 + x, z), (.2 + rr.uniform(-.03, .03), -.24 + x + rr.uniform(-.02, .02), z + rr.uniform(-.02, .02)), rr.uniform(.014, .024), pale_w, seg=9))
    group(S, (cx, cy, .03), -.06)
    tube(smooth_path([(cx - .2, cy + .5, .25), (cx - .3, cy + 1.0, .1), (cx - .1, cy + 1.5, .09), (cx + .1, cy + 1.75, .1)], 40), .007, mat('rope', '#a08c62', .95, bump=.5, bscale=200))
    scar = knit('#b3151b')
    pts = [(cx + .31, cy - .2, .1), (cx + .25, cy - .2, .22), (cx + .18, cy - .2, .41), (cx + .02, cy - .2, .485), (cx - .15, cy - .22, .42), (cx - .2, cy - .36, .27),
           (cx - .2, cy - .55, .1), (cx - .1, cy - .8, .075), (cx - .16, cy - 1.05, .08), (cx - .05, cy - 1.3, .08)]
    scarf(pts, [(.1, 1, 0)] * 4 + [(.5, .9, 0), (1, .2, 0), (1, 0, 0), (1, .2, 0), (1, -.2, 0), (1, .3, 0)], scar, .17, .01, 4, 170)
    l = light('SUN', (0, 0, 0), 5.5, '#ffcfa2', aim=(-.17, -1.0, -.2), size=.02)
    l.lightgroup = 'sun'

    def sky(n, co):
        zz = n('ShaderNodeSeparateXYZ', {'Vector': co}).outputs[2]
        t = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': co, 'Scale': (1, 1, 5)}).outputs[0], 'Scale': 2, 'Detail': 8})
        base = n.ramp(zz, [(0, col('#e9c3a6')[:3]), (.12, col('#c3b9c4')[:3]), (.4, col('#7f98b8')[:3]), (.9, col('#53709a')[:3])])
        return n.mix(n.ramp(t.outputs[0], [(.4, (0, 0, 0)), (.75, (.4, .4, .4))]), base, col('#dcd6da'))
    world(sky).inputs[1].default_value = 1.1
    s.world.lightgroup = 'sky'
