"""Loose triangles and what export.py does to them: cutting, thinning, lightmap charts, packing."""
import math

import bpy
import numpy as np

FIELDS = ('P', 'N', 'U', 'C')  # position, normal, finish uv in metres, tint: all (n, 3, k)


class Soup(dict):
    """Triangles with FIELDS and any number of per-triangle columns."""

    @property
    def n(self):
        return len(self['P'])

    def pick(self, which):
        return Soup((k, v[which]) for k, v in self.items())

    @staticmethod
    def join(parts):
        parts = [p for p in parts if p.n]
        return Soup((k, np.concatenate([p[k] for p in parts])) for k in parts[0]) if parts else None


# ================================================================ reading meshes
class Shape:
    """One mesh as loose triangles in its own space."""

    def __init__(self, me, mat_ids, name=''):
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        self.name, self.n = name, n
        loops, verts = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32)
        me.loop_triangles.foreach_get('loops', loops)
        me.loop_triangles.foreach_get('vertices', verts)
        mi = np.empty(n, np.int32)
        me.loop_triangles.foreach_get('material_index', mi)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        nor = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', nor)
        self.P = co[verts].reshape(n, 3, 3)
        self.N = whole(nor.reshape(-1, 3)[loops].reshape(n, 3, 3), self.P)
        layer = me.uv_layers.get('uv') or me.uv_layers.active
        if layer and len(layer.data):
            uv = np.empty(len(me.loops) * 2, np.float32)
            layer.data.foreach_get('uv', uv)
            self.U = uv.reshape(-1, 2)[loops].reshape(n, 3, 2)
        else:
            self.U = np.zeros((n, 3, 2), np.float32)
        tint = me.color_attributes.get('tint')
        self.C = np.ones((n, 3, 3), np.float32)
        if tint and len(tint.data):
            c = np.empty(len(tint.data) * 4, np.float32)
            tint.data.foreach_get('color', c)
            self.C = c.reshape(-1, 4)[loops if tint.domain == 'CORNER' else verts].reshape(n, 3, 4)[:, :, :3].copy()
        self.M = np.asarray(mat_ids, np.int32)[np.clip(mi, 0, len(mat_ids) - 1)]
        self.island = components(len(co), verts.reshape(n, 3)) if n else np.zeros(0, int)
        self.size = float(np.linalg.norm(co.max(0) - co.min(0))) if len(co) else 0.0
        self.outwards()

    def outwards(self):
        """Turns closed pieces that were modelled inside out. Blender shows both sides of a face alike;
        the baked light and the viewer need the true one."""
        self.sheet = np.zeros(self.n, bool)
        if not self.n:
            return
        count = int(self.island.max()) + 1
        add = lambda v: np.bincount(self.island, v, count)
        P = self.P.astype(np.float64)
        mid = np.stack([add(P[:, :, k].mean(1)) for k in range(3)], 1) / np.maximum(add(np.ones(self.n)), 1)[:, None]
        P -= mid[self.island][:, None]
        c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        volume = add((P[:, 0] * c).sum(1))
        open_ = np.sqrt(sum(add(c[:, k]) ** 2 for k in range(3))) > 1e-3 * add(np.linalg.norm(c, axis=1))
        wrong = ((volume < 0) & ~open_)[self.island]
        self.sheet = open_[self.island]  # a single layer, as curtains are: its normals may point to either side
        if wrong.any():
            for k in FIELDS:
                getattr(self, k)[wrong] = getattr(self, k)[wrong][:, ::-1]
            self.N[wrong] *= -1

    def copy(self):
        out = Shape.__new__(Shape)
        out.__dict__.update(self.__dict__)
        return out


def whole(N, P):
    """Corner normals of length one. Where two folds cancel each other out, or a simplified mesh has none, the
    triangle's own is taken: a normal of no length would come out as a glaring pixel."""
    size = np.linalg.norm(N, axis=2, keepdims=True)
    bad = ~(size > 0.05)
    if bad.any():
        own = measure(P)[2]
        own = np.where(np.linalg.norm(own, axis=1, keepdims=True) > 0.5, own, np.array([0, 0, 1.0]))
        N = np.where(bad, own[:, None], N)
        size = np.where(bad, 1, size)
    return (N / size).astype(np.float32)


# Grown leaves (plants.blade: 11 corners, 12 triangles) and blades of grass (plants.tussock: 10 and 8) as the
# viewer draws them: every leaf in its own size and place, with a third of the triangles.
BLADES = {(11, 8): ([0, 4, 6, 7, 9, 10], [(0, 2, 1), (1, 2, 4), (1, 4, 3), (3, 4, 5)], (0, 2, 1)),
          (10, 4): ([0, 1, 4, 5, 8], [(0, 1, 3), (0, 3, 2), (2, 3, 4)], (0, 1, 3))}


def blades(me, shape):
    """The lighter shape of a mesh made of such leaves only, or the shape as it is."""
    nv, nf = len(me.vertices), len(me.polygons)
    for (v, f), (some, tris, foot) in BLADES.items():
        if nv % v or nf * v != nv * f or nv < v * 8:
            continue
        n = nv // v
        first = np.array([i for i in me.polygons[0].vertices]), np.array([i for i in me.polygons[min(nf - 1, 1)].vertices])
        if first[0][:3].tolist() != list(foot) or first[0].max() >= v or len(me.polygons[nf - 1].vertices) != 4:
            continue
        loops = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', loops)
        co, nor = np.empty(nv * 3, np.float32), np.empty(len(loops) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        me.corner_normals.foreach_get('vector', nor)
        col = np.ones((nv, 3), np.float32)
        tint = me.color_attributes.get('tint')
        if tint and tint.domain == 'CORNER':
            c = np.empty(len(loops) * 4, np.float32)
            tint.data.foreach_get('color', c)
            col[loops] = c.reshape(-1, 4)[:, :3]
        N = np.zeros((nv, 3), np.float32)
        N[loops] = nor.reshape(-1, 3)
        at = (np.array(some)[np.array(tris)][None] + (np.arange(n) * v)[:, None, None]).reshape(-1, 3)
        out = shape.copy()
        co = co.reshape(-1, 3)
        out.n, out.P = len(at), co[at]
        out.N, out.U, out.C = whole(N[at], out.P), np.zeros((len(at), 3, 2), np.float32), col[at]
        out.M = np.full(len(at), shape.M[0], np.int32)
        out.island, out.sheet = np.repeat(np.arange(n), len(tris)), np.ones(len(at), bool)
        return out
    return shape


def components(nv, tri):
    """A label per triangle: which connected piece it belongs to."""
    label = np.arange(nv)
    a = np.concatenate([tri[:, 0], tri[:, 1]])
    b = np.concatenate([tri[:, 1], tri[:, 2]])
    while True:
        la, lb = label[a], label[b]
        if (la == lb).all():
            break
        m = np.minimum(la, lb)
        np.minimum.at(label, la, m)
        np.minimum.at(label, lb, m)
        while True:
            up = label[label]
            if (up == label).all():
                break
            label = up
    return np.unique(label[tri[:, 0]], return_inverse=True)[1].ravel()


def place(shape, m, tri=None):
    """A shape's triangles in the house."""
    pick = slice(None) if tri is None else tri
    r = m[:3, :3]
    P = shape.P[pick] @ r.T + m[:3, 3]
    N = shape.N[pick] @ np.linalg.inv(r)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    out = Soup(P=P.astype(np.float32), N=N.astype(np.float32), U=shape.U[pick], C=shape.C[pick], M=shape.M[pick])
    if np.linalg.det(r) < 0:
        for k in FIELDS:
            out[k] = out[k][:, ::-1]
    return out


def measure(P):
    """Area, longest edge and geometric normal of triangles."""
    e = P[:, [1, 2, 0]] - P
    c = np.cross(e[:, 0], -e[:, 2])
    a = np.linalg.norm(c, axis=1)
    return a / 2, np.sqrt((e ** 2).sum(2)).max(1), c / np.maximum(a[:, None], 1e-12)


# ================================================================ cutting
def cut(s, axis, at):
    """Cuts every triangle that crosses the plane x[axis] = at, or x . axis = at where axis is a direction."""
    d = (s['P'][:, :, axis] if isinstance(axis, int) else s['P'] @ np.asarray(axis, np.float32)) - at
    eps = 2e-4
    crossing = (d.min(1) < -eps) & (d.max(1) > eps)
    if not crossing.any():
        return s
    c, d = s.pick(crossing), d[crossing]
    side = np.where(d > eps, 1, np.where(d < -eps, -1, 0))
    # Turn each triangle so that corner 0 is the one alone on its side, or on the plane.
    on = (side == 0).any(1)
    total = side.sum(1)
    alone = np.zeros(len(d), int)
    for k in range(3):
        alone[np.where(on, side[:, k] == 0, side[:, k] == -np.sign(total))] = k
    row, roll = np.arange(len(d))[:, None], (alone[:, None] + np.arange(3)) % 3
    for k in FIELDS:
        c[k] = c[k][row, roll]
    d = np.take_along_axis(d, roll, 1)

    def mid(i, j):
        # The neighbour cuts the same edge from its other end, and must find the very same point.
        away = np.sign(c['P'][:, j] - c['P'][:, i])
        turn = (away @ [9, 3, 1]) < 0
        a, b = np.where(turn, j, i), np.where(turn, i, j)
        t = (d[row[:, 0], a] / (d[row[:, 0], a] - d[row[:, 0], b] + 1e-30))[:, None]
        return {k: c[k][row[:, 0], a] * (1 - t) + c[k][row[:, 0], b] * t for k in FIELDS}

    def tri(*corners):
        out = Soup((k, np.stack([c[k][:, q] if isinstance(q, int) else q[k] for q in corners], 1).astype(np.float32)) for k in FIELDS)
        out.update((k, v) for k, v in c.items() if k not in FIELDS)
        return out

    with np.errstate(all='ignore'):
        m12, m01, m02 = mid(1, 2), mid(0, 1), mid(0, 2)
    parts = [s.pick(~crossing)]
    parts += [t.pick(on) for t in (tri(0, 1, m12), tri(0, m12, 2))]
    parts += [t.pick(~on) for t in (tri(0, m01, m02), tri(m01, 1, 2), tri(m01, 2, m02))]
    return Soup.join(parts)


def split_long(s):
    """Halves edges longer than the column 'reach' allows. Midpoints stay on the straight edge, so no crack can show."""
    for _ in range(12):
        e = np.linalg.norm(s['P'][:, [1, 2, 0]] - s['P'], axis=2)
        which = (e > s['reach'][:, None]).any(1)
        if not which.any():
            return s
        c = s.pick(which)
        k = e[which].argmax(1)
        row, roll = np.arange(len(k))[:, None], (k[:, None] + np.arange(3)) % 3
        a, b = Soup(c), Soup(c)
        for f in FIELDS:
            v = c[f][row, roll]
            m = (v[:, 0] + v[:, 1]) / 2
            a[f] = np.stack([v[:, 0], m, v[:, 2]], 1)
            b[f] = np.stack([m, v[:, 1], v[:, 2]], 1)
        s = Soup.join([s.pick(~which), a, b])
    return s


STEP = 0.00025  # the viewer keeps positions to a quarter of a millimetre


def mend(s, log=print):
    """Puts all corners on the viewer's own fine grid, and a corner wherever another one touches the middle of
    an edge. Without that a neighbour's corner comes to lie a hair beside the edge, and light shows through."""
    Q = np.round(s['P'].astype(np.float64) / STEP).astype(np.int64)
    added = 0
    for _ in range(14):
        n = len(Q)
        spots, vid = np.unique(Q.reshape(-1, 3), axis=0, return_inverse=True)
        vid = vid.reshape(n, 3)
        a, b = vid.ravel(), vid[:, [1, 2, 0]].ravel()
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        code = lo * len(spots) + hi
        _, inv, count = np.unique(code, return_inverse=True, return_counts=True)
        single = np.nonzero((count[inv.ravel()] == 1) & (lo != hi))[0]  # an edge no neighbour shares whole
        if not len(single):
            break
        A, B = spots[a[single]].astype(np.float64), spots[b[single]].astype(np.float64)
        long = np.linalg.norm(B - A, axis=1)
        keep = (long > 8) & (long < 4e5)
        single, A, B, long = single[keep], A[keep], B[keep], long[keep]
        corners = np.unique(np.concatenate([a[single], b[single]]))
        cell = 1000
        key = lambda c: (c[:, 0] + 2 ** 19) * 2 ** 40 + (c[:, 1] + 2 ** 19) * 2 ** 20 + c[:, 2] + 2 ** 19
        # Corners by cell, each in all cells it nearly touches; then the cells every edge runs through.
        ck, cv = [], []
        for d in np.ndindex(2, 2, 2):
            ck.append(key(np.floor((spots[corners] + np.array(d) * 4 - 2) / cell).astype(np.int64)))
            cv.append(corners)
        ck, cv = np.concatenate(ck), np.concatenate(cv)
        pair = np.unique(np.stack([ck, cv], 1), axis=0)
        ck, cv = pair.T
        k = np.ceil(long / 120).astype(int) + 1
        e = np.repeat(np.arange(len(single)), k)
        t = (np.arange(len(e)) - np.repeat(np.cumsum(k) - k, k)) / np.maximum(k[e] - 1, 1)
        run = np.unique(np.stack([e, key(np.floor((A[e] + (B[e] - A[e]) * t[:, None]) / cell).astype(np.int64))], 1), axis=0)
        first, last = np.searchsorted(ck, run[:, 1]), np.searchsorted(ck, run[:, 1], 'right')
        m = last - first
        e = np.repeat(run[:, 0], m)
        v = cv[np.repeat(first, m) + np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)]
        d = (B[e] - A[e]) / long[e][:, None]
        w = spots[v] - A[e]
        along = (w * d).sum(1)
        off = np.linalg.norm(w - along[:, None] * d, axis=1)
        hit = (off < 1.5) & (along > 2) & (along < long[e] - 2)
        e, v, t = e[hit], v[hit], along[hit] / long[e[hit]]
        if not len(e):
            break
        # One corner a round into each triangle, the one nearest the middle of its edge.
        tri = single[e] // 3
        order = np.lexsort((np.abs(t - 0.5), tri))
        one = order[np.unique(tri[order], return_index=True)[1]]
        tri, side, v, t = tri[one], (single[e[one]] % 3), v[one], t[one][:, None]
        row, roll = np.arange(len(tri))[:, None], (side[:, None] + np.arange(3)) % 3
        c = s.pick(tri)
        for f in FIELDS:
            c[f] = c[f][row, roll]
        q = Q[tri][row, roll]
        left, right = Soup(c), Soup(c)
        for f in FIELDS:
            mid = c[f][:, 0] * (1 - t) + c[f][:, 1] * t
            left[f] = np.stack([c[f][:, 0], mid, c[f][:, 2]], 1).astype(np.float32)
            right[f] = np.stack([mid, c[f][:, 1], c[f][:, 2]], 1).astype(np.float32)
        stay = np.ones(n, bool)
        stay[tri] = False
        s = Soup.join([s.pick(stay), left, right])
        Q = np.concatenate([Q[stay], np.stack([q[:, 0], spots[v], q[:, 2]], 1), np.stack([spots[v], q[:, 1], q[:, 2]], 1)])
        added += len(tri)
    flat = (Q[:, 0] == Q[:, 1]).all(1) | (Q[:, 1] == Q[:, 2]).all(1) | (Q[:, 0] == Q[:, 2]).all(1)
    s = Soup(s)
    s['P'] = (Q * STEP).astype(np.float32)
    log('%d corners put into edges that other pieces touch' % added)
    return s.pick(~flat)


def numbered(Q):
    """A number for every corner, the same where corners meet; n x 3."""
    k = Q.reshape(-1, 3) + 2 ** 20
    return np.unique(k[:, 0] * 2 ** 42 + k[:, 1] * 2 ** 21 + k[:, 2], return_inverse=True)[1].reshape(-1, 3)


def pinched(Q, most):
    """Corners joined by an edge shorter than `most` steps become one, for all pieces that meet there."""
    spots, vid = np.unique(Q.reshape(-1, 3), axis=0, return_inverse=True)
    vid = vid.reshape(-1, 3)
    a, b = vid.ravel(), vid[:, [1, 2, 0]].ravel()
    gap = np.linalg.norm((spots[a] - spots[b]).astype(np.float64), axis=1)
    short = (gap > 0) & (gap < most)
    a, b = a[short], b[short]
    root = np.arange(len(spots))
    for _ in range(200):
        low = np.minimum(root[a], root[b])
        new = root.copy()
        np.minimum.at(new, a, low)
        np.minimum.at(new, b, low)
        new = new[new]
        if (new == root).all():
            break
        root = new
    lo, hi = np.full((len(spots), 3), 2 ** 40), np.full((len(spots), 3), -2 ** 40)
    np.minimum.at(lo, root, spots)
    np.maximum.at(hi, root, spots)
    many = np.linalg.norm((hi - lo)[root].astype(np.float64), axis=1) > 1.5 * most  # a finely rounded edge, not a splinter
    root[many] = np.nonzero(many)[0]
    return spots[root][vid]


def capped(s, Q, label, most):
    """A triangle flatter than `most` steps, its corner c all but on the long edge a b, goes; the neighbour beyond
    that edge, whatever way it faces, gets the corner instead."""
    n = len(Q)
    vid = numbered(Q)
    a, b = vid.ravel(), vid[:, [1, 2, 0]].ravel()
    code = np.minimum(a, b) * (3 * n + 1) + np.maximum(a, b)
    order = np.argsort(code, kind='stable')
    c = code[order]
    first = np.nonzero(np.r_[True, c[1:] != c[:-1]])[0]
    two = first[np.diff(np.r_[first, len(c)]) == 2]
    e, f = np.r_[order[two], order[two + 1]], np.r_[order[two + 1], order[two]]
    ok = (e // 3 != f // 3) & (a[e] == b[f]) & (a[e] != b[e])
    e, f = e[ok], f[ok]
    i, j = e // 3, f // 3
    A, B, C, D = (Q[k, m].astype(np.float64) for k, m in ((i, e % 3), (i, (e + 1) % 3), (i, (e + 2) % 3), (j, (f + 2) % 3)))
    long = np.linalg.norm(B - A, axis=1)
    d = (B - A) / long[:, None]
    t = ((C - A) * d).sum(1)
    away = lambda p: np.linalg.norm(p - A - ((p - A) * d).sum(1)[:, None] * d, axis=1)
    off = away(C)
    good = np.nonzero((off < most) & (t > 1) & (t < long - 1) & (away(D) > 4 * off + 1))[0]
    good = good[np.argsort(off[good], kind='stable')]
    rank = np.full(n, len(good))
    np.minimum.at(rank, i[good], np.arange(len(good)))
    np.minimum.at(rank, j[good], np.arange(len(good)))
    good = good[(rank[i[good]] == np.arange(len(good))) & (rank[j[good]] == np.arange(len(good)))]
    if not len(good):
        return 0
    i, j, f, t, C = i[good], j[good], f[good], (t / long)[good], C[good].astype(np.int64)
    # The neighbour is b a d, the corner lies t of the way from a to b.
    jb, ja, jd = f % 3, (f + 1) % 3, (f + 2) % 3
    for k, v in [(None, Q)] + [(k, s[k]) for k in s if s[k].ndim == 3]:
        vb, va, vd = v[j, jb], v[j, ja], v[j, jd]
        mid = C if k is None else (va * (1 - t[:, None]) + vb * t[:, None]).astype(v.dtype)
        v[j], v[i] = np.stack([vb, mid, vd], 1), np.stack([mid, va, vd], 1)
    for k in s:
        if s[k].ndim < 3:
            s[k][i] = s[k][j]
    label[i] = label[j]
    s['P'][:] = Q * STEP
    return len(good)


def shapely(s, log=print):
    """Turns the edge between two triangles of one plane wherever that gives better shaped ones (Delaunay). Cutting
    and mending leave needles metres long and thinner than a hair; in a picture they come out as rows of stray dots,
    because hardly any pixel hits them and what is interpolated across them is all rounding."""
    s = Soup(s)
    fields = [k for k, v in s.items() if v.ndim == 3]
    flat = np.stack([np.unique(v if v.ndim == 1 else np.round(v, 4), axis=0, return_inverse=True)[1].ravel() for k, v in s.items() if v.ndim < 3], 1)
    label = np.unique(flat, axis=0, return_inverse=True)[1].ravel()
    Q = np.round(s['P'].astype(np.float64) / STEP).astype(np.int64)
    for most in (3.5, 2.5, 1.5):  # the shorter ones again: they may have lain in too long a chain
        Q = pinched(Q, most)
    stay = ~((Q[:, 0] == Q[:, 1]).all(1) | (Q[:, 1] == Q[:, 2]).all(1) | (Q[:, 0] == Q[:, 2]).all(1))
    s, Q, label = s.pick(stay), Q[stay], label[stay]
    s['P'] = (Q * STEP).astype(np.float32)
    log('%d splinters thinner than 1 mm closed' % (~stay).sum())
    turned, gone, n = 0, 0, s.n
    for _ in range(80):
        vid = numbered(Q)
        a, b = vid.ravel(), vid[:, [1, 2, 0]].ravel()
        code = np.minimum(a, b) * (3 * n + 1) + np.maximum(a, b)
        order = np.argsort(code, kind='stable')
        c = code[order]
        first = np.nonzero(np.r_[True, c[1:] != c[:-1]])[0]
        two = first[np.diff(np.r_[first, len(c)]) == 2]
        e, f = order[two], order[two + 1]
        i, j = e // 3, f // 3
        ok = (label[i] == label[j]) & (i != j) & (a[e] == b[f]) & (a[e] != b[e])
        e, f, i, j = e[ok], f[ok], i[ok], j[ok]
        # Triangle i is a b c, its neighbour j is b a d: instead a d c and d b c.
        ia, ib, ic, jb, ja, jd = e % 3, (e + 1) % 3, (e + 2) % 3, f % 3, (f + 1) % 3, (f + 2) % 3
        A, B, C, D = (Q[k, m].astype(np.float64) for k, m in ((i, ia), (i, ib), (i, ic), (j, jd)))
        angle = lambda p, q, r: np.arctan2(np.linalg.norm(np.cross(q - p, r - p), axis=1), ((q - p) * (r - p)).sum(1))
        gain = angle(C, A, B) + angle(D, A, B) - np.pi
        on = gain > 1e-3
        i, j, ia, ib, ic, ja, jb, jd, A, B, C, D, gain = (v[on] for v in (i, j, ia, ib, ic, ja, jb, jd, A, B, C, D, gain))
        ni, nj = np.cross(B - A, C - A), np.cross(A - B, D - B)
        big = np.where((np.linalg.norm(ni, axis=1) > np.linalg.norm(nj, axis=1))[:, None], ni, nj)
        big /= np.linalg.norm(big, axis=1, keepdims=True) + 1e-30
        side = lambda p, q, r: (np.cross(q - p, r - p) * big).sum(1)
        one, other = side(A, D, C), side(D, B, C)
        good = (one > 2) & (other > 2) & (np.abs(((C - A) * big).sum(1)) < 1.2) & (np.abs(((D - A) * big).sum(1)) < 1.2)
        t = one / np.maximum(one + other, 1e-30)  # where the two diagonals cross: there all must agree
        up, down = side(A, B, C), -side(A, B, D)
        u = up / np.maximum(up + down, 1e-30)
        t, u = t[:, None], u[:, None]
        for k in fields:
            v = s[k].astype(np.float64)
            va, vb, vc, vd = v[i, ia], v[i, ib], v[i, ic], v[j, jd]
            near = 2e-5 if k == 'L' else 1.5 * STEP if k == 'P' else 2e-3
            good &= (np.abs(va - v[j, ja]).max(1) < near) & (np.abs(vb - v[j, jb]).max(1) < near)
            good &= np.abs(va * (1 - t) + vb * t - vc * (1 - u) - vd * u).max(1) < near
            if k == 'N':
                good &= (np.maximum(np.maximum(np.abs(va - vb), np.abs(va - vc)), np.abs(va - vd)).max(1) < near)
        pick = np.nonzero(good)[0]
        if len(pick) < 20:
            m = capped(s, Q, label, 2.4)
            gone += m
            if not m:
                break
            continue
        pick = pick[np.argsort(-gain[pick], kind='stable')]
        rank = np.full(n, len(pick))
        np.minimum.at(rank, i[pick], np.arange(len(pick)))
        np.minimum.at(rank, j[pick], np.arange(len(pick)))
        pick = pick[(rank[i[pick]] == np.arange(len(pick))) & (rank[j[pick]] == np.arange(len(pick)))]
        i, j = i[pick], j[pick]
        for v in [Q] + [s[k] for k in fields]:
            va, vb, vc, vd = v[i, ia[pick]], v[i, ib[pick]], v[i, ic[pick]], v[j, jd[pick]]
            v[i], v[j] = np.stack([va, vd, vc], 1), np.stack([vd, vb, vc], 1)
        turned += len(pick)
    stay = np.linalg.norm(np.cross((Q[:, 1] - Q[:, 0]).astype(np.float64), Q[:, 2] - Q[:, 0]), axis=1) > 0.5
    s = s.pick(stay)  # what has become a mere line
    n = s.n
    area, longest, _ = measure(s['P'])
    log('%d edges turned, %d corners given to the neighbour; %d of %d triangles are still thinner than 1 mm' % (
        turned, gone, (area * 2 / np.maximum(longest, 1e-9) < 1e-3).sum(), n))
    return s


def overlaid(s, kinds):
    """Faces that lie in one plane with those of another piece and quite within them: which of the two one sees
    would change from pixel to pixel. The piece with less in that plane gives way, if the other one belongs to the
    same storey or a lower one (kinds), which stays as long. Upright faces only. What lies in front, be it by a hair
    as a print on its mount, stays."""
    area, _, fn = measure(s['P'])
    some = np.nonzero((np.abs(fn[:, 2]) < 0.3) & (area > 1e-4) & (s['door'] == 0))[0]
    mid = s['P'][some].mean(1)
    deep = (fn[some].astype(np.float64) * mid).sum(1)
    plane = np.round(np.column_stack([fn[some] * 100, deep / 0.0006])).astype(np.int64)
    group = np.unique(plane, axis=0, return_inverse=True)[1].ravel()
    order = np.argsort(group, kind='stable')
    gone = np.zeros(s.n, bool)
    inner = np.array([(1 / 3, 1 / 3), (0.04, 0.04), (0.92, 0.04), (0.04, 0.92), (0.48, 0.04), (0.04, 0.48), (0.48, 0.48)])
    for part in np.split(order, np.nonzero(np.diff(group[order]))[0] + 1):
        ids = some[part]
        who, out = s['object'][ids], deep[part]
        if len(ids) < 3 or (who == who[0]).all():
            continue
        names, inv = np.unique(who, return_inverse=True)
        total = np.bincount(inv, area[ids])
        n = fn[ids[0]]
        t = np.cross([0, 0, 1.0], n)
        t /= np.linalg.norm(t)
        F = np.stack([s['P'][ids] @ t, s['P'][ids] @ np.cross(n, t)], 2).astype(np.float64)
        lo, hi = F.min(1), F.max(1)
        for i in range(len(ids)):
            rank = total[inv] > total[inv[i]] + 1e-9
            rank |= (np.abs(total[inv] - total[inv[i]]) <= 1e-9) & (inv > inv[i])
            rank &= (kinds[ids] <= kinds[ids[i]]) & (out > out[i] - 1.2e-4)
            near = np.nonzero(rank & (lo < hi[i]).all(1) & (hi > lo[i]).all(1))[0]
            if not len(near):
                continue
            q = F[i, 0] + inner[:, :1] * (F[i, 1] - F[i, 0]) + inner[:, 1:] * (F[i, 2] - F[i, 0])
            T = F[near]
            e = T[:, [1, 2, 0]] - T
            w = q[None, None] - T[:, :, None]
            gone[ids[i]] = ((e[:, :, None, 0] * w[..., 1] - e[:, :, None, 1] * w[..., 0]) >= -1e-7).all(1).any(0).all()
    return gone


# ================================================================ lighter copies of heavy shapes
def lighten(shape, target, leafy):
    """Fewer triangles: leaves are thinned out and the rest enlarged; solids are simplified."""
    if shape.n <= target:
        return shape
    islands = int(shape.island.max()) + 1
    if leafy and islands > 30:
        out = shape.copy()
        keep = target / shape.n
        rnd = np.random.default_rng(4)
        count = np.bincount(shape.island)
        # Stems are the few largest pieces: they always stay.
        big = count >= max(np.percentile(count, 98), 60)
        tri = (big | (rnd.random(islands) < keep))[shape.island]
        ids = shape.island[tri]
        for k in (*FIELDS, 'M', 'sheet'):
            setattr(out, k, getattr(shape, k)[tri].copy())
        n = np.maximum(np.bincount(ids, minlength=islands), 1)
        mid = np.stack([np.bincount(ids, out.P[:, :, k].mean(1), islands) / n for k in range(3)], 1)
        grow = np.where(big, 1, min(1.7, math.sqrt(1 / keep)))[ids][:, None, None]
        out.P = (mid[ids][:, None] + (out.P - mid[ids][:, None]) * grow).astype(np.float32)
        out.island, out.n = ids, len(ids)
        if out.n <= target * 1.5:
            return out
        shape = out
    if islands > 30 and shape.n / islands < 80:
        # Twigs and the like: the smallest are left out. Simplifying them would only break them.
        out = shape.copy()
        low, high = np.full((islands, 3), 1e9), np.full((islands, 3), -1e9)
        np.minimum.at(low, shape.island, shape.P.min(1))
        np.maximum.at(high, shape.island, shape.P.max(1))
        order = np.argsort(-np.linalg.norm(high - low, axis=1), kind='stable')
        stays = np.zeros(islands, bool)
        stays[order[np.cumsum(np.bincount(shape.island)[order]) <= target]] = True
        tri = stays[shape.island]
        for k in (*FIELDS, 'M', 'sheet'):
            setattr(out, k, getattr(shape, k)[tri].copy())
        out.island, out.n = shape.island[tri], int(tri.sum())
        return out
    # Through Blender's own simplifier, welded again first.
    P = shape.P.reshape(-1, 3)
    key = np.round(P / max(shape.size, 1e-6) * 2e5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1, 3)
    good = (inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])
    inv = inv[good]
    me = bpy.data.meshes.new('light')
    me.vertices.add(len(first))
    me.vertices.foreach_set('co', P[first].astype(np.float32).ravel())
    me.loops.add(len(inv) * 3)
    me.loops.foreach_set('vertex_index', inv.astype(np.int32).ravel())
    me.polygons.add(len(inv))
    me.polygons.foreach_set('loop_start', np.arange(0, len(inv) * 3, 3, dtype=np.int32))
    local, used = np.unique(shape.M[good], return_inverse=True)
    for i in local:
        me.materials.append(bpy.data.materials.new('slot%d' % i))
    me.update(calc_edges=True)
    me.polygons.foreach_set('material_index', used.ravel().astype(np.int32))
    me.uv_layers.new(name='uv').data.foreach_set('uv', shape.U[good].astype(np.float32).ravel())
    me.shade_smooth()
    me.validate()
    ob = bpy.data.objects.new('light', me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('d', 'DECIMATE')
    mod.ratio = max(0.002, target / shape.n)
    mod.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = Shape(ev.to_mesh(), [int(i) for i in local], shape.name)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return out


# ================================================================ lightmap charts
def charts(P, fn, area, longest, dens, first):
    """Flat patches for the lightmap. Regions grow over bevels and gentle curves, then coplanar
    neighbours (floorboards) join, so that boards share one patch and no seam runs between them.
    Returns a patch number per triangle (from `first`) and [(t, b, u0, v0, width, height, density)]."""
    n = len(P)
    key = np.round(P.reshape(-1, 3) * 4000).astype(np.int64)
    vid = np.unique(key, axis=0, return_inverse=True)[1].reshape(n, 3)
    a, b = vid, vid[:, [1, 2, 0]]
    code = (np.minimum(a, b) * (vid.max() + 1) + np.maximum(a, b)).ravel()
    order = np.argsort(code, kind='stable')
    same = np.nonzero(code[order][1:] == code[order][:-1])[0]
    e0, e1 = order[same] // 3, order[same + 1] // 3
    e0, e1 = np.concatenate([e0, e1]), np.concatenate([e1, e0])
    o = np.argsort(e0, kind='stable')
    nb, start = e1[o].tolist(), np.searchsorted(e0[o], np.arange(n + 1)).tolist()
    thin = (2 * area / np.maximum(longest, 1e-9) < 0.02).tolist()
    region = [-1] * n
    fl, dl = fn.tolist(), dens.tolist()
    seeds = []
    for s in np.argsort(-area, kind='stable').tolist():
        if region[s] >= 0:
            continue
        r = len(seeds)
        seeds.append(s)
        region[s] = r
        nx, ny, nz = fl[s]
        stack = [s]
        while stack:
            t = stack.pop()
            for k in range(start[t], start[t + 1]):
                u = nb[k]
                if region[u] >= 0 or dl[u] != dl[s]:
                    continue
                f = fl[u]
                c = f[0] * nx + f[1] * ny + f[2] * nz
                if c > 0.5:
                    region[u] = r
                    stack.append(u)
                elif thin[u] and c > -0.2:  # slivers ride along with their broad neighbour
                    region[u] = r
    region, seeds = np.array(region), np.array(seeds)
    tri_order = np.argsort(region, kind='stable')
    bounds = np.searchsorted(region[tri_order], np.arange(len(seeds) + 1))
    sn, sp = fn[seeds], P[seeds].mean(1)
    plane = np.round(np.column_stack([sn * 200, (sn * sp).sum(1) / 0.004, dens[seeds]])).astype(np.int64)
    group = np.unique(plane, axis=0, return_inverse=True)[1].ravel()
    by_group = np.argsort(group, kind='stable')
    label, out = np.empty(n, np.int64), []
    for members in np.split(by_group, np.nonzero(np.diff(group[by_group]))[0] + 1):
        t, b = frame(sn[members[0]], P[seeds[members[0]]])
        tris = [tri_order[bounds[m]:bounds[m + 1]] for m in members]
        boxes = []
        for ids in tris:
            q = P[ids].reshape(-1, 3)
            u, v = q @ t, q @ b
            boxes.append((u.min(), v.min(), u.max(), v.max()))
        boxes = np.array(boxes)
        # Patches closer than 2 cm become one, if their common rectangle is not mostly empty.
        link = np.arange(len(members))
        if len(members) > 1:
            for i in range(len(members)):
                hit = (boxes[:, 0] < boxes[i, 2] + 0.02) & (boxes[:, 2] > boxes[i, 0] - 0.02) & \
                      (boxes[:, 1] < boxes[i, 3] + 0.02) & (boxes[:, 3] > boxes[i, 1] - 0.02)
                labels = np.unique(link[hit])
                link[np.isin(link, labels)] = labels[0]
        for l in np.unique(link):
            part = np.nonzero(link == l)[0]
            size = (boxes[part, 2:] - boxes[part, :2]).prod(1).sum()
            spread = (boxes[part, 2:].max(0) - boxes[part, :2].min(0)).prod()
            sets = [part] if len(part) == 1 or spread < 1.7 * size + 0.02 else [[i] for i in part]
            for q in sets:
                lo, hi = boxes[q, :2].min(0), boxes[q, 2:].max(0)
                for i in q:
                    label[tris[i]] = first + len(out)
                out.append((t, b, lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1], float(dens[seeds[members[q[0]]]])))
    return label, out


def frame(n, tri):
    """Axes of a patch: upright on walls, along the piece's own edges on tables and floors."""
    n = np.asarray(n, float)
    if abs(n[2]) < 0.8:
        t = np.cross([0, 0, 1.0], n)
        t /= np.linalg.norm(t)
        return t, np.cross(n, t)
    best = None
    for k in range(3):
        e = (tri[(k + 1) % 3] - tri[k]).astype(float)
        e -= n * (e @ n)
        l = np.linalg.norm(e)
        if l < 1e-6:
            continue
        e /= l
        b = np.cross(n, e)
        # Right-angled triangles: their short sides give the smallest box; ties go to the house's axes.
        score = np.ptp(tri @ e) * np.ptp(tri @ b) * (1 - 1e-4 * max(abs(e[0]), abs(e[1])))
        if best is None or score < best[0]:
            best = (score, e, b)
    if best is None:
        return np.array([1.0, 0, 0]), np.cross(n, [1.0, 0, 0])
    return best[1], best[2]


def pack(sizes, kinds, page):
    """Skyline packing of texel rectangles (w, h), broadest first; kinds are kept on separate pages.
    Returns page, x, y per rectangle, whether it lies turned, and the number of pages."""
    n = len(sizes)
    spot, turned, pages = np.zeros((n, 3), int), np.zeros(n, bool), 0
    for kind in np.unique(kinds):
        ids = np.nonzero(kinds == kind)[0]
        skies = []  # one list of [x, y, width] per page
        for i in ids[np.argsort(-(sizes[ids].min(1) * 10000 + sizes[ids].max(1)), kind='stable')]:
            w, h = (int(v) for v in sizes[i])
            best = None
            for p, line in enumerate(skies):
                for turn, (a, b) in enumerate(((w, h), (h, w))[: 1 if w == h else 2]):
                    for k in range(len(line)):
                        x = line[k][0]
                        if x + a > page:
                            break
                        y, left, j = 0, a, k
                        while left > 0:
                            y = max(y, line[j][1])
                            left -= line[j][2]
                            j += 1
                        if y + b <= page and (best is None or y + b < best[0]):
                            best = (y + b, p, x, y, a, b, turn)
                if best:
                    break
            if best is None:
                skies.append([[0, 0, page]])
                a, b = max(w, h), min(w, h)
                best = (b, len(skies) - 1, 0, 0, a, b, int(h > w))
            _, p, x, y, a, b, turn = best
            spot[i], turned[i] = (pages + p, x, y), bool(turn)
            fresh = [[x, y + b, a]]
            for s in skies[p]:
                end = s[0] + s[2]
                if end <= x or s[0] >= x + a:
                    fresh.append(s)
                    continue
                if s[0] < x:
                    fresh.append([s[0], s[1], x - s[0]])
                if end > x + a:
                    fresh.append([x + a, s[1], end - x - a])
            fresh.sort()
            line = [fresh[0]]
            for s in fresh[1:]:
                if s[1] == line[-1][1]:
                    line[-1][2] += s[2]
                else:
                    line.append(s)
            skies[p] = line
        pages += len(skies)
    return spot, turned, pages


def coverage(uv, size):
    """Texels whose centre a triangle covers (worked out here: the bake does not tell)."""
    out = np.zeros((size, size), bool)
    q = uv.astype(np.float64) * size - 0.5
    lo = np.clip(np.ceil(q.min(1) - 1e-4).astype(int), 0, size - 1)
    hi = np.clip(np.floor(q.max(1) + 1e-4).astype(int), 0, size - 1)
    e = q[:, [1, 2, 0]] - q
    turn = e[:, 0, 0] * -e[:, 2, 1] + e[:, 0, 1] * e[:, 2, 0]
    for i in np.nonzero((np.abs(turn) > 1e-9) & (hi >= lo).all(1))[0]:
        x, y = np.arange(lo[i, 0], hi[i, 0] + 1)[None], np.arange(lo[i, 1], hi[i, 1] + 1)[:, None]
        sign = 1 if turn[i] > 0 else -1
        inside = True
        for k in range(3):
            inside = inside & (((x - q[i, k, 0]) * -e[i, k, 1] + (y - q[i, k, 1]) * e[i, k, 0]) * sign >= -1e-3)
        out[lo[i, 1]:hi[i, 1] + 1, lo[i, 0]:hi[i, 0] + 1] |= inside
    return out
