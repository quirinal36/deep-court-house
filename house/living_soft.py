"""Sews the leather cushions of the living room: each cover is cut a little larger than its filling
and settled with Blender's cloth solver, which is what puts the puckers along the seams.
Run once; the result is kept in made/living/cushions.npz and read by living.py:

  blender -b --factory-startup -P house/living_soft.py
"""
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

KEEP = pathlib.Path(__file__).resolve().parents[1] / 'made' / 'living' / 'cushions.npz'

# name: size (panel u, panel v, thickness), grid step, corner radius, crown of the panels, bulge of the
# border, extra cloth, seed, extra lines of stitching across the panel (v as a fraction -1..1)
CUSHIONS = {
    'seat0': dict(size=(0.625, 0.66, 0.15), step=0.0125, r=0.05, crown=0.040, bulge=0.016, extra=0.13, seed=1, dent=0.018),
    'seat1': dict(size=(0.625, 0.66, 0.15), step=0.0125, r=0.05, crown=0.044, bulge=0.016, extra=0.14, seed=2, dent=0.026),
    'seat2': dict(size=(0.625, 0.66, 0.15), step=0.0125, r=0.05, crown=0.040, bulge=0.016, extra=0.12, seed=3, dent=0.012),
    'back0': dict(size=(0.632, 0.56, 0.15), step=0.014, r=0.045, crown=0.024, bulge=0.022, extra=0.09, seed=4, lines=(0.12,)),
    'back1': dict(size=(0.632, 0.56, 0.15), step=0.014, r=0.045, crown=0.026, bulge=0.022, extra=0.10, seed=5, lines=(0.12,)),
    'back2': dict(size=(0.632, 0.56, 0.15), step=0.014, r=0.045, crown=0.024, bulge=0.022, extra=0.085, seed=6, lines=(0.12,)),
    'side0': dict(size=(0.64, 0.30, 0.10), step=0.022, r=0.05, crown=0.014, bulge=0.008, extra=0.05, seed=7, pleat=0.002),
    'pad0': dict(size=(0.235, 0.69, 0.115), step=0.0120, r=0.055, crown=0.034, bulge=0.020, extra=0.22, seed=8, pleat=0.011, folds=((0.017, 3, 12, 0.3), (0.007, 8, 14, 0.25))),
    'pad1': dict(size=(0.235, 0.69, 0.115), step=0.0120, r=0.055, crown=0.036, bulge=0.020, extra=0.24, seed=9, pleat=0.011, folds=((0.017, 3, 12, 0.3), (0.007, 8, 14, 0.25))),
}


def valley(v, width):
    """A soft fold line wherever the noise v passes through zero."""
    return -max(0.0, 1 - abs(v) / width) ** 2


def pucker(x, y, w, k, n, hu, hv, hw, a, b, c, off, pleat, folds):
    """Gathers beside the seams, and a few long folds over the panels."""
    # Along the border the gathers run up and down; on a panel they run in from the nearest edge.
    du, dv = hu - abs(x), hv - abs(y)
    along = y if du < dv else x
    far = min(du, dv)
    if w is not None:
        along, far = (y if abs(a) > abs(b) else x), (1 - abs(c)) * hw
    tone = noise.noise(Vector((along * 34 + 7 * math.copysign(1, x if du < dv else y), far * 9, off.x + k)))
    much = 0.45 + noise.noise(Vector((along * 5, off.y, k)))
    gather = pleat * max(0, much) * 2 * tone * math.exp(-far / 0.04) * (1 - math.exp(-far / 0.006))
    if w is not None:
        out = Vector((a if abs(a) > abs(b) else 0, b if abs(b) >= abs(a) else 0, 0)).normalized()
        return out * gather * 0.8
    inner = min(1, far / 0.03)
    q = Vector((x, y, 0)) + 0.035 * Vector(noise.noise_vector(Vector((x * 7, y * 7, 0)) + off))
    fold = 0
    for amp, fu, fv, width in folds:
        fold += amp * valley(noise.noise(Vector((q.x * fu, q.y * fv, k * 3.1)) + off), width) * \
            max(0, 0.4 + noise.noise(Vector((x * 4 + 9, y * 4, k)) + off) * 1.6)
    return Vector((0, 0, math.copysign(1, c) * (gather + fold * inner)))


def cover(size, step, r, crown, bulge, seed, dent=0, lines=(), pleat=0.010, folds=((0.017, 4.5, 5.5, 0.22), (0.006, 11, 9, 0.25)), **_):
    """The filled shape before it creases. Two panels and a border, joined at seams."""
    rnd = random.Random(seed)
    hu, hv, hw = (s / 2 for s in size)
    n = [max(4, round(s / step)) for s in size]
    index, co, faces, seam, line = {}, [], [], set(), set()
    off = Vector((rnd.uniform(-50, 50), rnd.uniform(-50, 50), 0))

    def vert(i, j, k):
        if (i, j, k) in index:
            return index[i, j, k]
        a, b, c = (2 * t / m - 1 for t, m in zip((i, j, k), n))
        x, y, z = a * hu, b * hv, c * hw
        # Corners of the plan are round.
        dx, dy = abs(x) - (hu - r), abs(y) - (hv - r)
        if dx > 0 and dy > 0:
            s = max(dx, dy) / math.hypot(dx, dy)
            x, y = math.copysign(hu - r + dx * s, x), math.copysign(hv - r + dy * s, y)
        side = i in (0, n[0]) or j in (0, n[1])
        if side:
            out = Vector((x - math.copysign(max(0, hu - r), x) if abs(x) > hu - r else 0,
                          y - math.copysign(max(0, hv - r), y) if abs(y) > hv - r else 0))
            if out.length:
                out.normalize()
                x, y = x + out.x * bulge * (1 - c * c), y + out.y * bulge * (1 - c * c)
        if k in (0, n[2]):
            w = (1 - abs(a) ** 2.6) * (1 - abs(b) ** 2.6)
            z += c * crown * w
            if dent and c > 0:
                z -= dent * math.exp(-((a / 0.55) ** 2 + ((b + 0.1) / 0.5) ** 2))
            for f in lines:
                z -= c * crown * 0.6 * math.exp(-((b - f) / 0.055) ** 2) * (1 - abs(a) ** 8)
        p = Vector((x, y, z))
        p += pucker(x, y, c if side else None, k, n, hu, hv, hw, a, b, c, off, pleat, folds)
        p += 0.004 * Vector(noise.noise_vector(p * 5 + off)) + 0.0016 * Vector(noise.noise_vector(p * 21 + off))
        index[i, j, k] = len(co)
        co.append(p)
        if side and k in (0, n[2]):
            seam.add(index[i, j, k])
        if k in (0, n[2]) and any(j == round((f + 1) / 2 * n[1]) for f in lines):
            line.add(index[i, j, k])
        return index[i, j, k]

    for k in (0, n[2]):
        for i in range(n[0]):
            for j in range(n[1]):
                q = [vert(i, j, k), vert(i + 1, j, k), vert(i + 1, j + 1, k), vert(i, j + 1, k)]
                faces.append(q if k else q[::-1])
    ring = [(i, 0) for i in range(n[0])] + [(n[0], j) for j in range(n[1])] + \
           [(i, n[1]) for i in range(n[0], 0, -1)] + [(0, j) for j in range(n[1], 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        for k in range(n[2]):
            faces.append([vert(*a, k), vert(*b, k), vert(*b, k + 1), vert(*a, k + 1)])
    loops = [[index[(*a, k)] for a in ring] for k in (n[2], 0)]
    return co, faces, seam, line, loops, (off,)


def settle(name, spec, frames=24):
    co, faces, seam, line, loops, _ = cover(**spec)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(co, [], faces)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    hold, full = o.vertex_groups.new(name='hold'), o.vertex_groups.new(name='full')
    for v in mesh.vertices:
        s = v.index in seam or v.index in line
        hold.add([v.index], 0.9 if s else spec.get('hold', 0.3), 'REPLACE')
        full.add([v.index], 0.0 if s else 1.0, 'REPLACE')
    c = o.modifiers.new('cloth', 'CLOTH')
    st = c.settings
    st.quality = 8
    st.mass = 0.5
    st.tension_stiffness = st.compression_stiffness = 35
    st.shear_stiffness = 14
    st.bending_stiffness = 0.35
    st.tension_damping = st.compression_damping = 12
    st.bending_damping = 2
    st.air_damping = 4
    st.vertex_group_mass = 'hold'
    st.pin_stiffness = 1.0
    st.vertex_group_shrink = 'full'
    st.shrink_min, st.shrink_max = 0.012, -spec['extra']
    st.use_pressure = True
    st.uniform_pressure_force = 1.6
    st.effector_weights.gravity = 0
    c.collision_settings.use_collision = False
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    scene = bpy.context.scene
    for f in range(1, frames + 1):
        scene.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = np.array([v.co for v in e.data.vertices], dtype=np.float32)
    start = np.array(co, dtype=np.float32)
    # Neighbours press flat against each other.
    hu = spec['size'][0] / 2 + 0.006
    out[:, 0] = np.clip(out[:, 0], -hu, hu)
    move = np.linalg.norm(out - start, axis=1)
    print('%s %d verts, moved mean %.1f mm, max %.1f mm' % (name, len(co), move.mean() * 1e3, move.max() * 1e3), flush=True)
    bpy.data.objects.remove(o)
    return out, start, np.array(faces, dtype=np.int32), np.array(loops, dtype=np.int32)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data = {}
    for name, spec in CUSHIONS.items():
        co, flat, faces, loops = settle(name, spec)
        data.update({name + '_co': co, name + '_flat': flat, name + '_faces': faces, name + '_seams': loops})
    KEEP.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(KEEP, **data)


if __name__ == '__main__':
    main()
