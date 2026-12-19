"""Draws the finishes no scan library has: the sprayed stucco the house is clad in.
Seamless maps into studio/made/<name>/, named like the scans.   python studio/make_maps.py"""
import pathlib

import numpy as np
from PIL import Image

root = pathlib.Path(__file__).resolve().parent / 'made'
N = 2048


def noise(rng, low, high, size=1.0, slope=0.0):
    """Seamless noise with wavelengths between `low` and `high` metres on a tile `size` metres wide."""
    f = np.fft.fftfreq(N, 1 / N)
    r = np.hypot(*np.meshgrid(f, f)) / size
    band = np.exp(-((np.log(np.maximum(r, 1e-6)) - np.log(1 / np.sqrt(low * high))) ** 2) / (2 * (np.log(high / low) / 2) ** 2))
    band[0, 0] = 0
    v = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * band * np.maximum(r, 1) ** -slope).real
    return v / v.std()


def save(name, height, metres, size, color, rough):
    """height in 0..1 covers `metres` of relief on a tile `size` metres wide."""
    out = root / name
    out.mkdir(parents=True, exist_ok=True)
    k = metres / (size / N)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * k / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k / 2
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    put = lambda kind, a: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
        out / ('%s_%s_2k.jpg' % (name, kind)), quality=93)
    put('nor_gl', n * 0.5 + 0.5)
    put('disp', height)
    put('diff', np.repeat(color[..., None], 3, -1))
    put('rough', rough)


rng = np.random.default_rng(11)
# Blobs thrown at the wall, their tips knocked flat, pits left between them, sand all over.
blobs = noise(rng, 0.012, 0.030)
warp = noise(rng, 0.006, 0.014)
pits = np.abs(noise(rng, 0.010, 0.022))
h = blobs * 0.60 + warp * 0.42 - 0.34 * np.exp(-((pits / 0.30) ** 2)) - 0.5 * np.maximum(0, -warp - 0.7)
tip = 0.75
h = np.where(h > tip, tip + 0.22 * np.tanh((h - tip) / 0.6), h)
h += 0.17 * noise(rng, 0.0016, 0.005) + 0.12 * noise(rng, 0.12, 0.4)
lo, hi = np.percentile(h, (0.3, 99.8))
h = np.clip((h - lo) / (hi - lo), 0, 1)
# Colour: pits hold dirt and shadow, broad faint clouds from the spraying.
color = 0.5 + 0.20 * (h - h.mean()) + 0.022 * noise(rng, 0.10, 0.45) + 0.02 * noise(rng, 0.0016, 0.004)
save('stucco_spray', h, 0.0075, 1.0, color, 0.72 + 0.2 * (1 - h))
print('stucco_spray', h.mean())
