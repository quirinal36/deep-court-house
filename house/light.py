"""Sky and sun. The HDRI gives the sky, with its sun clipped out; a lamp gives the sun, so that
shadows are sharp, the noise is low and the hour can be chosen."""
import math

import bpy
from mathutils import Vector

from .lib import ASSETS, link

# sun: compass bearing it shines FROM (180 = south, the road side), height above the horizon.
SKIES = {
    'day': dict(hdri='kloofendal_48d_partly_cloudy_puresky', sun=4.2, color=(1.0, 0.93, 0.84), bearing=214, height=43,
                sky=1.25, clip=6.0, angle=0.6),
    'morning': dict(hdri='kloofendal_43d_clear_puresky', sun=4.0, color=(1.0, 0.89, 0.76), bearing=128, height=34,
                    sky=0.8, clip=6.0, angle=0.6),
    'soft': dict(hdri='kloofendal_48d_partly_cloudy_puresky', sun=0.8, color=(1.0, 0.95, 0.9), bearing=205, height=48,
                 sky=1.25, clip=3.0, angle=12),
    'dusk': dict(hdri='qwantani_dusk_2_puresky', sun=0.0, color=(1, 0.7, 0.5), bearing=262, height=2, sky=0.12, clip=40.0, angle=2),
}


def brightest(img):
    """Direction of the HDRI's sun as (bearing offset, elevation) in degrees."""
    import numpy as np

    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    v = px.reshape(h, w, 4)[:, :, :3].sum(axis=2)
    y, x = np.unravel_index(np.argmax(v), v.shape)
    return x / w * 360, y / h * 180 - 90


def sky(name='day'):
    s = SKIES[name]
    scene = bpy.context.scene
    world = bpy.data.worlds.new('sky ' + name)
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    nodes, join = tree.nodes, tree.links.new
    back = next(n for n in nodes if n.type == 'BACKGROUND')
    back.inputs['Strength'].default_value = s['sky']
    img = bpy.data.images.load(str(next((ASSETS / s['hdri']).glob('*.hdr'))), check_existing=True)
    env = nodes.new('ShaderNodeTexEnvironment')
    env.image = img
    turn = nodes.new('ShaderNodeMapping')
    coord = nodes.new('ShaderNodeTexCoord')
    join(coord.outputs['Generated'], turn.inputs['Vector'])
    join(turn.outputs['Vector'], env.inputs['Vector'])
    u, _ = brightest(img)
    # Blender's equirect: u = 0.5 looks along +X... the picture's sun sits at angle 180 - u
    # (counter-clockwise from +X); the wanted bearing is 90 - bearing in the same measure.
    turn.inputs['Rotation'].default_value = (0, 0, math.radians((180 - u) - (90 - s['bearing'])))
    clip = nodes.new('ShaderNodeVectorMath')
    clip.operation = 'MINIMUM'
    clip.inputs[1].default_value = (s['clip'],) * 3
    join(env.outputs['Color'], clip.inputs[0])
    if name in ('day', 'soft'):
        # What the camera sees of the sky is paler and brighter than what lights the house, as when a
        # photograph is exposed for the building; light and reflections keep the sky as it is.
        pale = nodes.new('ShaderNodeHueSaturation')
        pale.inputs['Saturation'].default_value, pale.inputs['Value'].default_value = 0.45, 3.2
        seen = nodes.new('ShaderNodeLightPath')
        join(seen.outputs['Is Camera Ray'], pale.inputs['Fac'])
        join(clip.outputs['Vector'], pale.inputs['Color'])
        join(pale.outputs['Color'], back.inputs['Color'])
    else:
        join(clip.outputs['Vector'], back.inputs['Color'])
    if s['sun'] > 0:
        d = bpy.data.lights.new('sun', 'SUN')
        d.energy = s['sun']
        d.color = s['color']
        d.angle = math.radians(s['angle'])
        o = bpy.data.objects.new('sun', d)
        o.rotation_euler = toward(name).to_track_quat('Z', 'Y').to_euler()
        link(o, 'Light')
    return s


def toward(name):
    """Unit vector from the house towards the sun."""
    s = SKIES[name]
    b, h = math.radians(s['bearing']), math.radians(s['height'])
    return Vector((math.sin(b) * math.cos(h), math.cos(b) * math.cos(h), math.sin(h)))
