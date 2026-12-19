"""Shapes the living room needs beyond lib: carved wood, turned pieces, cord, settled cushions,
drapes and strap leaves. Furniture is built facing +y at the origin and then set down."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from . import lib as L
from . import mats

MADE = L.STUDIO / 'made'
F = 'L1/Living'


def settle(objs, at, turn=0.0, z=0.0):
    """Turns objects built at the origin and sets them down."""
    m = Matrix.Translation((at[0], at[1], z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    for o in objs:
        o.matrix_world = m @ o.matrix_basis
    return objs


def again(objs, where=F):
    """Linked copies: the same meshes a second time."""
    out = []
    for o in objs:
        c = bpy.data.objects.new(o.name, o.data)
        c.matrix_basis = o.matrix_basis.copy()
        out.append(L.link(c, where))
    return out


def spline(pts, n=8):
    """Catmull-Rom through tuples of any length (positions and sizes together)."""
    p = np.array(pts, dtype=float)
    p = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1 : i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


def curve_points(pts, n=8):
    return [Vector(p[:3]) for p in spline(pts, n)]


def sweep(bm, pts, up=(0, 0, 1), sides=12, n=6, square=1.0, index=0, shift=0.0, ends=True):
    """Carved wood: an oval section swept along a curve. pts: (x, y, z, half width, half height[, lean]).
    `up` is the direction of the section's height, leaned sideways by `lean` radians along the way."""
    uv = bm.loops.layers.uv.get('uv') or bm.loops.layers.uv.new('uv')
    path = spline([tuple(p) + (0.0,) * (6 - len(p)) for p in pts], n)
    rings = []
    for i, p in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        rings.append((Vector(p[:3]), (Vector(b[:3]) - Vector(a[:3])).normalized(), p[3], p[4], p[5]))
    if ends:  # rounded ends
        c, t, w, h, k = rings[0]
        head = [(c - t * min(w, h) * math.sin(q), t, w * math.cos(q), h * math.cos(q), k) for q in (1.45, 1.0, 0.5)]
        c, t, w, h, k = rings[-1]
        tail = [(c + t * min(w, h) * math.sin(q), t, w * math.cos(q), h * math.cos(q), k) for q in (0.5, 1.0, 1.45)]
        rings = head + rings + tail
    rows, run, prev = [], 0.0, None
    for c, t, w, h, k in rings:
        s = t.cross(Vector(up)).normalized()
        u = s.cross(t).normalized()
        s, u = s * math.cos(k) + u * math.sin(k), u * math.cos(k) - s * math.sin(k)
        run += (c - prev).length if prev is not None else 0
        prev = c
        ring = []
        for j in range(sides):
            q = 2 * math.pi * j / sides
            x, y = math.cos(q), math.sin(q)
            if square != 1.0:
                x, y = math.copysign(abs(x) ** square, x), math.copysign(abs(y) ** square, y)
            ring.append(bm.verts.new(c + s * x * w + u * y * h))
        rows.append((ring, run, math.pi * (w + h)))
    for (r0, v0, g0), (r1, v1, g1) in zip(rows, rows[1:]):
        girth = max(g0, g1)
        for j in range(sides):
            m = (j + 1) % sides
            f = bm.faces.new((r0[j], r0[m], r1[m], r1[j]))
            f.smooth = True
            f.material_index = index
            for l, q in zip(f.loops, ((j, v0), (j + 1, v0), (j + 1, v1), (j, v1))):
                l[uv].uv = (shift + q[0] / sides * girth, shift * 1.7 + q[1])
    for ring in (rows[0][0][::-1], rows[-1][0]):
        f = bm.faces.new(ring)
        f.material_index = index
        f.smooth = ends
        for l in f.loops:
            l[uv].uv = (shift + l.vert.co.x, shift + l.vert.co.y)


def finish(name, bm, mat, where=F, uv=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.from_bmesh(name, bm, mat, where, uv=uv)


def lathe(name, profile, mat, where=F, sides=40, at=(0, 0, 0), crisp=False):
    """Turned pieces. profile: (radius, z) from the foot up, outside then inside."""
    bm = bmesh.new()
    add_lathe(bm, profile, sides, crisp=crisp)
    o = finish(name, bm, mat, where, uv=True)
    o.location = at
    return o


def add_lathe(bm, profile, sides=40, index=0, crisp=False):
    # A point just inside each end of a long run keeps the smooth shading flat along it.
    close = [profile[0]]
    for a, b in zip(profile, profile[1:]) if crisp else ():
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d > 0.008:
            k = 0.0016 / d
            close += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (k, 1 - k)]
        close.append(b)
    rows, profile = [], close if crisp else profile
    for r, z in profile:
        if r < 1e-6:
            rows.append([bm.verts.new((0, 0, z))] * sides)
        else:
            rows.append([bm.verts.new((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), z)) for k in range(sides)])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            m = (k + 1) % sides
            vs = [a[k], a[m], b[m], b[k]]
            vs = [v for i, v in enumerate(vs) if v not in vs[:i]]
            if len(vs) > 2:
                f = bm.faces.new(vs)
                f.smooth = True
                f.material_index = index


def pipe(bm, pts, r, sides=6, cyclic=True, index=0):
    """A light round cord: piping and leads."""
    n = len(pts)
    rows = []
    for i, p in enumerate(pts):
        a = pts[i - 1] if cyclic or i else p
        b = pts[(i + 1) % n] if cyclic or i < n - 1 else p
        t = (b - a).normalized()
        s = t.cross(Vector((0.31, 0.17, 0.93))).normalized()
        u = s.cross(t)
        rows.append([bm.verts.new(p + (s * math.cos(2 * math.pi * k / sides) + u * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(n if cyclic else n - 1):
        a, b = rows[i], rows[(i + 1) % n]
        for k in range(sides):
            f = bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
            f.smooth = True
            f.material_index = index


def blown_glass():
    """Solid glass that bends light, for carafes and tumblers; shadows pass straight through it."""
    name = 'blown_glass'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    body = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    for k, v in {'Base Color': (0.97, 0.985, 0.98, 1), 'Roughness': 0.0, 'IOR': 1.47, 'Transmission Weight': 1.0}.items():
        body.inputs[k].default_value = v
    ray, clear, mix = (t.nodes.new('ShaderNode' + k) for k in ('LightPath', 'BsdfTransparent', 'MixShader'))
    clear.inputs['Color'].default_value = (0.95, 0.96, 0.955, 1)
    t.links.new(ray.outputs['Is Shadow Ray'], mix.inputs['Fac'])
    t.links.new(body.outputs['BSDF'], mix.inputs[1])
    t.links.new(clear.outputs['BSDF'], mix.inputs[2])
    t.links.new(mix.outputs['Shader'], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    return m


def glass_sheet(name, lo, hi, where=F, bevel=0.0015):
    """Clear faces, green rim."""
    bm = bmesh.new()
    L.add_box(bm, lo, hi, bevel)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 0 if abs(f.normal.z) > 0.9 else 1
    o = L.from_bmesh(name, bm, ['glass', 'glass_edge'], where)
    o['role'] = 'glass'
    return o


_kept = {}


def cushion(name):
    """A cushion settled by living_soft.py, with its piping, as a mesh centred on the origin."""
    key = 'cushion ' + name
    if key in bpy.data.meshes:
        return bpy.data.meshes[key]
    if not _kept:
        with np.load(MADE / 'living' / 'cushions.npz') as f:
            _kept.update({k: f[k] for k in f.files})
    co, flat, faces, seams = (_kept[name + k] for k in ('_co', '_flat', '_faces', '_seams'))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    vs = [bm.verts.new(p) for p in co.tolist()]
    rnd = random.Random(name)
    ou, ov = 0.985 + rnd.uniform(-0.12, 0.12), rnd.uniform(0, 1.1)
    for q in faces.tolist():
        f = bm.faces.new([vs[i] for i in q])
        f.smooth = True
        p = flat[q]
        a = int(np.argmax(np.abs(np.cross(p[2] - p[0], p[3] - p[1]))))
        for l, c in zip(f.loops, p):
            u, v = ((c[1], c[2]), (c[0], c[2]), (c[0], c[1]))[a]
            l[uv].uv = (ou + u, ov + v)
    bm.normal_update()
    for ring in seams.tolist():
        pipe(bm, [vs[i].co + vs[i].normal * 0.0012 for i in ring], 0.0037, 4)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats.mat('leather_sofa'))
    return mesh


def book(name, w, l, t, cover):
    """A hardback lying flat, its spine along -x, with a drawn jacket."""
    c = 0.0025
    art = mats.picture('living_book_' + cover, MADE / 'art' / ('living_book_%s.png' % cover), 0.42)
    cloth = {'a': (0.70, 0.64, 0.54), 'b': (0.026, 0.044, 0.038), 'c': (0.80, 0.78, 0.73)}[cover]
    bm = bmesh.new()
    L.add_box(bm, (-w / 2 + 0.004, -l / 2 + 0.003, c), (w / 2 - 0.004, l / 2 - 0.003, t - c), 0.0008, 1)
    hard = L.add_box(bm, (-w / 2, -l / 2, 0), (w / 2, l / 2, c), 0.0008, 0)
    hard += L.add_box(bm, (-w / 2, -l / 2, t - c), (w / 2, l / 2, t), 0.0008, 0)
    hard += L.add_box(bm, (-w / 2 - 0.002, -l / 2, 0.0005), (-w / 2 + 0.003, l / 2, t - 0.0005), 0.002, 0, 2)
    L.tint(bm, hard, cloth)
    body = L.from_bmesh(name, bm, ['plastic_white', 'paper'], F)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    x0, x1, y = -w / 2 + 0.003, w / 2 - 0.001, l / 2 - 0.001
    f = bm.faces.new([bm.verts.new((a, b, t + 0.0002)) for a, b in ((x0, -y), (x1, -y), (x1, y), (x0, y))])
    for lp, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = q
    return [body, L.from_bmesh(name + '_cover', bm, art, F, uv=False)]


def drape(name, x0, x1, y, z0, z1, pleats, seed):
    """A lined linen curtain drawn to the side: pinched at the heading, falling in uneven folds."""
    rnd = random.Random(seed)
    per, nv = 24, 30
    nu = pleats * per
    # Where each pleat sits at the top (even) and at the hem (wandering).
    top = [i / pleats for i in range(pleats + 1)]
    hem = [0.0]
    for i in range(pleats):
        hem.append(hem[-1] + rnd.uniform(0.85, 1.2))
    hem = [h / hem[-1] for h in hem]
    deep = [rnd.uniform(0.75, 1.2) for _ in range(pleats + 1)]
    lean = [rnd.uniform(-0.5, 0.5) for _ in range(pleats + 1)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    cloth = pleats * 0.215
    grid = []
    for i in range(nu + 1):
        p = min(pleats - 1, i // per)
        f = i / per - p
        col = []
        for j in range(nv + 1):
            h = (j / nv) ** 0.85  # 0 at the hem; closer rows near the heading
            drop = 1 - h
            k = min(1, drop * 1.5) ** 0.8
            a = (top[p] + (top[p + 1] - top[p]) * f) * (1 - k) + (hem[p] + (hem[p + 1] - hem[p]) * f) * k
            amp = deep[p] * (1 - f) + deep[p + 1] * f
            # Heading: narrow pinched pleats; lower down: broad, rounded folds.
            pinch = math.exp(-((f - 0.5) / 0.13) ** 2) * 1.25 - 0.35
            soft = -math.cos(2 * math.pi * f) * 0.9 + 0.22 * math.sin(4 * math.pi * f + lean[p] * 3) * k
            m = min(1, max(0, (drop - 0.02) / 0.16))
            m = m * m * (3 - 2 * m)
            d = 0.030 * pinch * (1 - m) + 0.032 * amp * soft * m
            d += 0.006 * noise.noise(Vector((a * 9, h * 5, seed))) * m
            x = x0 + (x1 - x0) * a - 0.020 * math.sin(4 * math.pi * f) * m * amp
            x += 0.010 * noise.noise(Vector((a * 4, h * 2.2, seed + 9))) * m
            col.append(bm.verts.new((x, y + d, z0 + (z1 - z0) * h)))
        grid.append(col)
    double = []
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            f.smooth = True
            if j < 1 or j >= nv - 1:
                double.append(f)
            for l, (p, q) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (cloth * p / nu, (q / nv) ** 0.85 * (z1 - z0))
    L.tint(bm, double, (0.90, 0.89, 0.87))  # cloth turned over: less light comes through
    return L.from_bmesh(name, bm, 'curtain_linen', F, uv=False)


def strap_leaf(bm, uv, root, turn, rise, length, half, droop, rnd, buckle=0.0, age=0.0):
    """A strap that leaves the stem at `rise`, bends over by `droop` radians and narrows to a point.
    buckle: radians by which its own weight has folded it part of the way along; age: 0 fresh .. 1 yellowing."""
    n = 16
    side = Vector((-math.sin(turn), math.cos(turn), 0))
    out = Vector((math.cos(turn), math.sin(turn), 0))
    p, a = root.copy(), rise
    wave, ph, twist = rnd.uniform(0.002, 0.006), rnd.uniform(0, 6), rnd.gauss(0, 0.35)
    sway, tone, warm = rnd.gauss(0, 0.45), rnd.uniform(0.70, 1.15), rnd.uniform(0.95, 1.1)
    give = rnd.uniform(0.35, 0.7)
    rows = []
    for i in range(n + 1):
        t = i / n
        d = (out * math.cos(a) + Vector((0, 0, math.sin(a))) + side * sway * t * 0.5).normalized()
        s = (side - d * side.dot(d)).normalized()
        up = s.cross(d) * -1
        if up.dot(Vector((0, 0, math.cos(a))) - out * math.sin(a)) < 0:
            up = -up
        k = twist * t
        s, up = s * math.cos(k) + up * math.sin(k), up * math.cos(k) - s * math.sin(k)
        w = half * (0.42 + 0.58 * min(1, t / 0.25)) * (1 - max(0, (t - 0.4) / 0.6) ** 2.1)
        w = max(w, 0.0008)
        fold = 0.30 * (1 - t * 0.6)
        rows.append([bm.verts.new(p + s * (j * w) + up * (abs(j) * w * fold + wave * math.sin(ph + t * 15 + j * 1.5) * abs(j)))
                     for j in (-1, -0.5, 0, 0.5, 1)])
        p = p + d * (length / n)
        a -= droop / n * (0.45 + 1.1 * t)
        a -= buckle / n * 5.0 * math.exp(-((t - give) / 0.11) ** 2)
        a = max(a, -1.75)  # past hanging straight down it goes no further
    made = []
    for i in range(n):
        for j in range(4):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            made.append(f)
            for l, (u, v) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (0.02 + 0.96 * u / 4, 0.003 + 0.994 * v / n)
    L.tint(bm, made, (tone * (warm + 1.3 * age), tone * (1 + 0.35 * age), tone * (0.92 - 0.2 * age)))
