"""Draws what the kitchen needs and no scan library has: brushed stainless steel, new and in use,
and the pattern of the tea towel. Seamless maps into made/<name>/, named like the scans.
    python house/kitchen_maps.py"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'made'
N = 2048
F = np.fft.fftfreq(N, 1 / N)
FU, FV = np.meshgrid(F, F)


def unit(v):
    return (v - v.mean()) / v.std()


def streaks(rng, length, width):
    """Seamless noise drawn out along u: grains `length` by `width` pixels."""
    g = np.exp(-0.5 * ((FU * length / N * 2) ** 2 + (FV * width / N * 2) ** 2))
    return unit(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * g).real)


def clouds(rng, size, stretch=1.0):
    r = np.hypot(FU * stretch, FV)
    g = np.exp(-0.5 * (r * size / N * 2) ** 2)
    return unit(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * g).real)


def scratches(rng, count, length, along=0.0, width=1):
    """Fine curved lines, wrapped round the edges. along=1 keeps them near the direction of u."""
    sheet = Image.new('L', (N, N), 0)
    draw = ImageDraw.Draw(sheet)
    for _ in range(count):
        x, y = rng.uniform(0, N, 2)
        a = rng.normal(0, 0.16) if rng.random() < along else rng.uniform(0, np.pi)
        l, bend = length * rng.lognormal(0, 0.6), rng.normal(0, 0.25)
        t = np.linspace(-0.5, 0.5, 14)
        px = x + l * t * np.cos(a) - l * bend * t * t * np.sin(a)
        py = y + l * t * np.sin(a) + l * bend * t * t * np.cos(a)
        tone = int(np.clip(rng.gamma(2.0, 38), 18, 255))
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -l < x + ox < N + l and -l < y + oy < N + l:
                    draw.line(list(zip(px + ox, py + oy)), fill=tone, width=width)
    return np.asarray(sheet.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float32) / 255


def save(name, height, relief, color, rough):
    """height in pixels of relief (its slope is what shows)."""
    out = ROOT / name
    out.mkdir(parents=True, exist_ok=True)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * relief / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * relief / 2
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    put = lambda kind, a: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
        out / ('%s_%s_2k.jpg' % (name, kind)), quality=94)
    put('nor_gl', n * 0.5 + 0.5)
    put('diff', np.repeat(color[..., None], 3, -1))
    put('rough', rough)


def steel():
    rng = np.random.default_rng(4)
    grain = unit(streaks(rng, 260, 1.0) + 0.45 * streaks(rng, 520, 2.4) + 0.16 * streaks(rng, 900, 8))
    wipe = unit(clouds(rng, 520, 0.6) + 0.35 * clouds(rng, 170, 0.7))
    save('steel_brushed', grain, 0.05, 0.72 + 0.007 * grain + 0.002 * wipe, 0.5 + 0.06 * grain + 0.035 * wipe)
    # The island: finer grain, years of small scratches in every direction, rings and wiping marks.
    fine = unit(streaks(rng, 120, 1.0) + 0.7 * streaks(rng, 380, 3))
    mark = scratches(rng, 900, 210, 0.45) + 0.8 * scratches(rng, 1500, 70, 0.2)
    wipe = unit(clouds(rng, 560, 0.5) + 0.3 * clouds(rng, 170, 0.5))  # broad and faint: more reads as fog
    save('steel_worn', 0.8 * fine - 3.2 * mark, 0.05, 0.72 + 0.005 * fine + 0.03 * mark + 0.003 * wipe,
         0.5 + 0.05 * fine + 0.030 * wipe + 0.22 * mark)


def towel():
    """Loose discs in navy, sea green and ochre on cream cloth, as on the towel in the film."""
    rng = np.random.default_rng(9)
    w, h = 900, 1500
    art = Image.new('RGB', (w, h), '#e9e3d3')
    draw = ImageDraw.Draw(art)
    tones = ['#26364f', '#26364f', '#3f6f78', '#c39a3f', '#26364f', '#8fa7a4']
    step = 128
    for j in range(h // step + 2):
        for i in range(w // step + 2):
            x = (i + 0.5 * (j % 2)) * step + rng.normal(0, 7)
            y = j * step * 0.94 + rng.normal(0, 7)
            r = rng.uniform(40, 52)
            ring = [(x + r * (1 + 0.05 * np.sin(3 * a + j)) * np.cos(a), y + r * (1 + 0.05 * np.cos(2 * a + i)) * np.sin(a))
                    for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
            draw.polygon(ring, fill=tones[rng.integers(len(tones))])
            q = r * rng.uniform(0.28, 0.5)
            draw.ellipse((x - q + 6, y - q - 4, x + q + 6, y + q - 4), fill='#e9e3d3' if rng.random() < 0.6 else tones[rng.integers(len(tones))])
    a = np.asarray(art.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32)
    y, x = np.mgrid[0:h, 0:w]
    weave = 1 + 0.045 * np.sin(x * 2.1) * np.sin(y * 2.1) + rng.normal(0, 0.03, (h, w))
    (ROOT / 'kitchen').mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(a * weave[..., None], 0, 255).astype(np.uint8)).save(ROOT / 'kitchen' / 'towel.jpg', quality=93)


def labels():
    """Printed paper for bottles, tins and cartons: what is inside, and a plain drawing. No brands."""
    from PIL import ImageFont
    rng = np.random.default_rng(12)
    ink, cream = '#33302b', '#efe9dc'
    face = lambda size: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size)

    def leaf(d, x, y, l, a, tone):
        t = np.linspace(0, np.pi, 12)
        pts = [(l * k / 11, l * 0.17 * np.sin(q)) for k, q in enumerate(t)]
        pts += [(u, -v) for u, v in reversed(pts)]
        d.polygon([(x + u * np.cos(a) - v * np.sin(a), y + u * np.sin(a) + v * np.cos(a)) for u, v in pts], fill=tone)

    def sheet(name, size, ground, words, band=None, art=None, tone='#5d7040', text=ink, small=3):
        w, h = size
        im = Image.new('RGB', size, ground)
        d = ImageDraw.Draw(im)
        if band:
            d.rectangle((0, h * band[0], w, h * band[1]), fill=band[2])
        if art == 'sprig':
            d.line((w * 0.5, h * 0.12, w * 0.5, h * 0.46), fill=tone, width=max(3, w // 110))
            for k in range(4):
                for side in (-1, 1):
                    leaf(d, w * 0.5, h * (0.20 + 0.075 * k), w * 0.22, -np.pi / 2 + side * 0.95, tone)
        elif art == 'round':
            for k, r in enumerate((0.21, 0.15)):
                d.ellipse((w * 0.5 - w * r, h * 0.30 - w * r, w * 0.5 + w * r, h * 0.30 + w * r), fill=(tone, ground)[k])
            leaf(d, w * 0.5, h * 0.30 + w * 0.10, w * 0.20, -np.pi / 2, tone)
        elif art == 'grain':
            for _ in range(60):
                leaf(d, rng.uniform(w * 0.1, w * 0.85), rng.uniform(h * 0.60, h * 0.88), w * 0.09, rng.uniform(0, 6.3), tone)
        y = h * (0.12 if art == 'grain' else 0.50)
        s = int(w * 0.17)
        for k, word in enumerate(words):
            f = face(s if k == 0 else int(s * 0.42))
            d.text((w / 2, y), word, font=f, fill=text, anchor='mt')
            y += (s if k == 0 else s * 0.42) * 1.45
        for k in range(small):  # small print, too small to read
            q = y + h * (0.035 + 0.032 * k)
            x, end = w * 0.2, w * (0.8 - 0.14 * (k % 2))
            while x < end:
                l = rng.uniform(0.02, 0.06) * w
                d.rectangle((x, q, min(x + l, end), q + h * 0.011), fill=text)
                x += l + w * 0.014
        im.filter(ImageFilter.GaussianBlur(0.7)).save(ROOT / 'kitchen' / ('label_%s.png' % name))

    tall, wide, box = (420, 560), (640, 400), (480, 800)
    sheet('olive', tall, cream, ['올리브유', 'OLIVE OIL'], art='sprig')
    sheet('vinegar', tall, cream, ['식초', 'RICE VINEGAR'], art='round', tone='#8c3a24')
    sheet('tomato', wide, cream, ['토마토', 'TOMATO'], band=(0, 0.30, '#a8281c'), small=1)
    sheet('beans', wide, cream, ['콩', 'BEANS'], band=(0, 0.30, '#6d4a26'), small=1)
    sheet('pasta', (600, 530), '#d9b12c', ['파스타', 'PASTA'], art='grain', tone='#f0dd9a', small=0)
    sheet('tea', box, '#7d8a5a', ['녹차', 'GREEN TEA'], art='sprig', tone='#e4e2c8', text='#f3efdf')
    sheet('black_tea', box, '#a8201c', ['홍차', 'BLACK TEA'], art='round', tone='#f0e4c8', text='#f3e6cf')
    sheet('rice', box, cream, ['쌀과자', 'RICE SNACK'], band=(0.80, 1, '#4d6b3c'), art='sprig', small=2)
    for n, word in (('salt', '소금'), ('pepper', '후추'), ('herb', '허브')):
        sheet(n, (400, 300), cream, [word], small=0)


if __name__ == '__main__':
    steel()
    towel()
    labels()
