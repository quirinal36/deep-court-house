"""The 90 cm range cooker of the film's close-up (16:40): pressed steel hob with six burners under
cast iron grates, a vented upstand, eight knobs round a small display, oven and drawer."""
import math
import random

import bmesh
from mathutils import Matrix, Vector

from . import lib as L
from . import mats
from .kitchen_kit import W, along_y, bend, circle, done, frame, glove, lathe, loft, moved, plate, rrect, square, steps, sweep, towel

WIDE, DEEP, TOP = 0.890, 0.662, 0.900
COLS, ROWS = [0.170, 0.445, 0.720], [0.163, 0.430]  # burners
# Size of each burner by column and row: the big one stands in front on the right.
SIZE = {(0, 0): 1.15, (0, 1): 0.95, (1, 0): 0.9, (1, 1): 0.8, (2, 0): 1.35, (2, 1): 1.05}
BASE = TOP - 0.0105  # the pressed floor of the hob


def stove(wall, left):
    """Stands against x = wall with its left side at y = left. Local axes while building: x to
    the cook's right, y into the wall, z up."""
    here = frame((wall - DEEP, left, 0), (0, -1, 0))
    body(here)
    figures(here)
    knobs(here)
    hob(here)
    burners(here)
    grates(here)
    cloth = mats.picture('kit_towel', L.STUDIO / 'made' / 'kitchen' / 'towel.jpg', 0.92)
    towel('kit_towel', here @ Vector((0.60, -0.066, 0.708)), (0, 1, 0), 0.30, 0.36, 0.20, cloth, W, wall=0.034)
    # A pair of gloves beside it.
    for k, (x, swing) in enumerate(((0.190, 0.04), (0.302, -0.05))):
        glove('kit_glove%d' % k, here @ Vector((x, -0.066, 0.708)), -math.pi / 2, W, seed=k + 3, left=not k, swing=swing)


def body(here):
    w, d = WIDE, DEEP
    bm = bmesh.new()
    S, K, G, D, C = range(5)
    box = lambda lo, hi, i=S, bev=0.0015, seg=1: L.add_box(bm, lo, hi, bev, i, seg)
    box((0.004, 0.03, 0.115), (w - 0.004, d - 0.01, 0.862), K, 0)
    box((0.0, 0.022, 0.112), (0.0035, d - 0.012, 0.862))
    box((w - 0.0035, 0.022, 0.112), (w, d - 0.012, 0.862))
    box((0.002, -0.006, 0.757), (w - 0.002, 0.031, 0.863), S, 0.005, 3)  # control panel
    box((0.004, -0.004, 0.126), (w - 0.004, 0.031, 0.268), S, 0.004, 3)  # drawer
    box((0.03, 0.075, 0.0), (w - 0.03, 0.09, 0.114), K)
    box((w / 2 - 0.055, -0.0075, 0.783), (w / 2 + 0.055, 0.0, 0.838), D, 0.0012)  # display
    for x in (0.05, w - 0.05):
        for y in (0.06, d - 0.08):
            lathe(bm, [(0, 0), (0.021, 0), (0.021, 0.008), (0.015, 0.012), (0.015, 0.114), (0, 0.114)], (x, y, 0), index=C, sides=20)
    # Oven door: a pressed frame round black glass.
    s = set(bm.verts)
    plate(bm, rrect(0.004, 0.278, w - 0.004, 0.747, 0.005), [rrect(0.088, 0.345, w - 0.088, 0.640, 0.014)], 0, 0.030, S, ease=0.004)
    moved(bm, s, Matrix.Translation((0, 0.018, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    box((0.07, -0.0100, 0.33), (w - 0.07, 0.006, 0.655), G, 0)
    # Its bar handle on two posts.
    z, y = 0.708, -0.066
    l = w - 0.060
    lathe(bm, [(0, 0), (0.0095, 0), (0.0118, 0.002), (0.0118, l - 0.002), (0.0095, l), (0, l)], (0.03, y, z), (1, 0, 0), 24, C)
    for x in (0.075, w - 0.075):
        lathe(bm, [(0.0085, 0), (0.0085, 0.046), (0.013, 0.050), (0.013, 0.054)], (x, y, z), (0, 1, 0), 18, C)
    moved(bm, (), here)
    done('range_body', bm, ['kit_steel', 'kit_black', 'kit_oven_glass', 'kit_display', 'kit_chrome'], W)


def figures(here):
    """The time on the display, in seven-segment figures."""
    bm = bmesh.new()
    a, h, t = 0.0032, 0.0062, 0.0005
    bars = dict(a=(0, 2 * h, a, t), g=(0, h, a, t), d=(0, 0, a, t), f=(-a, 1.5 * h, t, h * 0.42), b=(a, 1.5 * h, t, h * 0.42),
                e=(-a, 0.5 * h, t, h * 0.42), c=(a, 0.5 * h, t, h * 0.42))
    for x, lit in ((-0.019, 'bc'), (-0.008, 'abged'), (0.008, 'bcfg'), (0.019, 'abcdef')):
        for q in lit:
            u, v, du, dv = bars[q]
            cx, cz = WIDE / 2 + x + u, 0.805 + v
            L.add_box(bm, (cx - du, -0.0078, cz - dv), (cx + du, -0.0074, cz + dv), 0)
    for v in (0.0035, 0.0089):  # the colon
        L.add_box(bm, (WIDE / 2 - 0.0007, -0.0078, 0.805 + v - 0.0007), (WIDE / 2 + 0.0007, -0.0074, 0.805 + v + 0.0007), 0)
    moved(bm, (), here)
    L.from_bmesh('range_figures', bm, 'kit_figures', W)


def knobs(here):
    """Black collar, bright barrel, a blade across it to turn it by, and printed marks."""
    bm = bmesh.new()
    rnd = random.Random(3)
    out = (0, -1, 0)
    for i in range(8):
        x = 0.075 + 0.073 * i if i < 4 else WIDE - 0.075 - 0.073 * (7 - i)
        z = 0.806
        at = (x, -0.006, z)
        lathe(bm, [(0.0215, 0), (0.0215, 0.003), (0.0205, 0.0045), (0.019, 0.0045), (0.0185, 0.013), (0.0165, 0.015), (0, 0.015)], at, out, 36, 1)
        lathe(bm, [(0.0125, 0.013), (0.0125, 0.034), (0.0115, 0.0365), (0, 0.0372)], at, out, 28, 0)
        s = set(bm.verts)
        L.add_box(bm, (-0.0032, -0.039, -0.017), (0.0032, -0.016, 0.0195), 0.002, 0, 2)
        moved(bm, s, Matrix.Translation(at) @ Matrix.Rotation(rnd.uniform(-0.02, 0.02), 4, 'Y'))
        for a in range(-60, 241, 30):  # a ring of settings
            t, r = math.radians(a), 0.0285
            s = set(bm.verts)
            L.add_box(bm, (-0.0004, -0.0001, -0.0012), (0.0004, 0.0002, 0.0012), 0, 1)
            moved(bm, s, Matrix.Translation((x + r * math.cos(t), -0.0061, z + r * math.sin(t))) @ Matrix.Rotation(math.pi / 2 - t, 4, 'Y'))
        if 0 < i < 7:  # which burner it turns
            for u in range(3):
                for v in range(2):
                    k = 0.0014 if u * 2 + v == i - 1 else 0.0006
                    cx, cz = x + (u - 1) * 0.005, z + 0.036 + (v - 0.5) * 0.005
                    L.add_box(bm, (cx - k, -0.0063, cz - k), (cx + k, -0.0058, cz + k), 0, 1)
    moved(bm, (), here)
    done('range_knobs', bm, ['kit_chrome', 'kit_black'], W)


def hob(here):
    """One pressed sheet with a raised rim, and the vented upstand behind it."""
    w, d, t = WIDE, DEEP, TOP
    bm = bmesh.new()
    loft(bm, steps(0, -0.008, w, d - 0.048, 0.010,
                   [(0.001, 0.8635), (0, 0.8645), (0, t - 0.007), (0.0009, t - 0.0035), (0.0035, t - 0.0009), (0.007, t), (0.017, t),
                    (0.0195, t - 0.001), (0.0285, t - 0.0095), (0.032, BASE)]))
    s = set(bm.verts)
    mid = lambda i: w / 2 + (i - 11.5) * 0.0135
    slots = [rrect(mid(i) - 0.0027, t + 0.032, mid(i) + 0.0027, t + 0.068, 0.0026, 4) for i in range(24)]
    plate(bm, rrect(0.001, t - 0.02, w - 0.001, t + 0.092, 0.002, 2), slots, 0, 0.0015)
    moved(bm, s, Matrix.Translation((0, d - 0.047, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    L.add_box(bm, (0.001, d - 0.0485, t + 0.0905), (w - 0.001, d - 0.001, t + 0.0925), 0.0008, 0)
    for x in (0.001, w - 0.0025):
        L.add_box(bm, (x, d - 0.047, t - 0.02), (x + 0.0015, d - 0.001, t + 0.091), 0.0004, 0)
    L.add_box(bm, (0.02, d - 0.030, t - 0.02), (w - 0.02, d - 0.028, t + 0.089), 0, 1)
    moved(bm, (), here)
    along_y(done('range_hob', bm, ['kit_steel_v', 'kit_black'], W, angle=50))


def burners(here):
    bm = bmesh.new()
    for (i, j), k in SIZE.items():
        x, y, z = at = (COLS[i], ROWS[j], BASE)
        dish = 0.052 + 0.022 * k
        lathe(bm, [(dish, 0.0002), (dish - 0.002, 0.0016), (dish - 0.006, 0.0018), (0.046 * k + 0.004, 0.0045), (0.037 * k, 0.0125), (0.036 * k, 0.0135),
                   (0.034 * k, 0.0138), (0.030 * k, 0.0138)], at, index=0, sides=56)
        # The ring the gas comes out of: teeth cut round it.
        teeth = 26 if k < 1.1 else 34
        outer, inner = 0.0360 * k, 0.0325 * k
        gear = []
        for q in range(teeth):
            for f, r in ((0.0, outer), (0.52, outer), (0.60, inner), (0.92, inner)):
                a = 2 * math.pi * (q + f) / teeth
                gear.append((x + r * math.cos(a), y + r * math.sin(a)))
        smooth = circle(x, y, outer, len(gear))
        loft(bm, [(smooth, z + 0.0135), (smooth, z + 0.0150), (gear, z + 0.0153), (gear, z + 0.0236), (smooth, z + 0.0239), (smooth, z + 0.0258),
                  (circle(x, y, outer * 0.97, len(gear)), z + 0.0268), (circle(x, y, outer * 0.6, len(gear)), z + 0.0268)], 1)
        lathe(bm, [(0.0325 * k, 0.0268), (0.0335 * k, 0.0274), (0.0335 * k, 0.0302), (0.0315 * k, 0.0322), (0.022 * k, 0.0336), (0, 0.0340)], at, index=2, sides=44)
        if k > 1.1:  # a second flame in the middle
            lathe(bm, [(0.0165, 0.0335), (0.0165, 0.0345), (0.0150, 0.0352), (0, 0.0354)], at, index=1, sides=32)
        # Spark plug and flame sensor beside it.
        a = 2.3 if i != 2 else 0.8
        for t, idx, h in ((a, 3, 0.021), (a + 0.42, 0, 0.0225)):
            r = 0.0415 * k
            lathe(bm, [(0.0034, 0.004), (0.0034, h - 0.006), (0.0022, h - 0.004), (0.0012, h), (0, h)],
                  (x + r * math.cos(t), y + r * math.sin(t), BASE), index=idx, sides=12)
    moved(bm, (), here)
    done('range_burners', bm, ['kit_spun', 'kit_crown', 'kit_enamel', 'ceramic_white'], W)


def grates(here):
    """Three cast iron frames side by side, two fields each."""
    bm = bmesh.new()
    top = TOP + 0.040
    y0, y1, h = 0.020, 0.586, 0.0075
    m = (ROWS[0] + ROWS[1]) / 2
    heavy, middle, light = square(0.017, 0.016, 0.0035), square(0.013, 0.014, 0.003), square(0.0085, 0.0125, 0.0028)
    for i, (a, b) in enumerate(((0.030, 0.3065), (0.3095, 0.5805), (0.5835, 0.860))):
        z = top - 0.0085
        sweep(bm, bend([(a + h, y0 + h, z), (b - h, y0 + h, z), (b - h, y1 - h, z), (a + h, y1 - h, z)], 0.010, 4, True), heavy, closed=True)
        sweep(bm, [(a + 0.012, m, top - 0.0075), (b - 0.012, m, top - 0.0075)], middle)
        for j in (0, 1):
            x, y, z = COLS[i], ROWS[j], top - 0.0068
            c, e = (y0 + 0.012, m - 0.005) if j == 0 else (m + 0.005, y1 - 0.012)
            # Bars are cast thinner towards the middle, over the flame.
            for p, q in (((x, c), (x, e)), ((a + 0.012, y), (b - 0.012, y))):
                pts = [Vector((*p, z)).lerp(Vector((*q, z)), t) for t in (0, 0.12, 0.3, 0.5, 0.7, 0.88, 1)]
                sweep(bm, pts, light, scale=[1.12, 1.0, 0.93, 0.9, 0.93, 1.0, 1.12])
        for x in (a + h, b - h):
            for y in (y0 + 0.035, m, y1 - 0.035):
                lathe(bm, [(0.0052, 0.0005), (0.0068, 0.004), (0.0078, 0.038), (0.0078, 0.041)], (x, y, BASE), sides=12)
    moved(bm, (), here)
    done('range_grates', bm, 'kit_iron', W)
