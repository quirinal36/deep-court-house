"""Bedding for the upper floor: filled covers, pillows, sheets and towels that were really dropped.

Every piece is a small cloth simulation in a scene of its own. The result is kept in made/cloth/,
so a build only simulates again when a shape or a number below has changed.
"""
import hashlib
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import lib as L
from . import mats as M

STORE = L.STUDIO / 'made' / 'cloth'
VERSION = 3


def creased(name, depth=0.004, scale=5.0, stretch=1.7):
    """Adds the small creases of washed cloth to a finish: soft ridges of `depth` metres, finer than the
    simulated folds, running mostly one way. Laid over the weave that the scan brings."""
    m = M.mat(name)
    tree = m.node_tree
    if 'creases' in tree.nodes:
        return m
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    new, join = tree.nodes.new, tree.links.new
    uv = new('ShaderNodeUVMap')
    uv.uv_map = 'uv'
    place = new('ShaderNodeMapping')
    place.inputs['Scale'].default_value = (1, stretch, 1)
    place.inputs['Rotation'].default_value = (0, 0, 0.5)
    join(uv.outputs['UV'], place.inputs['Vector'])
    total = None
    for k, (s, share) in enumerate(((scale, 1.0), (scale * 2.7, 0.35))):
        n = new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Distortion'].default_value = s, 1.5, 0.9
        join(place.outputs['Vector'], n.inputs['Vector'])
        # the crest of the noise's middle line is a crease: 1 - |2 n - 1| * 4, kept above 0 and rounded
        ridge = new('ShaderNodeMapRange')
        ridge.interpolation_type = 'SMOOTHERSTEP'
        far = new('ShaderNodeMath')
        far.operation = 'ABSOLUTE'
        off = new('ShaderNodeMath')
        off.operation = 'SUBTRACT'
        off.inputs[1].default_value = 0.5
        join(n.outputs['Fac'], off.inputs[0])
        join(off.outputs[0], far.inputs[0])
        ridge.inputs['From Min'].default_value, ridge.inputs['From Max'].default_value = 0.0, 0.14
        ridge.inputs['To Min'].default_value, ridge.inputs['To Max'].default_value = share, 0.0
        join(far.outputs[0], ridge.inputs['Value'])
        if total is None:
            total = ridge.outputs['Result']
        else:
            add = new('ShaderNodeMath')
            join(total, add.inputs[0])
            join(ridge.outputs['Result'], add.inputs[1])
            total = add.outputs[0]
    bump = new('ShaderNodeBump')
    bump.name = 'creases'
    bump.inputs['Distance'].default_value = depth
    bump.inputs['Strength'].default_value = 1.0
    join(total, bump.inputs['Height'])
    if shader.inputs['Normal'].links:
        join(shader.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    join(bump.outputs['Normal'], shader.inputs['Normal'])
    return m


def _sheet(nu, nv, seam=None, layers=2):
    """Topology of a cover: two layers that share their vertices at the rim and on the seams.
    Returns (index arrays per layer, faces, vertex table [(i, j, side)])."""
    table, index = [], []
    for side in range(layers):
        idx = np.zeros((nu + 1, nv + 1), dtype=int)
        for i in range(nu + 1):
            for j in range(nv + 1):
                rim = i in (0, nu) or j in (0, nv)
                if side and (rim or (seam and seam(i, j))):
                    idx[i, j] = index[0][i, j]
                    table[idx[i, j]] = (i, j, 0)
                else:
                    idx[i, j] = len(table)
                    table.append((i, j, 1 if layers == 2 and not rim else 0))
                    if side:
                        table[-1] = (i, j, -1)
        index.append(idx)
    faces = []
    for side, idx in enumerate(index):
        for i in range(nu):
            for j in range(nv):
                # Split along a seam where one crosses, so that the stitches lie in a clean valley.
                a, b, c, d = (int(k) for k in (idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]))
                one = seam and seam(i, j) and seam(i + 1, j + 1)
                two = seam and seam(i + 1, j) and seam(i, j + 1)
                pair = ((a, b, c), (a, c, d)) if one or (not two and (i + j) % 2) else ((a, b, d), (b, c, d))
                faces += [list(t) if side == 0 else list(t[::-1]) for t in pair]
    return index, faces, table


def simulate(key, co, faces, solids, frames=60, pin=None, **p):
    """Drops a mesh on some solids: [(verts, faces)], and returns where its vertices come to rest."""
    tag = hashlib.md5(repr((VERSION, key, np.round(co, 4).tobytes(), len(faces), frames, sorted(p.items()),
                            [np.round(np.array(v), 4).tobytes() for v, _ in solids])).encode()).hexdigest()[:12]
    path = STORE / ('%s-%s.npy' % (key, tag))
    if path.exists():
        return np.load(path)
    scene = bpy.data.scenes.new('cloth')
    made = []

    def put(name, verts, fs):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], fs)
        o = bpy.data.objects.new(name, me)
        scene.collection.objects.link(o)
        made.append(o)
        return o

    for n, (v, f) in enumerate(solids):
        o = put('solid%d' % n, v, f)
        o.modifiers.new('c', 'COLLISION')
        o.collision.thickness_outer = p.get('gap', 0.006)
        o.collision.cloth_friction = p.get('friction', 18)
    o = put('cloth', co, faces)
    if pin is not None:
        g = o.vertex_groups.new(name='pin')
        g.add([int(i) for i in pin], 1.0, 'REPLACE')
    m = o.modifiers.new('cloth', 'CLOTH')
    s, c = m.settings, m.collision_settings
    s.quality = p.get('quality', 8)
    s.mass = p.get('mass', 0.15)
    s.tension_stiffness = p.get('tension', 18)
    s.compression_stiffness = p.get('compression', p.get('tension', 18))
    s.shear_stiffness = p.get('shear', 6)
    s.bending_stiffness = p.get('bend', 0.25)
    s.tension_damping = s.compression_damping = 8
    s.shear_damping, s.bending_damping = 6, 0.6
    s.air_damping = p.get('air', 2.0)
    s.shrink_min = p.get('shrink', 0.0)
    if p.get('pressure'):
        s.use_pressure = True
        s.uniform_pressure_force = p['pressure']
    if pin is not None:
        s.vertex_group_mass = 'pin'
    c.collision_quality = 4
    c.distance_min = p.get('gap', 0.006)
    c.use_self_collision = p.get('own', True)
    c.self_distance_min = p.get('thick', 0.006)
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    scene.frame_start, scene.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    dg = scene.view_layers[0].depsgraph
    me = o.evaluated_get(dg).data
    out = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', out)
    out = out.reshape(-1, 3)
    for q in made:
        d = q.data
        bpy.data.objects.remove(q)
        bpy.data.meshes.remove(d)
    bpy.data.scenes.remove(scene)
    STORE.mkdir(parents=True, exist_ok=True)
    np.save(path, out.astype(np.float32))
    print('cloth %s simulated' % key, flush=True)
    return out


def block(lo, hi, r=0.03, n=4):
    """A solid with rounded edges to drop cloth on: (verts, faces)."""
    bm = bmesh.new()
    L.add_box(bm, lo, hi, r, 0, n)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    out = [tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return out


def _waves(seed, u, v, n=7, scale=1.0):
    """Smooth random relief, zero mean, about +-1."""
    rnd = random.Random(seed)
    out = 0
    for _ in range(n):
        a, f = rnd.uniform(0, 6.28), rnd.uniform(2, 9) * scale
        out += math.sin((math.cos(a) * u + math.sin(a) * v) * f + rnd.uniform(0, 6.28))
    return out / math.sqrt(n)


def soften(co, faces, rounds=1, k=0.5):
    """Evens out the jolts between neighbouring points that a coarse simulation leaves."""
    e = np.array([(f[i], f[i - 1]) for f in faces for i in range(len(f))])
    e = np.vstack([e, e[:, ::-1]])
    count = np.bincount(e[:, 0], minlength=len(co))[:, None].clip(1)
    for _ in range(rounds):
        mean = np.zeros_like(co, dtype=float)
        np.add.at(mean, e[:, 0], co[e[:, 1]])
        co = co * (1 - k) + mean / count * k
    return co


def finish(name, co, faces, uv, mats, where, matrix=None, index=None, smooth=True):
    """Simulated vertices as an object. uv: one pair per vertex; index: a finish number per face."""
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in co]
    layer = bm.loops.layers.uv.new('uv')
    for n, f in enumerate(faces):
        if len(set(f)) < 3:
            continue
        try:
            q = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        q.smooth = smooth
        q.material_index = index[n] if index else 0
        for l, i in zip(q.loops, f):
            l[layer].uv = uv[i]
    if matrix is not None:
        bm.transform(matrix)
    return L.from_bmesh(name, bm, mats, where, uv=False)


def cover(name, size, place, solids, mats, where, step=0.024, seam=None, puff=0.012, fold=0.0, matrix=None,
          corner=0.0, crumple=0.015, slack=1.0, rumple=0.0, seed=1, uv_turn=False, key=None, **p):
    """A filled cover (duvet, quilt) let fall on a bed.

    size: (width u, length v). place: centre (x, y) of the part that lies flat and the height z it
    falls from; u runs along x, v along y, the fold is at the far end of v.
    seam(i, j): grid points where top and bottom are stitched together.
    fold: metres of the far end turned back over the top, the lining showing.
    corner: radius of the rounded corners at the near end.
    rumple: metres by which hands have shifted the cloth about before it settles; leaves loose folds.
    slack: below 1 the cover is pushed together across u before it falls, which is what makes folds.
    mats: (top, lining). key: name of the stored shape, to use one shape twice."""
    w, l = size
    nu, nv = round(w / step), round(l / step)
    _, faces, table = _sheet(nu, nv, seam)
    x0, y0, z0 = place
    r = 0.045
    flat = l - fold
    co, uv = [], []
    for i, j, side in table:
        u, v = (i / nu - 0.5) * w, j / nv * l
        if corner:  # the two corners at the foot are cut round, or they would trail on the floor
            a, b = abs(u) - (w / 2 - corner), corner - v
            if a > 0 and b > 0:
                k = max(a, b) / math.hypot(a, b)
                u, v = math.copysign(w / 2 - corner + a * k, u), corner - b * k
        h = crumple * _waves(seed, u, v) + side * puff
        x = x0 + u * slack + rumple * _waves(seed + 11, u, v, 5, 0.9)
        s = v - flat
        if s <= 0 or not fold:
            y, z = v, h
        elif s < math.pi * r:
            a = s / r
            y, z = flat + (r + h * 0.4) * math.sin(a), r * (1 - math.cos(a)) + h * math.cos(a)
        else:
            y, z = flat - (s - math.pi * r), 2 * r - h
        y += rumple * _waves(seed + 23, u, v, 5, 0.9)
        co.append((x, y0 - flat / 2 + y, z0 + z))
        uv.append((v, u) if uv_turn else (u, v))
    co = np.array(co)
    out = simulate(key or name, co, faces, solids, **p)
    half = len(faces) // 2
    out = soften(out, faces, 2)
    # Each layer gets its own copy of the stitched points: shared ones would mix the shading of both.
    stitched = {}
    if seam:
        out, uv = list(out), list(uv)
        rim = lambda n: table[n][0] in (0, nu) or table[n][1] in (0, nv)
        for f in faces[half:]:
            for k, n in enumerate(f):
                if n not in stitched and not rim(n) and seam(*table[n][:2]):
                    stitched[n] = len(out)
                    out.append(out[n] - np.array((0, 0, 0.002)))
                    uv.append(uv[n])
                f[k] = stitched.get(n, n)
    return finish(name, out, faces, uv, mats, where, matrix, [0] * half + [1 % len(mats)] * half)


def _finer(g, f):
    """A grid of points (nu, nv, c) with f steps for every one, on smooth curves through the old points."""
    for axis in (0, 1):
        g = np.moveaxis(g, axis, 0)
        n = len(g)
        a = np.concatenate([2 * g[:1] - g[1:2], g, 2 * g[-1:] - g[-2:-1]])
        t = np.arange((n - 1) * f + 1) / f
        i = np.minimum(t.astype(int), n - 2)
        t = (t - i).reshape(-1, *[1] * (g.ndim - 1))
        p0, p1, p2, p3 = (a[i + k] for k in range(4))
        g = p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)))
        g = np.moveaxis(g, 0, axis)
    return g


def puffs(u, v, size):
    """Height 0-1 of the quilting drawn by upper_art.quilt at (u, v) metres; size: of its tile."""
    h = np.load(L.STUDIO / 'made' / 'upper_quilt' / 'height.npy')
    n = len(h)
    x, y = (u / size % 1) * n - 0.5, (v / size % 1) * n - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x - i, y - j
    at = lambda p, q: h[(j + q) % n, (i + p) % n]
    return (at(0, 0) * (1 - a) + at(1, 0) * a) * (1 - b) + (at(0, 1) * (1 - a) + at(1, 1) * a) * b


def duvet(name, size, place, solids, mats, where, step=0.028, fine=2, thick=0.016, quilted=None, fold=0.0, matrix=None, corner=0.05,
          crumple=0.015, slack=1.0, rumple=0.0, gather=(), wrinkle=0.0, seed=1, over=None, under=None, lift=0.0, key=None, **p):
    """A filled cover let fall on a bed as one soft sheet and given its body afterwards, so that it folds
    like cloth and is still as thick as a duvet. Arguments as for `cover`, and:
    thick: half the thickness of the filling; the hem is rounded to nothing over three times that.
    quilted: (height of the puffs, size of their tile in metres), the tile as in the finish.
    gather: [(u, v, along u, along v, metres)]: places pushed together before it falls, which leave folds there.
    wrinkle: metres of the long shallow wrinkles that washed linen keeps.
    lift: room made under the part that is folded back, which fell as thin as the sheet.
    over, under: keep only so many metres of the upper or lower layer along the hem, where the rest lies
    hidden. The lower layer is always whole where it is folded back into sight."""
    w, l = size
    nu, nv = round(w / step), round(l / step)
    _, faces, table = _sheet(nu, nv, layers=1)
    x0, y0, z0 = place
    r, flat = 0.05, l - fold
    co, uv = [], []
    for i, j, _ in table:
        u, v = (i / nu - 0.5) * w, j / nv * l
        a, b = abs(u) - (w / 2 - corner), corner - min(v, l - v)
        if a > 0 and b > 0:  # rounded corners
            k = max(a, b) / math.hypot(a, b)
            u = math.copysign(w / 2 - corner + a * k, u)
            v = corner - b * k if v < l / 2 else l - corner + b * k
        uv.append((u, v))
        h = crumple * _waves(seed, u, v)
        x = u * slack + rumple * _waves(seed + 11, u, v, 5, 0.9)
        y = v
        for gu, gv, lu, lv, m in gather:
            k = math.exp(-(((u - gu) / lu) ** 2) - ((v - gv) / lv) ** 2)
            x += m * k * math.sin(u * 38 + 5 * v)
            h += 0.8 * m * k * math.cos(u * 38 + 5 * v)
        s = y - flat
        if s <= 0 or not fold:
            z = h
        elif s < math.pi * r:
            a = s / r
            y, z = flat + (r + h * 0.4) * math.sin(a), r * (1 - math.cos(a)) + h * math.cos(a)
        else:
            y, z = flat - (s - math.pi * r), 2 * r - h
        co.append((x0 + x, y0 - flat / 2 + y + rumple * _waves(seed + 23, u, v, 5, 0.9), z0 + z))
    co = np.array(co)
    q = dict(gap=0.010, thick=0.007, own=True)
    q.update(p)
    out = soften(simulate(key or name, co, faces, solids, **q), faces, 1)
    G = _finer(out.reshape(nu + 1, nv + 1, 3), fine)
    UV = _finer(np.array(uv).reshape(nu + 1, nv + 1, 2), fine)
    U, V = UV[..., 0], UV[..., 1]
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    a, b = G.shape[:2]
    ii, jj = np.meshgrid(np.arange(a), np.arange(b), indexing='ij')
    rim = np.minimum(np.minimum(ii, a - 1 - ii) * (w / (a - 1)), np.minimum(jj, b - 1 - jj) * (l / (b - 1)))
    body = np.sqrt(1 - (1 - (rim / (3 * thick)).clip(0, 1)) ** 2)
    t = thick * body
    if quilted:
        t = t + quilted[0] * (puffs(U, V, quilted[1]) - 0.35) * body
    ridge = 0
    if wrinkle:  # crests of a noise drawn out along one way, strongest in patches
        rnd = np.random.default_rng(seed + 5)
        wave = lambda f, lean: sum(np.sin((U * math.cos(c) + V * math.sin(c)) * k + e) for c, k, e in
                                   zip(rnd.normal(lean, 0.35, 6), rnd.uniform(0.6, 1.5, 6) * f, rnd.uniform(0, 6.28, 6))) / 2.4
        for lean, f, m in ((0.2, 26, 1.0), (1.2, 19, 0.8), (-0.7, 48, 0.45)):
            ridge = ridge + m * np.exp(-((wave(f, lean) / 0.35) ** 2)) * (0.5 + 0.5 * np.sin(wave(5, lean + 1) * 1.6)) ** 2
        ridge = wrinkle * ridge * body
    if fold:
        k = ((V - flat) / (math.pi * r)).clip(0, 1)
        G = G - n * (lift * k * k * (3 - 2 * k))[..., None]
    top, low = G + n * (t + ridge)[..., None], G - n * (t - 0.6 * ridge)[..., None]
    edge = (ii == 0) | (jj == 0) | (ii == a - 1) | (jj == b - 1)
    first = np.arange(a * b).reshape(a, b)
    second = np.where(edge, first, first + a * b)
    vs = np.concatenate([top.reshape(-1, 3), low.reshape(-1, 3)])
    uvs = np.concatenate([UV.reshape(-1, 2)] * 2)
    quads, index = [], []
    for side, g in enumerate((first, second)):
        q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1)
        if side:
            q = q[..., ::-1]
        keep = under if side else over
        if keep is not None:
            q = q[(rim[:-1, :-1] < keep) | ((V[:-1, :-1] > flat - 0.05) & bool(side))]
        q = q.reshape(-1, 4)
        quads += q.tolist()
        index += [side % len(mats)] * len(q)
    o = finish(name, vs, quads, uvs, mats, where, matrix, index)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return o


def pillow(key, size, step=0.026, seed=1, pressure=20.0, **p):
    """A filled pillow lying at the origin: (coordinates, faces, uv)."""
    w, l = size
    nu, nv = round(w / step), round(l / step)
    _, faces, table = _sheet(nu, nv)
    co = []
    for i, j, side in table:  # sides a little bowed, corners drawn in, as a filled case is
        a, b = 2 * i / nu - 1, 2 * j / nv - 1
        co.append((a * math.sqrt(1 - 0.16 * b * b) * w / 2, b * math.sqrt(1 - 0.16 * a * a) * l / 2,
                   0.05 + side * 0.012 + 0.004 * _waves(seed, i * step, j * step, scale=2.5)))
    co = np.array(co)
    floor = block((-1, -1, -0.1), (1, 1, 0.0), 0.005, 1)
    q = dict(frames=45, pressure=pressure, bend=0.10, tension=14, mass=0.3, own=False, shrink=0.0)
    q.update(p)
    out = simulate(key, co, faces, [floor], **q)
    return out, faces, [(i * step, j * step) for i, j, _ in table]


def put_pillow(name, shape, matrix, mat, where, slump=0.0):
    """slump: how far (m) a pillow leaning on its lower edge has sunk and bent in the middle."""
    co, faces, uv = shape
    if slump:
        co = np.array(co, dtype=float)
        t = co[:, 1] / np.abs(co[:, 1]).max()
        mid = (co[:, 2].max() + co[:, 2].min()) / 2
        co[:, 2] = mid + (co[:, 2] - mid) * (1 - 0.22 * t) + slump * (t * t - 0.5) * 0.35
    return finish(name, co, faces, uv, [mat], where, matrix)


def hung(name, width, drops, at, axis, z, mat, where, seed=0, thick=0.004, folds=2.5, depth=0.010, radius=0.012):
    """A towel over a rail that runs along `axis` through `at` (x, y) at height z: two hanging sides
    of different length with soft folds. drops: lengths in front (+) and behind (-)."""
    rnd = random.Random(seed)
    n, m = 20, 30
    total = drops[0] + drops[1] + math.pi * radius
    ph = rnd.uniform(0, 6)
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new('uv')
    grids = []
    for off in (0.0, thick):
        g = []
        for i in range(n + 1):
            col = []
            for j in range(m + 1):
                s = j / m * total
                u = (i / n - 0.5) * width
                r = radius + off
                if s < drops[0]:
                    d, h, drop = r, -(drops[0] - s), (drops[0] - s)
                elif s < drops[0] + math.pi * radius:
                    a = (s - drops[0]) / radius
                    d, h, drop = r * math.cos(a), r * math.sin(a), 0
                else:
                    drop = s - drops[0] - math.pi * radius
                    d, h = -r, -drop
                side = 1 if d > 0 else -1
                k = min(1, drop / 0.12)
                wave = math.sin(u / width * 6.28 * folds + ph + side * 0.7 + 1.2 * drop) * 0.6 + math.sin(u * 31 + ph * 2 + drop * 5) * 0.25
                d += side * depth * (0.9 + wave) * k
                h += 0.006 * math.sin(u * 14 + ph) * k
                x = u * (1 - 0.05 * k + 0.02 * math.sin(drop * 9 + ph) * k)
                P = (at[0] + x, at[1] + d, z + h) if axis == 'x' else (at[0] + d, at[1] + x, z + h)
                col.append((bm.verts.new(P), (u, s)))
            g.append(col)
        grids.append(g)

    def quad(vs):
        f = bm.faces.new([v for v, _ in vs])
        f.smooth = True
        for l, (_, t) in zip(f.loops, vs):
            l[layer].uv = t
        return f

    a, b = grids
    flat = []  # the woven borders near both hems, where there are no loops
    for i in range(n):
        for j in range(m):
            made = quad([b[i][j], b[i + 1][j], b[i + 1][j + 1], b[i][j + 1]])
            if j in (2, m - 3):
                flat.append(made)
            quad([a[i][j + 1], a[i + 1][j + 1], a[i + 1][j], a[i][j]])
    for i in range(n):
        quad([a[i][0], a[i + 1][0], b[i + 1][0], b[i][0]])
        quad([b[i][m], b[i + 1][m], a[i + 1][m], a[i][m]])
    for j in range(m):
        quad([a[0][j + 1], a[0][j], b[0][j], b[0][j + 1]])
        quad([b[n][j + 1], b[n][j], a[n][j], a[n][j + 1]])
    L.tint(bm, flat, (0.80, 0.79, 0.77))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.from_bmesh(name, bm, mat, where, uv=False)
