"""The building itself: shell, slabs, floors, ceilings, partitions, stair, windows, doors, roof."""
import bmesh
from mathutils import Vector

from . import lib as L
from .plan import *

DARK, CREAM = 'stucco_dark', 'plaster_cream'


def shell(name, axis, at, span, z, face, openings=(), inner=None, inner_z=(L1, L2_CEILING), inside=CREAM,
          skin=DARK, top=PARAPET):
    """An outside wall: the dark skin in one piece from ground to coping, so that no joint shows,
    then the plastered inner leaf where there are rooms behind it."""
    L.wall(name + '_skin', axis, at, span, z, SKIN, openings, skin, skin, skin, 'Shell', face)
    a, b = inner or (span[0] + SKIN, span[1] - SKIN)
    if inner_z:
        L.wall(name + '_lining', axis, at - face * SKIN, (a, b), inner_z, T - SKIN, openings, inside, inside, inside,
               'Shell', face)
    if z[1] >= PARAPET - 0.01:
        low = inner_z[1] if inner_z else z[0]
        L.wall(name + '_parapet', axis, at - face * SKIN, (a, b), (low, PARAPET), T - SKIN, openings, DARK, DARK, DARK,
               'Roof', face)


def build():
    walls()
    slabs()
    floors()
    partitions()
    stair()
    glazing()
    doors()
    light_well()
    roof()


def walls():
    g = -0.45
    under = (11.40, 19.30, g, 2.35)  # the car port runs under the upper floor
    shell('south', 'x', 0.0, (0, 19.20), (g, PARAPET), -1,
          [LIVING_FRONT, DINING_FRONT, *L2_FRONT, under, (0.48, 2.08, 5.73, PARAPET + 0.1)])
    shell('west_living', 'y', 0.0, (0, 5.76), (g, PARAPET), -1)
    shell('north_living', 'x', 5.76, (0, 5.04), (g, PARAPET), 1, [LIVING_BACK, CLERESTORY], inner=(0.12, 5.29))
    shell('west_hall', 'y', 5.04, (5.76, 15.06), (g, PARAPET), -1, [HALL_SLIDING, HALL_TALL, HALL_STRIP],
          inner=(5.51, 14.94))
    shell('north', 'x', 15.06, (5.04, 18.30), (g, PARAPET), 1,
          [ENTRY_NORTH, FAMILY_NORTH, SON_NORTH, DAUGHTER_NORTH])
    shell('court_north', 'x', 10.92, (8.28, 18.30), (g, PARAPET), -1,
          [ENTRANCE, STUDY_COURT, DAUGHTER_COURT], inner=(8.03, 18.18), inner_z=(ENTRY - 0.1, L2_CEILING))
    shell('court_west', 'y', 8.28, (5.22, 10.92), (g, PARAPET), 1, [STAIR_GLASS, WIFE_COURT], inner=(4.97, 11.17))
    shell('court_south', 'x', 5.22, (8.28, 19.20), (g, PARAPET), 1, [MASTER_COURT, under], inner=(8.03, 19.08))
    # The kitchen's east wall carries the upper floor at the edge of the car port.
    shell('kitchen_east', 'y', 11.40, (0, 5.22), (g, 2.36), 1, inner_z=(L1, 2.64))
    shell('east_south', 'y', 19.20, (0, 5.22), (2.35, PARAPET), 1, inner_z=(L2, L2_CEILING))
    # North block, east gable: white concrete below, render above.
    shell('east_north', 'y', 18.30, (10.92, 15.06), (g, 2.75), 1, inner_z=(L1, L2_CEILING), skin='site_concrete')
    L.wall('east_north_skin2', 'y', 18.30, (10.92, 15.06), (2.75, PARAPET), SKIN, (), DARK, DARK, DARK, 'Shell', 1)
    L.wall('east_north_parapet', 'y', 18.18, (11.04, 14.94), (L2_CEILING, PARAPET), T - SKIN, (), DARK, DARK, DARK, 'Roof', 1)


def slabs():
    s = 'Shell'
    # Ground slab under everything indoors, and the sunken entrance.
    L.boxes('ground_slab', [((0.1, 0.1, -0.4), (8.1, 5.66, -0.014)), ((8.1, 0.1, -0.4), (11.3, 5.10, -0.014)), ((5.14, 5.66, -0.4), (8.18, 11.02, -0.014)),
                            ((5.14, 11.02, -0.4), (9.9, 14.96, -0.014)), ((9.9, 11.02, -0.4), (12.78, 14.96, ENTRY - 0.012)),
                            ((12.78, 11.02, -0.4), (18.2, 14.96, STUDY - 0.014))], 'concrete_floor', s, 0)
    # Ceilings downstairs, plain and thin; the structure above them is never seen.
    c = L1_CEILING
    L.boxes('ceilings_1', [((5.04, 0.2, c), (11.2, 5.10, c + 0.1)), ((5.04, 5.10, c), (8.1, 5.28, c + 0.1)), ((5.2, 5.28, c), (6.78, 11.0, c + 0.1)),
                           ((6.78, 10.09, c), (8.1, 11.0, c + 0.1)),
                           ((5.04, 5.28, c), (5.2, 5.53, c + 0.1)), ((5.2, 11.0, c), (18.1, 14.9, c + 0.1))],
            'ceiling_white', s, 0)
    d = L2 - 0.014
    L.boxes('floor_2', [((5.1, 0.1, c + 0.1), (19.1, 5.10, d)), ((5.1, 5.10, c + 0.1), (8.1, 5.28, d)), ((5.14, 5.28, c + 0.1), (6.84, 11.0, d)),
                        ((6.84, 10.09, c + 0.1), (8.18, 11.0, d)), ((5.14, 11.0, c + 0.1), (18.2, 14.96, d))], CREAM, s, 0)
    # Soffit of the overhang above the cars: dark render, returned from the wall.
    L.box('soffit', (11.40, 0.002, 2.335), (19.198, 5.218, 2.40), 'stucco_dark', s, 0)
    c = L2_CEILING
    L.boxes('ceilings_2', [((4.98, 0.2, c), (19.0, 5.02, c + 0.1)), ((5.2, 5.02, c), (8.1, 11.2, c + 0.1)),
                           ((5.2, 11.1, c), (18.1, 14.9, c + 0.1))], 'ceiling_white', s, 0)


def floors():
    f = 'L1/Floor'
    L.planks('floor_living', (0.25, 0.10), (11.15, 5.10), L1, 'oak_floor', f, seed=2)
    L.planks('floor_living_n', (0.25, 5.10), (8.16, 5.66), L1, 'oak_floor', f, seed=3)
    L.planks('floor_hall', (5.14, 5.66), (8.16, 11.17), L1, 'oak_floor', f, seed=4)
    L.planks('floor_hall_n', (5.14, 11.17), (9.88, 14.81), L1, 'oak_floor', f, seed=5)
    L.box('entry_step', (9.86, 11.17, ENTRY - 0.01), (9.90, 14.81, L1), 'oak_stair', f, 0.002)
    # Large porcelain tiles with open 3 mm joints.
    L.box('entry_floor', (9.90, 11.10, ENTRY - 0.012), (12.74, 14.81, ENTRY - 0.003), 'rubber', f, 0)
    xs, ys = [9.90, 10.50, 11.10, 11.70, 12.30, 12.74], [11.10, 11.70, 12.30, 12.90, 13.50, 14.10, 14.70, 14.81]
    L.boxes('entry_tiles', [((a + 0.0015, c + 0.0015, ENTRY - 0.010), (b - 0.0015, d - 0.0015, ENTRY))
                            for a, b in zip(xs, xs[1:]) for c, d in zip(ys, ys[1:])], 'porcelain_dark', f, 0.0008)
    L.planks('floor_study', (12.74, 11.17), (18.05, 14.81), STUDY, 'oak_floor', f, along='x', seed=6)
    L.box('study_step', (12.70, 11.17, ENTRY - 0.01), (12.745, 14.81, STUDY), 'oak_stair', f, 0.002)
    u = 'L2/Floor'
    L.planks('floor2_south', (5.02, 0.25), (18.95, 5.10), L2, 'oak_floor', u, along='x', seed=7)
    L.planks('floor2_head', (5.02, 5.10), (8.03, 5.28), L2, 'oak_floor', u, along='x', seed=11)
    L.planks('floor2_nook', (5.02, 5.28), (5.29, 5.51), L2, 'oak_floor', u, along='x', seed=13)
    L.planks('floor2_hall', (5.29, 5.28), (6.72, 11.17), L2, 'oak_floor', u, seed=8)
    L.planks('floor2_landing', (6.72, 10.10), (8.03, 11.17), L2, 'oak_floor', u, seed=9)
    L.planks('floor2_north', (5.29, 11.17), (18.05, 14.81), L2, 'oak_floor', u, along='x', seed=10)


def partition(name, axis, at, span, z, openings=(), where='L1/Walls', thick=0.12, mat=CREAM, reveal=None):
    """Centre line at `at`."""
    L.wall(name, axis, at - thick / 2, span, z, thick, openings, mat, mat, reveal or mat, where, -1)


def partitions():
    c = (L1, L1_CEILING)
    partition('p_study', 'y', 12.78, (11.17, 14.81), (ENTRY, L1_CEILING), [(12.95, 14.15, ENTRY, 2.32)])
    u = (L2, L2_CEILING)
    w = 'L2/Walls'
    door = L2 + 2.12
    partition('p2_a', 'x', 2.82, (5.02, 13.80), u,
              [(6.63, 7.53, L2, door), (9.22, 10.04, L2, door), (11.68, 12.50, L2, door)], w)
    partition('p2_b', 'y', 8.52, (0.25, 2.82), u, (), w)
    partition('p2_c', 'y', 11.10, (0.25, 2.82), u, (), w)
    partition('p2_d', 'y', 13.74, (0.25, 4.97), u, [(2.90, 3.96, L2, L2 + 2.4)], w)
    partition('p2_vanity', 'y', 10.32, (3.96, 4.97), u, (), w)
    # Children's side: the timber corridor is lined by the `upper` module; these are the walls behind it.
    partition('p2_tunnel_w', 'y', 9.24, (12.12, 14.81), u, (), w)
    partition('p2_tunnel_w2', 'y', 9.24, (11.17, 12.24), (L2 + 2.36, L2_CEILING), (), w)
    partition('p2_son', 'x', 12.24, (9.18, 13.92), u, [(10.55, 11.40, L2, door)], w)
    partition('p2_tunnel_e', 'y', 13.86, (12.12, 14.81), u, (), w)
    partition('p2_tunnel_e2', 'y', 13.86, (11.17, 12.24), (L2 + 2.36, L2_CEILING), (), w)
    # The wife's study: a raised box over the foot of the stair, 1.8 m high inside.
    x0, x1, y0, y1 = 6.60, 8.03, 8.16, 10.86
    partition('wife_w', 'y', x0, (y0 - 0.06, y1 + 0.06), (L2, WIFE_CEILING + 0.12), [(8.79, 9.72, L2 - 0.1, WIFE_CEILING - 0.05)], w)
    partition('wife_s', 'x', y0, (x0 - 0.06, x1), (3.60, WIFE_CEILING + 0.12), (), w)
    partition('wife_n', 'x', y1, (x0 - 0.06, x1), (L2, WIFE_CEILING + 0.12), (), w)
    L.box('wife_ceiling', (x0, y0, WIFE_CEILING), (x1, y1, WIFE_CEILING + 0.1), 'ceiling_white', w, 0)
    # Open where the steps come up.
    h = WIFE_FLOOR - 0.014
    L.boxes('wife_slab', [((x0, y0, 3.60), (x1, 8.79, h)), ((x0, 9.72, 3.60), (x1, y1, h)), ((7.37, 8.79, 3.60), (x1, 9.72, h))],
            CREAM, w, 0)
    L.planks('wife_floor', (7.36, y0 + 0.06), (x1, y1 - 0.06), WIFE_FLOOR, 'oak_floor', 'L2/Floor', seed=12)
    # The steps up to it reach over the stair well, on a plastered underside of their own.
    L.box('wife_steps_under', (6.84, 8.74, L2 - 0.30), (8.03, 10.09, L2 - 0.01), CREAM, w, 0)
    n = 5
    for i in range(n):
        z = L2 + (WIFE_FLOOR - L2) * (i + 1) / n
        a = 6.36 + 0.2 * i
        L.box('wife_step%d' % i, (a, 8.80, L2 if i else L2 - 0.01), (a + 0.22 if i < n - 1 else 7.37, 9.71, z), 'oak_stair', 'L2/Floor', 0.003)


def stair():
    w = 'L1/Stair'
    x0, x1 = STAIR_X
    top = lambda y: (STAIR_FOOT - y) / GOING * RISE
    for i in range(STEPS - 1):
        y1 = STAIR_FOOT - i * GOING
        z = (i + 1) * RISE
        # Tread and riser as separate boards, the tread's edge a hair proud, as joiners leave it.
        L.box('tread%02d' % i, (x0, y1 - GOING, z - 0.03), (x1, y1 + 0.006, z), 'oak_stair', w, 0.003)
        L.box('riser%02d' % i, (x0, y1 - 0.02, z - RISE + 0.0005), (x1, y1, z - 0.0305), 'oak_stair', w, 0.001)
    L.box('riser_top', (x0, STAIR_HEAD - 0.02, L2 - RISE), (x1, STAIR_HEAD, L2 - 0.013), 'oak_stair', w, 0.001)
    # Underside: a plastered slope, open below it towards the court.
    # `top` runs through the inner corners of the steps; the plaster stays under the boards.
    d = 0.28
    side = [(STAIR_FOOT - 0.07, -0.01), (STAIR_HEAD, top(STAIR_HEAD) - 0.035), (STAIR_HEAD, top(STAIR_HEAD) - d),
            (STAIR_FOOT - d / RISE * GOING, -0.01)]
    plate('stair_soffit', 'x', (x0, x1), side, CREAM, w)
    # The wall between hall and stair: everything above the slope, so that the hall looks
    # through to the court under the stair.
    slope = lambda y: top(y) - d
    foot = STAIR_FOOT + 0.10
    wall_outline = [(5.16, L1_CEILING + 0.33), (5.16, slope(5.16)), (STAIR_FOOT - d / RISE * GOING, 0.0), (foot, 0.0),
                    (foot, L1_CEILING + 0.33)]
    plate('stair_wall', 'x', (6.72, x0), wall_outline, CREAM, w)
    # Parapet of the well upstairs with an oak capping, and the handrail.
    L.box('well_parapet', (6.72, 5.16, L2 - 0.02), (x0, 8.10, L2 + 0.86), CREAM, 'L2/Walls', 0.002)
    L.box('well_parapet_s', (6.72, 5.16, L2 - 0.4), (x0, 5.28, L2 + 0.86), CREAM, 'L2/Walls', 0.002)
    L.box('well_cap', (6.70, 5.14, L2 + 0.86), (x0 + 0.02, 8.10, L2 + 0.90), 'oak_stair', 'L2/Walls', 0.004, 2)
    a, b = (x0 + 0.075, 9.95, top(9.95) + 1.0), (x0 + 0.075, 5.35, top(5.35) + 1.0)
    L.tube('handrail', [a, b], 0.019, 'oak_stair', w)
    for t in (0.06, 0.35, 0.65, 0.94):
        p = Vector(a).lerp(Vector(b), t)
        L.tube('rail_bracket', [(x0, p.y, p.z - 0.05), (p.x, p.y, p.z - 0.05), (p.x, p.y, p.z - 0.015)], 0.006, 'steel_satin', w, fillet=0.02)


def plate(name, axis, span, outline, mat, where):
    """A flat piece cut to an outline in the (y, z) plane and as thick as `span` along x
    (axis 'x'), or in (x, z) and thick along y (axis 'y')."""
    bm = bmesh.new()
    a, b = span
    P = (lambda u, v, d: (d, u, v)) if axis == 'x' else (lambda u, v, d: (u, d, v))
    one = [bm.verts.new(P(u, v, a)) for u, v in outline]
    two = [bm.verts.new(P(u, v, b)) for u, v in outline]
    bm.faces.new(one)
    bm.faces.new(list(reversed(two)))
    for i in range(len(one)):
        j = (i + 1) % len(one)
        bm.faces.new((one[j], one[i], two[i], two[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.from_bmesh(name, bm, mat, where)


def glazing():
    W = L.window
    o = lambda r: (r[:2], r[2:])
    sill = 0.03
    W('w_living_front', 'x', 0, *o(LIVING_FRONT), face=-1, parts=2, sashes=(1,))
    W('w_dining_front', 'x', 0, *o(DINING_FRONT), face=-1, parts=3, sashes=(0,))
    W('w_living_back', 'x', 5.76, *o(LIVING_BACK), face=1, parts=(0.66,), sashes=(1,), depth=0.12)
    W('w_clerestory', 'x', 5.76, *o(CLERESTORY), face=1, parts=2, sill=sill)
    W('w_hall_sliding', 'y', 5.04, *o(HALL_SLIDING), face=-1, parts=2, sashes=(0,), depth=0.12)
    W('w_hall_tall', 'y', 5.04, *o(HALL_TALL), face=-1, parts=1)
    W('w_hall_strip', 'y', 5.04, *o(HALL_STRIP), face=-1, parts=(0.8,), sashes=(1,), sill=sill)
    W('w_entry_north', 'x', 15.06, *o(ENTRY_NORTH), face=1, parts=1, sill=sill)
    W('w_study', 'x', 10.92, *o(STUDY_COURT), face=-1, parts=(0.72,), sashes=(1,), sill=sill)
    W('w_front_a', 'x', 0, *o(L2_FRONT[0]), face=-1, parts=2, sashes=(0,), sill=sill)
    W('w_front_b', 'x', 0, *o(L2_FRONT[1]), face=-1, parts=(0.76,), sashes=(1,), sill=sill)
    W('w_front_c', 'x', 0, *o(L2_FRONT[2]), face=-1, parts=1, sill=sill)
    W('w_master', 'x', 5.22, *o(MASTER_COURT), face=1, parts=(0.28,), sashes=(0,), sill=sill)
    W('w_daughter', 'x', 10.92, *o(DAUGHTER_COURT), face=-1, parts=(0.75,), sashes=(1,), sill=sill)
    W('w_wife', 'y', 8.28, *o(WIFE_COURT), face=1, parts=(0.6,), sashes=(1,), sill=sill)
    W('w_family', 'x', 15.06, *o(FAMILY_NORTH), face=1, parts=2, sashes=(1,), sill=sill)
    W('w_son', 'x', 15.06, *o(SON_NORTH), face=1, parts=(0.22,), sashes=(0,), sill=sill)
    W('w_daughter_n', 'x', 15.06, *o(DAUGHTER_NORTH), face=1, parts=(0.5,), sashes=(1,), sill=sill)
    # The stair crosses its window: a band of render outside, two triangles of glass.
    y0, y1, z0, z1 = STAIR_GLASS
    top = lambda y: (STAIR_FOOT - y) / GOING * RISE
    W('w_stair', 'y', 8.28, (y0, y1), (z0, z1), face=1, parts=1)
    low, high = lambda y: top(y) - 0.28, lambda y: top(y) + RISE + 0.02
    ys = lambda f, z: STAIR_FOOT - (z + (0 - f(STAIR_FOOT))) / RISE * GOING
    band = [(y1, 0.0), (ys(low, 0.0), 0.0), (y0, min(z1, low(y0))), (y0, z1), (ys(high, z1), z1), (y1, max(0, high(y1)))]
    plate('stair_band', 'x', (8.16, 8.24), band, DARK, 'Shell')
    plate('stair_band_in', 'x', (8.03, 8.12), band, CREAM, 'Shell')


def leaf(name, axis, at, span, z, mat, where, thick=0.045, handle=1, lever='steel_satin', frame='steel_black'):
    """A flush door in a thin frame. handle: 1 puts the lever at the far end of the span, 0 at the near."""
    a, b = span
    P = (lambda u, d, h: (u, at + d, h)) if axis == 'x' else (lambda u, d, h: (at + d, u, h))
    B = lambda n, u, v, d, e, h, k, m, bev=0.002: L.box(
        n, [min(p, q) for p, q in zip(P(u, d, h), P(v, e, k))], [max(p, q) for p, q in zip(P(u, d, h), P(v, e, k))], m, where, bev)
    B(name + '_leaf', a + 0.022, b - 0.022, -thick / 2, thick / 2, z[0] + 0.006, z[1] - 0.022, mat)
    for u, v, h, k in ((a, a + 0.018, z[0], z[1]), (b - 0.018, b, z[0], z[1]), (a, b, z[1] - 0.018, z[1])):
        B(name + '_frame', u, v, -0.062, 0.062, h, k, frame)
    x = b - 0.085 if handle else a + 0.085
    s = -1 if handle else 1
    for d in (1, -1):
        e = d * thick / 2
        L.tube(name + '_lever', [P(x, e, z[0] + 1.0), P(x, e + d * 0.05, z[0] + 1.0), P(x + s * 0.12, e + d * 0.05, z[0] + 1.0)],
               0.009, lever, where, fillet=0.015)
        L.cylinder(name + '_rose', P(x, e, z[0] + 1.0), P(x, e + d * 0.008, z[0] + 1.0), 0.024, lever, where)


def doors():
    d = 'L1/Doors'
    # Entrance: a broad navy steel leaf with a full-height pull, under a thin steel canopy.
    a, b, z0, z1 = ENTRANCE
    L.box('entrance_leaf', (a + 0.03, 10.965, z0 + 0.008), (b - 0.03, 11.035, z1 - 0.03), 'steel_navy', d, 0.003)
    for i, (u, v, h, k) in enumerate(((a, a + 0.03, z0, z1), (b - 0.03, b, z0, z1), (a, b, z1 - 0.03, z1))):
        L.box('entrance_frame%d' % i, (u, 10.94, h), (v, 11.10, k), 'steel_black', d, 0.002)
    L.tube('entrance_pull', [(b - 0.14, 10.965, 0.45), (b - 0.14, 10.90, 0.45), (b - 0.14, 10.90, 1.75), (b - 0.14, 10.965, 1.75)],
           0.011, 'steel_satin', d, fillet=0.02)
    L.box('entrance_lock', (b - 0.17, 10.955, 1.02), (b - 0.11, 10.966, 1.18), 'plastic_black', d, 0.004, 2)
    L.box('entrance_canopy', (10.25, 9.75, 2.40), (12.30, 10.93, 2.47), 'steel_black', 'Shell', 0.004)
    L.box('entrance_canopy_lamp', (11.2, 10.3, 2.394), (11.32, 10.42, 2.401), 'glow_soft', 'Shell', 0)
    door = L2 + 2.12
    u = 'L2/Doors'
    leaf('door_spare', 'x', 2.82, (6.63, 7.53), (L2, door), 'laminate_cream', u, frame='laminate_cream')
    leaf('door_wc', 'x', 2.82, (9.22, 10.04), (L2, door), 'laminate_cream', u, frame='laminate_cream')
    leaf('door_shower', 'x', 2.82, (11.68, 12.50), (L2, door), 'laminate_cream', u, frame='laminate_cream', handle=0)


def light_well():
    """Living room: double height, daylight from the clerestory falling between three deep beams."""
    w = 'L2/Walls'
    # The wall that closes the well towards the upper floor, with an inner window.
    L.wall('well_east', 'y', 5.04, (0.25, 5.51), (L1_CEILING, L2_CEILING), 0.14, [(2.17, 4.90, 3.75, 5.30)], CREAM, 'stucco_cream', CREAM, w, 1)
    L.window('well_window', 'y', 5.04, (2.17, 4.90), (3.75, 5.30), face=1, parts=2, where='L2/Windows', setback=0.03, depth=0.07, mat='frame_dark')
    # Rough cream render like the outside wall, above the panelling on the west side.
    L.box('well_west_render', (0.245, 0.25, 2.42), (0.262, 5.51, 5.5), 'stucco_cream', w, 0)
    L.box('well_ceiling', (0.2, 0.2, 5.50), (4.95, 5.55, 5.58), 'ceiling_white', w, 0)
    for i, (a, b) in enumerate(((1.14, 1.66), (2.61, 3.13), (4.045, 4.565))):
        L.box('beam%d' % i, (0.24, a, 4.12), (4.92, b, 4.80), CREAM, w, 0.003)


def coping(name, pts, where='Roof', mat='cap_metal', width=0.29, inside=0.02):
    """Folded metal along the wall tops: a top sheet and a small drip outside and inside."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        d = (b - a).normalized()
        n = Vector((-d.y, d.x, 0))  # inwards when the outline runs counter-clockwise
        lo_hi = []
        for s, t, h, k in ((-0.02, width, PARAPET, PARAPET + 0.012), (-0.02, -0.018, PARAPET - 0.05, PARAPET + 0.006),
                           (width - 0.002, width, PARAPET - 0.04, PARAPET + 0.006)):
            p, q = a + n * s - d * 0.02, b + n * t + d * (0.02 if i < 99 else 0)
            lo_hi.append(((min(p.x, q.x), min(p.y, q.y), h), (max(p.x, q.x), max(p.y, q.y), k)))
        L.boxes('%s%d' % (name, i), lo_hi, mat, where, 0.0015)


def roof():
    r = 'Roof'
    z = ROOF
    L.boxes('roof_gravel', [((4.80, 0.2, z - 0.2), (19.0, 5.02, z)), ((5.2, 5.02, z - 0.2), (8.08, 11.12, z)),
                            ((5.2, 11.12, z - 0.2), (18.1, 14.86, z)), ((2.2, 0.2, z - 0.2), (4.8, 0.52, z)),
                            ((0.2, 4.50, z - 0.2), (4.8, 5.56, z))], 'gravel_roof', r, 0)
    # The small sunken court above the living room.
    L.box('court_floor', (0.2, 0.2, 5.60), (4.6, 4.4, 5.73), 'gravel_roof', r, 0)
    L.wall('rc_n', 'x', 4.35, (0.25, 4.80), (5.6, PARAPET), 0.21, (), DARK, DARK, DARK, r, -1)
    L.wall('rc_e', 'y', 4.58, (0.55, 4.56), (5.6, PARAPET), 0.22, (), DARK, DARK, DARK, r, -1)
    L.wall('rc_s', 'x', 0.76, (2.08, 4.80), (5.6, PARAPET), 0.21, (), DARK, DARK, DARK, r, 1)
    L.wall('rc_w', 'y', 2.29, (0.0, 0.76), (5.73, PARAPET), 0.21, (), DARK, DARK, DARK, r, 1)
    coping('cope_out', [(2.08, 0), (19.20, 0), (19.20, 5.22), (8.28, 5.22), (8.28, 10.92), (18.30, 10.92), (18.30, 15.06),
                        (5.04, 15.06), (5.04, 5.76), (0, 5.76), (0, 0), (0.48, 0)])
    for n, a, b in (('n', (0.25, 4.35), (4.80, 4.56)), ('e', (4.58, 0.55), (4.80, 4.35)), ('s', (2.08, 0.55), (4.80, 0.76))):
        L.box('cope_rc_' + n, (a[0] - 0.015, a[1] - 0.015, PARAPET), (b[0] + 0.015, b[1] + 0.015, PARAPET + 0.012), 'cap_metal', r)
    L.box('cope_sill', (0.46, -0.02, 5.73), (2.10, 0.27, 5.745), 'cap_metal', r)
