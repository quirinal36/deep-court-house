"""Draws the finishes the garden needs and no scan gives: bark and the paved footpath.  python make_site_maps.py
Written to made/<name>/<name>_{diff,rough,nor_gl,disp}_*.jpg, in the naming house/mats.py looks for."""
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent / 'made'


def fbm(n, cells, seed, octaves=5, stretch=(1, 1)):
    """Tiling noise, n x n, 0..1."""
    r = np.random.default_rng(seed)
    out, amp, norm = np.zeros((n, n)), 1.0, 0
    for o in range(octaves):
        cy, cx = max(1, int(cells * stretch[0] * 2 ** o)), max(1, int(cells * stretch[1] * 2 ** o))
        g = r.random((cy, cx))
        y, x = np.arange(n) * cy / n, np.arange(n) * cx / n
        i, j = y.astype(int), x.astype(int)
        a, b = (y - i), (x - j)
        a, b = (a * a * (3 - 2 * a))[:, None], (b * b * (3 - 2 * b))[None]
        p = lambda di, dj: g[np.ix_((i + di) % cy, (j + dj) % cx)]
        out += amp * ((p(0, 0) * (1 - b) + p(0, 1) * b) * (1 - a) + (p(1, 0) * (1 - b) + p(1, 1) * b) * a)
        norm += amp
        amp *= 0.5
    return out / norm


def save(name, diff, rough, height, depth):
    """height 0..1 over a repeat; depth: how many pixels deep 1 is."""
    d = HERE / name
    d.mkdir(parents=True, exist_ok=True)
    size = '%dk' % (diff.shape[0] // 1024)

    def put(a, kind, quality=92):
        a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a
        Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(d / ('%s_%s_%s.jpg' % (name, kind, size)), quality=quality)

    put(diff, 'diff'), put(rough, 'rough'), put(height, 'disp')
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth / 2
    gy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * depth / 2  # up in the picture is +v
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    put(n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5, 'nor_gl', 95)


def bark_pale(n=1024):
    # u runs round the stem, v along it: the lines of the bark lie across.
    r = np.random.default_rng(4)
    base, fine = fbm(n, 6, 1), fbm(n, 24, 2, 4, (2.5, 0.5))
    c = np.array([0.80, 0.765, 0.70]) * (0.86 + 0.26 * base[..., None]) * (0.93 + 0.14 * fine[..., None])
    tan = np.clip((fbm(n, 3, 9, 4, (1.6, 0.7)) - 0.53) * 5, 0, 1)[..., None]
    c = c * (1 - 0.3 * tan) + np.array([0.60, 0.43, 0.30]) * 0.3 * tan
    h = 0.6 + 0.15 * fine
    y, x = np.mgrid[0:n, 0:n]
    for k in range(230):
        cy, cx, w, t = r.uniform(0, n), r.uniform(0, n), r.gamma(2, 22) + 8, r.uniform(1.5, 4.5)
        if k < 14:
            w, t = r.uniform(60, 170), r.uniform(8, 22)  # old scars
        dy, dx = np.abs(y - cy), np.abs(x - cx)
        dy, dx = np.minimum(dy, n - dy), np.minimum(dx, n - dx)
        m = np.clip(1.4 - ((dx / w) ** 2 + (dy / t) ** 2), 0, 1) * np.clip(fine * 2.2, 0.3, 1)
        c = c * (1 - 0.8 * m[..., None]) + np.array([0.17, 0.13, 0.11]) * 0.8 * m[..., None]
        h = h - 0.35 * m
    save('site_bark_pale', c, 0.55 + 0.3 * fine, np.clip(h, 0, 1), 9)


def bark_brown(n=1024):
    a, b = fbm(n, 10, 5, 5, (0.4, 2.2)), fbm(n, 5, 6)
    crack = np.abs(a - 0.5) * 2
    tone = (0.55 + 0.5 * crack + 0.35 * (b - 0.5))[..., None]
    c = np.array([0.62, 0.54, 0.46]) * tone
    lichen = np.clip((fbm(n, 7, 8, 4) - 0.6) * 5, 0, 1)[..., None]
    c = c * (1 - 0.5 * lichen) + np.array([0.56, 0.56, 0.50]) * 0.5 * lichen
    save('site_bark_brown', c, 0.7 + 0.25 * b, np.clip(0.3 + 0.7 * crack, 0, 1), 12)


def paving(n=2048):
    """Concrete blocks 200 x 100, 2.4 m to a repeat: cream, with a toothed band of tan on the side of
    the road. v = 0 lies at the kerb; site.py shifts the map there."""
    r = np.random.default_rng(12)
    nx, ny = 12, 24
    y, x = np.mgrid[0:n, 0:n]
    v = (n - 1 - y) / n * ny
    row = v.astype(int) % ny
    u = x / n * nx + (row % 2) * 0.5
    col = u.astype(int) % nx
    cream, pale, tan = np.array([0.79, 0.755, 0.70]), np.array([0.83, 0.82, 0.79]), np.array([0.68, 0.575, 0.51])
    colour = np.zeros((ny, nx, 3))
    for j in range(ny):
        for i in range(nx):
            band = 3 <= j < 8 or (8 <= j < 11 and (i // 2) % 2 == 0)
            c = tan if band else cream
            if not band and r.random() < 0.10:
                c = tan * 1.08
            if not band and r.random() < 0.14:
                c = pale
            colour[j, i] = c * (1 + r.normal(0, 0.035)) * (1 + r.normal(0, 0.004, 3))
    c = colour[row, col]
    fu, fv = u - np.floor(u), v - np.floor(v)
    px = np.minimum(np.minimum(fu, 1 - fu) * n / nx, np.minimum(fv, 1 - fv) * n / ny)
    edge = np.clip((px - 1.2) / 4, 0, 1)
    grain, stain = fbm(n, 256, 3, 3), fbm(n, 5, 7)
    c = c * (0.86 + 0.28 * grain[..., None]) * (0.88 + 0.24 * stain[..., None])
    joint = np.array([0.47, 0.45, 0.41]) * (0.7 + 0.6 * grain[..., None])
    c = c * edge[..., None] + joint * (1 - edge[..., None])
    level = r.random((ny, nx))[row, col]
    save('site_paving', c, 0.75 + 0.2 * grain, edge * (0.72 + 0.10 * level + 0.16 * grain), 5)


bark_pale(), bark_brown(), paving()
