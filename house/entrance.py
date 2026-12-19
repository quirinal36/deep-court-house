"""The entrance hall, the hall with its painting, the husband's study, and the lamps of the stair.

The pictures it hangs and the book spines are drawn by house/entrance_art.py into made/art/.
Film: 9:21 and 9:50 (entrance), 10:35 (study), 11:55, 12:25 and 12:44 (hall), 0:57-1:48 (stair).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import lib as L
from . import mats
from .cameras import CAMERAS
from .plan import *

ART = L.STUDIO / 'made' / 'art'
HALL, HOLD, ROOM, LAMPS = 'L1/Hall', 'L1/Entrance', 'L1/Study', 'Light/entrance'
WARM = (1.0, 0.92, 0.75)

mats.SCANS.update({
    'linen_charcoal': dict(scan='rough_linen', size=0.45, color='#3d3f45', flat=1.0, contrast=0.8, rough=(0.85, 1), normal=0.8, sheen=0.25, thin=0.06),
    'cabinet_slate': dict(scan='smooth_concrete_floor', size=1.9, color='#34383c', flat=1.0, contrast=0.8, rough=(0.38, 0.6), normal=0.25),
    'leather_tan': dict(scan='brown_leather', size=0.5, color='#7a4c2c', flat=0.7, rough=(0.32, 0.55), normal=0.5),
    'canvas_shoe': dict(scan='rough_linen', size=0.2, color='#59626b', flat=1.0, contrast=0.7, rough=(0.8, 1), normal=0.7),
    'felt_grey': dict(scan='rough_linen', size=0.25, color='#6d6a66', flat=0.9, rough=(0.9, 1), normal=0.9, sheen=0.6),
    'cloth_navy': dict(scan='rough_linen', size=0.2, color='#1d2740', flat=1.0, contrast=0.6, rough=(0.5, 0.7), normal=0.4),
    # The film's study is a warm, mid-brown veneer, lighter than the kitchen's walnut.
    'walnut_study': dict(scan='oak_veneer_01', size=1.3, color='#8d6a4a', flat=0.9, contrast=1.3, rough=(0.32, 0.52), normal=0.5, coat=0.08),
    'walnut_back': dict(scan='oak_veneer_01', size=1.3, color='#6f533c', flat=0.9, contrast=1.4, rough=(0.36, 0.55), normal=0.5),
    # Steps in the tone and the calm grain of the floors, as in the film: the same as mats' 'oak_stair'.
    'entrance_tread': dict(scan='oak_veneer_01', size=1.0, color='#ba8856', flat=0.9, contrast=0.55, rough=(0.30, 0.50), normal=0.5, coat=0.10),
    # The round rail: slim, paler than the steps (1:48).
    'entrance_rail': dict(scan='oak_veneer_01', size=1.0, color='#d6ab78', flat=0.9, contrast=0.55, rough=(0.34, 0.5), normal=0.3, coat=0.08),
    'box_linen': dict(scan='rough_linen', size=0.3, color='#b9a98c', flat=0.8, rough=(0.8, 1), normal=0.7),
})
mats.PLAIN.update({
    'entrance_leaf': ('#ece4d1', 0.46, 0, {}),
    'switch_plate': ('#e6e1d5', 0.38, 0, {}),
    'sole_rubber': ('#e4ddcb', 0.7, 0, {}),
    'sole_dark': ('#241c16', 0.6, 0, {}),
    'stoneware': ('#5e6a68', 0.35, 0, {'Coat Weight': 0.3}),
    'celadon': ('#a9b8a6', 0.22, 0, {'Coat Weight': 0.6}),
    'kraft': ('#a98a63', 0.85, 0, {}),
    'book_black': ('#1b1b1d', 0.55, 0, {}),
    'aluminium': ('#a9abad', 0.36, 0.9, {}),
    'lamp_well': ('#3a3733', 0.5, 0.2, {}),
})

CAMERAS.update({
    # As the film sees it at 9:21, from the hall towards the study.
    'entrance_hall': dict(eye=(7.9, 12.68, 1.45), look=(12.7, 12.68, 1.25), fov=60, ev=2.9, wb=6000, level=True),
    # 10:35: shelves, pier, curtain, desk and window in one look.
    'study_film': dict(eye=(14.75, 13.95, 1.60), look=(16.35, 11.5, 1.25), fov=74, ev=2.8, wb=5800, level=True),
    'study_desk': dict(eye=(15.15, 13.2, 1.62), look=(14.75, 11.0, 1.25), fov=76, ev=2.7, wb=5800, level=True),
    'painting': dict(eye=(7.2, 12.0, 1.45), look=(5.3, 10.8, 1.4), fov=70, ev=2.5, wb=5800, level=True),
    # 0:57, from the top of the stair down to the hall; 1:10, its first steps.
    'stair_down': dict(eye=(7.48, 5.75, 4.12), look=(7.44, 9.4, 1.05), fov=62, ev=2.6, wb=5800),
    # 1:48, up the flight from the hall: held high, so that the window shows the court's pale ribs.
    'stair_film': dict(eye=(7.30, 12.1, 1.95), look=(7.52, 7.5, 1.90), fov=50, ev=2.8, wb=5700, level=True),
    'stair_foot': dict(eye=(6.25, 11.05, 1.70), look=(7.25, 9.35, 0.42), fov=60, ev=2.6, wb=5800),
})


# ---------------------------------------------------------------- helpers
def picture(name, file, rough):
    return mats.picture(name, ART / file, rough)


def boards(name, items, finish, where, seed=1, bevel=0.0012, tone=0.10):
    """Pieces of timber as (low corner, high corner, axis of the grain 'x' 'y' 'z' [, finish index]).
    Each is cut from its own place in the veneer."""
    r = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('uv')
    col = bm.loops.layers.float_color.new('tint')
    for it in items:
        g = 'xyz'.index(it[2])
        ou, ov, f = r.uniform(0, 5), r.uniform(0, 5), max(0.6, 1 + r.gauss(0, tone))
        for face in L.add_box(bm, it[0], it[1], bevel, it[3] if len(it) > 3 else 0):
            face.normal_update()
            a = max(range(3), key=lambda i: abs(face.normal[i]))
            across = [i for i in range(3) if i not in (a, g)]
            u, v = across[0], (g if g != a else across[1])
            for l in face.loops:
                l[uv].uv = (l.vert.co[u] + ou, l.vert.co[v] + ov)
                l[col] = (f, f, f, 1)
    return L.from_bmesh(name, bm, finish, where, uv=False)


def lathe(name, profile, at, finish, where, sides=32):
    """A turned piece from (radius, height) pairs."""
    bm = bmesh.new()
    spin = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    rings = [[bm.verts.new((at[0] + r * c, at[1] + r * s, at[2] + h)) for c, s in spin] for r, h in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.from_bmesh(name, bm, finish, where, smooth=True)


def sheet(name, size, matrix, finish, where, thick=0.0004, side='paper'):
    """A flat thing with a picture on its upper side: paper, a screen, a canvas. Lies in local xy."""
    w, h = size
    bm = bmesh.new()
    L.add_box(bm, (-w / 2, -h / 2, 0), (w / 2, h / 2, thick), 0, 1)
    uv = bm.loops.layers.uv.new('uv')
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z > 0.9:
            f.material_index = 0
        for l in f.loops:
            l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / h + 0.5)
    o = L.from_bmesh(name, bm, [finish, side], where, uv=False)
    o.matrix_world = matrix
    return o


def on_west_wall(x, y, z):
    """For sheets on a wall that looks east: local x runs north, y up."""
    m = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()
    m.translation = (x, y, z)
    return m


def lying(x, y, z, turn=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')


def strip(name, a, b, toward, watts, width=0.012, color=WARM):
    """An LED line from a to b that shines towards `toward`; watts in all."""
    a, b = Vector(a), Vector(b)
    x = (b - a).normalized()
    z = -Vector(toward).normalized()
    z = (z - x * z.dot(x)).normalized()
    o = L.area_light(name, (a + b) / 2, ((b - a).length, width), watts, LAMPS, color)
    o.matrix_world = Matrix.Translation((a + b) / 2) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return o


def downlight(x, y, z, watts, toward=(0, 0, -1), angle=70, where=HALL, blend=0.75):
    """A small recessed lamp in a ceiling at height z."""
    L.cylinder('downlight_ring', (x, y, z - 0.003), (x, y, z + 0.002), 0.044, 'ceiling_white', where, 32)
    L.cylinder('downlight_well', (x, y, z - 0.0036), (x, y, z), 0.036, 'lamp_well', where, 32)
    L.cylinder('downlight_glow', (x, y, z - 0.0042), (x, y, z), 0.024, 'glow_warm', where, 24)
    L.spot_light('downlight', (x, y, z - 0.02), watts, LAMPS, toward, angle, blend, WARM, 0.022)


def switch(at, out, gangs=2, z=1.2):
    """A wall switch: plate and rockers. `out` is the wall's normal, e.g. (0, 1)."""
    n = Vector((*out, 0))
    s = Vector((n.y, -n.x, 0))
    w = 0.043 * gangs + 0.034
    bm = bmesh.new()
    m = Matrix((s, n, Vector((0, 0, 1)))).transposed().to_4x4()
    m.translation = Vector((at[0], at[1], z))
    L.add_box(bm, (-w / 2, 0, -0.06), (w / 2, 0.008, 0.06), 0.003, 0, 2, m)
    for i in range(gangs):
        u = (i - (gangs - 1) / 2) * 0.043
        tilt = Matrix.Rotation(math.radians(2.6 if i % 2 else -2.6), 4, 'X')
        L.add_box(bm, (u - 0.0203, 0.004, -0.044), (u + 0.0203, 0.012, 0.044), 0.0015, 0, 1, m @ tilt)
    L.from_bmesh('switch', bm, 'switch_plate', HALL)


def smooth_in(bm, m, name, finish, where, levels=2):
    """Rounds a coarse cage by subdivision and adds it, moved by m."""
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    o = L.from_bmesh(name, bm, finish, where, smooth=True)
    sub = o.modifiers.new('round', 'SUBSURF')
    sub.levels = sub.render_levels = levels
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old, o.data = o.data, mesh
    o.modifiers.clear()
    bpy.data.meshes.remove(old)
    return o


# ---------------------------------------------------------------- build
def build():
    open_stair()
    painting()
    closets()
    dark_cabinet()
    steel_shelf()
    sliding_door()
    entrance_things()
    study_shelves()
    study_desk()
    study_things()
    lamps()


# ---------------------------------------------------------------- stair
WALL_END = 9.28  # y


def open_stair():
    """The wall between hall and stair ends over the third step, so that the first steps stand free in the
    hall with their oak sides showing (1:10, 11:55, 12:44). Takes the place of arch's wall and handrail."""
    for o in [o for o in bpy.data.objects if o.name.split('.')[0] in ('stair_wall', 'handrail', 'rail_bracket')]:
        bpy.data.objects.remove(o)
    top = lambda y: (STAIR_FOOT - y) / GOING * RISE
    low = lambda y: top(y) - 0.28
    x0 = STAIR_X[0]
    up = L1_CEILING + 0.33
    slab('stair_wall', (6.72, x0), [(5.16, up), (5.16, low(5.16)), (WALL_END, low(WALL_END)), (WALL_END, up)],
         'plaster_cream', 'L1/Stair')
    L.box('stair_lintel', (6.7801, WALL_END + 0.0002, L1_CEILING), (x0, 10.0898, up), 'ceiling_white', 'L1/Stair', 0)
    e = 0.0004
    steps = [(STAIR_FOOT - 0.001, 0.0)]
    for i in range(3):
        y, z = STAIR_FOOT - 0.001 - i * GOING, (i + 1) * RISE - e
        steps += [(y, z), (max(y - GOING, WALL_END + 0.0005), z)]
    steps += [(WALL_END + 0.0005, low(WALL_END)), (STAIR_FOOT - 0.28 / RISE * GOING, 0.0)]
    o = slab('stair_side', (x0 - 0.014, x0 - 0.0002), steps, 'entrance_tread', 'L1/Stair')
    uv = o.data.uv_layers['uv'].data  # grain along the steps' side
    for f in o.data.polygons:
        for i in f.loop_indices:
            v = o.data.vertices[o.data.loops[i].vertex_index].co
            uv[i].uv = (v.z + v.x + 0.31, v.y + 0.7)
    # Rail: 36 mm round oak on slim pins.
    x = x0 + 0.062
    a, b = Vector((x, WALL_END - 0.07, top(WALL_END - 0.07) + 1.0)), Vector((x, 5.33, top(5.33) + 1.0))
    rail = L.tube('handrail', [a, b], 0.018, 'entrance_rail', 'L1/Stair', sides=10)
    run = (b - a).normalized()  # grain along the rail, wrapped once round it
    side, up_ = Vector((1, 0, 0)), Vector((1, 0, 0)).cross(run)
    uv = rail.data.uv_layers['uv'].data
    for f in rail.data.polygons:
        turn = lambda p: math.atan2((p - a).dot(up_), (p - a).dot(side))
        here = turn(f.center)
        for i in f.loop_indices:
            v = rail.data.vertices[rail.data.loops[i].vertex_index].co
            off = (turn(v) - here + math.pi) % (2 * math.pi) - math.pi
            uv[i].uv = ((here + off) * 0.018 + 0.3, (v - a).dot(run))
    for t in (0.05, 0.28, 0.51, 0.74, 0.96):
        p = a.lerp(b, t)
        L.tube('rail_bracket', [(x0, p.y, p.z - 0.045), (p.x, p.y, p.z - 0.045), (p.x, p.y, p.z - 0.015)], 0.005, 'steel_satin', 'L1/Stair', fillet=0.02)


def slab(name, span, outline, finish, where):
    """A flat piece cut to an outline in the (y, z) plane, as thick as `span` along x."""
    bm = bmesh.new()
    one, two = ([bm.verts.new((x, *p)) for p in outline] for x in span)
    bm.faces.new(one)
    bm.faces.new(two[::-1])
    n = len(outline)
    for i in range(n):
        bm.faces.new((one[(i + 1) % n], one[i], two[i], two[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return L.from_bmesh(name, bm, finish, where)


# ---------------------------------------------------------------- hall
def painting():
    """1.1 x 1.9 m on the west wall, between the sliding window and the tall one (12:25)."""
    x, y, z = 5.29, 10.82, 1.40
    w, h, f, d = 1.10, 1.90, 0.011, 0.040
    a, b, c, e = y - w / 2, y + w / 2, z - h / 2, z + h / 2
    g = 0.004  # shadow gap round the canvas
    o = g + f
    L.boxes('painting_frame', [
        ((x + 0.002, a - o, c - o), (x + d, a - g, e + o)), ((x + 0.002, b + g, c - o), (x + d, b + o, e + o)),
        ((x + 0.002, a - g, c - o), (x + d, b + g, c - g)), ((x + 0.002, a - g, e + g), (x + d, b + g, e + o))],
        'laminate_white', HALL, 0.0012)
    L.box('painting_back', (x + 0.002, a - g, c - g), (x + 0.008, b + g, e + g), 'foam_black', HALL, 0)
    sheet('painting_canvas', (w, h), on_west_wall(x + 0.010, y, z), picture('art_night_train', 'night_train.jpg', 0.5), HALL, 0.024, 'plaster_white')


def closets():
    """Flush doors across the north side of the hall, light under them (9:50, 11:55)."""
    x0, x1, front, top = 5.292, 8.72, 13.95, L1_CEILING - 0.004
    n = 6
    w = (x1 - x0) / n
    gap = 0.0015
    doors = [((x0 + i * w + (gap if i else 0), front, 0.045), (x0 + (i + 1) * w - gap, front + 0.02, top - 0.003)) for i in range(n)]
    L.boxes('closet_doors', doors, 'entrance_leaf', HALL, 0.0008)
    L.boxes('closet_body', [((x0, front + 0.0225, 0.050), (x1, 14.805, top)), ((x0, front + 0.085, 0.0), (x1, front + 0.10, 0.050))],
            'laminate_black', HALL, 0)
    L.box('closet_led', (x0 + 0.02, front + 0.070, 0.040), (x1 - 0.01, front + 0.082, 0.049), 'laminate_white', HALL, 0)
    strip('closet_strip', (x0 + 0.03, front + 0.062, 0.040), (x1 - 0.02, front + 0.062, 0.040), (0, -1, -0.45), 0.8)


def dark_cabinet():
    """Shoes and coats between hall and entrance: slate doors below, an open niche, black steel cells above (9:21)."""
    x0, x1, front, back, top = 8.724, 10.44, 13.95, 14.805, L1_CEILING - 0.004
    t = 0.012
    step = 9.90  # the floor drops here
    items = [((x0, front, 0.05), (x0 + t, back, top)), ((x1 - t, front, ENTRY + 0.06), (x1, back, top)),
             ((x0 + t, front, top - t), (x1 - t, back, top)), ((x0 + t, back - 0.02, 0.05), (x1 - t, back, top - t)),
             ((x0 + t, front + 0.004, 0.90), (x1 - t, back - 0.02, 0.90 + t)),
             ((x0 + t, front + 0.004, 1.52), (x1 - t, back - 0.02, 1.52 + t)),
             ((x0 + t, front + 0.06, 2.07), (x1 - t, back - 0.02, 2.07 + t))]
    m = [x0 + (x1 - x0) * k / 4 for k in range(1, 4)]
    items += [((u - t / 2, front + 0.06, h), (u + t / 2, back - 0.02, k)) for u in m for h, k in ((1.532, 2.07), (2.082, top - t))]
    L.boxes('cabinet_steel', items, 'steel_black', HOLD, 0.001)
    L.box('cabinet_niche_back', (x0 + t, back - 0.026, 0.912), (x1 - t, back - 0.0205, 1.52), 'cabinet_slate', HOLD, 0)
    e = [x0 + t, *m, x1 - t]
    L.boxes('cabinet_doors', [((a + 0.0015, front, (0.05 if b < step + 0.3 else ENTRY + 0.06)), (b - 0.0015, front + 0.02, 0.897))
                              for a, b in zip(e, e[1:])], 'cabinet_slate', HOLD, 0.0008)
    L.boxes('cabinet_core', [((x0 + t, front + 0.0225, 0.05), (x1 - t, back - 0.02, 0.89)), ((x0, front + 0.085, 0), (9.86, front + 0.10, 0.05)),
                             ((9.91, front + 0.085, ENTRY), (x1 - t, front + 0.10, 0.05))], 'laminate_black', HOLD, 0)
    strip('niche_strip', (x0 + 0.04, front + 0.05, 1.512), (x1 - 0.04, front + 0.05, 1.512), (0, 0.5, -1), 5)
    strip('cabinet_strip', (9.95, front + 0.062, ENTRY + 0.055), (x1 - 0.02, front + 0.062, ENTRY + 0.055), (0, -1, -0.5), 3)
    # What is kept there
    z = 0.912
    L.place('ceramic_vase_03', (9.02, 14.35, z), HOLD, 20, 0.95)
    L.place('wooden_bowl_01', (9.62, 14.28, z), HOLD, 40, 0.9)
    r = random.Random(4)
    cells = list(zip(e, e[1:]))
    for j, zz in enumerate((1.532, 2.082)):
        for i, (a, b) in enumerate(cells):
            c = (a + b) / 2
            if (i + j) % 4 == 1:
                L.place('wicker_basket_01', (c, 14.30, zz), HOLD, r.uniform(-3, 3), (0.95, 1.1, 1.7))
            elif (i + 2 * j) % 3 == 0:
                for k in range(2 if j == 0 else 1):
                    h = zz + k * 0.126
                    L.box('shoe_box', (c - 0.15, 14.10 + 0.01 * k, h), (c + 0.15, 14.45, h + 0.125), ['kraft', 'box_linen'][k], HOLD, 0.003)
            else:
                L.box('linen_box', (c - 0.16, 14.09, zz), (c + 0.16, 14.46, zz + 0.23), 'box_linen', HOLD, 0.004, 2)


def steel_shelf():
    """Two posts and black steel shelves by the front door (right edge of the picture at 9:21)."""
    x0, x1, y0, y1 = 9.93, 10.63, 11.178, 11.52
    z0, top = ENTRY, L1_CEILING - 0.004
    items = []
    for x in (x0, x1 - 0.012):
        items += [((x, y1 - 0.05, z0), (x + 0.012, y1, top)), ((x, y0, z0), (x + 0.012, y0 + 0.03, top))]
    for z in (0.26, 0.80, 1.98, 2.30):
        items += [((x0 + 0.0125, y0, z), (x1 - 0.0125, y1 - 0.004, z + 0.010)),
                  ((x0 + 0.0125, y1 - 0.016, z - 0.022), (x1 - 0.0125, y1 - 0.004, z - 0.0002))]
    L.boxes('steel_shelf', items, 'steel_black', HOLD, 0.001)
    L.place('potted_plant_04', (10.12, 11.34, 0.81), HOLD, 70, 1.0)
    lathe('tray', [(0.0005, 0), (0.085, 0), (0.10, 0.012), (0.097, 0.013), (0.083, 0.003), (0.0005, 0.003)], (10.42, 11.35, 0.81), 'stoneware', HOLD, 40)
    L.place('wicker_basket_01', (10.28, 11.34, 1.99), HOLD, 2, (1.25, 0.95, 1.5))
    L.box('shelf_box', (10.02, 11.20, 2.31), (10.38, 11.47, 2.46), 'box_linen', HOLD, 0.004, 2)


# ---------------------------------------------------------------- between entrance and study
OPENING = (12.95, 14.15)  # the way through, as in arch's 'p_study': north, beside the window (9:21)
DOOR = (11.70, 12.99)  # where the sliding leaf stands, y: south of it, under the lamp


def sliding_door():
    """An oak step up to the study, and a cream leaf that slides along the wall on a hidden track (9:21)."""
    # The step floats on a dark base, with a line of light under its nose.
    boards('study_platform', [((12.36, 11.175, STUDY - 0.04), (12.6998, 14.805, STUDY), 'y')], 'oak_stair', HOLD, 3, 0.002)
    L.box('platform_base', (12.45, 11.175, ENTRY), (12.699, 14.805, STUDY - 0.0405), 'porcelain_dark', HOLD, 0)
    L.box('platform_led', (12.436, 11.20, STUDY - 0.052), (12.449, 14.78, STUDY - 0.041), 'glow_soft', HOLD, 0)
    strip('platform_strip', (12.425, 11.22, STUDY - 0.050), (12.425, 14.78, STUDY - 0.050), (-0.6, 0, -1), 0.8)
    # Bulkhead over the track, the width of the room.
    L.box('track_bulkhead', (12.60, 11.171, 2.375), (12.7195, 14.809, L1_CEILING - 0.001), 'plaster_cream', HOLD, 0.0015)
    a, b = DOOR
    z0, z1 = STUDY + 0.008, 2.385
    x0, x1 = 12.655, 12.695
    e = 0.012
    L.box('slide_leaf', (x0, a + e, z0 + e), (x1, b - e, z1), 'entrance_leaf', HOLD, 0.001)
    L.boxes('slide_edge', [((x0 - 0.0015, a, z0), (x1 + 0.0015, a + e, z1)), ((x0 - 0.0015, b - e, z0), (x1 + 0.0015, b, z1)),
                           ((x0 - 0.0015, a + e, z0), (x1 + 0.0015, b - e, z0 + e))], 'steel_black', HOLD, 0.001)
    L.box('slide_pull', (x0 - 0.002, b - 0.085, 1.02), (x0 + 0.001, b - 0.055, 1.24), 'steel_black', HOLD, 0.001)
    # Thin black lining in the opening through the wall.
    (u, v), t = OPENING, 0.008
    c, d = 12.712, 12.748
    L.boxes('opening_lining', [((c, u - 0.004, STUDY + 0.001), (d, u + t, 2.374)), ((c, v - t, STUDY + 0.001), (d, v + 0.004, 2.374)),
                               ((12.722, u + t, 2.32 - t), (d, v - t, 2.322))], 'steel_black', HOLD, 0.001)


def entrance_things():
    """Shoe drawers under the north window, shoes, an umbrella, switches, stops."""
    x0, x1, y0, y1 = 10.52, 12.34, 14.40, 14.805
    n = 3
    w = (x1 - x0) / n
    L.boxes('shoe_drawers', [((x0 + i * w + 0.0015, y0, 0.05), (x0 + (i + 1) * w - 0.0015, y0 + 0.02, 0.425)) for i in range(n)], 'laminate_cream', HOLD, 0.001)
    L.box('shoe_body', (x0 + 0.002, y0 + 0.0225, 0.055), (x1 - 0.002, y1, 0.4285), 'laminate_cream', HOLD, 0.001)
    boards('shoe_seat', [((x0, y0 - 0.005, 0.43), (x1, y1, 0.455), 'x')], 'oak_stair', HOLD, 5, 0.002)
    strip('shoe_strip', (x0 + 0.05, y0 + 0.07, 0.048), (x1 - 0.05, y0 + 0.07, 0.048), (0, -0.7, -1), 1.5)
    L.soft_box('seat_cushion', (10.62, 14.43, 0.456), (11.22, 14.79, 0.505), 'linen_grey', HOLD, 0.022, 0.010, seed=3)

    # Pairs stand side by side in y, toes towards the hall; the left shoe is the southern one.
    shoe('derby', (11.98, 12.270, ENTRY), 176, 'leather_tan', 'sole_dark', -1, 'sole_dark')
    shoe('derby', (11.995, 12.152, ENTRY), 181, 'leather_tan', 'sole_dark', 1, 'sole_dark')
    shoe('sneaker', (11.96, 12.740, ENTRY), 182, 'canvas_shoe', 'sole_rubber', -1, 'paper', 1.12)
    shoe('sneaker', (11.975, 12.612, ENTRY), 174, 'canvas_shoe', 'sole_rubber', 1, 'paper', 1.12)
    slipper((12.53, 13.56, STUDY), 3, 1)  # toes into the study
    slipper((12.535, 13.44, STUDY), -4, -1)
    slipper((9.60, 12.30, L1), 182, 1)
    slipper((9.62, 12.42, L1), 176, -1)
    umbrella((12.53, 14.40), STUDY)

    switch((12.7195, 11.29), (-1, 0), 2, STUDY + 1.12)
    switch((10.69, 11.171), (0, 1), 1)
    switch((8.60, 11.171), (0, 1), 3)
    switch((6.7195, 9.10), (-1, 0), 2)  # on the stair wall, 12:44
    switch((12.8405, 12.78), (1, 0), 2, STUDY + 1.15)
    x, y, z = 11.90, 11.24, ENTRY  # the front door's stop
    L.cylinder('door_stop', (x, y, z), (x, y, z + 0.026), 0.013, 'steel_satin', HOLD, 24)
    L.cylinder('door_stop_rubber', (x, y, z + 0.026), (x, y, z + 0.034), 0.0125, 'rubber', HOLD, 24)


# heel to toe: (where along the shoe, half width, height of collar or vamp, how open on top)
SHOE = [(0.00, .020, .056, 0), (0.012, .024, .064, 0), (0.045, .029, .066, 1), (0.12, .032, .066, 1), (0.26, .033, .058, 1), (0.40, .034, .056, 1), (0.50, .037, .064, .9),
        (0.56, .040, .067, 0), (0.66, .044, .058, 0), (0.76, .046, .050, 0), (0.86, .043, .045, 0), (0.94, .034, .040, 0), (0.985, .020, .031, 0),
        (1.0, .008, .022, 0)]


def shoe_rows():
    """SHOE drawn out into more sections, with a round heel and toe."""
    out = []
    for i in range(33):
        t = (1 - math.cos(math.pi * i / 32)) / 2
        k = max(j for j in range(len(SHOE) - 1) if SHOE[j][0] <= t)
        a, b = SHOE[k], SHOE[k + 1]
        u = (t - a[0]) / (b[0] - a[0])
        u = u * u * (3 - 2 * u)
        w, h, o = (p + (q - p) * u for p, q in zip(a[1:], b[1:]))
        if t < 0.1:
            w = 0.032 * max(0.12, 1 - ((0.1 - t) / 0.1) ** 2.4) ** 0.5
        out.append((t, w, h, o))
    return out


def shoe(name, at, turn, upper, sole, hand, laces, puff=1.0, length=0.285):
    """A lace-up shoe, toe towards +x before turning."""
    base = 0.020 if puff == 1 else 0.026
    rows = shoe_rows()
    bend = lambda t: hand * (0.010 * math.sin(math.pi * t) - 0.012 * t * t)  # the inside edge is straighter
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation((-length / 2, 0, 0))
    bm = bmesh.new()
    grid = []
    for t, w, h, o in rows:
        rise = h * puff
        # Half a section, from the welt over the side to the middle.
        shut = [(w * .97, -base * .2), (w * 1.02, rise * .35), (w * .86, rise * .72), (w * .50, rise * .95), (w * .2, rise), (0, rise * 1.01)]
        wide = [(w * .97, -base * .2), (w * 1.0, rise * .45), (w * .82, rise), (w * .70, rise - .002), (w * .66, .012), (0, .006)]
        half = [(a[0] * (1 - o) + b[0] * o, base + a[1] * (1 - o) + b[1] * o) for a, b in zip(shut, wide)]
        ring = half + [(-y, z) for y, z in reversed(half[:-1])]
        grid.append([bm.verts.new((t * length * 0.985 + 0.002, y + bend(t), z)) for y, z in ring])
    for a, b in zip(grid, grid[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.faces.new(grid[0])
    bm.faces.new(grid[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    smooth_in(bm, m, name + '_upper', upper, HOLD, 1)
    # The sole: the same outline, a little wider.
    bm = bmesh.new()
    side = lambda s: [(-0.003 + t * (length + 0.006), s * (w * 1.06 + 0.0025) + bend(t)) for t, w, *_ in rows]
    left, right = side(-1), side(1)
    L.add_prism(bm, left + right[::-1], 0.0, base * .95)
    ease(bm, 0.003)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    L.from_bmesh(name + '_sole', bm, sole, HOLD)
    for i in range(4):
        t = 0.545 + i * 0.042
        h = base + (0.068 - i * 0.0030) * puff
        s, c = t * length, bend(t)
        pts = [(s - .004, c - .017, h - .0035), (s, c - .006, h + .0022), (s, c + .006, h + .0022), (s + .004, c + .017, h - .0035)]
        L.tube(name + '_lace', [m @ Vector(p) for p in pts], 0.0017, laces, HOLD, fillet=0.004, sides=2)


def ease(bm, by):
    """Rounds the rims above and below of an upright prism."""
    level = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(bm, geom=level, offset=by, segments=2, affect='EDGES', clamp_overlap=True)


def slipper(at, turn, hand):
    """A felt house slipper: a sole and a band over the toes."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    # Fuller than an oval at heel and toe; its points lie evenly along the edge, so that the rim rounds cleanly.
    fine = []
    for i in range(720):
        c, d = math.cos(math.pi * i / 360), math.sin(math.pi * i / 360)
        fine.append(Vector((0.132 * math.copysign(abs(c) ** 0.9, c), (0.039 + 0.006 * c + 0.008 * c * d * hand) * math.copysign(abs(d) ** 0.8, d))))
    whole = sum((q - p).length for p, q in zip(fine, fine[1:] + fine[:1]))
    out, run = [], 0.0
    for p, q in zip(fine, fine[1:] + fine[:1]):
        if run >= len(out) * whole / 64:
            out.append(tuple(p))
        run += (q - p).length
    bm = bmesh.new()
    L.add_prism(bm, out, 0, 0.014)
    ease(bm, 0.003)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    L.from_bmesh('slipper_sole', bm, 'felt_grey', HOLD)
    bm = bmesh.new()
    grid = []
    for i in range(9):
        x = 0.002 + i * 0.0155
        k = min(1, max(0.0, 1 - ((x + 0.01) / 0.142) ** 4)) ** 0.5
        w = (0.041 + 0.010 * min(1, x / 0.132)) * k + 0.001
        h = 0.012 + 0.040 * (1 - 0.35 * i / 8) * k
        half = [math.pi * j / 12 for j in range(13)]
        grid.append([bm.verts.new((x, w * math.cos(a), 0.010 + (h - 0.010) * max(0, math.sin(a)) ** 0.8)) for a in half])
    for a, b in zip(grid, grid[1:]):
        for j in range(12):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=-0.004)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    L.from_bmesh('slipper_band', bm, 'felt_grey', HOLD, smooth=True)


def umbrella(at, z):
    """A rolled umbrella in a plain steel stand."""
    x, y = at
    lathe('umbrella_stand', [(0.0005, 0), (0.085, 0), (0.085, 0.46), (0.082, 0.46), (0.082, 0.006), (0.0005, 0.006)], (x, y, z), 'steel_black', HOLD, 40)
    foot, top = Vector((x + 0.03, y - 0.045, z + 0.012)), Vector((x - 0.045, y + 0.055, z + 0.86))
    m = Matrix.Translation(foot) @ (top - foot).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(100), 4, 'Z')
    bm = bmesh.new()
    rings = []
    for i in range(13):
        t = i / 12
        r0 = 0.011 + 0.032 * math.sin(min(1, t * 1.25) * math.pi / 2) - 0.010 * max(0, t - 0.8) * 5
        ring = []
        for j in range(48):
            a = 2 * math.pi * j / 48
            r = r0 * (0.72 + 0.34 * ((j / 6 + t * 0.6) % 1))  # eight folds, wound round the stick
            ring.append(bm.verts.new(m @ Vector((math.cos(a) * r, math.sin(a) * r, 0.05 + t * 0.62))))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for j in range(48):
            bm.faces.new((p[j], p[(j + 1) % 48], q[(j + 1) % 48], q[j]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    L.from_bmesh('umbrella_cloth', bm, 'cloth_navy', HOLD, smooth=True)
    L.cylinder('umbrella_tip', foot, m @ Vector((0, 0, 0.06)), 0.004, 'steel_satin', HOLD, 12, 0.006)
    L.cylinder('umbrella_band', m @ Vector((0, 0, 0.50)), m @ Vector((0, 0, 0.516)), 0.035, 'cloth_navy', HOLD, 24)
    bow = [(0.036 - 0.036 * math.cos(a), 0, 0.83 + 0.036 * math.sin(a)) for a in [math.pi * k / 10 for k in range(1, 11)]]
    L.tube('umbrella_crook', [m @ Vector(p) for p in [(0, 0, 0.66), (0, 0, 0.83), *bow, (0.072, 0, 0.80)]], 0.0095, 'walnut', HOLD, sides=4)


# ---------------------------------------------------------------- books
COLUMNS = [48] * 24 + [64] * 24 + [128] * 11  # as entrance_art.spines lays them out
EDGE = [sum(COLUMNS[:i]) for i in range(len(COLUMNS) + 1)]
SHEET_W, SHEET_H, TALL = 4096, 2560, 512


class Books:
    """Collects books into one mesh. Shelves are given by their left front corner, the direction
    along them and the direction into them."""

    def __init__(self, seed):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('uv')
        self.col = self.bm.loops.layers.float_color.new('tint')
        self.r = random.Random(seed)
        self.n = 0

    def design(self, w):
        """(left, right, bottom, top) of a spine about as wide as this book."""
        r = self.r
        i = r.randrange(0, 30) if w < 0.016 else r.randrange(18, 48) if w < 0.029 else r.randrange(48, 59)
        j = r.randrange(4)
        return ((EDGE[i] + 1.5) / SHEET_W, (EDGE[i + 1] - 1.5) / SHEET_W, 1 - ((j + 1) * TALL - 2) / SHEET_H, 1 - (j * TALL + 2) / SHEET_H)

    def add(self, m, w, h, d, design, hard, gloss, age):
        """One book standing at the origin of m: spine towards -y, w along x, h up."""
        bm, uv, col = self.bm, self.uv, self.col
        u0, u1, v0, v1 = design
        new = lambda x, y, z: bm.verts.new(m @ Vector((x, y, z)))
        cover = 1 if gloss else 0

        def face(vs, index, uvs, smooth=False, tone=(1, 1, 1)):
            f = bm.faces.new(vs)
            f.material_index = index
            f.smooth = smooth
            for l, p in zip(f.loops, uvs):
                l[uv].uv = p
                l[col] = (*tone, 1)

        paper = (age, age * (0.985 - (1 - age) * 0.25), age * (0.96 - (1 - age) * 0.9))
        if hard:
            t, bulge, gap = 0.0028, min(0.006, w * 0.16), 0.0035  # boards stand proud of the pages by the gap
            outer = [(0, 0.004), (w * .12, 0.0012 - bulge * .30), (w * .5, -bulge), (w * .88, 0.0012 - bulge * .30), (w, 0.004)]
        else:
            t, gap = 0.0005, 0.0
            outer = [(0, 0.0013), (0.0013, 0), (w - 0.0013, 0), (w, 0.0013)]
        low = [new(x, y, 0) for x, y in outer]
        top = [new(x, y, h) for x, y in outer]
        us = [u0 + (u1 - u0) * x / w for x, _ in outer]
        for i in range(len(outer) - 1):
            face((low[i], low[i + 1], top[i + 1], top[i]), cover, ((us[i], v0), (us[i + 1], v0), (us[i + 1], v1), (us[i], v1)), hard)
        # The boards, with a thickness where they show.
        for left in (True, False):
            s, k, u = (0, 0, u0) if left else (w, -1, u1)
            e = u + (0.0006 if left else -0.0006)
            b0, b1 = new(s, d, 0), new(s, d, h)
            turn = (lambda q: q) if left else (lambda q: q[::-1])
            face(turn((low[k], top[k], b1, b0)), cover, turn(((u, v0), (u, v1), (e, v1), (e, v0))))
            if hard:
                q = t if left else w - t
                i0, i1, j0, j1 = new(q, d, 0), new(q, d, h), new(q, 0.004, 0), new(q, 0.004, h)
                for vs in ((b1, top[k], j1, i1), (b0, i0, j0, low[k]), (b0, b1, i1, i0), (j1, j0, i0, i1)):
                    face(turn(vs), cover, ((u, v1),) * 4)
        if hard:
            cap = [new(x, max(y + 0.003, 0.004), h) for x, y in outer]
            for i in range(len(outer) - 1):
                face((top[i], top[i + 1], cap[i + 1], cap[i]), cover, ((us[i], v1),) * 4)
        # Pages
        a, b, c, e = t, w - t, (0.004 if hard else outer[1][1]), d - gap
        z0, z1 = gap, h - gap
        p = [new(x, y, z) for z in (z0, z1) for x, y in ((a, c), (b, c), (b, e), (a, e))]
        for vs in ((4, 5, 6, 7), (3, 2, 1, 0), (2, 3, 7, 6)):
            face([p[i] for i in vs], 2, ((0, 0),) * 4, False, paper)
        self.n += 1

    def size(self, theme):
        """(height, depth, thickness, hard cover)"""
        r = self.r
        if theme == 'novels':
            return r.choice([0.188, 0.195, 0.205, 0.210]) + r.uniform(-.004, .004), r.uniform(.128, .142), r.uniform(.012, .028), r.random() < .2
        if theme == 'large':
            return r.uniform(.245, .297), r.uniform(.185, .225), r.choice([r.uniform(.008, .02), r.uniform(.02, .045)]), r.random() < .55
        return (r.choice([.188, .205, .210, .225, .225, .228, .240, .255]) + r.uniform(-.004, .004), r.uniform(.14, .18),
                min(.052, .010 + r.expovariate(70)), r.random() < .42)

    def frame(self, o, along, into):
        m = Matrix((along, into, Vector((0, 0, 1)))).transposed().to_4x4()
        m.translation = o
        return m

    def shelf(self, o, along, into, length, clear, theme='mix', fill=1.0):
        """Fills a compartment from the left; returns the length used."""
        r = self.r
        base = self.frame(o, along, into)
        x, end = r.uniform(.001, .004), length * fill - .002
        front = r.uniform(.010, .030)
        before, lean, missed, sets = clear, 0.0, 0, []
        while missed < 3 and x < end - .012:
            h, d, w, hard = self.size(theme)
            run = r.randint(3, 9) if r.random() < 0.10 else 1  # volumes of one work
            h = min(h, clear - .012)
            design, gloss, age = self.design(w), r.random() < .5, r.uniform(.62, .96)
            start = x
            for k in range(run):
                if run == 1 and x > end * 0.62 and lean == 0 and h < before and r.random() < 0.16:
                    # From here the row has slumped a little, against the last one that stands.
                    lean = math.radians(r.uniform(4, 13))
                    x += h * math.sin(lean)
                foot = w / math.cos(lean)
                if x + foot > end:
                    missed += 1
                    break
                y = front + r.uniform(-.0025, .004) + (r.uniform(0, .02) if r.random() < .08 else 0)
                m = base @ Matrix.Translation((x, y, .0004))
                if lean:
                    m = m @ Matrix.Rotation(-lean, 4, 'Y')
                self.add(m, w, h, d, design, hard, gloss, age)
                x += foot + r.uniform(.0002, .0012)
                before = h
            if run > 3 and x - start > .15 and not lean and r.random() < .6:
                sets.append((start, x, h))
        # A book or two laid on top of a set of equal height.
        for a, b, h in sets:
            z = h + .0008
            for _ in range(r.randint(1, 3)):
                h2, d2, w2, hard = self.size('novels')
                h2 = min(h2, b - a + .02)
                if z + w2 > clear - .01 or h2 < .14:
                    break
                self.lay(base, a + r.uniform(0, .01), front, z, w2, h2, d2, hard)
                z += w2 + .0005
        return x

    def lay(self, base, x, y, z, w, h, d, hard, turn=0.0):
        """A book lying down, its spine outwards and its head to the right."""
        m = base @ Matrix.Translation((x, y, z + w)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        self.add(m, w, h, d, self.design(w), hard, self.r.random() < .5, self.r.uniform(.65, .95))

    def pile(self, o, along, into, count, limit, theme='mix', room=1.0):
        r = self.r
        base = self.frame(o, along, into)
        z = .0004
        for h, d, w, hard in sorted((self.size(theme) for _ in range(count)), key=lambda s: -s[0]):
            h = min(h, room - .03)
            if z + w > limit:
                break
            self.lay(base, r.uniform(.002, .02), .016 + r.uniform(0, .014), z, w, h, d, hard, r.gauss(0, .03))
            z += w + .0005
        return z

    def done(self, name, where):
        print(name, self.n, 'books')
        return L.from_bmesh(name, self.bm, [picture('book_matt', 'book_spines.jpg', 0.62), picture('book_gloss', 'book_spines.jpg', 0.33), 'paper'],
                            where, uv=False)


# ---------------------------------------------------------------- study
FACE, NORTH = 17.75, 14.51  # fronts of the east and the north shelves
PIER = (16.60, 11.79)  # west and north sides of the walnut pier
TIERS = [0.215, 0.585, 0.935, 1.270, 1.605, 1.940, 2.270, 2.594]  # tops of the shelves


def study_shelves():
    t, b = 0.024, 0.022
    top = L1_CEILING - 0.003
    items = []
    r = random.Random(12)
    bays_e = [PIER[1] + (NORTH - PIER[1]) * k / 4 for k in range(5)]
    bays_n = [14.20 + (FACE - 14.20) * k / 5 for k in range(6)]
    back_e, back_n = 18.046, 14.806
    centre = lambda v, edges: min(max(v, edges[0] + t / 2), edges[-1] - t / 2)
    for y in bays_e:
        c = centre(y, bays_e)
        items.append(((FACE, c - t / 2, STUDY), (back_e, c + t / 2, top), 'z'))
    for x in bays_n:
        c = centre(x, bays_n)
        items.append(((c - t / 2, NORTH, STUDY), (c + t / 2, back_n, top), 'z'))
    inner = lambda edges: [(centre(a, edges) + t / 2, centre(c, edges) - t / 2) for a, c in zip(edges, edges[1:])]
    back = 0.0015  # the shelves sit a breath behind the uprights
    for a, c in inner(bays_e):
        for z in TIERS:
            items.append(((FACE + back, a + 0.0002, z - b), (back_e - 0.006, c - 0.0002, z), 'y'))
        items.append(((back_e - 0.006, a, STUDY), (back_e, c, top), 'z', 1))
        items.append(((FACE + 0.03, a, STUDY), (FACE + 0.045, c, TIERS[0] - b), 'y'))
    for a, c in inner(bays_n):
        for z in TIERS:
            items.append(((a + 0.0002, NORTH + back, z - b), (c - 0.0002, back_n - 0.006, z), 'x'))
        items.append(((a, back_n - 0.006, STUDY), (c, back_n, top), 'z', 1))
        items.append(((a, NORTH + 0.03, STUDY), (c, NORTH + 0.045, TIERS[0] - b), 'x'))
    boards('study_shelves', items, ['walnut_study', 'walnut_back'], ROOM, 21)

    # The pier between shelves and desk: two tall doors in the same veneer (10:35).
    x0, y1 = PIER
    m = (x0 + FACE) / 2
    boards('study_pier', [((x0, 11.175, STUDY), (x0 + 0.02, y1, top), 'z'),
                          ((x0 + 0.0215, y1 - 0.02, STUDY + 0.06), (m - 0.0012, y1, top - 0.003), 'z'),
                          ((m + 0.0012, y1 - 0.02, STUDY + 0.06), (FACE - 0.0005, y1, top - 0.003), 'z'),
                          ((x0 + 0.02, y1 - 0.05, STUDY), (FACE, y1 - 0.035, STUDY + 0.06), 'x')], 'walnut_study', ROOM, 33, tone=0.05)
    L.box('pier_core', (x0 + 0.02, 11.18, STUDY + 0.05), (18.04, y1 - 0.0225, top), 'laminate_black', ROOM, 0)

    books = Books(31)
    east = [(Vector((FACE, c, 0)), Vector((0, -1, 0)), Vector((1, 0, 0)), c - a) for a, c in inner(bays_e)]
    north = [(Vector((a, NORTH, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), c - a) for a, c in inner(bays_n)]
    for o, along, into, length in east + north:
        for j, (z, z2) in enumerate(zip(TIERS, TIERS[1:])):
            clear = z2 - b - z
            here = Vector((o.x, o.y, z))
            theme = r.choice(['large', 'large', 'mix']) if j < 2 else r.choice(['mix', 'mix', 'mix', 'novels', 'novels', 'large'])
            k = r.random()
            if k < 0.60:
                books.shelf(here, along, into, length, clear, theme, r.uniform(0.86, 1.0))
                continue
            used = books.shelf(here, along, into, length, clear, theme, r.uniform(0.48, 0.66))
            room = length - used
            if k < 0.82 or room < 0.16:  # a pile beside the upright books
                if room > 0.20:
                    books.pile(here + along * (used + 0.004), along, into, r.randint(3, 8), clear * 0.8, room=room)
                continue
            keep(r, here, along, into, (used + length) / 2, room, clear)
    books.done('study_books', ROOM)


def keep(r, here, along, into, c, room, clear):
    """One of the things that collect on bookshelves."""
    p = here + along * c + into * 0.13
    kind = r.randrange(5)
    if kind == 0:
        L.place('ceramic_vase_01', p, ROOM, r.uniform(0, 360), min(0.62, room * 4.2, clear / 0.42))
    elif kind == 1:
        L.place('brass_vase_01', p, ROOM, r.uniform(0, 360), min(0.38, room * 3.6, clear / 0.74))
    elif kind == 2:
        lathe('jar', [(0.0005, 0), (0.036, 0), (0.052, .03), (0.056, .062), (0.045, .096), (0.027, .108), (0.029, .120), (0.024, .120), (0.022, .108),
                      (0.0005, .104)], p, 'celadon', ROOM)
    else:
        a, b = p - along * min(room / 2 - 0.01, 0.13) - into * 0.10, p + along * min(room / 2 - 0.01, 0.13) + into * 0.11
        lo, hi = [min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)]
        hi[2] = lo[2] + 0.2
        kind = r.choice(['box_linen', 'kraft', 'book_black'])
        L.box('file_box', lo, (hi[0], hi[1], hi[2] - 0.045), kind, ROOM, 0.002, 2)
        L.box('file_box_lid', [v - 0.0015 for v in lo[:2]] + [hi[2] - 0.0445], [v + 0.0015 for v in hi[:2]] + [hi[2]], kind, ROOM, 0.002, 2)
        q = p - into * 0.1005 + Vector((0, 0, 0.085))
        a, b = q - along * 0.034 - Vector((0, 0, 0.018)), q + along * 0.034 + Vector((0, 0, 0.018)) - into * 0.0012
        L.box('file_label', [min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)], 'paper', ROOM, 0)


def study_desk():
    """Blue-grey linoleum on a walnut case, open in front, along the window (10:35)."""
    x0, x1, y0, y1 = 13.70, PIER[0], 11.178, 11.80
    z = STUDY + 0.735
    lip = 0.012
    mid = [x0 + 0.03 + (x1 - x0 - 0.03) * k / 4 for k in range(1, 4)]
    low = z - 0.028 - 0.105
    boards('desk_case', [
        ((x0, y0, STUDY), (x0 + 0.03, y1, z), 'z'),  # the leg panel
        ((x0 + 0.0305, y1 - lip, z - 0.028), (x1, y1, z), 'x'),
        ((x0 + 0.0305, y0, z - 0.028), (x1, y1 - lip - 0.0003, z - 0.003), 'x'),
        ((x0 + 0.0305, y0, low - 0.018), (x1, y1 - 0.004, low), 'x'),
        ((x0 + 0.0305, y0, low), (x1, y0 + 0.012, z - 0.028), 'x'),
        *[((m - 0.009, y0 + 0.012, low), (m + 0.009, y1 - 0.006, z - 0.0283), 'y') for m in mid]], 'walnut_study', ROOM, 44)
    L.box('desk_top', (x0 + 0.0305, y0, z - 0.003), (x1, y1 - lip - 0.0003, z - 0.0002), 'linoleum_blue', ROOM, 0.0003)
    u, v = 15.14, 15.165
    L.boxes('desk_leg', [((u, y1 - 0.10, STUDY), (v, y1 - 0.075, low - 0.018)), ((u, y0 + 0.05, STUDY), (v, y0 + 0.075, low - 0.018)),
                         ((u, y0 + 0.075, STUDY + 0.06), (v, y1 - 0.10, STUDY + 0.085))], 'steel_black', ROOM, 0.0015)

    # In the open shelf: paper and folders in low piles.
    r = random.Random(9)
    edges = [x0 + 0.03, *mid, x1]
    for a, b in zip(edges, edges[1:]):
        x = b - 0.02
        while x - 0.32 > a:
            h = low + 0.0005
            for _ in range(r.randint(1, 4)):
                t = r.uniform(0.004, 0.02)
                if h + t > z - 0.045:
                    break
                dx, dy = r.uniform(0, 0.02), r.uniform(0.004, 0.03)
                L.box('desk_papers', (x - 0.30 + dx, y1 - 0.24 - dy, h), (x - dx, y1 - 0.012 - dy, h + t),
                      r.choice(['paper', 'paper', 'kraft', 'book_black', 'box_linen']), ROOM, 0.0006)
                h += t + 0.0004
            x -= r.uniform(0.33, 0.40)
    # On the top
    west, south = Vector((-1, 0, 0)), Vector((0, -1, 0))  # seen from the chair
    books = Books(77)
    books.pile(Vector((14.10, 11.46, z)), west, south, 3, 0.2, 'large')
    books.pile(Vector((16.52, 12.16, STUDY)), west, south, 11, 0.42, 'large')  # and some on the floor, as always
    books.done('desk_books', ROOM)
    page = {k: picture('sheet_' + k, 'sheet_%s.jpg' % k, 0.8) for k in 'ab'}
    for i, (x, y, turn, k) in enumerate([(15.42, 11.49, 172, 'a'), (15.46, 11.50, 184, 'b'), (14.42, 11.56, 190, 'b'), (14.40, 11.54, 168, 'a')]):
        sheet('desk_sheet', (0.21, 0.297), lying(x, y, z + 0.0002 + 0.0005 * (i % 2), turn), page[k], ROOM)
    L.box('notebook', (15.66, 11.40, z), (15.81, 11.61, z + 0.014), 'book_black', ROOM, 0.002, 2)
    L.cylinder('pen', (15.69, 11.44, z + 0.0185), (15.755, 11.565, z + 0.0185), 0.0042, 'steel_black', ROOM, 12)
    laptop((14.88, 11.47), z, 181)
    x, y = 15.28, 11.62
    lathe('mug', [(0.0005, 0), (0.034, 0), (0.040, 0.006), (0.041, 0.088), (0.0385, 0.090), (0.037, 0.086), (0.036, 0.012), (0.0005, 0.010)],
          (x, y, z), 'ceramic_white', ROOM)
    L.tube('mug_handle', [(x + 0.038, y, z + 0.07), (x + 0.066, y + 0.006, z + 0.068), (x + 0.064, y + 0.006, z + 0.028), (x + 0.038, y, z + 0.022)],
           0.0042, 'ceramic_white', ROOM, fillet=0.02)
    x, y = 15.98, 11.32
    lathe('pen_pot', [(0.0005, 0), (0.037, 0), (0.037, 0.10), (0.034, 0.10), (0.033, 0.006), (0.0005, 0.005)], (x, y, z), 'stoneware', ROOM)
    for i in range(7):
        a = i * 0.9 + 0.3
        p = (x + 0.018 * math.cos(a), y + 0.018 * math.sin(a), z + 0.008)
        q = (x + 0.030 * math.cos(a + .3), y + 0.030 * math.sin(a + .3), z + 0.163 + 0.008 * (i % 3))
        L.cylinder('pencil', p, q, 0.0034, ['brass', 'lacquer_green', 'steel_black', 'neighbour_red', 'walnut'][i % 5], ROOM, 6)


def laptop(at, z, turn):
    m = lying(*at, z, turn)
    bm = bmesh.new()
    w, d = 0.31, 0.215
    L.add_box(bm, (-w / 2, -d / 2, 0.002), (w / 2, d / 2, 0.013), 0.003, 0, 2, m)
    L.add_box(bm, (-0.05, -d / 2 + 0.012, 0.0125), (0.05, -d / 2 + 0.076, 0.0133), 0, 2, 1, m)
    for j in range(5):
        for i in range(14):
            x, y = -0.136 + i * 0.0194, -0.005 + j * 0.0182
            L.add_box(bm, (x, y, 0.0125), (x + 0.0168, y + 0.0158, 0.0142), 0.0005, 1, 1, m)
    tilt = m @ Matrix.Translation((0, d / 2 - 0.004, 0.013)) @ Matrix.Rotation(math.radians(-18), 4, 'X')
    L.add_box(bm, (-w / 2, 0.0, 0.0), (w / 2, 0.006, 0.208), 0.0025, 0, 2, tilt)
    L.add_box(bm, (-w / 2 + 0.003, -0.0006, 0.004), (w / 2 - 0.003, 0.0004, 0.205), 0, 1, 1, tilt)
    L.from_bmesh('laptop', bm, ['aluminium', 'plastic_black', 'cap_metal'], ROOM)
    up = tilt @ Matrix.Translation((0, -0.0008, 0.106)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    sheet('laptop_screen', (0.292, 0.1825), up, screen(), ROOM, 0.0003, 'plastic_black')


def screen():
    """The page on the laptop glows a little."""
    m = picture('screen_page', 'screen_page.jpg', 0.12)
    nodes = m.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    m.node_tree.links.new(next(n for n in nodes if n.type == 'TEX_IMAGE').outputs['Color'], shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = 0.35
    return m


def chair(at, turn):
    """A slim desk chair: one padded black shell between aluminium sides, on a star base. Looks along +y."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    line = L.round_corners([Vector(p) for p in ((0, .265, .415), (0, .225, .455), (0, .02, .468), (0, -.17, .452), (0, -.245, .50), (0, -.262, .70), (0, -.325, 1.0))], 0.09, steps=10)
    pts = []  # evenly spaced along the line
    for a, b in zip(line, line[1:]):
        n = max(1, round((b - a).length / 0.006))
        pts += [a.lerp(b, i / n) for i in range(n)]
    pts.append(line[-1])
    run, s = [0.0], 0.0
    for a, b in zip(pts, pts[1:]):
        s += (b - a).length
        run.append(s)
    bm = bmesh.new()
    across = [-1, -.97, -.9, -.6, -.2, .2, .6, .9, .97, 1]
    top, low = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = Vector((0, -d.z, d.y))  # towards the sitter
        if n.z < 0 and abs(d.y) > abs(d.z) or n.y < 0 and abs(d.z) >= abs(d.y):
            n = -n
        pad = abs(math.sin(math.pi * run[i] / s * 14)) ** 0.45
        end = min(1, (run[i] + .002) / .012, (s - run[i] + .002) / .012) ** 0.5
        rows = []
        for sign in (1, -1):
            row = []
            for x in across:
                h = (0.006 + 0.013 * pad * (1 - abs(x) ** 6)) * end
                row.append(bm.verts.new(m @ (p + Vector((x * 0.232, 0, 0)) + n * h * sign)))
            rows.append(row)
        top.append(rows[0])
        low.append(rows[1])
    for grid in (top, low):
        for a, b in zip(grid, grid[1:]):
            for i in range(len(across) - 1):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for k in (0, -1):
        for (a, b), (c, d) in zip(zip(top, top[1:]), zip(low, low[1:])):
            bm.faces.new((a[k], b[k], d[k], c[k]))
        for i in range(len(across) - 1):
            bm.faces.new((top[k][i], top[k][i + 1], low[k][i + 1], low[k][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    L.from_bmesh('chair_shell', bm, 'leather_black', ROOM, smooth=True)
    metal = 'aluminium'
    for x in (-0.243, 0.243):
        L.tube('chair_side', [m @ (p + Vector((x, 0, 0))) for p in pts[4:-3:4]], 0.0095, metal, ROOM)
        o = x * 1.10
        L.tube('chair_arm', [m @ Vector(p) for p in ((x, .10, .462), (o, .135, .66), (o, -.20, .675), (x, -.268, .72))], 0.0085, metal, ROOM, fillet=0.05)
        L.tube('chair_arm_pad', [m @ Vector(p) for p in ((o, .10, .6625), (o, -.165, .674))], 0.0145, 'plastic_black', ROOM)
    for y in (.09, -.12):
        L.tube('chair_cross', [m @ Vector((-0.243, y, .452)), m @ Vector((-.1, y * .6, .415)), m @ Vector((.1, y * .6, .415)), m @ Vector((0.243, y, .452))], 0.009, metal, ROOM, fillet=0.05)
    L.box('chair_tilt', (-0.07, -0.09, 0.385), (0.07, 0.09, 0.415), 'plastic_black', ROOM, 0.006, 2).matrix_world = m
    L.cylinder('chair_column', m @ Vector((0, 0, .20)), m @ Vector((0, 0, .386)), 0.014, 'chrome', ROOM)
    L.cylinder('chair_sleeve', m @ Vector((0, 0, .085)), m @ Vector((0, 0, .25)), 0.025, 'plastic_black', ROOM)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        q = lambda r, z, side=0: m @ Vector((r * math.cos(a) - side * math.sin(a), r * math.sin(a) + side * math.cos(a), z))
        L.cylinder('chair_foot', q(.015, .105), q(.30, .078), 0.021, metal, ROOM, 20, 0.0125)
        L.cylinder('caster_pin', q(.295, .05), q(.295, .085), 0.006, 'plastic_black', ROOM, 12)
        for side in (-1, 1):
            L.cylinder('caster', q(.300, .0275, side * .006), q(.300, .0275, side * .022), 0.0275, 'plastic_black', ROOM, 24)


def study_things():
    # Dark curtain drawn aside between window and pier.
    L.curtain('study_curtain', 'x', 11.235, (15.52, 16.56), (STUDY + 0.745, 2.43), 'linen_charcoal', ROOM, waves=10, depth=0.042, seed=6)
    L.box('curtain_track', (13.30, 11.215, 2.43), (16.58, 11.255, 2.452), 'steel_black', ROOM, 0.002)
    L.boxes('curtain_clips', [((x, 11.171, 2.436), (x + 0.03, 11.216, 2.448)) for x in (13.4, 14.9, 16.4)], 'steel_black', ROOM, 0.001)
    # The lamp is screwed to the desk's front edge and reaches over it; its light comes from its own bulb.
    lamp = L.place('desk_lamp_arm_01', (16.40, 11.795, STUDY + 0.735), ROOM, 165)
    bpy.context.view_layer.update()
    o = lamp.instance_collection.objects[0]
    bulb = [f.center for f in o.data.polygons if 'light' in o.data.materials[f.material_index].name]
    at = lamp.matrix_world @ o.matrix_world @ (sum(bulb, Vector()) / len(bulb))
    L.spot_light('desk_lamp', at + Vector((0, -0.025, -0.055)), 7, LAMPS, (0, -0.2, -1), 110, 0.6, WARM, 0.025)
    for glass in o.data.materials:
        if 'light' in glass.name:
            shader = next(n for n in glass.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Emission Color'].default_value = (*WARM, 1)
            shader.inputs['Emission Strength'].default_value = 12
    chair((14.86, 12.28, STUDY), 196)
    # An ink drawing beside the door.
    x, y, z, w, h = 12.841, 12.12, 1.62, 0.42, 0.607
    g = 0.014
    sheet('ink_drawing', (w, h), on_west_wall(x + 0.012, y, z), picture('art_ink_hills', 'ink_hills.jpg', 0.85), ROOM, 0.001)
    y0, y1, z0, z1 = y - w / 2, y + w / 2, z - h / 2, z + h / 2
    L.boxes('ink_frame', [((x, y0 - g, z0 - g), (x + 0.026, y0, z1 + g)), ((x, y1, z0 - g), (x + 0.026, y1 + g, z1 + g)),
                          ((x, y0, z0 - g), (x + 0.026, y1, z0)), ((x, y0, z1), (x + 0.026, y1, z1 + g)), ((x, y0, z0), (x + 0.0115, y1, z1))],
            'walnut_dark', ROOM, 0.001)
    # A library step in front of the north shelves.
    x, y, z = 16.72, 13.96, STUDY
    boards('library_step', [*[((a, y + b, z), (a + 0.022, y + c, z + h), 'z') for a in (x, x + 0.378) for b, c, h in ((0, 0.1998, 0.2145), (0.20, 0.40, 0.46))],
                            ((x - 0.01, y + 0.18, z + 0.46), (x + 0.41, y + 0.41, z + 0.484), 'x'),
                            ((x + 0.0225, y - 0.02, z + 0.215), (x + 0.3775, y + 0.20, z + 0.239), 'x'),
                            ((x + 0.0225, y + 0.36, z + 0.06), (x + 0.3775, y + 0.382, z + 0.459), 'x')], 'walnut_study', ROOM, 51)


# ---------------------------------------------------------------- lamps
def lamps():
    """Late morning: the windows do the work and the lamps only warm it."""
    c = L1_CEILING
    grain_of_the_stair()
    stair_cap_and_pane()
    daylight()
    # Entrance: one lamp close to the sliding leaf draws the cone of light the film shows.
    downlight(12.27, 12.35, c, 16, (0.10, 0, -1), 78, HOLD)
    downlight(11.28, 12.25, c, 5, where=HOLD, angle=95)
    downlight(9.30, 12.55, c, 4, angle=95)
    # Hall: along the way to the living room, and one on the painting.
    downlight(7.30, 12.65, c, 3, angle=95)
    downlight(6.35, 10.82, c, 5, (-0.80, 0, -1), 80, blend=1.0)
    downlight(6.00, 8.10, c, 2, angle=95)
    # Study
    for x in (14.2, 15.7):
        downlight(x, 13.3, c, 6, where=ROOM, angle=95)
    for y in (12.45, 13.75):
        downlight(16.95, y, c, 9, (0.62, 0, -1), 100, ROOM)
    # Stair
    downlight(7.45, 10.55, c, 3, where='L1/Stair', angle=90)
    downlight(7.45, 9.00, 3.60, 6, (-0.45, 0, -1), where='L1/Stair', angle=110)
    downlight(7.45, 5.75, L2_CEILING, 12, (0, -0.35, -1), where='L1/Stair', angle=110)


DAY = (0.985, 1.0, 0.88)  # cream on the film's walls: takes back the red that the oak floor throws at them


def daylight():
    """More of the windows' own soft light, just inside the glass, as in the living room."""
    for name, at, size, watts, to, *color in (
            ('study', (14.55, 11.26, 1.60), (2.0, 1.2), 11, (0, 1, 0.05)),
            ('entry', (11.43, 14.70, 1.48), (1.6, 1.6), 8, (0, -1, 0), (1.0, 0.94, 0.85)),  # no oak there, so no red to take back
            ('tall', (5.36, 13.20, 1.20), (1.1, 2.2), 4, (1, 0, 0)),
            ('sliding', (5.36, 8.05, 1.20), (3.0, 2.2), 8, (1, 0, 0)),
            ('stair', (7.46, 6.60, 5.85), (0.9, 2.2), 16, (-0.25, 0.2, -1))):
        o = L.area_light('window_fill_' + name, at, size, watts, LAMPS, color[0] if color else DAY, to)
        o.visible_glossy = False
    # The narrow court gets little of the sky at this hour: lifts the ribbed wall that the study and the stair look at.
    o = L.area_light('window_fill_court', (14.2, 10.55, 4.3), (6.0, 1.6), 45, LAMPS, (1.0, 0.98, 0.95), (0, -1, -0.45))
    o.visible_glossy = False


def stair_cap_and_pane():
    """The capping of the parapet in the oak of the rail that meets it (1:48), and for the window under the
    stair a glass that mirrors less: the film sees through it to the pale ribs of the court (0:57)."""
    cap = bpy.data.objects['well_cap']
    cap.data.materials[0] = mats.mat('entrance_rail')
    uv = cap.data.uv_layers['uv'].data
    for f in cap.data.polygons:
        for i in f.loop_indices:
            v = cap.data.vertices[cap.data.loops[i].vertex_index].co
            uv[i].uv = (v.x + v.z + 0.4, v.y)
    m = mats.mat('glass').copy()
    m.name = 'entrance_glass_stair'
    nodes, links = m.node_tree.nodes, m.node_tree.links
    fresnel = next(n for n in nodes if n.type == 'FRESNEL')
    mix = next(n for n in nodes if n.type == 'MIX_SHADER')
    less = nodes.new('ShaderNodeMath')
    less.operation = 'MULTIPLY'
    less.inputs[1].default_value = 0.25
    links.new(fresnel.outputs['Fac'], less.inputs[0])
    links.new(less.outputs[0], mix.inputs['Fac'])
    bpy.data.objects['w_stair_glass'].data.materials[0] = m


def grain_of_the_stair():
    """Treads and risers are cut along their length (1:10, 1:48): lays the veneer's grain along x."""
    r = random.Random(17)
    oak = mats.mat('entrance_tread')
    for o in bpy.data.objects:
        if o.name.startswith(('tread', 'riser')) and o.type == 'MESH':
            o.data.materials[0] = oak
            uv, ou, ov = o.data.uv_layers['uv'].data, r.uniform(0, 5), r.uniform(0, 5)
            for f in o.data.polygons:
                across = 2 if abs(f.normal.y) > 0.7 else 1
                for i in f.loop_indices:
                    v = o.data.vertices[o.data.loops[i].vertex_index].co
                    uv[i].uv = (v[across] + ou, v.x + ov)
