"""A short film of the photographs: slow camera moves and soft cuts, 1920x1080, without sound.

  python film.py [out/stills] [out/film.mp4] [--quick]      --quick: small and coarse, to look at the cutting
Views that are not finished yet are left out, so it can be made at any time and again at the end.
"""
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS, HOLD, FADE = 30, 4.4, 0.9  # seconds that a picture stands, and that two of them blend
# The way through the house, from the road by day to the road at dusk. Moves: in, out, left, right, up, down.
CUT = '''film_front:in front:right corner:in court_door:in court_film:down entrance_hall:in study_film:left hall:in painting:out
living:in living_tv:left living_well:up living_hall:right living_garden:in dining:left kitchen_film:in kitchen_range:right deck:in
stair_up:up landing:in wife:right family:left tunnel:in son:right daughter:left daughter_bed:in vanity_basin:left master:right
front-dusk:in court_door-dusk:in dining-dusk:left living-dusk:in kitchen_film-dusk:right master-dusk:left deck-dusk:in film_front-dusk:out'''.split()


def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/malgun%s.ttf' % ('bd' if bold else 'sl'), size)


def card(size, lines):
    """A plain title: (text, height of the letters, bold) lines on the dark of the house's render."""
    w, h = size
    im = Image.new('RGB', size, (24, 26, 28))
    d = ImageDraw.Draw(im)
    gaps = [round(s * 1.75 * h / 1080) for _, s, _ in lines]
    y = (h - sum(gaps)) / 2
    for (text, s, bold), g in zip(lines, gaps):
        d.text((w / 2, y + g / 2), text, font=font(round(s * h / 1080), bold), fill=(238, 234, 226), anchor='mm')
        y += g
    return np.asarray(im, np.float32)


class Shot:
    """One photograph and a slow, even move over it. Never enlarged beyond its own pixels."""

    def __init__(self, path, move, size):
        self.im, self.size = Image.open(path).convert('RGB'), size
        W, H = self.im.size
        full = min(W, H * size[0] / size[1])
        tight = full * (0.9 if move in ('in', 'out') else 0.92)
        box = lambda w, x, y: ((W - w) * x, (H - w * size[1] / size[0]) * y, w)
        self.a, self.b = {
            'in': (box(full, 0.5, 0.5), box(tight, 0.5, 0.5)), 'out': (box(tight, 0.5, 0.5), box(full, 0.5, 0.5)),
            'left': (box(tight, 1, 0.5), box(tight, 0, 0.5)), 'right': (box(tight, 0, 0.5), box(tight, 1, 0.5)),
            'up': (box(tight, 0.5, 1), box(tight, 0.5, 0)), 'down': (box(tight, 0.5, 0), box(tight, 0.5, 1)),
        }[move]

    def frame(self, t):
        x, y, w = (p + (q - p) * t for p, q in zip(self.a, self.b))
        h = w * self.size[1] / self.size[0]
        W, H = self.im.size
        return np.asarray(self.im.resize(self.size, Image.LANCZOS, box=(max(x, 0), max(y, 0), min(x + w, W), min(y + h, H))), np.float32)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    quick = '--quick' in sys.argv
    here = pathlib.Path(__file__).resolve().parent
    source = pathlib.Path(args[0]) if args else here / 'out/stills'
    target = pathlib.Path(args[1]) if len(args) > 1 else here / 'out/film.mp4'
    size, fps = ((640, 360), 6) if quick else ((1920, 1080), FPS)
    missing = [c.split(':')[0] for c in CUT if not (source / (c.split(':')[0] + '.jpg')).exists()]
    if missing:
        print('not there yet, left out:', ' '.join(missing))
    title = card(size, [('깊은마당집', 92, True), ('전주', 34, False)])
    end = card(size, [('깊은마당집', 54, True), ('원설계  일상건축사사무소 최정인', 30, False), ('공개된 영상을 보고 다시 그린 집입니다. 실제 사진이 아닙니다.', 26, False)])
    shots = [lambda t: title]
    for c in CUT:
        name, move = c.split(':')
        if name not in missing:
            shots.append((lambda p, m: lambda t, keep={}: (keep.get('s') or keep.setdefault('s', Shot(p, m, size))).frame(t))(source / (name + '.jpg'), move))
    shots.append(lambda t: end)
    step, length = HOLD - FADE, HOLD
    total = step * len(shots) + FADE
    out = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size, '-r', str(fps), '-i', '-', '-an',
                            '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(target)], stdin=subprocess.PIPE)
    for f in range(round(total * fps)):
        now = f / fps
        i = min(int(now / step), len(shots) - 1)
        inside = now - i * step
        picture = shots[i](min(inside / length, 1))
        if inside < FADE:
            k = inside / FADE
            k = k * k * (3 - 2 * k)
            before = shots[i - 1](min((inside + step) / length, 1)) if i else np.zeros_like(picture)
            picture = before + (picture - before) * k
        elif i > 1:
            shots[i - 2] = None  # its photograph is no longer needed
        if total - now < 1:
            picture = picture * (total - now)
        out.stdin.write(np.clip(picture + 0.5, 0, 255).astype(np.uint8).tobytes())
    out.stdin.close()
    assert out.wait() == 0
    print('%s: %d pictures, %.0f s' % (target, len(shots) - 2, total))


if __name__ == '__main__':
    main()
