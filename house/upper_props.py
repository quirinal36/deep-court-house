"""Furniture and small things for the upper floor, built round the origin and then set down with
`moved`. Generic designs; sizes from the film and from what such things measure."""
import contextlib
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import lib as L
from . import mats
from .mats import srgb

ART = L.STUDIO / 'made' / 'art'

mats.SCANS.update({
    # the tunnel's veneer: the film shows it calm, its figure hardly darker than its ground
    'up_tunnel': dict(scan='white_oak_veneer', size=1.35, color='#aa8453', flat=0.95, contrast=0.5, rough=(0.34, 0.52), normal=0.12),
    'up_tunnel_edge': dict(scan='white_oak_veneer', size=1.35, color='#efe5cf', flat=0.95, contrast=0.35, rough=(0.4, 0.55), normal=0.14),
    'up_desk': dict(scan='mocha_oak_veneer', turn=90, size=1.1, color='#7c5c40', flat=0.85, contrast=1.6, rough=(0.34, 0.55), normal=0.5, coat=0.06),
    'up_oak': dict(scan='white_oak_veneer', size=1.1, color='#c9a173', flat=0.8, contrast=0.8, rough=(0.36, 0.58), normal=0.45),
    'up_shelf': dict(scan='mocha_oak_veneer', turn=90, size=1.0, color='#a98a66', flat=0.8, contrast=1.5, rough=(0.4, 0.6), normal=0.5),
    'up_slat': dict(scan='mocha_oak_veneer', turn=90, size=0.9, color='#7d4f30', flat=0.85, contrast=2.6, rough=(0.32, 0.5), normal=0.5, coat=0.08),
    'up_straw': dict(scan='rough_linen', size=0.32, color='#d8bd84', flat=0.85, rough=(0.6, 0.85), normal=1.8),
    'up_rose': dict(scan='rough_linen', size=0.35, color='#d9b7af', flat=0.92, contrast=0.5, rough=(0.6, 0.8), normal=0.35, sheen=0.4),
    'up_quilt': dict(scan='upper_quilt', size=0.80, color='#e0c0b8', flat=1.0, contrast=0.6, rough=(0.45, 0.7), normal=1.0, sheen=0.35),
    'up_quilt_pad': dict(scan='upper_quilt', size=0.56, color='#d3bbc0', flat=1.0, contrast=0.4, rough=(0.5, 0.75), normal=0.7, sheen=0.3),
    'up_white': dict(scan='rough_linen', size=0.4, color='#ece8df', flat=0.9, contrast=0.7, rough=(0.75, 0.95), normal=0.6, sheen=0.2),
    'up_grey': dict(scan='rough_linen', size=0.62, color='#8d8d88', flat=0.9, contrast=2.0, rough=(0.8, 1), normal=1.3, sheen=0.25),
    'up_navy': dict(scan='rough_linen', size=0.4, color='#4a5664', flat=0.9, contrast=1.3, rough=(0.8, 1), normal=0.95, sheen=0.2),
    'up_terry': dict(scan='upper_loops', size=0.15, color='#6b5140', flat=1.0, rough=(0.9, 1), normal=0.8, sheen=0.25),
    'up_terry_white': dict(scan='upper_loops', size=0.15, color='#eee9dd', flat=1.0, contrast=0.8, rough=(0.9, 1), normal=0.8, sheen=0.2),
    'up_terry_sand': dict(scan='upper_loops', size=0.15, color='#8d8070', flat=1.0, contrast=0.7, rough=(0.9, 1), normal=0.8, sheen=0.15),
    'up_throw': dict(scan='upper_loops', size=0.36, color='#a39480', flat=1.0, contrast=0.65, rough=(0.9, 1), normal=0.55, sheen=0.25),
    'up_sheer': dict(scan='rough_linen', size=0.35, color='#f0e8da', flat=0.95, contrast=1.1, rough=(0.8, 1), normal=0.5, sheen=0.1, thin=0.45),
    'up_blind': dict(scan='rough_linen', size=0.22, color='#eeeae0', flat=0.95, contrast=0.4, rough=(0.8, 1), normal=0.25, thin=0.6),
    'up_mesh': dict(scan='rough_linen', size=0.10, color='#dfe0de', flat=0.95, rough=(0.5, 0.7), normal=1.2, thin=0.25),
    'up_canvas': dict(scan='rough_linen', size=0.35, color='#5d6268', flat=0.95, rough=(0.8, 0.95), normal=1.0, sheen=0.2),
    'up_cord': dict(scan='rough_linen', size=0.14, color='#cdb892', flat=0.9, rough=(0.7, 0.9), normal=2.4),
    'up_tile': dict(scan='smooth_concrete_floor', size=2.2, color='#d3cfc5', flat=1.0, contrast=0.18, rough=(0.22, 0.4), normal=0.1),
    'up_tile_floor': dict(scan='smooth_concrete_floor', size=1.9, color='#a29e95', flat=1.0, contrast=0.3, rough=(0.38, 0.6), normal=0.25),
    'up_rug': dict(scan='rough_linen', size=0.55, color='#c2b8a6', flat=0.8, contrast=1.5, rough=(0.9, 1), normal=2.2, sheen=0.5),
    'up_plush': dict(scan='rough_linen', size=0.12, color='#b98a55', flat=0.95, rough=(0.9, 1), normal=2.0, sheen=0.3),
})
mats.PLAIN.update({
    'up_any': ('#ffffff', 0.38, 0, {}),  # painted or plastic things, coloured by their tint
    'up_matt': ('#ffffff', 0.75, 0, {}),
    'up_post': ('#b3aca0', 0.30, 1.0, {}),  # the brushed steel posts of the daughter's shelves
    'up_bronze': ('#7a6350', 0.34, 1.0, {}),
    'up_mirror': ('#eef0ee', 0.02, 1.0, {}),
    'up_top_grey': ('#6f7675', 0.45, 0, {}),  # the wife's desk
    'up_wardrobe': ('#e7e6e1', 0.38, 0, {}),
    'up_grout': ('#8e8a82', 0.9, 0, {}),
    'up_taupe': ('#786656', 0.34, 0, {}),  # the basin, darker than the shared taupe in this light
    'up_wool': ('#b9ae9b', 0.95, 0, {'Sheen Weight': 0.35, 'Sheen Roughness': 0.5}),  # loops of rugs
    'up_tuft': ('#ffffff', 0.95, 0, {'Sheen Weight': 0.25, 'Sheen Roughness': 0.5}),  # loops of towels, coloured by their tint
    'up_soap': ('#e6d9b4', 0.35, 0, {'Subsurface Weight': 0.3}),
})
mats.GLOW.update({
    'up_led': ((1.0, 0.82, 0.50), 10.0),
    'up_lamp': ((1.0, 0.80, 0.56), 9.0),
})


# ---------------------------------------------------------------- tools
@contextlib.contextmanager
def moved(at=(0, 0, 0), turn=0.0, scale=1.0):
    """Everything made inside is built round the origin, then turned (degrees) and set down at `at`."""
    before = set(_mine())
    yield
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(scale, 4)
    for name in _mine():
        if name not in before:
            o = bpy.data.objects[name]
            if o.type == 'MESH':
                o.data.transform(m)
            else:
                o.matrix_basis = m @ o.matrix_basis


def _mine():
    """Names of everything in the upper floor's collections."""
    return [o.name for c in bpy.data.collections if c.name.startswith(('L2/', 'Light/upper')) for o in c.objects]


def C(h, k=1.0):
    return tuple(c * k for c in srgb(h))


def paint(obj, rgb):
    """Tints a whole object."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    L.tint(bm, bm.faces, rgb)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def lathe(name, profile, at, mat, where, sides=32, color=None, axis=(0, 0, 1), sharp=40):
    """Turns a profile [(radius, height), ...] round an axis through `at`."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    m = Matrix.Translation(at) @ Vector(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    rings, length, s = [], [], 0.0
    for k, (r, z) in enumerate(profile):
        if k:
            s += math.dist(profile[k - 1], (r, z))
        length.append(s)
        if r < 1e-6:
            rings.append([bm.verts.new(m @ Vector((0, 0, z)))] * sides)
        else:
            rings.append([bm.verts.new(m @ Vector((r * math.cos(a), r * math.sin(a), z)))
                          for a in (2 * math.pi * i / sides for i in range(sides))])
    R = max(r for r, _ in profile)
    for k in range(len(rings) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            vs = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
            uvs = [(u * 6.283 / sides * R, length[q]) for u, q in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
            keep = [n for n in range(4) if vs[n] not in vs[:n]]
            if len(keep) < 3:
                continue
            f = bm.faces.new([vs[n] for n in keep])
            f.smooth = True
            for l, n in zip(f.loops, keep):
                l[uv].uv = uvs[n]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle() > math.radians(sharp):
            e.smooth = False
    if color:
        L.tint(bm, bm.faces, color)
    return L.from_bmesh(name, bm, mat, where, uv=False)


def ball(name, at, size, mat, where, color=None, sub=3, squash=2.0):
    """A superellipsoid: 2 a sphere, 4 a pebble-like cushion. size: half axes."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        c = v.co
        k = sum(abs(a) ** squash for a in c) ** (-1 / squash)
        v.co = Vector([a * k * s + p for a, s, p in zip(c, size, at)])
    if color:
        L.tint(bm, bm.faces, color)
    return L.from_bmesh(name, bm, mat, where, smooth=True)


def sweep(name, outline, depth, at, mat, where, bevel=0.002, axis='y', color=None):
    """A flat shape [(u, v), ...] in the x-z plane (axis 'y') or y-z plane (axis 'x'), `depth` thick."""
    bm = bmesh.new()
    P = (lambda u, v, d: (u + at[0], d + at[1], v + at[2])) if axis == 'y' else (lambda u, v, d: (d + at[0], u + at[1], v + at[2]))
    a = [bm.verts.new(P(u, v, 0)) for u, v in outline]
    b = [bm.verts.new(P(u, v, depth)) for u, v in outline]
    bm.faces.new(a), bm.faces.new(b[::-1])
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.6], offset=bevel, segments=1, affect='EDGES')
    if color:
        L.tint(bm, bm.faces, color)
    return L.from_bmesh(name, bm, mat, where)


def card(name, centre, size, normal, image, where, cell=(0, 0, 1, 1), thick=0.0015, up=(0, 0, 1), rough=0.6):
    """A printed sheet or panel with part of a picture on its front: cell = (u0, v0, u1, v1)."""
    n = Vector(normal).normalized()
    u = Vector(up).cross(n)
    if u.length < 1e-4:
        u = Vector((1, 0, 0))
    u.normalize()
    v = n.cross(u)
    c, (w, h) = Vector(centre), size
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new('uv')
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    front = [bm.verts.new(c + u * a * w / 2 + v * b * h / 2 + n * thick) for a, b in q]
    back = [bm.verts.new(c + u * a * w / 2 + v * b * h / 2) for a, b in q]
    f = bm.faces.new(front)
    for l, (s, t) in zip(f.loops, ((cell[0], cell[1]), (cell[2], cell[1]), (cell[2], cell[3]), (cell[0], cell[3]))):
        l[layer].uv = (s, t)
    rest = [bm.faces.new(back[::-1])] + [bm.faces.new((front[i], back[i], back[(i + 1) % 4], front[(i + 1) % 4])) for i in range(4)]
    for g in rest:
        g.material_index = 1
    return L.from_bmesh(name, bm, [mats.picture('art ' + image, ART / image, rough), 'paper'], where, uv=False)


def grid_cell(i, cols=4, rows=4):
    c, r = i % cols, rows - 1 - i // cols % rows
    return c / cols + 0.004, r / rows + 0.004, (c + 1) / cols - 0.004, (r + 1) / rows - 0.004


def timber(name, items, mat, where, bevel=0.0015, segments=1):
    """Boxes of wood as L.boxes, but each with its grain along its longest side and its own piece of veneer."""
    rnd = random.Random(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    sets = []
    for it in items:
        faces = L.add_box(bm, it[0], it[1], bevel, 0, segments)
        sets.append((faces, it, [abs(b - a) for a, b in zip(it[0], it[1])]))
    bm.normal_update()
    for faces, it, size in sets:
        g = max(range(3), key=lambda i: size[i])
        du, dv = rnd.uniform(0, 7), rnd.uniform(0, 7)
        for f in faces:
            n = max(range(3), key=lambda i: abs(f.normal[i]))
            for l in f.loops:
                c = l.vert.co
                if n == g:  # end grain
                    a, b = [i for i in range(3) if i != g]
                    l[uv].uv = (c[a] + du, c[b] * 0.2 + dv)
                else:
                    l[uv].uv = (c[3 - n - g] + du, c[g] + dv)
        L.tint(bm, faces, it[3] if len(it) > 3 else (1, 1, 1))
    return L.from_bmesh(name, bm, mat, where, uv=False)


def board(name, lo, hi, mat, where, bevel=0.0015, segments=1):
    return timber(name, [(lo, hi)], mat, where, bevel, segments)


# ---------------------------------------------------------------- books
def books(name, at, along, face, length, where, heights=(0.19, 0.25), depths=(0.13, 0.17), kids=False, seed=0, lean=True):
    """A row of books standing on a shelf. `at`: the left front corner seen from the reader, `along`
    the way the row runs and `face` the way the spines look, both as unit (x, y)."""
    rnd = random.Random(seed)
    a, f = Vector((*along, 0)), Vector((*face, 0))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    s = 0.0
    lift = Vector((0, 0, 1))
    series = None
    while True:
        if series and rnd.random() < 0.6:
            w, h, d, cell = series
            cell += 1
        else:
            w = rnd.uniform(0.006, 0.02) if kids and rnd.random() < 0.6 else rnd.uniform(0.012, 0.038)
            h, d, cell = rnd.uniform(*heights), rnd.uniform(*depths), rnd.randrange(32)
        series = (w, h, d, cell)
        if s + w > length:
            break
        back = rnd.uniform(0, 0.012)
        p = Vector(at) + a * s - f * back
        tip = 0.0
        if lean and s + w > length - 0.06 and rnd.random() < 0.7:
            tip = math.radians(rnd.uniform(6, 14))
        u0, v0 = (cell % 32) / 32, 0.5 if kids else 0.0

        def P(x, y, z):
            # x along the row, y into the shelf, z up; tip leans the last book on its neighbours
            if tip:
                x, z = x * math.cos(tip) - z * math.sin(tip) + h * math.sin(tip), x * math.sin(tip) + z * math.cos(tip)
            return bm.verts.new(p + a * x - f * y + lift * z)

        def quad(pts, cellpts, index, smooth=False):
            q = bm.faces.new([P(*c) for c in pts])
            q.material_index = index
            q.smooth = smooth
            for l, t in zip(q.loops, cellpts):
                l[uv].uv = t

        flat = [(u0 + 0.012, v0 + 0.004)] * 4
        t = 0.0025 if w > 0.012 else 0.0012
        # the spine, a little round
        n = 4
        bow = 0.004 if w > 0.014 else 0.0005
        xs = [w * k / n for k in range(n + 1)]
        ys = [bow * (2 * k / n - 1) ** 2 for k in range(n + 1)]
        for k in range(n):
            quad([(xs[k], ys[k], 0), (xs[k + 1], ys[k + 1], 0), (xs[k + 1], ys[k + 1], h), (xs[k], ys[k], h)],
                 [(u0 + (k + i) / n / 32, v0 + j / 2) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))], 0)
            quad([(xs[k], ys[k], h), (xs[k + 1], ys[k + 1], h), (xs[k + 1], bow + t, h), (xs[k], bow + t, h)], flat, 0)
        for x0, x1 in ((0, t), (w - t, w)):
            quad([(x0, bow, h), (x1, bow, h), (x1, d, h), (x0, d, h)], flat, 0)
            quad([(x1, d, 0), (x0, d, 0), (x0, d, h), (x1, d, h)], flat, 0)
        for x in (0, w):
            quad([(x, bow, 0), (x, d, 0), (x, d, h), (x, bow, h)], flat, 0)
        for x in (t, w - t):
            quad([(x, bow, 0), (x, d, 0), (x, d, h), (x, bow, h)], flat, 0)
        k = 0.003
        quad([(t, bow + t, h - k), (w - t, bow + t, h - k), (w - t, d - k, h - k), (t, d - k, h - k)], [(0, 0)] * 4, 1)
        quad([(w - t, d - k, 0), (t, d - k, 0), (t, d - k, h - k), (w - t, d - k, h - k)], [(0, 0)] * 4, 1)
        if tip:
            break
        s += w + rnd.uniform(0.0003, 0.0012)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return L.from_bmesh(name, bm, [mats.picture('art spines', ART / 'upper_spines.png', 0.5), 'paper'], where, uv=False)


def stack(name, at, where, n=4, turn=0, seed=0, size=(0.17, 0.24), kids=False):
    """Books lying on one another, the top one showing its cover."""
    rnd = random.Random(seed)
    z = 0
    with moved(at, turn):
        for i in range(n):
            t = rnd.uniform(0.008, 0.026)
            w, l = size[0] * rnd.uniform(0.86, 1.05) * (1 - i * 0.02), size[1] * rnd.uniform(0.86, 1.05) * (1 - i * 0.02)
            color = C(rnd.choice(('#efe9dc', '#3d4f6b', '#d9cdb8', '#a9653a', '#5b6b5c', '#f4f1ea', '#e4572e', '#2f7fb5')))
            with moved((rnd.uniform(-.008, .008), rnd.uniform(-.008, .008), z), rnd.uniform(-9, 9)):
                b = 0.0018
                L.boxes(name, [((-w / 2, -l / 2, 0), (w / 2, l / 2, b), 0, color), ((-w / 2, -l / 2, t - b), (w / 2, l / 2, t), 0, color),
                               ((-w / 2, -l / 2, b), (-w / 2 + 0.002, l / 2, t - b), 0, color),
                               ((-w / 2 + 0.002, -l / 2 + 0.003, b), (w / 2 - 0.003, l / 2 - 0.003, t - b), 1, C('#efe9dc'))],
                        ['up_any', 'paper'], where, 0.0004)
                if i == n - 1:
                    card(name + '_cover', (0, 0, t), (w - 0.001, l - 0.001), (0, 0, 1), 'upper_covers.png', where,
                         grid_cell(rnd.randrange(8) + (0 if kids else 8)), 0.0003, up=(0, 1, 0))
            z += t + 0.0004
    return z


def open_book(name, at, turn, where, size=(0.19, 0.26)):
    """Lies open: two gently bowed blocks of pages."""
    w, l = size
    with moved(at, turn):
        for s in (-1, 1):
            n = 14
            xs = [i / n for i in range(n + 1)]
            top = [(s * x * w, 0.003 + 0.016 * math.sin(math.pi * min(1, 0.06 + x * 0.94)) ** 0.7 * (1 - 0.45 * x)) for x in xs]
            bm = bmesh.new()
            uv = bm.loops.layers.uv.new('uv')
            cell = grid_cell(4 if s > 0 else 6)
            a = [bm.verts.new((x, -l / 2, z)) for x, z in top]
            b = [bm.verts.new((x, l / 2, z)) for x, z in top]
            c = [bm.verts.new((x, -l / 2, 0.0005)) for x, _ in top]
            d = [bm.verts.new((x, l / 2, 0.0005)) for x, _ in top]
            for i in range(n):
                f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
                f.smooth = True
                f.material_index = 1 if 1 <= i < n - 2 else 0
                q = [(cell[0] + (cell[2] - cell[0]) * t, cell[1 + 2 * k]) for t, k in ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))]
                for lp, t in zip(f.loops, q):
                    lp[uv].uv = t
                bm.faces.new((c[i], c[i + 1], a[i + 1], a[i]))
                bm.faces.new((d[i + 1], d[i], b[i], b[i + 1]))
            bm.faces.new((a[-1], c[-1], d[-1], b[-1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            L.from_bmesh(name, bm, ['paper', mats.picture('art upper_covers.png', ART / 'upper_covers.png', 0.6)], where, uv=False)


def band(name, line, width, thick, at, mat, where):
    """A flat strap that follows a line [(x, z), ...] seen from the side, `width` deep in y."""
    pts = [Vector((x, 0, z)) for x, z in line]
    for _ in range(2):  # rounded by cutting corners
        pts = [pts[0]] + [p.lerp(q, t) for p, q in zip(pts, pts[1:]) for t in (0.25, 0.75)] + [pts[-1]]
    sides = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        for s, out in zip((-1, 1), sides):
            out.append((p.x - d.z * s * thick / 2, p.z + d.x * s * thick / 2))
    return sweep(name, sides[0] + sides[1][::-1], width, at, mat, where, 0.0007)


def jar(name, at, where, color, r=0.06, h=0.15, lid=False):
    """A thrown stoneware vase, or a jar with its lid on."""
    p = [(0, 0.002), (r * 0.60, 0), (r * 0.66, 0.004), (r * 0.90, h * 0.22), (r, h * 0.46), (r * 0.88, h * 0.72), (r * 0.60, h * 0.90), (r * 0.52, h * 0.97), (r * 0.55, h)]
    p += [(r * 0.47, h), (r * 0.44, h * 0.92), (0, h * 0.60)] if not lid else [(r * 0.60, h + 0.002), (r * 0.58, h + 0.010), (r * 0.20, h + 0.017), (r * 0.13, h + 0.024), (r * 0.18, h + 0.034), (0, h + 0.039)]
    n = 5  # smooth the turned line
    q = [p[0]]
    for a, b, c, d in zip([p[0]] + p, p, p[1:], p[2:] + [p[-1]]):
        for k in range(1, n + 1):
            t = k / n
            q.append(tuple(b[i] + 0.5 * t * (c[i] - a[i] + t * (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i] + t * (3 * (b[i] - c[i]) + d[i] - a[i]))) for i in (0, 1)))
    q = [(max(0.0, x), z) for x, z in q]
    q[-1] = (0.0, p[-1][1])
    return lathe(name, q, at, 'up_matt', where, 48, C(color), sharp=70)


def _dome(bm, frame, a, b, h, rgb, sides=6):
    """One loop of yarn: a small dome, a by b wide and h high, in the axes of `frame`."""
    low = [bm.verts.new(frame @ Vector((a * math.cos(t), b * math.sin(t), 0))) for t in (6.2832 * i / sides for i in range(sides))]
    mid = [bm.verts.new(frame @ Vector((0.86 * a * math.cos(t), 0.86 * b * math.sin(t), 0.62 * h))) for t in (6.2832 * (i + 0.5) / sides for i in range(sides))]
    top = bm.verts.new(frame @ Vector((0, 0, h)))
    fs = []
    for i in range(sides):
        j = (i + 1) % sides
        fs += [bm.faces.new((low[i], low[j], mid[i])), bm.faces.new((low[j], mid[j], mid[i])), bm.faces.new((mid[i], mid[j], top))]
    layer = bm.loops.layers.float_color['tint']
    for f in fs:
        f.smooth = True
        for l in f.loops:
            l[layer] = (*rgb, 1)


def loops(name, side, tone, pitch=(0.0115, 0.0150), high=0.0085):
    """Three meshes of wool loops in rows, `side` metres square, to lay next to each other as a rug."""
    made = []
    for v in range(3):
        key = 'rug_%s_%d' % (name, v)
        if key in bpy.data.meshes:
            made.append(bpy.data.meshes[key])
            continue
        rnd = random.Random(v + 5)
        bm = bmesh.new()
        bm.loops.layers.float_color.new('tint')
        nx, ny = round(side / pitch[0]), round(side / pitch[1])
        for j in range(ny):
            row = rnd.uniform(0.93, 1.06)
            for i in range(nx):
                x, y = ((i + 0.5 + 0.5 * (j % 2)) % nx) * side / nx - side / 2, (j + 0.5) * side / ny - side / 2
                m = Matrix.Translation((x + rnd.gauss(0, 0.0008), y + rnd.gauss(0, 0.0009), 0)) @ Matrix.Rotation(rnd.gauss(0.35, 0.22), 4, 'Z') @ Matrix.Rotation(rnd.gauss(0, 0.16), 4, 'X')
                k = row * rnd.uniform(0.86, 1.12)
                _dome(bm, m, 0.0072, 0.0086, high * rnd.uniform(0.82, 1.15), [k * t for t in tone])
        me = bpy.data.meshes.new(key)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats.mat('up_wool'))
        made.append(me)
    return made


def along_board(obj):
    """A turned top is cut from a board: its grain runs straight across, not round like slices of a cake."""
    me = obj.data
    uv = me.uv_layers['uv'].data
    for p in me.polygons:
        if abs(p.normal.z) > 0.7:
            for i in p.loop_indices:
                c = me.vertices[me.loops[i].vertex_index].co
                uv[i].uv = (c.x + 0.31, c.y + 0.17)


def terry(towel, where, pitch=0.005, seed=3, picture=None):
    """Gives a hung towel its pile: thousands of small loops standing on it, not for the web model.
    picture: the printed cloth from which every loop takes its colour."""
    me = towel.data
    col = me.color_attributes.get('tint')
    if picture:
        import numpy as np

        img = bpy.data.images.load(str(ART / picture), check_existing=True)
        wide, high = img.size
        px = np.empty(wide * high * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(high, wide, 4)[..., :3]
        px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        uv = me.uv_layers['uv'].data
    rgb = None if picture else {'up_terry_white': srgb('#f7f3ea'), 'up_terry': srgb('#6b5140')}[me.materials[0].name]
    rnd = random.Random(seed)
    bm = bmesh.new()
    bm.loops.layers.float_color.new('tint')
    for p in me.polygons:
        if col and col.data[p.loop_start].color[0] < 0.9:
            continue  # the woven border has none
        vs = [me.vertices[i].co for i in p.vertices]
        n = p.normal
        x = (vs[1] - vs[0]).normalized()
        y = n.cross(x)
        want = p.area / (pitch * pitch * 0.72)
        for _ in range(int(want) + (rnd.random() < want % 1)):
            s, t = rnd.random(), rnd.random()
            c = vs[0].lerp(vs[1], s).lerp(vs[3 % len(vs)].lerp(vs[2], s), t)
            e = (n + x * rnd.gauss(0, 0.45) + y * rnd.gauss(-0.15, 0.45)).normalized()
            a = e.orthogonal().normalized()
            a.rotate(Matrix.Rotation(rnd.uniform(0, 6.28), 3, e))
            m = Matrix((a, e.cross(a), e)).transposed().to_4x4()
            m.translation = c - n * 0.0008
            k = rnd.uniform(0.88, 1.08)
            if picture:
                q = [uv[i].uv for i in p.loop_indices]
                q = q[0].lerp(q[1], s).lerp(q[3 % len(q)].lerp(q[2], s), t)
                rgb = px[int(q.y % 1 * high) % high, int(q.x % 1 * wide) % wide]
            _dome(bm, m, pitch * 0.34, pitch * 0.62, pitch * rnd.uniform(0.7, 1.1), [k * q for q in rgb], 5)
    o = L.from_bmesh(towel.name + '_loops', bm, 'up_tuft', where, uv=False)
    o['web'] = 'skip'
    return towel


# ---------------------------------------------------------------- lamps, fittings
def downlight(name, at, where, light, watts=5, angle=75, color=(1, 0.80, 0.58)):
    """A small recessed lamp: white ring, dark cone, a disc that glows."""
    x, y, z = at
    lathe(name, [(0.030, 0.0), (0.041, -0.003), (0.043, -0.001), (0.043, 0.004)], (x, y, z - 0.001), 'ceiling_white', where, 28)
    lathe(name + '_cone', [(0.031, 0.0), (0.025, 0.0)], (x, y, z - 0.002), 'steel_satin', where, 28)
    lathe(name + '_glow', [(0, 0.0), (0.026, 0.0)], (x, y, z - 0.0018), 'glow_soft', where, 24)
    if watts:
        L.spot_light(name + '_light', (x, y, z - 0.02), watts, light, angle=angle, blend=0.9, color=color, radius=0.026)


def air_unit(name, at, where, turn=0, size=(0.97, 0.40)):
    """The flat one-way air conditioner set in the children's ceilings."""
    w, d = size
    with moved(at, turn):
        L.box(name, (-w / 2, -d / 2, -0.030), (w / 2, d / 2, 0.02), 'plastic_white', where, 0.010, 3)
        L.box(name + '_lid', (-w / 2 + 0.05, -d / 2 + 0.085, -0.036), (w / 2 - 0.05, d / 2 - 0.03, -0.029), 'plastic_white', where, 0.004, 2)
        L.box(name + '_slot', (-w / 2 + 0.06, -d / 2 + 0.020, -0.0308), (w / 2 - 0.06, -d / 2 + 0.072, -0.0295), 'plastic_black', where, 0)
        o = L.box(name + '_flap', (-w / 2 + 0.064, -0.020, -0.002), (w / 2 - 0.064, 0.020, 0.002), 'plastic_white', where, 0.0015)
        o.data.transform(Matrix.Translation((0, -d / 2 + 0.05, -0.038)) @ Matrix.Rotation(math.radians(20), 4, 'X'))


def plate(name, at, normal, where, kind='socket'):
    """A switch or a double socket, 7 mm proud of the wall."""
    turn = math.degrees(math.atan2(normal[1], normal[0])) + 90
    with moved(at, turn):
        w = 0.06 if kind == 'switch' else 0.075
        L.box(name, (-w, -0.007, -0.06), (w, 0, 0.06), 'plastic_white', where, 0.004, 2)
        for i in (-1, 1):
            if kind == 'switch':
                L.box(name + '_key', (i * 0.027 - 0.025, -0.0095, -0.045), (i * 0.027 + 0.025, -0.006, 0.045), 'plastic_white', where, 0.002)
            else:
                lathe(name + '_ring', [(0.021, 0.0), (0.021, 0.002), (0.019, 0.002), (0.0185, 0.0002), (0, 0.0002)], (i * 0.033, -0.0071, 0), 'plastic_white', where, 24, axis=(0, -1, 0))
                for k in (-1, 1):
                    L.cylinder(name + '_pin', (i * 0.033 + k * 0.0095, -0.0075, 0), (i * 0.033 + k * 0.0095, 0, 0), 0.0024, 'plastic_black', where, 10)


def pendant(name, at, ceiling, where, light, radius=0.24, height=0.20, watts=9, color='#e9e4d8'):
    """A shallow spun dome on a cloth cable, white inside. `at`: the middle of its lower rim."""
    x, y, z = at
    r, h = radius, height
    dome = [(r * math.cos(a), h * math.sin(a) ** 0.9) for a in [math.pi / 2 * i / 14 for i in range(14)]] + [(0.035, h)]
    inner = [(max(0.03, q - 0.004), v - 0.003) for q, v in reversed(dome)]
    lathe(name, dome + [(0.035, h + 0.05), (0.016, h + 0.065), (0, h + 0.065)], (x, y, z), 'up_any', where, 56, C(color))
    lathe(name + '_in', [dome[0]] + inner[::-1], (x, y, z), 'ceiling_white', where, 56)
    L.tube(name + '_cable', [(x, y, z + h + 0.06), (x, y, ceiling)], 0.0028, 'plastic_black', where)
    lathe(name + '_rose', [(0, -0.028), (0.05, -0.028), (0.055, -0.024), (0.055, 0)], (x, y, ceiling), 'ceiling_white', where, 32)
    ball(name + '_bulb', (x, y, z + h * 0.45), (0.047, 0.047, 0.047), 'up_lamp', where, sub=3)
    L.point_light(name + '_light', (x, y, z + h * 0.45 - 0.055), watts, light, radius=0.05)


def table_lamp(name, at, where, light, watts=4):
    """Bedside: a stone-grey pebble foot and a linen shade."""
    x, y, z = at
    lathe(name, [(0, 0), (0.058, 0), (0.064, 0.006), (0.075, 0.045), (0.070, 0.085), (0.045, 0.125), (0.016, 0.145), (0.010, 0.155), (0.010, 0.20), (0, 0.20)],
          (x, y, z), 'ceramic_white', where, 40, C('#b9b2a6'))
    r0, r1, h0, h1 = 0.135, 0.105, 0.175, 0.345
    lathe(name + '_shade', [(r0, h0), (r1, h1), (r1 - 0.002, h1), (r0 - 0.002, h0), (r0, h0)], (x, y, z), 'up_sheer', where, 48)
    ball(name + '_bulb', (x, y, z + 0.25), (0.028, 0.028, 0.034), 'up_lamp', where, sub=2)
    L.point_light(name + '_light', (x, y, z + 0.255), watts, light, radius=0.036)


# ---------------------------------------------------------------- seats
def wood_chair(at, turn, where, name='chair', wood='up_oak'):
    """A light dining chair: turned oak legs, a woven cord seat, a bent back rail. Faces +y before turning."""
    with moved(at, turn):
        w, d, h = 0.225, 0.21, 0.44
        for sx in (-1, 1):
            lathe(name + '_leg', [(0, 0), (0.011, 0), (0.016, 0.15), (0.0185, h - 0.03), (0.014, h + 0.005), (0, h + 0.006)], (sx * w, d, 0), wood, where, 16)
            L.tube(name + '_post', [(sx * (w - 0.01), -d + 0.005, 0.0), (sx * (w - 0.004), -d, h * 0.9), (sx * (w - 0.012), -d - 0.035, 0.62), (sx * (w - 0.02), -d - 0.085, 0.79)],
                   0.0155, wood, where, fillet=0.2, sides=5)
            L.tube(name + '_side', [(sx * w, -d, h - 0.025), (sx * w, d, h - 0.025)], 0.011, wood, where, sides=4)
            L.tube(name + '_low', [(sx * w, -d, 0.24), (sx * w, d, 0.24)], 0.0085, wood, where, sides=4)
        for sy in (-1, 1):
            L.tube(name + '_cross', [(-w, sy * d, h - 0.012), (w, sy * d, h - 0.012)], 0.011, wood, where, sides=4)
        # seat: cord stretched over the four rails, dished in the middle
        bm = bmesh.new()
        n = 14
        for sgn in (1, -1):
            grid = [[None] * (n + 1) for _ in range(n + 1)]
            for i in range(n + 1):
                for j in range(n + 1):
                    u, v = i / n * 2 - 1, j / n * 2 - 1
                    k = (1 - u * u) * (1 - v * v)
                    edge = max(abs(u), abs(v)) ** 10
                    z = h + 0.004 + sgn * 0.016 * (1 - edge) - 0.016 * k - 0.010 * edge
                    grid[i][j] = bm.verts.new((u * (w + 0.008), v * (d + 0.008), z))
            for i in range(n):
                for j in range(n):
                    q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
                    bm.faces.new(q if sgn > 0 else q[::-1])
        L.from_bmesh(name + '_seat', bm, 'up_cord', where, smooth=True)
        # the back: one wide bent board
        bm = bmesh.new()
        rows = []
        for i in range(17):
            t = i / 16 * 2 - 1
            x, y = t * (w + 0.012), -d - 0.030 - 0.045 * (1 - t * t)
            top, low = 0.815 - 0.022 * t * t, 0.665 + 0.022 * t * t
            rows.append([bm.verts.new(c) for c in ((x, y, low), (x, y - 0.025, top), (x, y - 0.038, top), (x, y - 0.013, low))])
        for a, b in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]))
        bm.faces.new(rows[0]), bm.faces.new(rows[-1][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.7], offset=0.004, segments=2, affect='EDGES')
        o = L.from_bmesh(name + '_back', bm, wood, where, smooth=True)
        for d in o.data.uv_layers['uv'].data:  # its grain runs along the bend
            d.uv = (d.uv[1], d.uv[0])


def office_chair(at, turn, where, name='task', shell='plastic_white', cloth='up_mesh', head=True):
    """A white task chair with a mesh back and a headrest. Faces -y before turning."""
    with moved(at, turn):
        for k in range(5):
            with moved((0, 0, 0), 72 * k + 18):
                # a cast arm: a box section that tapers from the hub to a rounded end over the castor
                line = [(0.022, 0.104, 0.021, 0.030), (0.10, 0.102, 0.019, 0.028), (0.20, 0.092, 0.0155, 0.022), (0.285, 0.079, 0.013, 0.017), (0.318, 0.073, 0.0115, 0.013), (0.329, 0.070, 0.006, 0.007)]
                bm = bmesh.new()
                rings = [[bm.verts.new(q) for q in ((x, -0.8 * a, z - h / 2), (x, 0.8 * a, z - h / 2), (x, a, z), (x, 0.62 * a, z + h / 2), (x, -0.62 * a, z + h / 2), (x, -a, z))] for x, z, a, h in line]
                for p, q in zip(rings, rings[1:]):
                    for i in range(6):
                        bm.faces.new((p[i], p[(i + 1) % 6], q[(i + 1) % 6], q[i]))
                bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.5], offset=0.0035, segments=2, affect='EDGES')
                L.from_bmesh(name + '_spoke', bm, shell, where, smooth=True)
                L.cylinder(name + '_pin', (0.312, 0, 0.045), (0.312, 0, 0.068), 0.007, 'steel_satin', where, 10)
                with moved((0.312, 0, 0), 70 + 23 * k):
                    for q in (-1, 1):
                        L.cylinder(name + '_wheel', (0.012, 0.0085 * q, 0.0262), (0.012, 0.0215 * q, 0.0262), 0.026, 'plastic_black', where, 24)
                    hood = [(0.012 + R * math.cos(t), 0.0262 + R * math.sin(t)) for R, ts in ((0.0295, range(0, 13)), (0.0272, range(12, -1, -1))) for t in (math.radians(12 + 13 * i) for i in ts)]
                    sweep(name + '_hood', hood, 0.050, (0, -0.025, 0), 'plastic_black', where, 0.0006)
        L.cylinder(name + '_gas', (0, 0, 0.08), (0, 0, 0.27), 0.026, 'plastic_black', where)
        L.cylinder(name + '_gas2', (0, 0, 0.27), (0, 0, 0.40), 0.014, 'chrome', where)
        L.box(name + '_works', (-0.075, -0.11, 0.385), (0.075, 0.13, 0.43), shell, where, 0.016, 3)
        L.soft_box(name + '_seat', (-0.245, -0.25, 0.43), (0.245, 0.23, 0.50), 'linen_grey', where, 0.032, 0.012, 12, seed=2)
        # back frame and its stretched mesh
        L.tube(name + '_spine', [(0, 0.12, 0.41), (0, 0.29, 0.43), (0, 0.325, 0.60), (0, 0.315, 0.80)], 0.020, shell, where, fillet=0.10, sides=5)
        arc = lambda x, z: 0.245 + 0.050 * (1 - (x / 0.22) ** 2) + 0.10 * ((z - 0.72) / 0.30) ** 2 * (1 if z > 0.72 else 0.35)
        rim = [(-0.205, 0.55), (0.205, 0.55), (0.225, 0.80), (0.19, 1.02), (-0.19, 1.02), (-0.225, 0.80)]
        pts = L.round_corners([Vector((x, 0, z)) for x, z in rim], 0.07, True)
        L.tube(name + '_rim', [(p.x, arc(p.x, p.z), p.z) for p in pts], 0.0105, shell, where, cyclic=True, sides=4)
        bm = bmesh.new()
        n = 14
        g = []
        for j in range(n + 1):
            z = 0.553 + (1.017 - 0.553) * j / n
            w = 0.205 + (z - 0.55) / 0.25 * 0.02 if z < 0.80 else 0.225 - (z - 0.80) / 0.22 * 0.035
            cut = max(0, abs(z - 0.785) - 0.18) / 0.06
            w -= 0.045 * cut * cut
            g.append([bm.verts.new((w * (2 * i / n - 1), arc(w * (2 * i / n - 1), z) - 0.002, z)) for i in range(n + 1)])
        for j in range(n):
            for i in range(n):
                bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
        L.from_bmesh(name + '_mesh', bm, cloth, where, smooth=True)
        if head:
            # a flat curved bar, and a slim pad on it
            sweep(name + '_neck', [(0.318, 0.78), (0.342, 0.93), (0.336, 1.03), (0.305, 1.085), (0.298, 1.079), (0.326, 1.026), (0.332, 0.93), (0.309, 0.78)], 0.038, (-0.019, 0, 0), shell, where, 0.002, axis='x')
            ball(name + '_head', (0, 0.290, 1.088), (0.108, 0.016, 0.040), 'plastic_white' if cloth == 'up_mesh' else cloth, where, sub=4, squash=3.2)
        for s in (-1, 1):
            L.tube(name + '_arm', [(s * 0.07, 0.05, 0.405), (s * 0.285, 0.05, 0.41), (s * 0.29, 0.04, 0.635)], 0.013, shell, where, fillet=0.05)
            L.box(name + '_pad', (s * 0.29 - 0.038, -0.11, 0.632), (s * 0.29 + 0.038, 0.13, 0.656), shell, where, 0.011, 3)


# ---------------------------------------------------------------- joinery
def wardrobe(name, axis, face, look, span, z, where, doors, depth=0.58, upper=None, handles=1, mat='up_wardrobe', plinth=0.05):
    """Flush white doors from floor to ceiling. The door faces lie at `face` and look towards `look`
    (+-1) across `axis` ('y': the row runs along y). upper: height of the joint to the top doors.
    Slim upright pulls at the meeting edges, as in the film."""
    a0, a1 = span
    P = (lambda a, d, h: (d, a, h)) if axis == 'y' else (lambda a, d, h: (a, d, h))

    def B(a, b, d, e, h, k):
        p, q = P(a, face - look * d, h), P(b, face - look * e, k)
        return [min(x, y) for x, y in zip(p, q)], [max(x, y) for x, y in zip(p, q)], 0

    g, t = 0.0016, 0.020
    items = [B(a0, a1, t + 0.004, depth, z[0] + plinth, z[1]), B(a0, a1, 0.035, depth, z[0], z[0] + plinth)]
    w = (a1 - a0) / doors
    tiers = [(z[0] + plinth, upper or z[1] - 0.012)] + ([(upper, z[1] - 0.012)] if upper else [])
    for i in range(doors):
        for lo, hi in tiers:
            items.append(B(a0 + i * w + g, a0 + (i + 1) * w - g, 0, t, lo + g, hi - g))
    pulls = []
    for i in range(doors):
        edge = a0 + (i + (1 if i % 2 == 0 else 0)) * w
        if doors % 2 and i == doors - 1:
            edge = a0 + i * w
        s = -1 if edge > a0 + (i + 0.5) * w else 1
        c = edge + s * 0.024
        pulls.append(B(c - 0.004, c + 0.004, -0.022, -0.014, z[0] + 0.92, z[0] + 1.22))
        for h in (0.93, 1.20):
            pulls.append(B(c - 0.004, c + 0.004, -0.016, 0.001, z[0] + h, z[0] + h + 0.010))
    L.boxes(name, items, [mat], where, 0.0012)
    if handles:
        L.boxes(name + '_pulls', pulls, ['steel_satin'], where, 0.0012)


def tiles(name, axis, at, span, z, look, where, size=(0.60, 0.30), openings=(), mat='up_tile', seed=0, thick=0.010, joint=0.0011, shift=0.0):
    """Wall tiles with open joints on a bed of grout. at: the wall's face; look: the way it faces."""
    rnd = random.Random(seed)
    P = (lambda a, d, h: (a, d, h)) if axis == 'x' else (lambda a, d, h: (d, a, h))
    bm = bmesh.new()

    def rest(r, o):
        """What is left of a rectangle when an opening is taken out."""
        a, b, h, k = r
        p, q, u, v = o
        if p >= b or q <= a or u >= k or v <= h:
            return [r]
        out = [(a, max(a, p), h, k), (min(b, q), b, h, k), (max(a, p), min(b, q), h, max(h, u)), (max(a, p), min(b, q), min(k, v), k)]
        return [s for s in out if s[1] - s[0] > 0.004 and s[3] - s[2] > 0.004]

    def put(r, d, e, m, bevel):
        p, q = P(r[0], at + look * d, r[2]), P(r[1], at + look * e, r[3])
        return L.add_box(bm, [min(x, y) for x, y in zip(p, q)], [max(x, y) for x, y in zip(p, q)], bevel, m)

    bed = [(span[0], span[1], z[0], z[1])]
    for o in openings:
        bed = [s for r in bed for s in rest(r, o)]
    for r in bed:
        put(r, 0.0, thick - 0.0012, 1, 0)
    tones = []
    row, h = 0, z[0]
    while h < z[1] - 0.004:
        a = span[0] - (shift if row % 2 else 0)
        while a < span[1] - 0.004:
            cells = [(max(a, span[0]) + joint, min(a + size[0], span[1]) - joint, h + joint, min(h + size[1], z[1]) - joint)]
            for o in openings:
                cells = [s for r in cells for s in rest(r, o)]
            tone = 1 + rnd.gauss(0, 0.025)
            for r in cells:
                if r[1] - r[0] > 0.004 and r[3] - r[2] > 0.004:
                    tones.append((put(r, 0.001, thick, 0, 0.0007), (tone, tone, tone)))
            a += size[0]
        h += size[1]
        row += 1
    for fs, c in tones:
        L.tint(bm, fs, c)
    return L.from_bmesh(name, bm, [mat, 'up_grout'], where)


# ---------------------------------------------------------------- small things
BRIGHTS = ['#f3c12f', '#e4572e', '#2f7fb5', '#76b041', '#f08a4b', '#17bebb', '#d64570', '#3a5a9b', '#ffffff', '#2b2d30']


def bottle(name, at, where, color='#f2efe8', r=0.026, h=0.14, kind='pump'):
    x, y, z = at
    body = [(0, 0), (r * 0.92, 0), (r, 0.004), (r, h * 0.74), (r * 0.94, h * 0.79), (r * 0.42, h * 0.84), (r * 0.42, h * 0.88)]
    lathe(name, body + [(0, h * 0.88)], at, 'up_any', where, 28, C(color))
    if kind == 'pump':
        lathe(name + '_cap', [(r * 0.5, h * 0.84), (r * 0.5, h * 0.94), (r * 0.16, h * 0.95), (r * 0.16, h * 1.08), (r * 0.36, h * 1.08), (r * 0.36, h * 1.14), (0, h * 1.14)], at, 'plastic_white', where, 20)
        L.tube(name + '_spout', [(x, y, z + h * 1.11), (x + r * 1.25, y - r * 0.3, z + h * 1.10), (x + r * 1.35, y - r * 0.33, z + h * 1.05)], 0.0035, 'plastic_white', where, fillet=0.004)
    else:
        lathe(name + '_cap', [(r * 0.55, h * 0.84), (r * 0.55, h), (r * 0.5, h * 1.01), (0, h * 1.01)], at, 'plastic_white', where, 20)
    if kind != 'plain':  # a paper label
        lathe(name + '_label', [(r + 0.0003, h * 0.18), (r + 0.0003, h * 0.60)], at, 'up_any', where, 28, C('#e8dfc9'))


def tube_tall(name, at, where, color, cap='#f4f4f2', h=0.15, turn=0):
    """A toothpaste tube standing on its cap."""
    bm = bmesh.new()
    n = 20
    rows = []
    for k in range(7):
        t = k / 6
        a, b = 0.019 + 0.007 * t, 0.019 * (1 - t) ** 0.8 + 0.0012
        rows.append([bm.verts.new((a * math.cos(6.283 * i / n), b * math.sin(6.283 * i / n), 0.025 + (h - 0.025) * t)) for i in range(n)])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[-1])
    L.tint(bm, bm.faces, C(color))
    with moved(at, turn):
        L.from_bmesh(name, bm, 'up_any', where, smooth=True)
        lathe(name + '_cap', [(0, 0), (0.016, 0), (0.0165, 0.002), (0.0165, 0.025), (0, 0.025)], (0, 0, 0), 'up_any', where, 20, C(cap))


def brush(name, at, where, color, turn=0, lean=6, h=0.185):
    """A toothbrush upright in a round wooden foot."""
    with moved(at, turn):
        lathe(name + '_foot', [(0, 0), (0.019, 0), (0.020, 0.003), (0.020, 0.022), (0.018, 0.026), (0, 0.026)], (0, 0, 0), 'up_oak', where, 24)
        a = math.radians(lean)
        tip = lambda s: (s * math.sin(a), 0, 0.012 + s * math.cos(a))
        paint(L.tube(name, [tip(0), tip(h * 0.55), tip(h * 0.8)], 0.0042, 'up_any', where), C(color))
        paint(L.tube(name + '_neck', [tip(h * 0.78), tip(h)], 0.0028, 'up_any', where), C(color))
        x, _, z = tip(h * 0.93)
        L.box(name + '_hair', (x - 0.0015, -0.0045, z - 0.013), (x + 0.012, 0.0045, z + 0.013), 'plastic_white', where, 0.002)


def mug(name, at, where, color='#e9e4d8', r=0.041, h=0.09, turn=0):
    with moved(at, turn):
        lathe(name, [(0, 0), (r * 0.82, 0), (r * 0.92, 0.004), (r, 0.02), (r, h), (r - 0.0035, h), (r - 0.0035, 0.012), (0, 0.008)], (0, 0, 0), 'ceramic_white', where, 36, C(color))
        paint(L.tube(name + '_ear', [(r - 0.002, 0, h * 0.82), (r + 0.026, 0, h * 0.78), (r + 0.026, 0, h * 0.32), (r - 0.002, 0, h * 0.24)], 0.0042, 'ceramic_white', where, fillet=0.02), C(color))


def pencils(name, at, where, seed=0, n=9, color='#2b2d30', r=0.038, h=0.10):
    rnd = random.Random(seed)
    lathe(name, [(0, 0), (r, 0), (r, h), (r - 0.002, h), (r - 0.002, 0.004), (0, 0.004)], at, 'up_any', where, 32, C(color))
    x, y, z = at
    for i in range(n):
        a = rnd.uniform(0, 6.28)
        b = a + rnd.uniform(2.4, 3.9)
        l = rnd.uniform(0.135, 0.185)
        p = Vector((x + 0.022 * math.cos(a), y + 0.022 * math.sin(a), z + 0.006))
        q = Vector((x + 0.030 * math.cos(b), y + 0.030 * math.sin(b), z + h))
        d = (q - p).normalized()
        paint(L.cylinder(name + '_p', p, p + d * l, 0.0038, 'up_any', where, 6), C(rnd.choice(BRIGHTS)))
        paint(L.cylinder(name + '_w', p + d * l, p + d * (l + 0.014), 0.0038, 'up_any', where, 6, 0.0008), C('#d9b98a') if i % 3 else C('#2b2d30'))


def globe(name, at, where, r=0.13, turn=0):
    with moved(at, turn):
        lathe(name + '_foot', [(0, 0), (r * 0.62, 0), (r * 0.64, 0.006), (r * 0.60, 0.014), (r * 0.12, 0.024), (r * 0.09, 0.06), (0, 0.06)], (0, 0, 0), 'up_oak', where, 36)
        c = Vector((0, 0, 0.055 + r * 1.06))
        ax = Vector((math.sin(math.radians(23)), 0, math.cos(math.radians(23))))
        e1 = Vector((ax.z, 0, -ax.x))
        L.tube(name + '_arm', [c + (ax * math.cos(a) + e1 * math.sin(a)) * r * 1.07 for a in [math.pi * i / 24 for i in range(25)]], 0.0045, 'brass', where)
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('uv')
        n, m = 48, 24
        e2 = ax.cross(e1)
        g = [[bm.verts.new(c + (ax * math.cos(math.pi * j / m) + (e1 * math.cos(6.2832 * i / n) + e2 * math.sin(6.2832 * i / n)) * math.sin(math.pi * j / m)) * r)
              for j in range(m + 1)] for i in range(n)]
        for i in range(n):
            for j in range(m):
                f = bm.faces.new((g[i][j], g[i][j + 1], g[(i + 1) % n][j + 1], g[(i + 1) % n][j]))
                f.smooth = True
                for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                    l[uv].uv = (a / n, 1 - b / m)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        L.from_bmesh(name, bm, mats.picture('art globe', ART / 'upper_globe.png', 0.32), where, uv=False)


def laptop(at, turn, where, name='laptop'):
    """Open, its screen on. Faces -y before turning."""
    with moved(at, turn):
        w, d, h = 0.325, 0.225, 0.215
        L.box(name + '_base', (-w / 2, -d / 2, 0.003), (w / 2, d / 2, 0.016), 'steel_satin', where, 0.004, 2)
        L.box(name + '_keys', (-w / 2 + 0.018, -d / 2 + 0.085, 0.0158), (w / 2 - 0.018, d / 2 - 0.012, 0.0166), 'plastic_black', where, 0)
        keys = [((-w / 2 + 0.022 + i * 0.0205, -d / 2 + 0.089 + j * 0.0205, 0.0164), (-w / 2 + 0.0395 + i * 0.0205, -d / 2 + 0.1062 + j * 0.0205, 0.0178))
                for i in range(14) for j in range(6)]
        L.boxes(name + '_key', keys, 'plastic_black', where, 0)
        L.box(name + '_pad', (-0.055, -d / 2 + 0.010, 0.0158), (0.055, -d / 2 + 0.078, 0.0163), 'cap_metal', where, 0)
        a = math.radians(17)
        n, up = Vector((0, -math.cos(a), math.sin(a))), Vector((0, math.sin(a), math.cos(a)))
        mid = Vector((0, d / 2, 0.016)) + up * h / 2
        bm = bmesh.new()
        L.add_box(bm, (-w / 2, 0, -h / 2), (w / 2, 0.006, h / 2), 0.0025, 0, 2, Matrix.Translation(mid) @ Matrix.Rotation(-a, 4, 'X'))
        L.from_bmesh(name + '_lid', bm, 'steel_satin', where)
        black = card(name + '_bezel', mid + n * 0.0003, (w - 0.006, h - 0.008), n, 'upper_screen.png', where, thick=0.0004, up=up)
        black.data.materials[0] = mats.mat('screen_off')
        card(name + '_screen', mid + n * 0.0008, (w - 0.020, h - 0.026), n, 'upper_screen.png', where, thick=0.0003, up=up)
        m = bpy.data.materials['art upper_screen.png']
        sh = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
        tex = next(q for q in m.node_tree.nodes if q.type == 'TEX_IMAGE')
        m.node_tree.links.new(tex.outputs['Color'], sh.inputs['Emission Color'])
        sh.inputs['Emission Strength'].default_value = 0.9
        sh.inputs['Roughness'].default_value = 0.2


def truck(at, turn, where, name='crane', body='#e0762b', boom='#2c62a8', scale=1.0):
    """A boy's model crane, built of bricks and beams: about 30 cm long."""
    k = C(body), C('#1c1d1f'), C(boom), C('#b9b8b4')
    with moved(at, turn, scale):
        items = [((-0.15, -0.032, 0.022), (0.15, 0.032, 0.034), 0, k[1]), ((-0.15, -0.034, 0.034), (-0.02, 0.034, 0.052), 0, k[0]),
                 ((0.02, -0.034, 0.034), (0.08, 0.034, 0.050), 0, k[0]), ((0.095, -0.033, 0.034), (0.15, 0.033, 0.092), 0, k[0]),
                 ((0.120, -0.034, 0.062), (0.1505, 0.034, 0.086), 0, k[1]), ((-0.075, -0.030, 0.056), (0.035, 0.030, 0.070), 0, k[1]),
                 ((-0.085, -0.028, 0.070), (-0.025, 0.028, 0.098), 0, k[0]), ((-0.01, 0.006, 0.070), (0.035, 0.028, 0.104), 0, k[2]),
                 ((0.0, 0.004, 0.082), (0.0355, 0.0285, 0.100), 0, k[1])]
        for sx in (-0.125, -0.02, 0.085):
            for sy in (-1, 1):
                items.append(((sx - 0.008, min(sy * 0.034, sy * 0.066), 0.026), (sx + 0.008, max(sy * 0.034, sy * 0.066), 0.033), 0, k[0]))
        # studs, as on building bricks
        items += [((-0.145 + i * 0.016, y - 0.004, 0.052), (-0.137 + i * 0.016, y + 0.004, 0.0545), 0, k[0]) for i in range(8) for y in (-0.024, -0.008, 0.008, 0.024)]
        L.boxes(name, items, 'up_any', where, 0.0012)
        for x in (-0.125, -0.085, 0.035, 0.112):
            for s in (-1, 1):
                L.cylinder(name + '_wheel', (x, s * 0.022, 0.018), (x, s * 0.036, 0.018), 0.018, 'tyre', where, 20)
                paint(L.cylinder(name + '_hub', (x, s * 0.030, 0.018), (x, s * 0.0368, 0.018), 0.009, 'up_any', where, 14), k[3])
        # the lattice boom: four rods and their braces
        a, b = Vector((-0.045, -0.006, 0.096)), Vector((0.145, -0.006, 0.245))
        d = (b - a).normalized()
        n, side = Vector((-d.z, 0, d.x)), Vector((0, 1, 0))
        half = lambda t: 0.013 * (1 - 0.45 * t)
        at_ = lambda t, u, v: a.lerp(b, t) + (n * u + side * v) * half(t)
        for u in (-1, 1):
            for v in (-1, 1):
                paint(L.tube(name + '_rod', [at_(0, u, v), at_(1, u, v)], 0.0022, 'up_any', where, sides=2), k[2])
        for i in range(13):
            t, e = i / 13, (i + 1) / 13
            s = 1 if i % 2 else -1
            for p, q in ((at_(t, -s, -1), at_(e, s, -1)), (at_(t, -s, 1), at_(e, s, 1)), (at_(t, 1, -s), at_(e, 1, s))):
                paint(L.tube(name + '_brace', [p, q], 0.0014, 'up_any', where, sides=1), k[2])
        L.tube(name + '_wire', [b, b + Vector((0.004, 0, -0.10))], 0.0006, 'plastic_black', where, sides=1)
        paint(L.box(name + '_hook', b + Vector((-0.002, -0.006, -0.118)), b + Vector((0.010, 0.006, -0.10)), 'up_any', where), C('#e2b32c'))


def car(at, turn, where, color='#17181a', name='car'):
    """A low model car."""
    with moved(at, turn):
        body = [(-0.085, 0.012), (0.088, 0.012), (0.092, 0.026), (0.050, 0.034), (0.030, 0.036), (0.008, 0.052), (-0.036, 0.053), (-0.066, 0.038), (-0.090, 0.036)]
        sweep(name, body, 0.066, (0, -0.033, 0), 'up_any', where, 0.005, color=C(color))
        sweep(name + '_glass', [(0.026, 0.0365), (0.0075, 0.0505), (-0.034, 0.0515), (-0.058, 0.0385)], 0.0672, (0, -0.0336, 0), 'screen_off', where, 0.001)
        for x in (-0.056, 0.055):
            for s in (-1, 1):
                L.cylinder(name + '_w', (x, s * 0.020, 0.0145), (x, s * 0.035, 0.0145), 0.0145, 'tyre', where, 20)
                L.cylinder(name + '_h', (x, s * 0.030, 0.0145), (x, s * 0.0357, 0.0145), 0.009, 'chrome', where, 14)


def pavilion(at, where, name='pavilion'):
    """A small model of a domed pavilion in cream bricks."""
    c = C('#e7dcc0')
    with moved(at):
        items = [((-0.06, -0.035, 0), (0.06, 0.035, 0.008), 0, C('#8f8a80')), ((-0.048, -0.026, 0.008), (0.048, 0.026, 0.042), 0, c), ((-0.052, -0.03, 0.042), (0.052, 0.03, 0.047), 0, c)]
        items += [((x - 0.005, -0.0275, 0.012), (x + 0.005, -0.0255, 0.034), 0, C('#6d675c')) for x in (-0.034, -0.017, 0, 0.017, 0.034)]
        L.boxes(name, items, 'up_any', where, 0.0008)
        for x, r, h in ((0, 0.016, 0.047), (-0.042, 0.008, 0.047), (0.042, 0.008, 0.047)):
            lathe(name + '_dome', [(r, 0), (r, r * 0.8), (r * 1.1, r * 1.1), (r * 0.9, r * 1.9), (r * 0.3, r * 2.5), (r * 0.08, r * 2.8), (0, r * 3.4)], (x, 0, h), 'up_any', where, 20, c)


def telescope(at, turn, where, name='telescope'):
    """A boy's refractor on a wooden tripod. Looks towards +y before turning."""
    with moved(at, turn):
        top = Vector((0, 0, 1.02))
        for k in range(3):
            a = math.radians(120 * k + 30)
            foot = Vector((0.36 * math.cos(a), 0.36 * math.sin(a), 0.0))
            for s in (-1, 1):
                off = Vector((-math.sin(a), math.cos(a), 0)) * 0.016 * s
                L.tube(name + '_leg', [top + off - Vector((0, 0, 0.02)), top.lerp(foot, 0.62) + off], 0.0085, 'up_oak', where, sides=3)
            L.tube(name + '_leg2', [top.lerp(foot, 0.5), foot + Vector((0, 0, 0.012))], 0.0095, 'up_oak', where, sides=3)
            L.cylinder(name + '_tip', foot, foot + Vector((0, 0, 0.02)), 0.013, 'rubber', where, 14)
        lathe(name + '_head', [(0, -0.05), (0.045, -0.05), (0.045, -0.01), (0.022, 0.0), (0.022, 0.09), (0, 0.09)], top, 'plastic_black', where, 24)
        c = top + Vector((0, 0, 0.14))
        d = Vector((0, math.cos(0.42), math.sin(0.42)))
        L.cylinder(name + '_mount', top + Vector((0, 0, 0.07)), c, 0.018, 'cap_metal', where)
        lathe(name, [(0, -0.30), (0.014, -0.30), (0.014, -0.24), (0.022, -0.23), (0.022, -0.14), (0.034, -0.12), (0.036, 0.34), (0.043, 0.35), (0.043, 0.47), (0.040, 0.47), (0.039, 0.37), (0, 0.365)],
              c, 'plastic_white', where, 36, axis=d)
        e = c + Vector((0, -math.sin(0.42), math.cos(0.42))) * 0.052
        L.cylinder(name + '_finder', e, e + d * 0.16, 0.012, 'plastic_black', where, 18)
        for q in (-0.07, 0.07):
            lathe(name + '_ring', [(0.0355, -0.008), (0.041, -0.008), (0.041, 0.008), (0.0355, 0.008)], c + d * q, 'plastic_black', where, 28, axis=d)


def backpack(at, turn, where, name='pack', mat='up_canvas'):
    """A school bag standing on a table, a little slumped, its zips and front pocket showing."""
    with moved(at, turn):
        shape = lambda x, y, z: (x * (1.05 - 0.24 * (z / 0.42) ** 2), y * (1.12 - 0.40 * z / 0.42) + 0.05 * (z / 0.42) ** 2, max(0.001, z - 0.012 * math.cos(x * 11) * z))
        o = L.soft_box(name, (-0.155, -0.085, 0.0), (0.155, 0.085, 0.42), mat, where, 0.07, 0.024, 16, seed=5)
        p = L.soft_box(name + '_pocket', (-0.118, -0.128, 0.025), (0.118, -0.070, 0.225), mat, where, 0.026, 0.012, 12, seed=6)
        rnd = random.Random(3)
        waves = [(rnd.uniform(14, 34), rnd.uniform(14, 34), rnd.uniform(0, 6)) for _ in range(5)]
        for q in (o, p):
            for v in q.data.vertices:
                c = Vector(shape(*v.co))
                c += v.normal * 0.0022 * sum(math.sin(a * c.x + b * c.z + f) for a, b, f in waves)
                v.co = (c.x, c.y, max(0.001, c.z))
        S = lambda x, y, z: shape(x, y, z)
        L.tube(name + '_zip', [S(-0.158, -0.052, 0.15), S(-0.158, -0.052, 0.30), S(-0.118, -0.050, 0.404), S(0.118, -0.050, 0.404), S(0.158, -0.052, 0.30), S(0.158, -0.052, 0.15)], 0.0036, 'plastic_black', where, fillet=0.05, sides=3)
        L.tube(name + '_zip2', [(-0.108, -0.127, 0.192), (0.108, -0.127, 0.192)], 0.0032, 'plastic_black', where, sides=3)
        L.box(name + '_pull', (0.088, -0.134, 0.160), (0.094, -0.131, 0.192), 'steel_satin', where, 0.001)
        L.tube(name + '_loop', [(-0.035, 0.075, 0.385), (-0.03, 0.072, 0.445), (0.03, 0.072, 0.445), (0.035, 0.075, 0.385)], 0.0065, mat, where, fillet=0.02)
        for s in (-1, 1):
            L.tube(name + '_strap', [(s * 0.07, 0.10, 0.36), (s * 0.10, 0.16, 0.26), (s * 0.12, 0.10, 0.05)], 0.012, mat, where, fillet=0.08)


def straw_hat(at, turn, where, name='hat', r=0.19):
    """Crown, waved brim, a ribbon. Stands on its brim."""
    with moved(at, turn):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('uv')
        prof = [(0.003, 0.102), (0.03, 0.102), (0.062, 0.097), (0.080, 0.084), (0.088, 0.060), (0.092, 0.030), (0.096, 0.008), (0.108, 0.001)] + \
               [(0.108 + (r - 0.108) * t, -0.004 * t) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
        n = 64
        rows, s = [], 0
        for k, (q, z) in enumerate(prof):
            s += math.dist(prof[k - 1], (q, z)) if k else 0
            out = max(0, (q - 0.108) / (r - 0.108))
            rows.append(([bm.verts.new((q * math.cos(a) * 1.06, q * math.sin(a) * 0.95,
                                        z + out * (0.013 * math.sin(2 * a + 0.4) + 0.006 * math.sin(5 * a)) + 0.024))
                          for a in [6.2832 * i / n for i in range(n)]], s))
        for (a, sa), (b, sb) in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                f = bm.faces.new((a[i], b[i], b[j], a[j]))
                f.smooth = True
                for l, t in zip(f.loops, ((i, sa), (i, sb), (i + 1, sb), (i + 1, sa))):
                    l[uv].uv = (t[0] * 0.0105, t[1])
        bmesh.ops.solidify(bm, geom=bm.faces, thickness=0.0028)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        L.from_bmesh(name, bm, 'up_straw', where, uv=False)
        b = lathe(name + '_band', [(0.0992, 0.031), (0.0968, 0.048), (0.0955, 0.060), (0.0925, 0.060)], (0, 0, 0), 'up_canvas', where, 48)
        b.data.transform(Matrix.Diagonal((1.06, 0.95, 1, 1)))


def bun(at, turn, where, name='plush'):
    """A soft round toy shaped like a bread roll, with two bead eyes."""
    with moved(at, turn):
        ball(name, (0, 0, 0.13), (0.17, 0.12, 0.135), 'up_plush', where, sub=4, squash=2.5)
        for s in (-1, 1):
            ball(name + '_ear', (s * 0.095, 0.0, 0.255), (0.036, 0.026, 0.036), 'up_plush', where)
            ball(name + '_eye', (s * 0.052, -0.113, 0.165), (0.008, 0.006, 0.009), 'plastic_black', where, sub=2)
            ball(name + '_foot', (s * 0.075, -0.095, 0.028), (0.045, 0.05, 0.028), 'up_plush', where)
        ball(name + '_nose', (0, -0.121, 0.135), (0.030, 0.016, 0.021), 'up_matt', where, C('#e9d3ae'))
        ball(name + '_tip', (0, -0.137, 0.143), (0.007, 0.004, 0.005), 'plastic_black', where, sub=2)


def blind(name, axis, at, span, top, drop, where, mat='up_blind', cassette='up_wardrobe', pleats=0):
    """A roller blind (or pleated; pleats = height of a fold) hanging from a small cassette.
    at: the plane of the cloth."""
    P = (lambda a, d, h: (a, at + d, h)) if axis == 'x' else (lambda a, d, h: (at + d, a, h))

    def B(n, a, b, d, e, h, k, m, bev=0.002, seg=1):
        p, q = P(a, d, h), P(b, e, k)
        L.box(n, [min(x, y) for x, y in zip(p, q)], [max(x, y) for x, y in zip(p, q)], m, where, bev, seg)

    a, b = span
    B(name + '_box', a, b, -0.024, 0.024, top - 0.055, top, cassette, 0.006, 2)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    z0, z1 = top - drop, top - 0.050
    n = max(1, round((z1 - z0) / pleats)) * 2 if pleats else 8
    rows = []
    for i in range(n + 1):
        h = z1 + (z0 - z1) * i / n
        d = (0.006 if i % 2 else -0.006) if pleats else 0.0015 * math.sin(i * 1.3)
        rows.append((h, [bm.verts.new(P(s, d, h)) for s in (a + 0.012, b - 0.012)]))
    for (h, r), (k, q) in zip(rows, rows[1:]):
        f = bm.faces.new((r[0], r[1], q[1], q[0]))
        f.smooth = not pleats
        for l, t in zip(f.loops, ((0, h), (b - a, h), (b - a, k), (0, k))):
            l[uv].uv = t
    L.from_bmesh(name, bm, mat, where, uv=False)
    B(name + '_bar', a + 0.010, b - 0.010, -0.010, 0.010, z0 - 0.022, z0, cassette, 0.005, 2)
