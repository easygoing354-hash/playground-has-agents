"""Shots 1 and 6: the same kitchen in 1939 and in 1945."""
from props import *


def wallpaper(ruined):
    def fn(n, b, co):
        s = n('ShaderNodeSeparateXYZ', {'Vector': co})
        u, up = s.outputs[0], s.outputs[1]  # walls are drawn flat, so Y is height
        stripe = n.math('LESS_THAN', n.math('FRACT', n.math('MULTIPLY', u, 5)), .5)
        cu = n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', u, 10)), .5)
        cv = n.math('SUBTRACT', n.math('FRACT', n.math('ADD', n.math('MULTIPLY', up, 6.5), n.math('MULTIPLY', stripe, .5))), .5)
        r = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', cu, cu), n.math('MULTIPLY', n.math('MULTIPLY', cv, cv), 2.2)))
        a = n.math('ARCTAN2', cv, cu)
        petal = n.math('LESS_THAN', r, n.math('ADD', .15, n.math('MULTIPLY', n.math('COSINE', n.math('MULTIPLY', a, 5)), .06)))
        base = n.mix(stripe, col('#b9a878'), col('#a99a6c'))
        c = n.mix(petal, base, col('#7d3b2c'))
        c = n.mix(n.math('LESS_THAN', r, .05), c, col('#d9b45c'))
        t = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.3, 'Detail': 9, 'Roughness': .66})
        c = n.mix(n.math('MULTIPLY', n.ramp(t.outputs[0], [(.35, (0, 0, 0)), (.75, (1, 1, 1))]), .75 if ruined else .3), c, col('#4e4636' if ruined else '#8a7a50'))
        if ruined:  # paper torn away to plaster
            t2 = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.7, 'Detail': 12, 'Roughness': .6, 'Distortion': .5})
            m = n.ramp(t2.outputs[0], [(.53, (0, 0, 0)), (.545, (1, 1, 1))])
            c = n.mix(m, c, col('#958d80'))
            bn = n('ShaderNodeBump', {'Height': m, 'Strength': .8, 'Distance': .01})
            n.l.new(bn.outputs[0], b.inputs['Normal'])
        n.l.new(c, b.inputs['Base Color'])
    return mat('wallpaper', '#b9a878', .85, fn=fn)


def dusted(color, rough=.6, amount=.8):
    """Something with plaster dust lying on its upward faces."""
    def fn(n, b, co):
        up = n('ShaderNodeSeparateXYZ', {'Vector': n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
        t = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 7, 'Detail': 8, 'Roughness': .7})
        k = n.math('MULTIPLY', n.ramp(n.math('ADD', up, n.math('MULTIPLY', n.math('SUBTRACT', t.outputs[0], .5), 1.1)), [(.25, (0, 0, 0)), (.8, (1, 1, 1))]), amount)
        n.l.new(n.mix(k, col(color), col('#a39c90')), b.inputs['Base Color'])
        bn = n('ShaderNodeBump', {'Height': t.outputs[0], 'Strength': .3, 'Distance': .006})
        n.l.new(bn.outputs[0], b.inputs['Normal'])
    return mat('dusted', color, rough, fn=fn)


def mug(x, y, z, m, rot=0):
    b = lathe([(.0, .004), (.03, .0), (.036, .006), (.04, .04), (.041, .082), (.037, .082), (.036, .04), (.03, .012), (0, .01)], m, 40, cap=False)
    h = tube([(.038, 0, .066), (.058, 0, .066), (.066, 0, .048), (.058, 0, .026), (.038, 0, .022)], .0052, m, res=5)
    tea = lathe([(0, .068), (.0365, .068)], mat('tea', '#5a2a10', .08), 32, cap=False)
    return group([b, h, tea], (x, y, z), rot)


def teapot(x, y, z, m, rot=0):
    b = lathe([(0, 0), (.05, 0), (.055, .008), (.085, .045), (.092, .08), (.075, .12), (.045, .138), (.047, .142), (.04, .15), (.02, .158), (.008, .163), (.012, .175), (.009, .186), (0, .19)], m, 56, cap=False)
    sp = tube(smooth_path([(.08, 0, .06), (.12, 0, .075), (.14, 0, .115), (.165, 0, .14)], 20), .014, m, taper=lambda t: 1.35 - .7 * t)
    hd = tube(smooth_path([(-.075, 0, .118), (-.125, 0, .125), (-.14, 0, .085), (-.115, 0, .045), (-.083, 0, .04)], 24), .008, m)
    return group([b, sp, hd], (x, y, z), rot)


def plate(x, y, z, m, r=.105):
    return lathe([(0, .004), (r * .6, .004), (r * .72, .012), (r, .02), (r, .024), (r * .7, .017), (r * .58, .009), (0, .009)], m, 48, (x, y, z), cap=False)


def horse(m, loc, rot, scale=1, mane=None):
    """A child's wooden pull-along horse."""
    body = [(-.09, .075), (-.075, .115), (-.02, .108), (.03, .112), (.055, .15), (.07, .185), (.082, .2), (.09, .188), (.125, .165), (.12, .148), (.09, .15), (.085, .11), (.082, .07), (.078, .02), (.055, .02), (.05, .062), (-.045, .062), (-.05, .02), (-.075, .02), (-.078, .06)]
    o = [shape([body], .024, m, rot=(math.pi / 2, 0, 0), bev=.004)]
    o.append(box(0, 0, .008, .22, .07, .012, m, .003))
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(cyl(sx * .08, sy * .044 - .005, .016, .02, .01, mane or m, 24, (math.pi / 2, 0, 0)))
    if mane:
        o.append(tube(smooth_path([(.03, 0, .115), (.055, 0, .158), (.075, 0, .205)], 10), .011, mane))
    return group(o, loc, rot, scale=scale)


def radio(x, y, z, rot, body, glow):
    w, h = .34, .3
    arch_ = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .55)] + [(w / 2 * math.cos(a), h * .55 + h * .45 * math.sin(a)) for a in [math.pi * i / 20 for i in range(1, 20)]] + [(-w / 2, h * .55)]
    o = [shape([arch_], .2, body, rot=(math.pi / 2, 0, 0), bev=.008)]
    cloth = mat('grille', '#8c7447', .95, bump=.6, bscale=160)
    o.append(shape([circ(0, h * .6, .095, 40)], .004, cloth, (0, -.11, 0), (math.pi / 2, 0, 0)))
    for i in (-2, -1, 0, 1, 2):
        k = math.sqrt(max(0, .1 ** 2 - (i * .036) ** 2))
        o.append(box(i * .036, -.114, h * .6 - k, .01, .01, 2 * k, body, .002))
    dial = shape([rect(-.075, .055, .075, .095)], .004, glow, (0, -.11, 0), (math.pi / 2, 0, 0))
    o.append(dial)
    o.append(box(.02, -.114, .056, .002, .003, .038, mat('needle', '#aa2010', .5)))
    kn = mat('knob', '#21130b', .3)
    o += [cyl(s * .115, -.108, .075, .016, .02, kn, 28, (math.pi / 2, 0, 0)) for s in (-1, 1)]
    return group(o, (x, y, z), rot), dial


def build(ruined=False):
    s = bpy.context.scene
    wallm = wallpaper(ruined)
    plaster = mat('plaster', '#8d8577' if ruined else '#a59a80', .9, bump=.4, bscale=9, var=.35)
    brick = dusted('#6d4032', .9, .75) if ruined else mat('brick', '#7a4433', .9, bump=.7, bscale=16, var=.5)
    dark = wood('#5b3420', '#2b170c', .38)
    pale = wood('#8a6238', '#4c2f17', .5)
    paint = mat('paint', '#41544a' if not ruined else '#5b625b', .55, bump=.15, bscale=14, var=.25)
    X, Y, H = 2.7, 2.9, 2.75
    # Floor boards
    fm = dusted('#4a2f1e', .7, .85) if ruined else wood('#74492b', '#38200f', .34, 1.1)
    rnd = random.Random(2)
    for i in range(38):
        x = -X + i * .145 + .07
        y = -3.6
        while y < Y:
            L = rnd.uniform(1.4, 2.6)
            box(x, y + L / 2, -.03 + rnd.uniform(-.0015, .0015), .141, L - .004, .03, fm, .003)
            y += L
    box(0, -.3, -.12, 6, 7, .05, dark)
    # Back wall with a window; in 1945 a shell has opened it up.
    wx, wz0, ww, wh = .95, .95, 1.15, 1.25
    if ruined:
        hole = [(.12, .62), (.3, .35), (.62, .42), (.8, .2), (1.15, .3), (1.5, .16), (1.82, .5), (1.98, .82), (1.86, 1.15), (2.1, 1.5), (1.95, 1.9), (2.12, 2.3), (1.8, 2.46), (1.62, 2.76), (.5, 2.76), (.42, 2.5), (.2, 2.38), (.3, 2.05), (.08, 1.75), (.2, 1.4), (-.02, 1.1)]
        rr = random.Random(5)
        fine = []
        for a, b in zip(hole, hole[1:] + hole[:1]):
            for k in range(5):
                t = k / 5
                fine.append((a[0] + (b[0] - a[0]) * t + rr.uniform(-.035, .035), min(2.74, a[1] + (b[1] - a[1]) * t + rr.uniform(-.035, .035))))
        shape([rect(-X, 0, X, H), fine], .06, wallm, (0, Y, 0), (math.pi / 2, 0, 0))
        big = [(1.02 + (p[0] - 1.02) * .93, 1.4 + (p[1] - 1.4) * .95) for p in fine]
        shape([rect(-X, 0, X, H), big], .2, brick, (0, Y + .16, 0), (math.pi / 2, 0, 0))
    else:
        w = rect(wx - ww / 2, wz0, wx + ww / 2, wz0 + wh)
        shape([rect(-X, 0, X, H), w], .06, wallm, (0, Y, 0), (math.pi / 2, 0, 0))
        shape([rect(-X, 0, X, H), w], .2, plaster, (0, Y + .16, 0), (math.pi / 2, 0, 0))
        for sx in (-1, 1):
            box(wx + sx * (ww / 2 + .03), Y - .04, wz0 - .05, .09, .05, wh + .14, paint, .006)
            box(wx + sx * ww / 2 * .985, Y + .1, wz0, .045, .05, wh, paint, .004)
        box(wx, Y - .05, wz0 + wh + .02, ww + .24, .07, .1, paint, .008)
        box(wx, Y - .09, wz0 - .07, ww + .26, .17, .045, paint, .008)
        for z in (0, .5, 1):
            box(wx, Y + .1, wz0 + z * (wh - .045), ww, .05, .045, paint, .004)
        for q in (-1 / 6, 1 / 6):
            box(wx + ww * q, Y + .1, wz0, .024, .035, wh, paint, .003)
        curtain = mat('curtain', '#9c5b3c', .95, sheen=.3, bump=.2, bscale=220, sub=0)
        for sx in (-1, 1):  # drawn back curtains
            v, f = [], []
            nx, nz = 60, 24
            for j in range(nz + 1):
                q = j / nz
                z = wz0 + wh + .13 - q * (wh + .3)
                pinch = 1 - .55 * math.exp(-((q - .62) / .2) ** 2)
                for i in range(nx + 1):
                    u = i / nx
                    xx = sx * (ww / 2 + .2 - u * .42 * pinch)
                    v.append((wx + xx, Y - .13 + .028 * math.sin(u * 34 + math.sin(q * 3) * .8) * (.6 + .4 * q), z))
            for j in range(nz):
                for i in range(nx):
                    a = j * (nx + 1) + i
                    f.append((a, a + 1, a + nx + 2, a + nx + 1))
            c = mesh('curtain', v, f, curtain, True)
            c.modifiers.new('s', 'SOLIDIFY').thickness = .004
        bar((wx - ww / 2 - .3, Y - .13, wz0 + wh + .14), (wx + ww / 2 + .3, Y - .13, wz0 + wh + .14), .012, mat('brass', '#a57a35', .3, 1))
        pot = mat('pot', '#9b4e2c', .8, bump=.2, bscale=30)
        lathe([(0, 0), (.05, 0), (.068, .1), (.075, .1), (.076, .125), (.066, .125), (.06, .1), (0, .1)], pot, 32, (wx + .36, Y - .09, wz0 - .025), cap=False)
        lm = mat('leaf', '#4d7038', .55, sub=.1)
        for i in range(26):
            L = leaf(rnd.uniform(.09, .2), .018, (rnd.uniform(.9, 1.5), rnd.uniform(-.9, .3)), lm)
            L.location, L.rotation_euler = (wx + .36, Y - .09, wz0 + .08), (0, 0, rnd.uniform(0, 6.3))
    # Side walls, ceiling, skirting and rail
    for sx in (-1, 1):
        shape([rect(-3.6, 0, Y, H)], .08, wallm, (sx * (X + .04), 0, 0), (math.pi / 2, 0, math.pi / 2))
    if not ruined:
        box(0, -.3, H, 2 * X + .3, 6.6, .06, plaster)
    else:
        rr = random.Random(9)
        edge = [(-X, -3.6), (X, -3.6), (X, .2)] + [(X - i * .3, .5 + rr.uniform(-.3, .35) + i * .11) for i in range(1, 12)] + [(-1.0, Y), (-X, Y)]
        shape([edge], .05, plaster, (0, 0, H + .02))
        for i in range(9):  # bare joists
            x = -2.4 + i * .6
            L = rr.uniform(4.6, 6.4)
            box(x, -3.6 + L / 2, H + .05, .06, L, .16, dusted('#4a3322', .8, .3), .004, rot=(rr.uniform(-.02, .0), 0, 0))
        for i in range(60):  # hanging laths
            x, y = rr.uniform(-.8, 2.6), rr.uniform(.6, 2.4)
            bar((x, y, H + .03), (x + rr.uniform(-.3, .3), y + rr.uniform(-.3, .3), H - rr.uniform(.05, .5)), .006, pale, seg=5)
    if not ruined:
        box(0, Y - .045, 0, 2 * X, .03, .13, paint, .006)
        box(0, Y - .045, .86, 2 * X, .035, .045, paint, .008)
        for i in range(38):
            box(-X + i * .145 + .07, Y - .037, .12, .138, .014, .75, paint, .005)
    for sx in (-1, 1):
        box(sx * (X - .015), -.3, 0, .03, 6.6, .13, paint, .006)
    # Dresser against the back wall, on the left
    dm = dusted('#4b3a2a', .6, .7) if ruined else paint
    china = mat('china', '#ddd5c0', .14, coat=.5)
    blue = mat('blue', '#3c5c86', .16, coat=.5)
    enamel = mat('enamel', '#d8cfb6', .2, coat=.6)
    dx = -1.35
    D = [box(dx, Y - .27, .06, 1.35, .44, .8, dm, .006), box(dx, Y - .27, .86, 1.42, .48, .035, dark if not ruined else dm, .006)]
    for i in (-1, 0, 1):
        box(dx + i * .44, Y - .496, .66, .4, .02, .15, dm, .006)
        ball(dx + i * .44, Y - .518, .735, .014, mat('knob', '#a57a35', .3, 1), 20)
        box(dx + i * .44, Y - .496, .1, .4, .02, .53, dm, .006)
        box(dx + i * .44, Y - .508, .15, .3, .012, .43, dm, .006)
    for sx in (-1, 1):
        box(dx + sx * .67, Y - .17, .895, .03, .24, 1.12, dm, .004)
    box(dx, Y - .17, 2.0, 1.44, .28, .05, dm, .008)
    for z in (1.27, 1.63):
        box(dx, Y - .17, z, 1.31, .22, .022, dm, .003)
    rp = random.Random(4)
    for z in (1.292, 1.652):
        for i in range(6):
            if ruined and rp.random() < .62:
                continue
            p = plate(0, 0, 0, (china, blue)[(i + (z > 1.5)) % 2], .098)
            p.location, p.rotation_euler = (dx - .53 + i * .212, Y - .115, z + .098), (math.pi / 2 - .16, 0, rp.uniform(-.05, .05) if not ruined else .2)
            if ruined:
                p.rotation_euler = (math.pi / 2 - .16, rp.uniform(-.3, .3), 0)
    if not ruined:
        for i in range(5):
            mug(dx - .52 + i * .13, Y - .3, .895, (enamel, blue)[i % 2], i * .7)
    glowm = mat('dial', '#ffcf7a', .4, emit='#ffb14a', es=5) if not ruined else mat('dial', '#5a4a30', .5)
    rad, dial = radio(dx + .33, Y - .3, .9, -.12 if not ruined else .25, dark if not ruined else dusted('#4b2c1a', .5, .75), glowm)
    if not ruined:
        dial.lightgroup = 'radio'
        l = light('POINT', (dx + .33, Y - .55, 1.0), .55, '#ffb45a', size=.05)
        l.lightgroup = 'radio'
    # Coats on hooks, left wall
    if not ruined:
        rail = box(-X + .03, 1.35, 1.62, .02, 1.1, .08, dark, .005)
        for i, (c, L, w) in enumerate((('#3a3a40', .95, .24), ('#5a4632', .72, .2), ('#74392f', .5, .15))):
            y = 1.72 - i * .36
            v, f = [], []
            for j in range(21):
                q = j / 20
                for k in range(41):
                    a = math.pi * 2 * k / 40
                    ww_ = w * (.35 + .65 * min(1, q * 4) ** .5) * (1 + .1 * q)
                    r = 1 + .1 * math.cos(a * 7 + i) * q + .05 * math.sin(a * 11)
                    v.append((-X + .1 + .075 * math.cos(a) * r * (.7 + .5 * q), y + ww_ * math.sin(a) * r, 1.64 - q * L))
            for j in range(20):
                for k in range(40):
                    a = j * 41 + k
                    f.append((a, a + 1, a + 42, a + 41))
            mesh('coat', v, f, mat('coat', c, .95, sheen=.3, bump=.3, bscale=90, var=.2), True)
            bar((-X + .02, y, 1.67), (-X + .1, y, 1.69), .008, mat('hook', '#a57a35', .3, 1))
        lathe([(0, .07), (.07, .062), (.105, .03), (.108, 0)], mat('cap', '#4b4338', .95, bump=.4, bscale=120), 40, (-X + .13, 1.0, 1.66), (0, .5, 0), cap=False)
    # The table and what is on it
    tm = dusted('#5b3b24', .6, .9) if ruined else pale
    T = (0, .75)
    table(tm, (*T, 0))
    z = .76
    if not ruined:
        cloth = mat('runner', '#c9bfa6', .95, sheen=.3, bump=.3, bscale=260)
        bevel(box(*T, z, 1.0, .42, .003, cloth), .001, 1)
        teapot(T[0] + .06, T[1] + .1, z + .003, mat('brown', '#5a2a16', .12, coat=.8), 2.5)
        for x, y, r in ((-.5, .02, 2.4), (.5, .06, .3), (.04, .33, 1.2), (.2, -.3, -.6)):
            plate(T[0] + x, T[1] + y, z, china, .075)
            mug(T[0] + x, T[1] + y, z + .007, enamel if x > 0 else blue, r)
        # bread on a board
        box(T[0] - .27, T[1] + .13, z + .003, .3, .19, .016, dark, .005, rot=(0, 0, .3))
        crust = mat('crust', '#a5622a', .7, bump=.5, bscale=40, var=.4, vscale=12)
        for k in range(1):
            v, f = [], []
            for i in range(25):
                q = i / 24 * 2 - 1
                rr_ = .062 * (1 - abs(q) ** 5) ** .5
                for j in range(25):
                    a = 2 * math.pi * j / 24
                    v.append((q * .11, rr_ * math.cos(a) * 1.05, max(-.03, rr_ * math.sin(a) * (1 + .1 * math.sin(q * 16)))))
            for i in range(24):
                for j in range(24):
                    a = i * 25 + j
                    f.append((a, a + 1, a + 26, a + 25))
            mesh('loaf', v, f, crust, True, (T[0] - .29, T[1] + .13, z + .05), (0, 0, .3))
        # newspaper, folded
        def newsprint(n, b, co):
            sp = n('ShaderNodeSeparateXYZ', {'Vector': co})
            line = n.math('GREATER_THAN', n.math('FRACT', n.math('MULTIPLY', sp.outputs[1], 130)), .45)
            colm = n.math('GREATER_THAN', n.math('FRACT', n.math('ADD', n.math('MULTIPLY', sp.outputs[0], 16), .5)), .1)
            t = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 420, 'Detail': 1})
            ink = n.math('MULTIPLY', n.math('MULTIPLY', line, colm), n.math('GREATER_THAN', t.outputs[0], .46))
            n.l.new(n.mix(ink, col('#cfc4a4'), col('#3b362e')), b.inputs['Base Color'])
        np_ = mat('news', '#cfc4a4', .9, fn=newsprint)
        for k in range(3):
            box(T[0] + .45, T[1] - .2, z + .001 + k * .0025, .27 - k * .004, .2, .0022, np_, .0008, rot=(0, 0, .22 + k * .012))
        horse(mat('toy', '#b98a4a', .5, bump=.1), (T[0] - .22, T[1] - .24, z), .5, 1.05, mat('mane', '#8e2a20', .5))
        spoon = mat('steel', '#b8b4aa', .2, 1)
        for x, y, r in ((-.4, -.1, 1.2), (.36, .17, -.4)):
            tube([(T[0] + x, T[1] + y, z + .006), (T[0] + x + .1 * math.cos(r), T[1] + y + .1 * math.sin(r), z + .004)], .0028, spoon)
            sp = ball(T[0] + x, T[1] + y, z + .005, .014, spoon, 20)
            sp.scale = (1.3, .9, .3)
    else:
        mug(T[0] - .4, T[1] + .02, z, dusted('#cfc6ae', .4, .7), 2.4)
        horse(dusted('#a9804a', .6, .55), (T[0] - .12, T[1] - .2, z), .5, 1.05, dusted('#7c2a20', .6, .4))
        rubble(-.7, .7, .4, 1.1, 46, [plaster, brick], .035, 8, z)
    # Chairs
    cm = wood('#6d4022', '#33190b', .4) if not ruined else dusted('#5a3820', .6, .6)
    rush = mat('rush', '#a98a4e', .9, bump=.8, bscale=60, var=.3) if not ruined else dusted('#8f7647', .9, .6)
    red = knit('#b3151b', .45 if ruined else 0)
    if not ruined:
        chair(cm, (-1.02, .8, 0), math.pi / 2 + .1, rush=rush)
        chair(cm, (1.04, .82, 0), -math.pi / 2 - .16, rush=rush)
        chair(cm, (.05, 1.5, 0), .06, rush=rush)
        cx, cy, cr = .52, -.12, math.pi - .42
        chair(cm, (cx, cy, 0), cr, rush=rush)
    else:
        chair(cm, (1.75, .1, .12), 1.9, (1.35, .3), rush=rush)  # thrown down
        cx, cy, cr = .52, -.12, math.pi - .42
        chair(cm, (cx, cy, 0), cr, rush=rush)
    # The red scarf over the near chair's back
    def P(x, y, zz):
        c, s_ = math.cos(cr), math.sin(cr)
        return (cx + x * c - y * s_, cy + x * s_ + y * c, zz)
    side = Vector((math.cos(cr), math.sin(cr), 0))
    pts = [P(-.03, .33, .50), P(-.02, .325, .72), P(-.01, .325, .9), P(0, .315, .985), P(.005, .275, 1.018), P(.01, .235, .985), P(.02, .2, .86), P(.03, .17, .7), P(.03, .16, .6)]
    scarf(pts, [side] * len(pts), red, .17, .012, 3)
    # Lamp over the table
    shade = mat('shade', '#2f4a3d', .25, coat=.6)
    inner = mat('inner', '#e8dfc8', .5)
    tilt = 0 if not ruined else .35
    lx, ly, lz = .02, .85, 1.72
    prof = [(.018, .16), (.035, .15), (.05, .12), (.13, .07), (.2, .0)]
    g = [lathe(prof, shade, 64, cap=False), lathe([(r - .003, h - .004) for r, h in prof], inner, 64, cap=False), cyl(0, 0, .15, .018, .06, mat('brass', '#a57a35', .3, 1))]
    group(g, (lx, ly, lz), 0, (tilt, tilt * .6))
    bar((lx, ly, lz + .2), (lx + (.12 if ruined else 0), ly, H + .1), .004, mat('flex', '#1a1512', .8))
    if not ruined:
        bulb = ball(lx, ly, lz + .035, .03, mat('bulb', '#ffe2b0', .5, emit='#ffc37a', es=55), 24)
        bulb.lightgroup = 'lamp'
        bulb.visible_shadow = False
        l = light('POINT', (lx, ly, lz + .03), 62, '#ffb468', size=.03)
        l.lightgroup = 'lamp'
        l = light('AREA', (2.3, -2.7, 2.0), 34, '#ffc08a', aim=(.5, 0, .7), size=1.3)  # the hall light behind us, on the red scarf
        l.lightgroup = 'lamp'
        # Outside: roofs against the last of the light
        roof = mat('roof', '#1b2130', 1)
        for i, (x, w, h) in enumerate(((-1.5, 3, 1.0), (1.4, 2.6, 1.5), (4, 3, 1.15), (6.6, 2.4, 1.7))):
            shape([[(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + .8), (-w / 2, h)]], .3, roof, (x, 9 + i * .4, -.4), (math.pi / 2, 0, 0))
            box(x + w * .22, 9 + i * .4, h - .2, .3, .3, .95, roof)
        def sky(n, co):
            zz = n('ShaderNodeSeparateXYZ', {'Vector': co}).outputs[2]
            return n.ramp(zz, [(0, col('#c97f4c')[:3]), (.06, col('#9a7f86')[:3]), (.18, col('#4f6c9a')[:3]), (.6, col('#1c3560')[:3])])
        bg = world(sky)
        bg.inputs[1].default_value = .55
        s.world.lightgroup = 'dusk'
        l = light('AREA', (wx, Y + .5, 1.75), 26, '#7fa6e0', aim=(wx - .5, 0, .8), size=1.2)
        l.lightgroup = 'dusk'
        l.visible_camera = False
        l = light('AREA', (.4, -3.2, 2.3), 10, '#8fa0c8', aim=(0, 1, .8), size=2.4)  # soft room light so shadows keep detail
        l.lightgroup = 'dusk'
        l.visible_camera = False
    else:
        rubble(-2.3, 2.5, .4, 2.8, 420, [plaster, brick, brick], .16, 3, 0, lambda x, y: .42 * max(0, 1 - ((x - 1.3) / 1.3) ** 2) * max(0, min(1, (y - 1.4) / 1.3)))
        rubble(-2.5, 2.5, -2.6, 1.2, 260, [plaster, brick], .05, 11)
        for i in range(7):
            rr = random.Random(i)
            x, y = rr.uniform(.6, 2.2), rr.uniform(1.5, 2.6)
            bar((x, y, .1), (x + rr.uniform(-.9, .9), y - rr.uniform(.2, .9), rr.uniform(.3, 1.1)), .03, dusted('#4a3322', .8, .5), seg=4)
        # Outside: what is left of the street
        shell = mat('shell', '#7e766b', 1, bump=.6, bscale=3, var=.5, vscale=1)
        for i, (x, w, h, y) in enumerate(((-1.2, 3.4, 4.6, 13), (3.0, 3.2, 3.4, 12), (6.4, 3, 5.4, 15), (1.4, 5, 2.2, 19))):
            rr = random.Random(20 + i)
            top = [(-w / 2 + w * k / 14, h + rr.uniform(-1.1, .35) - 1.3 * abs(k / 14 - .3)) for k in range(15)]
            holes = [rect(-w / 2 + .4 + a * .95, .9 + b * 1.35, -w / 2 + .95 + a * .95, 1.8 + b * 1.35) for a in range(int(w / .95)) for b in range(int((h - 1.6) / 1.35))]
            shape([[(-w / 2, 0), *top, (w / 2, 0)], *holes], .4, shell, (x, y, -.3), (math.pi / 2, 0, 0))
        box(0, 14, -.5, 40, 22, .2, shell)
        rubble(-3, 7, 4, 11, 260, [shell, brick], .5, 31, -.3)
        def sky(n, co):
            zz = n('ShaderNodeSeparateXYZ', {'Vector': co}).outputs[2]
            return n.ramp(zz, [(0, col('#d9cdb6')[:3]), (.2, col('#b9bcbc')[:3]), (.7, col('#7e8c9a')[:3])])
        bg = world(sky)
        bg.inputs[1].default_value = 1.0
        s.world.lightgroup = 'sky'
        l = light('SUN', (0, 0, 0), 9, '#ffdcae', aim=(-.62, -1.35, -.86), size=.02)
        l.lightgroup = 'sun'
