"""What the viewer must know about the house besides its looks, measured from the model itself:
where one can walk, how doors swing, the floor plans, the cut edges of walls, distances around a stop."""
import heapq
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from house.stops import ROOMS, STOPS, room_of
from soup import place

NAMES = list(ROOMS)
CELL = 0.05
AREA = (-4.0, -13.0, 28.0, 30.0)  # x, y, width, depth searched for floor


def tree_of(P):
    P = P.reshape(-1, 3)
    return BVHTree.FromPolygons(P.tolist(), np.arange(len(P)).reshape(-1, 3).tolist(), all_triangles=True)


# ================================================================ walkable floor
def solids(soups, protos, materials):
    """Everything that can stop a person: not doors, leaves, curtains or gravel."""
    soft = np.array([materials.leafy(i) or m.get('thin', 0) > 0 or m['kind'] == 'glow' for i, m in enumerate(materials.list)])
    x, y, w, d = AREA
    parts = []
    for s in soups:
        if s:
            lo, hi = s['P'].min(1), s['P'].max(1)
            keep = (s['door'] == 0) & ~soft[s['M']] & (hi[:, 0] > x) & (lo[:, 0] < x + w) & (hi[:, 1] > y) & (lo[:, 1] < y + d)
            parts.append(s['P'][keep])
    for pr in protos:
        if not pr['thin'] and not materials.leafy(int(np.bincount(pr['shape'].M).argmax())):
            parts += [place(pr['shape'], p['matrix'])['P'] for p in pr['pieces']]
    return np.concatenate(parts)


def walkable(P, log):
    """Spreads from the stops over every floor one can reach: steps up to 26 cm, 1.72 m of headroom.
    Returns the grid, layers of (height, distance to the nearest obstacle), and where each stop stands."""
    ray = tree_of(P).ray_cast
    log('looking for floor among %d triangles' % len(P))
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    X0, Y0, NX, NY = AREA[0], AREA[1], int(AREA[2] / CELL), int(AREA[3] / CELL)
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    def floor(x, y, z):
        """Height of the floor near (x, y, z), if a person fits there."""
        hit = ray(Vector((x, y, z + 0.27)), down, 0.56)
        if hit[0] is None or abs(hit[1].z) < 0.55:
            return None
        h = hit[0].z
        return h if ray(Vector((x, y, h + 0.02)), up, 1.70)[0] is None else None

    slab = lambda h: round(h / 0.6)
    cells, queue, start = {}, [], {}
    for s in STOPS:
        x, y, z = s['at']
        for ring in range(24):
            for a in range(max(1, ring * 6)):
                t = 2 * math.pi * a / max(1, ring * 6)
                i, j = round((x + ring * CELL * math.cos(t) - X0) / CELL), round((y + ring * CELL * math.sin(t) - Y0) / CELL)
                h = floor(X0 + i * CELL, Y0 + j * CELL, z)
                if h is not None:
                    break
            if h is not None:
                break
        if h is None:
            log('WARNING: nobody can stand at stop', s['id'])
            continue
        start[s['id']] = (i, j, h)
        if (i, j, slab(h)) not in cells:
            cells[i, j, slab(h)] = h
            queue.append((i, j, h))
    edge = set()
    while queue:
        i, j, h = queue.pop()
        x, y = X0 + i * CELL, Y0 + j * CELL
        me = (i, j, slab(h))
        for dx, dy in dirs:
            u, v = i + dx, j + dy
            if not (0 <= u < NX and 0 <= v < NY):
                edge.add(me)
                continue
            d = Vector((dx, dy, 0))
            if any(ray(Vector((x, y, h + t)), d, CELL * 1.02)[0] is not None for t in (0.28, 0.55, 0.95, 1.35, 1.65)):
                edge.add(me)
                continue
            if any((u, v, k) in cells and abs(cells[u, v, k] - h) < 0.27 for k in (me[2], me[2] - 1, me[2] + 1)):
                continue
            g = floor(X0 + u * CELL, Y0 + v * CELL, h)
            if g is None or abs(g - h) > 0.26:
                edge.add(me)
            elif (u, v, slab(g)) not in cells:
                cells[u, v, slab(g)] = g
                queue.append((u, v, g))
    log('%d cells, %.0f m2 to walk on' % (len(cells), len(cells) * CELL * CELL))
    dist = {k: CELL * 0.5 for k in edge}
    heap = [(d, k) for k, d in dist.items()]
    heapq.heapify(heap)
    eight = [(a, b, CELL * math.hypot(a, b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    while heap:
        d, k = heapq.heappop(heap)
        if d > dist[k] or d > 0.6:
            continue
        for a, b, l in eight:
            for c in (0, -1, 1):
                o = (k[0] + a, k[1] + b, k[2] + c)
                if o in cells and abs(cells[o] - cells[k]) < 0.5:
                    if d + l < dist.get(o, 9):
                        dist[o] = d + l
                        heapq.heappush(heap, (d + l, o))
                    break
    columns = {}
    for k, h in cells.items():
        columns.setdefault(k[:2], []).append((h, min(0.6, dist.get(k, 0.6))))
    xs, ys = [c[0] for c in columns], [c[1] for c in columns]
    i0, j0, w, h = min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    deep = min(4, max(len(c) for c in columns.values()))
    height, room = np.zeros((deep, h, w), np.uint16), np.zeros((deep, h, w), np.uint8)
    for (i, j), found in columns.items():
        for k, (z, d) in enumerate(sorted(found)[:deep]):
            height[k, j - j0, i - i0] = round((z + 2) * 1000)  # millimetres above -2 m; 0 is nothing
            room[k, j - j0, i - i0] = max(1, round(d * 400))
    stand = {k: roomy(v, cells, dist, dirs, slab) for k, v in start.items()}
    stand = {k: [X0 + i * CELL, Y0 + j * CELL, z] for k, (i, j, z) in stand.items()}
    return dict(x=X0 + i0 * CELL, y=Y0 + j0 * CELL, cell=CELL, w=w, h=h, deep=deep), height, room, stand


def roomy(at, cells, dist, dirs, slab, want=0.32):
    """The nearest place with room around it, so that a stop never stands in the furniture."""
    seen, ring = {at[:2]}, [at]
    while ring and len(seen) < 8000:
        fresh = []
        for a, b, g in ring:
            q = next((q for q in (slab(g), slab(g) - 1, slab(g) + 1) if (a, b, q) in cells and abs(cells[a, b, q] - g) < 0.3), None)
            if q is None:
                continue
            if dist.get((a, b, q), 9) >= want:
                return a, b, cells[a, b, q]
            for dx, dy in dirs:
                if (a + dx, b + dy) not in seen:
                    seen.add((a + dx, b + dy))
                    fresh.append((a + dx, b + dy, cells[a, b, q]))
        ring = fresh
    return at


# ================================================================ doors
PASSAGES = {'upper', 'tunnel', 'vanity', 'hall', 'hall_end', 'entry'}


def hinges(doors, pieces):
    """Where each door turns, and which way: the hinge is opposite the handle, and doors open into
    the room rather than the passage. o['hinge'] = 'low' or 'high' and o['swing'] = 1 or -1 overrule it."""
    out = []
    corners = lambda ps: np.concatenate([p['shape'].P.reshape(-1, 3) @ p['matrix'][:3, :3].T + p['matrix'][:3, 3] for p in ps])
    for name, no in doors.items():
        mine = [p for p in pieces if p['door'] == name]
        big = max(mine, key=lambda p: np.ptp(corners([p]), axis=0).max() * p['shape'].size)
        leaf = [p for p in mine if '_leaf' in p['name']] or [big]
        other = [p for p in mine if not any(p is q for q in leaf)]
        body = corners(leaf)
        lo, hi = body.min(0), body.max(0)
        along = 0 if hi[0] - lo[0] > hi[1] - lo[1] else 1
        grip = corners(other).mean(0)[along] if other else hi[along]
        low = grip > (lo[along] + hi[along]) / 2
        low = {'low': True, 'high': False}.get(leaf[0].get('hinge'), low)
        mid = (lo + hi) / 2
        pivot = mid.copy()
        pivot[along], pivot[2] = lo[along] if low else hi[along], lo[2]
        sides = [mid.copy(), mid.copy()]
        sides[0][1 - along] -= 0.5
        sides[1][1 - along] += 0.5
        rooms = [NAMES[room_of(*s)] for s in sides]
        into = -1 if rooms[0] not in PASSAGES else 1
        into = leaf[0].get('swing') or (-1 if 'entrance' in name else into)  # the house's own door opens outwards
        free = 1 if low else -1
        # Counter-clockwise from above brings +x to +y, and +y to -x.
        turn = free * into * (1 if along == 0 else -1)
        out.append(dict(name=name, id=no, pivot=pivot.tolist(), angle=float(turn * 88), centre=mid.tolist(), width=float(hi[along] - lo[along])))
    return out


# ================================================================ sections and plans
def outlines(pieces, z, wanted):
    """Cuts closed solids at height z: [(piece, [loop, ...])] in plan."""
    out = []
    for p in pieces:
        if not wanted(p['where'], p['name']) or p['web']:
            continue
        s = place(p['shape'], p['matrix'])
        d = s['P'][:, :, 2] - z
        hit = (d.min(1) < 0) & (d.max(1) >= 0)
        nexts = {}
        for tri, e in zip(s['P'][hit].tolist(), d[hit].tolist()):
            ends = []
            for a in range(3):
                b = (a + 1) % 3
                if (e[a] < 0) != (e[b] < 0):
                    t = e[a] / (e[a] - e[b])
                    ends.append((round(tri[a][0] + (tri[b][0] - tri[a][0]) * t, 3), round(tri[a][1] + (tri[b][1] - tri[a][1]) * t, 3)))
            if len(ends) == 2 and ends[0] != ends[1]:
                nexts.setdefault(ends[0], []).append(ends[1])
                nexts.setdefault(ends[1], []).append(ends[0])
        loops = []
        while nexts:
            a = next(iter(nexts))
            loop = [a]
            while a in nexts:
                b = nexts[a].pop()
                if a in nexts.get(b, ()):
                    nexts[b].remove(a)
                for k in (a, b):
                    if k in nexts and not nexts[k]:
                        del nexts[k]
                loop.append(b)
                a = b
            loop = straight(loop[:-1] if loop[0] == loop[-1] else loop)
            if len(loop) > 2:
                loops.append(loop)
        if loops:
            out.append((p['name'], loops))
    return out


def straight(loop):
    """Leaves out points that lie on a straight line."""
    n = len(loop)
    keep = []
    for i, p in enumerate(loop):
        a, b = loop[i - 1], loop[(i + 1) % n]
        if abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) > 2e-5:
            keep.append(p)
    return keep


def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 2).tolist())))

    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    return half(pts) + half(pts[::-1]) if len(pts) > 2 else pts


def plans(pieces, materials):
    """Both floors as plain outlines: walls cut at door height, glass, stairs, furniture."""
    walls = lambda w, n: (w.split('/')[0] == 'Shell' and 'slab' not in n and 'floor' not in n) or w.endswith('/Walls')
    rect = lambda lo, hi: [round(float(v), 2) for v in (lo[0], lo[1], hi[0], hi[1])]
    out = []
    for z, low, part in ((1.2, 0.0, 'L1'), (4.75, 2.975, 'L2')):
        item = dict(walls=[l for _, ls in outlines(pieces, z, walls) for l in ls], glass=[], steps=[], things=[])
        for p in pieces:
            if p['web'] or p['door']:
                continue
            s, w = p['shape'], p['where'].split('/')
            one = int(np.bincount(s.M).argmax())
            P = s.P.reshape(-1, 3) @ p['matrix'][:3, :3].T + p['matrix'][:3, 3]
            lo, hi = P.min(0), P.max(0)
            wide = (hi - lo)[:2]
            if materials.list[one]['kind'] == 'glass':
                if lo[2] < z + 0.5 and hi[2] > z - 0.5 and wide.max() > 0.3:
                    item['glass'].append(rect(lo, hi))
            elif 'tread' in p['name'] or 'wife_step' in p['name']:
                if w[0] == part:
                    item['steps'].append(rect(lo, hi))
            elif w[0] == part and w[-1] not in ('Walls', 'Floor', 'Stair', 'Windows', 'Doors', 'Ceiling') \
                    and low - 0.3 < lo[2] < low + 1.3 and hi[2] > low + 0.1 and 0.28 < wide.max() < 5 and wide.min() > 0.12 and not materials.leafy(one):
                item['things'].append((float(hi[2]), hull(P[:, :2][:: max(1, len(P) // 4000)])))
        item['things'] = [h for _, h in sorted(item['things'], key=lambda t: t[0])][:900]
        out.append(item)
    return out


# ================================================================ distances around a stop
def distances(stops, size=(256, 128)):
    """How far the first solid thing is in every direction: {id: (h, w)}, for moves between panoramas."""
    parts, clear = [], []
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        ob = inst.object
        top = (inst.parent if inst.is_instance else ob).original
        if ob.type != 'MESH' or not inst.show_self or top.hide_render or top.get('web') == 'thin':
            continue
        me = ob.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if not 0 < n < 60000:
            continue
        v, co = np.empty(n * 3, np.int32), np.empty(len(me.vertices) * 3, np.float32)
        me.loop_triangles.foreach_get('vertices', v)
        me.vertices.foreach_get('co', co)
        m = np.array(inst.matrix_world, np.float32)
        parts.append((co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])[v])
        first = ob.material_slots[0].material if ob.material_slots else None
        clear += [bool(first and first.name.startswith('glass'))] * n
    ray = tree_of(np.concatenate(parts)).ray_cast
    w, h = size
    out = {}
    for s in stops:
        far = np.full((h, w), 60.0, np.float32)
        for j in range(h):
            v = (0.5 - (j + 0.5) / h) * math.pi
            for i in range(w):
                a = ((i + 0.5) / w - 0.5) * 2 * math.pi
                d = Vector((math.sin(a) * math.cos(v), math.cos(a) * math.cos(v), math.sin(v)))
                p, total = Vector(s['eye']), 0.0
                for _ in range(8):
                    hit = ray(p, d, 60)
                    if hit[0] is None:
                        break
                    total += hit[3] + 1e-3
                    if not clear[hit[2]]:
                        far[j, i] = min(60, total)
                        break
                    p = hit[0] + d * 1e-3
        out[s['id']] = far
    return out
