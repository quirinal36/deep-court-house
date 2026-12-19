"""The kitchen, after the film (16:25-17:30): a steel niche with range and louvred hood, folding
cream doors with black edge strips that hide a small pantry, and a long steel island.
The range is in kitchen_range.py, tools and finishes are in kitchen_kit.py."""
import math
import random

import bmesh
from mathutils import Matrix, Vector

from . import lib as L
from .cameras import CAMERAS
from .kitchen_kit import (along_y, basin, bend, bottle, circle, done, drain, drawn, finishes, frame, jar, lathe, lemon, moved, plate, print_, round_, rrect,
                          settle, square, sticker, sweep, tap, twigs, W)
from .kitchen_range import stove
from .plan import L1_CEILING

LAMPS = 'Light/Kitchen'
WARM = (1.0, 0.80, 0.58)  # about 2900 K

EAST, SOUTH, NORTH = 11.15, 0.25, 4.97  # the plastered walls
FRONT = 10.49  # face of the cupboards along the east wall
NORTH_FRONT = 4.37  # face of the cupboards along the north wall
WEST_END = 8.40  # where those begin; the wall with the switches is left free
# Two frames of the film solved together (16:25 and 17:30) put the niche's south end at 2.85. Its
# north end runs on behind the north cupboards, so that the little oven is half hidden, as in the film.
NICHE = (2.848, 4.648)  # y
TOP = 2.40  # everything stops under one line
COUNTER = 0.90
STOVE = NICHE[0] + 0.906  # its left side
NORTH_END = FRONT - 0.016  # the north cupboards stop short of the counter's nose
# Solved from the same frames: level with the niche's south end, running almost to the window. The
# film has x 7.96-9.26; it stands 0.2 further east here, to leave room behind the dining chairs.
ISLAND = (8.20, 0.70, 9.42, 2.814)


def on_island(u, v, z=0.0):
    """u from its west edge, v from its north end, z above the steel."""
    return ISLAND[0] + u, ISLAND[3] - v, COUNTER + z


CAMERAS.update({
    # The film's frame 17:30, by its vanishing points and the heights of counter and doors.
    'kitchen_film': dict(eye=(6.43, 2.52, 1.47), look=(10.49, 2.32, 1.31), fov=70.5, ev=3.0, wb=6200, ev_dusk=3.2, wb_dusk=5000, level=True),
    'kitchen_range': dict(eye=(10.00, 2.918, 1.60), look=(10.74, 3.388, 0.90), fov=62, ev=1.9, wb=5500, dof=8),
    'kitchen_wide': dict(eye=(5.6, 3.0, 1.5), look=(11.2, 2.6, 1.42), fov=62, ev=2.9, wb=6200, level=True),
    'kitchen_window': dict(eye=(7.75, 3.95, 1.50), look=(9.05, 0.3, 1.10), fov=74, ev=2.2, wb=5900, level=True),
    # Details: the sink, the niche's corner, the pantry's shelf, the oven door.
    'kitchen_sink': dict(eye=(8.00, 3.35, 1.42), look=(9.05, 2.30, 0.95), fov=52, ev=2.2, wb=5600, dof=5.6),
    'kitchen_counter': dict(eye=(9.95, 3.72, 1.34), look=(10.82, 4.14, 1.00), fov=50, ev=2.2, wb=5500, dof=8),
    'kitchen_pantry': dict(eye=(9.72, 1.95, 1.50), look=(10.95, 2.05, 1.34), fov=62, ev=2.2, wb=5500, dof=8),
    'kitchen_gloves': dict(eye=(9.72, 3.30, 0.92), look=(10.42, 3.42, 0.60), fov=46, ev=2.2, wb=5500, dof=8),
})


def build():
    finishes()
    soffit()
    north_doors()
    east_doors()
    niche()
    stove(EAST - 0.025, STOVE)
    counter()
    counter_things()
    pantry()
    island()
    island_things()
    lamps()
    settle()


# ---------------------------------------------------------------- cream doors
def soffit():
    c = L1_CEILING + 0.01
    L.box('kit_soffit_e', (FRONT, SOUTH - 0.01, TOP), (EAST + 0.01, NORTH + 0.01, c), 'plaster_cream', W, 0)
    L.box('kit_soffit_n', (WEST_END, NORTH_FRONT, TOP), (FRONT, NORTH + 0.01, c), 'plaster_cream', W, 0)
    # One thin black line under it, over doors and niche alike.
    L.boxes('kit_track', [((FRONT + 0.001, SOUTH, 2.388), (FRONT + 0.03, NORTH_FRONT, TOP)),
                          ((WEST_END, NORTH_FRONT + 0.001, 2.388), (FRONT, NORTH_FRONT + 0.03, TOP))], 'kit_black', W, 0.0005)


def door(name, p, q, joint):
    """One leaf of a folding pair, its face from p to q in plan (looking at it: left to right).
    joint: the end (0 or 1) where it is hinged to its partner; a thin inlay runs beside it."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    w = (q - p).length
    z0, z1 = 0.012, 2.385
    bm = bmesh.new()
    L.add_box(bm, (0.001, 0.0012, z0), (w - 0.001, 0.0228, z1), 0.0006, 1)
    edge, line, at = 0.012, 0.010, 0.072  # 17:30: joint 24 mm, inlays 72 mm to either side of it
    cut = at if joint == 0 else w - at
    for a, b in ((edge, cut - line / 2), (cut + line / 2, w - edge)):
        for d0, d1 in ((0, 0.004), (0.020, 0.024)):
            L.add_box(bm, (a, d0, z0 + 0.004), (b, d1, z1 - 0.004), 0.0005, 0)
    bmesh.ops.transform(bm, matrix=frame(p, q - p), verts=bm.verts)
    return L.from_bmesh(name, bm, ['laminate_cream', 'kit_black'], W)


def pair(name, a, b, folded=None, out=None):
    """Two leaves between plan points a and b. folded: how wide the pair stands when pushed
    together, its ridge towards `out`."""
    a, b = Vector(a), Vector(b)
    if folded is None:
        m = (a + b) / 2
        door(name + '0', a, m, 1)
        door(name + '1', m, b, 0)
        return
    d, out = (b - a).normalized(), Vector(out)
    leaf = (b - a).length / 2
    ridge = a + d * folded / 2 + out * math.sqrt(leaf ** 2 - (folded / 2) ** 2)
    door(name + '0', a, ridge - d * 0.004, 1)
    door(name + '1', ridge + d * 0.004, a + d * folded, 0)
    for z in (0.25, 1.2, 2.10):  # hinges behind the ridge
        c = ridge - out * 0.034
        L.cylinder(name + '_hinge', (*c, z), (*c, z + 0.07), 0.005, 'kit_black', W, 10)


def north_doors():
    mid = (WEST_END + NORTH_END) / 2
    pair('kit_north_a', (WEST_END + 0.004, NORTH_FRONT), (mid - 0.0015, NORTH_FRONT))
    pair('kit_north_b', (mid + 0.0015, NORTH_FRONT), (NORTH_END - 0.001, NORTH_FRONT))
    L.box('kit_north_body', (WEST_END + 0.022, NORTH_FRONT + 0.03, 0.0), (NORTH_END, NORTH - 0.002, 2.388), 'kit_black', W, 0)
    # Its end inside the niche, lined with steel like the rest.
    L.box('kit_north_lining', (NORTH_END + 0.001, NORTH_FRONT + 0.03, 0.92), (NORTH_END + 0.003, NICHE[1] - 0.013, 2.19), 'kit_steel', W, 0)
    # The end seen from the living room.
    L.boxes('kit_north_end', [((WEST_END + 0.001, NORTH_FRONT + 0.034, 0.012), (WEST_END + 0.021, NORTH - 0.001, 2.386), 0),
                              ((WEST_END + 0.0015, NORTH_FRONT + 0.026, 0.0), (WEST_END + 0.022, NORTH_FRONT + 0.033, 2.386), 1)],
            ['laminate_cream', 'kit_black'], W, 0.0008)


def east_doors():
    y1 = NICHE[0] - 0.004
    mid = (SOUTH + 0.008 + y1) / 2
    # The northern pair stands open, as in the film.
    pair('kit_east_a', (FRONT, y1), (FRONT, mid + 0.0015), 0.40, (-1, 0))
    pair('kit_east_b', (FRONT, mid - 0.0015), (FRONT, SOUTH + 0.008))
    L.box('kit_east_filler', (FRONT + 0.004, SOUTH, 0), (FRONT + 0.03, SOUTH + 0.007, 2.388), 'kit_black', W, 0)


# ---------------------------------------------------------------- niche
def niche():
    y0, y1 = NICHE
    back = EAST - 0.025
    L.boxes('kit_niche', [((back, y0, 0.86), (EAST - 0.001, y1, TOP)),
                          ((FRONT + 0.004, y0, 0.0), (back, y0 + 0.012, TOP - 0.013)),
                          ((FRONT + 0.004, y1 - 0.012, 0.0), (back, y1, TOP - 0.013))], 'kit_steel', W, 0.001)
    L.boxes('kit_niche_edge', [((FRONT - 0.002, y0 - 0.003, 0), (FRONT + 0.004, y0 + 0.014, 2.388)),
                               ((NORTH_END + 0.0005, NORTH_FRONT - 0.003, 0), (NORTH_END + 0.005, NORTH_FRONT + 0.03, 2.388))], 'kit_black', W, 0.0008)
    # Hood: a steel fascia with a folded lip, and a row of baffle filters lying under it.
    a, b = y0 + 0.013, y1 - 0.013
    z = 2.195
    L.boxes('kit_hood', [((FRONT + 0.006, a, z), (FRONT + 0.0085, b, 2.387)), ((FRONT + 0.006, a, z - 0.0015), (FRONT + 0.045, b, z + 0.001)),
                         ((back - 0.035, a, z - 0.0015), (back, b, z + 0.001))], 'kit_steel', W, 0.0008)
    L.box('kit_hood_dark', (FRONT + 0.012, a, z + 0.055), (back, b, z + 0.06), 'kit_black', W, 0)
    bm = bmesh.new()
    x0, x1 = FRONT + 0.046, back - 0.036
    n, k = 4, 11
    w = (b - a) / n
    for i in range(n):
        c, d = a + i * w + 0.0015, a + (i + 1) * w - 0.0015
        for lo, hi in (((x0, c, z - 0.004), (x1, c + 0.009, z + 0.030)), ((x0, d - 0.009, z - 0.004), (x1, d, z + 0.030)),
                       ((x0, c, z - 0.004), (x0 + 0.008, d, z + 0.030)), ((x1 - 0.010, c, z - 0.004), (x1, d, z + 0.030))):
            L.add_box(bm, lo, hi, 0.0015)
        for j in range(k):
            # Louvres, steep enough to show the dark between them, as in the film.
            y = c + 0.009 + (d - c - 0.018) * (j + 0.5) / k
            s = set(bm.verts)
            L.add_box(bm, (x0 + 0.007, -0.0175, -0.0008), (x1 - 0.009, 0.0175, 0.0008), 0.0005)
            moved(bm, s, Matrix.Translation((0, y, z + 0.013)) @ Matrix.Rotation(math.radians(50), 4, 'X'))
    done('kit_hood_filters', bm, 'kit_steel_v', W)


def counter():
    y0, y1 = STOVE + 0.003, NICHE[1] - 0.013
    back = EAST - 0.026
    x = FRONT + 0.004
    bm = bmesh.new()
    plate(bm, rrect(x - 0.012, y0, back, y1, 0.002, 2), [], COUNTER - 0.04, COUNTER, ease=0.002)
    L.add_box(bm, (back - 0.0015, y0, COUNTER - 0.001), (back, y1, COUNTER + 0.02), 0.0005)
    along_y(done('kit_counter', bm, 'kit_steel_v', W), (x - 0.012, y0, back, y1))
    L.boxes('kit_counter_fronts', [((x, y0 + 0.002, a), (x + 0.02, y1 - 0.002, b)) for a, b in ((0.108, 0.470), (0.476, 0.836))],
            'kit_steel_dark', W, 0.0012)
    L.box('kit_counter_body', (x + 0.021, y0 + 0.001, 0.105), (back, y1, COUNTER - 0.041), 'kit_black', W, 0)
    L.box('kit_counter_plinth', (x + 0.06, y0, 0), (x + 0.075, y1, 0.105), 'kit_black', W, 0)


# ---------------------------------------------------------------- things to cook with
def counter_things():
    z, s = COUNTER, STOVE  # y counts from the stove
    toaster((10.80, s + 0.859, z))
    spices(10.665, s + 0.259, z)
    bottle('oil', (10.955, s + 0.329, z), 0.031, 0.27, 'kit_green', 'kit_black', 0.6, 0.36, 'paper', 'olive', 3.5)
    bottle('vinegar', (10.975, s + 0.409, z), 0.028, 0.245, 'kit_brown', 'kit_red', 0.6, 0.36, 'paper', 'vinegar', 3.4)
    bottle('spray', (10.80, s + 0.214, z), 0.026, 0.205, 'plastic_white', 'plastic_white', 0.72, 0.5)
    tool_can(Vector((10.96, s + 0.082, z)))
    knife_block((10.982, s + 0.259, z))

    # Boards lean against the steel.
    back = EAST - 0.0265
    for name, y, w, h, t, m_, lean, off in (('board_a', s + 0.644, 0.24, 0.36, 0.020, 'walnut', 7, 0), ('board_b', s + 0.524, 0.20, 0.29, 0.016, 'oak_panel', 9, 0.0215)):
        bm = bmesh.new()
        plate(bm, rrect(-w / 2, 0, w / 2, h, 0.022), [circle(0, h - 0.035, 0.011, 20)], 0, t, ease=0.003)
        a = math.radians(lean)
        # Local y runs up the board and z out of its face, into the room (-x).
        up, face = Vector((math.sin(a), 0, math.cos(a))), Vector((-math.cos(a), 0, math.sin(a)))
        m = Matrix((up.cross(face), up, face)).transposed().to_4x4()
        m.translation = (back - h * math.sin(a) - off - 0.001, y, z + 0.0005)
        moved(bm, (), m)
        done(name, bm, m_, W)


def toaster(corner):
    """A small enamelled oven in the corner of the niche."""
    bm = bmesh.new()
    w, d, h = 0.36, 0.25, 0.215
    L.add_box(bm, (0, 0.012, 0.012), (w, d, h), 0.012, 0, 4)
    L.add_box(bm, (0.012, 0.0, 0.022), (0.268, 0.014, h - 0.014), 0.003, 1, 2)
    L.add_box(bm, (0.026, -0.0012, 0.040), (0.254, 0.002, h - 0.052), 0.0008, 2)
    L.add_box(bm, (0.276, 0.004, 0.022), (w - 0.012, 0.014, h - 0.014), 0.003, 0, 2)
    sweep(bm, bend([(0.04, 0.002, h - 0.034), (0.04, -0.026, h - 0.034), (0.24, -0.026, h - 0.034), (0.24, 0.002, h - 0.034)], 0.008), round_(0.0045), 3)
    for k in (0.062, 0.135):
        lathe(bm, [(0.0175, 0), (0.0165, 0.014), (0.015, 0.016), (0, 0.016)], (0.312, 0.004, k + 0.01), (0, -1, 0), 28, 3)
        L.add_box(bm, (0.311, -0.0128, k + 0.013), (0.313, -0.0118, k + 0.025), 0, 2)
    for x in (0.03, w - 0.03):
        for y in (0.03, d - 0.03):
            lathe(bm, [(0, 0), (0.011, 0), (0.011, 0.013)], (x, y, 0), index=2, sides=14)
    moved(bm, (), frame(corner, (0, -1, 0)) @ Matrix.Rotation(-0.05, 4, 'Z'))
    done('toaster', bm, ['plastic_white', 'kit_spun', 'kit_oven_glass', 'kit_chrome'], W)


def spices(x0, y0, z):
    """Two rows of salt and spice in a wire basket, two more jars beside it."""
    wx, wy = 0.125, 0.215
    wire = bmesh.new()
    r = round_(0.0016, 8)
    for h in (0.006, 0.045, 0.072):
        sweep(wire, bend([(x0, y0, z + h), (x0 + wx, y0, z + h), (x0 + wx, y0 + wy, z + h), (x0, y0 + wy, z + h)], 0.012, 5, True), r, closed=True)
    for i in range(6):
        y = y0 + wy * (i + 0.5) / 6
        sweep(wire, bend([(x0, y, z + 0.072), (x0, y, z + 0.0045), (x0 + wx, y, z + 0.0045), (x0 + wx, y, z + 0.072)], 0.006, 4), r)
    done('spice_basket', wire, 'kit_chrome', W)
    rnd = random.Random(8)
    fills = ['kit_salt', 'kit_salt', 'kit_spice', 'kit_salt', 'kit_salt', 'kit_herb', 'kit_salt', 'kit_spice']
    for i in range(8):
        a, b = i % 4, i // 4
        at = (x0 + 0.034 + b * 0.058 + rnd.uniform(-0.002, 0.002), y0 + 0.030 + a * 0.0517 + rnd.uniform(-0.002, 0.002), z + 0.0062)
        jar('spice%d' % i, at, 0.0235, 0.098, fills[i], 'plastic_white', rnd.uniform(0.6, 0.95), label='salt' if i % 4 == 0 else None)
    jar('spice_green', (x0 + 0.005, y0 - 0.062, z), 0.021, 0.098, 'kit_herb', 'kit_green', 0.7, label='herb')
    jar('spice_low', (x0 + 0.062, y0 - 0.085, z), 0.0225, 0.088, 'kit_spice', 'kit_olive', 0.85, label='pepper')


def tool_can(at):
    bm = bmesh.new()
    R, H = 0.052, 0.150
    lathe(bm, [(0, 0.001), (R - 0.002, 0.001), (R, 0.003), (R, H - 0.004), (R + 0.0015, H - 0.002), (R, H), (R - 0.0015, H - 0.002), (R - 0.0015, 0.004), (0, 0.004)], at)
    done('tool_can', bm, 'kit_steel_v', W)
    bm = bmesh.new()
    STEEL, RED, WOOD, BLACK = range(4)
    tools = [(0.4, 0.30, STEEL, 'ladle'), (1.2, 0.34, WOOD, 'spoon'), (2.0, 0.31, RED, 'turner'), (2.9, 0.29, RED, 'spoon'), (3.6, 0.33, BLACK, 'turner'),
             (4.3, 0.30, WOOD, 'turner'), (5.1, 0.28, RED, 'whisk'), (5.8, 0.32, STEEL, 'spoon')]
    for a, l, i, kind in tools:
        out = Vector((math.cos(a), math.sin(a), 0))
        foot, rim = at - out * 0.022 + Vector((0, 0, 0.006)), at + out * 0.044 + Vector((0, 0, H))
        d = (rim - foot).normalized()  # every tool leans on the rim of the can
        side = d.cross(out).normalized()
        n = side.cross(d).normalized()
        hang, head = foot + d * l * 0.74, foot + d * l
        sweep(bm, [foot, foot + d * l * 0.4, hang], square(0.009, 0.006, 0.002) if i else square(0.007, 0.004, 0.001), i, up=n)
        s = set(bm.verts)
        if kind == 'turner':
            L.add_box(bm, (-0.032, -0.0016, -0.045), (0.032, 0.0016, 0.045), 0.0012, i)
            m = Matrix((side, n, d)).transposed().to_4x4()
        elif kind == 'whisk':
            for q in range(5):
                t = math.pi * q / 5
                u = side * math.cos(t) + n * math.sin(t)
                sweep(bm, bend([hang, hang + d * 0.035 + u * 0.026, hang + d * 0.085 + u * 0.026, hang + d * 0.105, hang + d * 0.085 - u * 0.026,
                                hang + d * 0.035 - u * 0.026, hang], 0.03, 5), round_(0.0009, 6), STEEL)
            continue
        else:
            q = 0.030 if kind == 'ladle' else 0.024
            lathe(bm, [(0, -0.010), (0.4, -0.0095), (0.75, -0.0065), (1, 0), (0.95, 0.0005), (0.72, -0.0045), (0.4, -0.0072), (0, -0.0078)], sides=24, index=i)
            m = Matrix((side * q, d * q * 1.4, n * 1.2)).transposed().to_4x4()
        m.translation = head
        moved(bm, s, m)
    done('tools', bm, ['kit_tap', 'kit_red', 'oak_shelf', 'plastic_black'], W)


def knife_block(at):
    bm = bmesh.new()
    w = 0.088
    side = [(0.030, 0), (0.135, 0), (0.135, 0.240), (0.045, 0.190)]  # depth, height
    a = [bm.verts.new((0, y, z)) for y, z in side]
    b = [bm.verts.new((w, y, z)) for y, z in side]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    bridge_ = [(a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]) for i in range(4)]
    for f in bridge_:
        bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect='EDGES')
    d = Vector((0, -0.05, 0.09)).normalized()
    for x, t, l in ((0.020, 0.28, 0.112), (0.044, 0.30, 0.118), (0.068, 0.27, 0.108), (0.030, 0.72, 0.095), (0.058, 0.74, 0.098)):
        p = Vector((x, 0.045 + 0.09 * t, 0.190 + 0.05 * t))
        sweep(bm, [p - d * 0.002, p + d * 0.008], square(0.003, 0.021, 0.001), 2, up=(0, 1, 0.5))
        sweep(bm, [p + d * 0.008, p + d * 0.012, p + d * l * 0.5, p + d * (l - 0.006), p + d * l], square(0.014, 0.023, 0.0045), 1, up=(0, 1, 0.5), scale=[0.9, 1, 0.94, 1.04, 0.85])
    moved(bm, (), frame((at[0], at[1] + w / 2, at[2]), (0, -1, 0)))
    done('knife_block', bm, ['walnut', 'plastic_black', 'kit_tap'], W)


# ---------------------------------------------------------------- pantry
def front(i, where, dx, dy, dz):
    """The printed face of a carton."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    x, y = -dx / 2 - 0.0004, dy / 2 - 0.0008
    f = bm.faces.new([bm.verts.new(where @ Vector(p)) for p in ((x, y, 0.0008), (x, -y, 0.0008), (x, -y, dz - 0.0008), (x, y, dz - 0.0008))])
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    f.normal_update()
    L.from_bmesh('carton_face%d' % i, bm, print_(('pasta', 'tea', 'black_tea', 'rice')[i]), W, uv=False)


def pantry():
    # Built when the niche ended at 2.57; t moves it along with the niche.
    t = NICHE[0] - 2.57
    y0, y1 = 1.03 + t, 2.545 + t
    back = EAST - 0.022
    K = 'kit_black'
    L.boxes('pantry_black', [((FRONT + 0.032, SOUTH + 0.001, 0.0), (EAST - 0.002, y0, 2.387)), ((FRONT + 0.032, y1, 0.0), (EAST - 0.002, NICHE[0] - 0.001, 2.387)),
                             ((back, y0, 0.0), (EAST - 0.002, y1, 2.387)), ((10.640, y0, 1.975), (back, y1, 2.387)),
                             ((10.790, y0, 1.540), (back, y1, 1.562)), ((10.66, y0, 0.0), (10.675, y1, 0.105))], K, W, 0.001)
    # Two flaps above, in the same cream.
    split = 1.63 + t
    L.boxes('pantry_flaps', [((10.618, y0 + 0.004, 1.985), (10.638, split - 0.004, 2.235)), ((10.618, split + 0.004, 1.985), (10.638, y1 - 0.004, 2.235))],
            'laminate_cream', W, 0.001)
    L.box('pantry_back', (back - 0.004, y0 + 0.001, COUNTER - 0.02), (back - 0.0005, y1 - 0.001, 1.5395), 'kit_steel', W, 0.0008)
    x = 10.60
    bm = bmesh.new()
    hole = basin(bm, (10.715, 1.74 + t, 11.005, 2.17 + t), 0.028, COUNTER, 0.15)
    plate(bm, rrect(x, y0 + 0.001, back - 0.005, y1 - 0.001, 0.002, 2), [hole], COUNTER - 0.04, COUNTER, ease=0.002, bowls=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    drain(bm, 10.86, 1.955 + t, COUNTER - 0.15, 0.036)
    along_y(done('pantry_counter', bm, ['kit_steel_v', K], W))
    f = [((x + 0.008, a + 0.002, 0.108), (x + 0.027, b - 0.002, 0.852), 0) for a, b in ((1.47 + t, 2.005 + t), (2.005 + t, y1))]
    f += [((x + 0.008, y0 + 0.002, a), (x + 0.027, 1.468 + t, b), 1) for a, b in ((0.108, 0.352), (0.356, 0.602), (0.606, 0.852))]
    L.boxes('pantry_fronts', f, ['kit_slate', 'kit_steel_dark'], W, 0.0012)
    L.box('pantry_body', (x + 0.029, y0, 0.105), (x + 0.04, y1, 0.858), K, W, 0)
    tap('pantry_tap', (11.055, 1.80 + t, COUNTER), (-0.95, 0.32, 0), 0.245, 0.165, square(0.016, 0.016, 0.002), 0.03, 0.022, -1, 'bronze')

    # The shelf: tins, cartons, jars, from left to right.
    z = 1.5625
    rnd = random.Random(21)
    y = 2.46 + t
    for i, (r, h, body, lid) in enumerate(((0.034, 0.115, 'kit_brown', 'kit_black'), (0.030, 0.125, 'kit_red', 'kit_spun'), (0.028, 0.105, 'kit_rust', 'kit_black'),
                                           (0.033, 0.095, 'kit_brown', 'kit_spun'))):
        bm = bmesh.new()
        at = (10.93 + rnd.uniform(-0.03, 0.04), y - r, z)
        lathe(bm, [(0, 0), (r - 0.001, 0), (r, 0.002), (r, h - 0.016)], at)
        lathe(bm, [(r + 0.0008, h - 0.018), (r + 0.0008, h - 0.002), (r - 0.001, h), (0, h)], at, index=1)
        lathe(bm, [(r + 0.0003, h * 0.18), (r + 0.0003, h * 0.62)], at, index=2)
        done('tin%d' % i, bm, [body, lid, 'paper'], W)
        sticker('tin_label%d' % i, 'tomato' if body in ('kit_red', 'kit_rust') else 'beans', at, r + 0.0007, h * 0.18, h * 0.62, 1.4, math.pi + rnd.uniform(-0.3, 0.3))
        y -= 2 * r + rnd.uniform(0.008, 0.02)
    for i, ((dx, dy, dz), m, turn) in enumerate((((0.075, 0.13, 0.115), 'kit_yellow', 0.06), ((0.06, 0.095, 0.175), 'kit_olive', -0.1),
                                                 ((0.05, 0.070, 0.135), 'kit_red', 0.05), ((0.06, 0.085, 0.16), 'paper', -0.04))):
        bm = bmesh.new()
        L.add_box(bm, (-dx / 2, -dy / 2, 0), (dx / 2, dy / 2, dz), 0.0012, 0)
        m4 = (Matrix.Translation((10.90 + rnd.uniform(0, 0.03), y - dy / 2 - 0.004, z)) @ Matrix.Rotation(turn, 4, 'Z'))
        moved(bm, (), m4)
        L.from_bmesh('carton%d' % i, bm, [m], W)
        front(i, m4, dx, dy, dz)
        y -= dy + 0.018
    for i, (r, h, inside) in enumerate(((0.046, 0.215, 'kit_pasta'), (0.042, 0.165, 'kit_salt'), (0.042, 0.165, 'kit_coffee'), (0.038, 0.135, 'kit_herb'))):
        jar('store%d' % i, (10.94 + rnd.uniform(-0.02, 0.02), y - r, z), r, h, inside, 'oak_shelf', 0.8)
        y -= 2 * r + 0.014
    # By the sink.
    bottle('pantry_soap', (11.045, 2.235 + t, COUNTER), 0.027, 0.185, 'plastic_white', 'kit_black', 0.66, 0.3)
    jar('pantry_jar', (10.98, 1.52 + t, COUNTER), 0.045, 0.20, 'kit_pasta', 'oak_shelf', 0.75)
    jar('pantry_jar2', (11.04, 1.415 + t, COUNTER), 0.040, 0.16, 'kit_spice', 'oak_shelf', 0.6)
    bottle('pantry_oil', (11.05, 1.31 + t, COUNTER), 0.034, 0.29, 'kit_green', 'kit_black', 0.62, 0.34, 'paper', 'olive', 3.3)


# ---------------------------------------------------------------- island
def island():
    x0, y0, x1, y1 = ISLAND
    top, t = COUNTER, 0.040
    bm = bmesh.new()
    u, v, _ = on_island(0.690, 0.620)
    sink = (u, v, u + 0.425, v + 0.450)
    hole = basin(bm, sink, 0.032, top, 0.190)
    plate(bm, rrect(x0, y0, x1, y1, 0.004, 3), [hole], top - t, top, ease=0.003, bowls=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    drain(bm, (sink[0] + sink[2]) / 2, (sink[1] + sink[3]) / 2, top - 0.190, 0.045)
    along_y(done('island_top', bm, ['kit_steel_top', 'kit_black'], W), ISLAND)
    # Body: brushed steel fronts, as in the film, under a shadow gap, standing on a plinth set well back.
    g = 0.022
    a, b, c, d = x0 + g, y0 + g, x1 - g, y1 - g
    low, high, s = 0.100, top - t - 0.022, 0.020
    L.boxes('island_body', [((a + s, b + s, low + 0.004), (c - s, d - s, 0.700)), ((a + s, b + s, 0.700), (a + s + 0.02, d - s, top - t)),
                            ((c - s - 0.02, b + s, 0.700), (c - s, d - s, top - t)), ((a + s, b + s, 0.700), (c - s, b + s + 0.02, top - t)),
                            ((a + s, d - s - 0.02, 0.700), (c - s, d - s, top - t)), ((a + 0.07, b + 0.07, 0), (c - 0.07, d - 0.07, low + 0.004))],
            'kit_black', W, 0)
    fronts = []
    gap = 0.0015
    # West: the film's joint lies 0.87 from the north end. East, the cook's side: drawers, then doors by the sink.
    west, east = [b, b + 0.60, d - 0.85, d], [b + (d - b) * i / 4 for i in range(5)]
    for cuts, (u, v) in ((west, (a, a + s)), (east, (c - s, c))):
        for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
            lo, hi = p + (gap if i else 0), q - (gap if q < d else 0)
            parts = [(low, high)] if cuts is west or i > 1 else [(low, 0.338), (0.341, 0.588), (0.591, high)]
            fronts += [((u, lo, e), (v, hi, f)) for e, f in parts]
    fronts += [((a + s + gap, b, low), (c - s - gap, b + s, high)), ((a + s + gap, d - s, low), (c - s - gap, d, high))]
    L.boxes('island_fronts', fronts, 'kit_steel_front', W, 0.0012)

    # On the near side of the bowl, in one line as in the film: socket tower, soap, tap.
    x = on_island(0.585, 0)[0]
    tap('island_tap', on_island(0.585, 0.390), (1, 0, 0), 0.330, 0.175, square(0.020, 0.020, 0.0035), 0.045, 0.060, -1)
    y = on_island(0, 0.258)[1]
    bm = bmesh.new()
    lathe(bm, [(0.0235, 0), (0.0235, 0.0015), (0.0205, 0.0025), (0.0205, 0.030), (0.0195, 0.0312), (0.0195, 0.0325), (0.0208, 0.0335), (0.0208, 0.0475),
               (0.0195, 0.049), (0, 0.0492)], (x, y, top))
    sweep(bm, [(x + 0.012, y, top + 0.041), (x + 0.052, y, top + 0.041), (x + 0.056, y, top + 0.037)], round_(0.0034, 10))
    done('island_soap', bm, 'kit_tap', W)
    bm = bmesh.new()
    y, h, r = on_island(0, 0.118)[1], 0.345, 0.0295
    lathe(bm, [(0.0385, 0), (0.0385, 0.0022), (0.037, 0.0032), (r + 0.0008, 0.0032), (r, 0.003), (r, h - 0.030), (r - 0.001, h - 0.0295), (r - 0.001, h - 0.027),
               (0.0335, h - 0.0265), (0.0345, h - 0.025), (0.0345, h - 0.0025), (0.033, h), (0, h + 0.0005)], (x, y, top), sides=56)
    for k in (0.085, 0.155, 0.225):  # sockets, facing the cook
        lathe(bm, [(0.0205, -0.006), (0.0205, 0.0012), (0.0185, 0.0014), (0.0175, -0.0005), (0, -0.0005)], (x + r - 0.001, y, top + k), (1, 0, 0), 28, 1)
        for e in (-0.0092, 0.0092):
            lathe(bm, [(0.0024, 0), (0, 0)], (x + r - 0.0013, y + e, top + k), (1, 0, 0), 12, 2)
    done('island_tower', bm, ['kit_tap', 'plastic_black', 'foam_black'], W)
    bm = bmesh.new()
    for v in (1.045, 1.220):  # two more, sunk
        lathe(bm, [(0.0385, 0), (0.0385, 0.0030), (0.0370, 0.0042), (0.0352, 0.0042), (0.0346, 0.0034), (0.0340, 0.0042), (0, 0.0046)], on_island(0.625, v), sides=56)
    done('island_sockets', bm, 'kit_tap', W)


def island_things():
    z = COUNTER
    # Branches in a stoneware bottle.
    at = on_island(0.80, 1.86)
    bm = bmesh.new()
    pr = [(0, 0.001), (0.050, 0.001), (0.055, 0.004), (0.068, 0.035), (0.076, 0.080), (0.073, 0.125), (0.058, 0.165), (0.037, 0.192), (0.0275, 0.212), (0.0265, 0.232),
          (0.0300, 0.243), (0.0315, 0.2465), (0.0290, 0.2475), (0.0235, 0.238), (0.0225, 0.210), (0.030, 0.185), (0, 0.17)]
    lathe(bm, [*pr[:2], *drawn(pr[2:-1]), pr[-1]], at, sides=64, wobble=lambda c: Vector((0.0010 * math.sin(c.z * 60), 0.0012 * math.cos(c.z * 47), 0)))
    done('vase', bm, 'kit_stoneware', W)
    twigs('branches', (at[0], at[1], z + 0.20), W, 6, 0.66)

    # A board with lemons.
    bm = bmesh.new()
    plate(bm, rrect(-0.20, -0.12, 0.20, 0.12, 0.028), [circle(0.168, 0, 0.0115, 24)], 0.0005, 0.0215, ease=0.0035)
    m = Matrix.Translation(on_island(0.50, 1.58)) @ Matrix.Rotation(math.radians(74), 4, 'Z')
    moved(bm, (), m)
    done('lemon_board', bm, 'oak_panel', W)
    bm = bmesh.new()
    for i, (x, y, axis, s) in enumerate(((-0.095, 0.020, (1, 0.5, 0.06), 1.0), (-0.030, -0.030, (0.3, 1, -0.05), 0.95), (-0.035, 0.050, (1, -0.35, 0.0), 1.05))):
        lemon(bm, m @ Vector((x, y, 0.0215 + 0.0268 * s)), s, m.to_3x3() @ Vector(axis), i)
    done('lemons', bm, 'kit_lemon', W, angle=80, flat_faces=False)


# ---------------------------------------------------------------- light
def lamps():
    # Recessed downlights: a thin white ring, a black cone, the lamp inside.
    z = L1_CEILING
    bm = bmesh.new()
    for x, y in [on_island(0.61, v)[:2] for v in (0.22, 1.06, 1.90)]:
        down = (0, 0, -1)
        lathe(bm, [(0.044, 0.0001), (0.044, 0.0024), (0.0425, 0.0032), (0.036, 0.0032), (0.0345, 0.0022)], (x, y, z), down, 48, 0)
        lathe(bm, [(0.0345, 0.0022), (0.026, 0.0006)], (x, y, z), down, 48, 1)
        lathe(bm, [(0.026, 0.0006), (0, 0.0007)], (x, y, z), down, 48, 2)
        L.spot_light('kit_down', (x, y, z - 0.012), 6, LAMPS, angle=78, blend=0.7, radius=0.025).visible_glossy = False
    done('downlights', bm, ['ceiling_white', 'kit_black', 'glow_soft'], W)
    y0, y1 = NICHE
    L.area_light('kit_hood_light', (FRONT + 0.05, (y0 + y1) / 2, 2.185), (y1 - y0 - 0.1, 0.05), 3.5, LAMPS, toward=(0.25, 0, -1), spread=120, color=WARM)
    L.area_light('pantry_light_a', (10.665, NICHE[0] - 0.78, 1.968), (1.40, 0.012), 2.2, LAMPS, toward=(0.45, 0, -1), color=WARM)
    L.area_light('pantry_light_b', (10.82, NICHE[0] - 0.78, 1.535), (1.40, 0.012), 1.8, LAMPS, toward=(0.2, 0, -1), color=WARM)
