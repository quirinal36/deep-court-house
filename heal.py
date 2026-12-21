"""Stray texels that the denoiser left in the final light are filled from the light around them:  python heal.py
The places were found by eye in the light maps of 19 Dec 2026; a new bake needs a new list. Run it once after the light,
before packing (node web/make.mjs final --pack). What it replaces is kept in out/tune/light-before-heal/."""
import pathlib
import shutil

import numpy as np
from PIL import Image, ImageFilter

HERE = pathlib.Path(__file__).parent
LIGHT, KEPT = HERE / 'out/web-raw/final/light', HERE / 'out/tune/light-before-heal'
# THESE PLACES BELONG TO ONE BAKE: after a new light, look again (out/tune/tmp/lone.py) and write them anew.
# hour, page, x0, y0, x1, y1, how: '' fills single texels; 'x', 'y' even out whole rows or columns, for places close beside an edge
PLACES = [('day', 1, 624, 445, 669, 479, 'x'), ('day', 5, 1292, 2020, 1363, 2048, ''), ('day', 6, 1620, 894, 1702, 938, ''),
          ('day', 7, 1811, 1334, 1886, 1354, ''), ('day', 7, 1011, 102, 1023, 201, 'y'), ('day', 7, 426, 1550, 446, 1581, ''),
          ('dusk', 6, 1600, 894, 1702, 938, ''), ('dusk', 6, 716, 1944, 804, 1960, '')]
PAGE, BLOCK, LOW, SPAN = 2048, 8, -12.0, 18.0  # as in bake.encode()


def gain(code):
    at = (np.arange(PAGE) + 0.5) / BLOCK - 0.5
    lo = np.floor(at)
    f, n = (at - lo).astype(np.float32), PAGE // BLOCK - 1
    i, j = lo.clip(0, n).astype(int), (lo + 1).clip(0, n).astype(int)
    rows = code[:, i] * (1 - f) + code[:, j] * f
    return np.exp2(LOW + SPAN * (rows[i] * (1 - f[:, None]) + rows[j] * f[:, None]) / 255)[..., None]


def blur(a, r=2):
    for ax in (0, 1):
        p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], 'edge')
        a = sum(np.take(p, range(i, i + a.shape[ax]), ax) for i in range(2 * r + 1)) / (2 * r + 1)
    return a


def main():
    KEPT.mkdir(parents=True, exist_ok=True)
    for hour, page in sorted({p[:2] for p in PLACES}):
        file, kept = LIGHT / hour / f'map{page}.rgb', KEPT / f'{hour}-map{page}.rgb'
        if not kept.exists():
            shutil.copy2(file, kept)
        rgb = np.fromfile(kept, np.uint8).reshape(PAGE, PAGE, 3)
        g = gain(np.fromfile(LIGHT / hour / f'gain{page}.r', np.uint8).reshape(PAGE // BLOCK, -1).astype(np.float32))
        light = (rgb / np.float32(255)) ** 2 * g
        for _, _, x0, y0, x1, y1, how in (p for p in PLACES if p[:2] == (hour, page)):
            if how:
                part, ax, r = light[y0:y1, x0:x1], 'yx'.index(how), 12
                p = np.pad(part, [(r, r) if i == ax else (0, 0) for i in range(3)], 'reflect')
                even = np.median([np.take(p, range(i, i + part.shape[ax]), ax) for i in range(2 * r + 1)], 0)
                p = np.pad(even, [(4, 4) if i == ax else (0, 0) for i in range(3)], 'edge')
                even = sum(np.take(p, range(i, i + part.shape[ax]), ax) for i in range(9)) / 9
                p = np.pad(even, [(3, 3) if i != ax and i < 2 else (0, 0) for i in range(3)], 'reflect')  # no streaks
                part[:] = sum(np.take(p, range(i, i + part.shape[1 - ax]), 1 - ax) for i in range(7)) / 7
                for end in ((x1,) if how == 'x' else (y0,)):  # and no step where the light goes on beyond
                    seam = light[y0:y1, end - 8:end + 8] if how == 'x' else light[end - 8:end + 8, x0:x1]
                    p = np.pad(seam, [(4, 4) if i == ax else (0, 0) for i in range(3)], 'reflect')
                    soft = sum(np.take(p, range(i, i + 16), ax) for i in range(9)) / 9
                    ramp = np.clip(1.3 - np.abs(np.arange(16) - 7.5) / 7, 0, 1).astype(np.float32)
                    ramp = ramp[None, :, None] if how == 'x' else ramp[:, None, None]
                    seam[:] = soft * ramp + seam * (1 - ramp)
                continue
            wide = slice(max(y0 - 24, 0), y1 + 24), slice(max(x0 - 24, 0), x1 + 24)
            a = light[wide]
            v = np.log2(a.max(2) + 1e-4)
            q = Image.fromarray(np.clip((v + 14) * 12, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(11))
            edge = np.asarray(q.filter(ImageFilter.MaxFilter(5))).astype(int) - np.asarray(q.filter(ImageFilter.MinFilter(5)))
            usual = blur((np.asarray(q).astype(np.float32) + 0.5) / 12 - 14)
            inside = np.zeros(v.shape, bool)
            inside[y0 - wide[0].start:y1 - wide[0].start, x0 - wide[1].start:x1 - wide[1].start] = True
            bad = blur(((np.abs(v - usual) > 0.07) & inside & (edge <= 7)).astype(np.float32), 1) > 0.05
            bad &= inside & (edge <= 7)
            same = (np.abs(v - usual) < 0.3) & ~bad
            near, weight = a * same[..., None], same.astype(np.float32)
            for _ in range(4):
                near, weight = blur(near, 2), blur(weight, 2)
            a[bad] = (near / np.maximum(weight, 1e-6)[..., None])[bad]
            print(hour, page, (x0, y0), int(bad.sum()), 'texels of', inside.sum())
        noise = np.random.default_rng(2).random((PAGE, PAGE, 1), np.float32)
        new = np.clip(np.sqrt(np.clip(light / g, 0, 1)) * 255 + noise, 0, 255).astype(np.uint8)
        changed = np.abs(light - (rgb / np.float32(255)) ** 2 * g).max(2) > 0
        np.where(changed[..., None], new, rgb).tofile(file)


main()
