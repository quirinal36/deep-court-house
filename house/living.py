"""Living and dining room: the slate television wall, black leather and chrome, the walnut dining
set under its paper lamps, the tall plant and the mountain painting between the front windows.

The cushions come from living_soft.py and the pictures from living_art.py (both run once, results
in made/); shapes are in living_shapes.py.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

from . import lib as L
from . import mats
from .cameras import CAMERAS
from .living_shapes import (F, MADE, add_lathe, again, blown_glass, book, curve_points, cushion, drape, finish, glass_sheet, lathe, pipe, settle,
                            strap_leaf, sweep)
from .plan import CLERESTORY, DINING_FRONT, L1_CEILING

mats.SCANS.update({
    # The leather scan has a seam every repeat; at 1.1 m and with our offsets it never shows.
    'leather_sofa': dict(scan='fabric_leather_02', size=1.1, color='#222223', flat=1.0, contrast=0.3, rough=(0.42, 0.56), normal=0.5, coat=0),
    'seat_olive': dict(scan='rough_linen', size=0.35, color='#3d3b33', flat=0.9, rough=(0.75, 0.95), normal=0.9, sheen=0.25),
    'walnut_chair': dict(scan='white_oak_veneer', size=0.9, color='#59392a', flat=0.8, contrast=1.9, rough=(0.26, 0.44), normal=0.35, coat=0.12),
    'walnut_cabinet': dict(scan='white_oak_veneer', size=0.8, color='#6b4a33', flat=0.8, contrast=2.2, rough=(0.34, 0.52), normal=0.4),
    'ash_blade': dict(scan='white_oak_veneer', size=1.0, color='#dcc093', flat=0.8, rough=(0.36, 0.55), normal=0.4),
    'curtain_linen': dict(scan='rough_linen', size=0.42, color='#c9c0b0', flat=0.8, contrast=1.3, rough=(0.8, 1), normal=0.9, sheen=0.25, thin=0.08),
    'lamp_paper': dict(scan='rough_linen', size=0.5, color='#ece7db', flat=1.0, contrast=0.12, rough=(0.8, 1), normal=0.15, thin=0.42),
    'leaf_dracaena': dict(scan='dracaena_leaf', size=1.0, rough=(0.32, 0.52), normal=0.6, thin=0.3),
    'cane_dracaena': dict(scan='dracaena_cane', size=0.3, rough=(0.7, 0.95), normal=1.0),
    # Film 16:10: trowelled flat while wet, so that only the hollows stay rough. Drawn by living_art.py.
    'living_render': dict(scan='living_render', size=2.4, color='#ece6d9', flat=1.0, contrast=0.9, rough=(0.72, 0.95), normal=1.0),
    'linen_napkin': dict(scan='rough_linen', size=0.3, color='#7f8a86', flat=0.9, rough=(0.85, 1), normal=0.9),
})
mats.PLAIN.update({
    'slate_panel': ('#5d6364', 0.40, 0, {}),  # film 15:40: half as bright as the wall, a breath of blue-green, satin
    'screen_tv': ('#050607', 0.045, 0, {'Coat Weight': 1.0, 'Coat Roughness': 0.02}),
    'foam_grille': ('#1b1b1c', 0.95, 0, {}),
    'glass_edge': ('#27493f', 0.12, 0, {'Coat Weight': 0.5}),  # the green rim of float glass
    'table_pale': ('#e2dbcc', 0.36, 0, {}),
    'planter_grey': ('#3b3d40', 0.62, 0, {}),
    'alu_silver': ('#9b9c9d', 0.34, 1.0, {}),
    'alu_dark': ('#3a3b3d', 0.34, 0.9, {}),
    'track_white': ('#e9e6de', 0.45, 0, {}),
    'gap_shade': ('#5d554a', 0.9, 0, {}),
    'joint_dark': ('#101112', 0.9, 0, {}),
    'potting': ('#2a211a', 0.95, 0, {}),
})
# What the eye sees of the daylight between the beams (film 14:30: burnt out to white), bay by bay
# from the high window southwards. Seen by the camera only; the light itself comes from daylight().
mats.GLOW.update({'living_day%d' % i: ((1.0, 0.985, 0.955), k) for i, k in enumerate((3.2, 2.6, 1.9, 1.1))})
CAMERAS.update({
    # Film 15:40: the television wall with the window and the lamp beside it.
    'living_tv': dict(eye=(4.75, 4.35, 1.30), look=(0.3, 2.25, 1.22), fov=70, ev=2.3, wb=6300, level=True),
    # Film 14:03: from the hall, past the sofa's back to the plant and the painting.
    'living_hall': dict(eye=(5.90, 6.60, 1.40), look=(5.25, 0.3, 1.20), fov=46, ev=2.25, wb=6200, level=True),
    # Film 8:50: the armchair before the back garden.
    'living_garden': dict(eye=(2.45, 0.55, 1.05), look=(2.30, 5.6, 1.05), fov=66, ev=2.4, wb=6300, level=True),
    # Film 14:30: up into the light well, the beams crossing the picture at a slant.
    'living_well': dict(eye=(3.45, 1.25, 1.10), look=(2.10, 3.05, 4.30), fov=64, ev=1.3, wb=6900),
    # Film 14:45: the rough render over the panels, washed from the high window.
    'living_wash': dict(eye=(4.30, 1.30, 1.30), look=(0.3, 4.05, 2.75), fov=72, ev=2.0, wb=6400, level=True),
})

# Where things stand (from the film, fitted to the plan).
WALL = 0.31  # front of the slate panels; the back window's opening begins exactly there
TV_Y = 2.75
SOFA = (3.93, 2.72)
ARMCHAIRS = [((2.42, 4.70), 183)]  # film 8:50; at 15:40 the floor before the front window is free
COFFEE = (2.45, 2.75)
SPEAKERS = [((0.66, 0.86), 16), ((0.70, 4.86), -14)]
TABLE = (6.40, 2.10)
CHAIRS = [((5.78, 1.66), -92), ((5.74, 2.54), -85), ((7.05, 2.60), 95), ((6.38, 3.27), 184), ((6.43, 0.97), 3)]
PLANT = (5.46, 0.53)


def build():
    rough_walls()
    tv_wall()
    television()
    shelf_and_audio()
    speakers()
    seating('sofa', 3, SOFA, 90)
    for i, (at, turn) in enumerate(ARMCHAIRS):
        seating('armchair%d' % i, 1, at, turn, pick=i + 1)
    coffee_table()
    floor_lamp((1.38, 0.62), 35)
    dining_table()
    dining_chairs()
    tableware()
    pendants()
    plant()
    picture_on_wall()
    curtains()
    fan()
    small_fittings()
    daylight()


# ---------------------------------------------------------------- the light well
def rough_walls():
    """The flattened render on the two long sides of the well: a thin skin over the building's own."""
    L.box('render_west', (0.2615, 0.2502, 2.42), (0.2645, 5.5098, 5.4995), 'living_render', F, 0)
    # East side: round the inner window.
    a, b, z0, z1 = 2.17, 4.90, 3.75, 5.30
    x = (4.8972, 4.9005)
    c = L1_CEILING
    L.boxes('render_east', [((x[0], lo, h), (x[1], hi, k)) for lo, hi, h, k in (
        (0.2502, a, c, 5.4995), (b, 5.5098, c, 5.4995), (a, b, c, z0), (a, b, z1, 5.4995))], 'living_render', F, 0)


# ---------------------------------------------------------------- the television wall
def tv_wall():
    """Film: three panels, a recessed field as high as the wall for the television, three panels,
    and a narrow strip at the window behind a bronze line."""
    g = 0.0015
    y0, a, b, y1 = 0.252, 1.715, 3.785, 5.415
    top, foot = 2.42, 0.008
    items = []
    tone = random.Random(3)
    shade = lambda: (tone.uniform(0.975, 1.02),) * 3
    for lo, hi, n in ((y0, a, 3), (b, y1, 3)):
        w = (hi - lo) / n
        for i in range(n):
            items.append(((0.268, lo + i * w + g, foot), (WALL, lo + (i + 1) * w - g, top), 0, shade()))
    items.append(((0.268, y1 + 0.012, foot), (WALL, 5.508, top), 0, shade()))
    # The field: one sheet behind the set, three shorter doors below it.
    items.append(((0.256, a - 0.01, 0.70 + g), (0.272, b + 0.01, top), 0, shade()))
    w = (b - a) / 3
    for i in range(3):
        items.append(((0.256, a + i * w + g, foot), (0.272, a + (i + 1) * w - g, 0.70 - g), 0, shade()))
    L.boxes('tv_panels', items, 'slate_panel', F, 0.0012)
    L.boxes('tv_backing', [((0.2505, 0.251, 0.0), (0.258, 5.508, 2.415)), ((0.258, 0.251, 0.0), (0.280, a - 0.002, 2.40)),
                           ((0.258, b + 0.002, 0.0), (0.280, 5.508, 2.40))], 'joint_dark', F, 0)
    L.box('tv_bronze_line', (0.262, y1 + 0.002, foot), (WALL + 0.001, y1 + 0.010, top), 'bronze', F, 0.0008)


def television():
    w, h, z = 1.95, 1.12, 0.755
    y = TV_Y - w / 2
    x = 0.276
    L.box('tv_body', (x, y + 0.02, z + 0.02), (x + 0.022, y + w - 0.02, z + h - 0.02), 'plastic_black', F, 0.004)
    L.box('tv_rim', (x + 0.020, y, z), (x + 0.040, y + w, z + h), 'alu_dark', F, 0.0025, 2)
    L.box('tv_panel', (x + 0.0395, y + 0.004, z + 0.004), (x + 0.0408, y + w - 0.004, z + h - 0.004), 'plastic_black', F, 0.0004)
    L.box('tv_screen', (x + 0.0400, y + 0.011, z + 0.013), (x + 0.0414, y + w - 0.011, z + h - 0.011), 'screen_tv', F, 0.0002)
    L.box('tv_sensor', (x + 0.024, TV_Y - 0.03, z - 0.008), (x + 0.038, TV_Y + 0.03, z + 0.001), 'plastic_black', F, 0.002)
    # Socket plate, low left of the field.
    s = (1.80, 2.06, 0.285, 0.365)
    L.box('tv_sockets', (0.270, s[0], s[2]), (0.281, s[1], s[3]), 'plastic_white', F, 0.003, 2)
    bm = bmesh.new()
    for i in range(4):
        yy = s[0] + 0.034 + i * 0.064
        L.add_cylinder(bm, (0.2805, yy, 0.325), (0.2818, yy, 0.325), 0.0215, 28, mat_index=0)
        L.add_cylinder(bm, (0.2815, yy, 0.325), (0.2824, yy, 0.325), 0.0175, 24, mat_index=1)
        for d in (-0.0095, 0.0095):
            L.add_cylinder(bm, (0.2820, yy + d, 0.325), (0.2828, yy + d, 0.325), 0.0026, 10, mat_index=2)
    finish('tv_socket_wells', bm, ['plastic_white', 'plastic_black', 'joint_dark'], uv=True)


def machine(y, w, d, h, knobs):
    """A hi-fi unit on the lower shelf: feet, dark body, thick brushed front. knobs: (along, up, radius, depth)."""
    x, z = 0.765, 0.1605
    bm = bmesh.new()
    for a in (0.03, d - 0.03):
        for b in (0.04, w - 0.04):
            L.add_cylinder(bm, (x - a, y + b, z), (x - a, y + b, z + 0.0122), 0.016, 16, mat_index=2)
    L.add_box(bm, (x - d, y, z + 0.012), (x - 0.008, y + w, z + h), 0.002, 1)
    L.add_box(bm, (x - 0.008, y - 0.002, z + 0.010), (x, y + w + 0.002, z + h + 0.002), 0.0018, 0)
    for a, c, r, l in knobs:
        L.add_cylinder(bm, (x - 0.0002, y + a, z + c), (x + 0.0012, y + a, z + c), r * 1.18, 28, mat_index=2)
        L.add_cylinder(bm, (x, y + a, z + c), (x + l, y + a, z + c), r, 28, r * 0.94, mat_index=0)
    return bm, x, z


def shelf_and_audio():
    """Two sheets of glass on chrome posts, with the amplifier and a disc player below."""
    x0, x1, y0, y1 = 0.385, 0.80, 2.10, 3.26
    for z in (0.150, 0.400):
        glass_sheet('shelf_glass', (x0, y0, z), (x1, y1, z + 0.010))
    bm = bmesh.new()
    for x in (x0 + 0.032, x1 - 0.032):
        for y in (y0 + 0.032, y1 - 0.032):
            L.add_cylinder(bm, (x, y, 0.0), (x, y, 0.012), 0.018, 20)
            L.add_cylinder(bm, (x, y, 0.012), (x, y, 0.1495), 0.0125, 20)
            L.add_cylinder(bm, (x, y, 0.1605), (x, y, 0.3995), 0.0125, 20)
            L.add_cylinder(bm, (x, y, 0.4105), (x, y, 0.424), 0.0165, 20, 0.0145)
            for z in (0.146, 0.1600, 0.396):
                L.add_cylinder(bm, (x, y, z), (x, y, z + 0.004), 0.0175, 20)
    finish('shelf_chrome', bm, 'chrome', uv=True)
    y = 2.16
    bm, x, z = machine(y, 0.43, 0.34, 0.125, [
        (0.335, 0.066, 0.023, 0.020), (0.055, 0.040, 0.0085, 0.012), (0.10, 0.040, 0.0085, 0.012), (0.145, 0.040, 0.0085, 0.012), (0.055, 0.088, 0.006, 0.006)])
    for i in range(16):  # cooling slots
        L.add_box(bm, (x - 0.28, y + 0.07 + i * 0.019, z + 0.1245), (x - 0.08, y + 0.077 + i * 0.019, z + 0.1254), 0, 2)
    finish('amplifier', bm, ['alu_silver', 'alu_dark', 'plastic_black'], uv=True)
    y = 2.71
    bm, x, z = machine(y, 0.43, 0.30, 0.078, [(0.375, 0.040, 0.013, 0.012), (0.34, 0.040, 0.005, 0.006), (0.32, 0.040, 0.005, 0.006)])
    L.add_box(bm, (x - 0.002, y + 0.05, z + 0.034), (x + 0.0008, y + 0.19, z + 0.050), 0.0004, 2)
    L.add_box(bm, (x - 0.002, y + 0.22, z + 0.028), (x + 0.0006, y + 0.29, z + 0.056), 0.0004, 2)
    finish('player', bm, ['alu_silver', 'alu_dark', 'plastic_black'], uv=True)
    # Leads: from the rear of the machines to the wall, and along its foot to the loudspeakers.
    for i, (a, b) in enumerate((((0.42, 2.30, 0.23), (0.300, 1.962, 0.325)), ((0.46, 2.86, 0.20), (0.300, 2.026, 0.325)))):
        bm = bmesh.new()
        pipe(bm, curve_points([a, (a[0] - 0.05, a[1] - 0.02, 0.10), (0.335, a[1] - 0.12 - 0.1 * i, 0.012), (0.325, b[1] + 0.05, 0.010),
                               (0.322, b[1] + 0.012, 0.20), b], 10), 0.0035, 8, False)
        finish('lead%d' % i, bm, 'rubber', uv=True)
        L.box('plug%d' % i, (0.2825, b[1] - 0.014, b[2] - 0.016), (0.312, b[1] + 0.014, b[2] + 0.016), 'plastic_black', F, 0.006, 2)
    for (sx, sy), s in ((SPEAKERS[0][0], -1), (SPEAKERS[1][0], 1)):
        y = 2.30 if s < 0 else 2.50
        bm = bmesh.new()
        pipe(bm, curve_points([(0.43, y, 0.21), (0.36, y + s * 0.05, 0.02), (0.326, y + s * 0.35, 0.006), (0.324, sy - s * 0.55, 0.006),
                               (0.33, sy - s * 0.2, 0.006), (0.40, sy, 0.02), (sx - 0.16, sy, 0.36)], 10), 0.0028, 6, False)
        finish('speaker_lead', bm, 'plastic_black', uv=True)
    # A remote control left on top.
    settle([L.box('remote', (-0.021, -0.085, 0), (0.021, 0.085, 0.016), 'plastic_black', F, 0.004, 2)], (0.64, 2.98), 64, 0.4105)


def speakers():
    w, h, d, z = 0.39, 0.64, 0.335, 0.255
    # Cabinet: front +y. Veneered sides round a dark body; the foam stands a little proud.
    t = 0.019
    cabinet = L.boxes('speaker_cabinet', [
        ((-w / 2, -d / 2, z), (-w / 2 + t, d / 2, z + h)), ((w / 2 - t, -d / 2, z), (w / 2, d / 2, z + h)),
        ((-w / 2 + t, -d / 2, z), (w / 2 - t, d / 2, z + t)), ((-w / 2 + t, -d / 2, z + h - t), (w / 2 - t, d / 2, z + h)),
        ((-w / 2 + t, -d / 2, z + t), (w / 2 - t, -d / 2 + t, z + h - t))], 'walnut_cabinet', F, 0.0016, 2)
    uv = cabinet.data.uv_layers['uv'].data
    for p in cabinet.data.polygons:  # veneer runs along v; on level pieces turn it along their length
        if abs(p.normal.z) > 0.7:
            for i in p.loop_indices:
                u, v = uv[i].uv
                uv[i].uv = (v, u)
    bm = bmesh.new()
    b0 = d / 2 - 0.012
    L.add_box(bm, (-w / 2 + t, -d / 2 + t, z + t), (w / 2 - t, b0, z + h - t), 0)
    # Foam grille: nine by fifteen deep square blocks with sharp grooves.
    W, H = w - 2 * t - 0.004, h - 2 * t - 0.004
    nx, nz = 9, 15
    px, pz = W / nx, H / nz
    L.add_box(bm, (-W / 2, b0 - 0.002, z + t + 0.002), (W / 2, b0 + 0.016, z + t + 0.002 + H), 0)
    rnd = random.Random(6)
    for i in range(nx):
        for j in range(nz):
            at = (-W / 2 + (i + 0.5) * px, b0 + 0.015, z + t + 0.002 + (j + 0.5) * pz)
            m = Matrix.Translation(at) @ Euler((rnd.gauss(0, 0.012), rnd.gauss(0, 0.008), rnd.gauss(0, 0.012))).to_matrix().to_4x4()
            k = 0.004
            L.add_box(bm, (-px / 2 + k, 0, -pz / 2 + k), (px / 2 - k, 0.029 + rnd.gauss(0, 0.0005), pz / 2 - k), 0.0045, 0, 1, m)
    foam = L.from_bmesh('speaker_foam', bm, 'foam_grille', F)
    # Stand of square steel bar: a frame under the cabinet, four legs, two runners.
    q = 0.009
    bars = []
    for s in (-1, 1):
        bars += [((-0.165, s * 0.15 - q, 0.0), (0.165, s * 0.15 + q, 2 * q)), ((s * 0.156 - q, -0.15 + q, 0.0), (s * 0.156 + q, 0.15 - q, 2 * q)),
                 ((-0.165, s * 0.13 - q, z - 2 * q - 0.002), (0.165, s * 0.13 + q, z - 0.002))]
        bars += [((s * 0.156 - q, y - q, 2 * q), (s * 0.156 + q, y + q, z - 2 * q - 0.002)) for y in (-0.145, 0.145)]
        bars += [((s * 0.14 - 0.012, y - 0.012, z - 0.002), (s * 0.14 + 0.012, y + 0.012, z)) for y in (-0.13, 0.13)]
    parts = [cabinet, foam, L.boxes('speaker_stand', bars, 'steel_black', F, 0.0015)]
    other = again(parts)
    # They face the sofa: +y is turned to +x and a little towards the middle.
    settle(parts, SPEAKERS[0][0], -90 + SPEAKERS[0][1])
    settle(other, SPEAKERS[1][0], -90 + SPEAKERS[1][1])


# ---------------------------------------------------------------- leather and chrome
def seating(name, seats, at, turn, pick=0):
    """Loose leather cushions on a frame of 24 mm chromed tube. Front +y."""
    made = []
    pitch = 0.632
    half = seats * pitch / 2
    T = Matrix.Translation
    R = lambda degrees, axis: Matrix.Rotation(math.radians(degrees), 4, axis)

    def put(kind, matrix):
        o = bpy.data.objects.new(name + '_' + kind, cushion(kind))
        o.matrix_basis = matrix
        made.append(L.link(o, F))

    stand_up = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ R(180, 'Y')  # height from v, panel top to the front
    on_side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # panel u along the depth, v up
    for i in range(seats):
        x = -half + (i + 0.5) * pitch
        k = (i + pick) % 3
        put('seat%d' % k, T((x, 0.055, 0.335)) @ R(3.0 + 0.4 * k, 'X') @ R((0.5, -0.6, 0.2)[k], 'Z'))
        put('back%d' % k, T((x, -0.375, 0.575)) @ R(11.5 + (0.5, -0.7, 0.3)[k], 'X') @ stand_up)
    for s in (-1, 1):
        x = s * (half + 0.104)
        flip = R(180, 'Z') if s < 0 else Matrix.Identity(4)
        put('side0', T((x, -0.005, 0.365)) @ flip @ on_side)
        put('pad%d' % ((s > 0) ^ (pick % 2)), T((x - s * 0.004, 0.0, 0.572)) @ R(s * 2.5, 'Y') @ R(-1.5, 'X') @ flip)
    r = 0.012
    inner = half + 0.015
    for s in (-1, 1):
        x = s * (half + 0.0405)
        made.append(L.tube(name + '_loop', [(x, 0.37, r), (x, 0.385, 0.505), (x, -0.36, 0.52), (x, -0.40, r)], r, 'chrome', F,
                           cyclic=True, fillet=0.085, sides=5))
        x = s * inner
        made.append(L.tube(name + '_carrier', [(x, -0.425, 0.42), (x, -0.392, 0.222), (x, 0.385, 0.238), (x, 0.37, r), (x, -0.30, r)],
                           r, 'chrome', F, fillet=0.075, sides=5))
    for y, z in ((0.30, 0.2365), (-0.33, 0.2235), (-0.425, 0.36)):
        made.append(L.cylinder(name + '_cross', (-inner, y, z), (inner, y, z), 0.0095, 'chrome', F, 18))
    # Canvas the cushions lie on.
    made.append(L.box(name + '_sling', (-half, -0.31, 0.2465), (half, 0.31, 0.2500), 'plastic_black', F, 0.001))
    settle(made, at, turn)


def coffee_table():
    x, y, z = 0.70, 1.22, 0.36
    parts = [glass_sheet('coffee_glass', (-x / 2, -y / 2, z - 0.012), (x / 2, y / 2, z), bevel=0.002),
             glass_sheet('coffee_glass_low', (-x / 2 + 0.07, -y / 2 + 0.07, 0.1246), (x / 2 - 0.07, y / 2 - 0.07, 0.1326))]
    r = 0.0125
    a, b = x / 2 - 0.055, y / 2 - 0.055
    for s in (-1, 1):
        parts.append(L.tube('coffee_frame', [(-a, s * b, r), (-a, s * b, z - 0.028), (a, s * b, z - 0.028), (a, s * b, r)], r, 'chrome', F,
                            cyclic=True, fillet=0.06, sides=5))
        parts.append(L.cylinder('coffee_rail', (s * a, -b, 0.115), (s * a, b, 0.115), 0.0095, 'chrome', F, 18))
        for t in (-1, 1):
            parts.append(L.cylinder('coffee_pad', (s * a * 0.7, t * b, z - 0.0165), (s * a * 0.7, t * b, z - 0.0121), 0.012, 'rubber', F, 16))
    settle(parts, COFFEE, 1.2)
    # Two books and a low bowl on top, one book below.
    cx, cy = COFFEE
    settle(book('book_a', 0.245, 0.31, 0.030, 'a'), (cx + 0.05, cy + 0.27), 90, z)
    settle(book('book_b', 0.215, 0.275, 0.022, 'b'), (cx + 0.06, cy + 0.27), 75, z + 0.0304)
    settle(book('book_c', 0.19, 0.25, 0.018, 'c'), (cx - 0.02, cy + 0.06), 20, 0.1328)
    lathe('coffee_bowl', [(0, 0.004), (0.030, 0.004), (0.032, 0), (0.036, 0), (0.038, 0.006), (0.085, 0.024), (0.104, 0.046), (0.1055, 0.049),
                          (0.103, 0.0495), (0.082, 0.029), (0.036, 0.012), (0, 0.011)], 'ceramic_black', at=(cx - 0.06, cy - 0.30, z))


def floor_lamp(at, turn):
    """Film: a slim black pole on a round foot with two small discs at the top."""
    k = 'steel_black'
    parts = [lathe('floorlamp_foot', [(0, 0), (0.128, 0), (0.130, 0.002), (0.130, 0.007), (0.127, 0.009), (0.018, 0.012), (0.014, 0.03), (0, 0.03)], k, sides=56),
             L.cylinder('floorlamp_pole', (0, 0, 0.028), (0, 0, 0.82), 0.0105, k, F), L.cylinder('floorlamp_ring', (0, 0, 0.80), (0, 0, 0.835), 0.0135, k, F),
             L.cylinder('floorlamp_pole2', (0, 0, 0.82), (0, 0, 1.455), 0.0062, k, F), L.cylinder('floorlamp_arm', (-0.075, 0, 1.452), (0.075, 0, 1.452), 0.0055, k, F)]
    bm = bmesh.new()
    for x in (-0.075, 0.075):
        L.add_cylinder(bm, (x, 0, 1.438), (x, 0, 1.466), 0.040, 36, 0.036)
        L.add_cylinder(bm, (x, 0, 1.4365), (x, 0, 1.4379), 0.033, 32, mat_index=1)
    parts.append(finish('floorlamp_heads', bm, [k, 'paper'], uv=True))
    settle(parts, at, turn)
    bm = bmesh.new()
    pipe(bm, curve_points([(at[0] - x, at[1] - y, 0.0035) for x, y in ((0.125, 0.04), (0.28, 0.16), (0.55, 0.20), (0.80, 0.10), (1.05, 0.14))]), 0.003, 6, False)
    finish('floorlamp_lead', bm, 'plastic_black', uv=True)


# ---------------------------------------------------------------- dining
def rounded_slab(x, y, r, z0, z1, bevel):
    out = []
    for cx, cy, a in ((x - r, y - r, 0), (-x + r, y - r, 90), (-x + r, -y + r, 180), (x - r, -y + r, 270)):
        out += L.arc((cx, cy), r, a, a + 90, 10)
    bm = bmesh.new()
    L.add_prism(bm, out, z0, z1)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=bevel, segments=2, affect='EDGES')
    return bm


def dining_table():
    """A thin pale top with a walnut lipping, on four turned and splayed legs."""
    X, Y, Z = 0.45, 0.95, 0.742
    parts = [L.from_bmesh('table_top', rounded_slab(X, Y, 0.07, Z - 0.010, Z, 0.0015), 'table_pale', F),
             L.from_bmesh('table_lipping', rounded_slab(X - 0.001, Y - 0.001, 0.07, Z - 0.030, Z - 0.0102, 0.006), 'walnut_chair', F)]
    bm = bmesh.new()
    thick = lambda t: 0.0265 + 0.004 * math.sin(math.pi * min(1, t / 0.5)) - 0.0165 * max(0, t - 0.18) / 0.82
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        pts = [(sx * (0.315 + 0.07 * t), sy * (0.76 + 0.105 * t), (Z - 0.030) * (1 - t), thick(t), thick(t)) for t in (0, 0.06, 0.15, 0.3, 0.5, 0.7, 0.88, 1)]
        sweep(bm, pts, (0, 1, 0), 20, 4, shift=0.37 * i, ends=False)
    # Rails under the top, set well back.
    for s in (-1, 1):
        for a, b, n in (((s * 0.30, -0.74), (s * 0.30, 0.74), 1), ((-0.30, s * 0.745), (0.30, s * 0.745), 2)):
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            sweep(bm, [(*a, Z - 0.058, 0.010, 0.026), (*mid, Z - 0.054, 0.010, 0.022), (*b, Z - 0.058, 0.010, 0.026)], sides=12, square=0.45, shift=n + s * 0.3)
    parts.append(finish('table_legs', bm, 'walnut_chair'))
    settle(parts, TABLE, 0.6)


def chair_mesh():
    """A carved walnut armchair of no particular maker: one bowed rail is both back and arms,
    four tapered legs, a padded seat. Front +y."""
    bm = bmesh.new()
    for s in (-1, 1):
        # Front leg: up past the seat to carry the arm.
        sweep(bm, [(s * 0.262, 0.232, 0.009, 0.0090, 0.0090), (s * 0.252, 0.222, 0.16, 0.0135, 0.0135), (s * 0.243, 0.206, 0.40, 0.0175, 0.0180),
                   (s * 0.247, 0.176, 0.54, 0.0140, 0.0160), (s * 0.262, 0.118, 0.650, 0.0130, 0.0190)], (0, 1, 0), 12, 5, shift=0.3 * s + 1)
        # Back leg: leans out behind and sweeps up into the rail.
        sweep(bm, [(s * 0.225, -0.290, 0.009, 0.0090, 0.0090), (s * 0.215, -0.245, 0.18, 0.0135, 0.0140), (s * 0.207, -0.205, 0.40, 0.0175, 0.0190),
                   (s * 0.213, -0.212, 0.56, 0.0140, 0.0165), (s * 0.222, -0.236, 0.700, 0.0120, 0.0190)], (0, 1, 0), 12, 5, shift=0.3 * s + 2)
        sweep(bm, [(s * 0.243, 0.205, 0.405, 0.0095, 0.022), (s * 0.232, 0.0, 0.398, 0.0095, 0.019), (s * 0.207, -0.205, 0.402, 0.0095, 0.022)],
              sides=12, square=0.6, shift=3 + s, ends=False)
    for y, x, k in ((0.206, 0.243, 1), (-0.205, 0.207, -1)):
        sweep(bm, [(-x, y, 0.405, 0.0095, 0.022), (0, y + k * 0.008, 0.399, 0.0095, 0.018), (x, y, 0.405, 0.0095, 0.022)], sides=12, square=0.6, shift=4.2 + k, ends=False)
    # The rail: flat where a hand lies, turning upright into a broad back.
    half = [(0.272, 0.190, 0.652, 0.0165, 0.0085, 0.0), (0.275, 0.120, 0.661, 0.0235, 0.0100, 0.0), (0.268, -0.020, 0.680, 0.0245, 0.0120, -0.1),
            (0.246, -0.150, 0.706, 0.0190, 0.0200, -0.22), (0.190, -0.236, 0.738, 0.0125, 0.0340, -0.25), (0.100, -0.277, 0.762, 0.0105, 0.0450, -0.24)]
    sweep(bm, half + [(0, -0.290, 0.770, 0.0100, 0.0480, -0.23)] + [(-p[0], *p[1:]) for p in half[::-1]], sides=16, n=6, square=0.85, shift=5.5)
    # Seat: a pad with a soft crown and a rounded rim, resting in the frame.
    n = 18
    uv = bm.loops.layers.uv['uv']
    sheets = []
    for top in (0, 1):
        grid = {}
        for i in range(n + 1):
            for j in range(n + 1):
                a, b = 2 * i / n - 1, 2 * j / n - 1
                k = max(abs(a), abs(b)) / max(1e-9, (abs(a) ** 5 + abs(b) ** 5) ** 0.2)
                a, b = a * k, b * k
                z = 0.412
                if top:
                    fall = max(0, (max(abs(a), abs(b)) - 0.82) / 0.18)
                    z = 0.424 + 0.030 * math.sqrt(max(0, 1 - fall ** 2.2)) + 0.013 * (1 - a * a) * (1 - b * b)
                    z -= 0.010 * math.exp(-((a / 0.5) ** 2 + ((b + 0.15) / 0.5) ** 2))
                grid[i, j] = bm.verts.new((a * (0.238 + 0.014 * b), b * 0.224 + 0.004, z))
        sheets.append(grid)
        for i in range(n):
            for j in range(n):
                q = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
                f = bm.faces.new(q if top else q[::-1])
                f.smooth, f.material_index = True, 1
                for l in f.loops:
                    l[uv].uv = (l.vert.co.x, l.vert.co.y)
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        f = bm.faces.new((sheets[0][p], sheets[0][q], sheets[1][q], sheets[1][p]))
        f.smooth, f.material_index = True, 1
        for l in f.loops:
            l[uv].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)
    return finish('dining_chair', bm, ['walnut_chair', 'seat_olive'])


def dining_chairs():
    first = chair_mesh()
    rest = [again([first]) for _ in CHAIRS[1:]]
    for objs, (at, turn) in zip([[first], *rest], CHAIRS):
        settle(objs, at, turn)


def tableware():
    z = 0.7422
    X, Y = TABLE
    L.place('wooden_bowl_01', (X + 0.02, Y + 0.05, z), F, turn=30, scale=1.05)
    # Korean pears, heaped: four below, one on top.
    for part, dx, dy, dz, turn in (('a', -0.060, 0.030, 0.022, 10), ('b', 0.045, 0.050, 0.026, 120), ('d', 0.035, -0.050, 0.022, 220), ('e', -0.052, -0.052, 0.024, 60),
                                   ('c', -0.004, 0.004, 0.084, 300)):
        L.place('food_pears_asian_01', (X + 0.02 + dx, Y + 0.05 + dy, z + dz), F, turn=turn, scale=1.28, part='food_pears_asian_01_' + part, center=True, tilt=(8, 10))
    # A white pot and two cups on saucers; a carafe with its glasses.
    tx, ty = X - 0.12, Y - 0.43
    w = 'ceramic_white'
    parts = [lathe('teapot', [
        (0, 0.003), (0.040, 0.003), (0.042, 0), (0.047, 0), (0.050, 0.006), (0.066, 0.035), (0.070, 0.062), (0.062, 0.092), (0.044, 0.108), (0.040, 0.110),
        (0.041, 0.113), (0.036, 0.118), (0.020, 0.124), (0.008, 0.126), (0.007, 0.132), (0.011, 0.139), (0.009, 0.146), (0, 0.148)], w, sides=48)]
    bm = bmesh.new()
    sweep(bm, [(0.058, 0, 0.040, 0.013, 0.013), (0.088, 0, 0.060, 0.0105, 0.0105), (0.106, 0, 0.090, 0.0075, 0.0075), (0.122, 0, 0.104, 0.006, 0.006)], (0, 1, 0), 14)
    sweep(bm, [(-0.056, 0, 0.094, 0.0050, 0.0075), (-0.088, 0, 0.100, 0.0050, 0.0075), (-0.104, 0, 0.074, 0.0050, 0.0075), (-0.090, 0, 0.044, 0.0050, 0.0075),
               (-0.064, 0, 0.034, 0.0050, 0.0075)], (0, 1, 0))
    parts.append(finish('teapot_spout', bm, w))
    settle(parts, (tx, ty), 130, z)
    cup = [(0, 0.004), (0.020, 0.004), (0.022, 0), (0.025, 0), (0.027, 0.006), (0.036, 0.022), (0.040, 0.052), (0.0408, 0.0535), (0.0396, 0.0540),
           (0.0375, 0.0525), (0.033, 0.022), (0.020, 0.009), (0, 0.008)]
    saucer = [(0, 0.004), (0.032, 0.004), (0.034, 0), (0.038, 0), (0.045, 0.005), (0.072, 0.0135), (0.0725, 0.015), (0.070, 0.0155), (0.044, 0.0075), (0, 0.0065)]
    for dx, dy, t in ((0.22, -0.04, 20), (0.16, -0.24, 100)):
        settle([lathe('cup', cup, w, sides=36, at=(0, 0, 0.0066)), lathe('saucer', saucer, w)], (tx + dx, ty + dy), t, z)
    carafe = [(0, 0.004), (0.038, 0.004), (0.041, 0.0), (0.045, 0.003), (0.047, 0.012), (0.047, 0.10), (0.040, 0.145), (0.026, 0.185), (0.025, 0.215), (0.030, 0.240),
              (0.0285, 0.2405), (0.0235, 0.215), (0.0245, 0.185), (0.0385, 0.144), (0.0455, 0.10), (0.0455, 0.013), (0.040, 0.008), (0, 0.008)]
    lathe('carafe', carafe, blown_glass(), at=(X + 0.10, Y + 0.50, z), crisp=True)['role'] = 'glass'
    tumbler = [(0, 0.003), (0.026, 0.003), (0.029, 0), (0.031, 0.003), (0.0345, 0.092), (0.0340, 0.0926), (0.0332, 0.092), (0.0298, 0.008), (0, 0.007)]
    for dx, dy in ((-0.17, 0.60), (0.25, 0.62)):
        lathe('tumbler', tumbler, blown_glass(), at=(X + dx, Y + dy, z), sides=32, crisp=True)['role'] = 'glass'
    settle([linen_cloth()], (X + 0.24, Y - 0.14), 14, z)


def linen_cloth():
    """A napkin folded over twice and laid down by hand."""
    w, l, t = 0.20, 0.145, 0.0017
    # The fold, end on: three layers joined by two round turns.
    line = []
    for k in range(3):
        row = [(-w / 2 + w * i / 14, 0.0013 + k * 2.3 * t) for i in range(15)]
        line += row if k % 2 == 0 else row[::-1]
        if k < 2:
            s = 1 if k % 2 == 0 else -1
            line += [(s * (w / 2 + 1.15 * t * math.sin(q)), 0.0013 + k * 2.3 * t + 1.15 * t * (1 - math.cos(q))) for q in (0.5, 1.05, 1.57, 2.1, 2.64)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    m = 16
    grid = []
    for i, (x, z) in enumerate(line):
        layer = min(2, i // 20)
        grid.append([bm.verts.new((x * (1 + 0.012 * noise.noise(Vector((j * 0.4, layer * 5, 1)))), (j / m - 0.5) * l + 0.004 * layer + 0.003 * noise.noise(Vector((x * 14, layer * 3, 4))),
                                   z + (0.6 + z * 500) * 0.0012 * (1 + noise.noise(Vector((x * 22, j * 0.35, 2)))))) for j in range(m + 1)])
    for i in range(len(line) - 1):
        for j in range(m):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            f.smooth = True
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (a * 0.0135, b * l / m)
    return L.from_bmesh('napkin', bm, 'linen_napkin', F, uv=False)


def pendants():
    """Globes of gathered white paper: six skirts, one above the other, each ruffled at its lower edge."""
    for i, (x, y, low, r) in enumerate(((6.27, 1.86, 1.76, 0.16), (6.53, 2.46, 1.90, 0.16))):
        rnd = random.Random(20 + i)
        lobes, per, tiers, rows = 24, 8, 6, 8
        n = lobes * per
        zc = low + r * 0.88
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('uv')
        for t in range(tiers):
            # From the top down; each skirt starts under the one above and flares out at its edge.
            a0, a1 = math.pi * (0.06 + 0.80 * t / tiers), math.pi * (0.06 + 0.80 * (t + 1) / tiers + 0.055)
            deep = [rnd.uniform(0.45, 1.35) for _ in range(lobes)]
            lean = [rnd.uniform(-0.35, 0.35) for _ in range(lobes)]
            drop = [rnd.uniform(-0.02, 0.03) for _ in range(lobes)]
            grid = []
            for j in range(rows + 1):
                f = j / rows
                row = []
                for k in range(n):
                    g = k / per + 0.5 * (t % 2)
                    m, q = int(g) % lobes, g % 1
                    wave = math.sin(math.pi * q) ** 0.8
                    open_ = f ** 1.4
                    rr = r * (0.90 + 0.05 * math.sin(math.pi * f) + 0.055 * f * f + (0.085 * deep[m] * wave - 0.03) * open_)
                    a = a0 + (a1 - a0) * f + drop[m] * wave * open_
                    b = 2 * math.pi * (g + lean[m] * 0.30 * wave * open_) / lobes
                    row.append(bm.verts.new((rr * math.sin(a) * math.cos(b), rr * math.sin(a) * math.sin(b), rr * 0.95 * math.cos(a))))
                grid.append(row)
            for j in range(rows):
                for k in range(n):
                    m = (k + 1) % n
                    f = bm.faces.new((grid[j + 1][k], grid[j + 1][m], grid[j][m], grid[j][k]))
                    f.smooth = True
                    for l, (u, v) in zip(f.loops, ((k, j + 1), (k + 1, j + 1), (k + 1, j), (k, j))):
                        l[uv].uv = (u / n + 0.13 * t, v / rows * 0.09)
        o = finish('pendant%d' % i, bm, 'lamp_paper')
        o.location = (x, y, zc)
        o.rotation_euler = (rnd.gauss(0, 0.02), rnd.gauss(0, 0.02), rnd.uniform(0, 3))
        top = zc + r * 0.86
        L.cylinder('pendant_cap%d' % i, (x, y, top - 0.012), (x, y, top + 0.022), 0.034, 'plastic_white', F, radius2=0.010)
        L.cylinder('pendant_wire%d' % i, (x, y, top + 0.02), (x, y, L1_CEILING - 0.02), 0.0018, 'plastic_white', F, 8)
        L.cylinder('pendant_rose%d' % i, (x, y, L1_CEILING - 0.026), (x, y, L1_CEILING - 0.0004), 0.045, 'plastic_white', F, 32)
        L.point_light('pendant_light%d' % i, (x, y, zc), 0.16, 'Light/Living', (1, 0.80, 0.58), 0.045)


# ---------------------------------------------------------------- the plant
def plant():
    X, Y = PLANT
    rnd = random.Random(31)
    # Planter: square, tapering to its foot, in a shallow tray.
    H, a, b, t = 0.56, 0.105, 0.140, 0.012
    bm = bmesh.new()
    rows = []
    for h, z in ((a - 0.004, 0.0205), (a, 0.024), (b, H - 0.003), (b - 0.003, H), (b - t, H), (b - t - 0.002, H - 0.004), (b - t - 0.006, H - 0.06)):
        r = 0.012
        rows.append([bm.verts.new((x, y, z)) for cx, cy, s in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
                     for x, y in L.arc((cx * (h - r), cy * (h - r)), r, s, s + 90, 4)])
    for p, q in zip(rows, rows[1:]):
        for i in range(len(p)):
            m = (i + 1) % len(p)
            bm.faces.new((p[i], p[m], q[m], q[i]))
    bm.faces.new(rows[0][::-1])
    pot = [finish('planter', bm, 'planter_grey', uv=True), L.box('planter_tray', (-0.165, -0.165, 0.0), (0.165, 0.165, 0.020), 'planter_grey', F, 0.004, 2)]
    # Soil, a little heaped and rough.
    bm = bmesh.new()
    n = 20
    g = [[bm.verts.new(((i / n - 0.5) * 0.246, (j / n - 0.5) * 0.246,
                        H - 0.045 + 0.018 * (1 - (2 * i / n - 1) ** 2) * (1 - (2 * j / n - 1) ** 2) + 0.007 * noise.noise(Vector((i * 0.9, j * 0.9, 3)))))
          for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])).smooth = True
    pot.append(finish('planter_soil', bm, 'potting', uv=True))
    settle(pot, (X, Y), 4)

    # Film 14:03: one stout cane with a full crown that ends under the painting, a side shoot
    # halfway, and a low young cane. cane: foot, height, lean, radius; head: height on the cane,
    # direction, number of leaves, their size.
    canes = [((0.020, 0.015), 0.66, (-0.03, 0.02), 0.033, [(1.0, (0.10, 0.10, 1), 34, 1.0), (0.86, (-0.8, 0.30, 0.75), 15, 0.92), (0.72, (0.65, 0.55, 0.7), 9, 0.82)]),
             ((-0.055, 0.045), 0.15, (-0.04, 0.03), 0.027, [(1.0, (-0.35, 0.35, 1), 17, 0.72)])]
    wood, green = bmesh.new(), bmesh.new()
    uv = green.loops.layers.uv.new('uv')
    for c, ((x, y), h, (lx, ly), r, heads) in enumerate(canes):
        pts = []
        for i in range(8):
            t = i / 7
            q = r * (1 + 0.06 * math.sin(i * 2.3 + c) - 0.10 * t)
            pts.append((X + x + lx * t + 0.006 * math.sin(i * 1.7 + c), Y + y + ly * t + 0.006 * math.cos(i * 2.1), H - 0.05 + (h + 0.05) * t, q, q))
        sweep(wood, pts, (0, 1, 0), 18, 5, shift=c * 0.21)
        for at, up, leaves, size in heads:
            foot = Vector(pts[round(at * 7)][:3])
            up = Vector(up).normalized()
            long = 0.20 if at == 1 and c == 0 else 0.13
            stem = [foot, foot + up * 0.05, foot + (up + Vector((0, 0, 0.5))).normalized() * long]
            sweep(wood, [(*p, q, q) for p, q in zip(stem, (0.019, 0.016, 0.010))], (0, 1, 0), 12, 4, shift=0.4)
            phase = rnd.uniform(0, 6)
            for i in range(leaves):
                t = min(1, max(0, i / (leaves - 1) + rnd.gauss(0, 0.05)))  # 0 = oldest, lowest
                # Leaves follow the spiral only roughly, and reach for the light of the room and the windows.
                turn = phase + i * 2.399 + rnd.gauss(0, 0.45)
                turn += 0.30 * math.sin(math.pi / 2 - turn)
                rise = math.radians(-6 + 78 * t ** 1.15 + rnd.gauss(0, 11))
                length = size * min(0.60, max(0.20, rnd.gauss(0.46, 0.075))) * (1 - 0.45 * t ** 4)
                half = rnd.uniform(0.026, 0.040) * (0.6 + 0.4 * size)
                droop = 2.5 - 1.5 * t + rnd.gauss(0, 0.38)
                strap_leaf(green, uv, stem[0].lerp(stem[2], 0.15 + 0.85 * t), turn, rise, length, half, droop, rnd,
                           buckle=rnd.uniform(0.5, 1.1) if rnd.random() < 0.28 * (1.2 - t) else 0, age=max(0, 0.22 - t) * 4 * rnd.random())
    finish('plant_canes', wood, 'cane_dracaena')
    L.from_bmesh('plant_leaves', green, 'leaf_dracaena', F, uv=False, smooth=True)['role'] = 'foliage'


# ---------------------------------------------------------------- walls and windows
def picture_on_wall():
    """The mountain painting between the front windows, in a thin white frame."""
    w, h = 0.94, 0.757
    x0, z0, y = 5.37 - w / 2, 1.555, 0.25  # film 14:03: its head level with the curtains', the plant's crown below
    x1, z1 = x0 + w, z0 + h
    e, d = 0.012, 0.034  # frame: face width, depth
    L.boxes('painting_frame', [((x0 - e, y + 0.004, z0 - e), (x0, y + d, z1 + e)), ((x1, y + 0.004, z0 - e), (x1 + e, y + d, z1 + e)),
                               ((x0, y + 0.004, z0 - e), (x1, y + d, z0)), ((x0, y + 0.004, z1), (x1, y + d, z1 + e))], 'laminate_white', F, 0.001)
    L.box('painting_back', (x0 - 0.002, y + 0.003, z0 - 0.002), (x1 + 0.002, y + 0.012, z1 + 0.002), 'joint_dark', F, 0)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    g = 0.004  # shadow gap round the canvas
    # Seen from the room (looking south) the picture's left is at the larger x.
    pts = [(x1 - g, z0 + g), (x0 + g, z0 + g), (x0 + g, z1 - g), (x1 - g, z1 - g)]
    front, rear = ([bm.verts.new((x, y + k, z)) for x, z in pts] for k in (0.028, 0.010))
    for l, q in zip(bm.faces.new(front).loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = q
    for i in range(4):
        for l in bm.faces.new((rear[i], rear[(i + 1) % 4], front[(i + 1) % 4], front[i])).loops:
            l[uv].uv = (0.01, 0.5)
    finish('painting', bm, mats.picture('living_mountains', MADE / 'art' / 'living_mountains.png', 0.55))


def curtains():
    z0, z1, y = 0.008, 2.425, 0.335
    for n, (a, b, pleats) in enumerate(((0.335, 0.86, 7), (4.30, 4.78, 7), (5.96, 6.42, 6))):
        drape('curtain%d' % n, a, b, y, z0, z1, pleats, 50 + n)
    # The track: a slim white channel over each window, its slot dark, on small brackets.
    w = 'track_white'
    for n, (a, b) in enumerate(((0.315, 4.98), (5.82, DINING_FRONT[1] + 0.22))):
        L.boxes('curtain_track%d' % n, [((a, y - 0.013, z1 + 0.004), (b, y - 0.004, z1 + 0.030)), ((a, y + 0.004, z1 + 0.004), (b, y + 0.013, z1 + 0.030)),
                                        ((a, y - 0.013, z1 + 0.030), (b, y + 0.013, z1 + 0.034))], w, F, 0.0008)
        L.box('curtain_slot%d' % n, (a + 0.002, y - 0.004, z1 + 0.020), (b - 0.002, y + 0.004, z1 + 0.0302), 'joint_dark', F, 0)
        holders = []
        m = max(2, round((b - a) / 0.9))
        for i in range(m + 1):
            x = a + 0.06 + (b - a - 0.12) * i / m
            holders += [((x - 0.011, 0.2505, z1 + 0.034), (x + 0.011, y + 0.010, z1 + 0.039)), ((x - 0.011, 0.2505, z1 + 0.010), (x + 0.011, 0.2545, z1 + 0.039))]
        L.boxes('curtain_holders%d' % n, holders, w, F, 0.0008)


def fan():
    """Film 14:45: the pale timber blade of a ceiling fan below the beams of the light well."""
    x, y, z = 2.35, 1.40, 3.42  # under the southern beam; the bays towards the high window stay clear
    L.cylinder('fan_rose', (x, y, 4.085), (x, y, 4.1195), 0.055, 'steel_black', F, 36, 0.065)
    L.cylinder('fan_rod', (x, y, z + 0.06), (x, y, 4.09), 0.0105, 'steel_black', F, 18)
    lathe('fan_motor', [(0, -0.052), (0.060, -0.050), (0.088, -0.036), (0.096, -0.010), (0.092, 0.030), (0.060, 0.058), (0.020, 0.070), (0, 0.070)], 'steel_black', at=(x, y, z), sides=48)
    for i in range(3):
        bm = bmesh.new()
        sweep(bm, [(0.085, 0, 0.0, 0.030, 0.0050, 0.16), (0.16, 0, 0.004, 0.052, 0.0050, 0.17), (0.34, 0.008, 0.006, 0.062, 0.0045, 0.16),
                   (0.56, 0.016, 0.004, 0.056, 0.0040, 0.13), (0.70, 0.020, 0.0, 0.040, 0.0035, 0.10)], sides=16, n=7, square=0.8, shift=i * 0.37)
        settle([finish('fan_blade%d' % i, bm, 'ash_blade')], (x, y), 26 + 120 * i, z)


def plate(name, at, turn, gang=1, kind='switch'):
    """A switch or socket plate, white, its rockers proud by a hair. Faces +y before turning."""
    w, h = 0.078 + 0.046 * (gang - 1), 0.120 if kind == 'switch' else 0.078
    bm = bmesh.new()
    L.add_box(bm, (-w / 2, 0.0003, -h / 2), (w / 2, 0.0085, h / 2), 0.0025, 0, 2)
    if kind == 'switch':
        k = (w - 0.022) / gang
        for i in range(gang):
            a = -w / 2 + 0.011 + i * k
            tip = Matrix.Rotation(0.028 * (1 if i % 2 else -1), 4, 'X')
            L.add_box(bm, (a + 0.0008, 0.007, -h / 2 + 0.020), (a + k - 0.0008, 0.0115, h / 2 - 0.020), 0.0012, 1, 1, tip)
    else:
        L.add_cylinder(bm, (0, 0.008, 0), (0, 0.0105, 0), 0.0215, 28, mat_index=0)
        L.add_cylinder(bm, (0, 0.0103, 0), (0, 0.0108, 0), 0.0185, 28, mat_index=1)
        for d in (-0.0095, 0.0095):
            L.add_cylinder(bm, (d, 0.0106, 0), (d, 0.0111, 0), 0.0024, 10, mat_index=2)
    settle([L.from_bmesh(name, bm, ['plastic_white', 'ceramic_white', 'joint_dark'], F)], at[:2], turn, at[2])


def small_fittings():
    plate('switch_south', (5.03, 0.25, 1.12), 0)
    plate('socket_south', (5.78, 0.25, 0.30), 0, 1, 'socket')
    plate('switch_stair', (8.17, 4.97, 1.20), 180, 3)
    plate('socket_stair', (8.17, 4.97, 0.30), 180, 1, 'socket')
    # A thermostat with a dark glass face above the switches.
    L.box('thermostat', (8.125, 4.955, 1.36), (8.215, 4.9697, 1.45), 'plastic_white', F, 0.003, 2)
    L.box('thermostat_face', (8.135, 4.9538, 1.385), (8.205, 4.9552, 1.44), 'screen_off', F, 0.0004)
    # Shadow gap where the walls meet the low ceiling, and a 45 mm skirting the colour of the wall.
    c = L1_CEILING
    L.boxes('ceiling_gap', [((5.045, 0.2498, c - 0.007), (11.14, 0.2508, c)), ((8.03, 4.9692, c - 0.007), (11.14, 4.9702, c))], 'gap_shade', F, 0)
    L.boxes('skirting', [((4.745, 0.2502, 0.0005), (5.995, 0.2585, 0.045)), ((8.03, 4.9615, 0.0005), (8.40, 4.9698, 0.045))], 'plaster_cream', F, 0.002)
    # Downlights: a white trim, a dark throat and the lamp set back in it.
    for i, (x, y) in enumerate((x, y) for x in (5.55, 7.75) for y in (0.95, 2.65, 4.35)):
        bm = bmesh.new()
        add_lathe(bm, [(0.0315, -0.0007), (0.0330, -0.0035), (0.0400, -0.0042), (0.0435, -0.0026), (0.0440, 0.0)], 36, 0)
        add_lathe(bm, [(0.021, -0.0006), (0.0325, -0.0008)], 36, 1)
        add_lathe(bm, [(0.0, -0.0005), (0.021, -0.0005)], 28, 2)
        L.from_bmesh('downlight%d' % i, bm, ['ceiling_white', 'plastic_black', 'glow_soft'], F).location = (x, y, c - 0.0002)
        L.spot_light('downlight_lamp%d' % i, (x, y, c - 0.012), 6, 'Light/Living', angle=75, blend=0.8)


def daylight():
    """What a photographer does with a bounced flash: more of the windows' own soft light, so that
    black leather and slate keep their detail while the garden is not burnt out."""
    warm = (1.0, 0.965, 0.91)
    for i, (at, size, watts, to) in enumerate((((2.76, 0.46, 1.20), (3.6, 2.2), 20, (0, 1, 0)), ((2.53, 5.46, 1.22), (4.2, 2.2), 22, (0, -1, 0)),
                                               ((7.30, 0.46, 1.20), (2.2, 2.2), 20, (0, 1, 0)))):
        o = L.area_light('window_fill%d' % i, at, size, watts, 'Light/Living', warm, to)
        o.visible_glossy = False
    # The high window: a bright overcast sky close behind its glass, white as in the film (14:30), which
    # fills the top of the well and runs down the beams from the north.
    a, b, z0, z1 = CLERESTORY
    o = L.area_light('window_fill_high', ((a + b) / 2, 5.70, (z0 + z1) / 2 + 0.05), (b - a + 0.5, z1 - z0 + 0.5), 110, 'Light/Living', (1.0, 0.985, 0.95), (0, -1, -0.02))
    o.visible_camera = True
    # The same light thrown back from the white ceiling above the beams, towards the far bays: little,
    # so that the beams keep a lit side and a shaded one.
    for i, y in enumerate((1.40, 2.87, 4.30)):
        o = L.area_light('window_fill_bay%d' % i, (2.58, y, 4.60), (4.2, 0.5), (4, 3, 1.5)[i], 'Light/Living', (1.0, 0.975, 0.93), (0, 0, 1))
        o.visible_glossy = False
    for i, (a, b) in enumerate(((4.305, 5.50), (2.87, 4.305), (1.40, 2.87), (0.26, 1.40))):
        o = L.box('well_daylight%d' % i, (0.27, a, 5.492), (4.89, b, 5.496), 'living_day%d' % i, F, 0)
        o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
        o['web'] = 'skip'
    bpy.app.handlers.render_init.append(evening)


def evening(*_):
    """The sky is chosen after the house is built. At dusk the windows give nothing extra and the
    paper lamps, held back by day so that their pleats show, light the table."""
    if bpy.context.scene.world and bpy.context.scene.world.name.startswith('sky dusk'):
        for o in bpy.data.objects:
            if o.name.startswith('window_fill'):
                o.data.energy = 0.3 if 'bay' not in o.name else 0.05
            elif o.name.startswith('pendant_light'):
                o.data.energy = 0.9
