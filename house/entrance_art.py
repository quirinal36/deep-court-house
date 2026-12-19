"""Draws the pictures the entrance module hangs and prints: our own work, in code.

Blender has no PIL, so this runs with the ordinary Python and leaves its pictures in made/art/:
    python house/entrance_art.py [night_train] [spines] [sheets]
"""
import math
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ART = pathlib.Path(__file__).resolve().parents[1] / 'made' / 'art'


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def blend(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# ---------------------------------------------------------------- the painting: a night train under an alp
W, H, S = 1100, 1900, 3  # millimetres of canvas, and pixels per millimetre while drawing (2 in the end)

PALE = ['#e9ecd2', '#f3e7b3', '#f2c9b8', '#e7b3c4', '#bfe0d3', '#a9d3dd', '#cdbfe0', '#f0d58c', '#dfeee6', '#8fc7c9']
MEADOW = ['#c9d98a', '#a8cf95', '#8cc3a0', '#e6dd8e', '#7db7b4', '#b4c7dc', '#e9bfae', '#d8e3b2', '#6aa79b', '#c3aed0']
MID = ['#4f8fa3', '#3c7290', '#6fa9a6', '#8a86b8', '#b98fae', '#5f9c8a', '#d58f86', '#35648a', '#7fb6c0']
DARK = ['#14233f', '#1b3157', '#22406a', '#2b2a56', '#173a50', '#3a2f5c', '#0f1b33', '#1f4c5f', '#4a3560']
EMBER = ['#d4574a', '#e08a52', '#b23e55', '#e9a75f']
SKY = ['#0c1731', '#0f1d3c', '#122446', '#0e1a36', '#142a4d', '#101f44']


class Noise:
    """Smooth value noise over the plane."""

    def __init__(self, seed, cell):
        self.g = np.random.default_rng(seed).random((96, 96))
        self.c = cell

    def __call__(self, x, y):
        x, y = x / self.c + 20.3, y / self.c + 20.7
        i, j = int(math.floor(x)), int(math.floor(y))
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = lambda a, b: self.g[a % 96, b % 96]
        return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def ridge(points, rough=0, seed=0):
    """A skyline through points, broken up between them."""
    r = random.Random(seed)
    pts = [tuple(p) for p in points]
    for k in range(4):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            d = math.dist(a, b)
            m = ((a[0] + b[0]) / 2 + r.gauss(0, rough * d * 0.3), (a[1] + b[1]) / 2 + r.gauss(0, rough * d))
            out += [m, b] if d > 14 else [b]
        pts = out
    return pts


class Painting:
    def __init__(self):
        self.img = Image.new('RGB', (W * S, H * S), rgb('#0c1731'))
        self.r = random.Random(11)

    def layer(self, outline, angle, tone, size):
        """Fills an outline with flat facets that fit together like cut paper: every point takes the colour of
        the seed nearest to it, measured along and across the slope at that seed. size = (length, width) in mm;
        tone(x, y) -> the colours to pick from. Many facets have a fold: a lit and a shaded half."""
        r, g = self.r, np.random.default_rng(self.r.randrange(1 << 30))
        L_, W_ = size[0] * 0.85, size[1] * 1.25
        s = math.sqrt(L_ * W_)
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        x0, y0 = max(0, min(xs)), max(0, min(ys))
        x1, y1 = min(W, max(xs)), min(H, max(ys))
        R = min(5, math.ceil(L_ / s) + 1)
        ox, oy = x0 - (R + 1) * s, y0 - (R + 1) * s
        n, m = int((x1 - ox) / s) + R + 2, int((y1 - oy) / s) + R + 2
        sx = ox + (np.arange(n)[None, :] + g.uniform(0.02, 0.98, (m, n))) * s
        sy = oy + (np.arange(m)[:, None] + g.uniform(0.02, 0.98, (m, n))) * s
        one, two, along = np.zeros((m, n, 3), 'uint8'), np.zeros((m, n, 3), 'uint8'), np.zeros((m, n), 'float32')
        for j in range(m):
            for i in range(n):
                x, y = float(sx[j, i]), float(sy[j, i])
                colors = tone(x, y)
                c = rgb(r.choice(colors))
                f = r.uniform(0.96, 1.04)
                one[j, i] = [min(255, round(v * f)) for v in c]
                k = r.random()
                two[j, i] = one[j, i] if k < 0.5 else [round(v * 0.86) for v in one[j, i]] if k < 0.8 else rgb(r.choice(colors))
                along[j, i] = angle(x, y)
        co, si = np.cos(along).astype('float32'), np.sin(along).astype('float32')
        longer, wider = (g.uniform(0.7, 1.5, (m, n)) * L_).astype('float32'), (g.uniform(0.7, 1.4, (m, n)) * W_).astype('float32')
        fold = (g.uniform(-0.2, 0.2, (m, n)) * W_).astype('float32')
        sx, sy = sx.astype('float32'), sy.astype('float32')
        mask = Image.new('L', self.img.size, 0)
        ImageDraw.Draw(mask).polygon([(x * S, y * S) for x, y in outline], fill=255)
        mask = np.asarray(mask) > 0
        pic = np.array(self.img)
        for top in range(int(y0 * S), int(y1 * S), 240):
            yy, xx = np.nonzero(mask[top : top + 240])
            if not len(xx):
                continue
            yy += top
            x, y = (xx / S).astype('float32'), (yy / S).astype('float32')
            ci, cj = ((x - ox) / s).astype(int), ((y - oy) / s).astype(int)
            best, who, half = np.full(len(x), 1e9, 'float32'), np.zeros(len(x), int), np.zeros(len(x), bool)
            for dj in range(-R, R + 1):
                for di in range(-R, R + 1):
                    if di * di + dj * dj > (R + 0.6) ** 2:
                        continue
                    k = np.clip(cj + dj, 0, m - 1) * n + np.clip(ci + di, 0, n - 1)
                    dx, dy = x - sx.ravel()[k], y - sy.ravel()[k]
                    c_, s_ = co.ravel()[k], si.ravel()[k]
                    u, v = dx * c_ + dy * s_, dy * c_ - dx * s_
                    d = np.abs(u) / longer.ravel()[k] * 0.55 + np.abs(v) / wider.ravel()[k] + 0.35 * np.hypot(u / longer.ravel()[k], v / wider.ravel()[k])
                    near = d < best
                    best[near], who[near], half[near] = d[near], k[near], (v > fold.ravel()[k])[near]
            pic[yy, xx] = np.where(half[:, None], two.reshape(-1, 3)[who], one.reshape(-1, 3)[who])
        self.img = Image.fromarray(pic)


def night_train():
    p = Painting()
    r = p.r
    n1, n2, n3 = Noise(1, 90), Noise(2, 42), Noise(3, 210)
    floor = [(W + 60, H + 60), (-60, H + 60)]

    # Sky: broad, quiet facets, lighter towards the snow, then the stars in a drifting band.
    p.layer([(-60, -60), (W + 60, -60), (W + 60, 1100), (-60, 1100)], lambda x, y: -0.5 + 0.7 * n3(x, y),
            lambda x, y: SKY if y < 420 + 160 * n3(y, x) else ['#142a4d', '#1a3560', '#173058', '#213e6b'],
            (230, 70))
    d = ImageDraw.Draw(p.img)
    for i in range(1500):
        t = r.random()
        band = r.random() < 0.72
        x = r.uniform(0, W) if not band else 60 + t * 1060 + r.gauss(0, 70)
        y = r.uniform(0, 820) if not band else 560 - t * 520 + r.gauss(0, 85)
        if not 4 < x < W - 4 or y < 4:
            continue
        s = min(5.2, 0.8 + r.expovariate(1 / 1.0))
        c = blend(rgb(r.choice(['#f6efcf', '#fdf8e6', '#f3d98f', '#bfe0ee', '#f0c3b5'])), rgb('#1a3560'), r.uniform(0, 0.55))
        k = r.randint(5, 7)
        a0 = r.uniform(0, 6)
        d.polygon([((x + s * r.uniform(.75, 1.1) * math.cos(a0 + j * 6.283 / k)) * S,
                    (y + s * r.uniform(.75, 1.1) * math.sin(a0 + j * 6.283 / k)) * S) for j in range(k)], fill=c)

    # Far range, both sides of the peak.
    far = ridge([(-60, 760), (90, 690), (190, 735), (300, 660), (420, 720), (700, 700), (860, 610), (950, 650),
                 (1030, 590), (1160, 640)], 0.10, 4)
    p.layer(far + floor, lambda x, y: 1.0 + 0.9 * n1(x, y) + (0.5 if n2(x, y) > 0.5 else 0),
            lambda x, y: (MID + ['#e7b3c4', '#f2c9b8']) if n1(x * 1.3 + y * 0.8, y) > 0.46 else DARK[1:6], (95, 22))

    # The alp. Its crest runs down from the summit; light falls from the left, the right face is night.
    top = (655, 262)
    crest = lambda y: top[0] + 26 * math.sin((y - 262) / 70) + (y - 262) * 0.10
    alp = ridge([(-60, 1010), (70, 905), (170, 850), (265, 742), (330, 700), (430, 560), (500, 520), (575, 385), (622, 330),
                 top, (676, 292), (735, 420), (812, 520), (850, 600), (960, 720), (1040, 800), (1160, 860)], 0.07, 9)

    def fall(x, y):
        dx, dy = x - crest(y), max(40, y - top[1] + 90)
        a = math.atan2(dy, dx * (1.35 if dx < 0 else 1.2))
        return a + 0.75 * (n2(x, y) - 0.5) + 0.45 * (n1(y, x) - 0.5)

    def faces(x, y):
        dx, down = x - crest(y), y - top[1]
        cleft = n2(x * 1.5 + down * 0.45, y * 0.45)
        if dx > 6 + 46 * (n2(y * 0.9, 5) - 0.35):
            return DARK if cleft < 0.70 else DARK[2:4] + ['#3c7290', '#8a86b8', '#4f8fa3']
        if cleft > 0.66 or (down > 420 and cleft > 0.54):
            return DARK[1:] + MID[:2]
        if cleft > 0.55:
            return MID
        return PALE if n1(x, y) > 0.30 else PALE[3:7] + MID[2:5]

    p.layer(alp + floor, fall, faces, (105, 17))

    # A shoulder of rock on the left, then the great snowfield on the right.
    rock = ridge([(-60, 905), (60, 925), (180, 968), (330, 1015), (460, 1075), (640, 1120), (800, 1230), (1160, 1330)], 0.07, 12)
    snow = ridge([(300, 1060), (420, 985), (560, 955), (700, 905), (860, 900), (980, 868), (1160, 880)], 0.035, 21)
    p.layer(snow + floor, lambda x, y: 2.2 + 0.0006 * (x - 600) + 0.5 * (n1(x, y) - 0.5),
            lambda x, y: EMBER + DARK[:3] if abs(y - (1010 + 0.05 * x + 40 * n2(x, 3))) < 9 and n2(x, y) > 0.5
            else (PALE + ['#f3e7b3', '#f0d58c', '#f2c9b8'] if n1(x * 0.8, y * 0.8) > 0.33 else MID[2:5] + PALE[4:7]),
            (135, 26))
    p.layer(rock + floor, lambda x, y: 0.62 + 0.8 * (n1(x, y) - 0.5) + 0.5 * (n2(x, y) - 0.5),
            lambda x, y: DARK if n2(x * 0.9 - y * 0.8, (x + y) * 0.4) > 0.50 else
            (PALE[4:] + MID[:3] if n1(y, x) > 0.4 else MID + EMBER[:2]), (115, 19))

    # Firs standing on the rock: dark slivers, dusted with snow.
    d = ImageDraw.Draw(p.img)
    for i in range(120):
        x = r.uniform(0, 560) if i % 4 else r.uniform(600, 1090)
        y = 1120 + 0.34 * x + r.uniform(-60, 95)
        if x > 600:
            y = 1330 + r.uniform(0, 40) + 0.05 * (x - 600)
        h, w = r.uniform(34, 74), r.uniform(8, 14)
        for k in range(4):
            t = k / 4
            c = rgb(r.choice(DARK[:3] + ['#173a50', '#1f4c5f']))
            for s in (-1, 1):
                e = blend(c, rgb('#7fb6c0'), 0.30 if s < 0 else 0)
                d.polygon([(x * S, (y - h * (1 - t * 0.6)) * S), ((x + s * w * (0.35 + t * 0.8)) * S, (y - h * (0.62 - t * 0.62)) * S),
                           (x * S, (y - h * (0.70 - t * 0.62)) * S)], fill=e)

    # Meadows under snow, folding over one another towards the viewer.
    folds = [
        ([(-60, 1330), (120, 1290), (300, 1335), (480, 1400), (760, 1370), (950, 1330), (1160, 1345)], 0.35, 5),
        ([(-60, 1490), (160, 1440), (360, 1462), (620, 1500), (1160, 1500)], -0.3, 6),
        ([(-60, 1568), (220, 1580), (470, 1545), (760, 1552), (1160, 1500)], 0.5, 7),
        ([(-60, 1790), (260, 1745), (560, 1800), (840, 1740), (1160, 1780)], -0.35, 8),
    ]
    for i, (pts, lean, seed) in enumerate(folds):
        line = ridge(pts, 0.025, seed)
        m = Noise(30 + i, 120)
        p.layer(line + floor, lambda x, y, m=m, lean=lean: lean + 1.5 * (m(x, y) - 0.5),
                lambda x, y, m=m, i=i: (MID[:4] + DARK[2:3] + ['#2f6f78'] if m(x * 1.1, y * 2.2) > 0.63 else
                                        (MEADOW if (i + (m(y, x) > 0.5)) % 2 else PALE + MEADOW[:4])),
                (150, 30))
        if i == 1:
            train(p, r)

    # Last, the snow that has begun to fall.
    d = ImageDraw.Draw(p.img)
    for i in range(420):
        x, y = r.uniform(5, W - 5), 900 + abs(r.gauss(0, 330))
        if y > H - 5:
            continue
        s = min(5.5, 1.2 + r.expovariate(1 / 1.2))
        d.ellipse([(x - s) * S, (y - s * 1.1) * S, (x + s) * S, (y + s * 1.1) * S], fill=rgb(r.choice(['#fbf7e6', '#f6efcf', '#dfeee6'])))

    out = p.img.resize((W * 2, H * 2), Image.LANCZOS)
    # Flat paint, rolled on: a weave and the slightest unevenness.
    a = np.asarray(out).astype(np.float32)
    g = np.random.default_rng(3)
    grain = np.asarray(Image.fromarray((g.random((H * 2, W // 4)) * 255).astype('uint8')).resize((W * 2, H * 2), Image.BICUBIC), dtype=np.float32)
    yy, xx = np.mgrid[0 : H * 2, 0 : W * 2]
    weave = np.sin(xx * 2.1) * np.sin(yy * 2.1)
    a *= (1 + (grain - 127)[..., None] / 127 * 0.008 + weave[..., None] * 0.008)
    Image.fromarray(np.clip(a, 0, 255).astype('uint8')).save(ART / 'night_train.jpg', quality=93)


def train(p, r):
    """Three red cars on a stone viaduct, their windows lit."""
    d = ImageDraw.Draw(p.img)
    P = lambda *pts: [(x * S, y * S) for x, y in pts]
    deck = lambda x: 1478 - 0.055 * (x - 150)  # climbing gently to the right
    # Viaduct: piers with arches, in facets of shadow.
    d.polygon(P((-10, deck(-10)), (W, deck(W)), (W, deck(W) + 14), (-10, deck(-10) + 14)), fill=rgb('#2b2a56'))
    for i in range(17):
        x = 20 + i * 66
        y = deck(x) + 14
        for k, c in enumerate(['#8a86b8', '#4f8fa3', '#cdbfe0', '#35648a']):
            d.polygon(P((x - 13 + k * 6.5, y - 2), (x - 6.5 + k * 6.5, y - 2), (x - 7 + k * 5.6, y + 112 - i * 1.5), (x - 13 + k * 5.6, y + 112 - i * 1.5)), fill=rgb(c))
        if i < 16:
            arch = [(x + 13 + 20 + 20 * math.cos(t * math.pi / 10), y + 24 - 22 * math.sin(t * math.pi / 10)) for t in range(11)]
            d.polygon(P((x + 11, y - 2), (x + 55, y - 2), (x + 55, y + 24), *arch, (x + 11, y + 24)), fill=rgb(['#4f8fa3', '#8a86b8', '#5f7fa8'][i % 3]))
    for x in range(0, W, 9):  # snow on the parapet
        if r.random() < 0.7:
            d.polygon(P((x, deck(x) - 1), (x + 12, deck(x) - 1), (x + 9, deck(x) + 3.5), (x + 2, deck(x) + 3)), fill=rgb('#f3ead0'))
    x = 300
    for car in range(3):
        l, h = 106, 38
        a, b = x, x + l
        y0, y1 = deck(a) - 5, deck(b) - 5
        nose = 13 if car == 2 else 0
        body = P((a, y0), (b, y1), (b, y1 - h * 0.55), (b - nose, y1 - h), (a, y0 - h))
        d.polygon(body, fill=rgb('#c8322f'))
        for k in range(7):  # facets in the paint
            u = a + l * k / 7.4
            d.polygon(P((u, y0 - 2 - 0.055 * (u - a)), (u + 18, y0 - 2 - 0.055 * (u - a)), (u + 10, y0 - 14 - 0.055 * (u - a))),
                      fill=rgb(r.choice(['#a82230', '#e0523c', '#b92a33', '#d8412f'])))
        d.polygon(P((a + 1, y0 - h), (b - nose, y1 - h), (b - nose - 3, y1 - h - 6), (a + 5, y0 - h - 6)), fill=rgb('#f1ebdc'))
        d.polygon(P((a, y0), (b, y1), (b - 2, y1 + 6), (a + 2, y0 + 6)), fill=rgb('#141c33'))
        for k in range(5):  # windows
            u = a + 7 + k * 18.6
            if u + 14 > b - nose + 2:
                continue
            v = y0 - 0.055 * (u - a)
            d.polygon(P((u, v - 18), (u + 14, v - 19), (u + 14, v - 32.5), (u, v - 31.7)), fill=rgb('#3a1420'))
            d.polygon(P((u + 1.3, v - 19.3), (u + 12.7, v - 20.2), (u + 12.7, v - 31.2), (u + 1.3, v - 30.4)),
                      fill=rgb(r.choice(['#ffd983', '#ffe7a8', '#f9c765', '#fff0c4'])))
        x = b + 6
    # Its lamp on the snow ahead.
    d.polygon(P((x - 4, deck(x) - 24), (x + 96, deck(x) - 40), (x + 100, deck(x) - 6)), fill=blend(rgb('#f3e7b3'), rgb('#a9d3dd'), 0.35))
    d.ellipse([(x - 12) * S, (deck(x) - 24) * S, (x - 3) * S, (deck(x) - 15) * S], fill=rgb('#fff6d2'))


# ---------------------------------------------------------------- book spines
# (width of a column in pixels, how many): pamphlets, paperbacks, thick volumes.
COLUMNS = [48] * 24 + [64] * 24 + [128] * 11
ROWS, TALL = 4, 512
COVERS = ['#e9e4d6'] * 11 + ['#f1eee6'] * 9 + ['#d8cfb9'] * 7 + ['#9e2a25'] * 5 + ['#b8352c'] * 4 + ['#7c1f22'] * 3 + ['#1c1d20'] * 6 + [
    '#26303c', '#1f3a56', '#2f5673', '#5b7f95', '#213b4a', '#34506b', '#9fb3bb', '#d9a441', '#c9892f', '#d5b86a', '#3f5a41', '#5d7352',
    '#8a9a74', '#2c4a44', '#c56a35', '#b55a3c', '#6d4a34', '#8c6b4a', '#a58b68', '#4a3327', '#77787a', '#a9a8a3', '#54575b', '#c4a79a',
    '#8f5560', '#4b3a55']


def glyph(d, r, x, y, s, fill, w):
    """A made-up syllable: a few strokes in a square, nothing that can be read."""
    for _ in range(r.randint(1, 2)):
        v = y + r.choice([0.08, 0.3, 0.55]) * s
        d.line([(x + 0.05 * s, v), (x + r.uniform(0.5, 0.95) * s, v)], fill=fill, width=w)
    u = x + r.choice([0.15, 0.45, 0.8]) * s
    d.line([(u, y + r.uniform(0, 0.3) * s), (u, y + r.uniform(0.6, 0.95) * s)], fill=fill, width=w)
    if r.random() < 0.55:
        a = r.uniform(0.28, 0.4) * s
        cx, cy = x + r.uniform(0.3, 0.6) * s, y + 0.74 * s
        d.ellipse([cx - a / 2, cy - a / 2, cx + a / 2, cy + a / 2], outline=fill, width=w)
    if r.random() < 0.6:
        d.line([(x + 0.1 * s, y + 0.92 * s), (x + 0.9 * s, y + 0.92 * s)], fill=fill, width=w)


def luma(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def spine(r, w, h):
    base = blend(rgb(r.choice(COVERS)), rgb(r.choice(['#d8c8a4', '#3a332b'])), r.uniform(0, 0.16))
    if luma(base) < 170:  # nothing stays as bright as it was printed
        base = blend(base, rgb('#6f685e'), r.uniform(0.10, 0.34))
    k = 3
    im = Image.new('RGB', (w * k, h * k), base)
    d = ImageDraw.Draw(im)
    W_, H_ = w * k, h * k
    dark = luma(base) < 120
    ink = rgb(r.choice(['#ece3cd', '#d9bc77', '#f4f1ea', '#c9b48c'] if dark else ['#1d1b1a', '#23282f', '#7d2320', '#27405a', '#3b3026']))
    accent = rgb(r.choice(COVERS + ['#c8302a', '#d9a441', '#2f5673']))
    style = r.random()
    if style < 0.22:  # a coloured head or foot
        t = r.uniform(0.12, 0.4)
        d.rectangle([0, 0, W_, H_ * t] if r.random() < 0.5 else [0, H_ * (1 - t), W_, H_], fill=accent)
    elif style < 0.42:  # cloth binding with gilt rules
        for v in (0.06, 0.085, 0.30, 0.86, 0.94):
            d.rectangle([0, H_ * v, W_, H_ * v + r.choice([3, 5, 9])], fill=ink)
    elif style < 0.54:  # title panel
        d.rectangle([0, H_ * 0.12, W_, H_ * 0.52], fill=accent)
        ink = rgb('#f1ead8') if luma(accent) < 120 else rgb('#1f1d1c')
    elif style < 0.56:
        for v in range(0, H_, H_ // 18):
            d.rectangle([0, v, W_, v + H_ // 60], fill=blend(base, accent, 0.5))
    s = min(W_ * r.uniform(0.42, 0.62), H_ * 0.075)
    x, y = (W_ - s) / 2, H_ * r.uniform(0.10, 0.18)
    pen = max(3, round(s * r.choice([0.09, 0.12, 0.16])))
    for _ in range(r.randint(3, 8)):
        if y > H_ * 0.62:
            break
        glyph(d, r, x, y, s * 0.92, ink, pen)
        y += s * (1.1 if r.random() < 0.85 else 1.6)
    if r.random() < 0.8:
        s2 = s * 0.5
        y = max(y + s, H_ * 0.68)
        for _ in range(r.randint(2, 4)):
            glyph(d, r, (W_ - s2) / 2, y, s2 * 0.9, ink, max(2, pen // 2))
            y += s2 * 1.15
    m = W_ * 0.14
    d.ellipse([W_ / 2 - m, H_ * 0.915 - m, W_ / 2 + m, H_ * 0.915 + m], outline=ink, width=4) if r.random() < 0.5 else \
        d.rectangle([W_ / 2 - m, H_ * 0.92 - m / 2, W_ / 2 + m, H_ * 0.92 + m / 2], fill=ink)
    im = im.resize((w, h), Image.LANCZOS)
    # Handling: rubbed head and foot, a spine faded by the light, a crease or two on paperbacks.
    a = np.asarray(im).astype(np.float32)
    g = np.random.default_rng(r.randrange(10**6))
    v = np.linspace(0, 1, h)[:, None, None]
    rub = np.exp(-v * 60) + np.exp(-(1 - v) * 60)
    speck = np.asarray(Image.fromarray((g.random((h // 4, max(2, w // 4))) * 255).astype('uint8')).resize((w, h), Image.BICUBIC), dtype=np.float32)[..., None] / 255
    a = a + (np.array([206, 196, 176]) - a) * np.clip(rub * speck * 0.45, 0, 0.4)
    a *= 0.95 + 0.10 * speck
    for _ in range(r.choice([0, 0, 1, 2])):
        u = r.randrange(3, w - 3)
        a[:, u : u + 1] = a[:, u : u + 1] * 0.75 + 55
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def cover(r, w, h):
    """A front, for the few books that lie or stand face out."""
    k = 2
    base = rgb(r.choice(COVERS))
    im = Image.new('RGB', (w * k, h * k), base)
    d = ImageDraw.Draw(im)
    ink = rgb('#f1ead8') if luma(base) < 120 else rgb('#23211f')
    kind = r.randrange(4)
    if kind == 0:
        for i in range(7):
            c = blend(base, rgb(r.choice(COVERS)), 0.8)
            y = h * k * (0.45 + i * 0.08)
            d.polygon([(0, y), *[(w * k * t / 6, y + r.uniform(-34, 34)) for t in range(1, 6)], (w * k, y), (w * k, h * k), (0, h * k)], fill=c)
    elif kind == 1:
        m = w * k * 0.3
        d.ellipse([w * k / 2 - m, h * k * 0.6 - m, w * k / 2 + m, h * k * 0.6 + m], fill=rgb(r.choice(COVERS)))
    elif kind == 2:
        d.rectangle([w * k * 0.12, h * k * 0.4, w * k * 0.88, h * k * 0.85], fill=rgb(r.choice(COVERS)))
    else:
        for i in range(9):
            d.rectangle([w * k * (0.1 + i * 0.09), h * k * r.uniform(0.4, 0.7), w * k * (0.15 + i * 0.09), h * k * 0.86], fill=rgb(r.choice(COVERS)))
    s = w * k * 0.13
    for i in range(r.randint(3, 6)):
        glyph(d, r, w * k * 0.1 + i * s * 1.08, h * k * 0.1, s * 0.9, ink, 8)
    for i in range(r.randint(4, 8)):
        glyph(d, r, w * k * 0.1 + i * s * 0.55, h * k * 0.22, s * 0.45, ink, 4)
    return im.resize((w, h), Image.LANCZOS)


def spines():
    r = random.Random(5)
    sheet = Image.new('RGB', (4096, 2560))
    for j in range(ROWS):
        x = 0
        for w in COLUMNS:
            sheet.paste(spine(r, w, TALL), (x, j * TALL))
            x += w
    for i in range(12):
        sheet.paste(cover(r, 341, TALL), (i * 341, ROWS * TALL))
    sheet.save(ART / 'book_spines.jpg', quality=92)


# ---------------------------------------------------------------- papers on the desk, a screen, an ink drawing
def lines(d, r, x, y, w, rows, gap, size, ink):
    for j in range(rows):
        u = x + (size * 2 if r.random() < 0.15 else 0)
        end = x + w * (r.uniform(0.3, 0.8) if r.random() < 0.18 else 1)
        while u < end:
            n = r.randint(2, 5)
            for _ in range(n):
                if u + size > end:
                    break
                glyph(d, r, u, y + j * gap, size, ink, max(1, size // 9))
                u += size * 1.08
            u += size * 0.55


def sheets():
    r = random.Random(8)
    for name in 'ab':
        im = Image.new('RGB', (1240, 1754), rgb('#f4f1e8'))
        d = ImageDraw.Draw(im)
        lines(d, r, 150, 150, 700, 1, 60, 46, rgb('#26241f'))
        lines(d, r, 150, 290, 940, 11, 44, 24, rgb('#3a3833'))
        if name == 'a':
            d.rectangle([150, 830, 640, 1180], outline=rgb('#55524b'), width=3)
            for i in range(9):
                h = r.uniform(60, 290)
                d.rectangle([185 + i * 49, 1160 - h, 215 + i * 49, 1160], fill=rgb(r.choice(['#8c8a82', '#5f6f7c', '#a7563f'])))
            lines(d, r, 690, 830, 400, 8, 44, 24, rgb('#3a3833'))
            lines(d, r, 150, 1250, 940, 8, 44, 24, rgb('#3a3833'))
        else:
            lines(d, r, 150, 830, 940, 17, 44, 24, rgb('#3a3833'))
            for _ in range(4):  # somebody's pencil
                y = r.choice(range(330, 1500, 44))
                x = r.uniform(150, 600)
                d.line([(x + i * 12, y + 3 * math.sin(i)) for i in range(r.randint(18, 34))], fill=rgb('#b5483a'), width=4)
        im.save(ART / ('sheet_%s.jpg' % name), quality=90)
    # An editor with a page open, calm and a little dim.
    im = Image.new('RGB', (1600, 1000), rgb('#c9ccce'))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1600, 54], fill=rgb('#e6e6e4'))
    for i in range(6):
        d.rectangle([30 + i * 92, 20, 30 + i * 92 + r.randint(34, 66), 34], fill=rgb('#8d9092'))
    d.rectangle([0, 54, 250, 1000], fill=rgb('#dcdddc'))
    for i in range(15):
        d.rectangle([30, 92 + i * 46, 30 + r.randint(80, 180), 104 + i * 46], fill=rgb('#a3a6a8'))
    d.rectangle([420, 100, 1430, 1000], fill=rgb('#fbfaf7'))
    lines(d, r, 520, 170, 620, 1, 50, 40, rgb('#26241f'))
    lines(d, r, 520, 270, 810, 17, 42, 22, rgb('#45433e'))
    im.save(ART / 'screen_page.jpg', quality=92)
    ink()


def ink():
    """A small ink wash for the study: hills in mist, one moon."""
    w, h = 900, 1300
    g = np.random.default_rng(4)
    paper = np.array([236, 228, 208], dtype=np.float32) + g.normal(0, 2.2, (h, w, 1))
    out = paper.copy()
    xs = np.arange(w)
    yy = np.arange(h)[:, None]
    for i, (y0, amp, tone) in enumerate([(560, 120, 0.20), (690, 150, 0.36), (850, 110, 0.62), (1010, 60, 0.86)]):
        top = np.full(w, float(y0))
        for o in range(6):
            f = 2**o
            k = np.interp(xs / w * 5 * f, np.arange(5 * f + 2), g.normal(0, 1, 5 * f + 2))
            top += k * amp / f**0.95
        depth = yy - top[None, :]
        wash = np.where(depth > 0, np.exp(-np.clip(depth, 0, None) / (70 + 30 * i)), 0) * tone
        wash *= np.clip(depth / 3, 0, 1)
        streak = np.asarray(Image.fromarray((g.random((h // 6, w // 30)) * 255).astype('uint8')).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
        wash *= 0.6 + 0.7 * streak
        out = out * (1 - wash[..., None]) + np.array([34, 38, 44]) * wash[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    d.ellipse([610, 190, 720, 300], fill=(196, 74, 52))
    im.filter(ImageFilter.GaussianBlur(0.8)).save(ART / 'ink_hills.jpg', quality=92)


if __name__ == '__main__':
    ART.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ['night_train', 'spines', 'sheets']:
        globals()[name]()
        print('drew', name)
