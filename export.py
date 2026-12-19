"""Turns the house into the raw data of the web viewer: geometry, baked light, reflections,
finishes, walkable floor, plans, panoramas. `node web/make.mjs draft` runs this and packs the result.

  blender -b --factory-startup -P export.py -- --draft|--final [--modules all] [--lights day,dusk]
      [--only geometry,light,probes,backdrop,panos] [--out out/web-raw/draft] [--resume [--again]] [--minutes 9]
      [--cpu] [--quick] [--pano-res 6144] [--pano-spp 96] [--pano-stops living,court [--retake]]

Every finished lightmap, reflection and panorama is noted. With --resume a run that was broken off goes
on where it was (and with --again --only geometry measures the kept house anew, its panoramas staying valid); so does one that stopped by itself after --minutes (exit code 3).

Any module of house/ goes through without special treatment. What an artist may set on an object:
  o['web'] = 'skip'    not exported, and casts no shadow in the baked light (but see part())
  o['web'] = 'thin'    many copies: a share is kept and drawn as instances
  o['door'] = 'name'   pieces that swing together (those in a .../Doors collection are found by their names)
"""
import argparse
import contextlib
import importlib
import json
import math
import os
import pathlib
import pickle
import re
import sys
import time
import zlib

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.geometry import tessellate_polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bake  # noqa: E402
import shot  # noqa: E402
import survey  # noqa: E402
from house import lib, mats, plan  # noqa: E402
from house.stops import OPEN, ROOMS, STOPS  # noqa: E402
from soup import STEP, Shape, Soup, blades, charts, components, coverage, cut, lighten, measure, mend, overlaid, pack, place, shapely, split_long, whole  # noqa: E402

QUALITY = {
    # texels per metre indoors, on the plot, around it, beyond; samples of the maps, of the light's
    # direction, of corners; reflections; how many loose copies, how fine repeated shapes stay, and how
    # many triangles all finely modelled things, and all leaves and twigs, may have together; width of the
    # panoramas by day and at dusk, and their samples; width of the picture of the country, its samples
    'draft': dict(inside=62, plot=34, near=8, far=6, spp=96, spp_bend=32, spp_points=400, probe=1024, probe_spp=64, thin=16000, scan=0.5, heavy=600e3, loose=550e3, pano=(1536, 1536), pano_spp=64, country=4096, country_spp=64, tuft=300),
    'final': dict(inside=80, plot=46, near=12, far=8, spp=192, spp_bend=48, spp_points=800, probe=1024, probe_spp=256, thin=30000, scan=1.0, heavy=1200e3, loose=900e3, pano=(6144, 4096), pano_spp=96, country=8192, country_spp=128, tuft=420),
}
PAGE = 2048
LAYERS = ['site', 'ground', 'upper', 'roof']  # what the model view can lift off
CUT_1, CUT_2 = 2.64, 6.12  # where the storeys come apart: walls end a little above the ceilings ...
STONE = 16  # triangles that each stone of a bed keeps at least
UNDER = 0.03  # ... whose undersides already belong to what is lifted off
NAMES = list(ROOMS)
INDOORS = [i for i, r in enumerate(ROOMS.values()) if not r.get('outside')]
PLOT = (-1.2, -4.5, 20.6, 16.5)
AROUND = 14  # metres beyond the plot that are still lit with some care
FAR_EYE, FAR = (9.6, 6.0, 3.0), 45.0  # within this radius the neighbourhood is real, beyond it a picture taken from here
FAR_BAND = (-7.5, 17.5)  # degrees of elevation that the picture covers

T0 = time.time()


def log(*a):
    print('[web %5.0f s]' % (time.time() - T0), *a, flush=True)


# ================================================================ finishes
LEAVES = ('leaf', 'leaf_far', 'kit_leaf')  # by name: a door is a leaf, too, and a planter no plant
GROWN = (1.75, 1.75, 0.75)


class Materials:
    """Numbers the materials in use and describes them for the viewer."""

    def __init__(self, raw):
        self.ids, self.list, self.raw = {}, [], raw

    def id(self, m):
        name = m.name if m else 'plain grey'
        if name not in self.ids:
            self.ids[name] = len(self.list)
            self.list.append(self.describe(m, name))
        return self.ids[name]

    def describe(self, m, name):
        base = re.sub(r'\.\d{3}$', '', name)
        if base in mats.SCANS:
            s = mats.SCANS[base]
            out = dict(name=base, kind='scan', mean=mats.average(s['scan']), **{k: v for k, v in s.items() if k != 'color'})
            if 'color' in s:
                out['color'] = list(mats.color_of(s['color']))
            found = {key: mats.image(s['scan'], key) for key in ('diff', 'nor_gl', 'rough')}
            out.update(diff=bpy.path.abspath(found['diff'].filepath), nor_gl=bpy.path.abspath(found['nor_gl'].filepath), rough_file=bpy.path.abspath(found['rough'].filepath))
            # Where Blender reads the colours as plain numbers (mats.py may have said so), so must the viewer.
            out['plain_diff'] = found['diff'].colorspace_settings.name == 'Non-Color'
            return out
        if base in mats.PLAIN:
            c, rough, metal, extra = mats.PLAIN[base]
            return dict(name=base, kind='plain', color=list(mats.color_of(c)), rough=rough, metal=metal, coat=extra.get('Coat Weight', 0))
        if base in mats.GLOW:
            c, k = mats.GLOW[base]
            return dict(name=base, kind='glow', color=[v * k for v in c])
        if base in ('glass', 'glass_frosted', 'glass_dark'):
            tone = {'glass': (0.93, 0.965, 0.95), 'glass_frosted': (0.95, 0.96, 0.95), 'glass_dark': (0.12, 0.13, 0.14)}[base]
            return dict(name=base, kind='glass', color=tone, frosted=base == 'glass_frosted')
        if base.endswith('_worn') and base[:-5] in mats.PLAIN:
            c, rough, metal, _ = mats.PLAIN[base[:-5]]
            return dict(name=base, kind='picture', color=[1, 1, 1], rough=rough, metal=metal, coat=0, size=2.0, diff=self.worn(base, mats.color_of(c)))
        if base == 'water':
            return dict(name=base, kind='plain', color=list(mats.srgb('#0c1214')), rough=0.03, metal=0, coat=0)
        return self.guess(m, name)

    def guess(self, m, name):
        """A scan's own material, or one another artist made: its pictures and plain numbers."""
        out = dict(name=name, kind='picture', color=[0.5, 0.5, 0.5], rough=0.6, metal=0, coat=0)
        if not m or not m.node_tree:
            return out
        nodes = m.node_tree.nodes
        sh = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not sh:
            glow = next((n for n in nodes if n.type == 'EMISSION'), None)
            if glow:
                k = glow.inputs['Strength'].default_value
                out.update(kind='glow', color=[v * k for v in glow.inputs['Color'].default_value[:3]])
                pic = self.source(glow.inputs['Color'])
                if pic:
                    out.update(diff=pic[0], color=[k] * 3)
            elif any(n.type in ('BSDF_GLASS', 'BSDF_TRANSPARENT') for n in nodes):
                out.update(kind='glass', color=(0.93, 0.965, 0.95), frosted=False)
            else:
                d = next((n for n in nodes if n.type == 'BSDF_DIFFUSE'), None)
                if d:
                    out['color'] = self.constant(d.inputs['Color'])
            return out
        val = lambda k: sh.inputs[k].default_value
        e = val('Emission Strength')
        if e > 0.01 and (sh.inputs['Emission Color'].links or max(val('Emission Color')[:3]) > 0):
            pic = self.source(sh.inputs['Emission Color'])
            out.update(kind='glow', color=[e] * 3 if pic else [v * e for v in val('Emission Color')[:3]])
            if pic:
                out['diff'] = pic[0]
            return out
        if val('Transmission Weight') > 0.5:
            out.update(kind='glass', color=[max(0.6, v) for v in val('Base Color')[:3]], frosted=val('Roughness') > 0.2)
            return out
        out.update(rough=val('Roughness'), metal=val('Metallic'), coat=val('Coat Weight'), color=self.constant(sh.inputs['Base Color']))
        pic = self.source(sh.inputs['Base Color'])
        if pic:
            out.update(diff=pic[0], color=self.constant(sh.inputs['Base Color'], white=True), **pic[1])
        pic = self.source(sh.inputs['Normal'])
        if pic:
            strength = next((n.inputs['Strength'].default_value for n in nodes if n.type == 'NORMAL_MAP'), 1)
            out.update(nor_gl=pic[0], normal=strength)
        pic = self.source(sh.inputs['Roughness'])
        if pic:
            packed = re.search(r'_arm|orm|metal.*rough', pathlib.Path(pic[0]).stem, re.I)
            out.update(rough_file=pic[0], rough_channel=1 if packed else 0, rough=[0, 1])
        if sh.inputs['Alpha'].links:
            pic = self.source(sh.inputs['Alpha'])
            if pic:
                out.update(alpha=pic[0], alpha_channel=3 if pic[0] == out.get('diff') else 0)
        return out

    def worn(self, name, paint, n=512):
        """Road paint worn through to the asphalt (site.worn), as a picture that repeats every two metres."""
        rnd, f = np.random.default_rng(5), np.hypot(*np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n)))
        a = np.fft.ifft2(np.fft.fft2(rnd.normal(0, 1, (n, n))) / np.maximum(f, 12) ** 1.35 * (f > 0)).real
        there = 0.25 + 0.75 * np.clip((a / a.std() + 1.0) / 0.7, 0, 1)[..., None]
        c = np.array(paint) * there + np.array(mats.srgb('#7d7b79')) * (1 - there)
        c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
        return self.store(name, c)

    def store(self, name, c):
        p = self.raw / 'made' / (name + '.png')
        p.parent.mkdir(parents=True, exist_ok=True)
        img = bpy.data.images.new(name, c.shape[1], c.shape[0])
        img.pixels.foreach_set(np.dstack([c, np.ones(c.shape[:2])]).astype(np.float32).ravel())
        img.filepath_raw, img.file_format = str(p), 'PNG'
        img.save()
        bpy.data.images.remove(img)
        return str(p)

    def constant(self, socket, depth=0, white=False):
        """The fixed colour upstream of a socket; with white=True, what multiplies its picture."""
        if not socket.links or depth > 6:
            v = socket.default_value
            return list(v[:3]) if hasattr(v, '__len__') else [v] * 3
        n = socket.links[0].from_node
        one = [1, 1, 1] if white else [0.5, 0.5, 0.5]
        if n.type == 'VALTORGB':
            es = n.color_ramp.elements
            return [sum(e.color[i] for e in es) / len(es) for i in range(3)]
        if n.type == 'MIX' and n.data_type == 'RGBA':
            a, b = (one if s.links and s.links[0].from_node.type in ('VERTEX_COLOR', 'ATTRIBUTE', 'TEX_IMAGE') and (white or n.blend_type == 'MULTIPLY')
                    else self.constant(s, depth + 1, white) for s in (n.inputs[6], n.inputs[7]))
            if n.blend_type == 'MULTIPLY':
                a = self.constant(n.inputs[6], depth + 1, white)
                return [x * y for x, y in zip(a, b)]
            f = n.inputs[0].default_value
            return [x * (1 - f) + y * f for x, y in zip(a, b)]
        if n.type in ('TEX_IMAGE', 'VERTEX_COLOR', 'ATTRIBUTE'):
            return one
        for s in n.inputs:
            if s.type == 'RGBA':
                return self.constant(s, depth + 1, white)
        return one

    def source(self, socket):
        """First picture upstream of a socket: (file, how it is laid)."""
        seen, queue = set(), [l.from_node for l in socket.links]
        while queue:
            n = queue.pop(0)
            if n in seen:
                continue
            seen.add(n)
            if n.type == 'TEX_IMAGE' and n.image:
                where, v = {}, n.inputs['Vector']
                if v.links and v.links[0].from_node.type == 'MAPPING':
                    mp = v.links[0].from_node
                    where = dict(size=1 / max(1e-6, mp.inputs['Scale'].default_value[0]), turn=math.degrees(mp.inputs['Rotation'].default_value[2]))
                return self.file(n.image), where
            queue += [l.from_node for s in n.inputs for l in s.links]
        return None

    def file(self, img):
        p = pathlib.Path(bpy.path.abspath(img.filepath)) if img.filepath else None
        if p and p.exists() and p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff'):
            return str(p)
        p = self.raw / 'made' / (re.sub(r'\W+', '_', img.name) + '.png')
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(filepath=str(p))
        return str(p)

    def leafy(self, i):
        m = self.list[i]
        return 'alpha' in m and not m['name'].endswith('_pot') or m['name'] in LEAVES

    def stone(self, i):
        return bool(re.search(r'gravel|pebble', self.list[i]['name'], re.I))

    def through(self):
        """Share of light that comes from behind each finish."""
        return np.array([0.45 if self.leafy(i) else m.get('thin', 0) for i, m in enumerate(self.list)], np.float32)

    def beyond(self, i):
        """The colour that light takes on its way through: plants.leaf_mat lets it out yellower and stronger."""
        return GROWN if self.list[i]['name'] in ('leaf', 'leaf_far') else (1, 1, 1)


# ================================================================ reading the scene
DOOR = re.compile(r'^(.+?)_(leaf|lever|rose|pull|lock|handle|knob)(\.\d+)?$')


def beds(materials, limit):
    """The beds of loose stones (plants.stones): marked to be skipped, for they are hundreds of thousands. Of
    these `limit` are kept, large ones first, in a few shapes per bed."""
    found = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.data.attributes.get('which') and 'roof' not in o.name]
    if not found:
        return []
    read = lambda o, key, field, k: (lambda a: (o.data.attributes[key].data.foreach_get(field, a), a.reshape(-1, k))[1])(np.empty(len(o.data.vertices) * k, np.float32))
    sizes = [read(o, 'size', 'value', 1)[:, 0] for o in found]
    low, high = 1e-3, 1e6
    for _ in range(50):
        f = (low * high) ** 0.5
        low, high = (f, high) if sum(np.minimum(1, f * s ** 2).sum() for s in sizes) < limit else (low, f)
    rnd, out = np.random.default_rng(7), []
    for o, size in zip(found, sizes):
        share = np.minimum(1, high * size ** 2)
        ids = np.nonzero(rnd.random(len(size)) < share)[0]
        group = next(m.node_group for m in o.modifiers if m.type == 'NODES')
        kinds = sorted(next(n for n in group.nodes if n.type == 'COLLECTION_INFO').inputs['Collection'].default_value.objects, key=lambda k: k.name)
        kinds = [kinds[i] for i in np.linspace(0, len(kinds) - 1, 5).astype(int)]
        shapes = [Shape(k.data, [materials.id(m) for m in k.data.materials] or [materials.id(None)], k.name) for k in kinds]
        at, turn = read(o, 'position', 'vector', 3) if 'position' in o.data.attributes else None, read(o, 'turn', 'vector', 3)
        for i in ids:
            m = np.eye(4, dtype=np.float32)
            m[:3, :3] = np.array(Euler(turn[i]).to_matrix()) * size[i] * min(1.35, share[i] ** -0.5)
            m[:3, 3] = at[i]
            out.append(dict(shape=shapes[i % len(shapes)], matrix=np.array(o.matrix_world, np.float32) @ m, where=o.users_collection[0].name, web='thin', kept=True, door='', name='', tag=o.name, hinge=None, swing=None))
        log('%s: %d of %d stones' % (o.name, len(ids), len(size)))
    return out


def part(o):
    """What the web makes of an object: '' all of it, 'thin', 'skip', or 'far' for the neighbourhood. The artists'
    marks spare the viewer what is heavy; some of it has become light enough (soup.blades, the radius FAR)."""
    web = o.get('web') or ''
    if web != 'skip' or not o.users_collection:
        return web
    where, name = o.users_collection[0].name, o.name
    if where == 'Site/Planting' and name.startswith('weed') or where == 'Site/Far' and name.startswith(('house', 'car', 'far_tree')):
        away = math.dist(o.matrix_world.translation[:2], FAR_EYE[:2])
        return ('thin' if away < 30 else 'skip') if name.startswith('weed') else 'far' if away < FAR else 'skip'
    if where.startswith('Site/') and re.search(r'(_\d+|_litter)(\.\d+)?$', name) and o.type == 'MESH' and any(m and m.name == 'leaf' for m in o.data.materials):
        return ''  # the other half of a plant's leaves
    return web


def own_green(name):
    """Distant trees differ in colour, as site.far_leaf has it."""
    f = np.random.default_rng(zlib.crc32(name.encode())).random()
    return np.array((1.05, 1.12, 0.85)) * (1 - f) + np.array((2.2, 1.9, 1.05)) * f


def collect(materials, stones=0):
    """Every visible piece of the scene: each shape once, and where its copies stand."""
    shapes, pieces, marks = {}, [], {}

    def mark(o):  # asked for each of hundreds of thousands of copies
        if o.name not in marks:
            marks[o.name] = part(o)
        return marks[o.name]

    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        ob = inst.object
        if ob.type not in ('MESH', 'CURVE', 'FONT', 'SURFACE', 'META') or not inst.show_self:
            continue
        top = (inst.parent if inst.is_instance else ob).original
        web = mark(top) or (mark(ob.original) if inst.is_instance else '')
        if web == 'skip' or top.hide_render or ob.original.hide_render:
            continue
        key = (ob.type, ob.data.as_pointer())
        if key not in shapes:
            me = ob.data if ob.type == 'MESH' else ob.to_mesh()
            ids = [materials.id(s.material) for s in ob.material_slots] or [materials.id(None)]
            shapes[key] = Shape(me, ids, ob.original.data.name)
            if ob.type == 'MESH' and len(ids) == 1 and materials.leafy(ids[0]):
                shapes[key] = blades(me, shapes[key])
            if ob.type != 'MESH':
                ob.to_mesh_clear()
        if not shapes[key].n:
            continue
        where = top.users_collection[0].name if top.users_collection else ''
        door = top.get('door')
        if not door and 'Door' in where:
            hit = DOOR.match(top.name)
            door = hit and hit.group(1)
        pieces.append(dict(shape=shapes[key], matrix=np.array(inst.matrix_world, np.float32), where=where, web=web, door=door or '',
                           name='' if inst.is_instance else top.name, tag=top.name, hinge=top.get('hinge'), swing=top.get('swing')))
    log('%d pieces of %d shapes, %.2f M triangles as built' % (len(pieces), len(shapes), sum(p['shape'].n for p in pieces) / 1e6))
    return pieces + beds(materials, stones)


LIVING = (0.26, 0.26, 4.97, 5.505)  # between its walls: two storeys high, the ceiling lies at 5.5, with a terrace on it
GARAGE = (11.4, 0.0, 19.2, 5.24)


def hung(name, where, lo, hi):
    """The storey with which a thing goes that is fastened to a ceiling, or 0: lamps, their cords, soffits and
    what else would hang in the air once the ceiling is lifted off."""
    floor, room = (where.split('/') + [''])[:2]
    if name.startswith(('pendant', 'family_pendant')) or 'ceiling' in name:
        return 0 if floor == 'Shell' else 2 if lo[2] < CUT_1 and floor == 'L1' else 3
    if name.startswith('fan_'):
        return 3
    if floor == 'L1' and room not in ('Windows', 'Doors', 'Walls'):
        if room == 'Stair' and not name.startswith(('downlight', 'stair_lintel')) or name.startswith('curtain'):
            return 0
        return 2 if 2.36 < lo[2] < CUT_1 and hi[2] > 2.385 else 3 if lo[2] > 6 else 0
    if floor == 'L2' and room not in ('Windows', 'Doors', 'Walls'):
        wife = name.startswith(('wife_air', 'wife_lamp'))
        return 3 if wife or lo[2] > 6.03 and not re.search('blind|track|shelves', name) else 0
    if floor == 'Site' and lo[2] > 2.2 and hi[2] < 2.7:  # tracks and lamps under the garage's ceiling
        x, y = (lo[:2] + hi[:2]) / 2
        return 2 if GARAGE[0] < x < GARAGE[2] and GARAGE[1] < y < GARAGE[3] and 'wall' not in name else 0
    return 0


def layer_of(where, Q, flat=False, tag=''):
    """Storey of points Q in collection `where`; `flat` marks floors and ceilings."""
    z = Q[:, 2]
    lo, hi = Q.min(0), Q.max(0)
    up = hung(tag, where, lo, hi)
    if up:
        return np.full(len(z), up, np.int8)
    fixed = {'Site': 0, 'Test': 0, 'L1': 1, 'L2': 2, 'Roof': 3}.get(where.split('/')[0])
    if fixed == 1 and z.max() > CUT_1 + 0.1:  # filed under the ground floor, but reaching higher, or up there
        fixed = None
    if fixed is not None:
        return np.full(len(z), fixed, np.int8)
    out = np.where(z < CUT_1 - flat * UNDER, 1, np.where(z < CUT_2 - flat * UNDER, 2, 3)).astype(np.int8)
    a, b, c, d = LIVING
    out[(z > 5.49) & (Q[:, 0] > a) & (Q[:, 0] < c) & (Q[:, 1] > b) & (Q[:, 1] < d)] = 3
    return out


def rooms_at(Q):
    """Room index for each point."""
    out = np.full(len(Q), len(ROOMS) - 1, np.int16)
    for i in range(len(NAMES) - 1, -1, -1):
        for a in ROOMS[NAMES[i]]['owns']:
            out[((Q >= a[:3]) & (Q < a[3:])).all(1)] = i
    return out


def cut_planes():
    """Where walls and floors are cut so that each room has its own reflections."""
    out = {}
    for k in (0, 1):
        at = sorted({round(v, 3) for r in ROOMS.values() for a in r['owns'] for v in (a[k], a[k + 3]) if -1 < v < 20})
        out[k] = [v for i, v in enumerate(at) if i == 0 or v - at[i - 1] > 0.12]
    out[2] = [CUT_1, 2.8, CUT_2]
    return out


CUTS = cut_planes()


def budgets(groups, materials, q):
    """How many triangles each finely modelled shape may keep (scans, upholstery, rocks, trees), so that
    all of them together stay within q['heavy'], and leaves and twigs within q['loose']: shared out by
    size, more to what is indoors."""
    heavy, want, loose, least = [], [], [], []
    for group in groups:
        shape = group[0]['shape']
        if shape.n < 1500 or shape.size > 12 or group[0]['web'] == 'thin':
            continue
        kind = materials.list[int(np.bincount(shape.M).argmax())]
        pieces = int(shape.island.max()) + 1
        # Shelves of books and the like are many simple boxes: nothing to take away there.
        outdoors = group[0]['where'].split('/')[0] in ('Site', 'Test', 'Roof')
        if not outdoors and kind['kind'] != 'picture' and pieces > 60 and shape.n / pieces < 26:
            continue
        size = shape.size * max(abs(np.linalg.det(g['matrix'][:3, :3])) ** (1 / 3) for g in group)
        heavy.append((shape, len(group)))
        loose.append(pieces > 30 and shape.n / pieces < 80)
        want.append((0.3 if outdoors else 1.0) * min(size, 5) ** 0.8)
        # A bed of stones is one shape of hundreds of pieces: each needs a few triangles to remain a stone.
        least.append(min(shape.n, max(300, STONE * pieces)) if not loose[-1] else 300)
    if not heavy:
        return {}
    out, loose = {}, np.array(loose)
    for pool, limit, name in ((~loose, q['heavy'], 'fine shapes'), (loose, q['loose'], 'shapes of leaves and twigs')):
        some = [h for h, p in zip(heavy, pool) if p]
        if not some:
            continue
        n, k, w = np.array([h[0].n for h in some]), np.array([h[1] for h in some]), np.array(want)[pool]
        floor_ = np.array(least)[pool]
        keep = lambda f: np.minimum(n, np.maximum(w * f, floor_))
        low, high = 0.0, 1e6
        for _ in range(40):
            f = (low + high) / 2
            low, high = (f, high) if (keep(f) * k).sum() < limit else (low, f)
        log('%d %s: %.2f M triangles reduced to %.2f M' % (len(n), name, (n * k).sum() / 1e6, (keep(low) * k).sum() / 1e6))
        out.update((id(h[0]), int(v)) for h, v in zip(some, keep(low)))
    return out


def thin_shares(groups, limit):
    """What share of each shape's many copies stays, `limit` copies in all: of cobbles more than of gravel."""
    if not groups:
        return {}
    n = np.array([len(g) for g in groups])
    size = np.array([np.median([g['shape'].size * abs(np.linalg.det(g['matrix'][:3, :3])) ** (1 / 3) for g in group]) for group in groups])
    share = lambda f: np.minimum(1, np.maximum(f * size ** 2, 40 / n))
    low, high = 0.0, 1e6
    for _ in range(50):
        f = (low * high) ** 0.5 if low else high / 1e3
        low, high = (f, high) if (share(f) * n).sum() < limit else (low, f)
        if not low and high < 1e-6:
            break
    log('%d small copies, kept: %s' % (n.sum(), ', '.join('%d of %d at %.0f cm' % (k * m, m, z * 100) for k, m, z in zip(share(high), n, size))))
    return {id(g[0]['shape']): float(k) for g, k in zip(groups, share(high))}


def house(pieces, materials, q):
    """Sorts all pieces into lightmapped triangles, triangles lit at their corners, glass, and copies."""
    glassy = np.array([m['kind'] in ('glass', 'glow') for m in materials.list])
    leaves = np.array([materials.leafy(i) for i in range(len(materials.list))])
    copies = {}
    for p in pieces:
        copies.setdefault(id(p['shape']), []).append(p)
    mapped, dotted, clear, protos, hidden, doors = [], [], [], [], [], {}
    shares = thin_shares([g for g in copies.values() if g[0]['web'] == 'thin' and not g[0].get('kept')], q['thin'])
    rnd = np.random.default_rng(11)
    number = 0
    allowed = budgets(list(copies.values()), materials, q)
    for group in copies.values():
        shape = group[0]['shape']
        one = int(np.bincount(shape.M).argmax())
        leafy, stone = materials.leafy(one), materials.stone(one) or shape.name.startswith('pebble')
        thin = group[0]['web'] == 'thin'
        scan = id(shape) in allowed and materials.list[one]['kind'] == 'picture'
        big = lambda ps: shape.size * max(abs(np.linalg.det(g['matrix'][:3, :3])) ** (1 / 3) for g in ps)
        if thin or (len(group) >= 4 and shape.n >= 250 and not group[0]['door']):
            keep = group
            if thin:
                share = shares.get(id(shape), 1.0)
                chosen = rnd.random(len(group)) < share
                keep = [g for g, k in zip(group, chosen) if k]
                if stone:
                    hidden += [g['name'] for g, k in zip(group, chosen) if not k]
                grow = min(1.25 if stone else 1.6, share ** -0.5)
                for g in keep:
                    g['matrix'] = g['matrix'] @ np.diag([grow, grow, grow, 1]).astype(np.float32)
            if keep:
                size = big(keep)
                target = (28 if size < 0.1 else 60 if size < 0.4 else q['tuft'] if leafy else 160) if thin else int(np.clip(5200 * size * q['scan'], 120, 9000 * q['scan']))
                protos.append(dict(shape=lighten(shape, target, leafy), pieces=keep, thin=thin,
                                   layer=[int(layer_of(g['where'], g['matrix'][None, :3, 3], tag=g['tag'])[0]) for g in keep],
                                   green=np.array([own_green(g['tag']) if materials.list[one]['name'] == 'leaf_far' else (1, 1, 1) for g in keep]), far=keep[0]['web'] == 'far'))
            continue
        if id(shape) in allowed:
            shape = lighten(shape, allowed[id(shape)], leafy)
        for g in group:
            s = place(shape, g['matrix'])
            number += 1
            s['island'] = shape.island.astype(np.int64)
            s['sheet'] = shape.sheet
            s['door'] = np.full(s.n, doors.setdefault(g['door'], len(doors) + 1) if g['door'] else 0, np.int16)
            s['object'] = np.full(s.n, number, np.int32)
            parts = g['where'].split('/')
            top = s['P'][:, :, 2].max()
            if parts[0] == 'L1' and top > CUT_1 + 0.3 and s['P'][:, :, 2].min() < CUT_1 - 0.1 and not g['door'] and parts[-1] not in ('Walls', 'Floor'):
                s = cut(s, 2, CUT_1)  # a lining as high as two storeys, the handrail: they part with the walls behind them
            if parts[0] in ('Shell', 'Roof') or parts[-1] in ('Walls', 'Floor'):
                for axis, planes in CUTS.items():
                    for at in planes:
                        s = cut(s, axis, at)
            if parts[0] in ('Site', 'Test'):
                for axis, at in ((0, PLOT[0]), (0, PLOT[2]), (1, PLOT[1]), (1, PLOT[3])):
                    for shift in (0, AROUND if at > 5 else -AROUND):
                        s = cut(s, axis, at + shift)
                if g['web'] != 'far':
                    s = within(s)
                    if not s.n:
                        continue
                elif materials.list[one]['name'] == 'leaf_far':
                    s['C'] = s['C'] * own_green(g['tag']).astype(np.float32)
            area, longest, _ = measure(s['P'])
            s, area, longest = s.pick(area > 1e-9), area[area > 1e-9], longest[area > 1e-9]
            if not s.n:
                continue
            fn = measure(s['P'])[2]
            s['layer'] = layer_of(g['where'], s['P'].mean(1), np.abs(fn[:, 2]) > 0.7, g['tag'])
            s['far'] = np.full(s.n, g['web'] == 'far')
            # Connected pieces made mostly of faces broad enough to hold a shadow or a patch of sun get a
            # lightmap; everything finer, and all that is folded or rounded, is lit at its corners.
            # What is narrower than three texels of its map is among the latter: kerbs, lines on the road.
            wide = np.maximum(0.10, 3 / density(s['P'].mean(1) + fn * 0.04, rooms_at(s['P'].mean(1) + fn * 0.04), q)) if parts[0] == 'Site' else 0.10
            broad = (area / longest * 2 > wide) & (longest > 0.34)
            total = np.bincount(s['island'], area)
            lit = (np.bincount(s['island'], area * broad) > 0.5 * total)[s['island']]
            if broad.any() and not lit.all() and not leafy:
                # A broad plain side of an otherwise fluted or rounded piece has a map of its own.
                plane = np.round(np.column_stack([fn * 60, (fn * s['P'].mean(1)).sum(1) / 0.004, s['island']])).astype(np.int64)
                side = np.unique(plane, axis=0, return_inverse=True)[1].ravel()
                lit |= (np.bincount(side, area * broad) > 0.5)[side]
            m, c = lit & ~leaves[s['M']] & (not scan), glassy[s['M']]
            for which, bag in ((m & ~c, mapped), (~m & ~c, dotted), (c, clear)):
                if which.any():
                    bag.append(s.pick(which))
    mapped, dotted, clear = (Soup.join(b) for b in (mapped, dotted, clear))
    if dotted:
        dotted['reach'] = np.where(dotted['layer'] == 3, 1.6, np.where(dotted['layer'] == 0, 1.0, 0.45)).astype(np.float32)
        dotted = split_long(dotted)
    gone = overlaid(mapped, mapped['layer'])
    log('%d faces lay in one plane with another piece and quite within it' % gone.sum())
    mapped = mend(mapped.pick(~gone), log)
    gone = overlaid(mapped, mapped['layer'])
    log('%d more after that' % gone.sum())
    mapped = mapped.pick(~gone)
    for s in (mapped, dotted, clear):
        if s:
            s['room'] = rooms_at(s['P'].mean(1) + measure(s['P'])[2] * 0.04)
    log('triangles: %d with lightmaps, %d lit at corners, %d glass and lamps, %d copies of %d shapes with %d' % (
        mapped.n, dotted.n if dotted else 0, clear.n if clear else 0, sum(len(p['pieces']) for p in protos), len(protos),
        sum(len(p['pieces']) * p['shape'].n for p in protos)))
    return mapped, dotted, clear, protos, doors, hidden


RIM = [(math.cos(a), math.sin(a)) for a in np.arange(48) / 48 * math.tau]


def within(s):
    """The ground and what stands on it as far as the radius FAR, cut off clean; beyond it there is a picture."""
    for x, y in RIM:
        at = FAR_EYE[0] * x + FAR_EYE[1] * y + FAR
        if (s['P'][:, :, 0] * x + s['P'][:, :, 1] * y).max() > at:
            s = cut(s, (x, y, 0.0), at)
            s = s.pick((s['P'].mean(1)[:, :2] @ np.array((x, y)) < at))
            if not s.n:
                break
    return s


# ================================================================ lightmaps
def spread(P, fn, n, lift=0.001):
    """n points spread evenly over each triangle, a millimetre in front of it, and whose they are."""
    tri = np.repeat(np.arange(len(P)), n)
    k = np.arange(len(tri)) - np.repeat(np.cumsum(n) - n, n)
    a, b = (0.5 + k * 0.7548776662) % 1, (0.5 + k * 0.5698402910) % 1
    over = a + b > 1
    a[over], b[over] = 1 - a[over], 1 - b[over]
    Q = P[tri]
    return tri, (Q[:, 0] + (Q[:, 1] - Q[:, 0]) * a[:, None] + (Q[:, 2] - Q[:, 0]) * b[:, None] + fn[tri] * lift).astype(np.float32)


def reached(P, fn, n, spp, lift=0.001):
    """The brightest light found on each triangle."""
    tri, p = spread(P, fn, n, lift)
    best = np.zeros(len(P))
    if len(p):
        with bake.turn():
            np.maximum.at(best, tri, bake.samples(p, fn[tri].astype(np.float32), spp).max(1))
    return best


def lifted(s, some):
    """Which of the faces `some` one sees in the model once a storey is lifted off: from a point on them the
    sky is open past everything that is left. Walls above a ceiling are such; no light has ever reached them."""
    out = np.zeros(len(some), bool)
    area, longest, fn = measure(s['P'])
    up = np.array([(math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h)) for h in (0.5, 0.95) for a in np.arange(8) / 8 * math.tau] + [(0, 0, 1.0)])
    for top in (1, 2):
        # Ceilings hang at 2.4 m at the lowest (garage), upstairs at 5.5 (living room): above them it was dark.
        at = 2.3 if top == 1 else 5.4
        mine = some[(s['layer'][some] == top) & (s['P'][some][:, :, 2].max(1) > at)]
        if not len(mine):
            continue
        tree = survey.tree_of(s['P'][s['layer'] <= top])
        tri, p = spread(s['P'][mine], fn[mine], np.clip(np.maximum(area[mine] / 0.004, longest[mine] / 0.05), 6, 600).astype(int))
        tri, p = tri[p[:, 2] > at], p[p[:, 2] > at]
        seen = np.zeros(len(mine), bool)
        for t, q in zip(tri.tolist(), p.tolist()):
            if seen[t]:
                continue
            for d in up[up @ fn[mine[t]] > 0.05]:
                if tree.ray_cast(Vector(q), Vector(d))[0] is None:
                    seen[t] = True
                    break
        out |= np.isin(some, mine[seen])
    return out


BEDS = 'stucco_dark', 'plaster_cream', 'plaster_white', 'ceiling_white', 'site_concrete', 'concrete_floor'


def drop_unlit(s, others, names, spp=6):
    """Removes faces no light ever reaches: inside walls, under cabinets, beneath floors. First a few points on
    each; where they all stay dark a dense net, so that a strip peeping out from under a wall or beside a window
    frame is found. Faces that are lit from behind only were modelled the wrong way round (Blender shows both
    sides of a sheet, the viewer one) and are turned. Returns what stays, and what lies close under boards and
    tiles: through the joints one sees it."""
    area, longest, fn = measure(s['P'])
    site = s['layer'] == 0
    best = reached(s['P'], fn, np.clip(np.maximum(area / 0.02, longest / 0.06), 8, np.where(site, 40, 160)).astype(int), spp)
    dim = np.nonzero(best <= 2e-4)[0]
    net = np.where(site[dim], 0.04, 0.02)
    n = np.clip(np.maximum(area[dim] / net ** 2, longest[dim] / net * 2), 12, 12000).astype(int)
    log('%d faces looked at again, at %d points' % (len(dim), n.sum()))
    best[dim] = reached(s['P'][dim], fn[dim], n, spp)
    dim = dim[best[dim] <= 2e-4]
    near = dim[(np.abs(s['P'][dim].mean(1)[:, 0] - 9) < 14) & (np.abs(s['P'][dim].mean(1)[:, 1] - 6) < 13)]
    near = np.concatenate([near, np.nonzero((best > 2e-4) & (best < 0.03) & (area < 1) & ~site)[0]])  # a little light may leak to the wrong side
    back = reached(s['P'][near], -fn[near], np.clip(area[near] / 0.0025, 12, 600).astype(int), spp, 0.0003)
    # A few points may mislead about one triangle: the pieces of a flat sheet are turned together or not at all.
    seen, behind = np.unique(near, return_index=True)
    back, some = back[behind], np.zeros(s.n, bool)
    some[seen[back > np.maximum(4e-3, 8 * best[seen])]] = True
    corner = np.hstack([np.round(s['P'].reshape(-1, 3) / STEP), np.repeat(np.column_stack([np.round(fn * 50), s['M']]), 3, 0)]).astype(np.int64)
    corner = np.unique(corner, axis=0, return_inverse=True)[1].ravel()
    sheet = components(corner.max() + 1, corner.reshape(-1, 3))
    part = np.nonzero(np.isin(sheet, sheet[some]))[0]
    front, rear = np.minimum(best[part], 1), np.minimum(reached(s['P'][part], -fn[part], np.clip(area[part] / 0.0025, 12, 600).astype(int), spp, 0.0003), 1)
    total = lambda v: np.bincount(sheet[part], area[part] * v, sheet.max() + 1)
    turn = part[(total(rear) > 4 * total(front))[sheet[part]]]
    log('%d faces lit from behind only, %d after a vote of each sheet' % (some.sum(), len(turn)))
    for k in ('P', 'N', 'U', 'C'):
        s[k][turn] = s[k][turn][:, ::-1]
    s['N'][turn] *= -1
    dim = np.setdiff1d(dim, turn)
    open_ = dim[lifted(s, dim)]
    keep = np.ones(s.n, bool)
    keep[np.setdiff1d(dim, open_)] = False
    slim = np.nonzero(~keep & (area / longest * 2 < 0.04))[0]
    for _ in range(3):  # a splinter of a wall that stays, stays: light would shine through its place
        edge = np.sort(np.unique(np.round(s['P'].reshape(-1, 3) / STEP).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)[:, [[0, 1], [1, 2], [2, 0]]], 2)
        edge = edge[..., 0] * (s.n * 3) + edge[..., 1]
        of = {}
        for i in np.nonzero(keep)[0].tolist():
            for e in edge[i].tolist():
                of.setdefault(e, []).append(i)
        back_ = [i for i in slim.tolist() if any(fn[i] @ fn[j] > 0.99 for e in edge[i].tolist() for j in of.get(e, ()))]
        slim = np.setdiff1d(slim, back_)
        keep[back_] = True
        if not back_:
            break
    under = np.nonzero((fn[:, 2] > 0.9) & (area > 0.0005) & (~keep | ~site))[0]
    # The short boards are lit at their corners and not among these faces, but cover a slab just as well.
    tree = survey.tree_of(np.concatenate([s['P'][keep & (fn[:, 2] > 0.9)]] + ([others['P'][measure(others['P'])[2][:, 2] > 0.9]] if others else [])))
    tri, p = spread(s['P'][under], fn[under], np.clip(area[under] / 0.02, 8, 200).astype(int))
    thin = [tree.ray_cast(Vector(q), Vector((0, 0, 1)), 0.04)[0] is not None for q in p.tolist()]
    # What little light falls through the joints of a floor leaves its bed dark, too. Only a slab is such a bed: a floorboard
    # half under a rug, or a desk under its mat, is seen beside it.
    under = under[np.bincount(tri, thin, len(under)) > np.where(keep[under], np.where(np.isin(s['M'][under], [i for i, n in enumerate(names) if n in BEDS]), 0.6, 2), 0.3) * np.bincount(tri, minlength=len(under))]
    keep[under] = False
    log('%d faces lit from behind only: turned; %d unlit ones show when a storey is lifted off; %d of %d never see light and are dropped (%.0f of %.0f m2), %d of them a dark bed under boards and tiles' % (
        len(turn), len(open_), (~keep).sum(), s.n, area[~keep].sum(), area.sum(), len(under)))
    return s.pick(keep), s.pick(under)


def density(Q, rooms, q):
    """Texels per metre for surfaces at Q."""
    out = np.full(len(Q), q['far'], np.float32)
    x0, y0, x1, y1 = PLOT
    inside = lambda g: (Q[:, 0] > x0 - g) & (Q[:, 0] < x1 + g) & (Q[:, 1] > y0 - g) & (Q[:, 1] < y1 + g)
    out[inside(AROUND)] = q['near']
    out[inside(0)] = q['plot']
    out[inside(0) & (Q[:, 2] > 6.6)] = q['plot'] * 0.5
    out[np.isin(rooms, INDOORS)] = q['inside']
    return out


def unwrap(s, q):
    """Gives lightmapped triangles their second UVs: s['L'] (n, 3, 2) in 0..1, and s['page']."""
    area, longest, fn = measure(s['P'])
    dens = density(s['P'].mean(1) + fn * 0.04, s['room'], q)
    label, patches = np.empty(s.n, np.int64), []
    order = np.argsort(s['object'], kind='stable')
    for ids in np.split(order, np.nonzero(np.diff(s['object'][order]))[0] + 1):
        label[ids], c = charts(s['P'][ids], fn[ids], area[ids], longest[ids], dens[ids], len(patches))
        patches += c
    pad = 3
    T, B = np.array([c[0] for c in patches]), np.array([c[1] for c in patches])
    lo, size, d = np.array([c[2:4] for c in patches]), np.array([c[4:6] for c in patches]), np.array([c[6] for c in patches])
    d = np.minimum(d, (PAGE - 2 * pad - 2) / np.maximum(size.max(1), 1e-6))
    px = np.maximum(np.ceil(size * d[:, None]).astype(int), 2)
    # Kinds of page: ground floor, upper floor, outside.
    first = np.unique(label, return_index=True)[1]
    kinds = np.where(np.isin(s['room'][first], INDOORS), np.where(s['P'][first].mean(1)[:, 2] < 2.8, 0, 1), 2)
    spot, turned, pages = pack(px + 2 * pad, kinds, PAGE)
    uv = np.stack([(s['P'] * T[label][:, None]).sum(2), (s['P'] * B[label][:, None]).sum(2)], 2) - lo[label][:, None]
    uv = uv / np.maximum(size[label][:, None], 1e-9) * px[label][:, None]
    turn = turned[label]
    uv[turn] = uv[turn][:, :, ::-1]
    s['L'] = ((uv + spot[label][:, None, 1:] + pad) / PAGE).astype(np.float32)
    s['page'] = spot[label, 0].astype(np.int16)
    # The patch's axes as they run on the page, for the direction of the light.
    s['T'] = np.where(turn[:, None], B[label], T[label]).astype(np.float32)
    s['B'] = np.where(turn[:, None], T[label], B[label]).astype(np.float32)
    used = (px + 2 * pad).prod(1).sum() / (pages * PAGE * PAGE)
    log('%d patches on %d pages, %.0f %% full, %.0f m2' % (len(patches), pages, 100 * used, area.sum()))
    s['rect'] = np.hstack([spot[:, 1:] + pad, np.where(turned[:, None], px[:, ::-1], px)])[label]  # x, y, width, height
    return pages


class Notes:
    """What is finished, so that a long bake can be broken off and taken up again."""

    end = None  # when to stop, in seconds since the start

    def __init__(self, folder, stamp, resume):
        self.file, self.stamp = folder / 'notes.json', stamp
        self.all = json.loads(self.file.read_text()) if self.file.exists() and resume else {}

    def do(self, name, work):
        """The result of work(), or the one noted before the run was broken off."""
        if self.all.get(name, [None])[0] != self.stamp:
            if Notes.end and time.time() - T0 > Notes.end:
                log('time is up before', name)
                sys.stdout.flush()
                os._exit(3)
            self.all[name] = [self.stamp, work()]
            self.file.write_text(json.dumps(self.all))
        return self.all[name][1]


def bake_page(s, p, q, file):
    """A page's light as it comes from Cycles, and that on surfaces tilted by 45 degrees towards the four
    sides of the page, at a quarter of the size. Their differences say where the light comes from, and
    let the relief of the finishes show."""
    small = PAGE // 4
    w = np.nonzero(s['page'] == p)[0]
    P = s['P'][w] + measure(s['P'][w])[2][:, None] * 0.001
    uv, N, through = s['L'][w], s['N'][w], s['through'][w]
    T, B = s['T'][w][:, None], s['B'][w][:, None]
    with bake.turn():
        out = dict(light=bake.bake(P, uv, N, (PAGE, PAGE), q['spp'], through))
        for k, axis in enumerate((T, -T, B, -B)):
            n = N + axis
            n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
            out['tilt%d' % k] = bake.bake(P, uv, n, (small, small), q['spp_bend'], through)
    np.savez(file, **{k: v.astype(np.float16) for k, v in out.items()})


def finish_page(s, p, pages, q, folder, name):
    """The lightmap without noise, and the direction the light mostly comes from."""
    small = PAGE // 4
    w = np.nonzero(s['page'] == p)[0]
    uv = s['L'][w]
    rects, of = np.unique(s['rect'][w], axis=0, return_inverse=True)
    raw = np.load(folder / ('raw%d.npz' % p))
    known = coverage(uv, PAGE)
    area = measure(s['P'][w])[0] + 1e-9
    up = np.bincount(of.ravel(), area * s['N'][w][:, :, 2].mean(1)) / np.bincount(of.ravel(), area)  # some go round a corner
    a = bake.clean(raw['light'].astype(np.float32), known, rects.tolist(), q['spp'], up < -0.7, up > 0.7)
    a = np.minimum(bake.dimmed(a), 12)
    rgb, gain = bake.encode(a)
    rgb.tofile(folder / ('map%d.rgb' % p))
    gain.tofile(folder / ('gain%d.r' % p))
    few = coverage(uv, small)
    lo, hi = rects[:, :2] // 4, -(-(rects[:, :2] + rects[:, 2:]) // 4)
    grey, flat, at = np.array([0.2126, 0.7152, 0.0722]), np.stack([raw['tilt%d' % k] for k in range(4)], 2).astype(np.float32), np.zeros((small, small, 4))
    tilt, told = (flat @ grey)[..., :4], np.zeros((small, small), bool)
    for (x0, y0), (x1, y1) in zip(lo.tolist(), hi.tolist()):
        part = slice(y0, y1), slice(x0, x1)
        k = few[part] & (tilt[part].max(2) > 0)
        if min(x1 - x0, y1 - y0) > 5 and k.any():  # patches too narrow tell nothing
            at[part] = np.dstack([bake.smooth(np.repeat(tilt[part][..., i:i + 1], 3, 2), k, 96)[..., 0] for i in range(4)]) * k[..., None]
            told[part] = k
    whole = at.sum(2) / 4 / 0.7071 + 1e-5
    bend = [np.where(told, np.clip((at[..., i] - at[..., i + 1]) / 1.4142 / whole * 0.5 + 0.5, 0, 1), 0.5) for i in (0, 2)]
    np.round(np.stack([*bend, np.full_like(bend[0], 0.5)], 2) * 255).astype(np.uint8).tofile(folder / ('bend%d.rgb' % p))
    out = dict(median=float(np.median(a[known])), high=float(np.percentile(a[known], 99.5)))
    log('%s, page %d of %d: median %.3f, brightest %.2f' % (name, p + 1, pages, out['median'], out['high']))
    return out


# ================================================================ writing geometry
class Writer:
    """One raw file of buffers; web/pack.mjs compresses them."""

    def __init__(self, path):
        self.f, self.at, self.table = open(path, 'wb'), 0, []

    def add(self, a, kind):
        a = np.ascontiguousarray(a)
        self.f.write(a.tobytes())
        self.table.append(dict(at=self.at, bytes=a.nbytes, kind=kind, type=a.dtype.name, n=len(a), k=a.shape[1] if a.ndim > 1 else 1))
        self.at += a.nbytes
        return len(self.table) - 1

    def columns(self, columns):
        return {k: self.add(v, k) for k, v in columns.items()}


def stored(P, N, U, C, L=None):
    """Quantised, welded vertex columns: index, first corner of each vertex, columns, how to read them."""
    p = P.reshape(-1, 3).astype(np.float64)
    lo, hi = p.min(0), p.max(0)
    step, N = STEP, whole(N, P)
    while (hi - lo).max() / step > 65000:
        step *= 2
    origin = np.floor(lo / step) * step
    u = U.reshape(-1, 2).astype(np.float64)
    ulo = u.min(0)
    uspan = max(float((u.max(0) - ulo).max()), 1e-6)
    pad = lambda a: np.hstack([a, np.zeros((len(a), 1), a.dtype)])
    cols = dict(position=pad(np.round((p - origin) / step).astype(np.uint16)),
                normal=pad(np.round(N.reshape(-1, 3) * 127).astype(np.int8)),
                uv=np.round((u - ulo) / uspan * 65535).astype(np.uint16))
    c = np.clip(np.round(C.reshape(-1, 3) * 127.5), 0, 255).astype(np.uint8)
    if (np.abs(C - 1) > 0.004).any():
        cols['tint'] = pad(c)
    if L is not None:
        cols['uv1'] = np.round(np.clip(L.reshape(-1, 2), 0, 1) * 65535).astype(np.uint16)
    key = np.ascontiguousarray(np.hstack([v.astype(np.int32) for v in cols.values()]))
    _, first, inv = np.unique(key.view([('', key.dtype)] * key.shape[1]).ravel(), return_index=True, return_inverse=True)
    return inv.ravel().astype(np.uint32), first, {k: v[first] for k, v in cols.items()}, dict(origin=origin.tolist(), step=step, spread=[*ulo.tolist(), uspan])


def tiles(s, key):
    """Splits groups wider than the fine grid reaches (16 m), so that all corners lie on one and the same grid."""
    out, some = np.zeros(s.n, np.int64), [np.arange(s.n)[key == k] for k in np.unique(key)]
    count, P = 0, s['P']
    while some:
        ids = some.pop()
        size = P[ids].max((0, 1)) - P[ids].min((0, 1))
        k = int(size.argmax())
        mid = P[ids][:, :, k].mean(1)
        left = mid <= (mid.min() + mid.max()) / 2
        if size[k] > 16 and not left.all() and len(ids) > 1:
            some += [ids[left], ids[~left]]
        else:
            out[ids] = count
            count += 1
    return out


def write_chunks(s, w, kind):
    """One draw per storey, room, finish, page and door. Corner-lit ones also return where their light is gathered."""
    if not s:
        return [], None
    cols = [s['layer'], s['room'], s['M'], s.get('page', np.full(s.n, -1)), s['door'], s['far']]
    cols.append(tiles(s, np.unique(np.stack(cols, 1).astype(np.int64), axis=0, return_inverse=True)[1].ravel()))
    keys, inv = np.unique(np.stack(cols, 1).astype(np.int64), axis=0, return_inverse=True)
    order = np.argsort(inv.ravel(), kind='stable')
    edges = np.searchsorted(inv.ravel()[order], np.arange(len(keys) + 1))
    out, points, normals, faces, sheets, count = [], [], [], [], [], 0
    for i, (layer, room, m, page, door, far, _) in enumerate(keys.tolist()):
        c = s.pick(order[edges[i]:edges[i + 1]])
        index, first, columns, meta = stored(c['P'], c['N'], c['U'], c['C'], c.get('L'))
        item = dict(kind=kind, layer=layer, room=room, mat=m, page=page, door=door, count=len(index), verts=len(first), **meta,
                    index=w.add(index, 'index'), **w.columns(columns))
        if far:
            item['far'] = 1
        if kind == 'dots':
            # A little inside its triangles and in front of them, or corners that touch the floor go black.
            inward = c['P'].mean(1, keepdims=True) - c['P']
            far = np.linalg.norm(inward, axis=2, keepdims=True)
            p = c['P'] + inward / np.maximum(far, 1e-9) * np.minimum(far * 0.25, 0.012) + measure(c['P'])[2][:, None] * 0.0015
            n = len(first)
            points.append(np.stack([np.bincount(index, p.reshape(-1, 3)[:, k], n) for k in range(3)], 1) / np.bincount(index, minlength=n)[:, None])
            normals.append(c['N'].reshape(-1, 3)[first])
            item['light'] = count
            faces.append(index.reshape(-1, 3) + count)
            sheets.append(np.bincount(index, np.repeat(c['sheet'], 3), n) > 0)
            count += n
        out.append(item)
    return out, [np.concatenate(v) for v in (points, normals, faces, sheets)] if points else None


def write_copies(protos, w):
    """Shapes drawn many times: the geometry once, a matrix per copy; one set per storey and room."""
    out = []
    for proto in protos:
        shape = proto['shape']
        matrices = np.stack([p['matrix'] for p in proto['pieces']])
        where = np.stack([np.array(proto['layer']), rooms_at(matrices[:, :3, 3] + [0, 0, 0.05])], 1)
        groups, inv = np.unique(where, axis=0, return_inverse=True)
        parts, points = [], []
        for m in np.unique(shape.M):
            t = shape.M == m
            index, first, columns, meta = stored(shape.P[t], shape.N[t], shape.U[t], shape.C[t])
            parts.append(dict(mat=int(m), count=len(index), verts=len(first), **meta, index=w.add(index, 'index'), **w.columns(columns)))
            points.append((shape.P[t].reshape(-1, 3)[first], shape.N[t].reshape(-1, 3)[first], np.full(len(first), m)))
        for g, (layer, room) in enumerate(groups.tolist()):
            ids = np.nonzero(inv.ravel() == g)[0]
            out.append((dict(layer=layer, room=room, n=len(ids), matrix=w.add(matrices[ids][:, :3].reshape(-1, 12), 'matrix'), parts=parts, **(dict(far=1) if proto['far'] else {})),
                        matrices[ids], [np.concatenate(c) for c in zip(*points)], proto['green'][ids]))
    return out


def light_corners(corners, through, q, keep=None):
    """Light at the corners of the finely divided pieces."""
    points, normals, faces, sheet = corners
    log('light at %d corners' % len(points))
    light = lambda p, n, t: bake.samples(p.astype(np.float32), n.astype(np.float32), q['spp_points'], t).astype(np.float64)
    c = light(points, normals, through)
    # Single layers, such as curtains, may face the wall with the side we have asked about: then they
    # take the light of the other one. (Not simply of the brighter one: lampshades are brighter inside.)
    i = np.nonzero(sheet & (through[:, 0] < 0.4))[0]  # leaves already take light from both sides
    if len(i):
        back = light(points[i] - normals[i] * 0.003, -normals[i], through[i])
        of = np.zeros(len(points), np.int64)
        of[faces.ravel()] = np.repeat(components(len(points), faces), 3)
        total = lambda v: np.bincount(of[i], v, int(of.max()) + 1)
        dark = total(c[i].sum(1) < 0.006) > 0.4 * total(np.ones(len(i)))
        turned = (dark & (total(back.sum(1)) > total(c[i].sum(1))))[of[i]]
        c[i[turned]] = back[turned]
        normals = normals.copy()
        normals[i[turned]] *= -1
        log('%d corners of single layers, %d lit from behind their normals' % (len(i), turned.sum()))
    if keep:
        np.save(keep, c.astype(np.float16))
    return bake.calm(points, normals, faces, c).astype(np.float16)


def light_copies(copies, through, q):
    """Each copy's light: a colour (n, 3) and the direction it comes from (n, 3), fitted to samples
    all over its surface. Brightness towards a normal N is then colour * (1 + direction . N)."""
    p_all, n_all, t_all, spans = [], [], [], []
    rnd = np.random.default_rng(3)
    for _, m, (P, N, M), _ in copies:
        k = min(len(P), 1200 if len(m) < 30 else 220 if len(m) < 400 else 26)
        pick = rnd.choice(len(P), k, replace=False)
        r = m[:, :3, :3]
        n = np.einsum('kj,nji->nki', N[pick], np.linalg.inv(r))
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        p = np.einsum('nij,kj->nki', r, P[pick]) + m[:, None, :3, 3]
        p_all.append((p + n * 0.002).reshape(-1, 3))
        n_all.append(n.reshape(-1, 3))
        t_all.append(np.tile(through[M[pick]], (len(m), 1)))
        spans.append((len(m), k))
    if not spans:
        return None
    p_all, n_all, t_all = np.concatenate(p_all), np.concatenate(n_all), np.concatenate(t_all)
    log('light of %d copies from %d samples' % (sum(a for a, _ in spans), len(p_all)))
    light = bake.samples(p_all.astype(np.float32), n_all.astype(np.float32), max(24, q['spp_points'] // 3), t_all)
    out, at, grey = [], 0, np.array([0.2126, 0.7152, 0.0722])
    for (n, k), (*_, green) in zip(spans, copies):
        L, N = light[at:at + n * k].reshape(n, k, 3).astype(np.float64), n_all[at:at + n * k].reshape(n, k, 3)
        at += n * k
        w = (L.max(2) > 1e-4).astype(np.float64)  # samples caught inside a neighbour say nothing
        A = np.concatenate([np.ones((n, k, 1)), N], 2)
        left = np.einsum('nki,nk,nkj->nij', A, w, A) + np.diag([1e-3, 0.08 * k, 0.08 * k, 0.08 * k])
        x = np.linalg.solve(left, np.einsum('nki,nk,nk->ni', A, w, L @ grey)[..., None])[..., 0]
        mean = np.maximum((L * w[..., None]).sum(1) / np.maximum(w.sum(1), 1)[:, None], 1e-5)
        a = np.maximum(x[:, :1], (mean @ grey)[:, None] * 0.4)
        b = x[:, 1:] / a
        b *= np.minimum(1, 0.95 / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9))
        out.append(np.hstack([mean * a / (mean @ grey)[:, None] * green, b]))
    return np.concatenate(out)


def lids(pieces, w):
    """Dark lids on the cut walls, for when a storey is lifted off."""
    out = []
    solid = lambda a, n: (a.split('/')[0] == 'Shell' and 'ceiling' not in n and 'floor' not in n) or a.endswith('/Walls') or n.startswith('stair_wall')
    for z, layer in ((CUT_1 - 0.001, 1), (CUT_2 - 0.001, 2)):
        tris = []
        for _, loops in survey.outlines(pieces, z, solid):
            rings = [[Vector((x, y, 0)) for x, y in l] for l in loops]
            flat = [p for r in rings for p in r]
            tris += [[flat[i] for i in t] for t in tessellate_polygon(rings)]
            for r in rings:  # a hair wider than the wall: between two layers of it one would look down
                for u, v in zip(r, r[1:] + r[:1]):
                    side = Vector((u.y - v.y, v.x - u.x, 0)).normalized() * 0.002
                    tris += [[u - side, v - side, v + side], [u - side, v + side, u + side]]
        if not tris:
            continue
        P = np.array([[(p.x, p.y, z + 0.007) for p in t] for t in tris], np.float32)  # above the cut, or the rims of the walls draw white lines
        down = measure(P)[2][:, 2] < 0
        P[down] = P[down][:, ::-1]
        N = np.zeros_like(P)
        N[:, :, 2] = 1
        index, first, columns, meta = stored(P, N, P[:, :, :2], np.ones_like(P))
        out.append(dict(kind='lid', layer=layer, room=len(NAMES) - 1, mat=-1, page=-1, door=0, count=len(index), verts=len(first), **meta,
                        index=w.add(index, 'index'), **w.columns(columns)))
    return out


# ================================================================ pictures
def panorama(eye, size, spp):
    """A linear equirectangular picture from `eye`: rows from the zenith, its middle looking north."""
    import OpenImageIO as oiio

    scene = bpy.context.scene
    cam = shot.camera('probe', dict(eye=eye, look=(eye[0], eye[1] + 1, eye[2]), pano=True))
    scene.camera, scene.cycles.samples = cam, spp
    r, s = scene.render, scene.render.image_settings
    r.resolution_x, r.resolution_y = size, size // 2
    s.file_format, s.color_depth = 'OPEN_EXR', '32'
    path = HERE / 'out' / 'web-raw' / ('probe-%d.exr' % (time.time() * 1000))
    r.filepath = str(path)
    with bake.turn():
        bpy.ops.render.render(write_still=True)
    f = oiio.ImageInput.open(str(path))
    a = np.asarray(f.read_image(0, 0, 0, 3, 'float'), np.float32)
    f.close()
    path.unlink()
    bpy.data.cameras.remove(cam.data)
    return np.maximum(np.nan_to_num(a), 0)


def backdrop(q, folder):
    """Everything farther away than the model reaches, as one picture from the house with a clear sky: light as
    rgb^2 * top, and how much of each texel is covered. What stands within the radius is real in the viewer and
    does not show here, though it still throws its shadow."""
    import OpenImageIO as oiio

    scene = bpy.context.scene
    low, high = FAR_BAND
    cam = shot.camera('far', dict(eye=FAR_EYE, look=(FAR_EYE[0], FAR_EYE[1] + 1, FAR_EYE[2]), pano=True))
    cam.data.latitude_min, cam.data.latitude_max = math.radians(low), math.radians(high)
    bpy.context.view_layer.update()
    hidden = []
    for o in scene.objects:
        if o.type in ('CAMERA', 'LIGHT') or not o.visible_camera:
            continue
        box = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
        where = o.users_collection[0].name if o.users_collection else ''
        ground = where.startswith('Site') and box[:, 2].max() < 0.4 or (box.max(0) - box.min(0))[:2].max() > 2 * FAR
        if part(o) == 'far' or where != 'Site/Far' and math.dist(box.mean(0)[:2], FAR_EYE[:2]) < FAR and not ground:
            hidden.append(o)
            o.visible_camera = False
    scene.camera, scene.cycles.samples = cam, q['country_spp']
    r, s = scene.render, scene.render.image_settings
    r.resolution_x, r.resolution_y = q['country'], round(q['country'] * (high - low) / 360 / 4) * 4
    r.film_transparent = True
    s.file_format, s.color_mode, s.color_depth = 'OPEN_EXR', 'RGBA', '32'
    path = folder / 'far.exr'
    r.filepath = str(path)
    with bake.turn():
        bpy.ops.render.render(write_still=True)
    f = oiio.ImageInput.open(str(path))
    a = np.maximum(np.nan_to_num(np.asarray(f.read_image(0, 0, 0, 4, 'float'), np.float32)), 0)
    f.close()
    path.unlink()
    r.film_transparent, s.color_mode = False, 'RGB'
    for o in hidden:
        o.visible_camera = True
    bpy.data.cameras.remove(cam.data)
    cover = np.clip(a[..., 3], 0, 1)
    c = a[..., :3] / np.maximum(cover, 1e-3)[..., None]
    n = 64  # its ends meet
    c = bake.fill(np.pad(c, ((0, 0), (n, n), (0, 0)), 'wrap'), np.pad(cover, ((0, 0), (n, n)), 'wrap') > 0.25)[:, n:-n]
    top = float(max(np.percentile(c[cover > 0.25], 99.9), 1e-4)) if (cover > 0.25).any() else 1.0
    noise = np.random.default_rng(2).random((*cover.shape, 1), np.float32)
    np.clip(np.sqrt(np.clip(c / top, 0, 1)) * 255 + noise, 0, 255).astype(np.uint8).tofile(folder / 'far.rgb')
    np.round(cover * 255).astype(np.uint8).tofile(folder / 'far.r')
    log('the country around: %d x %d, brightest %.2f, %.0f %% of it covered' % (a.shape[1], a.shape[0], top, 100 * cover.mean()))
    return dict(size=[a.shape[1], a.shape[0]], top=round(top, 5), low=low, high=high, eye=list(FAR_EYE), ground=-0.2, radius=FAR, reach=55)


@contextlib.contextmanager
def true_sky():
    """House/light.py shows the camera a paler, brighter sky than lights the house. A reflection picture is
    taken by a camera, but must hold the sky that is mirrored."""
    tree = bpy.context.scene.world.node_tree
    cut = [(l.from_socket, l.to_socket) for l in tree.links if l.from_node.type == 'LIGHT_PATH']
    for a, b in cut:
        tree.links.remove(next(l for l in tree.links if l.from_socket == a and l.to_socket == b))
        b.default_value = 0
    yield
    for a, b in cut:
        tree.links.new(a, b)


def bare_sky(size):
    """The sky alone, to stand behind the model."""
    shown = [o for o in bpy.context.scene.objects if o.type != 'CAMERA' and not o.hide_render]
    for o in shown:
        o.hide_render = True
    a = panorama((0, 0, 500), size, 4)
    for o in shown:
        o.hide_render = False
    return a


def save_hdr(a, folder, name):
    rgb, gain = bake.encode(np.minimum(a, 60))
    rgb.tofile(folder / (name + '.rgb'))
    gain.tofile(folder / (name + '.r'))
    return [a.shape[1], a.shape[0]]


def grade(raw):
    """The camera's colour science as a table: Blender's own AgX with the look of shot.py, sampled over
    2^-12 ... 2^5 per channel, so that the viewer develops its picture exactly like the photographs."""
    import OpenImageIO as oiio

    n = 48
    ax = np.exp2(np.linspace(-12.0, 5.0, n)).astype(np.float32)
    b, g, r = np.meshgrid(ax, ax, ax, indexing='ij')
    px = np.stack([r, g, b, np.ones_like(r)], 3).reshape(n, n * n, 4)
    img = bpy.data.images.new('grade', n * n, n, float_buffer=True, alpha=False)
    img.pixels.foreach_set(px.ravel())
    scene = bpy.context.scene
    s = scene.render.image_settings
    s.file_format, s.color_mode, s.color_depth = 'PNG', 'RGB', '16'
    scene.view_settings.exposure, scene.render.dither_intensity = 0, 0
    path = raw / 'grade.png'
    img.save_render(str(path), scene=scene)
    s.color_depth = '8'
    f = oiio.ImageInput.open(str(path))
    a = np.asarray(f.read_image(0, 0, 0, 3, 'uint16'), np.uint16)[::-1]  # rows from blue = 0
    f.close()
    a.tofile(raw / 'grade.u16')
    return dict(n=n, low=-12.0, high=5.0)


def eye_of(stop, stand):
    x, y, z = stand.get(stop['id'], stop['at'])
    return (x, y, z + stop.get('eye', 1.55))


def exposure(stop, light):
    """A stop's exposure; at dusk that of the room it stands in."""
    if light == 'day':
        return stop['ev']
    x, y, z = stop['at']
    return ROOMS[NAMES[survey.room_of(x, y, z + 1.2)]]['dusk']


def kelvin(stop, light):
    """A stop's white balance; at dusk that of the room it stands in."""
    if light == 'day':
        return stop['wb']
    x, y, z = stop['at']
    return ROOMS[NAMES[survey.room_of(x, y, z + 1.2)]]['wb_dusk']


def balances():
    """What each white balance in use does to linear colour, asked of Blender: {kelvin: 3 x 3 by rows}."""
    import OpenImageIO as oiio

    scene, path = bpy.context.scene, HERE / 'out' / 'web-raw' / 'balance.png'
    v, s = scene.view_settings, scene.render.image_settings
    before = v.view_transform, v.look
    s.file_format, s.color_mode, s.color_depth = 'PNG', 'RGB', '16'
    v.look, v.view_transform, v.exposure = 'None', 'Raw', 0
    ask = np.full((4, 4), 0.3, np.float32)
    ask[[0, 1, 2], [0, 1, 2]] += 0.3  # grey, and grey with more of one colour: nothing is clipped
    ask[:, 3] = 1
    img = bpy.data.images.new('ask', 4, 1, float_buffer=True, alpha=False)
    img.pixels.foreach_set(ask.ravel())
    out = {}
    for k in sorted({x for r in ROOMS.values() for x in (r['wb'], r['wb_dusk'])} | {x['wb'] for x in STOPS}):
        shot.balance(scene, k)
        img.save_render(str(path), scene=scene)
        f = oiio.ImageInput.open(str(path))
        a = np.asarray(f.read_image(0, 0, 0, 3, 'float'), np.float64)[0]
        f.close()
        out[str(k)] = np.round((a[:3] - a[3]).T / 0.3, 5).ravel().tolist()
    path.unlink()
    shot.balance(scene, 6500)
    v.view_transform, v.look = before
    s.color_depth = '8'
    return out


def panos(folder, stand, res, spp, stops, light, stamp, resume):
    """The photographs of the tour, developed like the stills."""
    scene = bpy.context.scene
    s = scene.render.image_settings
    notes = Notes(folder, '', resume)
    # By day the denoiser does the rest, and white walls take a third of the time. At dusk the few lamps leave
    # more noise than it can clear: ceilings came out stained.
    scene.cycles.adaptive_threshold = 0.03 if light == 'day' else 0.01
    spp = spp if light == 'day' else spp * 2

    def take(stop):
        eye = eye_of(stop, stand)
        cam = shot.camera('pano', dict(eye=eye, look=(eye[0], eye[1] + 1, eye[2]), pano=True))
        scene.camera, scene.cycles.samples = cam, spp
        scene.render.resolution_x, scene.render.resolution_y = res, res // 2
        s.file_format, s.quality, s.color_mode = 'JPEG', 93, 'RGB'
        scene.view_settings.exposure = exposure(stop, light)
        shot.balance(scene, kelvin(stop, light))
        scene.render.filepath = str(folder / ('%s-%s.jpg' % (stop['id'], light)))
        with bake.turn():
            t = time.time()
            bpy.ops.render.render(write_still=True)
        log('panorama %s by %s in %.0f s' % (stop['id'], light, time.time() - t))

    for stop in stops:
        # Taken again if the place, the exposure or the house is another one.
        notes.stamp = '%s%s: %d at %d from %s, %s stops, %s K' % (stamp, ' evening' if light == 'dusk' else '', res, spp, [round(v, 3) for v in eye_of(stop, stand)], exposure(stop, light), kelvin(stop, light))
        notes.do(stop['id'] + ' ' + light, lambda: take(stop))
    scene.view_settings.exposure = 0
    shot.balance(scene, 6500)


# ================================================================ main
def geometry(info, raw, q, names):
    materials = Materials(raw)
    pieces = collect(materials, q['thin'])
    mapped, dotted, clear, protos, doors, hidden = house(pieces, materials, q)
    hide(hidden)
    info['far'] = dict(eye=list(FAR_EYE), radius=FAR)
    info.update(modules=names, materials=materials.list, hinges=survey.hinges(doors, pieces), plans=survey.plans(pieces, materials))
    nav, height, room, stand = survey.walkable(survey.solids((mapped, dotted, clear), protos, materials), log)
    height.tofile(raw / 'nav.height')
    room.tofile(raw / 'nav.room')
    for s in STOPS:  # the panoramas already taken from these very places stay true
        if s['id'] in info.get('stand', {}) and list(info['asked'].get(s['id'], ())) == list(s['at']):
            stand[s['id']] = info['stand'][s['id']]
    for s in STOPS:
        if s['id'] in stand and math.dist(s['at'], stand[s['id']]) > 0.12:
            log('stop %s moved from %s to %s' % (s['id'], s['at'], [round(v, 2) for v in stand[s['id']]]))
    info.update(nav=nav, stand=stand, asked={s['id']: s['at'] for s in STOPS})
    mapped, under = drop_unlit(mapped, dotted, [m['name'] for m in materials.list])
    if under.n and dotted:
        under['C'] = np.full_like(under['C'], 0.05)
        dotted = Soup.join([dotted, Soup({k: under[k] if k in under else np.zeros(under.n, dotted[k].dtype) for k in dotted})])
    mapped = shapely(mapped, log)
    # Share of light from behind, and its colour.
    through = np.column_stack([materials.through(), [materials.beyond(i) for i in range(len(materials.list))]]).astype(np.float32)
    mapped['through'] = through[mapped['M']]
    pages = unwrap(mapped, q)
    w = Writer(raw / 'geometry.bin')
    chunks = write_chunks(mapped, w, 'map')[0]
    dots, corners = write_chunks(dotted, w, 'dots')
    chunks += dots + write_chunks(clear, w, 'clear')[0] + lids(pieces, w)
    copies = write_copies(protos, w)
    w.f.close()
    info.update(chunks=chunks, sets=[c[0] for c in copies], pages=pages, page=PAGE, buffers=w.table, layers=LAYERS)
    log('%d draws, %.2f M triangles, %.0f MB raw' % (
        len(chunks) + sum(len(c[0]['parts']) for c in copies),
        (sum(c['count'] for c in chunks) + sum(c[0]['n'] * sum(x['count'] for x in c[0]['parts']) for c in copies)) / 3e6, w.at / 1e6))
    with open(raw / 'bake.new', 'wb') as f:
        behind = np.concatenate([np.tile(through[c['mat']], (c['verts'], 1)) for c in dots]) if dots else None
        pickle.dump(dict(mapped={k: mapped[k] for k in ('P', 'N', 'L', 'T', 'B', 'page', 'rect', 'through')}, corners=corners, behind=behind,
                         copies=[(dict(n=c[0]['n']), *c[1:]) for c in copies], through=through, hidden=hidden), f, protocol=5)


HIDDEN = []


def hide(names):
    """What is not in the web model must not darken it: its gravel, and what is marked to be skipped. Nor must
    the paint on the road, a sheet that hovers above it: its shadow would show beside it."""
    for o in [bpy.data.objects[n] for n in names if n in bpy.data.objects] + [o for o in bpy.context.scene.objects if part(o) == 'skip']:
        if not o.hide_render:
            o.hide_render = True
            HIDDEN.append((o, 'hide_render', False))
    for o in bpy.context.scene.objects:
        if re.match(r'(lines_yellow|line_centre|marks|road_cracks)(\.\d+)?$', o.name):
            for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'):
                HIDDEN.append((o, k, getattr(o, k)))
                setattr(o, k, False)


def show():
    """The panoramas show everything again."""
    while HIDDEN:
        o, k, v = HIDDEN.pop()
        setattr(o, k, v)


def relight(name):
    """Another hour of the day. house/living.py turns its window fills down and its paper lamps up at dusk by
    a handler, which is gone once the house is read from its file and is never called for a bake: so it is
    asked here, after every lamp and the bright wells of the skylights were put back to what they are by day."""
    from house import living

    shot.relight(name)
    glow = [n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength'] for m in bpy.data.materials
            if m.name.startswith('living_day') and m.node_tree for n in m.node_tree.nodes if n.type in ('EMISSION', 'BSDF_PRINCIPLED')]
    for d in bpy.data.lights:
        if 'by day' in d:
            d.energy = d['by day']
        d['by day'] = d.energy
    # The air before the hills (site.haze) shines of itself, as bright as by day: at dusk it takes the colour
    # that the sky has above the horizon, or the mountains would glow in the dark.
    for m in bpy.data.materials:
        mix = m.node_tree and m.node_tree.nodes.get('haze')
        if mix:
            air = mix.inputs[2].links[0].from_node
            day = AIR.setdefault(m.name, (*air.inputs['Color'].default_value[:3], air.inputs['Strength'].default_value))
            air.inputs['Color'].default_value = (*(horizon() if name == 'dusk' else day[:3]), 1)
            air.inputs['Strength'].default_value = 1 if name == 'dusk' else day[3]
    for s in glow:
        s.default_value = WELLS.setdefault(str(s.as_pointer()), s.default_value) * (0.012 if name == 'dusk' else 1)
    living.evening()


WELLS, AIR = {}, {}


def horizon():
    """The sky's mean colour just above the horizon, as it lights the scene."""
    nodes = bpy.context.scene.world.node_tree.nodes
    img = next(n for n in nodes if n.type == 'TEX_ENVIRONMENT').image
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    c = px.reshape(h, w, 4)[int(h * 0.505):int(h * 0.55), :, :3].mean((0, 1))
    return (c * next(n for n in nodes if n.type == 'BACKGROUND').inputs['Strength'].default_value).tolist()


def build(names, light, file, resume):
    """The house: built, and kept in a file, so that a run taken up again starts at once and from the very
    same house, whatever has been changed in house/ meanwhile."""
    if resume and file.exists():
        bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False)
        log('house read from', file.name)
        return
    shot.build(names, light)
    for o in bpy.data.objects:  # lets go of what was only a step on the way
        o.use_fake_user = False
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=False, copy=True, relative_remap=False)
    log('house built and kept, %.0f MB' % (file.stat().st_size / 1e6))


def plug():
    """The ceiling of the upper hall stops 20 cm short of the living room's wall at the head of the stair, and one
    looked up through the gap at the sky: the missing piece."""
    if 'ceilings_2' in bpy.data.objects and 'ceilings_2_patch' not in bpy.data.objects:
        lib.box('ceilings_2_patch', (4.98, 5.02, plan.L2_CEILING), (5.2, 5.6, plan.L2_CEILING + 0.1), 'ceiling_white', 'Shell', 0)


def all_light(info, raw, q, lights, resume, short=False):
    with open(raw / 'bake.pickle', 'rb') as f:
        d = pickle.load(f)
    hide(d['hidden'])
    for name in lights:
        relight(name)
        folder = raw / 'light' / name
        folder.mkdir(parents=True, exist_ok=True)
        notes, pages = Notes(folder, info.get('mesh', info['stamp']), resume), info['pages']
        with bake.turn():
            if d['corners']:
                notes.do('corners', lambda: light_corners(d['corners'], d['behind'], q, folder / 'corners.npy').tofile(folder / 'dots.f16'))
            if d['copies']:
                notes.do('copies', lambda: light_copies(d['copies'], d['through'], q).astype(np.float16).tofile(folder / 'copies.f16'))
        missing = any(notes.all.get('raw %d' % p, [None])[0] != notes.stamp for p in range(pages))
        with bake.turn() if short and missing else contextlib.nullcontext():  # a short run does not give the card back in between
            for p in range(pages):
                notes.do('raw %d' % p, lambda: bake_page(Soup(d['mapped']), p, q, folder / ('raw%d.npz' % p)))
        info['lights'].setdefault(name, {})['pages'] = [
            notes.do('page %d, strips evened' % p, lambda: finish_page(Soup(d['mapped']), p, pages, q, folder, name)) for p in range(pages)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--draft', action='store_true'), p.add_argument('--final', action='store_true')
    p.add_argument('--modules', default='all'), p.add_argument('--lights', default='day')
    p.add_argument('--only', default='geometry,light,probes,backdrop,panos'), p.add_argument('--out')
    p.add_argument('--pano-res', type=int), p.add_argument('--pano-spp', type=int), p.add_argument('--pano-stops', default='')
    p.add_argument('--quick', action='store_true')  # a quarter of the samples: to see whether everything is right
    p.add_argument('--retake', action='store_true')  # with --pano-stops: photographed again although finished
    p.add_argument('--minutes', type=float), p.add_argument('--resume', action='store_true')
    p.add_argument('--again', action='store_true')  # with --resume: the geometry once more from the house that was kept
    p.add_argument('--cpu', action='store_true')  # beside a job that fills the card: everything on the processor, outside the queue
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    Notes.end = a.minutes and a.minutes * 60
    quality = 'final' if a.final else 'draft'
    q, todo, lights = QUALITY[quality], set(a.only.split(',')), a.lights.split(',')
    if a.quick:
        q = {k: v // 4 if k.startswith('spp') or k.endswith('_spp') and k != 'pano_spp' else v for k, v in q.items()}
    raw = pathlib.Path(a.out).resolve() if a.out else HERE / 'out' / 'web-raw' / quality
    raw.mkdir(parents=True, exist_ok=True)
    names = [m for m in shot.MODULES if (HERE / 'house' / (m + '.py')).exists()] if a.modules == 'all' else a.modules.split(',')
    if 'site' not in names and 'ground' not in names:
        names.append('ground')
    for n in names:
        importlib.import_module('house.' + n)  # their finishes
    build(names, lights[0], raw / 'house.blend', a.resume)
    plug()
    scene = bpy.context.scene
    shot.setup(scene, q['spp'])
    if a.cpu:
        scene.cycles.device, scene.cycles.denoising_use_gpu, bake.turn.needed = 'CPU', False, False
    # Bounced colour does not need 2K scans, and the card is small.
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = '512' if quality == 'draft' else '1024'
    book = raw / 'house.json'
    info = json.loads(book.read_text('utf-8')) if book.exists() else {}
    info.setdefault('lights', {})
    info.update(quality=quality, block=bake.BLOCK)
    info.setdefault('stamp', time.strftime('%y%m%d-%H%M%S'))
    save = lambda: book.write_text(json.dumps(info, ensure_ascii=False), 'utf-8')
    info['grade'], info['balance'] = grade(raw), balances()
    save()
    if a.resume and (raw / 'bake.pickle').exists() and not a.again:
        todo -= {'geometry'}
    if 'geometry' in todo:
        info['lights'] = {}
        info['mesh'] = time.strftime('%y%m%d-%H%M%S')  # what the baked light belongs to
        if not (a.resume and a.again):
            info['stamp'] = info['mesh']  # the house that panoramas and reflections belong to: the same one when only measured again
            info.pop('stand', None)
        (raw / 'bake.pickle').unlink(missing_ok=True)  # --resume takes its presence for a finished geometry
        with bake.turn() if a.minutes else contextlib.nullcontext():
            geometry(info, raw, q, names)
        save()
        os.replace(raw / 'bake.new', raw / 'bake.pickle')
    if 'light' in todo:
        all_light(info, raw, q, lights, a.resume, a.minutes)
        save()
    # A stop moved since the floor was measured stands exactly where it was put.
    asked = info.get('asked', {})
    stand = {s['id']: info['stand'][s['id']] for s in STOPS if s['id'] in info.get('stand', {}) and list(asked.get(s['id'], s['at'])) == list(s['at'])}
    info['rooms'] = [dict(id=k, name=r['name'], box=r['box'], owns=r['owns'], probe=r['probe'], ev=r['ev'], dusk=r['dusk'], wb=r['wb'], wb_dusk=r['wb_dusk'], outside=bool(r.get('outside')))
                     for k, r in ROOMS.items()]
    # Per room: its open neighbours as [room, axis, where, side of the plane this room is on].
    info['open'] = [[[NAMES.index(b if a == k else a), axis, at, -1 if a == k and ROOMS[b]['probe'][axis] > ROOMS[a]['probe'][axis] or b == k and ROOMS[a]['probe'][axis] > ROOMS[b]['probe'][axis] else 1]
                      for a, b, axis, at in OPEN if k in (a, b)][:3] for k in NAMES]
    info['stops'] = [dict(id=s['id'], name=s['name'], floor=s['floor'], foot=list(stand.get(s['id'], s['at'])), eye=list(eye_of(s, stand)),
                          look=s['look'], links=s['links']) for s in STOPS]
    save()
    if 'probes' in todo:
        for name in lights:
            relight(name)
            folder = raw / 'light' / name
            folder.mkdir(parents=True, exist_ok=True)
            light = info['lights'].setdefault(name, {})
            notes = Notes(folder, info['stamp'], a.resume)
            light['probes'] = {}
            step = len(NAMES) if a.minutes else 6
            for i in range(0, len(NAMES), step):
                some = NAMES[i:i + step]
                missing = any(notes.all.get('probe ' + k, [None])[0] != notes.stamp for k in some)
                with bake.turn() if missing else contextlib.nullcontext(), true_sky():
                    for k in some:
                        light['probes'][k] = notes.do('probe ' + k, lambda: save_hdr(panorama(ROOMS[k]['probe'], q['probe'], q['probe_spp']), folder, 'probe-' + k))
            light['sky'] = notes.do('sky', lambda: save_hdr(bare_sky(2048), folder, 'sky'))
            log('reflections and sky by', name)
            save()
    if 'backdrop' in todo:
        show()
        for name in lights:
            relight(name)
            folder = raw / 'light' / name
            folder.mkdir(parents=True, exist_ok=True)
            # One after another with the other steps: they share a file of notes.
            notes = Notes(folder, '%s: %d at %d, all of it' % (info['stamp'], q['country'], q['country_spp']), a.resume)
            info['lights'].setdefault(name, {})['far'] = notes.do('far', lambda: backdrop(q, folder))
            save()
    if 'panos' in todo:
        show()
        folder = raw / 'panos'
        folder.mkdir(exist_ok=True)
        wanted = [s for s in a.pano_stops.split(',') if s]
        stops = [s for s in STOPS if not wanted or s['id'] in wanted]
        notes = Notes(folder, info['stamp'], a.resume)
        fresh = []
        for s in info['stops']:
            if not wanted or s['id'] in wanted:
                key, at = 'depth ' + s['id'], [info['stamp'], [round(v, 3) for v in s['eye']]]
                if notes.all.get(key) != at or not (folder / (s['id'] + '.depth')).exists():
                    fresh.append(s)
                    notes.all[key] = at
        for k, far in survey.distances(fresh).items() if fresh else ():
            np.round(far * 1000).astype(np.uint16).tofile(folder / (k + '.depth'))
        notes.file.write_text(json.dumps(notes.all))
        log('distances around %d stops' % len(fresh))
        if a.retake and wanted:
            done = json.loads(notes.file.read_text())
            notes.file.write_text(json.dumps({k: v for k, v in done.items() if k not in {'%s %s' % (s, n) for s in wanted for n in lights}}))
        scene.render.use_simplify = False
        for name in lights:
            relight(name)
            with bake.turn() if a.minutes else contextlib.nullcontext():
                panos(folder, stand, a.pano_res or q['pano'][name == 'dusk'], a.pano_spp or q['pano_spp'], stops, name, info['stamp'], True)
    log('done:', raw)


if __name__ == '__main__':
    main()
