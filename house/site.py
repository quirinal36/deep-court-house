"""Everything outdoors: walls of fluted concrete, gate, car port, courts, gardens, street, neighbours.

Where the film and the drawings differ the film wins; film_front laid over its frame (0:38) gave
the garden walls: they stand in line with the house's west corner (x 0, not 1.0), reach y -3.45, and
are as high as the soffit of the upper floor (2.33). The concrete is scooped into concave flutes with
narrow arrises between them (2:10, 7:15), so ribbed() is used here instead of lib.fluted.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

from . import lib as L
from . import mats
from . import plants as P
from .cameras import CAMERAS
from .plan import *

mats.SCANS.update({
    'site_floor': dict(scan='smooth_concrete_floor', size=3.4, color='#8d8881', flat=1.0, contrast=0.22, rough=(0.42, 0.66), normal=0.12),
    'site_drive': dict(scan='smooth_concrete_floor', size=3.4, color='#525358', flat=1.0, contrast=0.26, rough=(0.42, 0.66), normal=0.12),  # slate grey in every aerial
    'site_paver': dict(scan='concrete_pavement', size=2.4, color='#b7b2a8', flat=0.95, contrast=0.6, rough=(0.7, 0.95), normal=0.6),
    'site_paving': dict(scan='site_paving', size=2.4, rough=(0.7, 0.95), normal=1.0),
    'site_deck': dict(scan='mocha_oak_veneer', size=0.9, color='#91816f', flat=0.9, contrast=1.5, rough=(0.6, 0.9), normal=1.2),
    'site_rock': dict(scan='rough_plaster_03', size=0.55, color='#c4c3be', flat=0.85, contrast=0.85, rough=(0.7, 0.95), normal=1.6),
    'site_asphalt': dict(scan='clean_asphalt', size=2.4, color='#7d7b79', flat=0.85, contrast=1.25, rough=(0.72, 0.95), normal=1.2),
    'site_lot': dict(scan='gravel_floor_02', size=1.6, color='#85868a', flat=0.85, contrast=0.9, rough=(0.8, 1), normal=1.4),
    'site_pea': dict(scan='bicolour_gravel', size=0.8, color='#b39f84', flat=0.75, rough=(0.8, 1), normal=1.3),
    'site_soil': dict(scan='gravel_floor_02', size=2.2, color='#b59d7c', flat=0.95, contrast=0.75, rough=(0.85, 1), normal=1.3),
    'site_moss': dict(scan='forrest_ground_01', size=1.1, color='#77704a', flat=0.85, rough=(0.85, 1), normal=1.4),
    'site_lawn': dict(scan='leafy_grass', size=2.2, color='#6d7348', flat=0.6, rough=(0.8, 1), normal=1.2),
    'site_country': dict(scan='leafy_grass', size=9, color='#6d7348', flat=0.75, rough=(0.8, 1), normal=0.8),
    'site_brick': dict(scan='white_plaster_rough_01', size=2.6, color='#a08a74', flat=1.0, contrast=0.6, rough=(0.75, 0.95), normal=0.4),
    'site_red': dict(scan='stucco_spray', size=1.5, color='#a06252', flat=1.0, contrast=0.3, rough=(0.75, 0.95), normal=0.7, bump=0.002),
    'site_white': dict(scan='white_plaster_rough_01', size=2.6, color='#dcdad4', flat=1.0, contrast=0.5, rough=(0.7, 0.9), normal=0.3),
    'site_roofing': dict(scan='concrete_pavement', size=3, color='#4b4d51', flat=0.9, rough=(0.6, 0.9), normal=0.5),
})
mats.GLOW.update({'site_lens': ((1.0, 0.84, 0.64), 0.9)})
mats.PLAIN.update({
    'site_steel': ('#4c545e', 0.36, 0.5, {}),
    'site_canopy': ('#8d959c', 0.34, 0.35, {}),
    'site_gate': ('#3a3f42', 0.42, 0.45, {}),
    'site_store': ('#d3d8da', 0.36, 0.1, {}),
    'site_sheet': ('#b4b8b8', 0.42, 0.6, {}),
    'site_galv': ('#a9adb0', 0.4, 0.85, {}),
    'site_black_stone': ('#2b2d31', 0.5, 0, {}),
    'site_dead_leaf': ('#8a5a2c', 0.7, 0, {}),
    'site_roof_stone': ('#a2a39f', 0.85, 0, {}),
    'site_clod': ('#a98a66', 1.0, 0, {'Specular IOR Level': 0.1}),
    'site_car_white': ('#e4e6e6', 0.22, 0.1, {'Coat Weight': 0.6}),
    'site_car_grey': ('#53585e', 0.25, 0.5, {'Coat Weight': 0.6}),
    'site_car_glass': ('#14181c', 0.08, 0, {}),
    'site_scaffold': ('#8f9aa3', 0.45, 0.6, {}),
    'site_manhole': ('#5d5b58', 0.6, 0.4, {}),
    'site_tar': ('#3a3a3b', 0.55, 0, {}),
    'site_hill': ('#ffffff', 1.0, 0, {'Specular IOR Level': 0.0}),
})

CAMERAS.update({
    'court_film': dict(eye=(10.75, 8.75, 2.35), look=(15.6, 9.75, 0.0), fov=76, ev=2.7, wb=6900),  # 5:10
    'court_stair': dict(eye=(11.1, 8.5, 1.9), look=(8.4, 6.6, 0.15), fov=66, ev=2.7, wb=6900),  # 7:50
    'aerial_court': dict(eye=(27.5, 4.5, 19.5), look=(12.0, 7.2, 4.0), fov=50, ev=0.0),  # 7:27
})

G = GROUND
TOP = 2.33  # garden walls: level with the soffit, as in the film
COURT_TOP = 2.12  # the lower wall between car port and court
SOUTH = -3.45  # outer face of the front wall
CURVE = (8.70, -0.15)  # centre of the big curve; outer radius 3.3
PATH_N, KERB = -4.35, -6.65  # footpath between these, the road from KERB - 0.18 on
ROAD_S = -13.9
W = 'Site/Walls'


def build():
    walls()
    gate()
    car_port()
    paving()
    entrance_court()
    front_yard()
    back_garden()
    roof_stones()
    street()
    surroundings()
    building_land()
    neighbour()
    distance()
    lamps()


# ---------------------------------------------------------------- fluted concrete
def ribbed(name, sides, z, where=W, mat='site_concrete', pitch=0.14, depth=0.024, seed=1, dirt=1.0):
    """A wall or pier cast in one piece. sides: [(points, fluted?), ...] run round its plan; each side
    begins where the one before ends. The points lie on the arrises; the flutes are scooped out of them."""
    ring = [p for pts, _ in sides for p in pts[:-1]]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    if area < 0:
        sides = [(list(reversed(pts)), f) for pts, f in reversed(sides)]
    r = np.random.default_rng(seed)
    cut = np.array([0, 0.03, 0.06, 0.13, 0.24, 0.37, 0.5, 0.63, 0.76, 0.87, 0.94, 0.97])
    z0, z1 = z
    levels = np.array([z0, max(z0, G) + 0.005, G + 0.10, G + 0.35, z1 - 0.45, z1 - 0.10, z1])
    grime = np.array([0.80, 0.80, 0.95, 1.0, 1.0, 0.985, 0.93])
    V, F, U, C, outline, base, n0 = [], [], [], [], [], 0.0, 0
    for pts, fluted in sides:
        p = np.array(pts, float)
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        run = np.concatenate([[0], np.cumsum(seg)])
        total = run[-1]
        if fluted:
            n = max(1, round(total / pitch))
            s = np.append((np.arange(n)[:, None] + cut).ravel() / n, 1.0) * total
            u = (np.append(np.tile(cut, n), 0) - 0.5) / 0.46
            d = depth * np.clip(1 - u * u, 0, 1)
            each = np.append(np.repeat(np.arange(n), len(cut)), n - 1)
        else:
            s, d, each = run, np.zeros(len(run)), np.zeros(len(run), int)
            n = 1
        q = np.column_stack([np.interp(s, run, p[:, k]) for k in (0, 1)])
        h = min(0.03, total / 4)
        t = np.column_stack([np.interp(np.clip(s + h, 0, total), run, p[:, k]) - np.interp(np.clip(s - h, 0, total), run, p[:, k]) for k in (0, 1)])
        t = P.unit(t)
        q = q + np.column_stack([-t[:, 1], t[:, 0]]) * d[:, None]
        outline += [tuple(v) for v in q[:-1]]
        m, k = len(q), len(levels)
        V.append(np.column_stack([np.repeat(q, k, 0), np.tile(levels, m)]))
        U.append(np.column_stack([np.repeat(s + base, k), np.tile(levels, m)]))
        # Dust at the foot, rain marks at the head, uneven from flute to flute.
        streak = 1 + r.normal(0, 0.018, n)[each] - 0.25 * d / depth * 0.12
        fade = 1 - (1 - grime)[None] * dirt * r.uniform(0.5, 1.4, n)[each][:, None]
        c = (streak[:, None] * fade).ravel()
        C.append(np.column_stack([c, c, c * (1 - (1 - np.tile(grime, m)) * 0.15)]))
        i = (np.arange(m - 1)[:, None] * k + np.arange(k - 1)).ravel() + n0
        F.append(np.column_stack([i, i + k, i + k + 1, i + 1]))
        n0 += m * k
        base += total
    flat = [Vector((x, y, 0)) for x, y in outline]
    tri = np.array([t for t in tessellate_polygon([flat])])
    a, b, c = (np.array(outline)[tri[:, j]] for j in range(3))
    turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
    tri[turn] = tri[turn][:, ::-1]
    V.append(np.column_stack([outline, np.full(len(outline), z1)]))
    U.append(np.array(outline))
    C.append(np.full((len(outline), 3), 0.9))
    return P.raw(name, np.concatenate(V), [np.concatenate(F), tri + n0], mat, where, np.concatenate(U), np.concatenate(C))


def rect(x0, y0, x1, y1, plain=()):
    """The four sides of a block, named s e n w; those in `plain` stay smooth."""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [([c[i], c[(i + 1) % 4]], 'senw'[i] not in plain) for i in range(4)]


def walls():
    g = -0.45
    cx, cy = CURVE
    t = 0.20
    # Front garden: west leg, front, the big curve, then north beside the passage to the court.
    outer = [[(0, 0), (0, SOUTH)], [(0, SOUTH), (cx, SOUTH), *L.arc(CURVE, 3.3, -90, 0, 60)[1:], (12.0, 5.20)]]
    inner = [[(12.0, 5.20), (12.0 - t, 5.20)],
             [(12.0 - t, 5.20), *reversed(L.arc(CURVE, 3.3 - t, -90, 0, 60)), (t, SOUTH + t)], [(t, SOUTH + t), (t, 0)], [(t, 0), (0, 0)]]
    ribbed('wall_front', [(s, True) for s in outer + inner], (g, TOP), seed=1)
    # The sliver between this wall and the kitchen, shut off in dark render.
    L.box('wall_stop', (11.39, 0.004, g), (11.81, 0.12, 2.334), 'stucco_dark', W, 0)
    # Back garden: one L from the living room's corner round to the north block.
    n = 14.40
    ribbed('wall_back', [([(5.039, n + t), (0, n + t)], True), ([(0, n + t), (0, 5.761)], True), ([(0, 5.761), (t, 5.761)], True),
                         ([(t, 5.761), (t, n)], True), ([(t, n), (5.039, n)], True), ([(5.039, n), (5.039, n + t)], False)], (g, TOP), seed=2)
    # Car port: west wall with the pier at its head, and the wall towards the court.
    ribbed('wall_port', rect(13.10, -0.08, 13.46, 5.00), (g, TOP), seed=3)
    ribbed('wall_court', rect(13.40, 8.10, 17.30, 8.36, 'e'), (g, COURT_TOP), seed=4)
    # East boundary: flutes towards the cars, smooth towards the neighbour's plot.
    ribbed('wall_east', rect(18.72, SOUTH, 19.18, 8.10, 'sen'), (g, TOP), seed=5)
    store()
    # The kitchen's wall to the court is clad in the same concrete, thick enough to take in the ends of
    # arch's oak boards, which reach y 5.28 here.
    ribbed('wall_kitchen', rect(8.30, 5.20, 10.10, 5.35, 'ews'), (g, 2.24), seed=6)
    ribbed('wall_kitchen2', rect(11.16, 5.20, 12.0, 5.35, 'ews'), (g, 2.24), seed=7)
    L.box('court_door_back', (10.10, 5.222, G), (11.16, 5.285, 2.24), 'plastic_black', W, 0)
    f, gl = L.window('w_court_door', 'x', 5.35, (10.10, 11.16), (0.0, 2.24), face=1, parts=1, sashes=(0,), where=W, setback=0.015, depth=0.05)
    gl.data.materials[0] = mats.mat('glass_dark')
    # arch's ground slab runs out 0.44 m under this wall; it is faced here as a low step to the door.


def store():
    """Bins and bicycles live behind flush doors at the court's east end (5:10, 5:40)."""
    z = 2.44
    ribbed('store', [([(17.30, 8.10), (19.18, 8.10)], True), ([(19.18, 8.10), (19.18, 12.2)], False), ([(19.18, 12.2), (18.315, 12.2)], False),
                     ([(18.315, 12.2), (18.315, 10.915)], False), ([(18.315, 10.915), (17.30, 10.915)], False), ([(17.30, 10.915), (17.30, 8.10)], False)],
           (-0.45, z), seed=8)
    L.prism('store_roof', [(17.24, 8.04), (19.215, 8.04), (19.215, 12.235), (18.312, 12.235), (18.312, 10.912), (17.24, 10.912)], z + 0.002, z + 0.05,
            'site_sheet', W, 0.002)
    L.box('store_doors_back', (17.285, 8.40, G + 0.02), (17.301, 10.90, 2.34), 'rubber', W, 0)
    ys = np.linspace(8.40, 10.90, 5)
    for i in range(4):
        a, b = ys[i] + 0.002, ys[i + 1] - 0.002
        L.box('store_door%d' % i, (17.262, a, G + 0.05), (17.286, b, 2.335), 'site_store', W, 0.0015)
        y = b - 0.055 if i % 2 == 0 else a + 0.055
        L.cylinder('store_pull%d' % i, (17.263, y, 1.0), (17.256, y, 1.0), 0.024, 'steel_satin', W, 20)
        L.cylinder('store_pull_in%d' % i, (17.2565, y, 1.0), (17.2555, y, 1.0), 0.015, 'steel_black', W, 16)
    # On the plot's side: rain pipe, outdoor tap and the meter box.
    L.tube('east_pipe', [(19.225, 8.35, 2.40), (19.225, 8.35, G)], 0.024, 'site_sheet', W)
    for h in (0.5, 1.9):
        L.box('east_pipe_clip%.1f' % h, (19.178, 8.318, h), (19.254, 8.382, h + 0.02), 'site_galv', W, 0.001)
    L.box('east_meter', (19.181, 11.15, 1.35), (19.29, 11.5, 1.85), 'neighbour_grey', W, 0.008, 2)
    L.tube('east_meter_pipe', [(19.23, 11.32, 1.35), (19.23, 11.32, G)], 0.014, 'site_galv', W)


# ---------------------------------------------------------------- gate and car port
def gate():
    w = 'Site/Gate'
    x0, x1, y = 12.0, 13.10, 0.45
    L.boxes('gate_frame', [((x0, y - 0.03, G), (x0 + 0.045, y + 0.09, TOP)), ((x1 - 0.045, y - 0.03, G), (x1, y + 0.09, TOP)),
                           ((x0 + 0.045, y - 0.03, 2.12), (x1 - 0.045, y + 0.09, TOP))], 'steel_black', w, 0.002)
    # A rebate behind the leaf, so that no daylight shows round it.
    L.boxes('gate_stop', [((x0 + 0.04, y + 0.052, G), (x0 + 0.075, y + 0.088, 2.13)), ((x1 - 0.075, y + 0.052, G), (x1 - 0.04, y + 0.088, 2.13)),
                          ((x0 + 0.04, y + 0.052, 2.095), (x1 - 0.04, y + 0.088, 2.13)), ((x0 + 0.04, y + 0.052, G), (x1 - 0.04, y + 0.088, G + 0.03))], 'steel_black', w, 0.001)
    L.box('gate_leaf', (x0 + 0.05, y, G + 0.008), (x1 - 0.05, y + 0.05, 2.115), 'site_gate', w, 0.002)
    L.box('gate_sill', (x0, y - 0.04, G - 0.02), (x1, y + 0.1, G + 0.004), 'steel_black', w, 0.001)
    for d, s in ((y, -1), (y + 0.05, 1)):
        L.tube('gate_pull', [(x0 + 0.14, d, 0.75), (x0 + 0.14, d + s * 0.05, 0.75), (x0 + 0.14, d + s * 0.05, 1.25), (x0 + 0.14, d, 1.25)], 0.009,
               'steel_satin', w, fillet=0.02)
    L.box('gate_lock', (x0 + 0.105, y - 0.012, 0.98), (x0 + 0.175, y + 0.001, 1.12), 'plastic_black', w, 0.004, 2)
    # The leaf, its pulls and lock swing together into the passage when someone walks up to it (the web viewer's doors).
    mark_gate()
    # Meter door and bell in the curved wall, each in a flat field of the concrete.
    cx, cy = CURVE

    def on_curve(deg, items):
        a = math.radians(deg)
        m = Matrix.Translation((cx + 3.3 * math.cos(a), cy + 3.3 * math.sin(a), 0)) @ Matrix.Rotation(a, 4, 'Z')
        for name, lo, hi, finish, bevel in items:  # x outwards, y along the wall
            L.box(name, lo, hi, finish, w, bevel).matrix_world = m

    on_curve(-14, [('meter_field', (-0.10, -0.33, 0.22), (0.012, 0.33, 1.78), 'site_concrete', 0.002),
                   ('meter_gap', (0.0, -0.275, 0.275), (0.0125, 0.275, 1.725), 'rubber', 0),
                   ('meter_door', (0.0, -0.27, 0.28), (0.017, 0.27, 1.60), 'site_store', 0.0015),
                   ('letter_slot', (0.0, -0.27, 1.605), (0.016, 0.27, 1.72), 'site_gate', 0.0015),
                   ('meter_lock', (0.016, -0.235, 0.95), (0.021, -0.205, 1.0), 'steel_satin', 0.002)])
    on_curve(-2.5, [('bell_field', (-0.1, -0.09, 1.16), (0.008, 0.09, 1.54), 'site_concrete', 0.002),
                    ('bell', (0.0, -0.055, 1.2), (0.026, 0.055, 1.5), 'plastic_black', 0.004)])


def mark_gate():
    for o in bpy.data.objects:
        if o.name.split('.')[0] in ('gate_leaf', 'gate_pull', 'gate_lock'):
            o['door'], o['swing'] = 'gate', 1


def car_port():
    s, w = 'Site/Shutter', 'Site/Port'
    x0, x1, y = 13.50, 18.68, 0.12
    z0, z1 = G + 0.02, 2.30
    L.box('shutter_back', (x0 + 0.006, y + 0.012, z0), (x1 - 0.006, y + 0.017, z1 + 0.004), 'rubber', s, 0)
    mid = (x0 + x1) / 2
    h = (z1 - z0 - 0.05) / 5
    for i in range(5):
        for a, b in ((x0 + 0.012, mid - 0.002), (mid + 0.002, x1 - 0.012)):
            a0 = z0 + 0.05 + i * h
            L.box('shutter%d' % i, (a, y - 0.012, a0 + 0.004), (b, y + 0.015, a0 + h - 0.004), 'shutter_white', s, 0.003, 2)
    for i in range(5):  # the same panels from inside, with their hinges and stiffeners
        a0 = z0 + 0.05 + i * h
        L.box('shutter_in%d' % i, (x0 + 0.008, y + 0.0172, a0 + 0.003), (x1 - 0.008, y + 0.042, a0 + h - 0.003), 'shutter_white', s, 0.003)
        L.boxes('shutter_rib%d' % i, [((x, y + 0.042, a0 + 0.02), (x + 0.05, y + 0.052, a0 + h - 0.02)) for x in (x0 + 0.02, mid - 1.3, mid - 0.025, mid + 1.25, x1 - 0.07)], 'site_galv', s, 0.001)
    L.box('shutter_seal', (x0 + 0.01, y - 0.014, G + 0.001), (x1 - 0.01, y + 0.03, z0 + 0.052), 'steel_black', s, 0.003)
    L.boxes('port_jambs', [((13.455, y - 0.03, G), (13.505, y + 0.09, TOP)), ((18.675, y - 0.03, G), (18.725, y + 0.09, TOP)),
                           ((13.505, y - 0.02, 2.305), (18.675, y + 0.09, 2.334)), ((13.505, y + 0.056, 2.23), (18.675, y + 0.09, 2.306)),
                           ((13.504, y + 0.056, G), (13.54, y + 0.09, 2.24)), ((18.64, y + 0.056, G), (18.676, y + 0.09, 2.24))], 'steel_black', w, 0.002)
    # Overhead: the tracks the shutter runs back in, its shaft and springs, and the angles that carry them.
    for x in (13.56, 18.62):
        L.tube('port_track%d' % x, [(x, 0.22, G + 0.1), (x, 0.22, 2.02), (x, 0.42, 2.22), (x, 3.0, 2.22)], 0.017, 'site_galv', w, fillet=0.12)
    L.cylinder('port_shaft', (13.55, 0.42, 2.25), (18.63, 0.42, 2.25), 0.013, 'site_galv', w, 12)
    for x in (14.9, 16.6):
        L.cylinder('port_spring%d' % x, (x, 0.42, 2.25), (x + 0.75, 0.42, 2.25), 0.033, 'steel_black', w, 16)
    L.boxes('port_angles', [((13.47, v, 2.245), (18.71, v + 0.04, 2.285)) for v in (1.3, 2.15, 3.0, 4.1, 5.0)]
            + [((u, 1.3, 2.287), (u + 0.04, 5.04, 2.327)) for u in (13.9, 15.1, 16.3, 17.5, 18.2)], 'site_galv', w, 0.002)
    # Bay lines, worn a little; numbers on flat fields in the flutes (7:15).
    z = G + 0.0015
    for a, b, c, d in ((13.62, 1.05, 18.56, 1.12), (13.62, 1.12, 13.69, 6.1), (16.055, 1.12, 16.125, 6.1), (18.49, 1.12, 18.56, 6.1)):
        L.box('bay_line', (a, b, G), (c, d, z), 'road_white', w, 0)
    for n, x, v, turn in (('1', 13.462, 3.5, 90), ('2', 18.718, 6.75, -90)):
        o = 0.012 if turn > 0 else -0.012
        L.box('number_field' + n, (min(x - o * 3, x + o / 6), v - 0.22, 0.95), (max(x - o * 3, x + o / 6), v + 0.22, 1.39), 'site_concrete', w, 0.002)
        numeral(n, (x + o / 4, v, 1.06), turn, w)
    # The canopy between gate and entrance: folded steel on the house, a round post on the court wall.
    L.box('canopy', (10.95, 5.225, 2.25), (13.62, 8.40, 2.33), 'site_canopy', w, 0.004)
    L.cylinder('canopy_post', (13.50, 8.23, COURT_TOP), (13.50, 8.23, 2.252), 0.045, 'site_steel', w)


def numeral(text, at, turn, where):
    c = bpy.data.curves.new('numeral', 'FONT')
    c.body, c.size, c.align_x, c.extrude = text, 0.32, 'CENTER', 0.0004
    o = bpy.data.objects.new('numeral', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    mesh.materials.clear()
    mesh.materials.append(mats.mat('plastic_black'))
    n = L.link(bpy.data.objects.new('numeral' + text, mesh), where)
    n.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')


# ---------------------------------------------------------------- floors outdoors
def paving():
    w = 'Site/Paving'
    # Two pours that meet at a sawn joint: slate grey in front and under the house (0:20, 8:40), paler in the court.
    drive = [(12.0, 0.2), (12.34, -0.7), (12.36, -1.7), (12.05, -2.7), (11.45, -3.55), (10.5, PATH_N), (19.2, PATH_N), (19.2, SOUTH + 0.05), (18.95, SOUTH + 0.05),
             (18.95, 5.22), (12.0, 5.22)]
    inner = [(18.95, 5.22), (18.95, 8.2), (13.5, 8.2), (13.5, 8.375), (12.45, 8.375), (12.45, 10.94), (10.60, 10.94), (10.60, 6.10), (9.95, 6.10), (9.95, 5.21), (12.0, 5.21),
             (12.0, 5.22)]
    L.prism('drive', drive, G - 0.12, G, 'site_drive', w)
    L.prism('court_floor', inner, G - 0.12, G, 'site_floor', w)
    # Cuts sawn into the slab.
    cuts = [((12.3, -0.10), (18.9, -0.10)), ((13.45, -3.5), (13.45, PATH_N)), ((16.09, -0.1), (16.09, PATH_N)), ((12.0, 5.22), (18.7, 5.22)),
            ((10.6, 8.2), (12.45, 8.2))]
    L.boxes('drive_cuts', [((min(a[0], b[0]) - 0.002, min(a[1], b[1]) - 0.002, G - 0.01), (max(a[0], b[0]) + 0.002, max(a[1], b[1]) + 0.002, G + 0.0006))
                           for a, b in cuts], 'steel_black', w, 0)
    # Crushed stone round the house, sand beyond.
    lot = lambda x, y: ~((x > 0.4) & (x < 17.9) & (y > -0.4) & (y < 14.6)) & ~((x > 0.4) & (x < 18.8) & (y < 8)) & ~((x > 10.2) & (x < 19.0) & (y < SOUTH + 0.2))
    tone = lambda x, y: np.repeat((0.95 + 0.4 * P.noise(x, y, 2.3, 3))[:, None], 3, 1)
    P.ground('lot', ((-2.2, PATH_N), (21.9, 16.4)), 0.35, 'site_lot', w, lambda x, y: G - 0.02 + 0.02 * P.noise(x, y, 1.5, 4) - 0.16 * np.clip((x - 21.2) / 0.6, 0, 1), tone, lot)
    r = np.random.default_rng(5)
    east = P.strewn(r, ((19.22, PATH_N), (21.7, 16.0)), lambda x, y: x < 21.5 + 0.3 * np.sin(y * 1.7), 420)
    P.stones('lot_stones', np.column_stack([east, np.full(len(east), G - 0.004)]), r.uniform(0.018, 0.045, len(east)), 'site_rock', w, 6,
             ((0.42, 0.43, 0.45), (0.95, 0.95, 0.97)))


def pavers(name, rows, seed):
    """rows: (x0, x1, y0, y1); each is cut into slabs about a metre long."""
    rnd = random.Random(seed)
    items = []
    for x0, x1, y0, y1 in rows:
        n = max(1, round((x1 - x0) / rnd.uniform(0.95, 1.25)))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            t = rnd.uniform(0.80, 1.08)
            dz = rnd.uniform(-0.0015, 0.0015)
            items.append(((a + 0.0015, y0, G - 0.05), (b - 0.0015, y1, G + 0.012 + dz), 0, (t, t * 0.995, t * 0.98)))
    return L.boxes(name, items, 'site_paver', 'Site/Paving', 0.003, 2)


def entrance_court():
    w = 'Site/Court'
    west = [(9.55, 10.585, 7.00, 7.50), (9.15, 10.585, 7.60, 8.10), (8.95, 10.585, 8.20, 8.70), (9.10, 10.585, 8.80, 9.30), (9.35, 10.585, 9.40, 9.90)]
    east = [(12.465, 16.95, 9.02, 9.49), (12.465, 17.0, 9.59, 10.06), (12.465, 16.6, 10.16, 10.63), (15.75, 17.1, 8.46, 8.92)]
    rows = west + east
    pavers('court_pavers', rows, 4)
    free = lambda x, y, m=0.0: ~np.any([(x > a - m) & (x < b + m) & (y > c - m) & (y < d + m) for a, b, c, d in rows], axis=0) & ~(
        (x > 9.95 - m) & (x < 12.45 + m) & ((y < 6.1 + m) | (x > 10.6 - m))) & (y > 5.28) & (y < 10.91) & ((x < 10.6) | ((y > 8.37) & (x > 12.45) & (x < 17.28)))
    L.box('court_bed_w', (8.26, 5.2, G - 0.3), (10.62, 10.93, G - 0.03), 'gravel_ground_black', w, 0)
    L.box('court_bed_e', (12.43, 8.3, G - 0.3), (17.31, 10.93, G - 0.03), 'gravel_ground_black', w, 0)
    r = np.random.default_rng(8)
    pts = np.concatenate([P.strewn(r, ((8.3, 5.28), (10.6, 10.9)), free, 5200), P.strewn(r, ((12.46, 8.37), (17.28, 10.9)), free, 5200),
                          P.strewn(r, ((8.3, 5.28), (17.28, 10.9)), free, 1500)])
    z = G - 0.028 + r.uniform(0, 0.010, len(pts)) + 0.02 * P.noise(pts[:, 0], pts[:, 1], 0.8, 2)
    P.stones('court_gravel', np.column_stack([pts, z]), r.gamma(9, 0.0021, len(pts)).clip(0.010, 0.036), 'site_black_stone', w, 9,
             ((0.6, 0.61, 0.65), (2.5, 2.5, 2.6)), P.rubble(12, 3, 9, 0.7), 0.6)
    # A few fallen leaves: the gardener came yesterday, the wind this morning.
    few = P.strewn(r, ((8.3, 5.3), (17.2, 10.9)), lambda x, y: free(x, y) & (P.noise(x, y, 0.7, 5) > 0.40), 60)
    n = len(few)
    P.leaves('court_litter', np.column_stack([few, np.full(n, G - 0.004)]), np.column_stack([r.normal(0, 1, (n, 2)), r.normal(0, 0.12, n)]),
             np.column_stack([r.normal(0, 0.3, (n, 2)), np.ones(n)]), r.uniform(0.022, 0.052, n),
             P.hues(r, n, (0.30, 0.085, 0.02), (0.62, 0.27, 0.06), 0.25), w)
    # Boulders by the stair window (7:50), half sunk.
    rock('court_rock1', 'rock_moss_set_01', 'rock03', (8.92, 5.78), 0.62, 20, 0.2, w, tone='#c6b696')
    rock('court_rock2', 'rock_moss_set_02', 'rock08', (9.05, 6.72), 0.80, 70, 0.25, w, tone='#d2c2a4')
    rock('court_rock3', 'rock_moss_set_02', 'rock12', (9.62, 6.42), 0.44, 200, 0.25, w, tone='#d2c2a4')
    rock('court_rock4', 'rock_moss_set_01', 'rock06', (8.72, 10.30), 0.5, 110, 0.25, w, tone='#d2c2a4')
    rock('court_rock5', 'rock_moss_set_02', 'rock09', (13.35, 8.66), 0.42, 10, 0.25, w, tone='#d2c2a4')
    g = G - 0.02
    p = 'Site/Planting'
    P.nandina('nandina1', (9.72, 6.78 - 0.9, g), p, 1, 1.15, 10)
    P.nandina('nandina2', (8.64, 7.10, g), p, 2, 0.85, 6, 1.0)
    P.nandina('nandina3', (8.55, 6.32, g), p, 3, 0.8, 6, 1.0)
    P.nandina('nandina4', (8.50, 9.72, g), p, 4, 0.75, 6, 0.6)
    P.nandina('nandina5', (14.35, 8.68, g), p, 5, 0.8, 7, 0.7)
    for i, (x, y, s) in enumerate(((8.62, 7.45, 0.46), (8.58, 8.25, 0.42), (8.66, 9.1, 0.36), (9.5, 10.45, 0.40), (8.48, 5.5, 0.34), (9.28, 6.18, 0.18),
                                   (9.45, 6.95, 0.16), (12.9, 8.62, 0.26))):
        P.fern('fern%d' % i, (x, y, g), p, 20 + i, 9 if s > 0.2 else 5, s)
    for i, (x, y, s) in enumerate(((12.72, 8.72, 0.30), (13.05, 8.82, 0.24), (12.75, 10.78, 0.26), (16.9, 8.6, 0.24), (9.95, 10.65, 0.28), (16.2, 10.78, 0.22))):
        P.tussock('sedge%d' % i, (x, y, g), p, 40 + i, 200, s, dry=0.3)
    box = ((8.5, 17.25), (5.5, 10.95))
    young = dict(low=(0.11, 0.21, 0.04), high=(0.22, 0.33, 0.07), size=0.029)
    P.tree('court_tree1', (16.70, 10.42, g), P.THIN, p, 11, 3.5, 5, 0.10, 0.014, 0.10, ((16.3, 17.25), (9.9, 10.95)), share=0.6, **young)
    # By the car port's wall, beside 'court_door' and not before it: nothing hides the stair window.
    P.tree('court_tree2', (15.62, 8.58, g), dict(P.THIN, start=(0.5, 0.2)), p, 12, 3.8, 4, 0.07, 0.014, 0.06, ((15.2, 16.5), (8.4, 9.2)), share=0.6, **young)
    P.tree('court_tree3', (9.0, 10.38, g), P.THIN, p, 13, 3.5, 5, 0.08, 0.018, 0.13, ((8.5, 10.6), (9.6, 10.75)), low=(0.14, 0.25, 0.03), high=(0.30, 0.40, 0.06), share=0.8)


def rock(name, key, part, at, size, turn, sunk, where, tone=None, z=G):
    """One scanned stone, scaled so that its longest side is `size`, the `sunk` share of it below ground."""
    part = next(p for p in L.asset_parts(key) if p.endswith(part))
    o = bpy.data.objects[part]
    s = size / max(o.dimensions)
    tag = part + (tone or '')
    if tone and tag not in bpy.data.objects:
        c = bpy.data.objects.new(tag, o.data.copy())
        c.matrix_world = o.matrix_world
        c.data.materials[0] = retoned(o.data.materials[0], tone)
        L._loaded[key + ':*'].append(c)
    e = L.place(key, (at[0], at[1], z - sunk * o.dimensions.z * s), where, turn, s, tag if tone else part, center=True)
    e.name = name
    return e


_tones = {}


def retoned(m, tone):
    """A copy of a scan's finish with its hue given up for another: grey quarry stone from brown rock."""
    key = m.name + tone
    if key in _tones and _tones[key] in bpy.data.materials:
        return bpy.data.materials[_tones[key]]
    c = m.copy()
    c.name = key
    _tones[key] = c.name
    nodes, join = c.node_tree.nodes, c.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    old = shader.inputs['Base Color'].links[0].from_socket
    luma = nodes.new('ShaderNodeRGBToBW')
    join.new(old, luma.inputs['Color'])
    k = nodes.new('ShaderNodeVectorMath')
    k.operation = 'SCALE'
    k.inputs[0].default_value = [v * 1.85 for v in mats.srgb(tone)]
    soft = nodes.new('ShaderNodeMath')  # the scans' moss and shade are near black: lifted, as on clean stone
    soft.operation, soft.inputs[1].default_value = 'POWER', 0.6
    join.new(luma.outputs['Val'], soft.inputs[0])
    join.new(soft.outputs[0], k.inputs['Scale'])
    mix = nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['Factor'].default_value = 0.8
    join.new(old, mix.inputs[6])
    join.new(k.outputs['Vector'], mix.inputs[7])
    join.new(mix.outputs[2], shader.inputs['Base Color'])
    return c


# ---------------------------------------------------------------- gardens
BROWN = [('rock_moss_set_01', 'rock01'), ('rock_moss_set_01', 'rock02'), ('rock_moss_set_01', 'rock03'), ('rock_moss_set_01', 'rock05'),
         ('rock_moss_set_01', 'rock06'), ('rock_moss_set_02', 'rock07'), ('rock_moss_set_02', 'rock08'), ('rock_moss_set_02', 'rock09'),
         ('rock_moss_set_02', 'rock11'), ('rock_moss_set_02', 'rock12')]


def front_yard():
    w, p = 'Site/Front', 'Site/Planting'
    cx, cy = CURVE
    inside = lambda x, y, m=0.0: (x > 0.2 + m) & (y > SOUTH + 0.2 + m) & (y < -0.01) & (
        (x < cx) | (np.hypot(x - cx, np.minimum(0, y - cy)) < 3.1 - m))
    # Deck: boards laid from the house outwards (12:30), on bearers.
    x0, x1, y0, y1, top = 4.62, 11.22, -1.82, -0.015, -0.025
    rnd = random.Random(3)
    n = round((x1 - x0) / 0.125)
    step = (x1 - x0) / n
    items = []
    for i in range(n):
        t, warm = rnd.uniform(0.80, 1.12), rnd.gauss(0, 0.02)
        a = x0 + i * step
        items.append(((a + 0.0025, y0 - rnd.uniform(0, 0.004), top - 0.025), (a + step - 0.0025, y1, top + rnd.uniform(-0.001, 0.001)), 0, (t + warm, t, t - warm)))
    deck = L.boxes('deck', items, 'site_deck', w, 0.003, 2)
    _grain_along_y(deck, 9)
    L.boxes('deck_bearers', [((x0 + 0.03, v, G - 0.03), (x1 - 0.03, v + 0.06, top - 0.026)) for v in (y0 + 0.02, -1.2, -0.65, -0.09)], 'walnut_dark', w, 0)
    L.boxes('deck_edge', [((x0, y0 - 0.022, G - 0.02), (x1, y0 - 0.005, top - 0.026)), ((x0 - 0.02, y0, G - 0.02), (x0 - 0.002, y1, top - 0.004))], 'site_deck', w, 0.002)
    # Fine gravel between deck and shrub, a planted bed of moss and stone along the wall.
    bed = lambda x, y: np.where(x < 4.4, -2.35 + 0.35 * np.sin(x * 1.4 + 0.5), -1.80 + 0.06 * np.sin(x * 2.1))
    bump = lambda x, y: G - 0.03 + (0.02 + 0.13 * P.noise(x, y, 0.9, 6)) * np.clip((bed(x, y) - y) / 0.5, 0, 1)

    moss = lambda x, y: np.clip((P.noise(x, y, 0.42, 14) - 0.47) * 8, 0, 1)

    def mossy(x, y):
        t = moss(x, y)[:, None]  # moss in cushions, bare brown earth between
        return (np.array((1.55, 1.24, 1.55)) * (1 - t) + np.array((1.65, 1.70, 1.0)) * t) * (0.62 + 0.76 * P.noise(x, y, 0.16, 2))[:, None]

    P.ground('front_bed', ((0.19, SOUTH + 0.19), (12.0, 0.0)), 0.05, 'site_moss', w, bump, mossy, lambda x, y: inside(x, y, -0.04) & (y < bed(x, y) + 0.04))
    P.ground('front_gravel', ((0.19, SOUTH + 0.19), (12.0, 0.0)), 0.2, 'site_pea', w, G - 0.018, None, lambda x, y: inside(x, y, -0.04) & (y > bed(x, y) - 0.25))
    r = np.random.default_rng(21)
    pea = P.strewn(r, ((0.2, -3.2), (4.62, -0.01)), lambda x, y: y > bed(x, y), 2600)
    P.stones('front_pea', np.column_stack([pea, np.full(len(pea), G - 0.014)]), r.uniform(0.008, 0.019, len(pea)), 'site_rock', w, 22,
             ((1.0, 0.82, 0.62), (1.75, 1.6, 1.4)), P.rubble(8, 5, 10, 0.7), 0.5)
    # Moss has a pile: tiny blades, without which it looks painted on. And last year's leaves lie about.
    q = np.random.default_rng(24)
    in_bed = lambda x, y: inside(x, y, 0.02) & (y < bed(x, y))
    at = P.strewn(q, ((0.2, -3.25), (12, -1.6)), lambda x, y: in_bed(x, y) & (moss(x, y) > q.random(len(x))), 5200)
    n = len(at)
    pile = P.leaves('front_moss', np.column_stack([at, bump(*at.T) - 0.002]), np.column_stack([q.normal(0, 0.6, (n, 2)), np.ones(n)]), q.normal(0, 1, (n, 3)),
                    q.uniform(0.010, 0.024, n), P.hues(q, n, (0.20, 0.21, 0.04), (0.44, 0.42, 0.10), 0.2), w, P.small_blade(0.7))
    few = P.strewn(q, ((0.2, -3.3), (12, -1.6)), lambda x, y: in_bed(x, y) & (P.noise(x, y, 0.8, 25) > 0.42), 75)
    n = len(few)
    pile += P.leaves('front_litter', np.column_stack([few, bump(*few.T) + 0.012]), np.column_stack([q.normal(0, 1, (n, 2)), q.normal(0, 0.2, n)]),
                     np.column_stack([q.normal(0, 0.35, (n, 2)), np.ones(n)]), q.uniform(0.02, 0.048, n), P.hues(q, n, (0.22, 0.12, 0.05), (0.50, 0.33, 0.16), 0.2), w)
    for o in pile:
        o['web'] = 'skip'
    chips = P.strewn(r, ((0.2, -3.3), (12, -1.7)), lambda x, y: inside(x, y, 0.03) & (y < bed(x, y)) & (P.noise(x, y, 0.45, 9) > 0.56), 260)
    P.stones('front_chips', np.column_stack([chips, bump(chips[:, 0], chips[:, 1]) + 0.005]), r.gamma(4, 0.013, len(chips)).clip(0.02, 0.12), 'site_rock', w, 23,
             ((0.66, 0.53, 0.38), (1.08, 0.92, 0.72)), P.rubble(10, 6, 11, 0.6, 0.05), 0.4)
    # The larger stones, in an uneven double row along the edge of the bed.
    x = 0.45
    i = 0
    lamp = ((7.0, -2.15), (8.55, -2.2), (10.2, -2.0), (2.5, -2.4))
    clear = lambda u, v, d: all(math.hypot(u - a, v - b) > d for a, b in lamp)
    while x < 11.1:
        size = rnd.uniform(0.20, 0.46)
        y = float(bed(np.array(x), 0)) - 0.12 - size * 0.35 - abs(rnd.gauss(0, 0.16))
        if inside(np.array(x), np.array(y), 0.12) and clear(x, y, 0.1 + size / 2):
            rock('front_rock%d' % i, *rnd.choice(BROWN), (x, y), size, rnd.uniform(0, 360), 0.22, w, rnd.choice(('#f4dcb2', '#ead2a8', '#eadcc2')), z=G + 0.02)
        for _ in range(5):
            s2 = rnd.uniform(0.12, 0.30)
            u, v = x + rnd.uniform(-0.2, 0.2), -3.1 + abs(rnd.gauss(0, 0.34))
            if inside(np.array(u), np.array(v), 0.14) and v < float(bed(np.array(u), 0)) - 0.15 and clear(u, v, 0.1 + s2 / 2):
                rock('front_stone%d_%d' % (i, _), *rnd.choice(BROWN), (u, v), s2, rnd.uniform(0, 360), 0.2, w, rnd.choice(('#f4dcb2', '#ead2a8', '#eadcc2')), z=float(bump(np.array([u]), np.array([v]))[0]))
        x += size * 0.8 + rnd.uniform(0.02, 0.22)
        i += 1
    for i, (x, y, s) in enumerate(((4.9, -2.15, 0.22), (5.75, -2.5, 0.28), (6.5, -2.05, 0.18), (7.6, -2.6, 0.25), (8.9, -2.12, 0.2), (9.7, -2.5, 0.26), (10.6, -2.0, 0.2),
                                   (3.4, -2.75, 0.26), (2.9, -2.5, 0.18))):
        (P.tussock if i % 2 else P.fern)('front_low%d' % i, (x, y, float(bump(np.array([x]), np.array([y]))[0]) - 0.01), p, 60 + i, **(dict(length=s) if i % 2 else dict(reach=s, fronds=7)))
    for i, (x, y, h) in enumerate(((3.2, -2.95, 0.5), (4.1, -2.75, 0.42), (5.5, -2.95, 0.62), (6.15, -2.9, 0.36), (7.55, -3.0, 0.55), (9.15, -2.95, 0.6), (9.95, -2.75, 0.4), (10.9, -1.5, 0.45),
                                   (2.55, -3.0, 0.45), (8.0, -2.2, 0.28))):
        dark = i % 3 == 0
        P.tree('front_sub%d' % i, (x, y, float(bump(np.array([x]), np.array([y]))[0])), dict(P.BUSH, n=(6, 4), ratio=(0.42, 0.5), gap=0.022, leaf=0.03), p, 150 + i, h, 9, 0.07, 0.006, 0.5,
               ((0.4, 11.5), (-3.12, -0.5)), low=(0.07, 0.15, 0.025) if dark else (0.14, 0.24, 0.03), high=(0.16, 0.28, 0.05) if dark else (0.32, 0.42, 0.07), parts=1, light=True)
    # Trees: three slim pale stems (0:38), one round shrub at the west end, a loose one half way.
    spring = dict(low=(0.15, 0.26, 0.03), high=(0.34, 0.46, 0.07))
    for i, (x, y, h) in enumerate(((6.85, -2.45, 5.7), (8.35, -2.55, 5.4), (10.45, -2.05, 5.3))):
        P.tree('birch%d' % i, (x, y, G), P.BIRCH, p, 70 + i, h, 1, 0, 0.036, 0.04, ((0.5, 11.4), (-3.1, -0.35)), 'bark_pale', share=0.9, light=True, **spring)
    P.dome('round_shrub', (1.28, -2.42, G), (0.94, 0.80, 0.86), 2.92, p, 75)  # 0:38: a light green dome, a third of it above the wall
    P.tree('loose_shrub', (4.75, -2.6, G), P.THIN, p, 76, 2.5, 6, 0.1, 0.014, 0.3, ((0.5, 11.4), (-3.1, -0.4)), share=1.0, **dict(spring, high=(0.42, 0.52, 0.09)))
    chair('chair1', (7.25, -0.98), 200)
    chair('chair2', (8.55, -1.02), 158)


def _grain_along_y(o, seed):
    """Boards: turns the wood's grain (along v) with them and gives each its own piece of it."""
    rnd = random.Random(seed)
    uv = o.data.uv_layers['uv'].data
    shift = {}
    for f in o.data.polygons:
        k = round(f.center.x / 0.0627) // 2
        a, b = shift.setdefault(k, (rnd.uniform(0, 9), rnd.uniform(0, 9)))
        for i in f.loop_indices:
            c = o.data.vertices[o.data.loops[i].vertex_index].co
            uv[i].uv = (c.x + c.z + a, c.y + b)


def chair(name, at, turn):
    """A garden armchair: a bent tube either side, flat bars for seat and back. Faces -y before turning."""
    w, m = 'Site/Front', 'lacquer_green'
    top = -0.025
    mat = Matrix.Translation((at[0], at[1], top)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    made = []
    for s in (-1, 1):
        x = s * 0.29
        made.append(L.tube(name + '_side', [(x, -0.27, 0.0), (x, -0.27, 0.64), (x, 0.22, 0.64)], 0.0125, m, w, fillet=0.06))
        made.append(L.tube(name + '_rear', [(x, 0.36, 0.0), (x, 0.20, 0.42), (x, 0.30, 0.86)], 0.0125, m, w, fillet=0.10))
        made.append(L.tube(name + '_rail', [(x, -0.27, 0.40), (x, 0.205, 0.385)], 0.0105, m, w))
        for y, z in ((-0.27, 0), (0.36, 0)):
            made.append(L.cylinder(name + '_foot', (x, y, 0), (x, y, 0.012), 0.016, 'plastic_black', w, 12))
    made.append(L.tube(name + '_top', [(-0.29, 0.295, 0.84), (0.29, 0.295, 0.84)], 0.0105, m, w))
    made.append(L.tube(name + '_front', [(-0.29, -0.262, 0.385), (0.29, -0.262, 0.385)], 0.0105, m, w))
    made.append(L.tube(name + '_cross', [(-0.29, 0.22, 0.37), (0.29, 0.22, 0.37)], 0.0105, m, w))
    # Each bar runs from the front rail back over the seat and up the back.
    n = 9
    for i in range(n):
        x = -0.245 + 0.49 * i / (n - 1)
        path = [(-0.275, 0.392), (-0.20, 0.408), (-0.05, 0.392), (0.12, 0.385), (0.195, 0.41), (0.235, 0.50), (0.27, 0.68), (0.293, 0.852)]
        pts = [Vector((x, a, b)) for a, b in path]
        pts = L.round_corners(pts, 0.05, steps=3)
        V, F = [], []
        for k, q in enumerate(pts):
            d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
            nrm = Vector((0, -d.z, d.y)) * 0.0025
            for u, t in ((-0.0155, 1), (0.0155, 1), (0.0155, -1), (-0.0155, -1)):
                V.append(tuple(q + nrm * t + Vector((u, 0, 0))))
            if k:
                a = 4 * k - 4
                F += [(a + j, a + (j + 1) % 4, a + 4 + (j + 1) % 4, a + 4 + j) for j in range(4)]
        F += [(0, 1, 2, 3), (4 * len(pts) - 4, 4 * len(pts) - 1, 4 * len(pts) - 2, 4 * len(pts) - 3)]
        made.append(P.raw(name + '_bar%d' % i, V, [np.array(F)], m, w, smooth=False))
    for o in made:
        o.matrix_world = mat


def back_garden():
    w, p = 'Site/Back', 'Site/Planting'
    x0, x1, y0, y1 = 0.2, 5.04, 5.76, 14.40
    # The stones lie in low heaps, falling to the windows.
    hill = lambda x, y: G - 0.07 + 0.30 * P.noise(x, y, 1.9, 11, 3) * np.clip((x1 - 0.15 - x) / 1.2, 0, 1) * np.clip((y - y0 - 0.05) / 1.0, 0.15, 1)
    P.ground('back_ground', ((x0 - 0.02, y0 - 0.02), (x1, y1 + 0.02)), 0.12, 'gravel_ground_grey', w, hill,
             lambda x, y: np.repeat((0.35 + 0.5 * P.noise(x, y, 0.7, 12))[:, None], 3, 1) * np.array([0.98, 1, 0.98]))
    r = np.random.default_rng(31)
    inside = lambda x, y, m=0.03: (x > x0 + m) & (x < x1 - m) & (y > y0 + m) & (y < y1 - m)
    grey = ((0.60, 0.62, 0.63), (1.45, 1.46, 1.44))
    small = P.strewn(r, ((x0, y0), (x1, y1)), inside, 420)
    P.stones('back_small', np.column_stack([small, hill(*small.T) + 0.012]), r.uniform(0.03, 0.08, len(small)), 'site_rock', w, 32, grey, P.rubble(10, 7, 10, 0.6), 0.5)
    mid = np.concatenate([P.strewn(r, ((x0, y0), (x1, y1)), lambda x, y: inside(x, y, 0.1) & (x < 4.75), k) for k in (46, 30)])
    P.stones('back_mid', np.column_stack([mid, hill(*mid.T) + r.uniform(0.03, 0.09, len(mid))]), r.gamma(12, 0.0135, len(mid)).clip(0.09, 0.30), 'site_rock', w, 33, grey,
             P.rubble(14, 8, 12, 0.55, 0.035), 0.42)
    rnd = random.Random(8)
    for i in range(46):
        x, y, s = rnd.uniform(0.5, 4.5), rnd.uniform(6.1, 14.0), rnd.choice((0.24, 0.3, 0.36, 0.5))
        if min(math.hypot(x - a, y - b) for a, b in ((1.9, 8.1), (3.0, 8.5), (1.8, 10.5), (3.0, 12.2), (2.7, 13.6))) < 0.1 + s / 2:
            continue
        rock('back_rock%d' % i, *rnd.choice(BROWN), (x, y), s, rnd.uniform(0, 360), 0.2, w, rnd.choice(('#a5a8a9', '#cdc7bc')),
             z=float(hill(np.array([x]), np.array([y]))[0]) + 0.03)
    for i in range(16):
        y = 5.95 + i * 0.52 + rnd.uniform(-0.15, 0.15)
        x = rnd.uniform(4.72, 4.92) if i % 3 else rnd.uniform(1.2, 4.4)
        P.tussock('back_sedge%d' % i, (x, y, float(hill(np.array([x]), np.array([y]))[0])), p, 90 + i, 150, rnd.uniform(0.16, 0.30), dry=0.35)
    for i, (x, y, s) in enumerate(((2.4, 6.35, 0.3), (4.2, 7.2, 0.28), (0.7, 8.9, 0.34), (3.9, 10.6, 0.3), (1.0, 12.9, 0.34))):
        P.fern('back_fern%d' % i, (x, y, float(hill(np.array([x]), np.array([y]))[0]) + 0.02), p, 110 + i, 8, s)
    box = ((0.45, 4.75), (6.3, 14.2))
    fresh = dict(low=(0.15, 0.27, 0.03), high=(0.33, 0.46, 0.07))
    for i, (x, y, h, n, lean) in enumerate(((1.55, 7.55, 4.3, 5, 0.26), (3.35, 8.95, 4.9, 4, 0.16), (1.35, 11.0, 4.4, 5, 0.22), (3.35, 12.7, 4.7, 4, 0.2))):
        P.tree('maple%d' % i, (x, y, G), P.MAPLE, p, 81 + i, h, n, 0.15, 0.029, lean, box, light=True, **fresh)


# ---------------------------------------------------------------- street
def worn(name, base):
    """Road paint with the asphalt showing through where the tyres have been."""
    if name in mats._made and mats._made[name].name in bpy.data.materials:
        return mats._made[name]
    m = mats.mat(base).copy()
    m.name = name
    t = m.node_tree
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    shader = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    co = t.nodes.new('ShaderNodeTexCoord')
    no = t.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value, no.inputs['Roughness'].default_value = 9, 9, 0.75
    t.links.new(co.outputs['Object'], no.inputs['Vector'])
    ramp = t.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = 0.40, 0.47
    ramp.inputs['To Min'].default_value = 0.25
    t.links.new(no.outputs['Fac'], ramp.inputs['Value'])
    clear = t.nodes.new('ShaderNodeBsdfTransparent')
    mix = t.nodes.new('ShaderNodeMixShader')
    t.links.new(ramp.outputs['Result'], mix.inputs['Fac'])
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(shader.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs['Surface'])
    mats._made[name] = m
    return m


def flat(name, quads, z, mat, where):
    V = [(x, y, z) for q in quads for x, y in q]
    return P.raw(name, V, [np.arange(len(V)).reshape(-1, 4)], mat, where, np.array(V)[:, :2], smooth=False)


def street():
    w = 'Site/Street'
    x0, x1 = -70, 95
    road = G - 0.13
    k = KERB - 0.18
    tone = lambda x, y: np.repeat((0.80 + 0.30 * P.noise(x, y, 6, 1) + 0.14 * np.exp(-((y - k + 2.2) / 0.5) ** 2) + 0.10 * np.exp(-((y - ROAD_S - 2.4) / 0.6) ** 2))[:, None], 3, 1)
    camber = lambda x, y: road + 0.03 * (1 - ((y - (k + ROAD_S) / 2) / ((k - ROAD_S) / 2)) ** 2)
    P.ground('road', ((x0, ROAD_S), (x1, k)), 0.5, 'site_asphalt', w, camber, tone)
    # Where the cars cross, the kerb is low; one sloping block at either end leads down to it.
    let_down = lambda x: 0.085 * np.clip(np.minimum(x - 10.0, 20.0 - x), 0, 1)
    # Footpaths: the map's v = 0 lies at the kerb, so the sheet is made at the origin and moved.
    for n, y, turn in (('n', KERB, 0), ('s', ROAD_S - 0.18, math.pi)):
        a, b = (x0, x1) if not turn else (-x1, -x0)
        # Where the cars cross, the path is let down to the kerb.
        dip = lambda x, y, on=not turn: G - on * np.clip(1 - y / 0.75, 0, 1) * let_down(x)
        o = P.ground('footpath_' + n, ((a, 0.0), (b, 2.3)), 0.25, 'site_paving', w, dip,
                     lambda x, y: np.repeat((0.86 + 0.28 * P.noise(x, y, 3.1, 2))[:, None], 3, 1))
        o.location, o.rotation_euler = (0, y, 0), (0, 0, turn)
    rnd = random.Random(2)
    for n, a, b, inner in (('n', k, KERB, 1), ('s', ROAD_S - 0.18, ROAD_S, -1)):
        items = []
        x = x0
        while x < x1:
            t = rnd.uniform(0.88, 1.08)
            items.append(((x + 0.003, a, road - 0.2), (x + 0.997, b, G + rnd.uniform(-0.002, 0.002)), 0, (t, t, t)))
            x += 1.0
        o = L.boxes('kerb_' + n, items, 'curb', w, 0.012, 2)
        if n == 'n':
            for v in o.data.vertices:
                if v.co.z > G - 0.05:
                    v.co.z -= float(let_down(v.co.x))
        # Gutter of pale concrete along the kerb.
        g0, g1 = (a - 0.42, a) if n == 'n' else (b, b + 0.42)
        flat('gutter_' + n, [((x0, g0), (x1, g0), (x1, g1), (x0, g1))], road + 0.012, 'curb', w)
    yellow, white = worn('road_yellow_worn', 'road_yellow'), worn('road_white_worn', 'road_white')
    line = lambda y, w2=0.06: ((x0, y - w2), (x1, y - w2), (x1, y + w2), (x0, y + w2))
    flat('lines_yellow', [line(k - 0.62), line(ROAD_S + 0.62)], road + 0.022, yellow, w)
    mid = (k + ROAD_S) / 2
    flat('line_centre', [line(mid)], road + 0.034, yellow, w)

    def mark(pts):  # a thick open line in plan
        out = []
        for a, b in zip(pts, pts[1:]):
            d = Vector((b[0] - a[0], b[1] - a[1]))
            n = Vector((-d.y, d.x)).normalized() * 0.11
            out.append(((a[0] - n.x, a[1] - n.y), (b[0] - n.x, b[1] - n.y), (b[0] + n.x, b[1] + n.y), (a[0] + n.x, a[1] + n.y)))
        return out

    tri = []
    for x, y, s in ((17.5, k - 1.95, 1), (24.5, k - 1.95, 1), (21.0, ROAD_S + 1.95, -1), (28, ROAD_S + 1.95, -1)):  # "hump ahead"
        tri += mark([(x - s * 1.7, y - 0.75), (x + s * 1.7, y), (x - s * 1.7, y + 0.75), (x - s * 1.7, y - 0.75)])
    flat('marks', tri, road + 0.036, white, w)
    # Manholes and a drain in the gutter.
    L.cylinder('manhole', (6.2, -9.0, road), (6.2, -9.0, road + 0.034), 0.33, 'site_manhole', w, 40)
    L.boxes('manhole_grip', [((6.2 + dx - 0.10, -9.0 + dy - 0.012, road + 0.0338), (6.2 + dx + 0.10, -9.0 + dy + 0.012, road + 0.0365)) for dx in (-0.12, 0.12) for dy in (-0.16, -0.08, 0, 0.08, 0.16)], 'site_manhole', w, 0)
    # Sealed cracks: the road is some years older than the houses.
    rc = random.Random(19)
    cracks = []
    for x, y, a, n in ((2.5, -8.0, 0.15, 26), (13.0, -11.6, -0.1, 34), (24.0, -8.4, 1.45, 12), (-8, -10.8, 0.05, 30), (30.5, -11.8, 0.2, 24)):
        for _ in range(n):
            b = a + rc.gauss(0, 0.45)
            u, v = x + 0.22 * math.cos(b), y + 0.22 * math.sin(b)
            t = rc.uniform(0.004, 0.011)
            if ROAD_S + 0.8 < v < k - 0.8:
                cracks.append(((x + t * math.sin(b), y - t * math.cos(b)), (u + t * math.sin(b), v - t * math.cos(b)), (u - t * math.sin(b), v + t * math.cos(b)), (x - t * math.sin(b), y + t * math.cos(b))))
            x, y = u, v
    flat('road_cracks', cracks, road + 0.032, 'site_tar', w)
    L.boxes('drain', [((9.0 + 0.04 * i, k - 0.40, road), (9.0 + 0.04 * i + 0.022, k - 0.06, road + 0.018)) for i in range(12)], 'steel_black', w, 0)
    # Grey stones and grasses between footpath and wall.
    cx, cy = CURVE
    front = lambda x, y: (y > PATH_N + 0.03) & (x > -0.2) & (((x < cx) & (y < SOUTH - 0.02)) | ((x >= cx) & (np.hypot(x - cx, np.minimum(0, y - cy)) > 3.32) & (
        x < np.interp(y, [PATH_N, -3.55, -2.7, -1.7, -0.7], [10.5, 11.45, 12.05, 12.36, 12.34]) - 0.03) & (y < -0.4)))
    P.ground('front_strip', ((-0.2, PATH_N), (12.5, -0.3)), 0.1, 'gravel_ground_grey', w, lambda x, y: G - 0.03 + 0.04 * P.noise(x, y, 0.5, 3),
             lambda x, y: np.repeat((0.5 + 0.5 * P.noise(x, y, 0.6, 4))[:, None], 3, 1), lambda x, y: front(x, y) | front(x, y + 0.1) | front(x, y - 0.1) | front(x + 0.1, y) | front(x - 0.1, y))
    L.boxes('strip_edge', [((-2.0 + i, PATH_N - 0.04, G - 0.2), (-2.0 + i + 0.997, PATH_N + 0.04, G + 0.008)) for i in range(13)], 'curb', w, 0.004)
    r = np.random.default_rng(41)
    pts = np.concatenate([P.strewn(r, ((-0.2, PATH_N), (12.5, -0.4)), front, 330), P.strewn(r, ((-0.2, PATH_N), (12.5, -0.4)), front, 120)])
    P.stones('strip_stones', np.column_stack([pts, G - 0.004 + r.uniform(0, 0.02, len(pts))]), r.gamma(8, 0.0078, len(pts)).clip(0.03, 0.14), 'site_rock', w, 42,
             ((0.62, 0.66, 0.70), (1.5, 1.52, 1.52)), P.rubble(12, 9, 14, 0.6, 0.045), 0.4)
    rnd = random.Random(6)
    x = 0.2
    i = 0
    while x < 11.6:
        edge = SOUTH if x < cx else cy - math.sqrt(max(0.01, 3.3 ** 2 - min(3.25, x - cx) ** 2))
        for _ in range(rnd.choice((1, 1, 2, 3))):
            P.tussock('strip_grass%d' % i, (x + rnd.gauss(0, 0.14), edge - rnd.uniform(0.10, 0.50), G - 0.01), 'Site/Planting', 130 + i, rnd.randint(45, 120),
                      rnd.uniform(0.12, 0.40), (0.11, 0.17, 0.03), (0.28, 0.34, 0.09), 0.35)
        x += rnd.choice((0.35, 0.6, 1.0, 1.7)) * rnd.uniform(0.8, 1.2)
        i += 1
    # A young tree leans out of the strip by the gate (1:20), another grows at the bare east wall (0:20).
    spring = dict(low=(0.17, 0.27, 0.03), high=(0.38, 0.44, 0.07))
    P.tree('gate_tree', (11.55, -2.75, G), P.THIN, 'Site/Planting', 51, 3.1, 3, 0.05, 0.016, 0.28, ((11.0, 13.2), (-4.0, -1.0)), share=0.55, **spring)
    P.tree('east_tree', (19.75, 5.6, G), P.THIN, 'Site/Planting', 52, 3.1, 5, 0.1, 0.017, 0.2, ((19.5, 21), (4, 7.5)), share=0.5, **spring)


# ---------------------------------------------------------------- the plots round about
def surroundings():
    w = 'Site/Around'
    far = G - 0.16
    n = P.noise

    def patchy(dry, green, scale=7.0, seed=1, cut=0.5):
        def f(x, y):
            t = np.clip((n(x, y, scale, seed) - cut) * 6 + 0.5, 0, 1)[:, None]
            return (np.array(dry) * (1 - t) + np.array(green) * t) * (0.72 + 0.5 * n(x, y, 1.1, seed + 5))[:, None]
        return f

    def plot(name, bounds, step, height, seed, weeds=0.62):
        """Graded building land, with weeds coming up in places."""
        P.ground(name, bounds, step, 'site_soil', w, lambda x, y: height + 0.30 * (n(x, y, 9, seed) - 0.5) + 0.12 * n(x, y, 1.6, seed + 2),
                 patchy((1.12, 1.0, 0.86), (0.50, 0.56, 0.32), 8, seed + 3, weeds))

    plot('plot_north', ((-90, 42.5), (110, 92)), 1.5, G - 0.05, 2, 0.5)
    plot('plot_south', ((-70, -62), (95, ROAD_S - 2.5)), 1.2, G - 0.08, 3, 0.45)
    # Park behind the house: lawn, a bending path of broken slabs, young staked trees.
    path = lambda x: 24.5 + 3.2 * np.sin((x + 4) * 0.16)
    lawn = lambda x, y: G - 0.02 + 0.5 * np.clip((y - 17) / 12, 0, 1) * n(x, y, 11, 8, 2) - 0.02
    grassy = patchy((1.35, 1.2, 0.8), (0.85, 1.0, 0.65), 4.5, 9, 0.42)
    P.ground('park', ((-60, 16.2), (62, 33)), 0.5, 'site_lawn', w, lawn, grassy)
    r = np.random.default_rng(61)
    X = np.arange(-30, 55, 0.62)
    slabs = np.array([(x + r.normal(0, 0.06), path(x) + o + r.normal(0, 0.06)) for x in X for o in (-0.95, -0.32, 0.32, 0.95)])
    flag = []
    for q in range(7):
        a = (np.arange(6) + r.uniform(-0.28, 0.28, 6)) * 6.283 / 6
        ring = np.column_stack([np.cos(a), np.sin(a)]) * 0.56
        v = np.concatenate([np.column_stack([ring, np.full(6, 0.02)]), np.column_stack([ring, np.full(6, -0.2)])])
        f = [(0, j, j + 1) for j in range(1, 5)] + [t for j in range(6) for t in ((j, j + 6, (j + 1) % 6), ((j + 1) % 6, j + 6, (j + 1) % 6 + 6))]
        flag.append((v, np.array(f)))
    P.stones('park_path', np.column_stack([slabs, lawn(*slabs.T) + 0.02]), r.uniform(0.48, 0.60, len(slabs)), 'site_paver', w, 62, ((0.6, 0.57, 0.5), (1.0, 0.96, 0.86)), flag, 0.015)
    rnd = random.Random(12)
    tufts = [P.tussock('tuft%d' % i, (0, 0, 0), None, 160 + i, 130, 0.22, (0.16, 0.24, 0.04), (0.36, 0.40, 0.11), 0.2, 0.004, 0.16) for i in range(4)]
    for i in range(420):
        x, y = rnd.uniform(-3, 34), rnd.uniform(15.9, 23)
        if i > 260:
            x, y = rnd.uniform(21.8, 34), rnd.uniform(-4, 16)
            if n(np.array([x]), np.array([y]), 8, 4)[0] < 0.50:
                continue
        o = L.link(bpy.data.objects.new('tuft', tufts[i % 4]), 'Site/Planting')
        o.location = (x, y, float(lawn(np.array([x]), np.array([y]))[0]) if y > 16.2 else G - 0.02)
        o.rotation_euler[2] = rnd.uniform(0, 6.28)
        o.scale = (rnd.uniform(0.7, 1.5),) * 3
        o['web'] = 'thin'
    # The street behind the park, then open country to the hills.
    flat('road_north', [((-90, 34), (110, 34), (110, 41), (-90, 41))], G - 0.02, 'site_asphalt', w)
    flat('path_north', [((-90, 33), (110, 33), (110, 34), (-90, 34)), ((-90, 41), (110, 41), (110, 42.6), (-90, 42.6))], G + 0.05, 'curb', w)
    flat('road_east', [((62, PATH_N), (69, PATH_N), (69, 33.2), (62, 33.2))], G - 0.02, 'site_asphalt', w)
    # Long fields side by side, dry ones and green ones (0:38).
    field = lambda x, y, k: np.clip((n(x / 5 + y / 40, y, 26, k) - 0.5) * 8 + 0.5, 0, 1)[:, None]

    def c(x, y):
        a, b = field(x, y, 4), field(x, y, 27)
        green = np.array((1.05, 1.12, 0.62)) * (1 - b) + np.array((0.72, 0.84, 0.50)) * b
        return (np.array((2.0, 1.62, 1.0)) * (1 - a) + green * a) * (0.8 + 0.4 * n(x, y, 30, 9))[:, None]

    P.ground('country', ((-700, -700), (700, 700)), 14, haze('site_country'), w, lambda x, y: np.full_like(x, far - 0.25), c)


def haze(name, full=1500.0):
    """The finish with air before it: the further from the camera, the more of the sky's pale light."""
    m = mats.mat(name)
    t = m.node_tree
    if 'haze' in t.nodes:
        return m
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    old = out.inputs['Surface'].links[0].from_socket
    view = t.nodes.new('ShaderNodeCameraData')
    k, e, f = (t.nodes.new('ShaderNodeMath') for _ in range(3))
    k.operation, k.inputs[1].default_value = 'DIVIDE', -full
    e.operation = 'EXPONENT'
    f.operation, f.inputs[0].default_value = 'SUBTRACT', 1.0
    air = t.nodes.new('ShaderNodeEmission')
    air.inputs['Color'].default_value, air.inputs['Strength'].default_value = (0.70, 0.78, 0.86, 1), 0.8
    mix = t.nodes.new('ShaderNodeMixShader')
    mix.name = 'haze'
    join = t.links.new
    join(view.outputs['View Distance'], k.inputs[0])
    join(k.outputs[0], e.inputs[0])
    join(e.outputs[0], f.inputs[1])
    join(f.outputs[0], mix.inputs['Fac'])
    join(old, mix.inputs[1])
    join(air.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs['Surface'])
    return m


def far_leaf():
    """Every distant tree its own green: the object's random number shifts the leaves' colour."""
    m = P.leaf_mat('leaf_far')
    t = m.node_tree
    if 'own_green' in t.nodes:
        return
    attr = next(n for n in t.nodes if n.type == 'VERTEX_COLOR')
    goes = [l.to_socket for l in attr.outputs['Color'].links]
    who, ramp, mul = t.nodes.new('ShaderNodeObjectInfo'), t.nodes.new('ShaderNodeValToRGB'), t.nodes.new('ShaderNodeVectorMath')
    mul.name, mul.operation = 'own_green', 'MULTIPLY'
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1.05, 1.12, 0.85, 1), (2.2, 1.9, 1.05, 1)
    t.links.new(who.outputs['Random'], ramp.inputs['Fac'])
    for s in goes:
        t.links.new(mul.outputs['Vector'], s)
    t.links.new(attr.outputs['Color'], mul.inputs[0])
    t.links.new(ramp.outputs['Color'], mul.inputs[1])
    haze('leaf_far')


def roof_stones():
    """Loose grey gravel on the flat roofs (7:27): every stone is there, so that the aerials show grain, not a sheet."""
    r = np.random.default_rng(51)
    beds = [((4.82, 0.27), (18.93, 4.95), ROOF), ((5.31, 4.95), (8.01, 11.19), ROOF), ((5.31, 11.19), (18.03, 14.79), ROOF), ((0.27, 4.57), (4.82, 5.49), ROOF),
            ((0.27, 0.27), (4.36, 4.34), 5.73)]
    pts, size = [], []
    for a, b, h in beds:
        q = P.strewn(r, (a, b), lambda x, y: (x < b[0]) & (y < b[1]), 620)
        pts.append(np.column_stack([q, h + 0.004 + 0.012 * P.noise(q[:, 0], q[:, 1], 1.1, 7) + r.uniform(0, 0.008, len(q))]))
        size.append(r.gamma(9, 0.0042, len(q)).clip(0.02, 0.062))
    P.stones('roof_stones', np.concatenate(pts), np.concatenate(size), 'site_roof_stone', 'Roof', 52, ((0.42, 0.43, 0.43), (1.5, 1.5, 1.46)), P.rubble(7, 53, 9, 0.7), 0.6, shades=6)


# Wheel tracks over the sandy plot east of the house (0:38): the middle of each pair of ruts.
RUTS = [[(21.5, -3.5), (26, 0.5), (29.5, 7), (31.5, 15), (36, 24)], [(22.5, -4.2), (28, -1.5), (34, 1), (42, 2.5), (52, 1.5)],
        [(21.8, 14), (25, 9), (29.5, 5), (36, 3.2), (46, 6)], [(40, -4), (36, 2), (34, 9), (35.5, 18), (40, 28)], [(24, 16), (28.5, 13.5), (36, 13), (44, 16)],
        [(21.4, 1.0), (24.5, 4.5), (27.0, 11), (27.5, 19)], [(21.9, -1.5), (25.5, 2.6), (31.0, 4.6), (38, 10), (44, 12)], [(23.0, 6.0), (27, 2.0), (33, -1.5), (41, -2.5)]]


def building_land():
    """The empty plot next door: sand and clay turned over by machines, ruts, clods, weeds creeping in from the edges."""
    w = 'Site/Around'
    n = P.noise
    lines = []
    for q in RUTS:
        q = np.array(q, float)
        t = np.linspace(0, len(q) - 1, 40)
        c = np.column_stack([np.interp(t, np.arange(len(q)), q[:, a]) for a in (0, 1)])
        for _ in range(30):  # rounds the corners
            c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        lines.append(c)

    def rut(x, y):
        """0..1: how deep in a wheel track, and how high on the sand pushed up beside it. They come and go with the firmness of the ground."""
        out, bank = np.zeros_like(x), np.zeros_like(x)
        p = np.column_stack([x, y]) + 0.2 * np.column_stack([n(x, y, 0.9, 31) - 0.5, n(x, y, 0.9, 32) - 0.5])
        for k, c in enumerate(lines):
            d = np.full(len(x), 99.0)
            for a, b in zip(c, c[1:]):
                e = b - a
                t = np.clip(((p - a) @ e) / (e @ e), 0, 1)
                d = np.minimum(d, np.hypot(*(p - a - t[:, None] * e).T))
            firm = np.clip(0.25 + 1.6 * (n(x, y, 3.0, 33 + k) - 0.25), 0.15, 1)
            out = np.maximum(out, np.exp(-((d - 0.86) / 0.11) ** 6) * firm)
            bank = np.maximum(bank, np.exp(-((np.abs(d - 0.86) - 0.20) / 0.07) ** 2) * firm)
        return out, bank * (1 - out)

    def z(x, y):
        low, bank = rut(x, y)
        heap = 0.55 * np.clip(n(x, y, 5.5, 41, 3) - 0.60, 0, 1) * np.clip((x - 24) / 4, 0, 1)
        return (G + 0.04 + 0.30 * (n(x, y, 9, 1) - 0.5) * np.clip((x - 21.2) / 3, 0, 1) + 0.12 * (n(x, y, 1.2, 3) - 0.4) + 0.05 * (n(x, y, 0.35, 5, 3) - 0.5)
                + heap - 0.09 * low + 0.05 * bank - 0.10 * np.clip(1 - (x - 21.2) / 1.2, 0, 1) - 0.14 * np.clip(1 - (y - PATH_N) / 0.5, 0, 1))

    def weeds(x, y):
        edges = 0.30 * np.clip((x - 30) / 14, 0, 1) + 0.30 * np.clip((y - 12) / 8, 0, 1) + 0.16 * np.clip(1 - (x - 21.2) / 1.6, 0, 1) + 0.16 * np.clip(1 - (y - PATH_N) / 1.2, 0, 1)
        return np.clip((n(x, y, 6, 44) - 0.60 + edges) * 5, 0, 1)

    def tone(x, y):
        low, bank = rut(x, y)
        t = np.clip((n(x, y, 4.5, 46) - 0.5) * 3 + 0.5, 0, 1)[:, None]
        c = np.array((1.60, 1.30, 0.88)) * (1 - t) + np.array((1.20, 1.10, 0.90)) * t  # ochre sand and greyer clay
        damp = np.clip((n(x, y, 2.6, 47) - 0.60) * 6, 0, 1)[:, None]
        c = c * (1 - 0.34 * damp) * (0.40 + 1.16 * n(x, y, 0.8, 48, 5))[:, None] * (1 - 0.2 * low + 0.14 * bank)[:, None]
        g = 0.75 * weeds(x, y)[:, None]
        return c * (1 - g) + np.array((0.50, 0.62, 0.28)) * g * (0.6 + 0.8 * n(x, y, 0.4, 49))[:, None]

    near = lambda x, y: (x < 34) & (y < 16)
    P.ground('plot_east', ((21.2, PATH_N + 0.05), (34, 16)), 0.09, 'site_soil', w, z, tone)
    P.ground('plot_east_far', ((21.2, PATH_N + 0.05), (62, 33)), 0.6, 'site_soil', w, lambda x, y: z(x, y) - 0.05 * near(x - 0.6, y - 0.6), tone, lambda x, y: ~near(x + 0.9, y + 0.9))
    r = np.random.default_rng(54)
    lumps = P.strewn(r, ((20.9, PATH_N + 0.1), (40, 20)), lambda x, y: n(x, y, 2.2, 55) + 0.5 * (n(x, y, 0.4, 56) - 0.5) > 0.60, 34)
    P.stones('plot_clods', np.column_stack([lumps, z(*lumps.T) + 0.004]), r.gamma(2.2, 0.034, len(lumps)).clip(0.02, 0.30), 'site_clod', w, 57, ((0.62, 0.58, 0.54), (1.35, 1.2, 1.0)),
             P.rubble(9, 58, 14, 0.62), 0.5)
    grit = P.strewn(r, ((21.3, PATH_N + 0.1), (33, 14)), lambda x, y: r.random(len(x)) < np.clip(1.3 - (x - 21) / 12, 0.1, 1) * (0.25 + n(x, y, 1.4, 61)), 75)
    P.stones('plot_grit', np.column_stack([grit, z(*grit.T) + 0.002]), r.gamma(3, 0.011, len(grit)).clip(0.012, 0.09), 'site_clod', w, 62, ((0.50, 0.48, 0.46), (1.6, 1.45, 1.25)), P.rubble(7, 63, 10, 0.6), 0.5)
    # The crushed stone of the house's own strip spills over the edge of the sand.
    spill = P.strewn(r, ((20.8, PATH_N + 0.1), (23.2, 16)), lambda x, y: n(x, y, 0.9, 59) > 0.36 + 0.22 * (x - 20.8), 170)
    P.stones('plot_spill', np.column_stack([spill, np.maximum(z(*spill.T), G - 0.01) + 0.003]), r.uniform(0.018, 0.05, len(spill)), 'site_rock', w, 60, ((0.42, 0.43, 0.45), (0.95, 0.95, 0.97)))
    # Weeds: sedge, low rosettes and dry scrub, dense where the ground has been left alone.
    kinds = [P.tussock('weed%d' % i, (0, 0, 0), None, 260 + i, 90, l, lo, hi, d, 0.005, 0.12) for i, (l, lo, hi, d) in enumerate((
        (0.24, (0.16, 0.24, 0.04), (0.36, 0.40, 0.11), 0.2), (0.38, (0.18, 0.22, 0.05), (0.40, 0.38, 0.13), 0.6), (0.14, (0.12, 0.22, 0.03), (0.28, 0.38, 0.07), 0.05)))]
    for i, (a, b) in enumerate((((0.12, 0.20, 0.03), (0.30, 0.40, 0.07)), ((0.20, 0.17, 0.07), (0.38, 0.32, 0.14)))):
        s = np.random.default_rng(270 + i)
        parts = [P.shell(s, (s.normal(0, 0.16), s.normal(0, 0.16), 0.06), (0.2, 0.2, 0.15), 110, 0.042, a, b, i + k) for k in range(5)]
        kinds += P.leaves('weed_low%d' % i, *(np.concatenate(v) for v in zip(*parts)), None, P.small_blade(0.6), 'leaf')
    at = P.strewn(r, ((21.5, PATH_N + 0.1), (50, 20)), lambda x, y: r.random(len(x)) < 0.03 + 0.75 * weeds(x, y) ** 1.5, 3.6)
    for (x, y), h in zip(at, z(*at.T)):
        o = L.link(bpy.data.objects.new('weed', kinds[r.integers(0, len(kinds))]), 'Site/Planting')
        o.location, o.rotation_euler[2] = (x, y, h - 0.01), r.uniform(0, 6.28)
        o.scale = (r.uniform(0.45, 1.0 if x < 23 else 1.6),) * 3
        o['web'] = 'skip'


def vehicle(name, at, turn, colour, kind='car'):
    """A parked car or a small lorry for the streets behind: shape, glass, wheels, nothing more."""
    w = 'Site/Far'

    def hull(tag, outline, half, mat, lean=0.0, belt=0.0):
        """A side view (x, z) drawn out to the width, its long edges rounded in; lean tips the sides in above the belt."""
        q = np.array(outline, float)
        mid = q.mean(0)
        V = []
        for y, k in ((-half, 0.93), (-half * 0.93, 0.985), (-half * 0.8, 1), (half * 0.8, 1), (half * 0.93, 0.985), (half, 0.93)):
            V += [(a, y * (1 - lean * max(0, b - belt)), b) for a, b in mid + (q - mid) * k]
        m = len(q)
        F = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(5) for i in range(m)]
        cap = tessellate_polygon([[Vector((*p, 0)) for p in q]])
        caps = [(base + a, base + b, base + c) for base in (0, 5 * m) for a, b, c in cap]
        return P.raw(name + tag, V, [np.array(F), np.array(caps)], mat, w, np.array(V)[:, :2], smooth=False)

    if kind == 'car':
        made = [hull('_body', [(-2.2, 0.35), (-2.25, 0.7), (-2.15, 0.98), (-1.2, 1.04), (0.75, 1.0), (1.9, 0.86), (2.2, 0.66), (2.22, 0.35)], 0.9, colour),
                hull('_glass', [(-2.05, 0.95), (-1.75, 1.40), (-1.2, 1.50), (0.1, 1.50), (1.05, 0.96)], 0.80, 'site_car_glass', 0.30, 0.95),
                hull('_roof', [(-1.75, 1.46), (-1.2, 1.535), (0.05, 1.535), (0.22, 1.47)], 0.70, colour, 0.2, 1.4)]
        wheels = ((-1.35, 0.33), (1.35, 0.33))
    else:
        made = [hull('_box', [(-2.6, 0.75), (-2.6, 2.75), (0.75, 2.75), (0.75, 0.75)], 0.95, 'site_car_white'),
                hull('_cab', [(0.85, 0.45), (0.85, 2.0), (1.7, 2.05), (2.25, 1.15), (2.35, 0.45)], 0.85, colour),
                hull('_glass', [(1.0, 1.25), (1.0, 1.85), (1.78, 1.9), (2.24, 1.2)], 0.865, 'site_car_glass'),
                L.box(name + '_frame', (-2.5, -0.4, 0.5), (1.5, 0.4, 0.75), 'steel_black', w, 0)]
        wheels = ((-1.6, 0.36), (1.45, 0.36))
    for x, r in wheels:
        for y in (-0.91, 0.71):
            made.append(L.cylinder(name + '_wheel', (x, y, r), (x, y + 0.2, r), r, 'rubber', w, 20))
            made.append(L.cylinder(name + '_hub', (x, y - 0.005, r), (x, y + 0.205, r), r * 0.6, 'site_galv', w, 14))
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    for o in made:
        o.matrix_world = m
        o['web'] = 'skip'


def vehicles():
    for i, (x, y, turn, c, kind) in enumerate(((-9.5, 35.3, 180, 'site_car_white', 'lorry'), (-21, 35.2, 180, 'site_car_grey', 'car'), (27.5, 39.7, 2, 'site_car_white', 'car'),
                                               (34.2, 39.8, -1, 'site_car_grey', 'car'), (64.5, 16, 90, 'site_car_white', 'car'), (49, 39.8, 181, 'site_car_white', 'lorry'))):
        vehicle('car%d' % i, (x, y, G - 0.02), turn, c, kind)


def neighbour():
    """The brick-red rendered house next door: a low front with a terrace on it, the rest behind with
    one round corner (0:38, 0:20)."""
    w, red = 'Site/Neighbour', 'site_red'
    x1 = -1.95
    # Low front wing with the terrace.
    L.wall('nb_low_s', 'x', -3.75, (-9.2, x1), (-0.5, 3.35), 0.25, [(-8.2, -5.6, 0.5, 2.5)], red, red, red, w, -1)
    L.wall('nb_low_e', 'y', x1, (-3.5, 1.2), (-0.5, 3.35), 0.25, [(-1.2, -0.45, 1.2, 2.2)], red, red, red, w, 1)
    L.wall('nb_low_w', 'y', -9.2, (-3.5, 1.2), (-0.5, 3.35), 0.25, (), red, red, red, w, -1)
    L.window('nb_w1', 'x', -3.75, (-8.2, -5.6), (0.5, 2.5), -1, 2, where=w)
    L.window('nb_w2', 'y', x1, (-1.2, -0.45), (1.2, 2.2), 1, 1, where=w)
    L.box('nb_terrace', (-8.95, -3.5, 3.0), (x1 - 0.25, 1.2, 3.1), 'site_roofing', w, 0)
    L.boxes('nb_coping', [((-9.22, -3.77, 3.35), (x1 + 0.02, -3.48, 3.375)), ((x1 - 0.27, -3.48, 3.35), (x1 + 0.02, 0.6, 3.375))], 'site_sheet', w, 0.002)
    L.boxes('nb_rail_glass', [((-9.0, -3.60, 3.45), (x1 - 0.10, -3.588, 4.2)), ((x1 - 0.118, -3.58, 3.45), (x1 - 0.106, 0.55, 4.2))], 'glass', w, 0)
    L.boxes('nb_rail', [((-9.0, -3.615, 4.2), (x1 - 0.09, -3.573, 4.23)), ((x1 - 0.13, -3.575, 4.2), (x1 - 0.09, 0.55, 4.23))], 'steel_black', w, 0.002)
    # Main house; its south-east corner is a quarter circle.
    y0, r, h = 0.6, 1.9, 7.35
    L.wall('nb_s', 'x', y0, (-13.5, x1 - r), (-0.5, h), 0.25, [(-12.4, -10.2, 0.2, 2.5), (-9.6, -5.0, 3.35, 5.9)], red, red, red, w, -1)
    L.wall('nb_e', 'y', x1, (y0 + r, 11.6), (-0.5, h), 0.25, [(4.1, 4.7, 4.3, 4.9), (6.6, 7.2, 4.3, 4.9), (8.6, 9.8, 1.0, 2.1)], red, red, red, w, 1)
    L.wall('nb_n', 'x', 11.6, (-13.5, x1), (-0.5, h), 0.25, [(-11.5, -9.0, 3.6, 5.6), (-6.5, -4.5, 3.6, 5.6)], red, red, red, w, 1)
    L.wall('nb_w', 'y', -13.5, (y0, 11.6), (-0.5, h), 0.25, (), red, red, red, w, -1)
    ring = L.arc((x1 - r, y0 + r), r, -90, 0, 24)
    V = [(x, y, z) for x, y in ring for z in (-0.5, h)]
    s = np.linspace(0, r * math.pi / 2, 25)
    P.raw('nb_round', V, [np.array([(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)])], red, w, np.array([(a, z) for a in s for z in (-0.5, h)]))
    for i, (ax, at, sp, z, f, parts) in enumerate((('x', y0, (-12.4, -10.2), (0.2, 2.5), -1, 2), ('x', y0, (-9.6, -5.0), (3.35, 5.9), -1, 3), ('y', x1, (4.1, 4.7), (4.3, 4.9), 1, 1),
                                                   ('y', x1, (6.6, 7.2), (4.3, 4.9), 1, 1), ('y', x1, (8.6, 9.8), (1.0, 2.1), 1, 2), ('x', 11.6, (-11.5, -9.0), (3.6, 5.6), 1, 2),
                                                   ('x', 11.6, (-6.5, -4.5), (3.6, 5.6), 1, 2))):
        L.window('nb_win%d' % i, ax, at, sp, z, f, parts, where=w)
    inner = [(-13.5, 11.6), (-13.5, y0), *L.arc((x1 - r, y0 + r), r, -90, 0, 24), (x1, 11.6)]
    L.prism('nb_inside', [(-13.2, 11.3), (-13.2, 1.4), (-4.2, 1.4), (-2.5, 3.0), (-2.5, 11.3)], 0, 3.0, 'steel_black', w)
    L.prism('nb_inside2', [(-13.2, 11.3), (-13.2, 1.4), (-4.2, 1.4), (-2.5, 3.0), (-2.5, 11.3)], 3.1, h - 0.2, 'laminate_slate', w)
    L.prism('nb_roof', inner, h, h + 0.09, 'site_sheet', w, 0.01)
    # Solar panels on a light frame.
    for i in range(4):
        o = L.box('nb_solar%d' % i, (-11.8 + i * 1.75, 4.0, 0), (-11.8 + i * 1.75 + 1.7, 7.4, 0.04), 'screen_off', w, 0.004)
        o.matrix_world = Matrix.Translation((0, 0, h + 0.75)) @ Matrix.Rotation(0.12, 4, 'X')
    for x in (-11.5, -5.1):
        for y in (4.4, 7.0):
            L.cylinder('nb_solar_leg', (x, y, h + 0.05), (x, y, h + 0.75 + (y * 0.12)), 0.03, 'site_galv', w, 10)
    L.tube('nb_pipe', [(x1 + 0.05, -3.2, 3.2), (x1 + 0.05, -3.2, 0.0)], 0.035, 'steel_black', w)
    L.box('nb_unit', (-1.62, 0.6, G), (-0.95, 1.5, 0.85), 'neighbour_grey', w, 0.02, 2)
    L.box('nb_unit_grille', (-0.951, 0.68, 0.0), (-0.94, 1.42, 0.75), 'steel_black', w, 0.003)


def house(name, at, size, turn, where, wall='site_white', roof='flat', seed=0, scaffold=False):
    """A plain house of the new estate: rendered walls, real window holes' worth of depth, a roof."""
    rnd = random.Random(seed)
    sx, sy, h = size
    m = Matrix.Translation((at[0], at[1], G - 0.3)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    made = []
    floors = max(1, round((h - 0.5) / 3.2))
    for axis, pos, span, face in (('x', -sy / 2, sx, -1), ('x', sy / 2, sx, 1), ('y', -sx / 2, sy, -1), ('y', sx / 2, sy, 1)):
        holes = []
        for f in range(floors):
            x = -span / 2 + rnd.uniform(0.7, 1.6)
            while x < span / 2 - 1.4:
                b = rnd.choice((0.7, 1.2, 1.8, 2.6))
                if x + b > span / 2 - 0.6:
                    break
                low, high = rnd.choice(((0.4, 2.5), (1.1, 2.3), (1.0, 2.4)))
                if rnd.random() < 0.8:
                    holes.append((x, x + b, 0.45 + f * 3.1 + low, 0.45 + f * 3.1 + high))
                x += b + rnd.uniform(0.8, 2.4)
        a, b = (-span / 2, span / 2) if axis == 'x' else (-span / 2 + 0.3, span / 2 - 0.3)
        made.append(L.wall(name + '_wall', axis, pos, (a, b), (-0.4, h), 0.3, holes, wall, wall, wall, where, face))
        for o in holes:
            made += L.window(name + '_win', axis, pos, o[:2], o[2:], face, 1 if o[1] - o[0] < 1.3 else 2, where=where, handles=False, setback=0.14)
    made.append(L.box(name + '_dark', (-sx / 2 + 0.5, -sy / 2 + 0.5, 0), (sx / 2 - 0.5, sy / 2 - 0.5, h - 0.2), 'laminate_slate', where, 0))
    if roof == 'flat':
        made.append(L.box(name + '_cap', (-sx / 2 - 0.04, -sy / 2 - 0.04, h), (sx / 2 + 0.04, sy / 2 + 0.04, h + 0.08), 'site_sheet', where, 0.01))
    else:
        e, top = 0.45, sy * 0.36
        V = [(x, y, z) for x in (-sx / 2 - e, sx / 2 + e) for y, z in ((-sy / 2 - e, h - 0.12), (0, h + top), (sy / 2 + e, h - 0.12), (sy / 2 + e, h - 0.3), (0, h + top - 0.22), (-sy / 2 - e, h - 0.3))]
        F4 = np.array([(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)] + [(0, 1, 4, 5), (1, 2, 3, 4), (6, 11, 10, 7), (7, 10, 9, 8)])
        made.append(P.raw(name + '_roof', V, [F4], 'site_roofing', where, np.array(V)[:, :2], smooth=False))
        V = [(x, y, z) for x in (-sx / 2 + 0.02, sx / 2 - 0.02) for y, z in ((-sy / 2, h), (sy / 2, h), (0, h + top - 0.15))]
        made.append(P.raw(name + '_gable', V, [np.array([(0, 2, 1), (3, 4, 5)])], wall, where, np.array(V)[:, 1:], smooth=False))
    # What makes a plain box a house: plinth, down pipes, a clad bay, porch, machines, a lower wing.
    def add(mat, *items):
        made.append(L.boxes(name + '_bits', [((min(a[0], b[0]), min(a[1], b[1]), a[2]), (max(a[0], b[0]), max(a[1], b[1]), b[2])) for a, b in items], mat, where, 0.004))

    X, Y = sx / 2, sy / 2
    add('site_galv', *[((x - 0.04, y - 0.04, 0.2), (x + 0.04, y + 0.04, h - 0.1)) for x in (-X + 0.3, X - 0.3) for y in (-Y - 0.06, Y + 0.06)])
    add('site_roofing', *[((-X, s * Y, -0.4), (X, s * (Y + 0.015), 0.34)) for s in (-1, 1)], *[((s * X, -Y, -0.4), (s * (X + 0.015), Y, 0.34)) for s in (-1, 1)])
    bay, side = rnd.uniform(0.25, 0.4) * sx, rnd.choice((-1, 1))
    clad = rnd.choice(('site_brick', 'site_roofing', 'walnut', 'neighbour_grey'))
    for s in (-1, 1):
        y = s * Y
        add(clad, ((side * X * 0.98, y, 0.42 * h), (side * (X * 0.98 - bay), y + s * 0.07, 0.50 * h)))
        u = rnd.uniform(-X * 0.5, X * 0.3)
        add('steel_black', ((u, y, 0.3), (u + 1.0, y + s * 0.10, 2.45)))
        add('site_sheet', ((u - 0.4, y, 2.6), (u + 1.5, y + s * 1.2, 2.72)))
        add('site_white', ((u + 2.4, y + s * 0.1, 0.3), (u + 3.3, y + s * 0.5, 1.0)))
    if seed % 3:
        a, b, c = -side * (X + 0.01), -side * (X + rnd.uniform(2.2, 3.6)), Y * rnd.uniform(0.1, 0.7)
        add(clad if clad != 'walnut' else wall, ((a, -Y * 0.8, -0.4), (b, c, 3.2)))
        add('site_sheet', ((a, -Y * 0.8 - 0.08, 3.2), (b - side * 0.08, c + 0.08, 3.32)))
    if roof == 'flat':
        add('site_roofing', ((-X + 0.22, -Y + 0.22, h + 0.06), (X - 0.22, Y - 0.22, h + 0.10)))
        add(wall, ((-X * 0.5, 0, h + 0.05), (-X * 0.5 + 3.0, Y - 0.6, h + 2.3)))
        add('site_galv', ((X * 0.4, -Y * 0.5, h + 0.05), (X * 0.4 + 0.9, -Y * 0.5 + 0.4, h + 0.8)))
    if scaffold:
        posts = [(x, y) for x in np.arange(-X - 1, X + 1.1, 1.85) for y in (-Y - 1.15, -Y - 0.4, Y + 0.4, Y + 1.15)]
        posts += [(x, y) for y in np.arange(-Y - 1, Y + 1.1, 1.85) for x in (-X - 1.15, -X - 0.4, X + 0.4, X + 1.15)]
        add('site_scaffold', *[((x - 0.025, y - 0.025, -0.3), (x + 0.025, y + 0.025, h + rnd.uniform(0.4, 1.4))) for x, y in posts])
        for z in np.arange(1.7, h + 0.6, 1.85):
            add('site_scaffold', *[((-X - 1.2, y - 0.025, z + k), (X + 1.2, y + 0.025, z + k + 0.05)) for y in (-Y - 1.15, Y + 1.15) for k in (0, 0.5, 1.0)],
                *[((x - 0.025, -Y - 1.2, z + k), (x + 0.025, Y + 1.2, z + k + 0.05)) for x in (-X - 1.15, X + 1.15) for k in (0, 0.5, 1.0)])
            add('site_galv', ((-X - 1.1, -Y - 1.1, z - 0.04), (X + 1.1, -Y - 0.45, z)), ((-X - 1.1, Y + 0.45, z - 0.04), (X + 1.1, Y + 1.1, z)),
                ((-X - 1.1, -Y - 0.45, z - 0.04), (-X - 0.45, Y + 0.45, z)), ((X + 0.45, -Y - 0.45, z - 0.04), (X + 1.1, Y + 0.45, z)))
    for o in made:
        o.matrix_world = m
        o['web'] = 'skip'
    return made


def crown_kinds():
    spring, olive, pine = ((0.15, 0.24, 0.03), (0.34, 0.42, 0.07)), ((0.09, 0.14, 0.035), (0.21, 0.27, 0.07)), ((0.025, 0.055, 0.022), (0.07, 0.12, 0.04))
    return (dict(height=7.5, spread=5.4, clumps=34, per=170, leaf=0.2, low=spring[0], high=spring[1]),  # 0 broad and fresh
            dict(height=6.2, spread=3.0, clumps=26, per=140, lump=0.34, low=olive[0], high=olive[1], bare=0.25),  # 1 upright
            dict(height=9.5, spread=6.6, clumps=40, per=170, low=olive[0], high=olive[1], leaf=0.25),  # 2 large
            dict(height=4.6, spread=1.9, clumps=14, per=60, leaf=0.11, low=spring[0], high=spring[1], bare=0.35, lump=0.22),  # 3 young street tree
            dict(height=2.0, spread=2.3, clumps=12, per=130, leaf=0.09, low=olive[0], high=spring[1], bare=0.05),  # 4 shrub
            dict(height=8.5, spread=3.6, clumps=40, per=150, leaf=0.2, low=pine[0], high=pine[1], bare=0.10, top=1.0, lump=0.24),  # 5 fir
            dict(height=6.8, spread=4.6, clumps=16, per=170, leaf=0.2, low=pine[0], high=pine[1], bare=0.50, lump=0.27),  # 6 red pine
            dict(height=5.0, spread=4.2, clumps=20, per=70, leaf=0.12, low=(0.20, 0.17, 0.05), high=(0.40, 0.32, 0.10), bare=0.2))  # 7 just coming into leaf


def near_crowns(stock):
    """The trees just behind the house are seen from its windows at four metres: the same crowns, with leaves of a true size."""
    fine = {0: (0.085, 800), 1: (0.08, 560), 2: (0.095, 1000), 3: (0.06, 190)}
    return {i: [o.data for o in P.crown('near_tree%d' % i, stock, 200 + i, **dict(crown_kinds()[i], leaf=leaf, per=per, shape=P.mid_blade(0.62)))]
            for i, (leaf, per) in fine.items()}


def distance():
    w = 'Site/Far'
    for i, (x, y, sx, sy, h, turn, wall, roof) in enumerate((
            (-12, 52, 11, 9, 7.2, 4, 'site_white', 'gable'), (6, 54, 9, 8, 6.8, -3, 'site_brick', 'flat'), (-34, 50, 12, 9, 7.0, 8, 'site_white', 'flat'),
            (46, 50, 12, 8, 6.4, -6, 'site_white', 'gable'), (74, 44, 11, 10, 7.4, 2, 'site_brick', 'gable'), (78, 14, 10, 12, 7.0, 0, 'site_white', 'flat'),
            (84, -6, 11, 9, 6.6, 5, 'site_white', 'gable'), (3, -23.5, 12, 9, 6.9, 180, 'site_white', 'gable'), (-16, -24, 11, 10, 7.2, 180, 'neighbour_grey', 'flat'),
            (33, -25, 12, 9, 6.6, 178, 'site_white', 'flat'), (58, -26, 11, 10, 7.1, 184, 'site_brick', 'gable'), (-32, 4, 12, 13, 7.1, 0, 'site_white', 'flat'),
            (-52, 8, 12, 11, 6.8, 3, 'neighbour_grey', 'gable'), (-44, -25, 13, 10, 7.0, 176, 'site_white', 'gable'))):
        house('house%d' % i, (x, y), (sx, sy, h), turn, w, wall, roof, 100 + i, scaffold=i in (0, 3))
    # A few kinds of grown trees, each planted many times over; leaf_far varies its green from tree to tree.
    far_leaf()
    stock = 'Site/Far/Stock'
    specs = crown_kinds()
    kinds = [[o.data for o in P.crown('far_tree%d' % i, stock, 200 + i, **k)] for i, k in enumerate(specs)]
    near = near_crowns(stock)
    stock = L.coll(stock)
    for o in list(stock.objects):
        bpy.data.objects.remove(o)
    rnd = random.Random(77)

    def plant(x, y, k, s=1.0, kinds=kinds):
        turn = rnd.uniform(0, 6.28)
        s *= rnd.uniform(0.8, 1.2)
        for mesh in kinds[k]:
            o = L.link(bpy.data.objects.new('far_tree', mesh), w)
            o.location, o.rotation_euler, o.scale = (x, y, G - 0.05), (0, 0, turn), (s * rnd.uniform(0.85, 1.15), s * rnd.uniform(0.85, 1.15), s * rnd.uniform(0.88, 1.12))
            o['web'] = 'skip'

    for x, y, k, s in ((-6, 19.5, 3, 1), (-1.5, 21, 0, 0.8), (3.5, 18.6, 3, 1.05), (9.5, 20.5, 1, 0.85), (15.5, 18.8, 3, 1.0), (21.0, 20.2, 0, 0.75), (27, 19, 3, 1.1), (24, 28.5, 1, 1), (13, 29.5, 2, 0.8),
                       (2, 29, 0, 0.95), (-9, 28, 2, 0.8), (33, 27, 0, 1), (40, 20, 3, 1), (-18, 22, 1, 1), (-27, 27, 0, 1), (48, 28, 1, 1), (6.5, 17.4, 4, 0.45), (12.2, 17.3, 4, 0.4), (19, 17.6, 4, 0.5)):
        plant(x, y, k, s, near if k in near else kinds)
    for x in range(-85, 108, 9):  # street trees of the road behind, and of ours further along
        plant(x + rnd.uniform(-1, 1), 42.2, rnd.choice((1, 3, 3)), rnd.uniform(0.75, 1.0))
    for x in (-62, -54, -46, -38, -30, 38, 46, 54, 62, 70, 78, 86):
        plant(x + rnd.uniform(-1, 1), PATH_N + 0.9, 3, 0.95)
    for x in range(-60, 100, 2):  # a hedge and saplings on the far side of the road behind
        if rnd.random() < 0.6:
            plant(x + rnd.uniform(-1, 1), 43.8 + rnd.uniform(0, 1.2), 4, rnd.uniform(0.35, 0.7))
    for i in range(25):  # groves and scrub on the open land behind, low and with meadow between them (0:38)
        x, y = rnd.uniform(-70, 95), rnd.uniform(60, 95)
        for _ in range(rnd.choice((1, 1, 2, 4))):
            plant(x + rnd.gauss(0, 3), y + rnd.gauss(0, 2), rnd.choice((0, 1, 4, 4, 4, 4, 7, 7)), rnd.uniform(0.3, 0.6))
    for i in range(190):  # belts of trees between fields, thicker further out
        a = rnd.uniform(0, 6.283)
        d = rnd.choice((105, 125, 155, 200)) + rnd.gauss(0, 5)
        x, y = 10 + d * math.cos(a), 5 + d * math.sin(a)
        if (abs(y) < 22 and d < 115) or y > 60:
            continue
        kind = (0, 2, 5, 6, 2, 7)[int(6 * float(P.noise(np.array([a * 4.0]), np.array([d / 30]), 1.0, 5)[0])) % 6]
        for _ in range(3):
            plant(x + rnd.gauss(0, 4), y + rnd.gauss(0, 4), kind if rnd.random() < 0.7 else rnd.choice((0, 1, 2, 5)), rnd.uniform(0.8, 1.35))
    for row, size in ((76, 0.40), (99, 0.42), (127, 0.5), (164, 0.62), (212, 0.8)):  # to the north low hedges and orchards between the fields
        for i in range(260):
            x = -170 + i * 1.5 * (1 + row / 400) + rnd.gauss(0, 1.2)
            if P.noise(np.array([x]), np.array([row * 3.0]), 34, 71, 2)[0] > 0.50:
                plant(x, row + 4 * math.sin(x / 40) + rnd.gauss(0, 0.8), rnd.choice((4, 4, 1, 0, 7)), size * rnd.uniform(0.7, 1.7))
    for _ in range(130):  # bushes and saplings on the building land across the road behind
        x, y = rnd.uniform(-60, 95), rnd.uniform(43.5, 64)
        if P.noise(np.array([x]), np.array([y]), 9, 15)[0] > 0.47:
            plant(x, y, rnd.choice((4, 4, 4, 7, 3)), rnd.uniform(0.25, 0.7))
    vehicles()
    # Wooded hills: ridges one behind the other, each paler for the air in between.
    for k, (d, h, seed, col) in enumerate(((330, 42, 1, (0.060, 0.080, 0.038)), (560, 70, 2, (0.085, 0.115, 0.10)), (900, 120, 3, (0.12, 0.165, 0.20)))):
        a = np.linspace(0, 2 * math.pi, 541)
        rows = 9
        t = np.linspace(0, 1, rows)
        A, T = np.meshgrid(a, t, indexing='ij')
        x, y = np.cos(A), np.sin(A)
        ridge = np.maximum(P.noise(x * 3 + 7, y * 3, 1.0, seed, 5) * 1.9 - 0.42, 0.14)
        wood = P.noise(x * d / 7, y * d / 7 + T * 9, 1.0, seed + 9, 3)
        z = h * ridge * np.sin(T * math.pi / 2) + 5 * (wood - 0.4) * (T > 0) - 1
        rr = d + T * h * 1.6
        V = np.stack([10 + rr * x, 5 + rr * y, z], -1).reshape(-1, 3)
        i = (np.arange(540)[:, None] * rows + np.arange(rows - 1)).ravel()
        F = np.column_stack([i, i + 1, i + rows + 1, i + rows])
        c = np.array(col) * (1 + (wood.reshape(-1, 1) - 0.5) * (1.8, 0.9, 0.35)[k])
        o = P.raw('hills%d' % k, V, [F], haze('site_hill'), w, None, c)
        o['web'] = 'skip'


# ---------------------------------------------------------------- after dark
def lamps():
    w, f = 'Light/site', 'Site/Lamps'
    warm = (1.0, 0.76, 0.50)

    def downlight(x, y, z, watts, angle=95):
        L.cylinder('spot_ring', (x, y, z - 0.004), (x, y, z + 0.001), 0.045, 'steel_black', f, 24)
        L.cylinder('spot_disc', (x, y, z - 0.0055), (x, y, z - 0.004), 0.032, 'site_lens', f, 20)
        L.spot_light('spot', (x, y, z - 0.02), watts, w, angle=angle, blend=0.8, color=warm, radius=0.03)

    for x in (14.75, 17.4):
        for y in (1.85, 4.5):
            downlight(x, y, 2.334, 9, 120)
    downlight(12.55, -0.02 + 0.16, 2.334, 5)  # at the gate
    for y in (2.2, 4.2):
        downlight(12.55, y, 2.334, 4)
    for y in (6.1, 7.6):
        downlight(12.1, y, 2.249, 5)

    def uplight(x, y, z, toward, watts):
        d = Vector(toward).normalized()
        a = Vector((x, y, z + 0.11))
        L.cylinder('garden_spike', (x, y, z - 0.05), tuple(a), 0.008, 'steel_black', f, 10)
        L.cylinder('garden_lamp', tuple(a - d * 0.05), tuple(a + d * 0.05), 0.028, 'steel_black', f, 20)
        L.cylinder('garden_lens', tuple(a + d * 0.0495), tuple(a + d * 0.0505), 0.022, 'site_lens', f, 16)
        L.spot_light('garden', tuple(a + d * 0.06), watts, w, toward=d, angle=62, blend=0.9, color=warm, radius=0.03)

    for x, y, d, e in ((1.9, 8.1, (-0.25, 0.1, 1), 9), (3.0, 8.5, (0.25, 0.25, 1), 9), (1.8, 10.5, (-0.2, 0.3, 1), 9), (3.0, 12.2, (0.2, 0.3, 1), 9), (2.7, 13.6, (-0.5, 0.75, 0.35), 5)):
        uplight(x, y, G + 0.12, d, e)
    for x, y, d, e in ((7.0, -2.15, (0, -0.35, 1), 7), (8.55, -2.2, (-0.1, -0.35, 1), 7), (10.2, -2.0, (0.1, -0.2, 1), 7), (2.5, -2.4, (-0.6, 0.45, 1), 7)):
        uplight(x, y, G + 0.05, d, e)
    for x, y, d, e in ((16.35, 10.72, (0.25, -0.2, 1), 6), (15.34, 8.48, (0.25, 0.12, 1), 6), (9.35, 6.0, (-0.6, -0.1, 0.6), 4), (9.25, 10.6, (-0.2, -0.2, 1), 5)):
        uplight(x, y, G - 0.02, d, e)
