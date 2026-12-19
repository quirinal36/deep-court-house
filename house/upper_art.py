"""Draws the printed things of the upper floor - book spines, covers, postcards, the pictures on the
walls - into made/art/. All of it is our own. Run with an ordinary Python that has Pillow:
    python house/upper_art.py
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[1] / 'made' / 'art'
FONTS = ['malgunbd.ttf', 'malgun.ttf', 'batang.ttc', 'malgunsl.ttf']
TITLES = ('마당 있는 집|나무와 돌|바람의 방향|별자리 이야기|작은 정원|오래된 부엌|여름의 기록|도시와 골목|손으로 짓다|빛과 그림자|'
          '산책하는 사람|느린 오후|바다를 건너|겨울 편지|수집가의 방|흙과 불|하늘을 보는 법|우리 동네|지도 위의 길|창밖의 계절|'
          '고래의 노래|구름 공장|달빛 열차|숲속 친구들|로봇과 나|공룡 탐험대|씨앗의 비밀|수학 놀이터|물고기 도감|새 이름 사전|'
          '처음 만난 우주|비밀의 계단').split('|')
MUTED = ['#efe9dc', '#d9cdb8', '#f4f1ea', '#2f3b46', '#7d2f2a', '#c9b48f', '#5b6b5c', '#e5ddd0', '#1f2226', '#a9653a', '#ece6da',
         '#3d4f6b', '#f2efe9', '#b8a78c', '#d8d4cc', '#8a8f8c', '#f6e6c0', '#c8432f']
BRIGHT = ['#f3c12f', '#e4572e', '#2f7fb5', '#76b041', '#f5f1e6', '#f08a4b', '#17bebb', '#d64570', '#fdf6e3', '#5b8e7d', '#8ecae6',
          '#ffb703', '#fb8500', '#3a5a9b', '#ffffff', '#bc4749', '#a7c957', '#f2e8cf']


def font(i, size):
    return ImageFont.truetype('C:/Windows/Fonts/' + FONTS[i % len(FONTS)], size)


def lum(c):
    r, g, b = (int(c[k : k + 2], 16) for k in (1, 3, 5))
    return 0.3 * r + 0.59 * g + 0.11 * b


def quiet(colors, k=0.72):
    """Printed cloth and paper are never as strong as screen colours: pulls each towards its own grey."""
    out = []
    for c in colors:
        g = lum(c)
        out.append('#' + ''.join('%02x' % round(g + (int(c[i : i + 2], 16) - g) * k) for i in (1, 3, 5)))
    return out


MUTED, BRIGHT = quiet(MUTED, 0.8), quiet(BRIGHT, 0.6)


def grain(im, amount=5, seed=1):
    a = np.asarray(im).astype(np.float32)
    n = np.random.default_rng(seed).normal(0, amount, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))


def spines():
    """2 rows of 32 spines, 64 x 1024 px each: grown-ups' books below (v < 0.5), children's above."""
    rnd = random.Random(4)
    im = Image.new('RGB', (2048, 2048))
    for row, colors in ((1, MUTED), (0, BRIGHT)):
        # sets: a few neighbours share a colour, as series do
        c = None
        for i in range(32):
            if not c or rnd.random() > 0.35:
                c = rnd.choice(colors)
            s = Image.new('RGB', (1024, 64), c)
            d = ImageDraw.Draw(s)
            ink = '#1d1d1f' if lum(c) > 130 else rnd.choice(['#f4efe4', '#d9b98a'])
            accent = rnd.choice(colors)
            kind = rnd.random()
            if kind < 0.35:
                d.rectangle((0, 0, rnd.randint(60, 170), 64), fill=accent)
            elif kind < 0.6:
                d.rectangle((880, 0, 896, 64), fill=accent)
                d.rectangle((110, 0, 116, 64), fill=accent)
            elif kind < 0.75:
                d.rectangle((600, 0, 1024, 64), fill=accent)
            f = font(rnd.randrange(4), rnd.choice((30, 36, 42)))
            t = TITLES[(i + row * 13) % len(TITLES)]
            x = rnd.randint(200, 270)
            d.text((x, 32), t, font=f, fill=ink, anchor='lm')
            d.text((760, 32), rnd.choice(('김 하 늘', '이 서 연', '박 은 호', '정 다 온', '최 무 진')), font=font(1, 20), fill=ink, anchor='lm')
            d.ellipse((940, 20, 964, 44), outline=ink, width=3)
            im.paste(s.rotate(-90, expand=True), (i * 64, row * 1024))
    grain(im.filter(ImageFilter.GaussianBlur(0.6)), 3).save(OUT / 'upper_spines.png')


def shapes(d, w, h, colors, rnd, n=7):
    for _ in range(n):
        c = rnd.choice(colors)
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(0.1, 0.42) * w
        k = rnd.random()
        if k < 0.35:
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        elif k < 0.6:
            d.pieslice((x - r, y - r, x + r, y + r), rnd.choice((0, 90, 180, 270)), rnd.choice((360, 450)), fill=c)
        elif k < 0.8:
            d.rectangle((x - r, y - r * rnd.uniform(0.1, 1), x + r, y + r * 0.3), fill=c)
        else:
            d.polygon([(x, y - r), (x + r, y + r), (x - r, y + r)], fill=c)


def covers():
    """4 x 4 covers of 512 x 704 px (front covers, box lids), the two upper rows for children."""
    rnd = random.Random(12)
    im = Image.new('RGB', (2048, 2816))
    for i in range(16):
        colors = BRIGHT if i < 8 else MUTED
        bg = rnd.choice(colors)
        s = Image.new('RGB', (1024, 1408), bg)
        d = ImageDraw.Draw(s)
        if i in (4, 13):  # hills and a moon
            hue = [rnd.choice(colors) for _ in range(4)]
            d.ellipse((600, 180, 840, 420), fill=hue[0])
            for k in range(4):
                pts = [(x, 620 + k * 190 + 90 * math.sin(x / 170 + k * 1.7 + i) + 30 * math.sin(x / 60 + i)) for x in range(0, 1025, 16)]
                d.polygon([*pts, (1024, 1408), (0, 1408)], fill=hue[(k + 1) % 4])
        elif i % 3 == 0:  # plain geometry: bars, quarter circles in a grid, nested squares
            hue = [rnd.choice([c for c in colors if c != bg]) for _ in range(5)]
            if i % 2:
                for k in range(6):  # half rings, one inside the other, on a ground line
                    r = 420 - k * 66
                    d.pieslice((512 - r, 1180 - r * 1.5, 512 + r, 1180 + r * 1.5), 180, 360, fill=hue[k % 5] if k < 5 else bg)
            elif i % 4 == 0:
                for k in range(12):
                    x, y, r = 92 + k % 3 * 280, 380 + k // 3 * 240, 232
                    turn = (k * 5 + i) % 4  # which corner of its square the quarter circle springs from
                    cx, cy = x + r * (turn in (1, 2)), y + r * (turn in (2, 3))
                    d.pieslice((cx - r, cy - r, cx + r, cy + r), 90 * turn, 90 * turn + 90, fill=hue[k % 5])
            else:
                for k in range(5):
                    d.rectangle((130 + k * 76, 420 + k * 84, 894 - k * 76, 1290 - k * 84), fill=hue[k])
        else:
            shapes(d, 1024, 1408, colors, rnd, 6 if i % 3 == 1 else 10)
            d.rectangle((0, 1050, 1024, 1408), fill=bg) if i % 3 == 1 else None
        ink = '#1d1d1f' if lum(bg) > 130 else '#f6f1e6'
        t = TITLES[(i * 5 + 3) % len(TITLES)]
        box = d.textbbox((80, 90), t, font=font(0, 110), anchor='lt')
        d.rectangle((box[0] - 24, box[1] - 20, box[2] + 24, box[3] + 24), fill=bg)
        d.text((80, 90), t, font=font(0, 110), fill=ink, anchor='lt')
        im.paste(s.resize((512, 704), Image.LANCZOS), (i % 4 * 512, i // 4 * 704))
    grain(im, 2).save(OUT / 'upper_covers.png')


def cards():
    """4 x 4 postcards of 384 x 512 px: calm colour fields, horizons, leaves."""
    rnd = random.Random(31)
    im = Image.new('RGB', (1536, 2048))
    for i in range(16):
        a, b, c = (np.array([int(q[k : k + 2], 16) for k in (1, 3, 5)]) for q in rnd.sample(MUTED, 3))
        y, x = np.mgrid[0:512, 0:384] / 512
        if i % 4 == 0:
            t = np.clip((y - 0.45 + 0.03 * np.sin(x * 9 + i)) * 14, 0, 1)[..., None]
            v = (a * (1 - y[..., None] * 0.5) + c * y[..., None] * 0.5) * (1 - t) + b * t
        elif i % 4 == 1:
            t = (0.5 + 0.5 * np.sin(22 * np.hypot(x - 0.4, y - 0.6) + i))[..., None]
            v = a * (1 - t) + c * t
        else:
            v = np.broadcast_to(a, (512, 384, 3)) * 1.0
        s = Image.fromarray(np.clip(v, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(s)
        if i % 4 >= 2:
            shapes(d, 384, 512, [tuple(int(q) for q in b), tuple(int(q) for q in c), '#f4f1ea'], rnd, 5)
        if i % 2:
            full = Image.new('RGB', (384, 512), '#f6f3ec')
            full.paste(s.resize((340, 440)), (22, 22))
            s = full
        im.paste(s, (i % 4 * 384, i // 4 * 512))
    grain(im.filter(ImageFilter.GaussianBlur(0.5)), 4).save(OUT / 'upper_cards.png')


def poster():
    """The son's poster: orbits, drawn with a compass. 720 x 960 px."""
    im = Image.new('RGB', (1440, 1920), '#ece7db')
    d = ImageDraw.Draw(im)
    cx, cy = 640, 900
    for k, r in enumerate((150, 250, 370, 510, 670)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline='#2b3642', width=5)
        a, q = 2.1 * k + 0.6, (26, 40, 34, 66, 48)[k]
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse((x - q, y - q, x + q, y + q), fill=('#8f9a93', '#c98f4e', '#2b3642', '#b5533c', '#5f7f93')[k])
    d.ellipse((cx - 84, cy - 84, cx + 84, cy + 84), fill='#d9a441')
    for k in range(24):
        d.line((120 + k * 14, 1690, 120 + k * 14, 1690 + (54 if k % 4 == 0 else 28)), fill='#2b3642', width=4)
    d.text((120, 1770), '우리 별의 길', font=font(1, 62), fill='#2b3642')
    grain(im.resize((720, 960), Image.LANCZOS), 2).save(OUT / 'upper_poster.png')


def fields(name, size, colors, seed):
    """A quiet painting: many thin horizontal strokes of nearly one colour, two fields and a seam."""
    rng = np.random.default_rng(seed)
    w, h = size
    v = np.zeros((h, w, 3), np.float32)
    a, b = (np.array([int(c[k : k + 2], 16) for k in (1, 3, 5)], np.float32) for c in colors)
    edge = h * 0.62
    for y in range(h):
        v[y] = a if y < edge else b
    strokes = rng.normal(0, 1, (h, 1)).astype(np.float32).repeat(w, 1)
    strokes = strokes + 0.8 * np.asarray(Image.fromarray(rng.normal(0, 1, (h, 24)).astype(np.float32)).resize((w, h), Image.BICUBIC))
    soft = (strokes + np.roll(strokes, 1, 0) + np.roll(strokes, 2, 0)) / 2
    v += soft[..., None] * np.array((5.5, 5.2, 5), np.float32)
    v[int(edge) - 5 : int(edge) + 5] *= 0.82
    v += rng.normal(0, 3, (h, w, 1))
    Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(OUT / name)


def child():
    """Two crayon drawings on one sheet (left: the house and the family's tree; right: a crane)."""
    rnd = random.Random(8)
    im = Image.new('RGB', (1600, 1100), '#f7f4ec')
    d = ImageDraw.Draw(im)

    def line(pts, c, w=12):
        for _ in range(3):
            q = [(x + rnd.gauss(0, 3.5), y + rnd.gauss(0, 3.5)) for x, y in pts]
            d.line(q, fill=c, width=w, joint='curve')

    def fill(x0, y0, x1, y1, c):
        y = y0
        while y < y1:
            line([(x0, y), (x1, y + 14)], c, 10)
            y += 19

    fill(120, 420, 560, 760, '#5a626e')
    line([(110, 410), (570, 410), (570, 770), (110, 770), (110, 410)], '#22262c')
    fill(200, 520, 300, 620, '#f3c12f')
    fill(400, 560, 480, 765, '#a9653a')
    line([(670, 770), (670, 520)], '#8a5a34', 22)
    for k in range(16):
        a = k * 0.8
        line([(670, 460), (670 + 90 * math.cos(a), 460 + 90 * math.sin(a))], rnd.choice(('#76b041', '#5b8e4d')), 16)
    line([(40, 775), (780, 780)], '#76b041', 18)
    for k in range(12):
        a = k * 0.52
        line([(650 + 50 * math.cos(a), 180 + 50 * math.sin(a)), (650 + 110 * math.cos(a), 180 + 110 * math.sin(a))], '#f08a4b')
    fill(960, 640, 1380, 740, '#f08a4b')
    for x in (1030, 1300):
        d.ellipse((x - 55, 730, x + 55, 840), outline='#22262c', width=16)
    line([(1330, 640), (1060, 260)], '#2f7fb5', 22)
    line([(1060, 260), (1060, 520)], '#22262c', 6)
    fill(1010, 520, 1110, 590, '#d64570')
    line([(900, 850), (1520, 846)], '#8a8f8c', 14)
    grain(im.filter(ImageFilter.GaussianBlur(1)), 5).save(OUT / 'upper_child.png')


def screen():
    y, x = np.mgrid[0:640, 0:1024] / 640
    f = y + 0.22 * np.sin(x * 3.1 + 0.6) + 0.10 * np.sin(x * 7 + y * 5)
    stops = [(0.0, '#1c6fb8'), (0.35, '#49b6d6'), (0.55, '#f4e9d2'), (0.72, '#f6a33c'), (1.0, '#dd4b2a')]
    t = [s[0] for s in stops]
    v = np.stack([np.interp(f, t, [int(s[1][k : k + 2], 16) for s in stops]) for k in (1, 3, 5)], -1)
    im = Image.fromarray(np.clip(v, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i in range(10):
        d.rounded_rectangle((18 + i // 6 * 64, 20 + i % 6 * 72, 50 + i // 6 * 64, 52 + i % 6 * 72), 7, fill=BRIGHT[i])
    d.rectangle((0, 606, 1024, 640), fill='#20252c')
    im.save(OUT / 'upper_screen.png')


def globe():
    """Not our Earth, but the look of one: seas, coasts, land in green and ochre, a grid."""
    h, w = 512, 1024
    lat, lon = np.mgrid[0:h, 0:w]
    lat, lon = (0.5 - lat / h) * math.pi, lon / w * 2 * math.pi
    p = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
    rng = np.random.default_rng(6)
    f = 0
    for k in range(5):
        for _ in range(5):
            q = rng.normal(0, 1.5 * 1.8**k, 3)
            f = f + np.sin(p @ q + rng.uniform(0, 6.28)) / 1.75**k
    land = f > 0.9
    v = np.where(land[..., None], np.stack([196 + 8 * f, 184 - 5 * f, 148 + 4 * f], -1), np.stack([134 + 8 * f, 172 + 9 * f, 180 + 8 * f], -1))
    v[np.abs(f - 0.9) < 0.06] = (128, 140, 128)
    v[(np.arange(h) % 64 < 1)] = v[(np.arange(h) % 64 < 1)] * 0.8 + 40
    v[:, np.arange(w) % 64 < 1] = v[:, np.arange(w) % 64 < 1] * 0.8 + 40
    Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(OUT / 'upper_globe.png')


def towel():
    """Dark cotton with a woven cream line pattern of small houses; repeats."""
    im = Image.new('RGB', (768, 768), '#1d1f22')
    d = ImageDraw.Draw(im)
    for i in range(4):
        for j in range(4):
            x, y = i * 192 + 36, j * 192 + 46
            if (i + j) % 2:
                d.line([(x, y + 110), (x, y + 40), (x + 60, y), (x + 120, y + 40), (x + 120, y + 110), (x, y + 110)], fill='#cfc6b4', width=8)
                d.line([(x + 45, y + 110), (x + 45, y + 64), (x + 78, y + 64), (x + 78, y + 110)], fill='#cfc6b4', width=7)
            else:
                d.ellipse((x + 18, y, x + 100, y + 78), outline='#cfc6b4', width=8)
                d.line([(x + 59, y + 40), (x + 59, y + 114)], fill='#cfc6b4', width=8)
    grain(im.filter(ImageFilter.GaussianBlur(1)), 6).save(OUT / 'upper_towel.png')


def quilt(n=2048, side=0.80):
    """A quilted cover, made/upper_quilt: a tile of `side` metres, stitched in one wandering line as at
    film 6:30. height.npy is the puffs themselves, for upper_cloth to raise; the finish only brings what
    is finer than the mesh: the sharp foot of every seam and the puckers that run across it."""
    out = OUT.parent / 'upper_quilt'
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(8)
    px = side / n
    fx = np.fft.fftfreq(n, px)
    qx, qy = np.meshgrid(fx, fx)

    def noise(lo, hi, flat=1.0):
        q = np.hypot(qx * flat, qy / flat)
        f = np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-((np.log(q + 1e-9) - np.log((lo * hi) ** 0.5)) / np.log(hi / lo)) ** 2)
        f = np.fft.ifft2(f).real
        return f / f.std()

    slope = lambda a: [(np.roll(a, -1, k) - np.roll(a, 1, k)) / (2 * px) for k in (1, 0)]
    # The stitches follow the zero line of a noise of one wavelength (14 cm): it wanders and never repeats.
    w = noise(6.0, 8.2, 0.85)
    gx, gy = slope(w)
    g = np.hypot(gx, gy)
    d = np.abs(w) / np.sqrt(g**2 + (12 * w) ** 2 + 1e-6)  # metres from the line, near it
    x = (d / 0.034).clip(0, 1)
    puff = np.sqrt(1 - (1 - x) ** 2)  # full and round, steep at the thread
    # Puckers: noise smeared along the way that leads straight out of the seam.
    ux, uy = gx / (g + 1e-9), gy / (g + 1e-9)
    raw = noise(60, 150)
    jj, ii = np.meshgrid(np.arange(n), np.arange(n))
    smear, steps = np.zeros((n, n)), 15
    for k in range(-steps, steps + 1):
        smear += raw[(ii + uy * k * 2.6).astype(int) % n, (jj + ux * k * 2.6).astype(int) % n]
    smear /= smear.std()
    near = np.exp(-d / 0.013)
    h = 0.0030 * (1 - np.exp(-d / 0.004)) + smear * (0.0007 * near + 0.0001) + noise(10, 26) * 0.0007
    h += 0.000015 * (np.sin(2 * np.pi * 800 * jj / n) + np.sin(2 * np.pi * 800 * ii / n))
    gx, gy = slope(h)
    nor = np.stack([-gx, -gy, np.ones_like(h)], -1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    save = lambda a, kind: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)[::-1]).save(out / ('upper_quilt_%s_2k.png' % kind))
    save(nor * 127.5 + 127.5, 'nor_gl')
    tone = 205 - 7 * np.exp(-d / 0.002) + 1.5 * noise(60, 400)  # shade does the rest
    save(np.repeat(tone[..., None], 3, -1), 'diff')
    save(np.repeat((175 + 12 * noise(30, 200))[..., None], 3, -1), 'rough')
    k = n // 512
    np.save(out / 'height.npy', puff.reshape(512, k, 512, k).mean((1, 3)).astype(np.float32))


def loops(n=1024, count=50, side=0.11):
    """Looped cloth, made/upper_loops: a tile of towelling, every loop leaning its own way.
    Drawn out larger it passes for a throw of thick wool."""
    out = OUT.parent / 'upper_loops'
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(11)
    h = np.zeros((n, n))
    p = n / count
    r = int(p * 1.1)
    for i in range(count):
        for j in range(count):
            cx, cy = (i + 0.5 * (j % 2) + rng.normal(0, 0.13)) * p, (j + rng.normal(0, 0.13)) * p
            a, tall = rng.uniform(-0.5, 0.5), rng.uniform(0.75, 1.0)
            xs, ys = np.arange(int(cx) - r, int(cx) + r + 1), np.arange(int(cy) - r, int(cy) + r + 1)
            x, y = np.meshgrid(xs - cx, ys - cy)
            x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
            bump = tall * np.sqrt(np.clip(1 - (x / (0.42 * p)) ** 2 - (y / (0.72 * p)) ** 2, 0, 1))
            at = np.ix_(ys % n, xs % n)
            h[at] = np.maximum(h[at], bump)
    px = side / n
    H = h * 0.0012
    gx, gy = ((np.roll(H, -1, k) - np.roll(H, 1, k)) / (2 * px) for k in (1, 0))
    nor = np.stack([-gx, -gy, np.ones_like(H)], -1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    save = lambda a, kind: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)[::-1]).save(out / ('upper_loops_%s_1k.png' % kind))
    save(nor * 127.5 + 127.5, 'nor_gl')
    save(np.repeat((110 + 110 * h)[..., None], 3, -1), 'diff')
    save(np.full((n, n, 3), 235.0), 'rough')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    spines(), covers(), cards(), child(), screen(), globe(), towel(), quilt(), loops(), poster()
    fields('upper_field_grey.png', (900, 1200), ('#b9b3a8', '#8d8f8e'), 3)
    fields('upper_field_earth.png', (1000, 750), ('#d9cdb8', '#b5856a'), 9)
