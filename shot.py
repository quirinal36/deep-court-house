"""Builds the house (or some of its modules) and photographs it with Cycles.

  blender -b -P studio/shot.py -- --modules arch,site --cam front --out front.png
      --modules all | comma list      which house/*.py modules to build
      --cam name[,name]               cameras from house/cameras.py (one file each if several)
      --eye x,y,z --look x,y,z --fov 70   a camera of your own instead
      --light day|morning|soft|dusk   overrides the camera's light
      --res 1280x720 --spp 96 --ev 0.3 --clay --pano --save file.blend --no-render
Pictures go to studio/out/. Only one render uses the graphics card at a time (out/gpu.lock), so
several of these may be started together.
"""
import argparse
import importlib
import math
import os
import sys
import time
import pathlib

import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MODULES = ['arch', 'site', 'living', 'kitchen', 'entrance', 'upper']


class gpu:
    """Waits its turn for the graphics card."""

    def __enter__(self):
        import msvcrt

        (HERE / 'out').mkdir(exist_ok=True)
        self.f = open(HERE / 'out' / 'gpu.lock', 'a+')
        start = time.time()
        while True:
            try:
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(1.5)
        print('GPU after %.0f s' % (time.time() - start), flush=True)

    def __exit__(self, *_):
        import msvcrt

        self.f.seek(0)
        msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
        self.f.close()


def setup(scene, spp=96, res=(1280, 720)):
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    c.device = 'GPU'
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.015
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = True
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 12
    c.diffuse_bounces = 6
    c.glossy_bounces = 5
    c.transmission_bounces = 6
    c.transparent_max_bounces = 24
    c.sample_clamp_indirect = 8
    c.caustics_reflective = c.caustics_refractive = False
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            scene.view_settings.look = look
            break
        except TypeError:
            pass


def balance(scene, kelvin, tint=4):
    """The photographer's white balance: the colour of light that is to look white."""
    v = scene.view_settings
    v.use_white_balance = kelvin != 6500  # 6500 means: leave the colours alone (export.py relies on it)
    v.white_balance_temperature = kelvin
    v.white_balance_tint = tint  # Blender's own 10 leaves cream walls pink


def camera(name, spec):
    d = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    eye, look = Vector(spec['eye']), Vector(spec['look'])
    o.location = eye
    d.sensor_fit = 'HORIZONTAL'
    d.angle = math.radians(spec.get('fov', 70))
    d.clip_start, d.clip_end = 0.03, 2000
    if spec.get('level'):
        # Verticals stay vertical, as with an architect's shift lens.
        flat = Vector((look.x, look.y, eye.z))
        o.rotation_euler = (flat - eye).to_track_quat('-Z', 'Y').to_euler()
        rise = (look.z - eye.z) / (flat - eye).length
        d.shift_y = rise / (2 * math.tan(d.angle / 2))
    else:
        o.rotation_euler = (look - eye).to_track_quat('-Z', 'Y').to_euler()
    if spec.get('dof'):
        d.dof.use_dof = True
        d.dof.focus_distance = (look - eye).length
        d.dof.aperture_fstop = spec['dof']
    if spec.get('pano'):
        d.type = 'PANO'
        d.panorama_type = 'EQUIRECTANGULAR'
        o.rotation_euler = (math.pi / 2, 0, 0)  # the picture's middle looks north
    return o


def build(names, light):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from house import light as lights

    for n in names:
        t = time.time()
        importlib.import_module('house.' + n).build()
        print('built %s in %.1f s' % (n, time.time() - t), flush=True)
    importlib.import_module('house.tidy').part()
    return lights.sky(light)


def relight(name):
    from house import light as lights

    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith('sun')]:
        bpy.data.objects.remove(o)
    lights.sky(name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--modules', default='all')
    p.add_argument('--cam', default='')
    p.add_argument('--eye'), p.add_argument('--look'), p.add_argument('--fov', type=float, default=70)
    p.add_argument('--light'), p.add_argument('--res', default='1280x720')
    p.add_argument('--spp', type=int, default=96), p.add_argument('--ev', type=float)
    p.add_argument('--wb', type=float), p.add_argument('--sky', type=float), p.add_argument('--out', default='shot.png'), p.add_argument('--save')
    p.add_argument('--clay', action='store_true'), p.add_argument('--pano', action='store_true')
    p.add_argument('--no-render', action='store_true'), p.add_argument('--level', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    from house.cameras import CAMERAS

    names = [m for m in MODULES if (HERE / 'house' / (m + '.py')).exists()] if a.modules == 'all' else a.modules.split(',')
    for n in names:
        importlib.import_module('house.' + n)  # modules add viewpoints of their own
    from house import mats

    assert not mats.clashes(), 'finishes defined twice: %s' % mats.clashes()
    if a.eye:
        vec = lambda s: tuple(float(v) for v in s.split(','))
        shots = [('own', dict(eye=vec(a.eye), look=vec(a.look), fov=a.fov, level=a.level, light=a.light or 'day'))]
    else:
        shots = [(n, CAMERAS[n]) for n in a.cam.split(',') if n]
    light = a.light or (shots[0][1].get('light', 'day') if shots else 'day')
    build(names, light)
    if a.sky:
        next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND').inputs['Strength'].default_value = a.sky
    scene = bpy.context.scene
    setup(scene, a.spp, tuple(int(v) for v in a.res.split('x')))
    if a.clay:
        m = bpy.data.materials.new('clay')
        bpy.context.view_layer.material_override = m
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
    if a.no_render:
        return
    out = HERE / 'out' / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with gpu():
        now = light
        for name, spec in shots:
            if (a.light or spec.get('light', 'day')) != now:
                now = a.light or spec.get('light', 'day')
                relight(now)
            scene.camera = camera(name, {**spec, 'pano': a.pano or spec.get('pano')})
            scene.view_settings.exposure = a.ev if a.ev is not None else spec.get('ev_' + now, spec.get('ev', 0))
            balance(scene, a.wb or spec.get('wb_' + now, spec.get('wb', 6500)))
            scene.render.filepath = str(out if len(shots) == 1 else out.with_stem(out.stem + '-' + name))
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print('saved %s in %.0f s' % (scene.render.filepath, time.time() - t), flush=True)


if __name__ == '__main__':
    main()
