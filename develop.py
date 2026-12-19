"""The last step of a photograph: a lens's faint glow round lights and windows, a trace of film grain, JPEG.

  python develop.py [out/final] [out/stills]      PNGs in, JPEGs out; what is up to date is left alone
"""
import pathlib
import sys

import numpy as np
from PIL import Image

src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'out/final')
dst = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else 'out/stills')
dst.mkdir(parents=True, exist_ok=True)


def blur(a, sigma):
    """Gaussian blur of (h, w, c), worked at a size where sigma is a few pixels."""
    h, w, c = a.shape
    k = max(1, int(sigma / 2.5))
    small = np.stack([np.asarray(Image.fromarray(a[..., i]).resize((max(1, w // k), max(1, h // k)), Image.BOX)) for i in range(c)], -1) if k > 1 else a
    s = sigma / k
    r = int(3 * s) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2).astype(np.float32)
    g /= g.sum()
    for axis in (0, 1):
        pad = np.pad(small, [(r, r) if i == axis else (0, 0) for i in range(3)], mode='edge')
        small = sum(v * np.take(pad, np.arange(small.shape[axis]) + i, axis=axis) for i, v in enumerate(g))
    if k == 1:
        return small
    return np.stack([np.asarray(Image.fromarray(small[..., i].astype(np.float32)).resize((w, h), Image.BICUBIC)) for i in range(c)], -1)


def develop(a, seed):
    """a: 0..1 sRGB."""
    h, w = a.shape[:2]
    lin = a ** 2.2
    light = lin * np.clip((lin.max(axis=2, keepdims=True) - 0.62) / 0.38, 0, 1)
    glow = sum(g * blur(light, w * r) for g, r in ((0.05, 0.003), (0.035, 0.012), (0.02, 0.04)))
    out = (1 - (1 - np.clip(lin, 0, 1)) * (1 - np.clip(glow, 0, 1))) ** (1 / 2.2)
    grain = blur(np.random.default_rng(seed).normal(0, 1, (h, w, 1)).astype(np.float32), 0.7)
    mid = 1 - np.abs(out.mean(axis=2, keepdims=True) * 2 - 1)
    return np.clip(out + grain * (0.003 + 0.005 * mid), 0, 1)


for i, f in enumerate(sorted(src.glob('*.png'))):
    to = dst / (f.stem + '.jpg')
    if f.name.startswith('part-') or (to.exists() and to.stat().st_mtime > f.stat().st_mtime):
        continue
    a = np.asarray(Image.open(f).convert('RGB'), dtype=np.float32) / 255
    Image.fromarray((develop(a, i) * 255 + 0.5).astype(np.uint8)).save(to, quality=95, subsampling=0)
    print(to)
