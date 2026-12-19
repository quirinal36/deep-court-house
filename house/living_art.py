"""Draws the pictures the living room needs, all our own: the mountain painting, three book covers, the
render of the light well, and the leaf and the cane of the big plant. Run once with any Python that has numpy and PIL:

  python house/living_art.py
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

MADE = pathlib.Path(__file__).resolve().parents[1] / 'made'


def hexes(s):
    return [tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) for h in s.split()]


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def leaf(draw, x, y, ang, length, width, bend, fill):
    """One brush facet: a curved blade, pointed at both ends."""
    n = 10
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        a = ang + bend * (t - 0.5)
        px = x + math.cos(a) * length * (t - 0.5)
        py = y + math.sin(a) * length * (t - 0.5)
        s = width * math.sin(math.pi * t) ** 0.8 / 2
        left.append((px - math.sin(a) * s, py + math.cos(a) * s))
        right.append((px + math.sin(a) * s, py - math.cos(a) * s))
    draw.polygon(left + right[::-1], fill=fill)


def field(g, h, w, rows, cols):
    """Slow, smooth variation, -1..1."""
    n = Image.fromarray((g.random((rows, cols)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(n, dtype=np.float32) / 127.5 - 1


def painting():
    """One long massif under a red evening, its snow folded in blue and rose; below it broad
    hills that lie over one another like cloth. Painted from far to near in curved strokes that
    follow the fall of the ground, the colours in masses, not in confetti."""
    W, H = 2460, 1980
    rnd = random.Random(23)
    g = np.random.default_rng(23)
    img = Image.new('RGB', (W, H), '#d5341f')
    d = ImageDraw.Draw(img)
    sky = hexes('c4281c d23420 dc4226 e5532d d93a22')
    for i in range(420):
        y = rnd.uniform(-20, H * 0.42)
        k = max(0, min(4, int(1.2 + 2.6 * y / (H * 0.4) + rnd.gauss(0, 0.6))))
        leaf(d, rnd.uniform(0, W), y, rnd.gauss(-0.05, 0.03), rnd.uniform(500, 1300), rnd.uniform(20, 60), rnd.gauss(0, 0.08), sky[k])

    def outline(points, rough):
        line = [(x * W, y * H) for x, y in points]
        for step in range(6):
            more = []
            for (x0, y0), (x1, y1) in zip(line, line[1:]):
                more += [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + rnd.uniform(-1, 1) * rough * abs(x1 - x0))]
            line = more + [line[-1]]
        x, y = zip(*line)
        return np.interp(np.arange(W), x, y)

    def land(top, tones, depth, strokes, size, fall, swing, seed, steps=1.0):
        """One range. tones: from lit to shaded; fall: how steeply the strokes run; swing: how much they turn."""
        nonlocal img
        ok = np.random.default_rng(seed)
        mass, turn, streak = field(ok, H, W, 5, 7), field(ok, H, W, 4, 6), field(ok, H, W, 9, 26)
        slope = np.gradient(np.convolve(np.pad(top, 60, mode='edge'), np.ones(121) / 121, mode='valid'))
        poly = [(x, top[x]) for x in range(0, W, 2)] + [(W, H), (0, H)]
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=255)
        over = Image.new('RGB', (W, H), '#%02x%02x%02x' % tones[len(tones) // 2])
        od = ImageDraw.Draw(over)
        n = len(tones)
        for s in range(strokes):
            late = s / strokes
            x, t = rnd.uniform(-60, W + 60), rnd.random()
            xi = int(min(W - 1, max(0, x)))
            y = top[xi] + t * depth * H
            yi = int(min(H - 1, max(0, y)))
            side = slope[xi]  # ground falling to the right lies in shade
            v = 0.46 + 0.42 * steps * mass[yi, xi] + 0.28 * np.clip(side * 1.6, -1, 1) * (1 - t) + 0.16 * streak[yi, xi] + rnd.gauss(0, 0.05)
            k = max(0.0, min(n - 1.001, v * n))
            c = mix(tones[int(k)], tones[min(n - 1, int(k) + 1)], round((k % 1) * 3) / 3)
            ang = math.atan(side * (1 - t)) + fall * (1 if side > 0 else -1) * (1 - 0.6 * t) + swing * turn[yi, xi] + rnd.gauss(0, 0.06)
            k = size * (1.35 - 0.75 * late)
            leaf(od, x, y, ang, rnd.uniform(220, 520) * k, rnd.uniform(26, 60) * k, rnd.gauss(0, 0.35) + 0.4 * turn[yi, xi], c)
        img.paste(over, (0, 0), mask)

    snow = hexes('f3efe6 e6e9ee c3d8ea 8fb9db 5a8dc4 2f62a6 23427f 1b2a5c 2a1f4e')
    rose = hexes('f6e6da f2cdbf ec9f95 df6b63 c73a44 a12443 6f1d46 3c1c4a 1f2450')
    ice = hexes('f2f1ea dcebe8 b5dad8 7fbcc2 4495a6 23708c 1c4f74 1b3560')
    sand = hexes('f7ecd9 f5d3a8 f0ac78 e67f55 d4543f ab3345 6c2348')
    land(outline([(-0.05, 0.17), (0.07, 0.125), (0.17, 0.055), (0.235, 0.085), (0.33, 0.185), (0.43, 0.235), (0.52, 0.20), (0.60, 0.215), (0.70, 0.135),
                  (0.78, 0.095), (0.86, 0.14), (0.95, 0.115), (1.05, 0.17)], 0.16), snow, 0.36, 2600, 0.62, 0.62, 0.35, 1)
    land(outline([(-0.05, 0.25), (0.10, 0.20), (0.22, 0.27), (0.40, 0.335), (0.58, 0.345), (0.76, 0.29), (0.90, 0.265), (1.05, 0.31)], 0.07),
         rose[1:] , 0.26, 1500, 0.70, 0.40, 0.4, 2)
    land(outline([(-0.05, 0.385), (0.15, 0.36), (0.34, 0.405), (0.55, 0.435), (0.75, 0.40), (1.05, 0.43)], 0.025), snow[1:], 0.24, 1100, 0.85, 0.16, 0.3, 3)
    land(outline([(-0.05, 0.50), (0.20, 0.515), (0.42, 0.475), (0.62, 0.50), (0.82, 0.535), (1.05, 0.50)], 0.012), rose, 0.22, 800, 1.0, 0.08, 0.25, 4, 1.1)
    land(outline([(-0.05, 0.585), (0.18, 0.56), (0.45, 0.615), (0.70, 0.585), (1.05, 0.625)], 0.008), ice, 0.24, 700, 1.15, 0.05, 0.22, 5, 1.1)
    land(outline([(-0.05, 0.71), (0.25, 0.69), (0.50, 0.665), (0.75, 0.715), (1.05, 0.68)], 0.006), snow[:7], 0.22, 560, 1.3, 0.04, 0.2, 6)
    land(outline([(-0.05, 0.80), (0.30, 0.83), (0.62, 0.775), (0.85, 0.80), (1.05, 0.85)], 0.004), sand, 0.24, 460, 1.4, 0.03, 0.2, 7)
    land(outline([(-0.05, 0.93), (0.30, 0.95), (0.60, 0.915), (1.05, 0.90)], 0.004), ice[:6], 0.16, 260, 1.4, 0.03, 0.15, 8)
    # The hand: paint drags along the strokes, and the weave of the canvas shows faintly.
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    a = np.asarray(img, dtype=np.float32)
    drag = Image.fromarray((g.random((H, W // 14)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    a = a * (1 + (np.asarray(drag, dtype=np.float32)[..., None] / 255 - 0.5) * 0.10)
    weave = np.sin(np.arange(W) * 0.9)[None, :] * np.sin(np.arange(H) * 0.9)[:, None]
    a *= 1 + weave[..., None] * 0.018
    # Pigment, not light: pull the brightest and most saturated colours in a little.
    grey = a.mean(axis=2, keepdims=True)
    a = grey + (a - grey) * 0.92
    a = 12 + a * 0.89
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1640, 1320), Image.LANCZOS).save(MADE / 'art' / 'living_mountains.png')


def render_map():
    """Render sprayed on and pressed flat with a steel float before it set: the ridges are smeared to
    one level and only the hollows between them stay open and rough. 2.4 m per repeat, seamless."""
    n, span = 2048, 2.4
    g = np.random.default_rng(44)
    fy, fx = np.meshgrid(np.fft.fftfreq(n, span / n), np.fft.rfftfreq(n, span / n), indexing='ij')

    def band(lo, hi, stretch=1.0, power=0.0):
        """Noise whose features lie between 1/hi and 1/lo metres; stretch lengthens them along x."""
        f = np.hypot(fx * stretch, fy / stretch) + 1e-9
        keep = np.exp(-np.maximum(0, np.log(lo / f)) ** 2 * 3) * np.exp(-np.maximum(0, np.log(f / hi)) ** 2 * 3) * f ** -power
        keep[0, 0] = 0
        v = np.fft.irfft2(np.fft.rfft2(g.standard_normal((n, n))) * keep, (n, n))
        return (v / v.std()).astype(np.float32)

    lumps = band(22, 60, 1.35) + 0.35 * band(70, 160)
    cover = 0.16 * band(3.0, 9.0)  # more and less thoroughly floated; larger patches would look like stains
    hollow = np.clip(-(lumps + 0.95 + cover), 0, 1.5)  # 0 on the floated plane
    hollow = hollow / (hollow + 0.35)
    grain = band(150, 500)
    sweep_marks = band(2.5, 9, 2.2) * 0.5 + band(30, 90, 3.0) * 0.12
    height = -hollow * 2.6 * (1 + 0.25 * grain) + 0.10 * grain * (1 - hollow) + 0.55 * sweep_marks
    tone = 208 * (1 - 0.17 * hollow + 0.005 * band(1.0, 6.0) + 0.010 * grain)
    rough = 0.45 + 0.40 * hollow + 0.06 * sweep_marks
    f = MADE / 'living_render'
    f.mkdir(exist_ok=True)
    rgb = np.dstack((tone, tone * 0.985, tone * 0.955))
    gy, gx = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2, (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    k = np.dstack((-gx, gy, np.ones_like(height)))
    k /= np.linalg.norm(k, axis=2, keepdims=True)
    for name, v in (('diff', rgb), ('rough', rough * 255), ('nor_gl', (k * 0.5 + 0.5) * 255)):
        Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(f / ('living_render_%s_2k.jpg' % name), quality=92)


def covers():
    rnd = random.Random(4)
    for name, ground, inks in (('a', '#d9d2c3', '9a3b26 23395b c8a24a'), ('b', '#2c3a36', 'd8d2c2 b5653a 6f8a7c'), ('c', '#e9e6df', '1c1c1e 8c8a84 c4512d')):
        W, H = 720, 900
        img = Image.new('RGB', (W * 2, H * 2), ground)
        d = ImageDraw.Draw(img)
        inks = hexes(inks)
        if name == 'a':
            for i in range(7):
                d.arc((300 + i * 60, 420 + i * 60, 1240 - i * 60, 1360 - i * 60), 180 - i * 12, 360, fill=inks[i % 3], width=44)
        elif name == 'b':
            for i in range(9):
                x = 180 + i * 125
                d.rectangle((x, 380 + 90 * abs(i - 4), x + 60, 1420), fill=inks[i % 3])
        else:
            d.ellipse((380, 430, 1060, 1110), fill=inks[0])
            d.rectangle((380, 770, 1060, 1130), fill=ground)
            d.rectangle((380, 830, 1060, 850), fill=inks[2])
        img = img.resize((W, H), Image.LANCZOS)
        a = np.asarray(img, dtype=np.float32) * (1 + (np.random.default_rng(rnd.randrange(99)).random((H, W, 1)) - 0.5) * 0.03)
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(MADE / 'art' / ('living_book_%s.png' % name))


def smooth_noise(g, h, w, rows, cols):
    n = Image.fromarray((g.random((rows, cols)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(n, dtype=np.float32) / 255 - 0.5


def normal_map(height, strength):
    gy, gx = np.gradient(height)
    n = np.dstack((-gx * strength, gy * strength, np.ones_like(height)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


def save_scan(name, diff, rough, height, strength):
    """Kept like a downloaded scan, so that mats.SCANS can use it."""
    f = MADE / name
    f.mkdir(exist_ok=True)
    Image.fromarray(np.clip(diff, 0, 255).astype(np.uint8)).save(f / (name + '_diff_1k.png'))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(f / (name + '_rough_1k.png'))
    Image.fromarray(normal_map(height, strength)).save(f / (name + '_nor_gl_1k.png'))


def plant():
    g = np.random.default_rng(8)
    W, H = 256, 1024  # a leaf: u across, v from its foot to the tip
    u = np.abs(np.linspace(-1, 1, W))[None, :]
    v = np.linspace(1, 0, H)[:, None]
    veins = smooth_noise(g, H, W, 3, 90) + 0.6 * smooth_noise(g, H, W, 8, 180)
    stripe = np.exp(-(u / 0.34) ** 4) * (0.75 + 0.5 * smooth_noise(g, H, W, 4, 24))
    dark, pale = np.array([66, 108, 38.0]), np.array([146, 170, 72.0])
    a = dark + (pale - dark) * np.clip(stripe * 0.55 + veins * 0.22, 0, 1)[..., None]
    a *= (0.92 + 0.16 * smooth_noise(g, H, W, 30, 6) + 0.1 * (1 - v))[..., None]
    tip = np.clip((v - 0.965) / 0.03 + smooth_noise(g, H, W, 40, 12) * 0.8, 0, 1)[..., None] * (v > 0.93)[..., None]
    a = a * (1 - tip) + np.array([126, 98, 56.0]) * tip
    height = veins * 1.2 - 2.0 * np.exp(-(u / 0.03) ** 2)
    save_scan('dracaena_leaf', a, 0.45 + veins * 0.25, height, 0.6)
    W = H = 1024  # a cane: 0.30 m around and 0.30 m high per repeat, ringed by old leaf scars
    y = np.arange(H)[:, None] / H
    ring = np.zeros((H, W), dtype=np.float32)
    wob = smooth_noise(g, 1, W, 2, 8)[:1]
    wob = wob - np.linspace(0, 1, W)[None, :] * (wob[0, -1] - wob[0, 0])
    pos = 0.0
    while pos < 1:
        p = y - pos + wob * 0.014
        p = (p + 0.5) % 1 - 0.5
        ring += np.exp(-(p / 0.004) ** 2) * g.uniform(0.4, 1)
        pos += g.uniform(0.03, 0.06)
    crack = np.abs(smooth_noise(g, H, W, 12, 60)) * 2
    crack = np.clip(1 - crack / 0.12, 0, 1)
    base = np.array([148, 124, 94.0]) * (1 + 0.5 * smooth_noise(g, H, W, 9, 9) + 0.35 * smooth_noise(g, H, W, 90, 50))[..., None]
    base *= (1 - 0.45 * np.clip(ring, 0, 1) - 0.3 * crack)[..., None]
    save_scan('dracaena_cane', base, np.full((H, W), 0.8, dtype=np.float32), 6 * np.clip(ring, 0, 1) - 4 * crack + 5 * smooth_noise(g, H, W, 90, 50), 0.5)


if __name__ == '__main__':
    painting()
    render_map()
    covers()
    plant()
