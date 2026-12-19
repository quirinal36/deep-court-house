"""The photographs for the hand-over, large and unattended. A run that was broken off goes on where it stopped.

  blender -b --factory-startup -P final.py -- [--light day] [--only living,hall] [--res 2880x1800] [--spp 256] [--again]
Pictures go to out/final/<name>.png (by day) and out/final/<name>-dusk.png; a finished picture is not made again
unless --again is given. develop.py then makes the JPEGs. `--list` prints what is still to do.
"""
import argparse
import importlib
import pathlib
import sys
import time

import bpy

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shot
from house.cameras import CAMERAS

# In the order they matter, so that a night cut short still leaves the best ones.
DAY = '''living front living_tv kitchen_film court_door hall tunnel film_front family study_film living_hall deck stair_up dining
master entrance_hall son vanity_basin corner daughter wife hall_end living_well kitchen_range film_road living_garden painting court_film stair_foot court_stair study
daughter_bed son_desk landing master_bed vanity living_back kitchen_window'''.split()
DUSK = 'front dining court_door living kitchen_film film_front master deck'.split()


# Viewpoints that the modules add are known once they are imported.


def evening_air():
    """The air before the hills (site.haze) shines of itself, as bright as by day. At dusk it takes the colour that the
    sky has just above the horizon, as export.relight() does for the panoramas."""
    import numpy as np

    nodes = bpy.context.scene.world.node_tree.nodes
    img = next(n for n in nodes if n.type == 'TEX_ENVIRONMENT').image
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    low = px.reshape(h, w, 4)[int(h * 0.505) : int(h * 0.55), :, :3]
    colour = low.mean(axis=(0, 1)) * next(n for n in nodes if n.type == 'BACKGROUND').inputs['Strength'].default_value
    for m in bpy.data.materials:
        mix = m.node_tree and m.node_tree.nodes.get('haze')
        if mix:
            air = mix.inputs[2].links[0].from_node
            air.inputs['Color'].default_value, air.inputs['Strength'].default_value = (*(float(v) for v in colour), 1), 1
    print('evening air', colour, flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--light', default='day'), p.add_argument('--only', default=''), p.add_argument('--out', default='final')
    p.add_argument('--res', default='2880x1800'), p.add_argument('--spp', type=int, default=256)
    p.add_argument('--again', action='store_true'), p.add_argument('--list', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    for n in shot.MODULES:
        importlib.import_module('house.' + n)
    out = HERE / 'out' / a.out
    out.mkdir(parents=True, exist_ok=True)
    wanted = a.only.split(',') if a.only else DAY if a.light == 'day' else DUSK
    missing = [n for n in wanted if n not in CAMERAS]
    if missing:
        print('no such viewpoint, left out:', missing, flush=True)
    target = lambda n: out / (n + ('' if a.light == 'day' else '-' + a.light) + '.png')
    todo = [n for n in wanted if n in CAMERAS and (a.again or not target(n).exists())]
    print('to do:', todo, flush=True)
    if a.list or not todo:
        return
    shot.build(shot.MODULES, a.light)
    s = bpy.context.scene
    shot.setup(s, a.spp, tuple(int(v) for v in a.res.split('x')))
    s.cycles.adaptive_threshold = 0.01
    now = a.light
    if now == 'dusk':
        evening_air()
    for n in todo:
        spec, t = CAMERAS[n], time.time()
        s.camera = shot.camera(n, spec)
        s.view_settings.exposure = spec.get('ev_' + a.light, spec.get('ev', 0))
        if spec.get('light', a.light) != now:
            now = spec.get('light', a.light)
            shot.relight(now)
        shot.balance(s, spec.get('wb_' + a.light, spec.get('wb', 6500)))
        # Rendered beside its place and moved there when whole, so that a cut never leaves half a picture.
        part = target(n).with_name('part-' + target(n).name)
        s.render.filepath = str(part)
        with shot.gpu():
            bpy.ops.render.render(write_still=True)
        part.replace(target(n))
        time.sleep(6)  # whoever waits for the graphics card gets a turn between two pictures
        print('finished %s in %.0f s' % (target(n).name, time.time() - t), flush=True)


if __name__ == '__main__':
    main()
