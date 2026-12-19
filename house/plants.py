"""Trees, shrubs, ferns, grass and broken stone for site.py, grown in code.

Everything here ends in raw(), which turns numpy arrays into one mesh (loose stones are instances of a few such meshes): a tree is two meshes
(wood and leaves), each leaf a small folded blade of its own, so no picture of a leaf and no
cut-out alpha is needed and the light through the crown is the light between real leaves.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import lib as L
from . import mats

# ---------------------------------------------------------------- finishes
# Leaves carry their own colour in 'tint'; the finish is nearly white so that the tint is the colour.
mats.PLAIN.update({
    'leaf': ('#f4f4f4', 0.42, 0, {'Specular IOR Level': 0.4}),
    'leaf_far': ('#f4f4f4', 0.7, 0, {'Specular IOR Level': 0.2}),
})
mats.SCANS.update({
    'bark_pale': dict(scan='site_bark_pale', size=0.5, rough=(0.55, 0.85), normal=0.8),
    'bark_brown': dict(scan='site_bark_brown', size=0.4, color='#8f8478', flat=0.6, contrast=0.8, rough=(0.65, 0.95), normal=1.0),
})


def leaf_mat(name='leaf', through=0.45):
    """The plain finish made two-sided: half of the light goes through and comes out yellower."""
    fresh = not (name in mats._made and mats._made[name].name in bpy.data.materials)
    m = mats.mat(name)
    if fresh:
        tree = m.node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
        attr = next(n for n in tree.nodes if n.type == 'VERTEX_COLOR')
        warm = tree.nodes.new('ShaderNodeVectorMath')
        warm.operation = 'MULTIPLY'
        warm.inputs[1].default_value = (1.75, 1.75, 0.75)
        tree.links.new(attr.outputs['Color'], warm.inputs[0])
        glow = tree.nodes.new('ShaderNodeBsdfTranslucent')
        tree.links.new(warm.outputs['Vector'], glow.inputs['Color'])
        mix = tree.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = through
        tree.links.new(shader.outputs['BSDF'], mix.inputs[1])
        tree.links.new(glow.outputs['BSDF'], mix.inputs[2])
        tree.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m


# ---------------------------------------------------------------- numpy to mesh
def raw(name, verts, faces, mat, where=None, uv=None, tint=None, smooth=True):
    """verts (n, 3); faces a list of index arrays (m, 3) or (m, 4). uv and tint are per VERTEX.
    Returns the object, or only the mesh when where is None."""
    mesh = bpy.data.meshes.new(name)
    verts = np.asarray(verts, np.float32)
    faces = [np.asarray(f, np.int32) for f in faces if len(f)]
    loops = np.concatenate([f.ravel() for f in faces])
    sizes = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in faces])
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co', verts.ravel())
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set('vertex_index', loops)
    mesh.polygons.add(len(sizes))
    mesh.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    mesh.polygons.foreach_set('use_smooth', np.full(len(sizes), smooth))
    if uv is not None:
        layer = mesh.uv_layers.new(name='uv')
        layer.data.foreach_set('uv', np.asarray(uv, np.float32)[loops].ravel())
    if tint is not None:
        t = np.asarray(tint, np.float32)
        t = np.column_stack([t, np.ones(len(t), np.float32)])
        mesh.color_attributes.new('tint', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', t[loops].ravel())
    mesh.update(calc_edges=True)
    mesh.materials.append(mats.mat(mat) if isinstance(mat, str) else mat)
    if where is None:
        return mesh
    return L.link(bpy.data.objects.new(name, mesh), where)


def unit(v):
    return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def blade(width=0.5, fold=0.18, droop=0.22, belly=0.42):
    """One leaf in its own frame: x across, y towards the tip, z up; length 1."""
    v = []
    for t, w in ((0.0, 0.0), (0.22, 0.62), (belly, 1.0), (0.74, 0.62), (1.0, 0.0)):
        z = -droop * t * t
        w *= width / 2
        v += [(-w, t, z + fold * w), (0, t, z), (w, t, z + fold * w)] if w else [(0, t, z)]
    # Vertices: 0 the foot | 1 2 3 | 4 5 6 | 7 8 9 | 10 the tip
    quads = [q for a in (1, 4) for q in ((a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4))]
    return np.array(v), np.array([(0, 2, 1), (0, 3, 2), (7, 8, 10), (8, 9, 10)]), np.array(quads)


def small_blade(width=0.5):
    """Two triangles, for crowns that are only ever seen from afar."""
    v = [(0, 0, 0), (width / 2, 0.45, 0.06), (0, 1, -0.1), (-width / 2, 0.45, 0.06)]
    return np.array(v), np.array([(0, 1, 2), (0, 2, 3)]), np.zeros((0, 4), int)


def mid_blade(width=0.5):
    """Four triangles, still folded along the midrib: small leaves that nobody sees from closer than a metre."""
    w = width / 2
    v = [(0, 0, 0), (-w, 0.45, 0.03), (0, 0.48, -0.05), (w, 0.45, 0.03), (0, 1, -0.2)]
    return np.array(v), np.array([(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)]), np.zeros((0, 4), int)


def leaves(name, pos, tip, up, size, tint, where, shape=None, mat='leaf', parts=1):
    """Places a blade at every row of pos, pointing along tip with its face towards up.
    parts > 1 deals the leaves over several objects; all but the first are kept from the web viewer."""
    v, f3, f4 = shape or blade()
    pos, tip, up = (np.asarray(a, float) for a in (pos, tip, up))
    y = unit(tip)
    x = unit(np.cross(y, up) + 1e-6)
    z = np.cross(x, y)
    size = np.asarray(size, float)[:, None, None]
    co = pos[:, None] + size * (v[None, :, 0:1] * x[:, None] + v[None, :, 1:2] * y[:, None] + v[None, :, 2:3] * z[:, None])
    tint = np.asarray(tint, float)
    made = []
    for k in range(parts):
        c = co[k::parts]
        n = len(c)
        if not n:
            continue
        off = (np.arange(n) * len(v))[:, None, None]
        # The base of a blade is a little darker than its tip.
        shade = (0.86 + 0.2 * v[:, 1])[None, :, None] * tint[k::parts][:, None]
        o = raw(name if parts == 1 else '%s_%d' % (name, k), c.reshape(-1, 3),
                [(f3[None] + off).reshape(-1, 3), (f4[None] + off).reshape(-1, 4)], leaf_mat(mat), where,
                tint=np.broadcast_to(shade, (n, len(v), 3)).reshape(-1, 3))
        if where is not None and k:
            o['web'] = 'skip'
        made.append(o)
    return made


def tubes(name, paths, mat, where):
    """Round limbs: paths is a list of (points (n, 3), radii (n,)). Thin ones get fewer sides."""
    V, F, U, n0 = [], [], [], 0
    for pts, rad in paths:
        pts, rad = np.asarray(pts, float), np.asarray(rad, float)
        sides = 12 if rad[0] > 0.03 else 8 if rad[0] > 0.012 else 5 if rad[0] > 0.004 else 3
        d = unit(np.gradient(pts, axis=0))
        ref = np.array([0.0, 0, 1]) if abs(d[0][2]) < 0.9 else np.array([1.0, 0, 0])
        a = unit(np.cross(d, ref))
        b = np.cross(d, a)
        ang = np.linspace(0, 2 * math.pi, sides + 1)
        ring = np.cos(ang)[None, :, None] * a[:, None] + np.sin(ang)[None, :, None] * b[:, None]
        v = pts[:, None] + rad[:, None, None] * ring
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        uu = np.broadcast_to(ang[None] * max(0.01, rad[0]), v.shape[:2])
        vv = np.broadcast_to(run[:, None] + pts[0][0] * 3.7, v.shape[:2])
        m = len(pts)
        i = np.arange(m - 1)[:, None] * (sides + 1) + np.arange(sides)[None]
        i = i.ravel() + n0
        F.append(np.column_stack([i, i + 1, i + sides + 2, i + sides + 1]))
        V.append(v.reshape(-1, 3))
        U.append(np.stack([uu, vv], -1).reshape(-1, 2))
        n0 += m * (sides + 1)
    return raw(name, np.concatenate(V), [np.concatenate(F)], mat, where, uv=np.concatenate(U))


# ---------------------------------------------------------------- trees
# One entry per order of branching. n: shoots per limb; ratio: their length against their parent's;
# angle: how far they lean out of it; wander: how crooked they grow; rise: how strongly they seek the
# light (below 0 they hang); start: the bare share of the limb; flat: 0 leaves the shoots round the limb,
# 1 presses them into level sprays, as maples and dogwoods grow.
def grow(rnd, base, spec, keep=None):
    """Returns limbs [(points, radii)], and leaf arrays (pos, tip, up). keep: ((x0, x1), (y0, y1))
    the limbs turn away from, where there are walls."""
    limbs, lp, lt, lu = [], [], [], []
    last = len(spec['n'])
    gauss = rnd.gauss

    def limb(p, d, length, r0, order, spin):
        steps = (12, 8, 6, 4, 3)[min(order, 4)]
        p, d = Vector(p), Vector(d).normalized()
        pts, dirs, rad = [p.copy()], [d.copy()], [r0]
        bend = Vector((gauss(0, 1), gauss(0, 1), gauss(0, 0.5))) * spec['wander'][order]
        for i in range(steps):
            t = (i + 1) / steps
            bend = bend * 0.55 + Vector((gauss(0, 1), gauss(0, 1), gauss(0, 0.6))) * spec['wander'][order]
            d = d + bend
            d.z += spec['rise'][order] * (0.5 + t) / steps * 3
            q = p + d.normalized() * (length / steps)
            if keep:
                for a in (0, 1):
                    for side, lim in ((1, keep[a][0]), (-1, keep[a][1])):
                        gap = (q[a] - lim) * side
                        if gap < 0.35:
                            d[a] += side * (0.35 - gap) * 1.6
            d.normalize()
            p = p + d * (length / steps)
            pts.append(p.copy())
            dirs.append(d.copy())
            rad.append(max(0.0011, r0 * (1 - spec['taper'] * t ** 1.15)))
        limbs.append(([tuple(v) for v in pts], rad))
        if order == last:
            foliage(pts, dirs, length, spin)
            return
        n = max(1, round(spec['n'][order] * (0.75 + 0.5 * rnd.random())))
        s0 = spec['start'][order]
        for j in range(n):
            t = min(0.985, s0 + (1 - s0) * (j + 0.2 + 0.7 * rnd.random()) / n)
            k = min(steps - 1, int(t * steps))
            f = t * steps - k
            at = pts[k].lerp(pts[k + 1], f)
            along = dirs[k + 1]
            spin += 2.399 + gauss(0, 0.35)
            side = along.orthogonal().normalized()
            side.rotate(Matrix.Rotation(spin, 3, along))
            flat = spec.get('flat', 0)
            if order >= 1 and flat:
                level = Vector((along.y, -along.x, 0)) * (1 if j % 2 else -1)
                if level.length > 0.1:
                    side = side.lerp(level.normalized() + Vector((0, 0, gauss(0.05, 0.15))), flat).normalized()
            a = math.radians(spec['angle'][order] * (1 + gauss(0, 0.16)))
            out = along * math.cos(a) + side * math.sin(a)
            size = length * spec['ratio'][order] * (1.15 - 0.55 * t) * (1 + gauss(0, 0.15))
            r = max(0.0012, min((rad[k] * (1 - f) + rad[k + 1] * f) * 0.72, r0 * spec['thin'][order] * (0.8 + 0.4 * rnd.random())))
            limb(at, out, max(0.04, size), r, order + 1, spin)
        # The limb itself ends in a leafy shoot.
        foliage(pts[-3:], dirs[-3:], length / steps * 2, spin)

    def foliage(pts, dirs, length, spin):
        n = max(1, round(length / spec['gap'] * (0.8 + 0.4 * rnd.random())))
        m = len(pts) - 1
        for j in range(n + 1):
            t = 1.0 if j == n else (j + 0.5 + 0.3 * gauss(0, 1)) / n
            t = min(1, max(0.12, t))
            k = min(m - 1, int(t * m))
            at = pts[k].lerp(pts[k + 1], t * m - k)
            along = dirs[min(k + 1, m)]
            side = Vector((along.y, -along.x, 0.0)) * (1 if j % 2 else -1)
            if side.length < 0.2:
                side = Vector((math.cos(spin + j * 2.4), math.sin(spin + j * 2.4), 0))
            side.normalize()
            tip = along * (1.0 if j == n else 0.55) + side * (0 if j == n else 0.85)
            tip += Vector((gauss(0, 0.22), gauss(0, 0.22), gauss(spec['hang'], 0.22)))
            stalk = tip.normalized() * spec['leaf'] * 0.22
            lp.append(tuple(at + stalk))
            lt.append(tuple(tip))
            lu.append((gauss(0, 0.35), gauss(0, 0.35), 1))

    for stem in base:
        limb(stem['at'], stem['dir'], stem['length'], stem['radius'], 0, rnd.uniform(0, 6.28))
    return limbs, np.array(lp), np.array(lt), np.array(lu)


def hues(r, n, low, high, spread=0.12, height=None, top=None):
    """Leaf colours between two, with single leaves lighter or darker. height (0..1) mixes in `top`."""
    t = r.beta(2, 2, (n, 1))
    c = np.array(low) * (1 - t) + np.array(high) * t
    if top is not None:
        h = np.clip(height, 0, 1)[:, None]
        c = c * (1 - h) + np.array(top) * h
    return np.clip(c * (1 + r.normal(0, spread, (n, 1))), 0.004, 0.95)


def stems(rnd, at, n, spread, height, radius, lean):
    """The feet of a clump: n stems standing close, leaning apart."""
    out = []
    turn = rnd.uniform(0, 6.28)
    for i in range(n):
        a = turn + i * 6.283 / n + rnd.gauss(0, 0.35)
        l = lean * rnd.uniform(0.45, 1.2) if n > 1 else lean
        r = spread * rnd.uniform(0.35, 1) if n > 1 else 0
        out.append(dict(at=(at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] - 0.08),
                        dir=(math.sin(l) * math.cos(a), math.sin(l) * math.sin(a), math.cos(l)),
                        length=height * rnd.uniform(0.78, 1.08), radius=radius * rnd.uniform(0.65, 1.1)))
    return out


# The kinds that stand in the gardens.
MAPLE = dict(n=(7, 6, 4), ratio=(0.40, 0.50, 0.5), angle=(50, 46, 42), wander=(0.085, 0.11, 0.13, 0.15),
             rise=(0.10, 0.05, 0.0, -0.02), start=(0.30, 0.25, 0.15), thin=(0.40, 0.5, 0.5), taper=0.78, flat=0.8,
             gap=0.036, leaf=0.056, hang=-0.12)
BIRCH = dict(n=(24, 6, 3), ratio=(0.235, 0.46, 0.5), angle=(50, 42, 40), wander=(0.026, 0.09, 0.13, 0.15),
             rise=(0.04, 0.09, 0.01, -0.07), start=(0.30, 0.25, 0.15), thin=(0.24, 0.5, 0.5), taper=0.84, flat=0.1,
             gap=0.028, leaf=0.046, hang=-0.4)
THIN = dict(n=(8, 4), ratio=(0.25, 0.48), angle=(30, 38), wander=(0.05, 0.12, 0.16), rise=(0.08, 0.16, 0.04),
            start=(0.40, 0.2), thin=(0.36, 0.5), taper=0.82, flat=0.3, gap=0.020, leaf=0.036, hang=0.0)
BUSH = dict(n=(8, 6, 4), ratio=(0.40, 0.5, 0.5), angle=(42, 45, 45), wander=(0.07, 0.11, 0.14, 0.16),
            rise=(0.04, 0.10, 0.08, 0.02), start=(0.18, 0.2, 0.1), thin=(0.45, 0.5, 0.5), taper=0.78, flat=0.0,
            gap=0.03, leaf=0.052, hang=0.1)
PARK = dict(n=(15, 7, 3), ratio=(0.42, 0.45, 0.5), angle=(56, 48, 45), wander=(0.03, 0.10, 0.14, 0.15),
            rise=(0.05, 0.12, 0.04, 0.0), start=(0.24, 0.2, 0.1), thin=(0.34, 0.5, 0.5), taper=0.85, flat=0.0,
            gap=0.10, leaf=0.12, hang=-0.1)


def tree(name, at, kind, where, seed, height, n=1, spread=0.1, radius=0.03, lean=0.1, keep=None, bark='bark_brown',
         low=(0.10, 0.22, 0.03), high=(0.24, 0.40, 0.07), top=None, size=None, width=0.52, parts=3, far=False, share=1.0, light=False):
    """Grows one tree or shrub and returns its objects. `share` thins the leaves: 0.3 is early spring."""
    rnd = random.Random(seed)
    r = np.random.default_rng(seed)
    limbs, p, t, u = grow(rnd, stems(rnd, at, n, spread, height, radius, lean), kind, keep)
    if share < 1:
        # Whole shoots stay bare rather than single leaves missing.
        pick = np.sin(p[:, 0] * 9.1 + seed) + np.sin(p[:, 1] * 8.3) + np.sin(p[:, 2] * 7.7) + r.normal(0, 1.1, len(p))
        k = pick < np.quantile(pick, share)
        p, t, u = p[k], t[k], u[k]
    wood = tubes(name + '_wood', limbs, bark, where)
    print('  %s: %d limbs, %d leaves' % (name, len(limbs), len(p)))
    s = r.normal(1, 0.2, len(p)).clip(0.45, 1.5) * (size or kind['leaf'])
    c = hues(r, len(p), low, high, 0.14, (p[:, 2] - at[2]) / height if top is not None else None, top)
    shape = small_blade(width * 1.3) if far else mid_blade(width) if light else blade(width)
    return [wood, *leaves(name + '_leaves', p, t, u, s, c, where, shape, 'leaf_far' if far else 'leaf', parts)]


# ---------------------------------------------------------------- low plants
def nandina(name, at, where, seed, height=0.95, canes=9, red=0.8, spread=0.09):
    """Upright canes, each with feathery compound leaves that redden towards the top."""
    rnd, r = random.Random(seed), np.random.default_rng(seed)
    limbs, pos, tip, up, hue = [], [], [], [], []
    for s in stems(rnd, at, canes, spread, height, 0.0052, 0.17):
        d, p = Vector(s['dir']), Vector(s['at'])
        pts = [p.copy()]
        for i in range(9):
            d = (d + Vector((rnd.gauss(0, 0.035), rnd.gauss(0, 0.035), 0.02))).normalized()
            p = p + d * s['length'] / 9
            pts.append(p.copy())
        limbs.append(([tuple(q) for q in pts], np.linspace(s['radius'], 0.0022, 10)))
        turn = rnd.uniform(0, 6.28)
        count = rnd.randint(8, 12)
        for j in range(count):
            h = 0.30 + 0.70 * (j / (count - 1)) ** 0.85
            k = min(8, int(h * 9))
            root = pts[k].lerp(pts[k + 1], min(1, h * 9 - k))
            turn += 2.4 + rnd.gauss(0, 0.3)
            out = Vector((math.cos(turn), math.sin(turn), 0.35 + 0.9 * h)).normalized()
            reach = height * 0.24 * rnd.uniform(0.7, 1.15) * (1.1 - 0.45 * h)
            at_ = lambda t: root + out * reach * t - Vector((0, 0, reach * 0.35 * t * t))
            limbs.append(([tuple(at_(t)) for t in np.linspace(0, 1, 5)], np.linspace(0.0016, 0.0007, 5)))
            tone = min(1, max(0, (h - 0.35) * 1.5 + rnd.gauss(0, 0.16))) * red
            for t in (0.4, 0.62, 0.84, 1.0):
                foot = at_(t)
                for side in ((1, -1) if t < 1 else (0,)):
                    pin = (out * 0.6 + Vector((-out.y, out.x, 0)).normalized() * side * 0.8).normalized()
                    long_ = reach * 0.42 * (1.15 - 0.4 * t)
                    if side:
                        limbs.append(([tuple(foot), tuple(foot + pin * long_)], [0.0008, 0.0005]))
                    for q in (0.35, 0.7, 1.0):
                        for e in ((1, -1) if q < 1 else (0,)):
                            c = Vector((-pin.y, pin.x, 0)).normalized() * e
                            pos.append(tuple(foot + pin * long_ * q * (1 if side else 0.5)))
                            tip.append(tuple(pin * 0.7 + c * 0.75 + Vector((rnd.gauss(0, 0.15), rnd.gauss(0, 0.15), rnd.gauss(-0.12, 0.2)))))
                            up.append((rnd.gauss(0, 0.35), rnd.gauss(0, 0.35), 1))
                            hue.append(tone)
    hue = np.array(hue)[:, None]
    green, gold, rose = np.array((0.13, 0.25, 0.035)), np.array((0.42, 0.36, 0.05)), np.array((0.42, 0.075, 0.055))
    c = np.where(hue < 0.5, green + (gold - green) * hue * 2, gold + (rose - gold) * (hue * 2 - 1))
    c = c * r.normal(1, 0.16, (len(c), 1)).clip(0.5, 1.5)
    size = r.normal(0.040, 0.008, len(pos)).clip(0.015)
    return [tubes(name + '_wood', limbs, 'bark_brown', where),
            *leaves(name + '_leaves', pos, tip, up, size, c, where, blade(0.27, belly=0.36), parts=2)]


def fern(name, at, where, seed, fronds=9, reach=0.5, tone=(0.13, 0.30, 0.03)):
    """A shuttlecock of arching fronds, each cut twice, as the ones under the stair window."""
    rnd, r = random.Random(seed), np.random.default_rng(seed)
    limbs, pos, tip, up, size = [], [], [], [], []
    turn = rnd.uniform(0, 6)
    for i in range(fronds):
        turn += 6.283 / fronds + rnd.gauss(0, 0.22)
        out = Vector((math.cos(turn), math.sin(turn), 0))
        lat = Vector((-out.y, out.x, 0))
        l = reach * rnd.uniform(0.7, 1.12)
        climb, curl = rnd.uniform(0.75, 1.5), rnd.gauss(0, 0.16)
        at_ = lambda t: (Vector(at) + out * l * t * (1 - 0.08 * t) + lat * curl * l * t * t
                         + Vector((0, 0, l * climb * (t - 0.85 * t * t))))
        limbs.append(([tuple(at_(t)) for t in np.linspace(0, 1, 9)], np.linspace(0.0022, 0.0006, 9)))
        pairs, lobes = 22, 13
        for j in range(pairs):
            t = 0.16 + 0.84 * (j + 0.5) / pairs
            foot = at_(t)
            along = (at_(min(1, t + 0.02)) - at_(t - 0.02)).normalized()
            wide = l * 0.27 * math.sin(math.pi * min(1, (t - 0.06) / 0.94) ** 0.62) + 0.004
            for side in (1, -1):
                pin = (lat * side + along * 0.30 + Vector((0, 0, rnd.gauss(-0.18, 0.06)))).normalized()
                for q in range(lobes):
                    s = (q + 0.5) / lobes
                    for e in (1, -1):
                        pos.append(tuple(foot + pin * wide * s))
                        tip.append(tuple(along * e * 0.62 + pin * 0.85))
                        up.append((rnd.gauss(0, 0.2), rnd.gauss(0, 0.2), 1))
                        size.append(max(0.004, l * 0.030 * (1.1 - 0.85 * s) * min(1, 1.4 - t)))
                pos.append(tuple(foot + pin * wide * 0.9))
                tip.append(tuple(pin))
                up.append((0, 0, 1))
                size.append(wide * 0.14)
    c = hues(r, len(pos), np.array(tone) * 0.8, np.array(tone) * 1.35, 0.08)
    return [tubes(name + '_ribs', limbs, 'bark_brown', where),
            *leaves(name, pos, tip, up, size, c, where, small_blade(0.42), 'leaf', 2)]


def shell(r, centre, radii, n, size, low, high, seed, deep=0.30, lump=0.16):
    """Leaves on a bumpy ellipsoid, facing outwards: (pos, tip, up, size, tint). The deeper ones are darker."""
    d = unit(r.normal(0, 1, (n, 3)))
    bump = 1 + lump * (2 * noise(d[:, 0] * 2.3 + d[:, 2] * 1.7 + seed, d[:, 1] * 2.3 - d[:, 2] * 1.3, 1.0, seed, 3) - 1)
    k = bump * (1 - deep * r.beta(1.0, 2.2, n))
    pos = np.array(centre) + d * np.array(radii) * k[:, None]
    tip = d * 0.8 + r.normal(0, 0.45, (n, 3)) + np.array([0, 0, 0.12])
    up = d + np.array([0, 0, 0.7]) + r.normal(0, 0.3, (n, 3))
    inner = np.clip((bump - k) / max(deep, 1e-3), 0, 1)
    c = hues(r, n, low, high, 0.13) * (1.05 - 0.55 * inner)[:, None]
    return pos, tip, up, size * r.normal(1, 0.2, n).clip(0.5, 1.5), c


def dome(name, at, radii, height, where, seed, n=7500, size=0.062, low=(0.13, 0.25, 0.02), high=(0.36, 0.52, 0.07), legs=6):
    """A clipped, round shrub: a full shell of leaves over a few stems. at: its foot; height: of its top above the foot."""
    r, rnd = np.random.default_rng(seed), random.Random(seed)
    mid = np.array([at[0], at[1], at[2] + height - radii[2]])
    limbs = []
    for i in range(legs):
        a = i * 6.283 / legs + rnd.gauss(0, 0.3)
        foot = np.array(at) + 0.10 * np.array([math.cos(a), math.sin(a), -0.8])
        for _ in range(4):
            b, e = a + rnd.gauss(0, 0.7), rnd.uniform(0.1, 1.2)
            end = mid + 0.78 * np.array(radii) * np.array([math.cos(b) * math.cos(e), math.sin(b) * math.cos(e), math.sin(e)])
            t = np.linspace(0, 1, 7)[:, None]
            bow = np.array([math.cos(a), math.sin(a), 0]) * 0.16 * np.sin(t * 3.14)
            limbs.append((foot * (1 - t) + end * t + bow + np.array([rnd.gauss(0, 0.03), rnd.gauss(0, 0.03), 0]) * t, np.linspace(0.015, 0.003, 7)))
    made = [tubes(name + '_wood', limbs, 'bark_brown', where)]
    for k, (deep, shape) in enumerate(((0.22, blade(0.5)), (0.5, mid_blade(0.6)))):
        p, t, u, s, c = shell(r, mid, radii, n, size, low, high, seed, deep, 0.42)
        made += leaves('%s_leaves%d' % (name, k), p, t, u, s, c, where, shape, 'leaf')
    return made


def crown(name, where, seed, height, spread, clumps=22, per=110, leaf=0.17, low=(0.08, 0.15, 0.025), high=(0.24, 0.34, 0.06), bare=0.22,
          top=0.0, lump=0.30, shape=None):
    """A grown tree for the middle distance: a trunk, limbs, and a crown made of clumps of leaves.
    top > 0 narrows it upwards (1: a fir). Stands at the origin."""
    r, rnd = np.random.default_rng(seed), random.Random(seed)
    limbs = [(np.array([(0.05 * spread * math.sin(3 * t + seed), 0.05 * spread * math.cos(2.3 * t), height * 0.9 * t - 0.1) for t in np.linspace(0, 1, 9)]),
              np.linspace(0.013 * height + 0.01, 0.012, 9))]
    parts = []
    for i in range(clumps):
        h = bare + (0.97 - bare) * (i + rnd.random()) / clumps  # its share of the height
        f = (h - bare) / (1 - bare)
        wide = 1.08 - f if top >= 0.5 else max(0.0, math.sin(math.pi * min(1, 0.16 + 0.84 * f) ** 0.8)) ** 0.6
        a = i * 2.4 + rnd.gauss(0, 0.4)
        d = spread / 2 * max(0.06, wide) * rnd.uniform(0.35, 0.95)
        c = np.array([d * math.cos(a), d * math.sin(a), h * height])
        size = spread * lump * rnd.uniform(0.6, 1.15) * (1 - 0.35 * f)
        shade = rnd.uniform(0.75, 1.15) * (0.72 + 0.42 * f)
        parts.append(shell(r, c, (size, size, size * (0.4 if top >= 0.5 else 0.62)), per, leaf, np.array(low) * shade, np.array(high) * shade, seed + i, 0.55, 0.3))
        b = np.linspace(0, 1, 5)[:, None]
        foot = np.array([0, 0, max(0.1, h - 0.22) * height])
        limbs.append((foot * (1 - b) + c * b + np.array([0, 0, 0.12]) * np.sin(b * 3.1), np.linspace(0.005 * height, 0.006, 5)))
    p, t, u, s, c = (np.concatenate(v) for v in zip(*parts))
    return [tubes(name + '_wood', limbs, 'bark_brown', where), *leaves(name + '_leaves', p, t, u, s, c, where, shape or small_blade(0.8), 'leaf_far')]


def tussock(name, at, where, seed, blades=190, length=0.34, low=(0.10, 0.17, 0.03), high=(0.30, 0.34, 0.09), dry=0.2,
            wide=0.0035, spread=0.05):
    """A clump of sedge: thin blades that arch over, a few of them straw."""
    r = np.random.default_rng(seed)
    a = r.uniform(0, 6.283, blades)
    l = length * r.uniform(0.5, 1.1, blades)
    lean = r.uniform(0.15, 1.05, blades)
    out = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    lat = np.column_stack([-np.sin(a), np.cos(a), 0 * a])
    root = np.array(at) + out * (spread * np.sqrt(r.random(blades)))[:, None]
    rows = 5
    V = []
    for k in range(rows):
        t = k / (rows - 1)
        ang = np.minimum(lean * (0.35 + 1.5 * t), 1.75)
        mid = root + out * (l * t * np.sin(ang))[:, None] + np.array([0, 0, 1]) * (l * t * np.cos(ang))[:, None]
        w = wide * (1 - t ** 2 * 0.95)
        V += [mid - lat * w, mid + lat * w]
    V = np.stack(V, 1)
    f = np.array([(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(rows - 1)])
    F = (f[None] + (np.arange(blades) * rows * 2)[:, None, None]).reshape(-1, 4)
    c = hues(r, blades, low, high, 0.15)
    straw = r.random(blades) < dry
    c[straw] = np.array((0.42, 0.31, 0.14)) * r.uniform(0.6, 1.2, (straw.sum(), 1))
    shade = np.repeat(np.linspace(0.55, 1.15, rows), 2)[None, :, None] * c[:, None]
    return raw(name, V.reshape(-1, 3), [F], leaf_mat('leaf'), where, tint=shade.reshape(-1, 3))


# ---------------------------------------------------------------- stone
def rubble(n, seed, points=11, flat=0.62, bevel=0.0):
    """n broken stones of size 1 as (verts, tris): the hull of a few random points."""
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        bm = bmesh.new()
        sx, sy = rnd.uniform(0.8, 1.1), rnd.uniform(0.6, 0.9)
        for _ in range(points):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * rnd.uniform(0.8, 1)
            bm.verts.new((d.x * sx / 2, d.y * sy / 2, d.z * flat / 2))
        hull = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in hull['geom_interior'] if isinstance(v, bmesh.types.BMVert)], context='VERTS')
        if bevel:
            bmesh.ops.dissolve_limit(bm, angle_limit=0.16, verts=bm.verts, edges=bm.edges)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.6)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.index_update()
        out.append((np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])))
        bm.free()
    return out


def scatter_nodes(kinds):
    """Node group that puts one of the objects in collection `kinds` on every point (attributes: which, turn, size)."""
    g = bpy.data.node_groups.new(kinds.name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, K = g.nodes, g.links.new
    start, end = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    info, put = N.new('GeometryNodeCollectionInfo'), N.new('GeometryNodeInstanceOnPoints')
    info.inputs['Collection'].default_value = kinds
    info.inputs['Separate Children'].default_value = info.inputs['Reset Children'].default_value = True
    put.inputs['Pick Instance'].default_value = True
    for attribute, kind, socket in (('which', 'INT', 'Instance Index'), ('turn', 'FLOAT_VECTOR', 'Rotation'), ('size', 'FLOAT', 'Scale')):
        n = N.new('GeometryNodeInputNamedAttribute')
        n.data_type, n.inputs['Name'].default_value = kind, attribute
        K(n.outputs['Attribute'], put.inputs[socket])
    K(start.outputs[0], put.inputs['Points'])
    K(info.outputs[0], put.inputs['Instance'])
    K(put.outputs[0], end.inputs[0])
    return g


def stones(name, pos, size, mat, where, seed, tint, kinds=None, tilt=0.35, smooth=False, shades=4):
    """Many loose stones, each an instance of a few shapes in a few shades. tint: (low rgb, high rgb) multiplying the finish."""
    r = np.random.default_rng(seed)
    kinds = kinds or rubble(10, seed)
    pos, size, n = np.asarray(pos, float), np.asarray(size, float), len(pos)
    shelf = bpy.data.collections.new(name + '_kinds')  # never linked to the scene: only the copies show
    grain = float(size.mean())                         # the finish is laid on at the size of a typical stone
    for k, (v, f) in enumerate(kinds):
        for j in range(shades):
            t = (j + 0.5) / shades
            own = v * grain
            uv = own[:, :2] + own[:, 2:] * np.array([0.7, 0.6]) + r.uniform(0, 9, (1, 2))
            col = np.array(tint[0]) * (1 - t) + np.array(tint[1]) * t
            o = raw('%s_kind%03d' % (name, k * shades + j), v, [f], mat, shelf, uv, np.tile(col, (len(v), 1)), smooth)
            o['web'] = 'skip'
    m = bpy.data.meshes.new(name)
    m.vertices.add(n)
    m.vertices.foreach_set('co', pos.astype(np.float32).ravel())
    turn = np.column_stack([r.normal(0, tilt, n), r.normal(0, tilt, n), r.uniform(0, 6.283, n)])
    for attribute, kind, key, values in (('which', 'INT', 'value', r.integers(0, len(kinds) * shades, n).astype(np.int32)),
                                         ('turn', 'FLOAT_VECTOR', 'vector', turn.astype(np.float32)), ('size', 'FLOAT', 'value', size.astype(np.float32))):
        m.attributes.new(attribute, kind, 'POINT').data.foreach_set(key, values.ravel())
    o = L.link(bpy.data.objects.new(name, m), where)
    o.modifiers.new('stones', 'NODES').node_group = scatter_nodes(shelf)
    o['web'] = 'skip'
    print('%s: %d stones' % (name, n))
    return o


def strewn(r, bounds, inside, per_m2):
    """Evenly strewn points: one to a cell of a jittered grid, so that no bare patches or heaps appear."""
    (x0, y0), (x1, y1) = bounds
    s = 1 / math.sqrt(per_m2)
    X, Y = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s))
    P = np.column_stack([X.ravel(), Y.ravel()]) + r.uniform(0, s, (X.size, 2))
    return P[inside(P[:, 0], P[:, 1])]


# ---------------------------------------------------------------- noise and ground
def noise(x, y, scale=1.0, seed=0, octaves=4):
    """Smooth value noise in 0..1 over arrays."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    total, amp, norm = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        u, v = x / scale * 2 ** o + seed * 17.3 + o * 5.1, y / scale * 2 ** o - seed * 9.7 + o * 3.3
        i, j = np.floor(u), np.floor(v)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        h = lambda p, q: (np.sin(p * 127.1 + q * 311.7 + o * 74.7) * 43758.5453) % 1.0
        total += amp * ((h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b)
        norm += amp
        amp *= 0.5
    return total / norm


def ground(name, bounds, step, mat, where, height, tint=None, inside=None):
    """A sheet of ground over a rectangle; height(x, y) and tint(x, y) take and give arrays."""
    (x0, y0), (x1, y1) = bounds
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1))
    x, y = X.ravel(), Y.ravel()
    i = (np.arange(ny)[:, None] * (nx + 1) + np.arange(nx)).ravel()
    F = np.column_stack([i, i + 1, i + nx + 2, i + nx + 1])
    if inside is not None:
        F = F[inside(x[F].mean(1), y[F].mean(1))]
    z = height(x, y) if callable(height) else np.full_like(x, height)
    return raw(name, np.column_stack([x, y, z]), [F], mat, where, np.column_stack([x, y]), None if tint is None else tint(x, y))
