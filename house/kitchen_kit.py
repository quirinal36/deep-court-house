"""Tools and finishes of the kitchen: turned, pressed and swept metal, brushed steel, cloth."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from . import lib as L
from . import mats
from .mats import mat

W = 'L1/Kitchen'  # where everything here goes

# 'turn' lays the grain along v (90) or along u (0); brushed() below sets the sheen to match.
mats.SCANS.update({
    'kit_steel': dict(scan='steel_brushed', size=1.1, color='#cfd0cf', flat=1.0, rough=(0.26, 0.33), normal=0.07, metal=1.0),
    'kit_steel_v': dict(scan='steel_brushed', size=1.1, turn=90, color='#cfd0cf', flat=1.0, rough=(0.26, 0.33), normal=0.07, metal=1.0),
    'kit_steel_top': dict(scan='steel_worn', size=1.3, turn=90, color='#d1d2d1', flat=1.0, rough=(0.17, 0.33), normal=0.16, metal=1.0),
    'kit_steel_edge': dict(scan='steel_brushed', size=1.1, turn=90, color='#8f8e8a', flat=1.0, rough=(0.34, 0.48), normal=0.10, metal=0.6),
    # The island's fronts: the same sheet, more matt.
    'kit_steel_front': dict(scan='steel_brushed', size=1.1, color='#c9c6be', flat=1.0, rough=(0.36, 0.46), normal=0.08, metal=1.0),
    'kit_steel_dark': dict(scan='steel_brushed', size=1.2, color='#75736d', flat=1.0, rough=(0.32, 0.46), normal=0.12, metal=0.6),
})
mats.PLAIN.update({
    'kit_black': ('#17181a', 0.42, 0.3, {}),  # edge strips, pantry
    'kit_slate': ('#34383d', 0.45, 0, {}),  # cupboards in the pantry
    'kit_iron': ('#1d1b19', 0.50, 0.0, {}),  # cast iron grates
    'kit_enamel': ('#131212', 0.30, 0, {'Coat Weight': 0.3}),
    'kit_crown': ('#cdbd9c', 0.30, 1.0, {}),  # burner rings: brass gone pale with heat
    'kit_spun': ('#cfcac1', 0.20, 1.0, {}),
    'kit_chrome': ('#d8d6d2', 0.10, 1.0, {}),
    'kit_tap': ('#c0c0be', 0.24, 1.0, {}),
    'kit_oven_glass': ('#060606', 0.05, 0, {'Coat Weight': 1.0, 'Coat Roughness': 0.02}),
    'kit_display': ('#1a0d08', 0.07, 0, {'Coat Weight': 1.0, 'Coat Roughness': 0.02}),
    'kit_glove': ('#e2bd5c', 0.5, 0, {'Subsurface Weight': 0.15, 'Subsurface Scale': 0.01}),
    'kit_lemon': ('#f5bb14', 0.36, 0, {'Subsurface Weight': 0.1, 'Subsurface Scale': 0.01}),
    'kit_red': ('#a8201c', 0.35, 0, {}),
    'kit_yellow': ('#d9b12c', 0.5, 0, {}),
    'kit_green': ('#4d6b3c', 0.45, 0, {}),
    'kit_olive': ('#7d8a5a', 0.6, 0, {}),
    'kit_salt': ('#ebe6dc', 0.85, 0, {}),
    'kit_spice': ('#8a4a22', 0.9, 0, {}),
    'kit_herb': ('#5d6238', 0.9, 0, {}),
    'kit_coffee': ('#2a1a11', 0.8, 0, {}),
    'kit_brown': ('#2c1a10', 0.22, 0, {}),  # dark bottles and tins
    'kit_rust': ('#8a4522', 0.4, 0, {}),
    'kit_pasta': ('#d9b469', 0.6, 0, {}),
    'kit_stoneware': ('#b7ad9d', 0.6, 0, {}),
    'kit_twig': ('#4d3a2a', 0.8, 0, {}),
    'kit_leaf': ('#6f8a3c', 0.5, 0, {'Subsurface Weight': 0.1, 'Subsurface Scale': 0.004}),
})


mats.GLOW['kit_figures'] = ((1.0, 0.42, 0.12), 0.9)


def finishes():
    """What the shared tables cannot say: the direction of the brushing, the skin of cast iron."""
    for name, along_u in (('kit_steel', True), ('kit_steel_v', False), ('kit_steel_top', False), ('kit_steel_edge', False), ('kit_steel_dark', True), ('kit_steel_front', True)):
        m = mat(name)
        tree = m.node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if shader.inputs['Tangent'].is_linked:
            continue
        t = tree.nodes.new('ShaderNodeTangent')
        t.direction_type, t.uv_map = 'UV_MAP', 'uv'
        tree.links.new(t.outputs['Tangent'], shader.inputs['Tangent'])
        shader.inputs['Anisotropic'].default_value = 0.45 if name == 'kit_steel_top' else 0.7
        # Light is smeared across the grooves; the tangent is u.
        shader.inputs['Anisotropic Rotation'].default_value = 0.25 if along_u else 0.0
    grain('kit_iron', 900, 0.0006)
    grain('kit_lemon', 420, 0.0016)
    grain('kit_stoneware', 300, 0.0006)
    grain('kit_glove', 350, 0.0005)
    for name, scale in (('kit_pasta', 130), ('kit_spice', 500), ('kit_herb', 350), ('kit_coffee', 260), ('kit_salt', 900)):
        crumbs(name, scale)


def grain(name, scale, depth):
    """A fine bump on a plain finish."""
    tree = mat(name).node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if shader.inputs['Normal'].is_linked:
        return
    coord, tex, bump = (tree.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'TexNoise', 'Bump'))
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 3
    bump.inputs['Distance'].default_value = depth
    tree.links.new(coord.outputs['Object'], tex.inputs['Vector'])
    tree.links.new(tex.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])


def crumbs(name, scale):
    """Makes a plain finish a heap of grains: each with its own tone, dark between them."""
    tree = mat(name).node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if shader.inputs['Normal'].is_linked:
        return
    new, join = tree.nodes.new, tree.links.new
    coord, tex, tone, mix, bump = (new('ShaderNode' + k) for k in ('TexCoord', 'TexVoronoi', 'MapRange', 'Mix', 'Bump'))
    tex.inputs['Scale'].default_value = scale
    join(coord.outputs['Object'], tex.inputs['Vector'])
    tone.inputs['From Max'].default_value = 0.8
    tone.inputs['To Min'].default_value, tone.inputs['To Max'].default_value = (1.02, 0.80) if name == 'kit_salt' else (1.15, 0.35)
    join(tex.outputs['Distance'], tone.inputs['Value'])
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    join(shader.inputs['Base Color'].links[0].from_socket, mix.inputs[6])
    join(tone.outputs['Result'], mix.inputs[7])
    join(mix.outputs[2], shader.inputs['Base Color'])
    bump.invert = True
    bump.inputs['Distance'].default_value = 0.6 / scale
    join(tex.outputs['Distance'], bump.inputs['Height'])
    join(bump.outputs['Normal'], shader.inputs['Normal'])


# ---------------------------------------------------------------- finishing
def done(name, bm, mats_, where, angle=38, uv=True, flat_faces=True):
    """Smooth where the surface bends gently, sharp at edges; big flat faces keep their own normal,
    so that rounded edges do not bleed shading into them (worked out for all at once by settle)."""
    o = L.from_bmesh(name, bm, mats_, where, uv=uv, smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    if flat_faces:
        m = o.modifiers.new('n', 'WEIGHTED_NORMAL')
        m.keep_sharp = True
        m.weight = 100
        _waiting.append(o)
    return o


_waiting = []


def settle():
    """Bakes the modifiers of everything done() has made; once for all, as each look at the
    evaluated scene costs time."""
    apply(*_waiting)
    _waiting.clear()


def apply(*objects):
    """Bakes modifiers into the mesh: the baker and the exporter need no special case."""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    made = [bpy.data.meshes.new_from_object(o.evaluated_get(graph)) for o in objects]
    for o, mesh in zip(objects, made):
        old, o.data = o.data, mesh
        o.modifiers.clear()
        bpy.data.meshes.remove(old)
        mesh.name = o.name
    return objects[0] if objects else None


def moved(bm, before, m):
    """Moves everything that is not in `before`, a set(bm.verts) taken earlier. (Counting does not
    do: bevels free places in the list, and new vertices fill them.)"""
    bmesh.ops.transform(bm, matrix=m, verts=[v for v in bm.verts if v not in before])


def along_y(o, rim=None):
    """Lays v along the length of a worktop on every side, so that the brushing runs with it.
    rim: its outline (x0, y0, x1, y1); the cut edges there are ground, duller than the top."""
    if rim:
        o.data.materials.append(mat('kit_steel_edge'))
        for f in o.data.polygons:
            c = f.center
            if abs(f.normal.z) < 0.3 and min(c.x - rim[0], rim[2] - c.x, c.y - rim[1], rim[3] - c.y) < 0.004:
                f.material_index = len(o.data.materials) - 1
    uv = o.data.uv_layers['uv'].data
    for f in o.data.polygons:
        n = [abs(c) for c in f.normal]
        for i in f.loop_indices:
            c = o.data.vertices[o.data.loops[i].vertex_index].co
            uv[i].uv = (c.x, c.y) if n[2] >= max(n) - 1e-6 else (c.z, c.y) if n[0] >= n[1] else (c.z, c.x)
    return o


def frame(origin, x, z=(0, 0, 1)):
    """Local axes to world: x along `x`, z up, y to the left of x."""
    x, z = Vector(x).normalized(), Vector(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


# ---------------------------------------------------------------- shapes
def rrect(x0, y0, x1, y1, r, n=6):
    """A rectangle with round corners, counter-clockwise."""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def circle(x, y, r, n=32):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def bridge(bm, a, b, index=0):
    """Quads between two closed rings with as many vertices."""
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i])).material_index = index


def ring(bm, pts, z):
    return [bm.verts.new((x, y, z)) for x, y in pts]


def fill(bm, rings, index=0, up=1):
    """One flat face with holes: the first ring is the outline."""
    edges = []
    for r in rings:
        for i in range(len(r)):
            a, b = r[i], r[(i + 1) % len(r)]
            edges.append(bm.edges.get((a, b)) or bm.edges.new((a, b)))
    made = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    faces = [g for g in made['geom'] if isinstance(g, bmesh.types.BMFace)]
    for f in faces:
        f.normal_update()
        if f.normal.z * up < 0:
            f.normal_flip()
        f.material_index = index
    return faces


def steps(x0, y0, x1, y1, r, rows):
    """Rings for loft(): the rectangle drawn in by `i` at height z, for each (i, z)."""
    return [(rrect(x0 + i, y0 + i, x1 - i, y1 - i, max(r - i, 0.003)), z) for i, z in rows]


def plate(bm, outline, holes, z0, z1, index=0, ease=0.0, bowls=False):
    """A sheet with holes from z0 to z1; `ease` rounds its upper outer edge. With bowls=True the
    holes get no rim of their own: a bowl is lofted from them."""
    top, low = [], []
    for k, pts in enumerate([outline, *holes]):
        e = ease if k == 0 else 0
        a = ring(bm, pts, z0)
        b = ring(bm, pts, z1 - e)
        if k == 0 or not bowls:
            bridge(bm, a, b, index)
        low.append(a)
        if e:
            for i in range(1, 4):
                t = math.pi / 2 * i / 3
                c = ring(bm, inset(pts, e * (1 - math.cos(t))), z1 - e + e * math.sin(t))
                bridge(bm, b, c, index)
                b = c
        top.append(b)
    fill(bm, top, index)
    fill(bm, low, index, up=-1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def inset(pts, d):
    """Moves a counter-clockwise outline inwards by d."""
    out = []
    n = len(pts)
    for i in range(n):
        p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
        u, v = (p - a).normalized(), (b - p).normalized()
        m = Vector((-(u.y + v.y), u.x + v.x))
        m.normalize()
        c = max(0.3, m.dot(Vector((-u.y, u.x))))
        q = p + m * d / c
        out.append((q.x, q.y))
    return out


def loft(bm, rows, index=0, cap=True):
    """Walls through rings [(outline, z), ...] with equal vertex counts, then a floor."""
    last = None
    for pts, z in rows:
        r = ring(bm, pts, z)
        if last:
            bridge(bm, last, r, index)
        last = r
    if cap:
        fill(bm, [last], index)
    return last


def lathe(bm, profile, at=(0, 0, 0), axis=(0, 0, 1), sides=40, index=0, wobble=None):
    """Turns [(radius, height), ...] round an axis. Radius 0 closes the shape."""
    rows = []
    for r, h in profile:
        if r < 1e-6:
            rows.append([bm.verts.new((0, 0, h))])
        else:
            rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), h))
                         for i in range(sides)])
    made = []
    for a, b in zip(rows, rows[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(a) == 1 and len(b) == 1:
                continue
            vs = (a[0], b[j], b[i]) if len(a) == 1 else (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i])
            made.append(bm.faces.new(vs))
    for f in made:
        f.material_index = index
        f.smooth = True
    if wobble:
        for row in rows:
            for v in row:
                v.co += wobble(v.co)
    m = Matrix.Translation(at) @ Vector(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=[v for row in rows for v in row])
    return made


def drawn(points, n=6):
    """A soft curve through the corners of a profile."""
    pts = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - u) * t * t + (3 * q - p - 3 * r + u) * t ** 3)
                             for p, q, r, u in zip(a, b, c, d)))
    return [(max(0, r), h) for r, h in out] + [points[-1]]


def square(w, h, b=0.002):
    """Section of a bar with eased edges, for sweep()."""
    return rrect(-w / 2, -h / 2, w / 2, h / 2, b, 2)


def round_(r, n=12):
    return circle(0, 0, r, n)


def sweep(bm, pts, section, index=0, closed=False, up=(0, 0, 1), scale=None, caps=True):
    """Draws a section (its y axis towards `up`) along points. scale: a factor per point."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    side = None
    for i, p in enumerate(pts):
        a = pts[i - 1] if i or closed else p
        b = pts[(i + 1) % n] if i < n - 1 or closed else p
        u, v = (p - a), (b - p)
        u = u.normalized() if u.length > 1e-9 else v.normalized()
        v = v.normalized() if v.length > 1e-9 else u
        t = (u + v).normalized()
        if side is None:
            side = t.cross(Vector(up))
            if side.length < 1e-3:
                side = t.cross(Vector((0, 1, 0)))
        side = (side - t * side.dot(t)).normalized()
        top = side.cross(t)
        # A mitred corner is wider than the bar.
        k = 1 / max(0.35, math.sqrt(max(0.0, (1 + u.dot(v)) / 2)))
        turn = (v - u)
        turn = turn.normalized() if turn.length > 1e-6 else Vector()
        s = scale[i] if scale else 1
        row = []
        for x, y in section:
            d = (side * x + top * y) * s
            if closed or 0 < i < n - 1:
                d += turn * turn.dot(d) * (k - 1)
            row.append(bm.verts.new(p + d))
        rings.append(row)
    made = []
    m = len(section)
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(m):
            q = (j + 1) % m
            made.append(bm.faces.new((a[q], a[j], b[j], b[q])))
    if caps and not closed:
        made += [bm.faces.new(rings[0]), bm.faces.new(list(reversed(rings[-1])))]
    for f in made:
        f.material_index = index
        f.smooth = True
    return made


def bend(points, r, steps=8, closed=False):
    """A path with rounded corners (true arcs near enough)."""
    return L.round_corners([Vector(p) for p in points], r, closed, steps)


# ---------------------------------------------------------------- soft things
def glove(name, at, turned, where, seed=0, left=False, swing=0.0):
    """A household glove hung by its cuff over a bar at `at` (the bar runs along local x),
    fingers down: blown up from spheres, melted together, then creased."""
    rnd = random.Random(seed)
    bm = bmesh.new()

    def blob(x, y, z, rx, ry, rz):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((rx, ry, rz, 1)))

    sign = -1 if left else 1
    bar = 0.0150
    turn = bar * math.pi / 2

    def line(s):
        """Along the flattened glove: behind the bar, over it, down in front."""
        if s < -turn:
            return bar, s + turn
        if s < turn:
            return -bar * math.sin(s / bar), bar * math.cos(s / bar)
        return -bar - 0.003, -(s - turn)

    # Cuff, narrow wrist, palm: half the width at each distance from the hem behind the bar.
    shape = [(-0.060, 0.051), (-0.02, 0.047), (0.03, 0.043), (0.075, 0.037), (0.105, 0.039), (0.140, 0.045), (0.175, 0.046), (0.190, 0.044)]
    s = shape[0][0]
    while s <= shape[-1][0]:
        (p, u), (q, v) = next((c, d) for c, d in zip(shape, shape[1:]) if s <= d[0] + 1e-9)
        half = u + (v - u) * (s - p) / (q - p)
        y, z = line(s)
        fat = 0.0036 + 0.0034 * max(0, min(1, (s - 0.06) / 0.06))
        for k in range(13):
            e = k / 6 - 1
            ripple = 0.0035 * math.sin(e * 5 + seed) * max(0, min(1, (s - 0.02) / 0.05))
            blob(half * e, y - ripple - 0.004 * (1 - e * e) * (fat > 0.005), z, 0.0065, fat * (1 - 0.3 * abs(e) ** 3), 0.006)
        s += 0.005
    tip = line(0.186)[1]
    for x, l, spread in ((-0.0345, 0.054, -0.10), (-0.0115, 0.074, -0.03), (0.0115, 0.070, 0.03), (0.0345, 0.056, 0.11)):
        p = Vector((x * sign, -bar - 0.007, tip))
        d = Vector((math.sin(spread) * sign, rnd.uniform(-0.18, 0.05), -1)).normalized()
        curl = Vector((rnd.uniform(-0.012, 0.012), rnd.uniform(-0.05, 0.0), 0))
        for i in range(18):
            p = p + d * l / 17
            d = (d + curl).normalized()
            blob(*p, 0.0120 - 0.0018 * i / 17, 0.0070, 0.0092)
    p, d = Vector((0.036 * sign, -bar - 0.006, line(0.112)[1])), Vector((0.42 * sign, -0.30, -0.95)).normalized()
    for i in range(18):
        p = p + d * 0.0040
        d = (d + Vector((-0.045 * sign, 0, -0.01))).normalized()
        blob(*p, 0.0128 - 0.0020 * i / 17, 0.0072, 0.0110)
    o = L.from_bmesh(name, bm, 'kit_glove', where, uv=False)
    m = o.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', 0.0022
    s = o.modifiers.new('s', 'SMOOTH')
    s.iterations, s.factor = 4, 0.5
    o.modifiers.new('d', 'DECIMATE').ratio = 0.3
    apply(o)
    place = Matrix.Translation(at) @ Matrix.Rotation(turned, 4, 'Z') @ Matrix.Rotation(swing, 4, 'Y')
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    for v in bm.verts:
        c = v.co * 26
        crease = noise.noise(Vector((c.x * 0.8, c.y, c.z * 1.7 + seed * 7))) + 0.5 * noise.noise(Vector((c.x * 2.1, c.y, c.z * 3.4 + seed)))
        v.co += v.normal * (0.0032 * crease)
    bmesh.ops.transform(bm, matrix=place, verts=bm.verts)
    bm.normal_update()
    L.box_uv(bm)
    bm.to_mesh(o.data)
    bm.free()
    o.data.shade_smooth()
    if not o.data.materials:
        o.data.materials.append(mat('kit_glove'))
    return o


def towel(name, bar, along, width, front, back, material, where, radius=0.0135, wall=0.03, seed=2):
    """A cloth laid over a bar: `bar` is the middle of its stretch, hanging towards `along` x up."""
    rnd = random.Random(seed)
    m = frame(bar, along)  # local x along the bar, y away from the wall when the wall is behind (-y)
    nu, total = 44, front + back
    nv = int(total / 0.008)
    phase = [rnd.uniform(0, 6.28) for _ in range(4)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    grid = []
    turn = radius * math.pi / 2
    for j in range(nv + 1):
        s = -back + total * j / nv
        row = []
        for i in range(nu + 1):
            t = i / nu - 0.5
            drop = max(0.0, abs(s) - turn)
            fold = min(1, drop / 0.16)
            wave = math.sin(t * 15 + phase[0] + 1.2 * drop) + 0.5 * math.sin(t * 31 + phase[1] + 4 * drop)
            if s < -turn:
                y, z = -radius - 0.002 + 0.002 * wave * fold, -drop
            elif s > turn:
                y, z = radius + 0.002 + fold * (0.006 + 0.0065 * wave) + 0.01 * drop, -drop
            else:
                a = s / radius
                y, z = radius * math.sin(a), radius * math.cos(a)
            x = t * width * (1 - 0.06 * fold) + 0.003 * math.sin(drop * 22 + phase[2]) * fold
            z -= 0.006 * t * fold + 0.0025 * wave * fold * (drop / front)
            row.append(bm.verts.new(m @ Vector((x, max(-wall, y), z))))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (a / nu, 1 - b / nv)
    o = L.from_bmesh(name, bm, material, where, uv=False, smooth=True)
    s = o.modifiers.new('t', 'SOLIDIFY')
    s.thickness, s.offset = 0.0016, 0
    return apply(o)


def lemon(bm, at, size, axis, seed):
    rnd = random.Random(seed)
    off = rnd.uniform(0, 50)
    pr = [(0, -0.040), (0.0045, -0.0395), (0.0075, -0.0365), (0.015, -0.0310), (0.0225, -0.0215), (0.0268, -0.0095), (0.0275, 0.002),
          (0.0255, 0.0130), (0.0200, 0.0230), (0.0125, 0.0305), (0.0062, 0.0350), (0.0040, 0.0385), (0.0024, 0.0405), (0, 0.0410)]
    lathe(bm, [(r * size, h * size) for r, h in pr], at, axis, 28,
          wobble=lambda c: Vector((1, 1, 0.5)) * 0.0016 * noise.noise(c * 45 + Vector((off, 0, 0))))


def twigs(name, at, where, stems=5, height=0.75, seed=4):
    """Cut branches just coming into leaf."""
    rnd = random.Random(seed)
    wood, green = bmesh.new(), bmesh.new()

    def leaf(p, d, size):
        side = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.3))).normalized()
        n = side.cross(d).normalized()
        droop = rnd.uniform(0.05, 0.3)
        rows = []
        for t, w in ((0, 0.04), (0.25, 0.75), (0.55, 1.0), (0.8, 0.6), (1.0, 0.03)):
            mid = p + d * t * size - Vector((0, 0, 1)) * droop * size * t * t
            h = 0.24 * size * w
            rows.append([green.verts.new(mid - side * h + n * h * 0.45), green.verts.new(mid), green.verts.new(mid + side * h + n * h * 0.45)])
        for a, b in zip(rows, rows[1:]):
            for k in (0, 1):
                green.faces.new((a[k], a[k + 1], b[k + 1], b[k])).smooth = True

    def branch(p, d, length, r, depth):
        steps = max(4, int(length / 0.035))
        pts, size = [p.copy()], [1.0]
        for i in range(steps):
            t = (i + 1) / steps
            wander = 0.17 if depth else 0.10
            d = (d + Vector((rnd.gauss(0, wander), rnd.gauss(0, wander), 0.05 + rnd.gauss(0, 0.06)))).normalized()
            p = p + d * length / steps
            pts.append(p.copy())
            size.append(1 - 0.72 * t)
            if i > steps * 0.25 and depth < 2 and rnd.random() < (0.42 if depth == 0 else 0.3):
                a = rnd.uniform(0, 6.28)
                out = (d * 0.75 + Vector((math.cos(a), math.sin(a), 0.1)) * 0.8).normalized()
                branch(p, out, length * rnd.uniform(0.22, 0.42) * (1.2 - 0.6 * t), r * size[-1] * 0.6, depth + 1)
            for _ in range(rnd.choice((0, 1, 1, 2)) if depth or t > 0.4 else 0):
                a = rnd.uniform(0, 6.28)
                leaf(p, (d * 0.7 + Vector((math.cos(a), math.sin(a), 0.2))).normalized(), rnd.uniform(0.020, 0.042))
        sweep(wood, pts, round_(r, 7), scale=size)
        leaf(p, d, rnd.uniform(0.02, 0.034))

    for k in range(stems):
        a = 6.28 * (k + rnd.uniform(-0.3, 0.3)) / stems
        lean = rnd.uniform(0.12, 0.42)
        d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        branch(Vector(at) + Vector((-0.012 * math.cos(a), -0.012 * math.sin(a), 0)), d, height * rnd.uniform(0.7, 1.05), rnd.uniform(0.0026, 0.0036), 0)
    return L.from_bmesh(name + '_wood', wood, 'kit_twig', where, smooth=True), L.from_bmesh(name + '_leaves', green, 'kit_leaf', where, smooth=True)


# ---------------------------------------------------------------- pieces used more than once
def basin(bm, box, r, z, deep, index=0):
    """A bowl welded into a sheet at height z; returns its outline, the hole to leave."""
    rows = steps(*box, r, [(0, z), (0.0009, z - 0.0007), (0.0024, z - 0.0026), (0.0032, z - 0.006), (0.006, z - deep + 0.016),
                           (0.0085, z - deep + 0.0065), (0.015, z - deep + 0.0015), (0.024, z - deep)])
    loft(bm, rows, index)
    return rows[0][0]


def drain(bm, x, y, z, r=0.043, index=0, dark=1):
    at = (x, y, z)
    lathe(bm, [(r, 0.0002), (r, 0.0014), (r - 0.004, 0.0020), (r - 0.010, 0.0006), (r - 0.013, 0.0002)], at, index=index)
    lathe(bm, [(r - 0.012, 0.0004), (0, 0.0005)], at, index=dark)
    lathe(bm, [(r - 0.017, 0.0010), (r - 0.018, 0.0032), (r - 0.022, 0.0042), (0.006, 0.0036), (0, 0.0036)], at, index=index)


def tap(name, foot, towards, height, reach, section, drop=0.035, bow=0.05, lever=1, finish='kit_tap'):
    """A single bent bar on a round foot, with a pin for a lever."""
    foot, t = Vector(foot), Vector(towards).normalized()
    up = Vector((0, 0, 1))
    bm = bmesh.new()
    lathe(bm, [(0.0245, 0), (0.0245, 0.005), (0.0235, 0.0062), (0, 0.0062)], foot)
    path = [foot + up * 0.004, foot + up * height, foot + up * height + t * reach, foot + up * (height - drop) + t * reach]
    sweep(bm, bend(path, bow, 12), section, up=t)
    lathe(bm, [(0.0062, 0), (0.0062, 0.0012), (0, 0.0012)], path[-1] - up * 0.0012, index=1, sides=20)
    side = up.cross(t) * lever
    p = foot + up * 0.062 + side * 0.0095
    lathe(bm, [(0.0098, 0), (0.0098, 0.016), (0.009, 0.017), (0, 0.017)], p, side, 24)
    q = p + side * 0.0095
    sweep(bm, [q, q + up * 0.030 + side * 0.004, q + up * 0.066 + side * 0.010], round_(0.0032, 10))
    return done(name, bm, [finish, 'kit_black'], W)


def sticker(name, label, at, r, z0, z1, half=1.15, face=math.pi):
    """A printed label round the side of a bottle, looking `face` (west unless told otherwise)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    n = 14
    rows = [[bm.verts.new((at[0] + r * math.cos(t), at[1] + r * math.sin(t), at[2] + z))
             for t in [face - half + 2 * half * i / n for i in range(n + 1)]] for z in (z0, z1)]
    for i in range(n):
        f = bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        f.smooth = True
        for l, c in zip(f.loops, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))):
            l[uv].uv = c
    return L.from_bmesh(name, bm, print_(label), W, uv=False, smooth=True)


def print_(label):
    return mats.picture('kit_label_' + label, L.STUDIO / 'made' / 'kitchen' / ('label_%s.png' % label), 0.7)


def jar(name, at, r, h, inside, lid, level=0.8, label=None):
    """A glass jar with something in it. The label looks west, into the room."""
    g = bmesh.new()
    lathe(g, [(0, 0.0005), (r * 0.9, 0.0005), (r, 0.004), (r, h * 0.84), (r * 0.82, h * 0.91), (r * 0.82, h * 0.95)], at, sides=28)
    done(name, g, 'glass', W)['role'] = 'glass'
    c = bmesh.new()
    k, f = r - 0.0022, h * 0.84 * level
    lathe(c, [(0, 0.004), (k * 0.92, 0.004), (k, 0.008), (k, f), (k * 0.6, f + 0.0025), (0, f + 0.003)], at, sides=24)
    done(name + '_in', c, inside, W)
    if label:
        sticker(name + '_label', label, at, r + 0.0004, h * 0.26, h * 0.60, 0.95)
    c = bmesh.new()
    q = r * 0.92
    lathe(c, [(q, h * 0.885), (q, h * 0.99), (q - 0.002, h), (0, h)], at, sides=32)
    done(name + '_lid', c, lid, W)


def bottle(name, at, r, h, body, cap, shoulder=0.62, neck=0.35, label=None, print=None, face=math.pi):
    bm = bmesh.new()
    s, n = h * shoulder, r * neck
    lathe(bm, [(0, 0), (r * 0.92, 0), (r, 0.004), (r, s), (r * 0.93, s + r * 0.35), (r * 0.6, s + r * 0.85), (n, s + r * 1.2), (n, h * 0.9)], at, sides=28)
    lathe(bm, [(n * 1.15, h * 0.88), (n * 1.15, h * 0.995), (n, h), (0, h)], at, index=1, sides=24)
    if label:
        lathe(bm, [(r + 0.0004, s * 0.2), (r + 0.0004, s * 0.82)], at, index=2, sides=28)
    if print:
        sticker(name + '_label', print, at, r + 0.0007, s * 0.2, s * 0.82, face=face)
    return done(name, bm, [body, cap, label or cap], W)
