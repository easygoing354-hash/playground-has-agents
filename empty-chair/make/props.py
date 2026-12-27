"""Things that appear in more than one shot. Sizes are in metres."""
import math
from kit import *
from mathutils import noise

WOOD = {}


def wood(color='#6b4226', dark='#3a2213', rough=.42, scale=2.2, name='wood'):
    key = (color, dark, rough, scale)
    if key not in WOOD or WOOD[key].name not in bpy.data.materials:
        def grain(n, b, co):
            m = n('ShaderNodeMapping', {'Vector': co, 'Scale': (scale * 9, scale * 9, scale * .9)})
            t = n('ShaderNodeTexNoise', {'Vector': m.outputs[0], 'Scale': 1.6, 'Detail': 9, 'Roughness': .68, 'Distortion': .8})
            r = n('ShaderNodeObjectInfo').outputs['Random']
            c = n.mix(n.ramp(t.outputs[0], [(.3, (0, 0, 0)), (.72, (1, 1, 1))]), col(dark), col(color))
            c = n.mix(n.math('MULTIPLY', r, .35), c, col(dark))
            n.l.new(c, b.inputs['Base Color'])
            bn = n('ShaderNodeBump', {'Height': t.outputs[0], 'Strength': .25, 'Distance': .004})
            n.l.new(bn.outputs[0], b.inputs['Normal'])
            n.l.new(n.math('ADD', n.math('MULTIPLY', t.outputs[0], .25), rough - .1), b.inputs['Roughness'])
        WOOD[key] = mat(name, color, rough, fn=grain)
    return WOOD[key]


def group(objs, loc=(0, 0, 0), rot=0, tilt=(0, 0), scale=1):
    e = bpy.data.objects.new('g', None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler, e.scale = loc, (tilt[0], tilt[1], rot), (scale,) * 3
    return e


def bar(a, b, r, m, r2=None, seg=16):
    a, b = Vector(a), Vector(b)
    d = b - a
    o = lathe([(r, 0), (r if r2 is None else r2, d.length)], m, seg)
    o.location, o.rotation_euler = a, d.to_track_quat('Z', 'Y').to_euler()
    return o


def turned(h, r, m, loc):
    """A turned table leg."""
    p = [(r * .55, 0), (r * .8, h * .03), (r * .6, h * .07), (r * .72, h * .3), (r, h * .55), (r * .62, h * .68), (r * .95, h * .71), (r * .62, h * .74)]
    leg = lathe(p, m, 24, loc)
    return [leg, box(loc[0], loc[1], loc[2] + h * .74, r * 2.1, r * 2.1, h * .26, m, .004)]


def chair(m, loc=(0, 0, 0), rot=0, tilt=(0, 0), scale=1, rush=None):
    """Ladder-back kitchen chair facing -Y; its back is on the +Y side."""
    o = []
    for s in (-1, 1):
        o.append(tube([(s * .19, .19, 0), (s * .19, .185, .45), (s * .195, .215, .75), (s * .2, .255, 1.0)], .0175, m, res=5, taper=lambda t: 1 - .25 * abs(t - .4)))
        o.append(ball(s * .2, .257, 1.01, .022, m, 20))
        o.append(bar((s * .2, -.19, 0), (s * .2, -.19, .46), .015, m, .021))
        o += [bar((s * .2, -.19, z), (s * .19, .19, z), .009, m) for z in (.16, .27)]
    o += [bar((-.2, -.19, z), (.2, -.19, z), .009, m) for z in (.2, .32)]
    for z, y, h in ((.58, .198, .075), (.74, .215, .08), (.9, .238, .095)):
        n = 12
        v, f = [], []
        for i in range(n + 1):
            u = i / n * 2 - 1
            bow = .035 * (1 - u * u)
            top = h / 2 + .018 * (1 - u * u)
            for dy, dz in ((-.006, -h / 2), (.006, -h / 2), (.006, top), (-.006, top)):
                v.append((u * .185, y + bow + dy, z + dz))
        for i in range(n):
            f += [(i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4) for k in range(4)]
        o.append(bevel(mesh('slat', v, f, m), .003, 2))
    seat = box(0, 0, .45, .44, .42, .028, rush or m, .012)
    return group(o + [seat], loc, rot, tilt, scale)


def table(m, loc, w=1.5, d=.86, h=.76):
    o = [box(0, 0, h - .035, w, d, .035, m, .008), box(0, 0, h - .12, w - .16, d - .16, .085, m, .004)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            o += turned(h - .035, .042, m, (sx * (w / 2 - .1), sy * (d / 2 - .1), 0))
    return group(o, loc)


def knit(color, dusty=0):
    def fn(n, b, co):
        uv = n('ShaderNodeTexCoord').outputs['UV']
        sep = n('ShaderNodeSeparateXYZ', {'Vector': uv})
        u, v = sep.outputs[0], sep.outputs[1]
        zig = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', v, 26)), .5))
        rows = n.math('FRACT', n.math('ADD', n.math('MULTIPLY', u, 170), n.math('MULTIPLY', zig, 1.4)))
        h = n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', rows, 3.1416)), n.math('ADD', zig, .5))
        c = n.mix(h, tuple(x * .38 for x in col(color)[:3]) + (1,), col(color))
        if dusty:
            t = n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 14, 'Detail': 6})
            c = n.mix(n.math('MULTIPLY', n.ramp(t.outputs[0], [(.35, (0, 0, 0)), (.7, (1, 1, 1))]), dusty), c, col('#9a938a'))
        n.l.new(c, b.inputs['Base Color'])
        bn = n('ShaderNodeBump', {'Height': h, 'Strength': .9, 'Distance': .004})
        n.l.new(bn.outputs[0], b.inputs['Normal'])
    return mat('knit', color, .95, sheen=.4, fn=fn)


def smooth_path(pts, n):
    """Catmull-Rom through points, n samples."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(P) - 3)
        k = min(int(t), len(P) - 4)
        t -= k
        a, b, c, d = P[k:k + 4]
        out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def scarf(pts, sides, m, width=.15, wave=.012, seed=1, n=120, fringe=True, thick=.012):
    """A knitted scarf along pts; sides gives the across direction at each point."""
    rnd = random.Random(seed)
    P, S = smooth_path(pts, n), smooth_path(sides, n)
    v, f, uv = [], [], []
    k = 12
    ph = [rnd.random() * 6.3 for _ in range(4)]
    frames = []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        s = S[i].normalized()
        s = (s - t * s.dot(t)).normalized()
        nr = t.cross(s)
        u = i / (n - 1)
        frames.append((P[i], s, nr, t))
        for j in range(k + 1):
            q = j / k * 2 - 1
            lift = wave * (math.sin(q * 4.2 + ph[0] + u * 5) + .7 * math.sin(q * 8 + ph[1] - u * 9)) * (.6 + .5 * math.sin(u * 13 + ph[2]))
            v.append(P[i] + s * q * width / 2 * (1 + .06 * math.sin(u * 21 + ph[3])) + nr * lift)
            uv.append((u, j / k))
    for i in range(n - 1):
        for j in range(k):
            a = i * (k + 1) + j
            f.append((a, a + 1, a + k + 2, a + k + 1))
    o = mesh('scarf', v, f, m, True)
    layer = o.data.uv_layers.new(name='uv')
    for loop in o.data.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    so = o.modifiers.new('s', 'SOLIDIFY')
    so.thickness, so.offset = thick, 0
    sub = o.modifiers.new('ss', 'SUBSURF')
    sub.levels = sub.render_levels = 1
    objs = [o]
    if fringe:
        for i, sign in ((0, -1), (n - 1, 1)):
            p, s, nr, t = frames[i]
            for j in range(15):
                a = p + s * width / 2 * (j / 14 * 2 - 1)
                e = a + t * sign * rnd.uniform(.03, .05) + s * rnd.uniform(-.008, .008) + nr * rnd.uniform(-.008, .008)
                objs.append(tube([a, (a + e) / 2 + nr * .003, e], .0028, m, res=2))
    return objs


def flame(loc, s=.012, es=60, group_name=None):
    m = mat('flame', '#ffb060', 1, emit='#ff9a3c', es=es)
    o = lathe([(0, 0), (s * .55, s * .5), (s * .62, s * 1.1), (s * .4, s * 2.3), (s * .15, s * 3.4), (0, s * 4)], m, 16, loc, cap=False)
    o.visible_shadow = False
    if group_name:
        o.lightgroup = group_name
    return o


def rubble(x0, x1, y0, y1, n, mats, big=.16, seed=3, z=0, hill=None):
    """Broken masonry: a few shapes, scattered many times."""
    rnd = random.Random(seed)
    src = []
    for i in range(10):
        pts = [Vector((rnd.uniform(-1, 1), rnd.uniform(-.7, .7), rnd.uniform(-.5, .5))) for _ in range(11)]
        import bmesh
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        hull = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[g for g in hull['geom_interior'] if isinstance(g, bmesh.types.BMVert)], context='VERTS')
        d = bpy.data.meshes.new('chunk')
        bm.to_mesh(d)
        bm.free()
        src.append(d)
    if hill:  # a solid heap under the pieces, so none of them hang in the air
        w, h = (int(d / .06) + 2 for d in (x1 - x0, y1 - y0))
        v = []
        for j in range(h):
            for i in range(w):
                x, y = x0 + i * .06, y0 + j * .06
                lump = noise.noise(Vector((x * 2.3, y * 2.3, seed))) * .12 + noise.noise(Vector((x * 9, y * 9, seed))) * .05
                top = hill(x, y)
                v.append((x, y, z - .06 + top * (1 + lump * 1.5) + lump * min(1, top * 4)))
        mesh('heap', v, [(j * w + i, j * w + i + 1, j * w + w + i + 1, j * w + w + i) for j in range(h - 1) for i in range(w - 1)], mats[0])
    for i in range(n):
        d = src[rnd.randrange(10)]
        o = bpy.data.objects.new('r', d)
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        s = big * rnd.random() ** 2.6 + big * .05
        o.location = (x, y, z + (hill(x, y) if hill else 0) + s * .08)
        o.rotation_euler = [rnd.uniform(0, 6.3) for _ in range(3)]
        o.scale = (s, s * rnd.uniform(.6, 1), s * rnd.uniform(.6, 1))
        bpy.context.scene.collection.objects.link(o)
        if not d.materials:
            d.materials.append(mats[0])
        o.material_slots[0].link = 'OBJECT'
        o.material_slots[0].material = mats[rnd.randrange(len(mats))]
