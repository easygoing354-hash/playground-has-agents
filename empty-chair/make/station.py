"""Shot 2: a railway platform in September 1939. The children are only shadows."""
import numpy as np

from props import *


def suitcase(w, d, h, m, trim, brass, loc, rot=0, tilt=(0, 0)):
    o = [box(0, 0, 0, w, d, h, m, .018)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0, h):
                o.append(ball(sx * (w / 2 - .012), sy * (d / 2 - .012), z + (.012 if z == 0 else -.012), .024, trim, 20))
        o.append(box(sx * w * .27, 0, -.002, .028, d + .008, h + .006, trim, .003))
        o.append(box(sx * w * .27, -d / 2 - .006, h * .62, .04, .008, .032, brass, .003))
    o.append(box(0, 0, h * .5, w + .003, d + .004, .007, trim, .002))
    o.append(tube(smooth_path([(-.055, 0, h), (-.05, 0, h + .03), (0, 0, h + .042), (.05, 0, h + .03), (.055, 0, h)], 16), .008, trim))
    return group(o, loc, rot, tilt)


def tag(loc, rot, paper, string):
    p = [(-.032, -.05), (.032, -.05), (.032, .035), (.018, .05), (-.018, .05), (-.032, .035)]
    o = [shape([p, circ(0, .036, .005, 12)], .0016, paper, (0, 0, -.09), (math.pi / 2, .12, 0)), tube(smooth_path([(0, 0, -.054), (.004, -.004, -.02), (0, 0, .02)], 8), .0012, string)]
    ink = mat('ink', '#2a2a40', .8)
    o += [box(0, -.0022, -.105 + i * .017, .042 - .01 * (i % 2), .0006, .0025, ink) for i in range(3)]
    return group(o, loc, rot)


def mohair(body, color, n=70000, length=.0095, bare=()):
    """Grows short curly hair over a mesh. bare: (centre, radius) of the spots left without any."""
    rng = np.random.default_rng(39)
    me = body.data
    me.calc_loop_triangles()
    P, T = np.empty(len(me.vertices) * 3), np.empty(len(me.loop_triangles) * 3, np.int64)
    me.vertices.foreach_get('co', P), me.loop_triangles.foreach_get('vertices', T)
    P, T = P.reshape(-1, 3), T.reshape(-1, 3)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    nr = np.cross(b - a, c - a)
    area = np.linalg.norm(nr, axis=1)
    k = rng.choice(len(T), n, p=area / area.sum())
    u, v = rng.random((2, n, 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    root, nr = a[k] + (b - a)[k] * u + (c - a)[k] * v, nr[k] / area[k][:, None]
    keep = np.all([np.linalg.norm(root - np.array(p), axis=1) > r for p, r in bare], axis=0)
    root, nr = root[keep], nr[keep]
    n = len(root)
    tuft = np.sin(root @ rng.normal(0, 260, (3, 3)) + rng.random(3) * 6)  # neighbours lean the same way
    lean = nr * .75 + tuft * .38 + rng.normal(0, .22, (n, 3)) + (0, 0, -.3)
    lean /= np.linalg.norm(lean, axis=1, keepdims=True)
    curl = np.cross(lean, rng.normal(0, 1, (n, 3)))
    L = length * rng.uniform(.55, 1.15, (n, 1)) * np.where(np.linalg.norm(root - np.array((0, -.1, .275)), axis=1) < .05, .4, 1)[:, None]
    q = np.array([0, .33, .66, 1])[None, :, None]
    pts = root[:, None] - nr[:, None] * .001 + lean[:, None] * L[:, None] * q + curl[:, None] * L[:, None] * .22 * np.sin(q * 4.5)
    h = bpy.data.hair_curves.new('mohair')
    h.add_curves([4] * n)
    h.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    h.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.tile(np.array([.00042, .0004, .0003, .00012], np.float32), n))
    return link(bpy.data.objects.new('mohair', h), mat('hair', color, .7, sheen=.3, spec=.25, var=.35, vscale=28))


def teddy(loc, rot, wool):
    """An old jointed bear in a red scarf, facing -Y."""
    skin = mat('hide', '#6b4722', .95)
    dark = mat('button', '#120c08', .12, coat=1)
    felt = mat('felt', '#b08c5e', .95, bump=.3, bscale=400, sheen=.5)
    thread = mat('thread', '#1d120c', .8)

    def blob(p, s, e=(0, 0, 0), m=skin):
        b = ball(0, 0, 0, 1, m, 40)
        b.location, b.scale, b.rotation_euler = p, s, e
        return b
    parts = [blob((0, 0, .125), (.09, .078, .12)), blob((0, -.012, .3), (.083, .076, .076)), blob((0, -.078, .28), (.04, .046, .034))]
    pads = []
    for s in (-1, 1):
        parts += [blob((s * .064, .004, .362), (.032, .015, .032), (0, s * .35, 0)), blob((s * .083, -.012, .2), (.04, .038, .045))]
        for i in range(9):  # arm, then leg
            q = i / 8
            parts.append(blob((s * (.088 + .034 * q), -.012 - .085 * q ** 1.4, .195 - .105 * q), (.035 - .006 * q,) * 3))
            parts.append(blob((s * (.055 + .045 * q), -.03 - .15 * q, .045 - .004 * q), (.045 - .008 * q,) * 3))
        parts.append(blob((s * .103, -.192, .058), (.036, .026, .05), (.18, 0, 0)))
        pads.append(blob((s * .103, -.2165, .058), (.026, .006, .037), (.18, 0, s * .04), felt))
        pads.append(blob((s * .034, -.079, .323), (.0095, .0075, .0095), m=dark))
    for p in parts[1:]:
        p.select_set(True)
    bpy.context.view_layer.objects.active = body = parts[0]
    body.select_set(True)
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    r = body.modifiers.new('r', 'REMESH')
    r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', .004, True
    sm = body.modifiers.new('sm', 'SMOOTH')
    sm.factor, sm.iterations = .5, 6
    bpy.ops.object.modifier_apply(modifier='r')
    bpy.ops.object.modifier_apply(modifier='sm')
    bare = [((s * .103, -.218, .058), .03) for s in (-1, 1)] + [((s * .034, -.079, .323), .011) for s in (-1, 1)] + [((0, -.124, .29), .011)]
    o = [body, mohair(body, '#9c7446', bare=bare), *pads]
    o.append(blob((0, -.1215, .2925), (.0145, .006, .009), m=dark))
    o.append(tube([(0, -.1275, .285), (0, -.129, .271)], .0014, thread))
    for s in (-1, 1):
        o.append(tube(smooth_path([(0, -.129, .271), (s * .009, -.125, .263), (s * .019, -.114, .262)], 10), .0014, thread))
    # The scarf goes once round the neck, both ends down the front
    pts, sides = [(-.036, -.112, .068), (-.034, -.108, .13), (-.028, -.103, .19)], [(1, 0, 0), (1, 0, 0), (1, 0, .35)]
    for i in range(11):
        a = math.radians(-100 - i * 34)
        pts.append((.088 * math.cos(a), .088 * math.sin(a) - .006, .222 + .0012 * i))
        sides.append((.35 * math.cos(a), .35 * math.sin(a), 1))
    pts += [(.03, -.112, .2), (.04, -.121, .15), (.044, -.124, .1)]
    sides += [(1, 0, .5), (1, 0, 0), (1, 0, 0)]
    o += scarf(pts, sides, wool, .056, .003, 5, 220, thick=.009)
    return group(o, loc, rot)


def child(x, y, h, cap=False, skirt=False, case=False, flip=1):
    """A flat outline that the camera never sees; only its shadow falls into the picture."""
    k = h / 1.3
    m = mat('silhouette', '#000000', 1)
    P = []
    P.append(circ(0, 1.17 * k, .1 * k, 24))
    if cap:
        P.append([(-.12 * k, 1.2 * k), (.17 * k, 1.2 * k), (.1 * k, 1.27 * k), (0, 1.3 * k), (-.1 * k, 1.27 * k)])
    w = .2 if skirt else .16
    P.append([(-.14 * k, 1.05 * k), (.14 * k, 1.05 * k), (w * k, .52 * k), (-w * k, .52 * k)])
    P.append(rect(-.04 * k, 1.03 * k, .04 * k, 1.1 * k))
    for s in (-1, 1):
        P.append([(s * .03 * k, .55 * k), (s * .1 * k, .55 * k), (s * .09 * k, .03 * k), (s * .14 * k, 0), (s * .02 * k, 0)])
        P.append([(s * .13 * k, 1.04 * k), (s * .17 * k, 1.0 * k), (s * .25 * k, .58 * k), (s * .2 * k, .56 * k)])
    if case:
        P.append(rect(flip * .23 * k - .16, .24, flip * .23 * k + .16, .5))
    for p in P:
        o = shape([p], .02, m, (x, y, 0), (math.pi / 2, 0, .25))
        o.visible_camera = o.visible_glossy = o.visible_diffuse = False


def build():
    s = bpy.context.scene
    stone = mat('stone', '#8b8378', .75, bump=.5, bscale=7, var=.4, vscale=1.3)
    edge = mat('edge', '#c9c3b2', .7, bump=.3, bscale=14, var=.3)
    iron = mat('iron', '#2f4a42', .45, bump=.12, bscale=30, var=.25)
    maroon = mat('maroon', '#5d1a1c', .22, coat=.7, bump=.02, bscale=3)
    cream = mat('cream', '#cdbd95', .28, coat=.6)
    brass = mat('brass', '#b98a3c', .25, 1)
    black = mat('black', '#0d0d0e', .6, bump=.3, bscale=12)
    rnd = random.Random(6)
    # Paving
    for i in range(24):
        for j in range(5):
            c = rnd.uniform(-.003, .003)
            box(-11.5 + i * 1.0 + (j % 2) * .5, -5.4 + j * 1.52, -.08 + c, .992, 1.51, .08, stone, .006)
    for i in range(20):
        box(-14 + i * 1.5, 2.05, -.08, 1.49, .56, .088, edge, .012)
    box(0, 2.6, -1.3, 40, .5, 1.2, black)
    # The train
    ty = 2.62
    glow = mat('glow', '#ffcf8c', .5, emit='#ffbe6e', es=.7)
    L = 30
    box(0, ty + 1.3, -.35, L, 2.6, .4, black)
    wins, xs = [], []
    x = -14.6
    k = 0
    while x < 14:
        xs.append((x + .62, k % 3 == 0))
        x += 1.24
        k += 1
    for cx, door in xs:
        wins.append(rect(cx - (.27 if door else .47), 1.02, cx + (.27 if door else .47), 1.86))
    shape([rect(-L / 2, 0, L / 2, .94)], .05, maroon, (0, ty, 0), (math.pi / 2, 0, 0))
    shape([rect(-L / 2, .94, L / 2, 2.25), *wins], .05, cream, (0, ty, 0), (math.pi / 2, 0, 0))
    for z, r in ((.94, .014), (.5, .008), (2.0, .012), (2.25, .02)):
        bar((-L / 2, ty - .03, z), (L / 2, ty - .03, z), r, brass if z == .94 else maroon, seg=10)
    for cx, door in xs:
        w = .27 if door else .47
        for x0, x1, z0, z1 in ((-w, w, 1.02, 1.02), (-w, w, 1.86, 1.86), (-w, -w, 1.02, 1.86), (w, w, 1.02, 1.86)):
            bar((cx + x0, ty - .03, z0), (cx + x1, ty - .03, z1), .013, maroon, seg=8)
        if door:
            for sx in (-1, 1):
                box(cx + sx * .36, ty - .03, .02, .008, .012, 2.2, black)
            bar((cx + .3, ty - .07, .98), (cx + .3, ty - .07, 1.32), .011, brass, seg=12)
            tube([(cx + .26, ty - .03, .84), (cx + .26, ty - .07, .84), (cx + .16, ty - .075, .84)], .011, brass)
            for z in (.3, 1.0, 1.75):
                cyl(cx - .36, ty - .035, z, .014, .08, brass, 12)
        else:
            bar((cx - .47, ty + .01, 1.62), (cx + .47, ty + .01, 1.62), .008, maroon, seg=8)
        bl = box(cx - .02, ty + .34, 1.02, .8, .02, .3, mat('seat', '#4d2b22', .95, bump=.4, bscale=80))
    b = box(0, ty + 1.2, .8, L, .02, 1.3, glow)
    b.lightgroup = 'train'
    roof = mat('roof', '#6d6a64', .6, bump=.2, bscale=5, var=.3)
    v, f = [], []
    for i in range(17):
        a = math.pi * i / 16
        v += [(-L / 2, ty + 1.3 - 1.36 * math.cos(a), 2.24 + .62 * math.sin(a)), (L / 2, ty + 1.3 - 1.36 * math.cos(a), 2.24 + .62 * math.sin(a))]
    mesh('troof', v, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(16)], roof, True)
    box(0, ty - .16, -.3, L, .26, .04, wood('#4a3222', '#22140c', .8), .004)
    # Canopy: columns, brackets, valance
    for i in range(5):
        cx = -8.6 + i * 4.3
        cy = 1.0
        lathe([(.17, 0), (.17, .1), (.13, .14), (.12, .5), (.14, .53), (.12, .57), (.075, .62), (.065, 2.7), (.09, 2.74), (.075, 2.8), (.14, 2.98), (.15, 3.05)], iron, 32, (cx, cy, 0))
        for sx in (-1, 1):
            tube([(cx + sx * (.07 + .85 * (1 - math.cos(a))), cy, 2.2 + .85 * math.sin(a)) for a in [math.pi / 2 * i / 14 for i in range(15)]], .022, iron)
            ring((cx + sx * .3, cy, 2.82), .13, .014, iron, (math.pi / 2, 0, 0), 40, 5)
        box(cx, .2, 3.05, .1, 5.4, .16, iron, .01)
    box(0, 1.0, 3.05, 30, .12, .2, iron, .01)
    deck = wood('#6e7a6a', '#3d463e', .7)
    for i in range(12):
        box(0, -2.4 + i * .43, 3.24, 30, .42, .03, deck, .004)
    for i in range(150):
        bx = -14 + i * .19
        shape([[(-.09, 0), (.09, 0), (.09, -.26), (0, -.36), (-.09, -.26)]], .018, cream if i % 2 else iron, (bx, 2.28, 3.26), (math.pi / 2, 0, 0))
    # Clock
    ck = (1.35, .55, 2.35)
    face = mat('face', '#e9e0c8', .4, emit='#ffe2b0', es=.25)
    cyl(ck[0], ck[1] + .07, ck[2], .3, .14, iron, 64, (math.pi / 2, 0, 0))
    cyl(ck[0], ck[1] - .068, ck[2], .265, .006, face, 64, (math.pi / 2, 0, 0))
    ring((ck[0], ck[1] - .07, ck[2]), .285, .02, brass, (math.pi / 2, 0, 0))
    for i in range(12):
        a = math.pi / 6 * i
        r0, r1 = (.2, .25)
        bar((ck[0] + r0 * math.sin(a), ck[1] - .078, ck[2] + r0 * math.cos(a)), (ck[0] + r1 * math.sin(a), ck[1] - .078, ck[2] + r1 * math.cos(a)), .007 if i % 3 else .011, black, seg=6)
    for a, L_, r in ((math.radians(247), .14, .011), (math.radians(90), .21, .007)):
        bar((ck[0], ck[1] - .082, ck[2]), (ck[0] + L_ * math.sin(a), ck[1] - .082, ck[2] + L_ * math.cos(a)), r, black, r * .5, 8)
    bar((ck[0], ck[1], ck[2] + .3), (ck[0], ck[1], 3.06), .018, iron)
    # What the children carry
    C = {n: mat('case' + str(i), c, .5, coat=.2, bump=.35, bscale=60, var=.3, vscale=5) for i, (n, c) in enumerate((('tan', '#74512f'), ('dark', '#3d2618'), ('green', '#3f4d3a'), ('blue', '#33455a'), ('card', '#a5835a')))}
    trim = mat('trim', '#2b190e', .45, bump=.2, bscale=70)
    paper, string = mat('paper', '#e2d5b2', .9), mat('string', '#b39a68', .95)
    suitcase(.62, .24, .4, C['tan'], trim, brass, (-2.75, .35, 0), .1)
    suitcase(.5, .2, .34, C['dark'], trim, brass, (-2.05, .05, 0), -.22)
    suitcase(.66, .42, .2, C['green'], trim, brass, (-.95, .1, 0), .16)
    suitcase(.52, .36, .17, C['tan'], trim, brass, (-.93, .11, .205), -.1)
    suitcase(.56, .22, .37, C['blue'], trim, brass, (.12, .38, 0), .06)
    suitcase(.48, .19, .32, C['tan'], trim, brass, (.95, -.05, 0), -.3)
    suitcase(.6, .22, .39, C['dark'], trim, brass, (1.9, .4, 0), .12)
    suitcase(.46, .18, .3, C['green'], trim, brass, (2.6, .05, 0), .3)
    suitcase(.6, .24, .4, C['tan'], trim, brass, (3.5, .35, 0), -.1)
    for x, y, z, r in ((-2.72, .2, .34, .1), (-2.05, -.08, .28, -.22), (-.62, -.13, .16, .1), (.1, .24, .31, .06), (.93, -.18, .26, -.3), (1.9, .26, .33, .12), (2.58, -.06, .24, .3)):
        tag((x, y, z), r, paper, string)
    for x, y, r in ((-1.62, -.28, .4), (.5, -.35, -.3), (1.42, -.12, .2), (3.0, -.25, .5)):  # gas mask boxes
        box(x, y, 0, .17, .15, .17, C['card'], .004, rot=(0, 0, r))
        tube(smooth_path([(x - .06, y - .07, .15), (x - .16, y - .16, .012), (x + .02, y - .24, .008), (x + .13, y - .13, .012), (x + .07, y - .06, .15)], 30), .004, string)
    teddy((-.93, .1, .375), .28, knit('#b3151b'))
    # Shadows of the children waiting behind us
    x = -6.4
    for i, (h, cap, sk, cs) in enumerate(((1.25, 1, 0, 1), (1.05, 0, 1, 0), (1.38, 0, 1, 1), (1.15, 1, 0, 1), (.98, 0, 1, 0), (1.42, 1, 0, 1), (1.2, 0, 1, 1), (1.02, 1, 0, 0), (1.3, 0, 1, 1), (1.12, 1, 0, 1))):
        child(x, -3.6 + .15 * (i % 2), h, cap, sk, cs, 1 if i % 2 else -1)
        x += .72 if i not in (2, 4, 6) else 1.25  # the gaps let the sun reach the bear
    l = light('SUN', (0, 0, 0), 9, '#ffc184', aim=(.42, 1, -.115), size=.011)
    l.lightgroup = 'sun'

    def sky(n, co):
        zz = n('ShaderNodeSeparateXYZ', {'Vector': co}).outputs[2]
        return n.ramp(zz, [(0, col('#e8c8a0')[:3]), (.2, col('#b9c4cc')[:3]), (.8, col('#6f93b8')[:3])])
    world(sky).inputs[1].default_value = .55
    s.world.lightgroup = 'sky'
