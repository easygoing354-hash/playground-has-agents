"""Shots 5 and 7: the candles, and the cemetery at first light."""
from props import *


def candles():
    s = bpy.context.scene
    floor = mat('floor', '#0b0b0d', .16, bump=.05, bscale=2.2, var=.5, vscale=.8, coat=.4)
    box(0, 30, -.1, 90, 90, .1, floor)

    def wax(n, b, co):  # lit from inside near the flame
        z = n('ShaderNodeSeparateXYZ', {'Vector': n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
        n.l.new(n.ramp(z, [(0, (0, 0, 0)), (.45, (.03, .012, .004)), (.86, (.75, .27, .07)), (1, (1.0, .5, .17))]), b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.15
    w = mat('wax', '#e9dcc0', .45, bump=.08, bscale=30, fn=wax)
    wick = mat('wick', '#1a1008', 1)
    fire = mat('flame', '#ffb060', 1, emit='#ff9a3c', es=26)
    rnd = random.Random(4)
    kinds = []
    for i in range(7):
        h, r = (.1, .14, .19, .08, .24, .12, .16)[i], (.04, .037, .034, .042, .03, .038, .036)[i]
        rr = random.Random(i)
        prof = [(r * 1.0, 0), (r * 1.03, .004), (r, .012), (r * .985, h * .6), (r, h - .006), (r * .93, h), (r * .7, h - .008), (0, h - .012)]
        a = [lathe(prof, w, 40, cap=False)]
        for k in range(6):  # drips
            an = rr.uniform(0, 6.3)
            L = rr.uniform(.2, .8) * h
            a.append(tube([(r * math.cos(an), r * math.sin(an), h - .004), (r * 1.03 * math.cos(an), r * 1.03 * math.sin(an), h - L * .5), (r * 1.04 * math.cos(an), r * 1.04 * math.sin(an), h - L)], .0045, w, res=3))
        body = join(a)
        wk = tube([(0, 0, h - .012), (.001, 0, h + .006), (.003, .001, h + .014)], .0013, wick, res=2)
        fl = lathe([(0, 0), (.0055, .005), (.0078, .013), (.0068, .024), (.0035, .036), (.001, .046), (0, .05)], fire, 14, (0, 0, h + .006), cap=False)
        fl.visible_shadow = False
        kinds.append((body, wk, fl))
    pos = []
    gap = lambda y: .30 + max(0, y) * .012
    y = -.2
    while y < 46:
        g = gap(y)
        half = 3.2 + y * .85
        x = -half
        while x < half:
            px, py = x + rnd.uniform(-.3, .3) * g, y + rnd.uniform(-.3, .3) * g
            if rnd.random() < .93:
                pos.append((px, py))
            x += g
        y += g
    # keep a clear way for the camera
    pos = [(x, y) for x, y in pos if not (abs(x - .1) < .3 and y < .5)]
    for x, y in pos:
        k = rnd.choice(kinds)
        sc, rot = rnd.uniform(.9, 1.15), rnd.uniform(0, 6.3)
        for o in k:
            c = copy(o, (x, y, o.location.z * sc), (0, 0, rot), sc)
            c.lightgroup = 'flames'
            c.pass_index = 2
            if o is k[2]:
                c.visible_shadow = False
    for k in kinds:
        for o in k:
            o.location = (0, -50, -5)
    print('candles', len(pos))
    world(lambda n, co: None)
    s.world.node_tree.nodes['Background'].inputs[0].default_value = col('#0a1222')
    s.world.node_tree.nodes['Background'].inputs[1].default_value = .12
    s.world.lightgroup = 'night'


def stone_shape():
    w, h = .19, .81
    R = .30
    top = [(R * math.sin(a), h - R + R * math.cos(a)) for a in [math.asin(w / R) * (1 - i / 12) for i in range(25)]]
    return [(-w, -.1), (w, -.1), *top]


def poppy(m, stem, heart, rnd):
    """One flower, mesh joined; grows from the origin."""
    h = rnd.uniform(.3, .52)
    lean = rnd.uniform(-.07, .07), rnd.uniform(-.07, .07)
    pts = smooth_path([(0, 0, 0), (lean[0] * .3, lean[1] * .3, h * .5), (lean[0], lean[1], h)], 14)
    o = [tube(pts, .0028, stem, res=2)]
    top = pts[-1]
    tip = rnd.uniform(-.5, .5), rnd.uniform(-.5, .5)
    R = Euler((tip[0], tip[1], rnd.uniform(0, 6))).to_matrix()
    cup = rnd.uniform(.5, 1.0)
    for i in range(4):
        v, f = [], []
        rad = .046 if i % 2 else .042
        for a in range(9):
            for b in range(13):
                q, t = a / 8, (b / 12 - .5) * 2.1
                r = rad * q * (1 - .1 * (abs(t) / 1.05) ** 3)
                ang = i * math.pi / 2 + t
                z = cup * rad * q ** 1.7 * (1 + .12 * math.sin(t * 9 + i)) + (.003 if i % 2 else 0)
                r *= 1 - .22 * cup * q
                v.append(top + R @ Vector((r * math.cos(ang), r * math.sin(ang), z + .0025 * math.sin(t * 17) * q)))
        for a in range(8):
            for b in range(12):
                k = a * 13 + b
                f.append((k, k + 1, k + 14, k + 13))
        o.append(mesh('petal', v, f, m, True))
    c = ball(0, 0, 0, .0095, heart, 14)
    c.location = top + R @ Vector((0, 0, .006))
    o.append(c)
    for i in range(4):  # leaves
        a = rnd.uniform(0, 6.3)
        L = leaf(rnd.uniform(.08, .16), .012, (1.1, -.2), stem, seg=6)
        L.location, L.rotation_euler = pts[rnd.randrange(1, 5)], (0, 0, a)
        o.append(L)
    return join(o, 'poppy')


def field():
    s = bpy.context.scene
    portland = mat('portland', '#d8d3c6', .8, bump=.3, bscale=26, var=.15, vscale=7, var2='#b3ae9f')
    earth = mat('earth', '#3a3020', .95, bump=.8, bscale=18)
    turf = mat('turf', '#3f5a26', .95, bump=.6, bscale=30, var=.4)
    from mathutils import noise
    hill = lambda x, y: .05 * noise.noise((x * .22, y * .2, 1)) + 1.1 * math.exp(-((y - 85) / 34) ** 2) * (1 if y < 85 else 1) + .4 * noise.noise((x * .03, y * .03, 5)) * min(1, max(0, y - 10) / 30)
    v, f = [], []
    nx, ny = 160, 200
    for j in range(ny + 1):
        y = -5 + 110 * (j / ny) ** 1.7
        for i in range(nx + 1):
            x = (i / nx * 2 - 1) * (9 + y * .95)
            v.append((x, y, hill(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh('ground', v, f, turf, True)
    # Headstones: one mesh, thousands of copies
    st = shape([stone_shape()], .076, portland, rot=(math.pi / 2, 0, 0), bev=.004)
    st.location = (0, -80, -5)
    rnd = random.Random(8)
    rows, cols, x0 = 40, 60, .95
    for j in range(rows):
        y = 2.3 + j * 2.35
        for i in range(-cols // 2, cols // 2):
            x = x0 + i * 1.02
            if abs(x) > 5 + y * .75:
                continue
            near = j == 0 and i == -1  # this one carries words and the scarf, so it stands straight
            copy(st, (x, y, hill(x, y) + (0 if near else rnd.uniform(-.01, .01))), (math.pi / 2 + (0 if near else rnd.uniform(-.008, .008)), 0, 0 if near else rnd.uniform(-.012, .012)))
    # The nearest stone carries the words used on graves with no name
    ink = mat('cut', '#6f6a5c', .95)
    gx, gy = x0 - 1.02, 2.3
    gz = hill(gx, gy)
    for text, z, size in (('A SOLDIER', .55, .03), ('OF THE', .505, .022), ('1939 - 1945', .457, .03), ('WAR', .412, .03), ('KNOWN', .25, .027), ('UNTO GOD', .21, .027)):
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.size, c.align_x, c.extrude = text.replace(' - ', ' \u2013 '), size, 'CENTER', .0012
        o = link(bpy.data.objects.new('t', c), ink)
        o.location, o.rotation_euler = (gx + .055, gy - .0435, gz + z), (math.pi / 2, 0, 0)
    # Grass clumps
    blades = []
    gm = [mat('g%d' % i, c, .6, sub=.15, var=.3, vscale=3) for i, c in enumerate(('#4f7030', '#6b8238', '#3f5f2a', '#8a8a48'))]
    for k in range(8):
        rr = random.Random(k)
        v, f = [], []
        for b in range(46):
            a, r = rr.uniform(0, 6.3), .12 * rr.random() ** .5
            x, y = r * math.cos(a), r * math.sin(a)
            h, w = rr.uniform(.035, .1) * (1.7 if rr.random() < .06 else 1), rr.uniform(.0016, .003)
            d, t = rr.uniform(0, 6.3), rr.uniform(.1, .8)
            n0 = len(v)
            for q in (0, .4, .75, 1):
                bend = t * h * q * q
                ww = w * (1 - q ** 1.5)
                px, py, pz = x + bend * math.cos(d), y + bend * math.sin(d), h * q * (1 - .25 * t * q)
                v += [(px - ww * math.sin(d), py + ww * math.cos(d), pz), (px + ww * math.sin(d), py - ww * math.cos(d), pz)]
            f += [(n0 + q * 2, n0 + q * 2 + 1, n0 + q * 2 + 3, n0 + q * 2 + 2) for q in range(3)]
        c = mesh('clump', v, f, gm[k % 4], True)
        c.location = (0, -80, -5)
        blades.append(c)
    n = 0
    for i in range(15000):
        q = rnd.random()
        y = -1.7 + 26 * q ** 2.0
        x = rnd.uniform(-1, 1) * (1.9 + (y + 2) * .72)
        sc = rnd.uniform(.8, 1.35) * (1 + max(0, y) * .05)
        copy(rnd.choice(blades), (x, y, hill(x, y) - .004), (0, 0, rnd.uniform(0, 6.3)), sc)
        n += 1
    # Poppies in the borders
    pm = [mat('p%d' % i, c, .55, sub=.3, sheen=.5) for i, c in enumerate(('#d2201a', '#c21612', '#e0361f'))]
    for m in pm:  # petals let the low sun through
        m.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0
    stem, heart = mat('stem', '#5a7a3a', .7, sub=.1), mat('heart', '#15100c', .7)
    src = [poppy(pm[i % 3], stem, heart, random.Random(30 + i)) for i in range(9)]
    for o in src:
        o.location = (0, -80, -5)
    spots = []
    for i in range(70):
        spots.append((rnd.gauss(-.95, .55), rnd.gauss(.75, .55)))
    for i in range(46):
        spots.append((rnd.gauss(1.35, .42), rnd.gauss(.9, .5)))
    for j in range(9):
        y = 2.3 + j * 2.35
        for i in range(26 + j * 14):
            spots.append((rnd.uniform(-1, 1) * (3 + y * .6), y - .2 + rnd.uniform(-.13, .13)))
    for x, y in spots:
        if abs(x - .08) < .33 and y < 2.2:
            continue
        c = copy(rnd.choice(src), (x, y, hill(x, y)), (0, 0, rnd.uniform(0, 6.3)), rnd.uniform(.7, 1.1))
        c.pass_index = 1
    # The scarf, laid on the grave
    red = knit('#b3151b', .15)
    lie = [(.33, -.62, .05), (.24, -.5, .06), (.1, -.36, .06), (-.04, -.22, .075), (-.12, -.1, .17), (-.135, -.064, .42), (-.14, -.06, .66),
           (-.145, -.062, .75), (-.147, -.046, .793), (-.148, 0, .797), (-.149, .046, .793), (-.15, .062, .75), (-.15, .066, .6)]
    # Over the top it tilts to follow the curve of the stone
    across = [(.75, .65, 0), (.75, .65, 0), (.8, .6, 0), (.9, .4, 0), (1, .1, 0), (1, 0, 0), (1, 0, 0),
              (1, 0, .3), (1, 0, .42), (1, 0, .42), (1, 0, .42), (1, 0, .3), (1, 0, 0)]
    scarf([(gx + x, gy + y, gz + z) for x, y, z in lie], across, red, .13, .006, 6, 200)
    # Trees on the far ridge
    tm = mat('tree', '#2f3f2c', 1)
    rr = random.Random(77)
    v, f = [], []
    for k in range(26):  # one clump of leaves
        c, r = Vector([rr.gauss(0, .5) for _ in range(3)]), rr.uniform(.2, .42)
        a, b_ = Vector([rr.gauss(0, 1) for _ in range(3)]).normalized() * r, Vector([rr.gauss(0, 1) for _ in range(3)]).normalized() * r
        v += [c - a, c + b_, c + a, c - b_]
        f.append((k * 4, k * 4 + 1, k * 4 + 2, k * 4 + 3))
    clump = mesh('leaves', v, f, tm, loc=(0, -80, -5))
    for i in range(46):
        rr = random.Random(100 + i)
        x = -88 + i * 3.9 + rr.uniform(-1, 1)
        y = 88 + rr.uniform(-3, 7)
        hh = rr.uniform(4.5, 8)
        bar((x, y, hill(x, y) - .5), (x, y, hill(x, y) + hh * .6), .16, tm, .08, 7)
        for k in range(130):  # leaves in clumps, so that light comes through the edges
            a, b_ = rr.uniform(0, 6.3), rr.uniform(-1, 1)
            q = rr.random() ** .4
            b = copy(clump, (x + 1.9 * q * math.cos(a) * math.sqrt(1 - b_ * b_ * .8), y + 1.5 * q * math.sin(a), hill(x, y) + hh * (.62 + .36 * q * b_)), [rr.uniform(0, 6.3) for _ in range(3)], rr.uniform(.25, .62))
    l = light('SUN', (0, 0, 0), 6.0, '#ffc07a', aim=(-.36, -1, -.2), size=.02)
    l.lightgroup = 'sun'
    l = light('AREA', (-1.5, -4.5, 3.2), 70, '#b8c8e6', aim=(0, 2, .3), size=4)
    l.lightgroup = 'sky'
    l.visible_camera = False

    def sky(n, co):
        sp = n('ShaderNodeSeparateXYZ', {'Vector': co})
        t = n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeMapping', {'Vector': co, 'Scale': (1, 1, 7)}).outputs[0], 'Scale': 1.7, 'Detail': 10, 'Roughness': .55})
        base = n.ramp(sp.outputs[2], [(0, col('#ffd39a')[:3]), (.07, col('#f3b487')[:3]), (.2, col('#c9a3a4')[:3]), (.42, col('#8b9cc0')[:3]), (.9, col('#4f6f9f')[:3])])
        cl = n.mix(n.ramp(sp.outputs[2], [(0, (0, 0, 0)), (.35, (1, 1, 1))]), col('#ffd9a8'), col('#d8a8a4'))
        return n.mix(n.ramp(t.outputs[0], [(.46, (0, 0, 0)), (.68, (.8, .8, .8))]), base, cl)
    world(sky).inputs[1].default_value = .8
    s.world.lightgroup = 'sky'
