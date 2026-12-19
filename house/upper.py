"""Everything upstairs: family room, timber tunnel, the children's rooms, the wife's study in its
raised box, the vanity passage, master bedroom, bathroom, shower and the spare room.
Furniture and props are in upper_props.py, bedding in upper_cloth.py, printed things in upper_art.py.

The tunnel and the rooms follow the film (5:26-6:43, 3:30, 9:10, 10:30) where it shows them."""
import math
import random

import bmesh
from mathutils import Matrix, Vector

from . import lib as L
from . import mats
from . import upper_cloth as K
from . import upper_props as U
from .arch import plate as outline_plate
from .cameras import CAMERAS
from .plan import *
from .upper_props import C, moved

F, TOP = L2, L2_CEILING
LAMP = 'Light/upper'
AMBER = (1, 0.83, 0.48)  # in the tunnel: the film's walls are amber, not yellow
WARMER = (1, 0.85, 0.52)  # the other LED lines; the camera's film-like curve pushes them towards orange

CAMERAS.update({
    'tunnel_back': dict(eye=(14.9, 11.75, 4.40), look=(6.0, 11.60, 4.25), fov=62, ev=2.0, wb=5600, level=True),
    'son_desk': dict(eye=(11.75, 12.42, 4.55), look=(11.95, 14.8, 4.22), fov=88, ev=2.0, wb=5700, level=True),
    'daughter_bed': dict(eye=(15.35, 12.55, 4.36), look=(17.6, 13.75, 3.62), fov=62, ev=1.9, wb=5500),
    'wife_steps': dict(eye=(6.0, 9.2, 4.5), look=(7.8, 9.3, 4.9), fov=84, ev=1.8, wb=5500),
    'wife_desk': dict(eye=(7.80, 8.75, 5.25), look=(7.05, 10.8, 4.75), fov=80, ev=1.7, wb=5700, light='morning'),
    'landing': dict(eye=(5.5, 7.5, 4.45), look=(6.35, 9.9, 3.9), fov=59, ev=2.0, wb=5500),
    'vanity_basin': dict(eye=(13.05, 3.75, 4.50), look=(11.6, 4.75, 3.95), fov=70, ev=2.1, wb=4700),
    'master_bed': dict(eye=(15.6, 4.3, 4.35), look=(18.6, 1.6, 3.65), fov=70, ev=2.2, wb=5300),
    'bath': dict(eye=(10.75, 2.55, 4.45), look=(8.9, 0.4, 4.0), fov=84, ev=1.8, wb=5400, level=True),
    'spare': dict(eye=(8.2, 2.55, 4.45), look=(5.4, 0.5, 4.0), fov=84, ev=1.8, wb=5700, level=True),
})


DAY = (1, 0.94, 0.85)
TUNNEL_WASH = 0.30  # watts per metre


def lamps(where, spots, watts=1.6, z=TOP):
    """Recessed lamps, low enough not to fight the daylight."""
    for x, y in spots:
        U.downlight('down', (x, y, z), where, LAMP, watts, 95, DAY)


def panel_lamp(name, at, size, where, watts, turn=0):
    """A flat ceiling lamp, as Korean rooms have."""
    with moved(at, turn):
        a, b = size[0] / 2, size[1] / 2
        L.box(name, (-a, -b, -0.028), (a, b, -0.0005), 'plastic_white', where, 0.006, 2)
        face = L.box(name + '_face', (-a + 0.012, -b + 0.012, -0.0292), (a - 0.012, b - 0.012, -0.027), 'glow_day', where, 0)
        light = L.area_light(name + '_light', (0, 0, -0.034), size, watts, LAMP, color=(1, 0.96, 0.89))
        face.visible_glossy = light.visible_glossy = False  # or it hangs as a white bar in every window


mats.GLOW['glow_day'] = ((1.0, 0.95, 0.87), 3.0)


def build():
    for name, depth, scale in (('up_grey', 0.0028, 4.0), ('up_navy', 0.0028, 4.0), ('up_white', 0.0024, 4.5), ('up_throw', 0.003, 4.0), ('up_rose', 0.003, 6.0), ('up_quilt', 0.0045, 5.0)):
        K.creased(name, depth, scale)
    skirting()
    family()
    tunnel()
    son()
    daughter()
    wife()
    vanity()
    master()
    wet_rooms()
    spare()


def skirting():
    """A low painted skirting, broken at doors and where joinery stands against the wall."""
    w, h, d = 'L2/Trim', 0.045, 0.008
    runs = []
    for axis, at, look, spans in (
        ('x', 14.81, -1, [(5.29, 9.18), (9.30, 13.80), (13.92, 17.0)]), ('y', 9.18, -1, [(12.13, 14.81)]),
        ('x', 11.17, 1, [(8.03, 9.14), (13.96, 17.4)]), ('y', 5.29, 1, [(5.76, 11.6)]),
        ('x', 12.30, 1, [(9.30, 10.53), (11.42, 13.80)]), ('y', 9.30, 1, [(12.30, 14.81)]), ('y', 13.92, 1, [(12.14, 14.81)]),
        ('y', 18.95, -1, [(0.25, 4.97)]), ('x', 4.97, -1, [(13.80, 18.95), (8.03, 10.26)]), ('x', 0.25, 1, [(13.80, 18.95), (5.18, 8.46)]),
        ('y', 13.80, 1, [(0.25, 2.88), (3.98, 4.97)]), ('x', 2.88, 1, [(5.05, 6.62), (7.54, 9.21), (10.05, 11.67), (12.51, 13.68)]),
        ('y', 10.26, -1, [(3.96, 4.97)]), ('y', 8.46, -1, [(0.25, 2.76)]), ('x', 2.76, -1, [(5.18, 6.62), (7.54, 8.46)]),
        ('y', 6.54, -1, [(8.10, 8.78), (9.73, 10.92)]), ('x', 10.92, 1, [(6.54, 8.03)]),
    ):
        for a, b in spans:
            p, q = ((a, at), (b, at + look * d)) if axis == 'x' else ((at, a), (at + look * d, b))
            runs.append(((min(p[0], q[0]), min(p[1], q[1]), F + 0.001), (max(p[0], q[0]), max(p[1], q[1]), F + h)))
    L.boxes('skirting', runs, 'plaster_cream', w, 0.0015)


# ---------------------------------------------------------------- family room
def family():
    w = 'L2/Family'
    # Wall of open shelves on the west side: oak uprights and boards, closed boxes at the foot.
    x0, x1, y0, y1 = 5.295, 5.60, 11.70, 14.78
    bays, t = 4, 0.024
    levels = [0.46, 0.83, 1.18, 1.53, 1.86, 2.19]
    step = (y1 - y0 - t) / bays
    items = []
    tone = [1.0, 0.94, 1.05, 0.98, 1.03, 0.95, 1.01, 0.97]
    for i in range(bays + 1):
        y = y0 + i * step
        k = tone[i]
        items.append(((x0, y, F), (x1, y + t, F + 2.45), 0, (k, k, k)))
    for i in range(bays):
        a, b = y0 + i * step + t + 0.0005, y0 + (i + 1) * step - 0.0005
        for j, h in enumerate([0.05, *levels, 2.45 - t]):
            k = tone[(i * 3 + j) % 8]
            items.append(((x0 + 0.008, a, F + h), (x1 - 0.004, b, F + h + t), 0, (k, k * 0.99, k * 0.98)))
        items.append(((x0 + 0.02, a, F + 0.001), (x1 - 0.05, b, F + 0.05), 0, (0.7, 0.7, 0.7)))
    U.timber('family_shelves', items, 'up_oak', w, 0.0015)
    L.box('family_shelves_back', (x0 - 0.001, y0 + 0.002, F + 0.05), (x0 + 0.008, y1 + 0.0, F + 2.44), 'up_wardrobe', w, 0)
    doors = []
    for i in range(bays):
        a, b = y0 + i * step + t + 0.002, y0 + (i + 1) * step - 0.002
        m = (a + b) / 2
        for p, q in ((a, m - 0.0012), (m + 0.0012, b)):
            doors.append(((x1 - 0.020, p, F + 0.078), (x1 + 0.001, q, F + 0.456)))
    L.boxes('family_drawers', doors, 'up_wardrobe', w, 0.0015)
    for a, b in ((d[0][1], d[1][1]) for d in doors):
        U.lathe('family_knob', [(0, 0.018), (0.009, 0.018), (0.011, 0.014), (0.006, 0.006), (0.006, 0)], (x1 + 0.001, (a + b) / 2, F + 0.40), 'up_bronze', w, 20, axis=(1, 0, 0))
    face, along = (1, 0), (0, 1)
    shelf = lambda i, j: (x1 - 0.045, y0 + i * step + t + 0.008, F + levels[j] + t + 0.0003)
    row = lambda i, j, off, length, **k: U.books('family_books', tuple(Vector(shelf(i, j)) + Vector((0, off, 0))), along, face, length, w, seed=i * 10 + j, **k)
    inner = step - t - 0.016
    tall, low = dict(heights=(0.20, 0.275), depths=(0.16, 0.21)), dict(heights=(0.15, 0.20), depths=(0.12, 0.15))
    row(0, 0, 0, inner * 0.97, kids=True, **tall)
    row(1, 0, 0, inner * 0.62, kids=True, **tall)
    row(2, 0, 0.30, inner * 0.55, kids=True, **tall)
    row(3, 0, 0, inner * 0.9, kids=True, **tall)
    row(0, 1, 0, inner * 0.55, kids=True, **tall)
    row(2, 1, 0, inner * 0.8, kids=True, **tall)
    row(3, 1, 0.24, inner * 0.6, kids=True, **low)
    row(1, 2, 0, inner * 0.7, **tall)
    row(3, 2, 0, inner * 0.5, **tall)
    row(0, 2, 0.22, inner * 0.65, **low)
    row(0, 3, 0, inner * 0.8, **low)
    row(2, 3, 0, inner * 0.45, **tall)
    row(1, 4, 0.1, inner * 0.5, **low)
    row(3, 4, 0, inner * 0.6, **tall)
    # games in their boxes, lying flat
    def game(i, j, off, sizes, seed):
        x, y, z = shelf(i, j)
        for n, (l, d, h, c, cell) in enumerate(sizes):
            q = (x - d / 2 - 0.004 * n, y + off + l / 2, z)
            with moved(q, (-1) ** n * 1.6 + seed):
                L.boxes('game', [((-d / 2, -l / 2, 0), (d / 2, l / 2, h * 0.52), 0, C(c, 0.85)), ((-d / 2 - 0.001, -l / 2 - 0.001, h * 0.25), (d / 2 + 0.001, l / 2 + 0.001, h), 0, C(c))], 'up_any', w, 0.0015)
                U.card('game_print', (d / 2 + 0.001, 0, h * 0.625), (l * 0.8, h * 0.5), (1, 0, 0), 'upper_covers.png', w, (cell / 4, 0.60, cell / 4 + 0.25, 0.66), 0.0003)
            z += h + 0.0005
    game(1, 1, 0.05, [(0.36, 0.25, 0.065, '#e4572e', 0), (0.30, 0.22, 0.055, '#2f7fb5', 1), (0.29, 0.22, 0.05, '#f3c12f', 2)], 1)
    game(2, 2, 0.10, [(0.40, 0.24, 0.05, '#5b8e7d', 3), (0.38, 0.23, 0.06, '#efe9dc', 1)], -1)
    game(1, 0, inner * 0.64, [(0.22, 0.2, 0.045, '#8ecae6', 2), (0.21, 0.19, 0.06, '#d64570', 0)], 2)
    # covers turned to the front, baskets, small things
    for i, j, off, cell in ((0, 1, 0.50, 0), (2, 3, 0.56, 13), (0, 2, 0.10, 5), (1, 3, 0.14, 9)):
        x, y, z = shelf(i, j)
        U.card('family_cover', (x - 0.055, y + off, z + 0.125), (0.185, 0.25), (1, 0, 0.16), 'upper_covers.png', w, U.grid_cell(cell), 0.012)
    L.place('wicker_basket_01', (5.455, y0 + 1.02 + step * 0.0 + 0.35, F + levels[3] + t), w, 90, 1.05)
    L.place('wicker_basket_01', (5.455, y0 + 2 * step + 0.22, F + levels[0] + t), w, 88, 1.0)
    L.place('potted_plant_04', (5.46, y0 + 3 * step + 0.62, F + levels[2] + t), w, 40, 0.85)
    L.place('ceramic_vase_01', (5.45, y0 + 2 * step + 0.3, F + levels[4] + t), w, 10, 0.62)
    U.jar('family_jar', (5.46, y0 + 0.30, F + levels[4] + t), w, '#a9b4a8', 0.075, 0.17)
    U.pavilion((5.50, y0 + step + 0.62, F + levels[4] + t), w)
    for k, (c, r) in enumerate((('#f3c12f', 0.030), ('#e4572e', 0.024), ('#17bebb', 0.027))):  # stacking blocks
        U.ball('blocks', (5.50, y0 + 3 * step + 0.10, F + levels[1] + t + 0.026 + 0.048 * k), (r, r, 0.026), 'up_any', w, C(c), squash=6)

    # The table, long side to the window, a bench on the near side and two light chairs beyond.
    cx, cy, l, d, h = 7.45, 13.32, 2.40, 0.86, 0.735
    U.board('family_table', (cx - l / 2, cy - d / 2, F + h - 0.032), (cx + l / 2, cy + d / 2, F + h), 'up_oak', w, 0.004, 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (l / 2 - 0.10), cy + sy * (d / 2 - 0.085)
            U.lathe('family_table_leg', [(0, 0), (0.019, 0), (0.030, h - 0.07), (0.030, h - 0.033), (0, h - 0.033)], (x, y, F), 'up_oak', w, 28)
        U.board('family_table_rail', (cx + sx * (l / 2 - 0.10) - 0.013, cy - d / 2 + 0.10, F + h - 0.095), (cx + sx * (l / 2 - 0.10) + 0.013, cy + d / 2 - 0.10, F + h - 0.033), 'up_oak', w, 0.002)
        U.board('family_table_rail2', (cx - l / 2 + 0.12, cy + sx * (d / 2 - 0.085) - 0.011, F + h - 0.095), (cx + l / 2 - 0.12, cy + sx * (d / 2 - 0.085) + 0.011, F + h - 0.033), 'up_oak', w, 0.002)
    by, bl = cy - 0.60, 1.9
    U.board('family_bench', (cx - bl / 2, by - 0.17, F + 0.415), (cx + bl / 2, by + 0.17, F + 0.445), 'up_oak', w, 0.004, 2)
    for sx in (-1, 1):
        x = cx + sx * (bl / 2 - 0.16)
        for sy in (-1, 1):
            U.lathe('bench_leg', [(0, 0), (0.015, 0), (0.021, 0.414), (0, 0.414)], (x, by + sy * 0.115, F), 'up_oak', w, 22)
        U.board('bench_rail', (x - 0.010, by - 0.10, F + 0.355), (x + 0.010, by + 0.10, F + 0.414), 'up_oak', w, 0.002)
    L.soft_box('bench_pad', (cx - 0.86, by - 0.155, F + 0.445), (cx - 0.02, by + 0.155, F + 0.478), 'up_grey', w, 0.015, 0.006, 12, seed=4)
    U.wood_chair((cx - 0.52, cy + 0.50, F), 176, w)
    U.wood_chair((cx + 0.42, cy + 0.56, F), 189, w)
    U.wood_chair((cx + 1.50, cy + 0.04, F), 97, w)
    # on the table: reading, drawing, fruit
    z = F + h
    U.open_book('family_open', (cx - 0.28, cy - 0.12, z), 8, w)
    U.stack('family_stack', (cx + 0.30, cy + 0.16, z), w, 3, 12, seed=3, size=(0.22, 0.27), kids=True)
    U.card('family_drawing', (cx + 0.66, cy - 0.14, z), (0.36, 0.2475), (0, 0, 1), 'upper_child.png', w, thick=0.0012, up=(0.12, 1, 0))
    U.pencils('family_pencils', (cx + 0.86, cy + 0.14, z), w, 2, 12, '#e9e4d8')
    for i, (c, a) in enumerate((('#e4572e', 20), ('#2f7fb5', 65), ('#f3c12f', -30))):
        x, y, r = cx + 0.60 + 0.12 * i, cy - 0.31 + 0.03 * (i % 2), math.radians(a)
        U.paint(L.cylinder('crayon', (x, y, z + 0.0045), (x + 0.09 * math.cos(r), y + 0.09 * math.sin(r), z + 0.0045), 0.0045, 'up_any', w, 10), C(c))
    L.place('wooden_bowl_01', (cx - 0.72, cy + 0.14, z), w, 30, 1.0)
    L.place('food_pears_asian_01', (cx - 0.72, cy + 0.13, z + 0.052), w, 15, 0.85)
    U.mug('family_mug', (cx - 0.52, cy - 0.24, z), w, '#c8b7a0', turn=200)
    U.mug('family_mug', (cx + 0.10, cy + 0.27, z), w, '#e9e4d8', turn=40)
    U.pendant('family_pendant', (cx, cy, F + 1.62), TOP, w, LAMP, 0.27, 0.20, 2.5)
    # rug, blind rolled up, lamps in the ceiling
    rug('family_rug', (cx - 1.55, cy - 1.05), (cx + 1.55, cy + 0.98), w, 'up_rug')
    U.telescope((8.36, 14.36, F), 12, w)
    L.place('potted_plant_02', (8.88, 12.45, F), w, 120, 1.25)
    U.blind('family_blind', 'x', 14.784, (FAMILY_NORTH[0] - 0.05, FAMILY_NORTH[1] + 0.05), FAMILY_NORTH[3] + 0.075, 0.30, w)
    lamps(w, [(x, y) for x in (6.1, 8.6) for y in (11.75, 14.15)])
    panel_lamp('family_lamp', (7.45, 12.75, TOP), (1.5, 0.30), w, 16)
    U.air_unit('family_air', (7.4, 11.95, TOP), w, 180)
    U.plate('family_switch', (9.18, 12.62, F + 1.15), (-1, 0), w, 'switch')
    U.plate('family_socket', (9.05, 14.81, F + 0.32), (0, -1), w)
    # the landing: two children's drawings of the house, framed, on the long west wall
    frame('landing_picture', (5.29, 10.35, F + 1.50), (0.62, 0.43), (1, 0), 'upper_child.png', 'L2/Landing')
    lamps('L2/Landing', [(5.95, 6.2), (5.95, 8.1), (5.95, 10.2)])


def rug(name, lo, hi, where, mat, thick=0.009, seed=2):
    """A hand-woven wool rug: a ground cloth with a closed edge, and on it rows of fat loops that the
    web model leaves away. The loops are a few small patches laid out again and again."""
    (x0, y0), (x1, y1) = lo, hi
    k = (1.10, 1.08, 1.05) if mat == 'up_white' else (0.86, 0.83, 0.77)
    U.paint(L.box(name, (x0, y0, F + 0.0005), (x1, y1, F + thick - 0.001), 'up_rug', where, 0.004, 2), k)
    nx, ny = max(1, round((x1 - x0) / 0.34)), max(1, round((y1 - y0) / 0.34))
    a, b = (x1 - x0) / nx, (y1 - y0) / ny
    rnd = random.Random(seed)
    patches = U.loops('wool_white' if mat == 'up_white' else 'wool', 0.34, k)
    turn = Matrix.Rotation(math.pi, 4, 'Z')
    for i in range(nx):
        for j in range(ny):
            m = Matrix.Translation((x0 + (i + 0.5) * a, y0 + (j + 0.5) * b, F + thick - 0.003)) @ Matrix.Diagonal((a / 0.34, b / 0.34, 1, 1))
            o = L.bpy.data.objects.new(name + '_loops', rnd.choice(patches))
            o.matrix_world = m @ turn if rnd.random() < 0.5 else m
            o['web'] = 'skip'
            L.link(o, where)


def frame(name, at, size, normal, image, where, cell=(0, 0, 1, 1), margin=0.05, wood='up_oak'):
    """A thin oak frame on a wall, a paper mount, the picture, and glass left out. at: centre on the wall."""
    turn = math.degrees(math.atan2(normal[1], normal[0])) + 90
    w, h = size[0] / 2 + margin, size[1] / 2 + margin
    with moved(at, turn):
        e, d = 0.014, 0.024
        U.timber(name, [((-w - e, -d, -h - e), (-w, -0.001, h + e)), ((w, -d, -h - e), (w + e, -0.001, h + e)), ((-w, -d, h), (w, -0.001, h + e)), ((-w, -d, -h - e), (w, -0.001, -h))], wood, where, 0.0012)
        L.box(name + '_mount', (-w, -0.012, -h), (w, -0.004, h), 'paper', where, 0)
        U.card(name + '_print', (0, -0.012, 0), size, (0, -1, 0), image, where, cell, 0.0014, rough=0.7)


# ---------------------------------------------------------------- the timber tunnel
def tunnel():
    """Lined all round with upright white-oak panels. The north side runs up, over a round corner
    and across the ceiling in one piece, as in the film; the light sits in the sharp south corner."""
    w = 'L2/Tunnel'
    xa, xb = 9.160, 13.940  # 20 mm proud of the plaster at both ends
    south, north, high, r, t = 11.190, 12.100, F + 2.30, 0.335, 0.030
    joints = [xa, 9.86, 10.55, 11.40, 12.03, 12.67, 13.31, xb]
    spring = high - r
    led = 0.019  # leg of the corner profile that holds the light

    def profile(off):
        """Section from the north foot over the corner to the south edge of the ceiling, `off` behind the face."""
        n, c, rr = north + off, high + off, r + off
        arc = [(n - rr + rr * math.cos(a), c - rr + rr * math.sin(a)) for a in [math.pi / 2 * i / 18 for i in range(1, 18)]]
        return [(n, F + 0.003), (n, spring), *arc, (n - rr, c), (south + led - 0.004, c)]

    def panel(name, x0, x1, pts, seed, inner):
        """One veneered sheet following `pts` [(y, z)], its long edges eased and returned into the joint."""
        g, e = 0.0019, 0.0014
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('uv')
        col = bm.loops.layers.float_color.new('tint')
        k = 1 + 0.045 * math.sin(seed * 2.4)
        rgb = (k, k * (1 - 0.012 * math.sin(seed)), k * (1 - 0.03 * math.sin(seed * 1.7)), 1)
        back, rim = inner(0.007), inner(e * 0.8)
        s = [0.0]
        for a, b in zip(pts, pts[1:]):
            s.append(s[-1] + math.dist(a, b))
        cols = [(x0 + g, back), (x0 + g, rim), (x0 + g + e, pts), (x1 - g - e, pts), (x1 - g, rim), (x1 - g, back)]
        grid = [[bm.verts.new((x, y, z)) for y, z in line] for x, line in cols]
        for c in range(5):
            for i in range(len(pts) - 1):
                f = bm.faces.new((grid[c][i], grid[c + 1][i], grid[c + 1][i + 1], grid[c][i + 1]))
                f.smooth = True
                for l, (q, n) in zip(f.loops, ((c, i), (c + 1, i), (c + 1, i + 1), (c, i + 1))):
                    l[uv].uv = (cols[q][0] - x0 + seed * 1.37, s[n] + seed * 2.11)
                    l[col] = rgb
        for q in (1, 2, 3, 4):
            for a, b in zip(grid[q], grid[q][1:]):
                bm.edges.get((a, b)).smooth = False
        o = L.from_bmesh(name, bm, 'up_tunnel', w, uv=False)
        return o

    for i, (a, b) in enumerate(zip(joints, joints[1:])):
        whole = profile(0)
        if abs(a - 10.55) < 1e-6:  # the door: the sheet above it starts at the spring of the curve
            cut = lambda off: [(y, max(z, spring + 0.0015)) for y, z in profile(off)[1:]]
            panel('tunnel_over_door', a, b, cut(0), i + 1, cut)
        else:
            panel('tunnel_panel%d' % i, a, b, whole, i + 1, profile)
        wall_ = lambda off: [(south - off, F + 0.003), (south - off, high - led + 0.004)]
        # the south sheets wind the other way round, so their rows run from the top down
        panel('tunnel_south%d' % i, a, b, wall_(0)[::-1], i + 9, lambda off: wall_(off)[::-1])
    # Behind the joints: dark, so that no plaster shines through.
    U.board('tunnel_back_s', (xa + 0.004, 11.171, F + 0.002), (xb - 0.004, 11.181, high - 0.03), 'walnut_dark', w, 0)
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, z)) for y, z in profile(0.011)] for x in (xa + 0.004, xb - 0.004)]
    for i in range(len(rows[0]) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    L.from_bmesh('tunnel_back_n', bm, 'walnut_dark', w)
    # Both ends are closed by a frame of solid oak, 45 mm deep, that stands 45 mm into the passage
    # on the round side: the pale band round the opening in the film. The light runs into it.
    for x0, x1 in ((xa - 0.002, xa + 0.060), (xb - 0.060, xb + 0.002)):
        bm = bmesh.new()
        arch = lambda off: profile(off)[1:-2]
        wide = 0.080  # how far it stands into the opening
        inside = [(south - 0.0005, F + 0.001), (south - 0.0005, high - wide)] + arch(-wide)[::-1] + [(north - wide, F + 0.001)]
        outside = [(south - t + 0.0008, F + 0.001), (south - t + 0.0008, high + t)] + arch(t)[::-1] + [(north + t, F + 0.001)]
        a0, a1, b0, b1 = ([bm.verts.new((x, y, z)) for y, z in line] for x, line in ((x0, inside), (x1, inside), (x0, outside), (x1, outside)))
        for i in range(len(inside) - 1):
            for q in ((a0[i], a0[i + 1], b0[i + 1], b0[i]), (a1[i + 1], a1[i], b1[i], b1[i + 1]), (b0[i], b0[i + 1], b1[i + 1], b1[i]), (a0[i + 1], a0[i], a1[i], a1[i + 1])):
                bm.faces.new(q)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2 and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6], offset=0.0015, segments=2, affect='EDGES')
        crease(L.from_bmesh('tunnel_edge', bm, 'up_tunnel_edge', w, smooth=True))
    # Plaster above the round corner, flush with the partitions at either end.
    arch = profile(t)[1:-1]
    gap = [(12.121, spring), (12.121, F + 2.361), (11.169, F + 2.361), (11.169, high + t)] + [(y, z) for y, z in arch[::-1]]
    for x0, x1 in ((9.18, 9.30), (13.80, 13.92)):
        outline_plate('tunnel_spandrel', 'x', (x0, x1), gap, 'plaster_cream', w)
    # The light: a slim three-cornered profile in the south corner, shining down and across.
    U.sweep('tunnel_led', [(south, high - led), (south + led, high), (south, high)], xb - xa - 0.124, (xa + 0.062, 0, 0), 'up_led', w, 0, axis='x')
    n = 3
    for i in range(n):
        l = (xb - xa - 0.13) / n
        L.area_light('tunnel_led_light', (xa + 0.065 + l * (i + 0.5), south + led * 0.5 + 0.004, high - led * 0.5 - 0.004), (l, 0.016), 0.115 * l, LAMP,
                     color=AMBER, toward=(0, 1, -0.8), spread=150)
        # The south wall has the lamp above its own face and stayed dead brown; at 5:26 it glows as the
        # rest does. A wash without a source to be seen stands in for the light that the round side returns.
        wash = L.area_light('tunnel_wash', (xa + 0.065 + l * (i + 0.5), 11.98, high - 0.62), (l, 0.5), TUNNEL_WASH * l, LAMP, color=(1, 0.86, 0.60), toward=(0, -1, -0.10), spread=130)
        wash.visible_glossy = False
    # The flush door to the son's room, a full panel wide, with a bronze knob.
    a, b = 10.55, 11.40
    door = lambda off: [(north + off, F + 0.005), (north + off, spring - 0.0015)]
    panel('tunnel_door', a + 0.0008, b - 0.0008, door(0), 3, door)
    L.box('tunnel_door_core', (a + 0.004, north + 0.0075, F + 0.006), (b - 0.004, north + 0.045, spring - 0.004), 'laminate_cream', w, 0.002)
    L.boxes('tunnel_door_frame', [((a - 0.0005, north + 0.046, F), (a + 0.030, 12.306, F + 2.12)), ((b - 0.030, north + 0.046, F), (b + 0.0005, 12.306, F + 2.12)),
                                  ((a + 0.030, north + 0.046, spring - 0.030), (b - 0.030, 12.306, F + 2.12))], 'laminate_cream', w, 0.002)
    knob = [(0, 0.052), (0.014, 0.0515), (0.024, 0.046), (0.0275, 0.036), (0.024, 0.026), (0.012, 0.020), (0.0095, 0.012), (0.0095, 0.006), (0.026, 0.005), (0.027, 0.003), (0.027, 0)]
    U.lathe('tunnel_knob', knob, (b - 0.075, north, F + 0.98), 'up_bronze', w, 40, axis=(0, -1, 0))
    U.lathe('tunnel_knob', knob, (b - 0.075, north + 0.045, F + 0.98), 'up_bronze', w, 40, axis=(0, 1, 0))


# ---------------------------------------------------------------- the son's room
SON_COVER = dict(size=(1.50, 1.56), place=(-0.12, -0.10, 0.56), slack=0.88, rumple=0.06, crumple=0.04, seed=17, mats=('up_navy', 'up_white'), fold=0.24,
                 seam=lambda i, j: i % 14 == 7 and j % 14 == 7, pressure=5, bend=0.12, tension=10, shear=2.2, mass=0.3, friction=40, frames=60)


def son():
    w = 'L2/Son'
    # One long desk under the strip window, wall to shelves, brown oak on black steel legs.
    x0, x1, y0, y1, h = 10.40, 13.335, 14.14, 14.805, 0.735
    U.board('son_desk', (x0, y0, F + h - 0.036), (x1, y1, F + h), 'up_desk', w, 0.002)
    U.board('son_desk_lip', (x0, y1 - 0.014, F + h + 0.0003), (x1, y1, F + h + 0.055), 'up_desk', w, 0.0015)
    for x in (10.45, 11.70, 12.86):
        L.boxes('son_desk_leg', [((x - 0.015, y0 + 0.05, F), (x + 0.015, y0 + 0.08, F + h - 0.0365)), ((x - 0.015, y1 - 0.08, F), (x + 0.015, y1 - 0.05, F + h - 0.0365)),
                                 ((x - 0.015, y0 + 0.08, F + h - 0.066), (x + 0.015, y1 - 0.08, F + h - 0.0365))], 'steel_black', w, 0.0015)
    # a drawer box on castors
    L.boxes('son_drawers', [((12.05, y0 + 0.07, F + 0.06), (12.45, y1 - 0.06, F + 0.60))] +
            [((12.052, y0 + 0.052, F + 0.064 + 0.178 * i), (12.448, y0 + 0.0695, F + 0.238 + 0.178 * i)) for i in range(3)], 'up_wardrobe', w, 0.002)
    for x in (12.10, 12.40):
        for y in (y0 + 0.12, y1 - 0.12):
            L.cylinder('son_castor', (x - 0.011, y, F + 0.025), (x + 0.011, y, F + 0.025), 0.025, 'plastic_black', w, 18)
            L.box('son_castor_top', (x - 0.015, y - 0.015, F + 0.048), (x + 0.015, y + 0.015, F + 0.06), 'plastic_black', w, 0.002)
    z = F + h
    U.laptop((11.02, 14.42, z), 8, w)
    L.box('son_mat', (10.72, 14.18, z + 0.0002), (11.50, 14.60, z + 0.0026), 'leather_black', w, 0.001)
    U.ball('son_mouse', (11.33, 14.36, z + 0.018), (0.030, 0.052, 0.0155), 'plastic_white', w, squash=2.6)
    U.backpack((10.62, 14.62, z), 14, w)
    lamp_desk((11.46, 14.68, z), 150, w)
    U.stack('son_books', (11.76, 14.40, z), w, 6, 12, seed=5, size=(0.20, 0.27))
    U.stack('son_books2', (12.02, 14.64, z), w, 3, -30, seed=8, size=(0.16, 0.22), kids=True)
    U.open_book('son_open', (12.16, 14.36, z), -14, w, (0.16, 0.23))
    U.pencils('son_pencils', (11.58, 14.62, z), w, 3, 10, '#2f7fb5')
    cube((12.24, 14.60, z), 25, w)
    # the black bag, its strap hanging over
    with moved((12.66, 14.62, z), -4):
        L.soft_box('son_bag', (-0.145, -0.05, 0), (0.145, 0.05, 0.27), 'leather_black', w, 0.034, 0.014, 14, seed=9)
        L.soft_box('son_bag_flap', (-0.148, -0.064, 0.10), (0.148, -0.040, 0.278), 'leather_black', w, 0.011, 0.005, 12, seed=3)
        L.box('son_bag_buckle', (-0.014, -0.072, 0.105), (0.014, -0.062, 0.135), 'steel_satin', w, 0.002)
        # its short handle fallen on the flap, its strap let down beside it and folded on the desk
        U.band('son_bag_handle', [(-0.062, 0.272), (-0.058, 0.292), (-0.035, 0.303), (0.0, 0.306), (0.035, 0.302), (0.058, 0.290), (0.062, 0.272)], 0.022, 0.004, (0, -0.030, 0), 'leather_black', w)
        U.band('son_bag_strap', [(-0.140, 0.215), (-0.158, 0.185), (-0.163, 0.10), (-0.170, 0.030), (-0.190, 0.0055), (-0.225, 0.0025), (-0.275, 0.0025), (-0.318, 0.004), (-0.330, 0.010),
                                 (-0.318, 0.0165), (-0.270, 0.012), (-0.215, 0.0105), (-0.188, 0.016)], 0.028, 0.0028, (0, -0.014, 0), 'leather_black', w)
        for x, q in ((-0.148, 0.219), (-0.062, 0.268), (0.062, 0.268)):
            L.box('son_bag_ring', (x - 0.004, -0.032 if x > -0.1 else -0.018, q - 0.006), (x + 0.004, -0.006 if x > -0.1 else 0.018, q + 0.006), 'steel_satin', w, 0.002)
    U.bottle('son_flask', (13.05, 14.58, z), w, '#c6dfe4', 0.032, 0.17, 'plain')
    U.bottle('son_flask', (13.15, 14.50, z), w, '#e8ddc2', 0.034, 0.15, 'plain')
    U.plate('son_socket', (12.94, 14.81, F + 1.02), (0, -1), w)
    for x in (10.75, 12.55):
        L.cylinder('son_grommet', (x, 14.70, z), (x, 14.70, z + 0.003), 0.032, 'plastic_black', w, 28)
    # models on the window sill (4.15), in front of the glass
    s = SON_NORTH[2] + 0.0185
    y = 14.765
    U.truck((11.92, y, s), 4, w, scale=1.45)
    U.car((12.62, y - 0.005, s), 178, w)
    U.car((12.90, y + 0.005, s), 12, w, '#c8432f', 'car2')
    U.pavilion((11.12, y, s), w)
    robot((11.50, y - 0.002, s), 8, w)
    U.ball('son_ball', (10.82, y, s + 0.031), (0.031, 0.031, 0.031), 'up_any', w, C('#17bebb'))
    blocks = [((-0.016 * k, -0.008, 0.010 * k), (0.032 - 0.016 * k, 0.008, 0.010 * k + 0.0096), 0, C(U.BRIGHTS[k * 2 % 8])) for k in range(5)]
    with moved((13.14, y - 0.01, s), 20):
        L.boxes('son_bricks', blocks, 'up_any', w, 0.0008)
    with moved((11.33, y, s), -10):
        L.boxes('son_radio', [((-0.04, -0.022, 0), (0.04, 0.022, 0.075), 0, C('#26282b')), ((-0.034, -0.0235, 0.006), (0.034, -0.0215, 0.052), 0, C('#8f8a80'))], 'up_any', w, 0.002)
        for k in range(3):
            L.cylinder('son_radio_knob', (-0.02 + 0.02 * k, -0.022, 0.063), (-0.02 + 0.02 * k, -0.027, 0.063), 0.005, 'brass', w, 16)
    L.box('son_sill', (SON_NORTH[0] + 0.002, 14.695, s - 0.0180), (SON_NORTH[1] - 0.002, 14.852, s - 0.0003), 'up_wardrobe', w, 0.002, 2)
    U.blind('son_blind', 'x', 14.784, (SON_NORTH[0] - 0.04, SON_NORTH[1] + 0.02), SON_NORTH[3] + 0.06, 0.10, w)
    L.box('son_blind2', (9.952, 14.864, SON_NORTH[2] + 0.112), (10.521, 14.866, SON_NORTH[3] - 0.112), 'up_blind', w, 0)

    # East side: open shelves by the window, then white doors (film 5:45).
    wx = 13.345
    by0, by1 = 14.205, 14.803
    t = 0.020
    hs = [0.05, 0.44, 0.78, 1.10, 1.43, 1.78, 2.12]
    items = [((wx, by0, F), (13.795, by0 + t, F + 2.42)), ((wx, by1 - t, F), (13.795, by1, F + 2.42)), ((13.785, by0 + t, F), (13.796, by1 - t, F + 2.42)),
             ((wx, by0, F + 2.42), (13.795, by1, TOP - 0.012))]
    items += [((wx + 0.004, by0 + t, F + q), (13.785, by1 - t, F + q + t)) for q in hs + [2.40]]
    L.boxes('son_shelves', items, 'up_wardrobe', w, 0.0012)
    U.wardrobe('son_wardrobe', 'y', wx, -1, (13.085, by0 - 0.002), (F, TOP), w, 2, 0.45, F + 2.42)
    sx, face, along, inner = wx + 0.03, (-1, 0), (0, -1), by1 - by0 - 2 * t - 0.01
    S = lambda j, off: (sx, by1 - t - 0.005 - off, F + hs[j] + t + 0.0003)
    U.books('son_shelf_books', S(3, 0), along, face, inner * 0.62, w, seed=61)
    U.books('son_shelf_books', S(2, 0), along, face, inner * 0.95, w, heights=(0.21, 0.28), seed=62)
    U.books('son_shelf_books', S(1, 0), along, face, inner * 0.8, w, heights=(0.2, 0.29), kids=True, seed=63)
    U.books('son_shelf_books', S(4, 0.18), along, face, inner * 0.6, w, heights=(0.17, 0.22), kids=True, seed=64)
    U.truck((13.54, 14.50, F + hs[5] + t), 100, w, 'truck2', '#4d9a3f', '#d9b02c', 0.95)
    U.globe('son_globe', (13.45, 14.68, F + hs[4] + t), w, 0.085, 200)
    L.place('wicker_basket_01', (13.57, 14.50, F + hs[0] + t), w, 92, 1.1)
    with moved((13.56, 14.50, F + hs[6] + t), 88):
        L.boxes('son_boxes', [((-0.2, -0.13, 0), (0.02, 0.13, 0.16), 0, C('#d9cdb8')), ((0.04, -0.12, 0), (0.2, 0.12, 0.13), 0, C('#4a5664'))], 'up_matt', w, 0.003)

    # The bed, along the west wall: low oak, a navy and white cover.
    bed('son_bed', (9.825, 13.33), 180, (1.02, 1.98), w, quilt=SON_COVER)
    U.office_chair((11.10, 13.82, F), 166, w, 'son_chair', head=False)
    rug('son_rug', (11.45, 12.75), (13.0, 13.95), w, 'up_rug', 0.007, 5)
    U.air_unit('son_air', (11.4, 13.5, TOP), w, 0)
    lamps(w, [(10.1, 12.9), (12.6, 12.9)])
    panel_lamp('son_lamp', (11.4, 13.9, TOP), (1.2, 0.30), w, 13)
    U.plate('son_switch', (11.60, 12.30, F + 1.15), (0, 1), w, 'switch')
    frame('son_map', (9.30, 13.25, F + 1.45), (0.36, 0.48), (1, 0), 'upper_poster.png', w, margin=0.05, wood='steel_black')


def cube(at, turn, where):
    """A colour puzzle cube."""
    with moved(at, turn):
        a = 0.0185
        items = [((-1.5 * a, -1.5 * a, 0), (1.5 * a, 1.5 * a, 3 * a), 0, C('#141415'))]
        cs = [C(c) for c in ('#c8432f', '#f3c12f', '#2f7fb5', '#76b041', '#f4f4f0', '#f08a4b')]
        for i in range(3):
            for j in range(3):
                u, v = (i - 1) * a, (j + 0.5) * a
                k = (i * 5 + j * 3) % 6
                e = a * 0.42
                items += [((u - e, -1.5 * a - 0.0006, v - e), (u + e, -1.5 * a + 0.001, v + e), 0, cs[k]), ((1.5 * a - 0.001, u - e, v - e), (1.5 * a + 0.0006, u + e, v + e), 0, cs[(k + 2) % 6]),
                          ((-1.5 * a - 0.0006, u - e, v - e), (-1.5 * a + 0.001, u + e, v + e), 0, cs[(k + 4) % 6]), ((u - e, (j - 1) * a - e, 3 * a - 0.001), (u + e, (j - 1) * a + e, 3 * a + 0.0006), 0, cs[(k + 1) % 6])]
        L.boxes('cube', items, 'up_any', where, 0.0006)


def robot(at, turn, where):
    """A little brick robot."""
    c, g = C('#c8432f'), C('#b9b8b4')
    with moved(at, turn):
        L.boxes('robot', [((-0.022, -0.013, 0), (-0.004, 0.015, 0.032), 0, g), ((0.004, -0.013, 0), (0.022, 0.015, 0.032), 0, g), ((-0.026, -0.014, 0.032), (0.026, 0.014, 0.075), 0, c),
                          ((-0.038, -0.009, 0.036), (-0.027, 0.009, 0.073), 0, g), ((0.027, -0.009, 0.036), (0.038, 0.009, 0.073), 0, g), ((-0.018, -0.013, 0.079), (0.018, 0.013, 0.106), 0, c),
                          ((-0.014, -0.0145, 0.088), (0.014, -0.012, 0.099), 0, C('#1c1d1f')), ((-0.004, -0.004, 0.075), (0.004, 0.004, 0.079), 0, g)], 'up_any', where, 0.0012)
        L.cylinder('robot_aerial', (0.010, 0, 0.106), (0.013, 0, 0.130), 0.0015, 'steel_satin', where, 8)


def lamp_desk(at, turn, where, mat='plastic_white'):
    """A plain jointed lamp: round foot, two rods, a small bell. Not lit by day."""
    with moved(at, turn):
        U.lathe('lamp_foot', [(0, 0), (0.078, 0), (0.080, 0.004), (0.078, 0.013), (0.012, 0.018), (0, 0.018)], (0, 0, 0), mat, where, 36)
        a, b, c = Vector((0, 0, 0.015)), Vector((-0.10, 0, 0.30)), Vector((0.13, 0, 0.47))
        L.tube('lamp_rod', [a, a + Vector((0, 0, 0.03)), b], 0.0052, mat, where, sides=3)
        L.tube('lamp_rod', [b, c], 0.0052, mat, where, sides=3)
        for p in (b, c):
            L.cylinder('lamp_joint', p - Vector((0, 0.014, 0)), p + Vector((0, 0.014, 0)), 0.0105, mat, where, 20)
        U.lathe('lamp_bell', [(0.0, -0.035), (0.020, -0.035), (0.024, -0.010), (0.040, 0.030), (0.062, 0.070), (0.060, 0.070), (0.036, 0.028), (0, 0.020)],
                c + Vector((0.012, 0, -0.012)), mat, where, 36, axis=(0.45, 0, -0.9))


def bed(name, at, turn, size, where, quilt, pillows=1, pillow_mat='up_white', wood='up_oak', frame=True, throw=None, base=None, more=()):
    """A low timber bed: side boards, slats, mattress, pillows and a cover that was really dropped on it.
    at: the middle of the bed on the floor; its head is at +y before turning. The cover is simulated
    round the origin, so that its stored shape does not depend on the plan; a wall stands at +x."""
    w, l = size
    x, y, t, h = w / 2, l / 2, 0.026, 0.30
    m = Matrix.Translation((*at, F)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    g = 0.030
    lo, hi = (-x + g, -y + g, 0.20), (x - g, y - g, 0.44)
    with moved((*at, F), turn):
        if frame:
            U.timber(name + '_frame', [((-x, -y, 0.10), (-x + t, y, h)), ((x - t, -y, 0.10), (x, y, h)), ((-x + t, -y, 0.10), (x - t, -y + t, h)), ((-x + t, y - t, 0.10), (x - t, y, h)),
                                      ((-x + t, -y + t, 0.17), (x - t, y - t, 0.195))], wood, where, 0.004, 2)
            U.board(name + '_head', (-x, y - t, h + 0.0003), (x, y, 0.80), wood, where, 0.005, 2)
            U.timber(name + '_feet', [((i * (x - 0.08) - 0.03, j * (y - 0.1) - 0.03, 0.0), (i * (x - 0.08) + 0.03, j * (y - 0.1) + 0.03, 0.10)) for i in (-1, 1) for j in (-1, 1)], wood, where, 0.003)
        L.soft_box(name + '_mattress', lo, hi, 'up_white', where, 0.05, 0.006, 8, seed=3)
    solids = [K.block(lo, (hi[0], hi[1], hi[2] + 0.004), 0.05, 4), K.block(*(base or ((-x, -y, 0.05), (x, y, h))), 0.006, 1), K.block((-3, -3, -0.1), (3, 3, 0.002), 0.004, 1),
              K.block((-x - 0.3, y - t, 0.0), (x + 0.3, y + 0.3, 1.1), 0.005, 1)]
    if frame:
        solids.append(K.block((x + 0.012, -y - 0.3, 0.0), (x + 0.3, y + 0.3, 1.1), 0.005, 1))
    solids += [K.block(*b, 0.005, 1) for b in more]
    q = dict(quilt)
    laid = lambda q, on, what: (K.duvet if q.pop('soft', False) else K.cover)(name + what, q.pop('size'), q.pop('place'), on, q.pop('mats'), where, matrix=m, **q)
    o = laid(q, solids, '_cover')
    if throw:
        back = m.inverted()
        me = o.data
        me.calc_loop_triangles()
        under = [tuple(back @ v.co) for v in me.vertices], [list(f.vertices) for f in me.loop_triangles]
        q = dict(throw)
        laid(q, [under, *solids[2:]], '_throw')
    if pillows:
        shape = K.pillow('pillow_a', (0.68, 0.46))
        K.put_pillow(name + '_pillow', shape, m @ Matrix.Translation((0.02, y - 0.29, hi[2] + 0.002)) @ Matrix.Rotation(math.radians(4), 4, 'Z') @ Matrix.Rotation(math.radians(6), 4, 'X'),
                     pillow_mat, where)
    return o


# ---------------------------------------------------------------- the daughter's room
def daughter():
    w = 'L2/Daughter'
    # Three flush white doors at the end of the tunnel's axis (film 5:35), a top row above them.
    wx = 17.43
    U.wardrobe('daughter_wardrobe', 'y', wx, -1, (11.172, 12.672), (F, TOP), w, 3, 0.615, F + 2.42)
    # The bed in the corner behind an open shelf system on round steel posts (film 6:30).
    bed('daughter_bed', (17.525, 13.795), 0, (1.02, 1.99), w, pillow_mat='up_rose', wood='up_shelf', more=[((-0.9, -1.1, 0.0), (-0.548, 1.1, 1.02))], quilt=dict(
        # a thin quilted pad over the mattress, hanging down the open side
        soft=True, size=(1.30, 1.92), place=(-0.10, -0.05, 0.48), slack=0.98, rumple=0.010, crumple=0.008, seed=5, mats=('up_quilt_pad', 'up_white'), step=0.034, fine=2,
        thick=0.006, quilted=(0.007, 0.56), under=0.08, bend=0.15, tension=14, shear=4, mass=0.35, friction=40, frames=50),
        # and the quilt of the film, folded once and left on the bed, its white lining showing at the edge
        throw=dict(soft=True, size=(1.12, 2.56), place=(0.0, -0.24, 0.60), slack=0.95, rumple=0.030, crumple=0.028, seed=12, mats=('up_white', 'up_quilt'), step=0.030, fine=3, fold=1.33,
                   corner=0.09, thick=0.019, quilted=(0.020, 0.80), gap=0.012, lift=0.036, over=0.30, under=0.16, bend=0.16, tension=12, shear=2.5, mass=0.35, friction=45, frames=70))
    U.bun((17.74, 14.46, F + 0.56), 24, w)
    shelf_posts('daughter_shelves', (16.66, 12.98), (16.95, 14.79), w)
    z = F + 0.9915
    U.straw_hat((16.80, 13.50, z), 30, w, r=0.185)
    paintbrush = [(16.79, 13.96, z + 0.006), (16.72, 14.06, z + 0.006)]
    L.tube('daughter_pen', paintbrush, 0.006, 'plastic_black', w)
    U.books('daughter_books', (16.69, 14.605, z + 0.0003), (0, -1), (-1, 0), 0.36, w, kids=True, seed=71)
    U.card('daughter_card', (16.84, 14.13, z + 0.075), (0.10, 0.145), (-1, 0, 0.14), 'upper_cards.png', w, U.grid_cell(6), 0.002)
    z = F + 1.6915
    for k, c in enumerate(('#e9dcc9', '#d3b6ad', '#f2efe9', '#a9b4a8')):  # folded clothes
        L.soft_box('daughter_folded', (16.69, 13.21, z + 0.032 * k), (16.93, 13.50, z + 0.032 * (k + 1) + 0.004), 'up_white', w, 0.015, 0.004, 10, seed=k)
        U.paint(bpy_last(w), C(c))
    L.place('wicker_basket_01', (16.798, 14.27, z), w, 90, 0.9)
    U.jar('daughter_jar', (16.83, 13.72, z), w, '#d9b7af', 0.060, 0.10, lid=True)
    U.jar('daughter_jar2', (16.80, 13.86, z), w, '#efe9dc', 0.042, 0.075, lid=True)
    z = F + 0.3865
    L.place('wicker_basket_01', (16.798, 14.18, z), w, 90, 0.9)
    U.books('daughter_books', (16.69, 14.605, z + 0.0003), (0, -1), (-1, 0), 0.20, w, heights=(0.2, 0.26), kids=True, seed=72)
    # a small desk under the north window, a stool, pictures
    dx0, dx1 = 14.30, 15.55
    U.board('daughter_desk', (dx0, 14.24, F + 0.70), (dx1, 14.80, F + 0.73), 'up_shelf', w, 0.003, 2)
    for x in (dx0 + 0.03, dx1 - 0.03):
        for y in (14.28, 14.76):
            L.cylinder('daughter_desk_leg', (x, y, F), (x, y, F + 0.70), 0.015, 'up_post', w, 24)
    U.stack('daughter_desk_books', (15.35, 14.62, F + 0.73), w, 4, 5, seed=9, kids=True)
    U.pencils('daughter_pencils', (15.15, 14.68, F + 0.73), w, 8, 12, '#d3b6ad')
    U.wood_chair((14.95, 14.02, F), 8, w, 'daughter_chair')
    U.blind('daughter_blind', 'x', 14.784, (DAUGHTER_NORTH[0] - 0.05, DAUGHTER_NORTH[1] + 0.05), DAUGHTER_NORTH[3] + 0.075, 0.52, w)
    # The court window: a linen curtain drawn to one side, the sun in it.
    rail = DAUGHTER_COURT[3] + 0.13
    L.box('daughter_rail', (16.05, 11.215, rail), (17.28, 11.245, rail + 0.022), 'up_wardrobe', w, 0.003)
    for x in (16.12, 17.2):
        L.box('daughter_rail_clip', (x - 0.012, 11.172, rail + 0.004), (x + 0.012, 11.216, rail + 0.018), 'up_wardrobe', w, 0.002)
    L.curtain('daughter_curtain', 'x', 11.232, (16.50, 17.24), (F + 0.015, rail), 'up_sheer', w, 10, 0.046, 3)
    rug('daughter_rug', (14.75, 12.45), (16.45, 13.75), w, 'up_white', 0.011, 7)
    stool((15.15, 13.05, F), w)
    frame('daughter_picture', (13.92, 13.35, F + 1.42), (0.30, 0.40), (1, 0), 'upper_covers.png', w, U.grid_cell(0), 0.045)
    frame('daughter_picture2', (13.92, 13.86, F + 1.50), (0.21, 0.28), (1, 0), 'upper_covers.png', w, U.grid_cell(3), 0.045)
    frame('daughter_picture3', (18.05, 13.75, F + 1.35), (0.42, 0.29), (-1, 0), 'upper_child.png', w, margin=0.04)
    U.air_unit('daughter_air', (16.1, 13.0, TOP), w, 90)
    lamps(w, [(14.7, 11.7), (16.4, 11.7), (14.7, 14.2)])
    panel_lamp('daughter_lamp', (15.0, 13.1, TOP), (0.30, 1.2), w, 12)
    U.plate('daughter_switch', (13.92, 12.40, F + 1.15), (1, 0), w, 'switch')
    U.plate('daughter_socket', (18.05, 14.4, F + 0.95), (-1, 0), w)


def bpy_last(where):
    """The newest object of a collection."""
    return L.coll(where).objects[-1]


def stool(at, where):
    """A low round stool in pale oak."""
    with moved(at):
        U.lathe('stool', [(0, 0.395), (0.15, 0.395), (0.162, 0.400), (0.165, 0.410), (0.160, 0.422), (0.10, 0.4245), (0, 0.423)], (0, 0, 0), 'up_oak', where, 48)
        U.along_board(bpy_last(where))
        for k in range(3):
            a = 2.0944 * k + 0.4
            p, q = Vector((0.105 * math.cos(a), 0.105 * math.sin(a), 0.398)), Vector((0.155 * math.cos(a), 0.155 * math.sin(a), 0.0))
            U.lathe('stool_leg', [(0, 0), (0.0165, 0), (0.011, (p - q).length), (0, (p - q).length)], p, 'up_oak', where, 18, axis=q - p)


def shelf_posts(name, lo, hi, where):
    """Four boards with a raised back edge, threaded on round steel posts from floor to ceiling."""
    (x0, y0), (x1, y1) = lo, hi
    t = 0.026
    xm = (x0 + x1) / 2
    for y in (y0 + 0.20, (y0 + y1) / 2 + 0.02, y1 - 0.16):
        L.cylinder(name + '_post', (xm - 0.05, y, F), (xm - 0.05, y, TOP), 0.0165, 'up_post', where, 32)
        for z, s in ((F, 1), (TOP, -1)):
            L.cylinder(name + '_foot', (xm - 0.05, y, z), (xm - 0.05, y, z + s * 0.008), 0.030, 'up_post', where, 32)
        for h in (0.36, 0.965, 1.665, 2.28):
            L.cylinder(name + '_collar', (xm - 0.05, y, F + h - 0.012), (xm - 0.05, y, F + h - 0.0005), 0.0215, 'up_post', where, 28)
    for i, h in enumerate((0.36, 0.965, 1.665, 2.28)):
        k = (1.0, 1.05, 0.95, 1.0)[i]
        U.timber(name + '_board%d' % i, [((x0, y0 + 0.015 * i, F + h), (x1, y1 - 0.002, F + h + t), 0, (k, k, k)),
                                        ((x1 - 0.016, y0 + 0.015 * i, F + h + t + 0.0003), (x1, y1 - 0.002, F + h + t + 0.060), 0, (k * 0.96, k * 0.96, k * 0.96))], 'up_shelf', where, 0.002)


# ---------------------------------------------------------------- the wife's study
def wife():
    """The raised box, 1.8 m high: a grey desk across its end, black steel shelves on rails (film 3:30)."""
    w = 'L2/Wife'
    G, H = WIFE_FLOOR, WIFE_CEILING
    x0, x1, y0, y1 = 6.662, 8.028, 8.222, 10.798
    # floor beside the steps
    L.planks('wife_floor_w', (x0, 9.735), (7.36, y1), G, 'oak_floor', w, seed=21)
    L.planks('wife_floor_s', (x0, y0), (7.36, 8.785), G, 'oak_floor', w, seed=22)
    # the cheeks of the steps: without them one looks between steps and floor down the stair well
    L.boxes('wife_steps_side', [((x0, 9.7205, L2 - 0.0095), (7.369, 9.738, 3.5995)), ((x0, 8.772, L2 - 0.0095), (7.369, 8.7895, 3.5995))], 'plaster_cream', w, 0)
    # desk
    h = 0.715
    L.box('wife_desk', (x0 + 0.003, 10.155, G + h - 0.030), (x1 - 0.003, y1 - 0.002, G + h), 'up_top_grey', w, 0.002)
    U.board('wife_desk_edge', (x0 + 0.003, 10.1515, G + h - 0.029), (x1 - 0.003, 10.1548, G + h - 0.001), 'up_oak', w, 0.0006)
    for x in (x0 + 0.02, x1 - 0.045):
        U.board('wife_desk_side', (x, 10.20, G + 0.0005), (x + 0.025, y1 - 0.02, G + h - 0.0305), 'up_oak', w, 0.002)
    L.boxes('wife_drawers', [((6.71, 10.20, G + 0.09), (7.09, 10.76, G + 0.62))] +
            [((6.712, 10.182, G + 0.094 + 0.176 * i), (7.088, 10.1995, G + 0.264 + 0.176 * i)) for i in range(3)], 'up_wardrobe', w, 0.002)
    L.box('wife_drawers_foot', (6.74, 10.24, G + 0.0005), (7.06, 10.74, G + 0.09), 'steel_black', w, 0.002)
    # shelves: three steel boards with a raised back, on rails fixed to the wall
    for x in (6.84, 7.35, 7.86):
        L.boxes('wife_rail', [((x - 0.011, y1 - 0.012, G + 0.80), (x + 0.011, y1 - 0.001, H - 0.004))], 'steel_satin', w, 0.0012)
    sh = (0.865, 1.135, 1.475)
    for q, d in zip(sh, (0.17, 0.215, 0.215)):
        L.boxes('wife_shelf', [((x0 + 0.004, y1 - 0.014 - d, G + q), (x1 - 0.004, y1 - 0.013, G + q + 0.004)), ((x0 + 0.004, y1 - 0.0165, G + q + 0.004), (x1 - 0.004, y1 - 0.0135, G + q + 0.085)),
                               ((x0 + 0.004, y1 - 0.014 - d, G + q - 0.016), (x1 - 0.004, y1 - 0.012 - d, G + q))], 'steel_black', w, 0.0006)
    S = lambda i, off: (x0 + off, y1 - 0.175, G + sh[i] + 0.0045)
    U.books('wife_books', S(1, 0.205), (1, 0), (0, -1), 0.16, w, heights=(0.225, 0.226), depths=(0.14, 0.145), seed=2, lean=False)
    U.books('wife_books', S(1, 0.37), (1, 0), (0, -1), 0.30, w, heights=(0.19, 0.245), seed=83)
    U.books('wife_books', S(1, 0.705), (1, 0), (0, -1), 0.36, w, heights=(0.19, 0.23), seed=84)

    def face(i, off, s, cell, art='upper_covers.png'):
        U.card('wife_face', (x0 + off, y1 - 0.075, G + sh[i] + 0.002 + s[1] / 2), s, (0, -1, 0.20), art, w, U.grid_cell(cell), 0.004)

    face(1, 0.105, (0.18, 0.235), 13)
    face(1, 1.17, (0.155, 0.21), 10)
    face(1, 1.29, (0.10, 0.14), 3, 'upper_cards.png')
    face(2, 0.40, (0.135, 0.175), 12)
    face(2, 0.545, (0.125, 0.170), 7, 'upper_cards.png')
    for x, c, b in ((0.04, '#c8573a', 0.115), (0.175, '#a9c8d6', 0.135)):  # boxes of letters
        U.paint(L.box('wife_box', (x0 + x, y1 - 0.18, G + sh[2] + 0.0045), (x0 + x + 0.125, y1 - 0.03, G + sh[2] + b), 'up_matt', w, 0.003), C(c))
    U.books('wife_books', S(2, 0.75), (1, 0), (0, -1), 0.22, w, heights=(0.14, 0.178), depths=(0.11, 0.13), seed=85)
    L.place('ceramic_vase_03', (x0 + 1.18, y1 - 0.11, G + sh[2] + 0.004), w, 30, 0.40)
    # the low shelf: a standing calendar, pens, cards
    zc = G + sh[0] + 0.0045
    U.card('wife_calendar', (x0 + 0.24, y1 - 0.11, zc + 0.095), (0.16, 0.19), (0, -1, 0.28), 'upper_cards.png', w, U.grid_cell(4), 0.002)
    L.box('wife_calendar_foot', (x0 + 0.16, y1 - 0.15, zc), (x0 + 0.32, y1 - 0.06, zc + 0.003), 'up_canvas', w, 0.001)
    for i, cell in ((0.42, 1), (0.52, 11), (1.06, 5)):
        U.card('wife_card', (x0 + i, y1 - 0.06, zc + 0.062), (0.092, 0.122), (0, -1, 0.14), 'upper_cards.png', w, U.grid_cell(cell), 0.0008)
    U.mug('wife_mug', (x0 + 0.64, y1 - 0.10, zc), w, '#f2efe8', 0.036, 0.08, 220)
    U.pencils('wife_pens', (x0 + 0.75, y1 - 0.10, zc), w, 12, 10, '#26282b', 0.033, 0.09)
    U.lathe('wife_tape', [(0.018, 0), (0.030, 0), (0.030, 0.022), (0.018, 0.022), (0.018, 0)], (x0 + 0.86, y1 - 0.11, zc), 'up_any', w, 28, C('#d9b98a'))
    U.board('wife_clock', (x0 + 0.92, y1 - 0.13, zc), (x0 + 0.99, y1 - 0.07, zc + 0.065), 'up_oak', w, 0.006, 3)
    # on the desk
    z = G + h
    U.stack('wife_stack', (7.82, 10.63, z), w, 5, 4, seed=14, size=(0.19, 0.26))
    U.open_book('wife_open', (7.20, 10.36, z), -7, w, (0.165, 0.235))
    # the pale blue disc of 3:30, on a small stand
    with moved((6.84, 10.50, z), 28):
        U.board('wife_disc_foot', (-0.045, -0.028, 0), (0.045, 0.028, 0.016), 'up_oak', w, 0.003, 2)
        U.lathe('wife_disc', [(0, 0.009), (0.112, 0.009), (0.119, 0.006), (0.121, 0.0), (0.119, -0.006), (0.112, -0.009), (0, -0.009)], (0, 0.006, 0.133), 'up_any', w, 72, C('#a9cdd6'), axis=(0, -1, 0.16))
    L.tube('wife_cable', [(7.43, 10.45, z + 0.003), (7.50, 10.55, z + 0.003), (7.60, 10.50, z + 0.003), (7.56, 10.38, z + 0.003), (7.47, 10.40, z + 0.003), (7.46, 10.56, z + 0.003), (7.52, 10.74, z + 0.003)],
           0.0022, 'plastic_white', w, fillet=0.06)
    with moved((7.58, 10.30, z), 24):
        L.box('wife_eraser', (-0.03, -0.012, 0.0), (0.03, 0.012, 0.012), 'plastic_white', w, 0.003, 2)
    L.cylinder('wife_pen', (7.39, 10.27, z + 0.0045), (7.43, 10.40, z + 0.0045), 0.0045, 'steel_navy', w, 14)
    L.box('wife_notes', (7.655, 10.26, z), (7.80, 10.465, z + 0.006), 'paper', w, 0.001)
    U.office_chair((7.62, 10.25, G), 215, w, 'wife_chair')
    # cards pinned to the wall beside the desk
    for dy, dz, cell, a in ((0.16, 1.06, 2, 1.5), (0.30, 1.10, 9, -2), (0.44, 1.05, 14, 1), (0.20, 1.27, 7, -1), (0.36, 1.29, 12, 2)):
        r = math.radians(a)
        U.card('wife_pin', (x0 + 0.0005, 9.80 + dy, G + dz), (0.10, 0.145), (1, 0, 0), 'upper_cards.png', w, U.grid_cell(cell), 0.0006, up=(0, math.sin(r), math.cos(r)))
        U.ball('wife_tack', (x0 + 0.003, 9.80 + dy, G + dz + 0.064), (0.003, 0.0045, 0.0045), 'brass', w, sub=2)
    # a low oak shelf under the window
    sx0, sx1, sy0, sy1 = 7.765, 8.026, 8.26, 9.98
    mid = (sy0 + sy1) / 2
    U.timber('wife_low', [((sx0, sy0, G + 0.46), (sx1, sy1, G + 0.485)), ((sx0, sy0, G + 0.0005), (sx1, sy0 + 0.02, G + 0.46)), ((sx0, sy1 - 0.02, G + 0.0005), (sx1, sy1, G + 0.46)),
                         ((sx0, mid - 0.01, G + 0.03), (sx1, mid + 0.01, G + 0.46)), ((sx0, sy0 + 0.02, G + 0.03), (sx1, sy1 - 0.02, G + 0.05)),
                         ((sx1 - 0.008, sy0 + 0.02, G + 0.05), (sx1, sy1 - 0.02, G + 0.46))], 'up_oak', w, 0.0015)
    U.books('wife_low_books', (sx0 + 0.035, sy1 - 0.03, G + 0.0505), (0, -1), (-1, 0), 0.55, w, heights=(0.22, 0.31), depths=(0.17, 0.2), seed=91)
    U.books('wife_low_books', (sx0 + 0.035, mid - 0.02, G + 0.0505), (0, -1), (-1, 0), 0.68, w, heights=(0.22, 0.33), depths=(0.17, 0.2), seed=92)
    U.jar('wife_jar', (7.90, 9.78, G + 0.485), w, '#7f8f8c', 0.070, 0.20)
    U.stack('wife_low_stack', (7.90, 8.52, G + 0.485), w, 3, 86, seed=15)
    U.blind('wife_blind', 'y', 8.004, (WIFE_COURT[0] - 0.05, WIFE_COURT[1] + 0.05), WIFE_COURT[3] + 0.070, 0.30, w, pleats=0.022)
    U.air_unit('wife_air', (7.36, 9.00, H), w, 90, (0.86, 0.32))
    panel_lamp('wife_lamp', (7.40, 9.95, H), (0.90, 0.16), w, 4.5)


# ---------------------------------------------------------------- vanity passage
def vanity():
    """One long double basin in taupe solid surface on walnut fronts (film 9:10, 9:31)."""
    w = 'L2/Vanity'
    x0, x1, yf, yb, h = 10.384, 13.02, 4.415, 4.966, F + 0.86
    counter(w, x0, x1, yf, yb, h, [(10.60, 11.56), (11.94, 12.84)])
    L.box('vanity_splash', (x0, yb - 0.010, h - 0.001), (x1, yb + 0.003, F + 1.235), 'up_taupe', w, 0.001)
    # fronts: upright walnut boards in four doors, a shadow gap above them, the floor running under
    z0, z1 = F + 0.235, h - 0.063
    U.timber('vanity_case', [((x0 + 0.002, yf + 0.040, z0 + 0.004), (x1 - 0.002, yb, h - 0.160)), ((x0 + 0.002, yf + 0.040, h - 0.1595), (x1 - 0.002, yf + 0.070, h - 0.046))], 'walnut_dark', w, 0.001)
    rnd = random.Random(5)
    items, doors = [], 4
    span = (x1 - x0) / doors
    for i in range(doors):
        a, n = x0 + i * span + 0.0015, 9
        b = (span - 0.003) / n
        for k in range(n):
            c = 1 + rnd.gauss(0, 0.10)
            items.append(((a + k * b + 0.0006, yf + 0.016, z0), (a + (k + 1) * b - 0.0006, yf + 0.038, z1), 0,
                          (c, c * (1 + rnd.gauss(0, 0.015)), c * (1 + rnd.gauss(0, 0.03)))))
    veneer('vanity_fronts', items, 'up_slat', w, seed=3)
    for i in (1, 3):
        x = x0 + i * span
        L.boxes('vanity_pull', [((x - 0.052, yf + 0.006, z1 - 0.002), (x - 0.004, yf + 0.030, z1 + 0.006)),
                                ((x + 0.004, yf + 0.006, z1 - 0.002), (x + 0.052, yf + 0.030, z1 + 0.006))], 'steel_black', w, 0.0015)
    # mirror cabinets, light under and over them
    m0, m1, my = F + 1.235, F + 2.02, 4.825
    L.box('vanity_cabinet', (x0, my + 0.021, m0 + 0.012), (x1, yb + 0.003, m1), 'up_wardrobe', w, 0.001)
    n = 5
    b = (x1 - x0) / n
    L.boxes('vanity_mirrors', [((x0 + i * b + 0.0012, my, m0), (x0 + (i + 1) * b - 0.0012, my + 0.018, m1 + 0.004)) for i in range(n)], 'up_mirror', w, 0.0008)
    L.box('vanity_led', (x0 + 0.02, 4.928, m0 + 0.006), (x1 - 0.02, 4.940, m0 + 0.0122), 'up_led', w, 0)
    L.area_light('vanity_led_light', ((x0 + x1) / 2, 4.934, m0 + 0.003), (x1 - x0 - 0.06, 0.012), 0.9, LAMP, color=WARMER, toward=(0, -0.25, -1))
    L.box('vanity_led_up', (x0 + 0.02, 4.90, m1), (x1 - 0.02, 4.915, m1 + 0.008), 'up_led', w, 0)
    L.area_light('vanity_up_light', ((x0 + x1) / 2, 4.907, m1 + 0.014), (x1 - x0 - 0.06, 0.012), 1.0, LAMP, color=WARMER, toward=(0, -0.15, 1))
    for x in (11.08, 12.39):
        tap((x, yb - 0.010, h + 0.175), 0, w)
    # the things that live here
    z = h + 0.0003
    U.tube_tall('vanity_paste', (11.70, 4.865, z), w, '#e8e2d2', h=0.16, turn=20)
    for k, (x, c, a) in enumerate(((11.63, '#2f7fb5', 100), (11.785, '#d9c08a', 60), (11.835, '#f2efe8', 120))):
        U.brush('vanity_brush', (x, 4.90 - 0.025 * (k % 2), z), w, c, a, 5 + k)
    U.bottle('vanity_drops', (11.755, 4.80, z), w, '#f7f5f0', 0.014, 0.085, 'plain')
    U.tube_tall('vanity_paste', (11.815, 4.795, z), w, '#e06a4a', '#57b0c4', 0.17, -15)
    U.bottle('vanity_wash', (11.875, 4.845, z), w, '#7fae6b', 0.023, 0.15, 'label')
    U.bottle('vanity_lotion', (11.915, 4.90, z), w, '#f4f1ea', 0.026, 0.20)
    U.lathe('vanity_jar', [(0, 0), (0.052, 0), (0.056, 0.004), (0.056, 0.034), (0.052, 0.040), (0, 0.042)], (11.80, 4.655, z), 'ceramic_white', w, 44)
    U.lathe('vanity_dish', [(0, 0), (0.036, 0), (0.052, 0.016), (0.0495, 0.016), (0.035, 0.005), (0, 0.004)], (11.38, 4.895, z), 'ceramic_white', w, 36, C('#6b675f'))
    U.ball('vanity_soap', (11.38, 4.895, z + 0.018), (0.036, 0.024, 0.012), 'up_soap', w, squash=2.8)
    U.lathe('vanity_glass', [(0, 0), (0.030, 0), (0.034, 0.10), (0.0325, 0.10), (0.029, 0.004), (0, 0.004)], (12.66, 4.90, z), 'ceramic_white', w, 36, C('#b9c4bd'))
    with moved((10.50, 4.62, z), 84):
        U.paint(L.cylinder('vanity_comb', (-0.08, 0, 0.008), (0.06, 0, 0.008), 0.008, 'up_any', w, 16), C('#26282b'))
    # towels: a rail on the end wall, and a brown one on a peg by the tall cupboard
    rail = F + 1.46
    xr = 10.38 + 0.062
    L.tube('vanity_rail', [(10.38, 4.18, rail), (xr, 4.18, rail), (xr, 4.80, rail), (10.38, 4.80, rail)], 0.0065, 'up_bronze', w, fillet=0.012)
    towel = mats.picture('art upper_towel.png', U.ART / 'upper_towel.png', 0.95)
    o = K.hung('vanity_towel', 0.30, (0.43, 0.34), (xr, 4.37), 'y', rail, towel, w, 3, 0.009, 1.5, 0.017, 0.010)
    for d in o.data.uv_layers['uv'].data:
        d.uv = d.uv * 2.6
    U.terry(o, w, 0.0046, picture='upper_towel.png')
    U.terry(K.hung('vanity_towel2', 0.27, (0.50, 0.40), (xr, 4.655), 'y', rail, 'up_terry_white', w, 9, 0.016, 1.2, 0.016, 0.013), w, 0.0062)
    U.wardrobe('vanity_tall', 'x', 4.415, -1, (13.034, 13.676), (F, TOP), w, 1, 0.55, F + 2.42)
    py, pz = 4.60, F + 1.58
    L.cylinder('vanity_peg', (13.033, py, pz), (12.94, py, pz), 0.0085, 'up_bronze', w)
    U.lathe('vanity_peg_end', [(0, 0), (0.015, 0), (0.017, 0.003), (0.015, 0.008), (0, 0.009)], (12.94, py, pz), 'up_bronze', w, 24, axis=(-1, 0, 0))
    U.terry(K.hung('vanity_towel3', 0.10, (0.62, 0.56), (12.985, py), 'x', pz, 'up_terry', w, 14, 0.012, 1.2, 0.030, 0.010), w, 0.005)
    # the line of light along the passage, washing the wall with the doors
    L.box('passage_led', (8.62, 2.915, TOP - 0.010), (13.66, 2.932, TOP - 0.001), 'up_led', w, 0)
    L.area_light('passage_led_light', (11.14, 2.924, TOP - 0.014), (5.0, 0.014), 4.6, LAMP, color=WARMER, toward=(0, 0.10, -1))
    lamps(w, [(6.0, 3.6), (7.6, 3.6), (9.3, 3.6)])
    U.plate('vanity_switch', (13.10, 2.88, F + 1.15), (0, 1), w, 'switch')
    frame('passage_picture', (10.26, 4.46, F + 1.5), (0.45, 0.60), (-1, 0), 'upper_field_grey.png', w, margin=0.02)


def veneer(name, items, mat, where, bevel=0.0012, seed=1):
    """Boards whose grain runs upright, each from another part of the sheet."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    sets = [(L.add_box(bm, a, b, bevel), c) for a, b, _, c in items]
    bm.normal_update()
    L.box_uv(bm)
    uv = bm.loops.layers.uv['uv']
    for fs, c in sets:
        L.tint(bm, fs, c)
        d = Vector((rnd.uniform(0, 5), rnd.uniform(0, 5)))
        for f in fs:
            for l in f.loops:
                l[uv].uv += d
    return L.from_bmesh(name, bm, mat, where, uv=False)


def counter(w, x0, x1, y0, y1, h, basins, ya=0.085, yb=0.105, lip=0.045):
    """The moulded top: basins with soft edges, their floors falling to a slot along the back."""
    bm = bmesh.new()
    xs = sorted({x0, x1, *(v for b in basins for v in b)})
    ys = [y0, y0 + ya, y1 - yb, y1]
    made = {}

    def vert(p):
        k = tuple(round(c, 5) for c in p)
        if k not in made:
            made[k] = bm.verts.new(p)
        return made[k]

    face = lambda *p: bm.faces.new([vert(q) for q in p])
    hole = lambda a, b, j: j == 1 and any(abs(a - p) < 1e-6 and abs(b - q) < 1e-6 for p, q in basins)
    for a, b in zip(xs, xs[1:]):
        for j in range(3):
            if not hole(a, b, j):
                face((a, ys[j], h), (b, ys[j], h), (b, ys[j + 1], h), (a, ys[j + 1], h))
        face((a, y0, h - lip), (b, y0, h - lip), (b, y0, h), (a, y0, h))
    a, b = ys[1], ys[2]
    s0, s1 = b - 0.088, b - 0.074  # the slot
    d0, d1, d2 = h - 0.098, h - 0.122, h - 0.116
    for p, q in basins:
        face((q, a, h), (p, a, h), (p, a, d0), (q, a, d0))
        face((p, b, h), (q, b, h), (q, b, d2), (p, b, d2))
        face((p, a, d0), (q, a, d0), (q, s0, d1), (p, s0, d1))
        face((p, s1, d1), (q, s1, d1), (q, b, d2), (p, b, d2))
        for s in (s0, s1):
            face((p, s, d1), (q, s, d1), (q, s, d1 - 0.03), (p, s, d1 - 0.03))
        face((p, s0, d1 - 0.03), (q, s0, d1 - 0.03), (q, s1, d1 - 0.03), (p, s1, d1 - 0.03))
        for x in (p, q):
            face((x, a, h), (x, b, h), (x, b, d2), (x, s1, d1), (x, s1, d1 - 0.03), (x, s0, d1 - 0.03), (x, s0, d1), (x, a, d0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    top = next(f for f in bm.faces if abs(f.calc_center_median().z - h) < 1e-4)
    if top.normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    deep = lambda e: max(v.co.z for v in e.verts) < d1 + 0.001  # the slot stays sharp
    soft = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5 and not deep(e)]
    bmesh.ops.bevel(bm, geom=soft, offset=0.0055, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
    o = L.from_bmesh('vanity_top', bm, 'up_taupe', w, smooth=True)
    crease(o)
    return o


def crease(o, angle=35):
    """Smooth shading with an edge wherever the surface turns by more than `angle`."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for e in bm.edges:
        e.smooth = e.calc_face_angle(0) < math.radians(angle)
    bm.to_mesh(o.data)
    bm.free()


def tap(at, turn, w):
    """Wall tap in brushed bronze: a spout that bends down, a round lever beside it. Looks to -y before turning."""
    b = 'up_bronze'
    with moved(at, turn):
        for dx in (0, 0.105):
            U.lathe('tap_rose', [(0, 0.012), (0.027, 0.012), (0.029, 0.010), (0.029, 0)], (dx, 0, 0), b, w, 36, axis=(0, -1, 0))
        L.tube('tap_spout', [(0, -0.004, 0), (0, -0.185, 0), (0, -0.185, -0.075)], 0.0125, b, w, fillet=0.045, sides=8)
        U.lathe('tap_mouth', [(0, 0.0), (0.0095, 0.0), (0.0095, 0.002), (0.0128, 0.0025), (0.0128, 0.012)], (0, -0.185, -0.079), b, w, 28)
        U.lathe('tap_lever', [(0.016, 0.010), (0.016, 0.034), (0.021, 0.036), (0.0215, 0.062), (0.0195, 0.064), (0, 0.0642)], (0.105, 0, 0), b, w, 36, axis=(0, -1, 0))
        L.cylinder('tap_pin', (0.105, -0.050, 0.018), (0.105, -0.056, 0.058), 0.0035, b, w, 14)


# ---------------------------------------------------------------- master bedroom
def master():
    w = 'L2/Master'
    # A wide, low oak platform with the headboard along the east wall; two small tables grow out of it.
    bx, by = 17.86, 2.30
    W_, L_ = 1.88, 2.06
    U.board('master_platform_end', (bx - L_ / 2 - 0.082, by - W_ / 2 - 0.07, F + 0.115), (bx - L_ / 2 - 0.0605, by + W_ / 2 + 0.07, F + 0.20), 'up_oak', w, 0.004, 2)
    U.board('master_platform', (bx - L_ / 2 - 0.06, by - W_ / 2 - 0.07, F + 0.115), (bx + L_ / 2, by + W_ / 2 + 0.07, F + 0.20), 'up_oak', w, 0.004, 2)
    U.board('master_plinth', (bx - L_ / 2 + 0.12, by - W_ / 2 + 0.12, F + 0.0005), (bx + L_ / 2, by + W_ / 2 - 0.12, F + 0.115), 'walnut_dark', w, 0.002)
    hx = bx + L_ / 2 + 0.002
    items, n = [], 8
    for i in range(n):
        a = by - 1.52 + 3.04 * i / n
        k = 1 + 0.05 * math.sin(i * 2.3)
        items.append(((hx, a + 0.0008, F + 0.02), (hx + 0.032, a + 3.04 / n - 0.0008, F + 0.90), 0, (k, k, k * 0.98)))
    veneer('master_head', items, 'up_oak', w, 0.002, 4)
    U.board('master_head_cap', (hx - 0.004, by - 1.522, F + 0.9005), (18.948, by + 1.522, F + 0.922), 'up_oak', w, 0.002)
    for s in (-1, 1):
        y = by + s * 1.26
        U.timber('master_table', [((hx - 0.40, y - 0.23, F + 0.40), (hx - 0.0005, y + 0.23, F + 0.424)), ((hx - 0.39, y - 0.22, F + 0.27), (hx - 0.0005, y + 0.22, F + 0.3995))], 'up_oak', w, 0.002)
        U.table_lamp('master_lamp', (hx - 0.17, y + s * 0.05, F + 0.424), w, LAMP, 1.8)
    U.stack('master_books', (hx - 0.26, by + 1.14, F + 0.424), w, 2, 70, seed=21, size=(0.13, 0.19))
    U.lathe('master_glass', [(0, 0), (0.030, 0), (0.034, 0.10), (0.0325, 0.10), (0.029, 0.005), (0, 0.005)], (hx - 0.31, by - 1.14, F + 0.424), 'ceramic_white', w, 36, C('#c9cfc9'))
    bed('master_bed', (bx, by), -90, (W_, L_), w, pillows=0, frame=False, base=((-W_ / 2 - 0.07, -L_ / 2 - 0.06, 0.05), (W_ / 2 + 0.07, L_ / 2, 0.203)), quilt=dict(
        # it ends a hand above the oak platform, at both sides and the foot
        soft=True, size=(2.38, 2.25), corner=0.36, place=(0.0, -0.31, 0.53), slack=0.955, rumple=0.026, crumple=0.030, seed=29, mats=('up_grey', 'up_white'), fold=0.42, step=0.030,
        thick=0.016, lift=0.022, under=0.30, wrinkle=0.0065, gather=((0.35, 0.5, 0.5, 0.45, 0.018), (-0.55, 1.1, 0.4, 0.5, 0.018)), bend=0.09, tension=11, shear=2.0, mass=0.4, friction=40, frames=80),
        throw=dict(soft=True, size=(2.30, 0.66), place=(0.0, -0.66, 0.60), slack=0.965, rumple=0.016, crumple=0.012, seed=41, mats=('up_throw', 'up_throw'), step=0.030, corner=0.02,
                   thick=0.005, under=0.06, bend=0.08, tension=10, shear=2.0, mass=0.35, friction=60, frames=50))
    A, B = K.pillow('pillow_a', (0.68, 0.46)), K.pillow('pillow_b', (0.72, 0.48), seed=6)
    m = Matrix.Translation((bx, by, F)) @ Matrix.Rotation(math.radians(-90), 4, 'Z')
    up = lambda dx, dy, dz, lean, turn: m @ Matrix.Translation((dx, dy, dz)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(lean), 4, 'X')
    for s, shape in ((-1, A), (1, B)):
        K.put_pillow('master_pillow', shape, up(s * 0.45, L_ / 2 - 0.165, 0.640, 62, s * 2), 'up_grey', w, 0.10)
        K.put_pillow('master_pillow', shape, up(s * 0.44 + 0.02, L_ / 2 - 0.40, 0.580, 36, -s * 4), 'up_white', w, 0.16)
    # sheer linen at the court window, on a track in the ceiling
    L.box('master_track', (13.86, 4.855, TOP - 0.014), (17.60, 4.885, TOP - 0.0005), 'up_wardrobe', w, 0.001)
    L.curtain('master_sheer', 'x', 4.865, (16.12, 17.40), (F + 0.012, TOP - 0.014), 'up_sheer', w, 15, 0.060, 5)
    L.curtain('master_sheer2', 'x', 4.865, (13.92, 14.26), (F + 0.012, TOP - 0.014), 'up_sheer', w, 7, 0.040, 6)
    U.blind('master_blind', 'x', 0.276, (L2_FRONT[2][0] - 0.05, L2_FRONT[2][1] + 0.05), L2_FRONT[2][3] + 0.07, 0.55, w)
    # a chair to read in
    L.place('mid_century_lounge_chair', (14.72, 4.02, F), w, 152, 0.88)
    with moved((15.42, 4.36, F)):
        U.lathe('master_side', [(0, 0.455), (0.19, 0.455), (0.197, 0.460), (0.197, 0.470), (0.19, 0.475), (0, 0.475)], (0, 0, 0), 'up_oak', w, 48)
        U.along_board(bpy_last(w))
        U.lathe('master_side_foot', [(0, 0), (0.13, 0), (0.13, 0.008), (0.014, 0.014), (0.012, 0.455)], (0, 0, 0), 'steel_black', w, 40)
        L.place('ceramic_vase_01', (0.04, 0.05, 0.475), w, 20, 0.55)
        U.stack('master_side_books', (-0.06, -0.06, 0.475), w, 2, 25, seed=33, size=(0.14, 0.2))
    rug('master_rug', (15.45, 0.75), (18.15, 3.95), w, 'up_rug', 0.010, 3)
    frame('master_picture', (18.95, by, F + 1.62), (1.20, 0.90), (-1, 0), 'upper_field_earth.png', w, margin=0.0)
    lamps(w, [(x, y) for x in (14.6, 16.4) for y in (1.2, 3.8)])
    panel_lamp('master_panel', (15.0, 1.7, TOP), (0.30, 1.2), w, 14)
    U.plate('master_switch', (13.80, 2.72, F + 1.15), (1, 0), w, 'switch')
    U.plate('master_socket', (18.95, 0.48, F + 0.95), (-1, 0), w)


# ---------------------------------------------------------------- bathroom and shower
def wet_rooms():
    w = 'L2/Bath'
    door = F + 2.12
    z = (F + 0.010, TOP - 0.002)
    for x0, x1, gap in ((8.582, 11.038, (9.22, 10.04)), (11.162, 13.678, (11.68, 12.50))):
        floor_tiles('bath_floor', (x0, 0.252), (x1, 2.758), w)
        U.tiles('bath_s', 'x', 0.25, (x0, x1), z, 1, w, (0.60, 0.60), L2_FRONT, seed=1)
        U.tiles('bath_n', 'x', 2.76, (x0, x1), z, -1, w, (0.60, 0.60), [(*gap, F - 0.1, door)], seed=2)
        U.tiles('bath_w', 'y', x0 - 0.002, (0.262, 2.748), z, 1, w, (0.60, 0.60), seed=3)
        U.tiles('bath_e', 'y', x1 + 0.002, (0.262, 2.748), z, -1, w, (0.60, 0.60), seed=4)
        lamps(w, [(x0 + 0.6, 1.5), (x1 - 0.6, 1.5)], 3)
        panel_lamp('bath_lamp', ((x0 + x1) / 2, 1.5, TOP), (1.0, 0.30), w, 15)
    toilet((9.18, 0.262, F + 0.010), w)
    # a shelf with a bowl by the window, a round mirror, a towel
    bx, y0 = 10.48, 0.262
    L.box('bath_slab', (bx - 0.50, y0, F + 0.76), (bx + 0.50, y0 + 0.46, F + 0.82), 'solid_taupe', w, 0.003, 2)
    L.box('bath_under', (bx - 0.47, y0, F + 0.42), (bx + 0.47, y0 + 0.43, F + 0.748), 'up_slat', w, 0.002)
    U.lathe('bath_bowl', [(0, 0.012), (0.13, 0.014), (0.175, 0.05), (0.19, 0.115), (0.197, 0.115), (0.183, 0.045), (0.14, 0.0), (0, 0.0)], (bx, y0 + 0.24, F + 0.82), 'ceramic_white', w, 56)
    tap((bx, y0, F + 1.06), 180, w)
    U.lathe('bath_mirror', [(0, 0.022), (0.300, 0.022), (0.302, 0.020), (0.302, 0.002)], (bx + 0.12, y0, F + 1.62), 'up_mirror', w, 72, axis=(0, 1, 0))
    U.bottle('bath_soap', (bx + 0.36, y0 + 0.13, F + 0.8203), w, '#cfc6b4', 0.030, 0.15)
    xr = 11.026
    L.tube('bath_rail', [(xr, 1.30, F + 1.25), (xr - 0.06, 1.30, F + 1.25), (xr - 0.06, 1.90, F + 1.25), (xr, 1.90, F + 1.25)], 0.0065, 'up_bronze', w, fillet=0.012)
    U.terry(K.hung('bath_towel', 0.40, (0.55, 0.48), (xr - 0.06, 1.60), 'y', F + 1.25, 'up_terry_white', w, 4, 0.011, 2.0, 0.014, 0.011), w, 0.0055)
    # shower: the east half behind a fixed pane, a rain rose on a wall arm
    gx, ex = 12.50, 13.668
    L.box('shower_glass', (gx - 0.005, 0.264, F + 0.018), (gx + 0.005, 1.56, F + 2.10), 'glass', w, 0)
    L.boxes('shower_channel', [((gx - 0.010, 0.262, F + 0.0105), (gx + 0.010, 1.565, F + 0.022)), ((gx - 0.010, 0.262, F + 0.022), (gx + 0.010, 0.278, F + 2.10))], 'up_bronze', w, 0.001)
    L.tube('shower_stay', [(gx, 1.50, F + 2.10), (ex - 0.001, 1.50, F + 2.10)], 0.007, 'up_bronze', w)
    L.tube('shower_arm', [(ex, 0.90, F + 2.12), (ex - 0.36, 0.90, F + 2.12), (ex - 0.36, 0.90, F + 2.06)], 0.010, 'up_bronze', w, fillet=0.04)
    U.lathe('shower_rose', [(0, 0.022), (0.018, 0.020), (0.125, 0.008), (0.126, 0.0), (0, 0.0)], (ex - 0.36, 0.90, F + 2.04), 'up_bronze', w, 56)
    L.cylinder('shower_bar', (ex - 0.045, 0.62, F + 0.95), (ex - 0.045, 0.62, F + 1.70), 0.009, 'up_bronze', w)
    for q in (0.97, 1.68):
        L.cylinder('shower_bar_foot', (ex, 0.62, F + q), (ex - 0.045, 0.62, F + q), 0.008, 'up_bronze', w)
    U.lathe('shower_hand', [(0, 0), (0.045, 0.002), (0.048, 0.010), (0.016, 0.026), (0.012, 0.17), (0, 0.17)], (ex - 0.12, 0.62, F + 1.60), 'up_bronze', w, 32, axis=(0.6, 0, -0.8))
    L.tube('shower_hose', [(ex - 0.03, 0.62, F + 1.47), (ex - 0.10, 0.66, F + 1.0), (ex - 0.09, 0.74, F + 0.62), (ex - 0.05, 0.84, F + 0.80), (ex - 0.005, 0.90, F + 1.02)], 0.006, 'steel_satin', w, fillet=0.16)
    U.lathe('shower_valve', [(0.0, 0.05), (0.030, 0.05), (0.032, 0.046), (0.032, 0.012), (0.045, 0.010), (0.045, 0)], (ex, 0.90, F + 1.08), 'up_bronze', w, 40, axis=(-1, 0, 0))
    L.box('shower_drain', (12.70, 0.30, F + 0.0100), (13.50, 0.37, F + 0.0125), 'steel_satin', w, 0.0005)
    L.box('shower_shelf', (ex - 0.12, 1.15, F + 1.10), (ex - 0.0005, 1.60, F + 1.112), 'solid_taupe', w, 0.001)
    for k, (c, hh) in enumerate((('#e8e2d2', 0.19), ('#8a9a86', 0.21), ('#26282b', 0.17))):
        U.bottle('shower_bottle', (ex - 0.06, 1.23 + 0.11 * k, F + 1.1123), w, c, 0.030, hh)
    stool((11.50, 0.70, F + 0.010), w)
    for k in range(3):
        L.soft_box('bath_folded', (11.36, 0.585, F + 0.437 + 0.034 * k), (11.64, 0.815, F + 0.473 + 0.034 * k), 'up_terry_white', w, 0.016, 0.004, 10, seed=k)
    xr = 11.227
    for i in range(6):
        L.cylinder('towel_ladder', (xr, 1.35, F + 0.75 + 0.17 * i), (xr, 1.85, F + 0.75 + 0.17 * i), 0.008, 'up_bronze', w, 18)
    for y in (1.35, 1.85):
        L.cylinder('towel_ladder_side', (xr, y, F + 0.70), (xr, y, F + 1.68), 0.010, 'up_bronze', w, 20)
        for q in (0.82, 1.55):
            L.cylinder('towel_ladder_foot', (xr - 0.056, y, F + q), (xr, y, F + q), 0.007, 'up_bronze', w, 16)
    K.hung('shower_towel', 0.38, (0.50, 0.44), (xr, 1.60), 'y', F + 1.60, 'up_terry', w, 7, 0.008, 2.0, 0.014, 0.012)


def floor_tiles(name, lo, hi, where, size=0.60, thick=0.010, joint=0.0012):
    """Large floor tiles on a bed of grout that covers the boards below."""
    rnd = random.Random(11)
    items = [((lo[0], lo[1], F - 0.002), (hi[0], hi[1], F + thick - 0.0015), 1, (1, 1, 1))]
    for i in range(math.ceil((hi[0] - lo[0]) / size - 0.01)):
        for j in range(math.ceil((hi[1] - lo[1]) / size - 0.01)):
            x, y = lo[0] + i * size, lo[1] + j * size
            k = 1 + rnd.gauss(0, 0.03)
            items.append(((x + joint, y + joint, F), (min(x + size, hi[0]) - joint, min(y + size, hi[1]) - joint, F + thick), 0, (k, k, k)))
    return L.boxes(name, items, ['up_tile_floor', 'up_grout'], where, 0.0008)


def toilet(at, w):
    """Hung on the wall: a bowl drawn from D-shaped sections, its lid down, the flush plate above."""
    x, y, z = at

    def ring(hw, l, n=40):
        """Plan of a D: square at the wall, round in front."""
        return [(hw, 0.0)] + [(hw * math.cos(math.pi * i / n), l - hw * 1.15 + hw * 1.15 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-hw, 0.0)]

    bm = bmesh.new()
    rows = []
    for q, hw, l in ((0.055, 0.085, 0.25), (0.060, 0.105, 0.30), (0.12, 0.130, 0.40), (0.20, 0.150, 0.465), (0.29, 0.168, 0.510), (0.365, 0.178, 0.530), (0.385, 0.178, 0.530), (0.388, 0.174, 0.526)):
        rows.append([bm.verts.new((x + u, y + v, z + q)) for u, v in ring(hw, l)])
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.faces.new(rows[0][::-1]), bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crease(L.from_bmesh('toilet', bm, 'ceramic_white', w, smooth=True), 40)
    for z0, z1, hw, l, name in ((0.391, 0.404, 0.180, 0.532, 'toilet_seat'), (0.406, 0.424, 0.181, 0.534, 'toilet_lid')):
        L.prism(name, [(x + u, y + 0.05 + v * (l - 0.05) / l) for u, v in ring(hw, l)], z + z0, z + z1, 'ceramic_white', w, 0.004)
    L.box('toilet_plate', (x - 0.123, y, z + 0.93), (x + 0.123, y + 0.009, z + 1.095), 'up_bronze', w, 0.003, 2)
    for s in (-1, 1):
        L.box('toilet_key', (x + s * 0.052 - 0.045, y + 0.008, z + 0.965), (x + s * 0.052 + 0.045, y + 0.012, z + 1.06), 'up_bronze', w, 0.002)
    L.tube('toilet_roll_bar', [(x + 0.42, y, z + 0.66), (x + 0.42, y + 0.07, z + 0.66), (x + 0.29, y + 0.07, z + 0.66)], 0.006, 'up_bronze', w, fillet=0.012)
    U.lathe('toilet_roll', [(0.020, 0), (0.055, 0), (0.055, 0.098), (0.020, 0.098), (0.020, 0)], (x + 0.302, y + 0.07, z + 0.66), 'up_matt', w, 32, C('#f4f2ec'), axis=(1, 0, 0))


# ---------------------------------------------------------------- the spare room: guests and music
def spare():
    w = 'L2/Spare'
    with moved((5.05, 1.10, F), 90):  # an upright piano in pale oak, its keys to the east
        d = 0.71
        U.timber('piano', [((-d, -0.30, 0.02), (d, -0.005, 0.06)), ((-d, -0.28, 0.06), (d, -0.005, 1.14)), ((-d - 0.025, -0.60, 0.0), (-d, -0.004, 1.16)),
                          ((d, -0.60, 0.0), (d + 0.025, -0.004, 1.16)), ((-d - 0.03, -0.32, 1.1605), (d + 0.03, 0.0, 1.185)), ((-d, -0.585, 0.60), (d, -0.28, 0.655)),
                          ((-d, -0.315, 0.735), (d, -0.2805, 0.80))], 'up_oak', w, 0.003)
        keys, n = [], 52
        a = (2 * d - 0.16) / n
        for i in range(n):
            x = -d + 0.08 + i * a
            keys.append(((x + 0.0005, -0.575, 0.656), (x + a - 0.0005, -0.425, 0.678), 0, C('#f4f1e8')))
            if i % 7 not in (2, 6) and i < n - 1:
                keys.append(((x + a * 0.68, -0.525, 0.6785), (x + a * 1.32, -0.425, 0.689), 0, C('#141415')))
        L.boxes('piano_keys', keys, 'up_any', w, 0.0008)
        U.timber('piano_cheeks', [((-d, -0.585, 0.655), (-d + 0.078, -0.42, 0.685)), ((d - 0.078, -0.585, 0.655), (d, -0.42, 0.685)), ((-d, -0.424, 0.655), (d, -0.30, 0.735))], 'up_oak', w, 0.002)
        for s in (-0.09, 0, 0.09):
            L.tube('piano_pedal', [(s, -0.28, 0.075), (s, -0.36, 0.072)], 0.009, 'brass', w)
        for s in (-1, 1):
            U.card('piano_score', (s * 0.108, -0.305, 0.946), (0.212, 0.29), (s * -0.06, -1, 0.10), 'upper_covers.png', w, U.grid_cell(13 if s > 0 else 15), 0.002)
        U.jar('piano_jar', (0.52, -0.16, 1.185), w, '#c8b7a0', 0.062, 0.15)
    with moved((6.04, 1.10, F)):  # its stool
        L.soft_box('piano_stool', (-0.17, -0.30, 0.445), (0.17, 0.30, 0.50), 'leather_brown', w, 0.022, 0.010, 10, seed=2)
        for x in (-0.135, 0.135):
            for y in (-0.26, 0.26):
                U.board('piano_stool_leg', (x - 0.016, y - 0.016, 0), (x + 0.016, y + 0.016, 0.447), 'up_oak', w, 0.002)
    guitar((5.44, 2.36, F), 57, w)
    # a guest bed under the window: the shape of the son's cover in other cloth
    bed('guest_bed', (7.62, 1.275), 180, (1.02, 1.98), w, quilt=dict(SON_COVER, key='son_bed_cover', mats=('up_white', 'up_grey')))
    rug('spare_rug', (5.75, 0.35), (7.25, 1.95), w, 'up_rug', 0.007, 9)
    U.blind('spare_blind', 'x', 0.276, (L2_FRONT[0][0] - 0.05, 8.45), L2_FRONT[0][3] + 0.07, 0.50, w)
    U.plate('spare_switch', (6.48, 2.76, F + 1.15), (0, -1), w, 'switch')
    lamps(w, [(5.9, 1.5), (7.7, 1.5)], 3)
    panel_lamp('spare_lamp', (6.9, 1.4, TOP), (1.2, 0.30), w, 6.5)
    frame('spare_picture', (6.35, 0.25, F + 1.5), (0.45, 0.60), (0, 1), 'upper_field_grey.png', w, margin=0.05)


def guitar(at, turn, w):
    """A small parlour guitar on a folding stand, leaning back a little. Looks to -y before turning."""
    with moved(at, turn):
        half = [(0.0, 0.0), (0.09, 0.004), (0.165, 0.045), (0.188, 0.12), (0.165, 0.205), (0.122, 0.265), (0.132, 0.33), (0.142, 0.385), (0.115, 0.44), (0.045, 0.462), (0.0, 0.463)]
        right = [(p.x, p.y) for p in L.round_corners([Vector((u, v, 0)) for u, v in half], 0.06, False, 4)]
        outline = right + [(-x, y) for x, y in right[::-1][1:-1]]
        made = [U.sweep('guitar', outline, 0.095, (0, -0.05, 0.12), 'up_oak', w, 0.004, color=(1.15, 1.0, 0.85)),
                U.lathe('guitar_hole', [(0, 0), (0.044, 0), (0.044, 0.0008), (0.051, 0.0008), (0.051, 0)], (0, -0.0502, 0.43), 'walnut_dark', w, 40, axis=(0, -1, 0)),
                U.board('guitar_neck', (-0.026, -0.068, 0.46), (0.026, -0.044, 0.95), 'walnut', w, 0.004, 2), L.box('guitar_board', (-0.027, -0.0745, 0.50), (0.027, -0.0675, 0.95), 'walnut_dark', w, 0.001),
                U.board('guitar_head', (-0.034, -0.062, 0.945), (0.034, -0.046, 1.10), 'walnut', w, 0.004, 2), L.box('guitar_bridge', (-0.075, -0.061, 0.285), (0.075, -0.049, 0.31), 'walnut_dark', w, 0.003)]
        made += [L.cylinder('guitar_string', (-0.020 + 0.008 * i, -0.0625, 0.298), (-0.017 + 0.0068 * i, -0.0765, 0.95), 0.0006, 'steel_satin', w, 5) for i in range(6)]
        made += [L.cylinder('guitar_peg', (s * 0.034, -0.054, q), (s * 0.056, -0.054, q), 0.006, 'brass', w, 12) for s in (-1, 1) for q in (0.985, 1.025, 1.065)]
        m = Matrix.Translation((0, 0, 0.10)) @ Matrix.Rotation(math.radians(-10), 4, 'X') @ Matrix.Translation((0, 0, -0.10))
        for o in made:
            o.data.transform(m)
        for s in (-1, 1):
            L.tube('guitar_stand', [(s * 0.12, -0.16, 0.135), (s * 0.12, -0.02, 0.105), (s * 0.06, 0.075, 0.30), (0, 0.11, 0.42)], 0.007, 'steel_black', w, fillet=0.02)
            L.tube('guitar_stand', [(s * 0.12, -0.02, 0.105), (s * 0.17, -0.16, 0.008)], 0.007, 'steel_black', w)
        L.tube('guitar_stand', [(0, 0.11, 0.42), (0, 0.24, 0.008)], 0.007, 'steel_black', w)
