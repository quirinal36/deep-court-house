"""Surfaces that lie exactly in one another shade each other: grey or black patches, mostly where two walls meet.

find() lists every pair of flat faces square to the axes that look the same way from the same plane, overlap and can be seen.
part() draws the smaller of the two back by 0.6 mm; shot.build() ends with it.
  blender -b --factory-startup -P house/tidy.py -- [file.blend]      prints what is left in a kept house
"""
import collections
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

STEP = 0.0006


def rectangles(dg, least):
    planes = collections.defaultdict(list)
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render or any(c.name.startswith(('Site/Far', 'Site/Planting')) for c in o.users_collection):
            continue
        me = o.evaluated_get(dg).data
        if not 0 < len(me.polygons) <= 60000:
            continue
        M = np.array(o.matrix_world)
        nor, area = np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons), np.float32)
        me.polygons.foreach_get('normal', nor), me.polygons.foreach_get('area', area)
        nor = nor.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
        nor = np.abs(nor) / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
        likely = np.where((nor.max(1) > 0.9999) & (area * abs(np.linalg.det(M[:3, :3])) ** (2 / 3) > least * least / 4))[0]
        if not len(likely):
            continue
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        for i in likely:
            p = me.polygons[int(i)]
            v = co[list(p.vertices)]
            lo, hi = v.min(0), v.max(0)
            flat = np.where(hi - lo < 2e-5)[0]
            if len(flat) != 1:
                continue
            k = int(flat[0])
            a, b = [i for i in range(3) if i != k]
            if hi[a] - lo[a] < least or hi[b] - lo[b] < least:
                continue
            # A wall with a door in it is one face with many corners: that one is kept with its outline.
            whole = p.area >= 0.98 * (hi[a] - lo[a]) * (hi[b] - lo[b])
            if whole or len(v) > 4:
                up = bool((M[:3, :3] @ np.array(p.normal))[k] > 0)
                planes[k, up, int(round(float(v[:, k].mean()) / 5e-5))].append((lo, hi, o.name, float(p.area), None if whole else v[:, [a, b]]))
    return planes


def common(f, g, lo, hi, a, b):
    """A point that both faces hold, of the rectangle that their bounds share."""
    if f[4] is None and g[4] is None:
        return (lo + hi) / 2
    for u in (0.5, 0.06, 0.94, 0.28, 0.72):
        for w in (0.5, 0.06, 0.94, 0.28, 0.72):
            q = lo + (hi - lo) * np.where(np.arange(3) == a, u, np.where(np.arange(3) == b, w, 0.5))
            if all(h[4] is None or within(q[a], q[b], h[4]) for h in (f, g)):
                return q
    return None


def within(x, y, outline):
    p, n = outline, np.roll(outline, -1, 0)
    cross = (p[:, 1] > y) != (n[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        at = p[:, 0] + (y - p[:, 1]) / (n[:, 1] - p[:, 1]) * (n[:, 0] - p[:, 0])
    return bool((cross & (x < at)).sum() % 2)


def find(least=0.004):
    dg = bpy.context.evaluated_depsgraph_get()
    scene, planes, found = bpy.context.scene, rectangles(dg, least), {}
    for (k, up, d), faces in list(planes.items()):
        faces = sorted(faces + planes.get((k, up, d + 1), []), key=lambda f: f[0][0 if k else 1])
        a, b = [i for i in range(3) if i != k]
        for i, f in enumerate(faces):
            for g in faces[i + 1:]:
                if g[0][a] > f[1][a] - least:
                    break
                lo, hi = np.maximum(f[0], g[0]), np.minimum(f[1], g[1])
                small = 0.03 if f[2] == g[2] else least  # the joints inside one frame do not matter
                if hi[a] - lo[a] < small or hi[b] - lo[b] < small or abs(f[0][k] - g[0][k]) > 5e-5:
                    continue
                mid, way = common(f, g, lo, hi, a, b), np.zeros(3)
                if mid is None:
                    continue
                way[k] = 1 if up else -1
                ok, loc, nor, *_ = scene.ray_cast(dg, Vector(mid + way * 2e-4), Vector(way))
                if ok and ((loc - Vector(mid)).length < 0.003 or nor.dot(Vector(way)) > 0):
                    continue  # covered, or inside something
                small, big = (f, g) if f[3] < g[3] else (g, f)
                found[small[2], big[2], k, up, tuple(round(float(v), 4) for v in (*small[0], *small[1]))] = (lo, hi)
    return found


def part(rounds=4):
    start = time.time()
    for turn in range(rounds):
        found, moved = find(), set()
        for name, _, k, up, place in found:
            if (name, k, up, place) in moved:
                continue
            moved.add((name, k, up, place))
            lo, hi = np.array(place[:3]) - 1.5e-4, np.array(place[3:]) + 1.5e-4
            o = bpy.data.objects[name]
            if o.data.users > 1:
                o.data = o.data.copy()
            M = o.matrix_world
            back = M.inverted().to_3x3() @ Vector([(-STEP if up else STEP) if i == k else 0 for i in range(3)])
            for v in o.data.vertices:
                w = M @ v.co
                if all(lo[i] < w[i] < hi[i] for i in range(3)):
                    v.co += back
            o.data.update()
        bpy.context.view_layer.update()
        print('tidy: %d faces lay in others, %d drawn back, %.0f s' % (len(found), len(moved), time.time() - start), flush=True)
        if not found:
            break


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--') + 1], load_ui=False)
    for key, (lo, hi) in find().items():
        print('SAME', *key[:2], 'xyz'[key[2]] + '-+'[key[3]], lo.round(3), hi.round(3))
