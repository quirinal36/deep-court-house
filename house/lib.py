"""Building blocks for the house. Metres, X east, Y towards the park, Z up, origin at the
south-west roof corner on the ground floor (the same frame as Jeonju.blend and the DXFs).

Every mesh gets its UV map ('uv', in METRES) from the dominant axis of each face, so a finish has
the same scale everywhere and means the same thing in Cycles and in the web viewer.
A 'tint' corner colour multiplies the finish's colour, for planks and other repeated pieces.
"""
import math
import pathlib
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

STUDIO = pathlib.Path(__file__).resolve().parents[1]
ASSETS = STUDIO / 'assets'
OUT = STUDIO / 'out'


# ---------------------------------------------------------------- collections and objects
def coll(name, parent=None):
    """The collection `name`, made on first use. 'L1/Kitchen' nests Kitchen in L1."""
    up = bpy.context.scene.collection
    path = ''
    for part in name.split('/'):
        path = path + '/' + part if path else part
        c = bpy.data.collections.get(path)
        if not c:
            c = bpy.data.collections.new(path)
            up.children.link(c)
        up = c
    return up


def link(obj, where):
    (coll(where) if isinstance(where, str) else where).objects.link(obj)
    return obj


def from_bmesh(name, bm, mats, where, uv=True, smooth=False):
    """Finishes a bmesh as an object. `mats` is a material, its name, or a list of them."""
    from .mats import mat

    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    if uv:
        box_uv(bm)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        mesh.materials.append(mat(m) if isinstance(m, str) else m)
    if smooth:
        mesh.shade_smooth()
    return link(bpy.data.objects.new(name, mesh), where)


def box_uv(bm, only=None):
    layer = bm.loops.layers.uv.get('uv') or bm.loops.layers.uv.new('uv')
    for f in only or bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[layer].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a]


def tint(bm, faces, rgb):
    """Multiplies the finish on these faces by a linear rgb."""
    layer = bm.loops.layers.float_color.get('tint')
    if not layer:
        layer = bm.loops.layers.float_color.new('tint')
        for f in bm.faces:
            for l in f.loops:
                l[layer] = (1, 1, 1, 1)
    for f in faces:
        for l in f.loops:
            l[layer] = (*rgb, 1)


# ---------------------------------------------------------------- solids
def add_box(bm, lo, hi, bevel=0.0, mat_index=0, segments=1, matrix=None):
    """Adds a box to a bmesh; returns its faces. Bevel edges: a real edge always catches light."""
    lo, hi = Vector(lo), Vector(hi)
    made = bmesh.ops.create_cube(bm, size=1.0)
    verts = made['verts']
    size = hi - lo
    for v in verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + (lo + hi) / 2
    faces = {f for v in verts for f in v.link_faces}
    if bevel > 0:
        b = min(bevel, min(abs(s) for s in size) * 0.45)
        edges = list({e for v in verts for e in v.link_edges})
        out = bmesh.ops.bevel(
            bm, geom=edges, offset=b, offset_type='OFFSET', segments=segments, profile=0.5, affect='EDGES',
        )
        faces = {f for f in faces if f.is_valid} | set(out['faces'])
        faces |= {f for v in out['verts'] for f in v.link_faces}
    for f in faces:
        f.material_index = mat_index
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=list({v for f in faces for v in f.verts}))
    return list(faces)


def box(name, lo, hi, mat, where, bevel=0.0015, segments=1):
    bm = bmesh.new()
    add_box(bm, lo, hi, bevel, 0, segments)
    return from_bmesh(name, bm, mat, where, smooth=False)


def boxes(name, items, mats, where, bevel=0.0015, segments=1):
    """Many boxes as one object. items: (lo, hi) or (lo, hi, material index) or (.., tint rgb)."""
    bm = bmesh.new()
    tints = []
    for it in items:
        faces = add_box(bm, it[0], it[1], bevel, it[2] if len(it) > 2 else 0, segments)
        if len(it) > 3:
            tints.append((faces, it[3]))
    for faces, rgb in tints:
        tint(bm, faces, rgb)
    return from_bmesh(name, bm, mats, where)


def cylinder(name, a, b, radius, mat, where, sides=24, radius2=None, caps=True):
    """A round bar from point a to point b, smooth, with flat caps."""
    bm = bmesh.new()
    add_cylinder(bm, a, b, radius, sides, radius2, caps)
    return from_bmesh(name, bm, mat, where)


def add_cylinder(bm, a, b, radius, sides=24, radius2=None, caps=True, mat_index=0):
    a, b = Vector(a), Vector(b)
    d = b - a
    m = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    made = bmesh.ops.create_cone(
        bm, cap_ends=caps, segments=sides, radius1=radius, radius2=radius if radius2 is None else radius2,
        depth=d.length, matrix=m,
    )
    faces = {f for v in made['verts'] for f in v.link_faces}
    for f in faces:
        f.material_index = mat_index
        f.smooth = len(f.verts) == 4
    return list(faces)


def tube(name, points, radius, mat, where, cyclic=False, fillet=0.0, sides=6):
    """A bent bar through points, with rounded corners: chair frames, rails, taps, cables."""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = sides
    curve.use_fill_caps = True
    pts = [Vector(p) for p in points]
    if fillet:
        pts = round_corners(pts, fillet, cyclic)
    spline = curve.splines.new('POLY')
    spline.points.add(len(pts) - 1)
    for p, q in zip(spline.points, pts):
        p.co = (*q, 1)
    spline.use_cyclic_u = cyclic
    spline.use_smooth = True
    from .mats import mat as M

    # As a mesh, so that the baker and the exporter need no special case.
    temp = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(temp)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    bpy.data.curves.remove(curve)
    mesh.name = name
    bm = bmesh.new()
    bm.from_mesh(mesh)
    box_uv(bm)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.clear()
    mesh.materials.append(M(mat) if isinstance(mat, str) else mat)
    mesh.shade_smooth()
    return link(bpy.data.objects.new(name, mesh), where)


def round_corners(pts, r, cyclic=False, steps=6):
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        if not cyclic and i in (0, n - 1):
            out.append(p)
            continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        u, v = (a - p), (b - p)
        k = min(r, u.length * 0.49, v.length * 0.49)
        s, e = p + u.normalized() * k, p + v.normalized() * k
        for j in range(steps + 1):
            t = j / steps
            out.append(s * (1 - t) ** 2 + p * 2 * t * (1 - t) + e * t * t)
    return out


def prism(name, outline, z0, z1, mat, where, bevel=0.0):
    """Extrudes a plan outline [(x, y), ...] from z0 to z1."""
    bm = bmesh.new()
    add_prism(bm, outline, z0, z1)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES')
    return from_bmesh(name, bm, mat, where)


def add_prism(bm, outline, z0, z1, mat_index=0):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    ring = list(outline) if area > 0 else list(reversed(outline))
    low = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    faces = [bm.faces.new(list(reversed(low))), bm.faces.new(top)]
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        faces.append(bm.faces.new((low[i], low[j], top[j], top[i])))
    for f in faces:
        f.material_index = mat_index
    return faces


def soft_box(name, lo, hi, mat, where, radius=0.05, puff=0.03, cuts=10, seed=0, seam=None):
    """A cushion: a rounded box, blown out in the middle of each face, with faint creases."""
    rnd = random.Random(seed)
    lo, hi = Vector(lo), Vector(hi)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    half, mid = (hi - lo) / 2, (hi + lo) / 2
    r = min(radius, *(h * 0.95 for h in half))
    phase = [rnd.uniform(0, 6.28) for _ in range(6)]
    for v in bm.verts:
        c = v.co.copy()
        p = Vector([c[i] * half[i] for i in range(3)])
        core = Vector([max(-half[i] + r, min(half[i] - r, p[i])) for i in range(3)])
        d = p - core
        if d.length > 1e-9:
            p = core + d.normalized() * r
        # Puff along the thin axis most: that is how a filled cover behaves.
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            w = (1 - c[j] ** 2) * (1 - c[k] ** 2)
            p[i] += c[i] * abs(c[i]) ** 3 * puff * w
        crease = 0.12 * puff * math.sin(9 * c.x + phase[0] + 3 * c.y) * math.sin(7 * c.y + phase[1] + 2 * c.z)
        p += p.normalized() * crease if p.length else Vector()
        v.co = p + mid
    if uv_ok(bm):
        pass
    o = from_bmesh(name, bm, mat, where, smooth=True)
    if seam:
        edge = [
            (lo.x + r * .3, lo.y + r * .3), (hi.x - r * .3, lo.y + r * .3),
            (hi.x - r * .3, hi.y - r * .3), (lo.x + r * .3, hi.y - r * .3),
        ]
        tube(name + '_seam', [(x, y, mid.z) for x, y in edge], 0.003, seam, where, cyclic=True, fillet=r)
    return o


def uv_ok(bm):
    bm.normal_update()
    return True


# ---------------------------------------------------------------- walls with openings
def wall(name, axis, at, span, z, thickness, openings=(), outside='stucco_dark', inside='plaster_cream',
         reveal=None, where='L1/Walls', face=1, bump_cells=None):
    """A straight wall with rectangular holes.

    axis 'x' runs along x with its faces towards +-y; 'y' runs along y with faces towards +-x.
    `at` is the OUTSIDE face's coordinate and `face` (+1/-1) the direction the outside looks in;
    the wall grows inwards from there. openings: (from, to, bottom, top) along the span.
    Reveals take `reveal`, or the inside finish.
    """
    a0, a1 = span
    z0, z1 = z
    cuts = sorted({a0, a1, *(v for o in openings for v in o[:2] if a0 < v < a1)})
    levels = sorted({z0, z1, *(v for o in openings for v in o[2:4] if z0 < v < z1)})
    hole = lambda a, h: any(o[0] - 1e-6 <= a <= o[1] + 1e-6 and o[2] - 1e-6 <= h <= o[3] + 1e-6 for o in openings)
    solid = {
        (i, j): not hole((cuts[i] + cuts[i + 1]) / 2, (levels[j] + levels[j + 1]) / 2)
        for i in range(len(cuts) - 1) for j in range(len(levels) - 1)
    }
    outer, inner = at, at - face * thickness
    P = (lambda a, d, h: (a, d, h)) if axis == 'x' else (lambda a, d, h: (d, a, h))
    bm = bmesh.new()

    def quad(pts, index, look):
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(Vector(look)) < 0:
            f.normal_flip()
        f.material_index = index

    out = Vector(P(0, face, 0))
    along = Vector(P(1, 0, 0))
    for (i, j), full in solid.items():
        if not full:
            continue
        a, b, h, k = cuts[i], cuts[i + 1], levels[j], levels[j + 1]
        quad([P(a, outer, h), P(b, outer, h), P(b, outer, k), P(a, outer, k)], 0, out)
        quad([P(a, inner, h), P(b, inner, h), P(b, inner, k), P(a, inner, k)], 1, -out)
        for di, dj, pts, look in (
            (-1, 0, [P(a, outer, h), P(a, inner, h), P(a, inner, k), P(a, outer, k)], -along),
            (1, 0, [P(b, outer, h), P(b, inner, h), P(b, inner, k), P(b, outer, k)], along),
            (0, -1, [P(a, outer, h), P(b, outer, h), P(b, inner, h), P(a, inner, h)], Vector((0, 0, -1))),
            (0, 1, [P(a, outer, k), P(b, outer, k), P(b, inner, k), P(a, inner, k)], Vector((0, 0, 1))),
        ):
            if not solid.get((i + di, j + dj), False):
                quad(pts, 2, look)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
    return from_bmesh(name, bm, [outside, inside, reveal or inside], where)


def window(name, axis, at, span, z, face=1, parts=1, sashes=(), depth=0.09, frame=0.055, where='L1/Windows',
           mat='frame_dark', sill=None, setback=0.11, handles=True):
    """An aluminium window or sliding door with real profiles, gaskets, double glazing and handles.

    `at`, `axis` and `face` as in wall(); the frame's outer face lies `setback` inside the wall face.
    parts: a count, or the fractions at which mullions stand, e.g. (0.72,) for a wide pane and a narrow one.
    sashes: indices of the parts that open, drawn with their own, thicker sash and a handle.
    sill: how far an outside sill of folded metal stands proud of the wall, or None.
    """
    a0, a1 = span
    z0, z1 = z
    P = (lambda a, d, h: (a, at - face * d, h)) if axis == 'x' else (lambda a, d, h: (at - face * d, a, h))

    def bar(bm, a, b, d0, d1, h, k, index=0, bevel=0.0025):
        p, q = P(a, d0, h), P(b, d1, k)
        add_box(bm, [min(x, y) for x, y in zip(p, q)], [max(x, y) for x, y in zip(p, q)], bevel, index)

    bm = bmesh.new()
    d0, d1 = setback, setback + depth
    for a, b, h, k in (
        (a0, a0 + frame, z0, z1), (a1 - frame, a1, z0, z1),
        (a0 + frame, a1 - frame, z0, z0 + frame), (a0 + frame, a1 - frame, z1 - frame, z1),
    ):
        bar(bm, a, b, d0, d1, h, k)
    if isinstance(parts, int):
        parts = [i / parts for i in range(1, parts)]
    stops = [a0 + frame, *(a0 + (a1 - a0) * f for f in parts), a1 - frame]
    for s in stops[1:-1]:
        bar(bm, s - frame / 2, s + frame / 2, d0, d1, z0 + frame, z1 - frame)
    glass = bmesh.new()
    for i in range(len(stops) - 1):
        a = stops[i] + (frame / 2 if i else 0)
        b = stops[i + 1] - (frame / 2 if i < len(stops) - 2 else 0)
        h, k = z0 + frame, z1 - frame
        opens = i in sashes
        if opens:
            s = 0.052
            for p, q, u, v in (
                (a, a + s, h, k), (b - s, b, h, k), (a + s, b - s, h, h + s), (a + s, b - s, k - s, k),
            ):
                bar(bm, p + 0.002, q - 0.002, d0 + 0.012, d1 + 0.018, u + 0.002, v - 0.002, 0, 0.004)
            if handles:
                # A lever on the side away from the hinge, seen from inside.
                x, hz = b - s / 2, min(k - 0.25, max(h + 0.35, z0 + 1.02))
                bar(bm, x - 0.013, x + 0.013, d1 + 0.018, d1 + 0.026, hz - 0.035, hz + 0.035, 1, 0.003)
                bar(bm, x - 0.008, x + 0.008, d1 + 0.026, d1 + 0.052, hz - 0.008, hz + 0.008, 1, 0.002)
                bar(bm, x - 0.010, x + 0.010, d1 + 0.044, d1 + 0.056, hz - 0.125, hz + 0.010, 1, 0.004)
            a, b, h, k = a + s, b - s, h + s, k - s
        mid = d0 + depth * 0.5
        g = 0.007
        for u, v, r, t in ((a, a + g, h, k), (b - g, b, h, k), (a + g, b - g, h, h + g), (a + g, b - g, k - g, k)):
            bar(bm, u, v, mid - 0.019, mid + 0.019, r, t, 2, 0)
        for off in (-0.013, 0.009):
            bar(glass, a + 0.002, b - 0.002, mid + off, mid + off + 0.004, h + 0.002, k - 0.002, 0, 0)
    if sill is not None:
        bar(bm, a0 - 0.02, a1 + 0.02, -sill, d0 + 0.01, z0 - 0.024, z0 - 0.002, 3, 0.002)
        bar(bm, a0 - 0.02, a1 + 0.02, -sill, -sill + 0.002, z0 - 0.045, z0 - 0.022, 3, 0)
    f = from_bmesh(name, bm, [mat, 'steel_satin', 'rubber', 'cap_metal'], where)
    g = from_bmesh(name + '_glass', glass, 'glass', where)
    g['role'] = 'glass'
    return f, g


# ---------------------------------------------------------------- floors, cladding, walls of ribs
def planks(name, lo, hi, z, mat, where, along='y', width=0.19, length=(1.4, 2.2), gap=0.0006, thick=0.012,
           variation=0.16, seed=1, holes=()):
    """Floorboards, each with its own piece of veneer, tone and eased edges. lo/hi are (x, y);
    the top lies at z. holes: rectangles ((x0, y0), (x1, y1)) left empty."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    col = bm.loops.layers.float_color.new('tint')
    swap = along == 'x'
    (u0, v0), (u1, v1) = ((lo[1], lo[0]), (hi[1], hi[0])) if swap else (lo, hi)
    rects = [((a[1], a[0]), (b[1], b[0])) if swap else (a, b) for a, b in holes]
    n = max(1, round((u1 - u0) / width))
    w = (u1 - u0) / n
    e = 0.0012
    for i in range(n):
        a, b = u0 + i * w + gap, u0 + (i + 1) * w - gap
        v = v0 - rnd.uniform(0, length[0])
        while v < v1:
            l = rnd.uniform(*length)
            pieces = [(max(v + gap, v0), min(v + l - gap, v1))]
            v += l
            for (ha, hb), (hc, hd) in rects:
                if b > ha and a < hc:
                    pieces = [q for p in pieces for q in ((p[0], min(p[1], hb)), (max(p[0], hd), p[1]))
                              if q[1] - q[0] > 0.004]
            tone = 1 + rnd.gauss(0, variation * 0.45)
            warm = rnd.gauss(0, variation * 0.12)
            rgb = [max(0.35, tone + s * warm) for s in (1, 0, -1.2)]
            ou, ov, flip = rnd.uniform(0, 7), rnd.uniform(0, 7), rnd.choice((-1, 1))
            for c, d in pieces:
                if d - c < 0.01:
                    continue
                rings = [(a, c, b, d, z - thick), (a, c, b, d, z - e), (a + e, c + e, b - e, d - e, z)]
                loops = []
                for p, q, r, s, h in rings:
                    ring = [(p, q), (r, q), (r, s), (p, s)]
                    loops.append([bm.verts.new((y, x, h) if swap else (x, y, h)) for x, y in ring])
                faces = [loops[2]]
                for lo_, hi_ in zip(loops, loops[1:]):
                    faces += [[lo_[k], lo_[(k + 1) % 4], hi_[(k + 1) % 4], hi_[k]] for k in range(4)]
                for vs in faces:
                    f = bm.faces.new(vs if not swap else list(reversed(vs)))
                    for lp in f.loops:
                        x, y, h = lp.vert.co
                        across, down = (y, x) if swap else (x, y)
                        # Grain runs along v in the veneers used here.
                        lp[uv].uv = ((across - a) * flip + ou, down + ov + (z - h))
                        lp[col] = (*rgb, 1)
    return from_bmesh(name, bm, mat, where, uv=False)


def fluted(name, path, z, mat, where, pitch=0.13, depth=0.032, back=0.15, cyclic=False, steps=7, side=1,
           both=False, cap=None):
    """A wall cast against half-round ribs, following a plan path [(x, y), ...] (give curves as
    many points). The path is the line of the grooves on the ribbed side; the ribs bulge to the
    left of the direction of travel when side=1, to the right when side=-1. The wall is `back`
    thick behind it, ribbed there as well with both=True. z: (bottom, top); `cap`: a metal coping."""
    pts = [Vector((*p, 0)) for p in path]
    segs = [(a, b) for a, b in zip(pts, pts[1:])]
    total = sum((b - a).length for a, b in segs)
    n = max(1, round(total / pitch))
    p = total / n

    def at(s):
        for a, b in segs:
            l = (b - a).length
            if s <= l + 1e-9:
                return a.lerp(b, min(1, s / l)), (b - a).normalized()
            s -= l
        a, b = segs[-1]
        return b.copy(), (b - a).normalized()

    def normal(s):
        # Averaged over a rib, so that corners of the path do not tear the ribs.
        t = at(max(0, s - p / 2))[1] + at(min(total, s + p / 2))[1]
        return Vector((-t.y, t.x, 0)).normalized() * side

    front, rear = [], []
    for i in range(n):
        for k in range(steps + (i == n - 1)):
            t = k / steps
            s = (i + t) * p
            c, _ = at(s)
            rib = depth * math.sin(math.pi * t) ** 0.72
            front.append((c + normal(s) * rib, s, rib))
            rear.append((c - normal(s) * (back + (rib if both else 0)), s, 0))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    z0, z1 = z
    rows = [z0, z1]
    ring = {}
    for side_name, line in (('f', front), ('r', rear)):
        for i, (q, s, _) in enumerate(line):
            for j, h in enumerate(rows):
                ring[side_name, i, j] = bm.verts.new((q.x, q.y, h))

    def face(keys, uvs, smooth, index=0):
        vs = [ring[k] for k in keys]
        f = bm.faces.new(vs)
        f.smooth = smooth
        f.material_index = index
        for l, u in zip(f.loops, uvs):
            l[uv].uv = u

    m = len(front)
    for i in range(m - 1):
        s, t = front[i][1], front[i + 1][1]
        face([('f', i, 0), ('f', i + 1, 0), ('f', i + 1, 1), ('f', i, 1)], [(s, z0), (t, z0), (t, z1), (s, z1)], True)
        face([('r', i + 1, 0), ('r', i, 0), ('r', i, 1), ('r', i + 1, 1)], [(t, z0), (s, z0), (s, z1), (t, z1)], both)
        face([('f', i, 1), ('f', i + 1, 1), ('r', i + 1, 1), ('r', i, 1)],
             [(s, 0), (t, 0), (t, back), (s, back)], False)
    for i in (0, m - 1):
        face([('f', i, 0), ('f', i, 1), ('r', i, 1), ('r', i, 0)], [(0, z0), (0, z1), (back, z1), (back, z0)], False)
    # Grooves stay sharp, ribs stay round.
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for i in range(0, m, steps):
        for e in ring['f', i, 0].link_edges:
            if e.other_vert(ring['f', i, 0]) is ring['f', i, 1]:
                e.smooth = False
        if both:
            for e in ring['r', i, 0].link_edges:
                if e.other_vert(ring['r', i, 0]) is ring['r', i, 1]:
                    e.smooth = False
    for e in bm.edges:
        if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6:
            e.smooth = False
    o = from_bmesh(name, bm, mat, where, uv=False)
    if cap:
        line = [(q - normal(s) * 0, s) for q, s, _ in front[:: steps]] + [(front[-1][0], total)]
        edge = [(c + normal(s) * (depth + 0.012)) for c, s in line] + \
               [(c - normal(s) * (back + (depth if both else 0) + 0.012)) for c, s in reversed(line)]
        prism(name + '_cap', [(v.x, v.y) for v in edge], z1, z1 + 0.018, cap, where)
    return o


def arc(center, radius, start, end, steps=24):
    """Plan points on an arc, degrees counter-clockwise from east. radius may be (rx, ry)."""
    rx, ry = radius if isinstance(radius, (tuple, list)) else (radius, radius)
    return [
        (center[0] + rx * math.cos(math.radians(start + (end - start) * i / steps)),
         center[1] + ry * math.sin(math.radians(start + (end - start) * i / steps)))
        for i in range(steps + 1)
    ]


def curtain(name, axis, at, span, z, mat, where, waves=9, depth=0.05, seed=0, flare=0.25):
    """A hanging curtain in soft vertical folds, deeper at the hem."""
    rnd = random.Random(seed)
    a0, a1 = span
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    nu, nv = waves * 12, 14
    ph = [rnd.uniform(-0.5, 0.5) for _ in range(waves + 2)]
    cloth = (a1 - a0) * 1.9
    grid = []
    for i in range(nu + 1):
        t = i / nu
        w = t * waves
        k = int(w)
        shift = ph[k] * (1 - (w - k)) + ph[k + 1] * (w - k)
        col = []
        for j in range(nv + 1):
            h = j / nv
            drop = 1 - h
            swing = math.sin(2 * math.pi * w + shift * (0.5 + drop))
            d = depth * (0.55 + flare * drop) * swing + 0.004 * math.sin(5 * h + 3 * w)
            a = a0 + (a1 - a0) * t + 0.25 * depth * math.cos(4 * math.pi * w) * drop
            co = (a, at + d, z[0] + (z[1] - z[0]) * h) if axis == 'x' else (at + d, a, z[0] + (z[1] - z[0]) * h)
            col.append(bm.verts.new(co))
        grid.append(col)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (cloth * a / nu, (z[1] - z[0]) * b / nv)
    return from_bmesh(name, bm, mat, where, uv=False)


# ---------------------------------------------------------------- scans
_loaded = {}


def asset(key, part=None):
    """Loads a scanned model once; returns a hidden collection to instance. `part` keeps only the
    objects whose name contains it (sets such as rock_moss_set_01 hold several)."""
    tag = key + (':' + part if part else '')
    if tag in _loaded:
        return _loaded[tag]
    source = _loaded.get(key + ':*')
    if source is None:
        path = next((ASSETS / key).glob('*.gltf'))
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        source = [o for o in bpy.data.objects if o not in before]
        _loaded[key + ':*'] = source
        for o in source:
            for c in list(o.users_collection):
                c.objects.unlink(o)
    meshes = [o for o in source if o.type == 'MESH' and (not part or part in o.name)]
    if not meshes:
        raise KeyError('%s has no part %r: %s' % (key, part, [o.name for o in source]))
    c = bpy.data.collections.new('asset ' + tag)
    for o in meshes:
        c.objects.link(o)
    _loaded[tag] = c
    return c


def asset_parts(key):
    asset(key)
    return sorted(o.name for o in _loaded[key + ':*'] if o.type == 'MESH')


def place(key, at, where, turn=0.0, scale=1.0, part=None, tilt=(0, 0), center=False):
    """Stands an instance of a scan at `at` (degrees, uniform scale or (x, y, z)).
    center=True moves the part's own origin under it, for pieces laid out side by side in a set."""
    c = asset(key, part)
    if center and c.instance_offset.length == 0:
        pts = [o.matrix_world @ Vector(v) for o in c.objects for v in o.bound_box]
        c.instance_offset = (
            (min(p.x for p in pts) + max(p.x for p in pts)) / 2,
            (min(p.y for p in pts) + max(p.y for p in pts)) / 2,
            min(p.z for p in pts),
        )
    e = bpy.data.objects.new((part or key), None)
    e.empty_display_size = 0.1
    e.instance_type = 'COLLECTION'
    e.instance_collection = c
    e.location = at
    e.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    e.scale = (scale,) * 3 if not isinstance(scale, (tuple, list)) else scale
    return link(e, where)


def scatter(name, mesh_objects, matrices, where, pick=None, web='thin'):
    """Thousands of copies through one geometry-nodes-free instancer: a vertex per copy would lose
    rotation, so copies are joined in chunks of linked objects. Keep it under ~40,000.
    Objects carry web='thin' so the web export keeps only some of them."""
    rnd = random.Random(7)
    c = coll(where) if isinstance(where, str) else where
    made = []
    for i, m in enumerate(matrices):
        src = mesh_objects[pick(i) if pick else rnd.randrange(len(mesh_objects))]
        o = bpy.data.objects.new('%s.%05d' % (name, i), src.data if hasattr(src, 'data') else src)
        o.matrix_world = m
        o['web'] = web
        c.objects.link(o)
        made.append(o)
    return made


def pebble_meshes(n=6, size=0.02, mat='gravel_black', seed=3, flat=0.65, sub=2):
    """A few low stones for gravel beds."""
    rnd = random.Random(seed)
    from .mats import mat as M

    out = []
    for i in range(n):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        cuts = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() for _ in range(9)]
        for v in bm.verts:
            c = v.co.copy()
            for k in cuts:
                over = c.dot(k) - 0.78
                if over > 0:
                    c -= k * over * 0.85
            v.co = Vector((c.x * size * rnd.uniform(0.97, 1.03), c.y * size * 0.8, c.z * size * flat))
        box_uv(bm)
        mesh = bpy.data.meshes.new('pebble%d_%s' % (i, mat))
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(M(mat))
        mesh.shade_smooth()
        out.append(mesh)
    return out


def gravel(name, inside, z, where, count, mat='gravel_black', size=0.017, bounds=None, seed=5, spread=(0.6, 1.5)):
    """A bed of real stones. `inside(x, y)` says where; bounds ((x0, y0), (x1, y1)). Put a ground
    plane with the matching ground finish just under it: the stones only need to cover it."""
    rnd = random.Random(seed)
    stones = pebble_meshes(6, size, mat, seed)
    (x0, y0), (x1, y1) = bounds
    ms = []
    guard = 0
    while len(ms) < count and guard < count * 20:
        guard += 1
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if not inside(x, y):
            continue
        s = rnd.uniform(*spread)
        ms.append(
            Matrix.Translation((x, y, z + size * 0.25 * rnd.uniform(0, 1.6)))
            @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z')
            @ Matrix.Rotation(rnd.gauss(0, 0.35), 4, 'X')
            @ Matrix.Scale(s, 4)
        )
    return scatter(name, stones, ms, where)


# ---------------------------------------------------------------- lamps
def area_light(name, at, size, watts, where, color=(1, 0.86, 0.68), toward=(0, 0, -1), shape='RECTANGLE', spread=180):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape = shape
    d.size = size[0] if isinstance(size, (tuple, list)) else size
    if shape in ('RECTANGLE', 'ELLIPSE'):
        d.size_y = size[1] if isinstance(size, (tuple, list)) else size
    d.energy = watts
    d.color = color
    d.spread = math.radians(spread)
    o = bpy.data.objects.new(name, d)
    o.location = at
    o.rotation_euler = Vector(toward).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    return link(o, where)


def point_light(name, at, watts, where, color=(1, 0.8, 0.58), radius=0.05):
    d = bpy.data.lights.new(name, 'POINT')
    d.energy = watts
    d.color = color
    d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d)
    o.location = at
    return link(o, where)


def spot_light(name, at, watts, where, toward=(0, 0, -1), angle=55, blend=0.6, color=(1, 0.85, 0.66), radius=0.03):
    d = bpy.data.lights.new(name, 'SPOT')
    d.energy = watts
    d.color = color
    d.spot_size = math.radians(angle)
    d.spot_blend = blend
    d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d)
    o.location = at
    o.rotation_euler = Vector(toward).to_track_quat('-Z', 'Y').to_euler()
    return link(o, where)
