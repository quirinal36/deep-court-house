"""The house's finishes. mat('name') returns a material, made on first use.

Scanned finishes are described in SCANS: which scan, how many metres one repeat covers, and how it
is tuned. The web viewer reads the same table (written to out/finishes.json by export.py), so a
finish is only ever tuned here. Colours are LINEAR rgb unless given as '#sRGB'.
"""
import bpy

from .lib import ASSETS, STUDIO


def srgb(h):
    v = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


# name: scan, metres per repeat, then optional:
#   turn    degrees to rotate the scan (veneers have their grain along v)
#   color   multiplies the scan; flat=1 replaces the scan's colour by it, flat=0.5 goes half way
#   contrast  how strongly the scan's light and dark show (1 as scanned, 0 none); needs color
#   rough   (low, high): the scan's roughness is mapped into this range
#   normal  strength of the scanned normal map;  bump  metres of relief from the displacement map
#   metal, coat, sheen, spec, sss
SCANS = {
    # floors and timber
    'oak_floor': dict(scan='oak_veneer_01', size=1.1, color='#ba8a57', flat=0.9, contrast=0.55, rough=(0.30, 0.52), normal=0.5, coat=0.10),
    'oak_stair': dict(scan='oak_veneer_01', size=1.0, color='#ba8856', flat=0.9, contrast=0.55, rough=(0.30, 0.50), normal=0.5, coat=0.10),
    'oak_panel': dict(scan='white_oak_veneer', size=1.2, color='#e2b27a', flat=0.35, rough=(0.36, 0.55), normal=0.35),
    'oak_shelf': dict(scan='oak_wood_planks', size=1.6, color='#b98a58', flat=0.35, rough=(0.38, 0.6), normal=0.5),
    'walnut': dict(scan='mocha_oak_veneer', size=1.0, color='#674a34', flat=0.85, contrast=1.8, rough=(0.30, 0.5), normal=0.5, coat=0.08, turn=90),
    'walnut_dark': dict(scan='mocha_oak_veneer', size=1.0, color='#3f2c1c', flat=0.85, contrast=1.8, rough=(0.34, 0.55), normal=0.5, turn=90),
    'deck': dict(scan='oak_wood_planks', size=1.4, color='#8a7b6c', flat=0.8, rough=(0.6, 0.9), normal=1.0),
    # masonry
    'stucco_dark': dict(scan='stucco_spray', size=2.8, color='#484b4e', flat=1.0, contrast=0.35, rough=(0.7, 0.95), normal=1.2, bump=0.012),
    'stucco_cream': dict(scan='stucco_spray', size=1.5, color='#e8e1d2', flat=1.0, contrast=0.18, rough=(0.75, 0.95), normal=0.7, bump=0.002),
    'plaster_cream': dict(scan='white_plaster_rough_01', size=2.6, color='#f1ecda', flat=1.0, contrast=0.12, rough=(0.66, 0.85), normal=0.22),
    'plaster_white': dict(scan='white_plaster_rough_01', size=2.6, color='#f2efe8', flat=1.0, contrast=0.12, rough=(0.66, 0.85), normal=0.2),
    'concrete_white': dict(scan='concrete_wall_006', size=2.4, color='#d9d8d3', flat=0.72, rough=(0.6, 0.85), normal=0.5),
    'site_concrete': dict(scan='smooth_concrete_floor', size=3.1, color='#d6d4cc', flat=1.0, contrast=0.06, rough=(0.62, 0.88), normal=0.10),
    'concrete_floor': dict(scan='smooth_concrete_floor', size=3.4, color='#8f8d8a', flat=1.0, contrast=0.35, rough=(0.34, 0.66), normal=0.3),
    'porcelain_dark': dict(scan='brushed_concrete', size=1.8, color='#46474b', flat=1.0, contrast=0.35, rough=(0.35, 0.6), normal=0.25),
    'paver': dict(scan='concrete_wall_006', size=2.0, color='#bdbab2', flat=0.8, contrast=0.8, rough=(0.7, 0.95), normal=0.9),
    'sidewalk': dict(scan='rectangular_paving', size=2.0, color='#b7aa9e', flat=0.35, rough=(0.7, 0.95), normal=1.0),
    'curb': dict(scan='concrete_pavement', size=2.2, color='#b5b3ac', flat=0.4, rough=(0.7, 0.95), normal=0.8),
    'asphalt': dict(scan='clean_asphalt', size=2.6, color='#73757a', flat=0.35, rough=(0.72, 0.95), normal=1.0),
    # ground
    'gravel_roof': dict(scan='bicolour_gravel', size=1.3, color='#a9aaa6', flat=0.45, rough=(0.8, 1), normal=1.4, bump=0.01),
    'gravel_ground_black': dict(scan='gravel_floor_02', size=1.2, color='#2b2c2f', flat=0.85, rough=(0.6, 0.9), normal=1.5, bump=0.01),
    'gravel_ground_grey': dict(scan='bicolour_gravel', size=1.2, color='#7e8285', flat=0.5, rough=(0.75, 1), normal=1.5, bump=0.01),
    'soil': dict(scan='gravel_floor_02', size=2.6, color='#b48d61', flat=1.0, contrast=0.5, rough=(0.85, 1), normal=1.0),
    'mulch': dict(scan='forrest_ground_01', size=1.8, rough=(0.8, 1), normal=1.2),
    'lawn': dict(scan='leafy_grass', size=2.2, rough=(0.75, 1), normal=1.0),
    # soft things
    'leather_black': dict(scan='fabric_leather_02', size=1.1, color='#17181a', flat=1.0, rough=(0.26, 0.5), normal=0.9),
    'leather_brown': dict(scan='brown_leather', size=0.6, rough=(0.35, 0.6), normal=0.8),
    'linen_beige': dict(scan='rough_linen', size=0.5, color='#b7a996', flat=0.6, rough=(0.8, 1), normal=0.8, sheen=0.3, thin=0.35),
    'linen_white': dict(scan='rough_linen', size=0.5, color='#eeebe4', flat=0.85, rough=(0.8, 1), normal=0.6, sheen=0.3, thin=0.45),
    'linen_grey': dict(scan='rough_linen', size=0.45, color='#85888a', flat=0.8, rough=(0.8, 1), normal=0.8, sheen=0.3),
    'linen_rose': dict(scan='rough_linen', size=0.45, color='#d9b9b4', flat=0.85, rough=(0.75, 1), normal=0.4, sheen=0.4),
    'rug_wool': dict(scan='rough_linen', size=0.25, color='#a39c90', flat=0.7, rough=(0.9, 1), normal=1.6, sheen=0.5),
}

# name: plain finishes. (colour, roughness, metallic, extra principled inputs)
PLAIN = {
    'frame_dark': ('#2b2d30', 0.42, 0.55, {}),  # anodised aluminium
    'cap_metal': ('#d6d8d7', 0.45, 0.15, {}),
    'steel_satin': ('#b9b8b4', 0.28, 1.0, {}),
    'steel_black': ('#1d1e20', 0.38, 0.6, {}),
    'steel_navy': ('#1c2130', 0.36, 0.35, {}),  # the entrance door
    'chrome': ('#e4e4e4', 0.06, 1.0, {}),
    'bronze': ('#8b7660', 0.30, 1.0, {}),
    'brass': ('#b98f4e', 0.28, 1.0, {}),
    'rubber': ('#0c0c0d', 0.7, 0, {}),
    'laminate_slate': ('#4c524f', 0.48, 0, {}),  # the TV wall
    'laminate_cream': ('#f2edda', 0.42, 0, {}),  # folding kitchen doors
    'laminate_white': ('#e9e9e6', 0.40, 0, {}),  # wardrobes
    'laminate_black': ('#1b1c1d', 0.42, 0, {}),
    'linoleum_blue': ('#47525d', 0.5, 0, {}),  # study desks
    'solid_taupe': ('#8d8171', 0.35, 0, {}),  # vanity
    'ceiling_white': ('#f4f4e6', 0.9, 0, {}),
    'shutter_white': ('#dcdddd', 0.45, 0.1, {}),
    'ceramic_white': ('#eeece6', 0.12, 0, {'Coat Weight': 0.5}),
    'ceramic_black': ('#151515', 0.35, 0, {'Coat Weight': 0.3}),
    'paper': ('#efe9dc', 0.85, 0, {}),
    'plastic_white': ('#e8e8e8', 0.35, 0, {}),
    'plastic_black': ('#161617', 0.35, 0, {}),
    'foam_black': ('#0d0d0e', 0.95, 0, {}),
    'screen_off': ('#050607', 0.09, 0, {'Coat Weight': 1.0, 'Coat Roughness': 0.03}),
    'lacquer_green': ('#3d4a36', 0.4, 0.2, {}),  # garden chairs
    'road_white': ('#dcdcd8', 0.7, 0, {}),
    'road_yellow': ('#d19a2c', 0.7, 0, {}),
    'neighbour_red': ('#a14a38', 0.85, 0, {}),
    'neighbour_white': ('#d9d8d4', 0.85, 0, {}),
    'neighbour_grey': ('#8e9092', 0.85, 0, {}),
    'gravel_black': ('#24262a', 0.62, 0, {}),
    'gravel_grey': ('#85888a', 0.8, 0, {}),
    'tyre': ('#111112', 0.85, 0, {}),
}

# name: (colour, strength) for things that glow themselves; light the room with lib's lamps.
GLOW = {'glow_warm': ((1.0, 0.78, 0.52), 14.0), 'glow_soft': ((1.0, 0.86, 0.70), 4.0), 'glow_white': ((1.0, 0.95, 0.88), 6.0)}

_made = {}


def clashes():
    """Names registered both as a scan and as a plain finish: one module would silently get the other's."""
    return sorted((set(SCANS) & set(PLAIN)) | ((set(SCANS) | set(PLAIN)) & set(GLOW)))


def mat(name):
    if name in _made and _made[name].name in bpy.data.materials:
        return _made[name]
    if name in SCANS:
        m = scanned(name, SCANS[name])
    elif name in PLAIN:
        m = plain(name, *PLAIN[name])
    elif name in GLOW:
        m = plain(name, '#ffffff', 0.5, 0, {'Emission Color': (*GLOW[name][0], 1), 'Emission Strength': GLOW[name][1]})
    elif name in ('glass', 'glass_frosted', 'glass_dark'):
        m = glass(name)
    elif name in ('water',):
        m = plain(name, '#0c1214', 0.03, 0, {})
    else:
        raise KeyError('no finish called %r; add it to house/mats.py' % name)
    _made[name] = m
    return m


def color_of(c):
    return srgb(c) if isinstance(c, str) else c


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    return m, m.node_tree, nodes, shader


def _tinted(tree, color_socket, shader):
    """Multiplies by the mesh's 'tint' colours. A mesh without them reads as alpha 0 and stays as is."""
    attr = tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'tint'
    mix = tree.nodes.new('ShaderNodeMix')
    mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
    tree.links.new(attr.outputs['Alpha'], mix.inputs['Factor'])
    if hasattr(color_socket, 'links'):
        tree.links.new(color_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = color_socket
    tree.links.new(attr.outputs['Color'], mix.inputs[7])
    tree.links.new(mix.outputs[2], shader.inputs['Base Color'])


def plain(name, color, rough, metal, extra):
    m, tree, nodes, shader = _new(name)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    for k, v in extra.items():
        shader.inputs[k].default_value = v
    if 'Emission Strength' not in extra:
        _tinted(tree, (*color_of(color), 1), shader)
        # Nothing real is equally smooth all over: handling and dust vary the gloss a little.
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 5
        noise.inputs['Detail'].default_value = 4
        coord = nodes.new('ShaderNodeTexCoord')
        tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        span = nodes.new('ShaderNodeMapRange')
        span.inputs['To Min'].default_value = max(0.02, rough * 0.86)
        span.inputs['To Max'].default_value = min(1, rough * 1.14)
        tree.links.new(noise.outputs['Fac'], span.inputs['Value'])
        tree.links.new(span.outputs['Result'], shader.inputs['Roughness'])
    return m


def image(scan, kind, data=False):
    kinds = ('_diff_', '_albedo_') if kind == 'diff' else ('_%s_' % kind,)
    path = next(p for p in sorted([*(ASSETS / scan).glob('*.*'), *(STUDIO / 'made' / scan).glob('*.*')]) if any(k in p.name for k in kinds))
    img = bpy.data.images.load(str(path), check_existing=True)
    if data:
        img.colorspace_settings.name = 'Non-Color'
    return img


def scanned(name, s):
    m, tree, nodes, shader = _new(name)
    new, join = nodes.new, tree.links.new
    uv = new('ShaderNodeUVMap')
    uv.uv_map = 'uv'
    place = new('ShaderNodeMapping')
    place.inputs['Scale'].default_value = (1 / s['size'],) * 3
    place.inputs['Rotation'].default_value = (0, 0, s.get('turn', 0) * 0.0174533)
    join(uv.outputs['UV'], place.inputs['Vector'])

    def tex(kind, data):
        n = new('ShaderNodeTexImage')
        n.image = image(s['scan'], kind, data)
        join(place.outputs['Vector'], n.inputs['Vector'])
        return n

    color = tex('diff', False).outputs['Color']
    if 'color' in s:
        # flat: how much of the scan's own hue is given up for ours. Its light and dark stay,
        # relative to the scan's mean, so grain and stains survive the change of colour.
        rgb, flat = color_of(s['color']), s.get('flat', 0)
        mean = average(s['scan'])
        luma = new('ShaderNodeRGBToBW')
        join(color, luma.inputs['Color'])
        gain = new('ShaderNodeMath')
        gain.operation = 'DIVIDE'
        join(luma.outputs['Val'], gain.inputs[0])
        gain.inputs[1].default_value = max(0.02, 0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2])
        level = new('ShaderNodeMath')
        level.operation = 'POWER'
        join(gain.outputs['Value'], level.inputs[0])
        level.inputs[1].default_value = s.get('contrast', 1)
        gain = level
        ours = new('ShaderNodeVectorMath')
        ours.operation = 'SCALE'
        ours.inputs[0].default_value = rgb
        join(gain.outputs['Value'], ours.inputs['Scale'])
        theirs = new('ShaderNodeVectorMath')
        theirs.operation = 'MULTIPLY'
        join(color, theirs.inputs[0])
        theirs.inputs[1].default_value = [c / max(0.02, g) for c, g in zip(rgb, mean)]
        mix = new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs['Factor'].default_value = flat
        join(theirs.outputs['Vector'], mix.inputs[6])
        join(ours.outputs['Vector'], mix.inputs[7])
        color = mix.outputs[2]
    _tinted(tree, color, shader)
    low, high = s.get('rough', (0.3, 0.9))
    span = new('ShaderNodeMapRange')
    span.inputs['To Min'].default_value, span.inputs['To Max'].default_value = low, high
    join(tex('rough', True).outputs['Color'], span.inputs['Value'])
    join(span.outputs['Result'], shader.inputs['Roughness'])
    nor = new('ShaderNodeNormalMap')
    nor.uv_map = 'uv'
    nor.inputs['Strength'].default_value = s.get('normal', 1)
    join(tex('nor_gl', True).outputs['Color'], nor.inputs['Color'])
    normal = nor.outputs['Normal']
    if s.get('bump'):
        bump = new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = s['bump']
        join(tex('disp', True).outputs['Color'], bump.inputs['Height'])
        join(normal, bump.inputs['Normal'])
        normal = bump.outputs['Normal']
    join(normal, shader.inputs['Normal'])
    shader.inputs['Metallic'].default_value = s.get('metal', 0)
    shader.inputs['Coat Weight'].default_value = s.get('coat', 0)
    shader.inputs['Coat Roughness'].default_value = 0.25
    shader.inputs['Sheen Weight'].default_value = s.get('sheen', 0)
    if s.get('thin'):
        # Cloth with the sun behind it glows.
        out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        through = new('ShaderNodeBsdfTranslucent')
        join(shader.inputs['Base Color'].links[0].from_socket, through.inputs['Color'])
        mix = new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = s['thin']
        join(shader.outputs['BSDF'], mix.inputs[1])
        join(through.outputs['BSDF'], mix.inputs[2])
        join(mix.outputs['Shader'], out.inputs['Surface'])
    return m


_means = {}


def average(scan):
    """Mean linear colour of a scan."""
    if scan not in _means:
        import numpy as np

        img = image(scan, 'diff')
        px = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(px)
        v = px.reshape(-1, 4)[::97, :3]
        _means[scan] = tuple(
            float(c) for c in np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).mean(axis=0))
    return _means[scan]


def glass(name):
    """Thin architectural glass: reflects by angle, lets light and shadow rays straight through
    (no caustics to wait for), and is faintly green like the float glass in the film."""
    m, tree, nodes, shader = _new(name)
    nodes.remove(shader)
    out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    tone = {'glass': (0.982, 0.99, 0.984, 1), 'glass_frosted': (0.95, 0.96, 0.95, 1), 'glass_dark': (0.12, 0.13, 0.14, 1)}[name]
    clear = nodes.new('ShaderNodeBsdfTransparent')
    clear.inputs['Color'].default_value = tone
    if name == 'glass_frosted':
        clear = nodes.new('ShaderNodeBsdfTranslucent')
        clear.inputs['Color'].default_value = tone
    gloss = nodes.new('ShaderNodeBsdfGlossy')
    gloss.inputs['Roughness'].default_value = 0.0 if name != 'glass_frosted' else 0.35
    fresnel = nodes.new('ShaderNodeFresnel')
    # The node turns the index over on back faces, which would make a thin pane reflect totally.
    side = nodes.new('ShaderNodeNewGeometry')
    ior = nodes.new('ShaderNodeMapRange')
    ior.inputs['To Min'].default_value, ior.inputs['To Max'].default_value = 1.5, 1 / 1.5
    tree.links.new(side.outputs['Backfacing'], ior.inputs['Value'])
    tree.links.new(ior.outputs['Result'], fresnel.inputs['IOR'])
    mix = nodes.new('ShaderNodeMixShader')
    tree.links.new(fresnel.outputs['Fac'], mix.inputs['Fac'])
    tree.links.new(clear.outputs[0], mix.inputs[1])
    tree.links.new(gloss.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def picture(name, path, rough=0.6):
    """A material showing an image over the object's 0..1 UVs (map named 'uv'): art, screens, book covers."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, tree, nodes, shader = _new(name)
    uv = nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'uv'
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tree.links.new(uv.outputs['UV'], tex.inputs['Vector'])
    tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = rough
    return m
