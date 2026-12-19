"""Light for the web viewer, baked with Cycles. Used by export.py inside Blender.

The scene itself is never touched. What is baked is a set of invisible receivers laid a millimetre in
front of its surfaces: white, seen by the baking ray only, lit and shadowed by the real house. So
the light is the complete diffuse light (sun, sky, lamps, colour bleeding) without the surface's
own colour, and the geometry of the web model need not be the geometry that casts the shadows.
"""
import ctypes
import os
import time

import bpy
import numpy as np

import shot


class turn:
    """The graphics card for several bakes in a row: waiting once for it and not before each."""

    held = None
    needed = True  # export.py --cpu does without the card

    def __enter__(self):
        self.outer = turn.held is None and turn.needed
        if self.outer:
            turn.held = shot.gpu()
            turn.held.__enter__()

    def __exit__(self, *_):
        if self.outer:
            turn.held.__exit__()
            turn.held = None


RAYS = ('diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter')


# ---------------------------------------------------------------- receivers
def receiver(P, uv, N, through=None):
    """An object of loose triangles P (n, 3, 3) with lightmap uv (n, 3, 2), baked with the normals N
    (n, 3, 3). `through` (n, 4) is the share of light that comes from behind (leaves, curtains), and its colour."""
    n = len(P)
    me = bpy.data.meshes.new('receiver')
    me.vertices.add(n * 3)
    me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.uv_layers.new(name='light').data.foreach_set('uv', uv.astype(np.float32).ravel())
    a = me.attributes.new('bend', 'FLOAT_VECTOR', 'CORNER')
    a.data.foreach_set('vector', N.astype(np.float32).ravel())
    if through is not None:
        a = me.attributes.new('through', 'FLOAT', 'FACE')
        a.data.foreach_set('value', through[:, 0].astype(np.float32))
        a = me.attributes.new('beyond', 'FLOAT_VECTOR', 'FACE')
        a.data.foreach_set('vector', through[:, 1:].astype(np.float32).ravel())
    ob = bpy.data.objects.new('receiver', me)
    bpy.context.scene.collection.objects.link(ob)
    for k in RAYS:
        setattr(ob, 'visible_' + k, False)
    me.materials.append(white())
    return ob


def white():
    m = bpy.data.materials.get('receiver')
    if m:
        return m
    m = bpy.data.materials.new('receiver')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    new, join = t.nodes.new, t.links.new
    out, front, back, mix = (new('ShaderNode' + k) for k in ('OutputMaterial', 'BsdfDiffuse', 'BsdfTranslucent', 'MixShader'))
    bend, through = new('ShaderNodeAttribute'), new('ShaderNodeAttribute')
    bend.attribute_name, through.attribute_name = 'bend', 'through'
    for b in (front, back):
        b.inputs['Color'].default_value = (1, 1, 1, 1)
        join(bend.outputs['Vector'], b.inputs['Normal'])
    beyond = new('ShaderNodeAttribute')
    beyond.attribute_name = 'beyond'
    join(beyond.outputs['Vector'], back.inputs['Color'])
    join(through.outputs['Fac'], mix.inputs[0])
    join(front.outputs[0], mix.inputs[1])
    join(back.outputs[0], mix.inputs[2])
    join(mix.outputs[0], out.inputs['Surface'])
    tex = new('ShaderNodeTexImage')
    tex.name = 'target'
    t.nodes.active = tex
    return m


def bake(P, uv, N, size, spp, through=None, margin=0):
    """Returns the light as (h, w, 3), rows from v = 0, in the units of a white surface's radiance."""
    w, h = size
    img = bpy.data.images.new('bake', w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    ob = receiver(P, uv, N, through)
    white().node_tree.nodes['target'].image = img
    scene = bpy.context.scene
    scene.cycles.samples = spp
    b = scene.render.bake
    b.target, b.margin, b.margin_type, b.use_clear = 'IMAGE_TEXTURES', margin, 'EXTEND', True
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    with turn():
        t = time.time()
        for attempt in range(4):
            try:
                # Two passes: direct light carries the sun and lamps, indirect the rest.
                bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
                break
            except RuntimeError as e:  # The card is shared: wait for memory.
                print('bake failed, again in 20 s:', str(e)[:200], flush=True)
                if attempt == 3:
                    raise
                time.sleep(20)
        print('  baked %d x %d at %d samples in %.0f s' % (w, h, spp, time.time() - t), flush=True)
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    white().node_tree.nodes['target'].image = None
    bpy.data.images.remove(img)
    px = np.nan_to_num(px.reshape(h, w, 4)[:, :, :3], nan=0, posinf=0, neginf=0)
    return np.maximum(px, 0)


def samples(p, n, spp, through=None, width=1024):
    """Light at loose points p with normals n: one texel and one tiny triangle each."""
    out = np.empty((len(p), 3), np.float32)
    top = width * 2048
    for s in range(0, len(p), top):
        q, m = p[s:s + top], n[s:s + top]
        k = len(q)
        h = max(1, -(-k // width))
        a = np.where(np.abs(m[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
        t = np.cross(a, m)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        b = np.cross(m, t)
        r = 0.0006
        P = np.stack([q - t * r - b * r, q + t * r * 2 - b * r, q - t * r + b * r * 2], 1)
        i = np.arange(k)
        x, y = i % width, i // width
        uv = np.empty((k, 3, 2), np.float64)
        # Covers its own texel's centre and no other.
        for c, (dx, dy) in enumerate(((0.1, 0.1), (1.2, 0.1), (0.1, 1.2))):
            uv[:, c] = np.stack([(x + dx) / width, (y + dy) / h], 1)
        px = bake(P, uv, np.repeat(m[:, None], 3, 1), (width, h), spp, None if through is None else through[s:s + top])
        out[s:s + top] = px.reshape(-1, 3)[:k]
    return out


# ---------------------------------------------------------------- Intel Open Image Denoise, as shipped with Blender
_oidn = None


def denoise(a):
    """Takes the sampling noise off a (h, w, 3) HDR picture."""
    global _oidn
    vp, sz = ctypes.c_void_p, ctypes.c_size_t
    if _oidn is None:
        d = os.path.join(os.path.dirname(bpy.app.binary_path), 'blender.shared')
        os.add_dll_directory(d)
        L = ctypes.CDLL(os.path.join(d, 'OpenImageDenoise.dll'))
        for f in ('oidnNewDevice', 'oidnNewFilter', 'oidnNewBuffer'):
            getattr(L, f).restype = vp
        L.oidnNewBuffer.argtypes = [vp, sz]
        L.oidnWriteBuffer.argtypes = L.oidnReadBuffer.argtypes = [vp, sz, sz, vp]
        L.oidnSetFilterImage.argtypes = [vp, ctypes.c_char_p, vp, ctypes.c_int, sz, sz, sz, sz, sz]
        L.oidnSetFilterBool.argtypes = [vp, ctypes.c_char_p, ctypes.c_bool]
        for f in ('oidnCommitDevice', 'oidnCommitFilter', 'oidnExecuteFilter', 'oidnReleaseFilter', 'oidnReleaseBuffer'):
            getattr(L, f).argtypes = [vp]
        L.oidnNewFilter.argtypes = [vp, ctypes.c_char_p]
        L.oidnGetDeviceError.argtypes = [vp, ctypes.POINTER(ctypes.c_char_p)]
        dev = L.oidnNewDevice(1)  # the processor: the card is busy enough
        L.oidnCommitDevice(dev)
        _oidn = (L, dev)
    L, dev = _oidn
    a = np.ascontiguousarray(a, np.float32)
    h, w, _ = a.shape
    f = L.oidnNewFilter(dev, b'RT')
    bi, bo = L.oidnNewBuffer(dev, a.nbytes), L.oidnNewBuffer(dev, a.nbytes)
    L.oidnWriteBuffer(bi, 0, a.nbytes, a.ctypes.data)
    L.oidnSetFilterImage(f, b'color', bi, 3, w, h, 0, 0, 0)
    L.oidnSetFilterImage(f, b'output', bo, 3, w, h, 0, 0, 0)
    L.oidnSetFilterBool(f, b'hdr', True)
    L.oidnCommitFilter(f)
    L.oidnExecuteFilter(f)
    msg = ctypes.c_char_p()
    if L.oidnGetDeviceError(dev, ctypes.byref(msg)):
        raise RuntimeError('denoiser: %s' % msg.value)
    out = np.empty_like(a)
    L.oidnReadBuffer(bo, 0, a.nbytes, out.ctypes.data)
    for x in (bi, bo):
        L.oidnReleaseBuffer(x)
    L.oidnReleaseFilter(f)
    return np.maximum(out, 0)


# ---------------------------------------------------------------- filling and storing
def clean(a, known, rects, spp, ceilings=(), tops=()):
    """A baked page without noise, patch by patch: neighbours on a page are strangers to each other, and
    the denoiser takes the jumps between them for detail that is to be kept. Texels that lie inside a
    neighbouring wall, or behind a panel, are black; they are filled from the lit part of the patch before
    anything else is done, or every joint in a room would get a dark line. `ceilings` says which patches
    look down: the spots that lamps let into them throw on themselves are taken out; `tops` which look up."""
    out, done, dark = np.zeros_like(a), np.zeros_like(known), []
    for i, (x, y, w, h) in enumerate(rects):
        at = slice(y, y + h), slice(x, x + w)
        t, k = a[at], known[at]
        if not k.any():
            continue
        shut = enclosed(t, k)
        if (k & ~shut).sum() < max(2, 0.004 * k.sum()):
            dark.append((at, k, len(tops) and tops[i]))
            continue
        narrow, lit = min(w, h) < 20, k & ~shut
        if len(ceilings) and ceilings[i] and not narrow:
            v = t.max(2)
            calm_ = around(around(np.where(lit, v, 0))) / np.maximum(around(around(lit.astype(np.float32))), 1)  # its noise aside
            most = np.maximum(opened(np.where(lit, calm_, np.percentile(v[lit], 50)), 4), 0.3 * np.median(v[lit]))
            t = t * np.where(calm_ > 1.5 * most, most / np.maximum(v, 1e-9), 1)[..., None]
        parts = bands(t, lit) if narrow else []
        if parts:
            first = np.zeros_like(t)
            for of, seen in parts:
                first[of] = quiet(t, seen, spp)[of]
        elif narrow:
            first = quiet(t, lit, spp)
        else:
            # Where light comes only by roundabout ways a few samples find it and the others do not: such grain
            # is averaged by itself: the denoiser turns it into blots.
            v, n = t.max(2) * lit, np.maximum(around(lit.astype(np.float32)), 1)
            mean = around(v) / n
            grain = np.sqrt(np.maximum(around(v * v) / n - mean * mean, 0)) / np.maximum(mean, 1e-9) * lit
            grain = smooth(np.repeat(grain[..., None], 3, 2), lit, spp, 6.0)[..., :1]
            rough = np.clip((grain - 0.7) / 0.2, 0, 1)
            first = denoise(np.pad(fill(t, lit), ((24, 24), (24, 24), (0, 0)), 'symmetric'))[24:-24, 24:-24]
            if rough.any():
                most = 5 * smooth(t, lit, spp, 9.0)  # a stray bright sample leaves no star
                first = first * (1 - rough) + smooth(np.minimum(t, most), lit, spp, 4.0) * rough
            # What little shows beside a panel or around a print, a few texels of noise, the denoiser takes for a pattern.
            slim = lit & ~(opened(lit.astype(np.float32), 6) > 0.5)
            if slim.any():
                part = np.clip(around(around(slim.astype(np.float32))) / np.maximum(around(around(lit.astype(np.float32))), 1), 0, 1)[..., None]
                first = first * (1 - part) + quiet(t, lit, spp) * part
        if min(w, h) > 5 and not parts:
            # Texels on the rim reach a little into the next wall and come out too dark.
            v, good = first.max(2), lit
            for least in (0.9, 0.5, 0.5):  # farther in only what is plainly a stain
                rim = good & ~shrink(good)
                good = good & ~(rim & (v < least * grow(np.where(rim, 0, v * good))))
            if not narrow:
                good &= ~joints(first.max(2), lit)
            if good.any() and not good.all():
                first = quiet(t, good, spp) if narrow else fill(first, good)
        if not narrow:
            # Here and there the denoiser leaves speckles. What differs little from the light around it
            # on average is evened out; beside an edge of shadow or sun all texels differ alike, and stay.
            soft = smooth(first, k, spp, 4.0)
            off = np.log2((first.mean(2) + 1e-3) / (soft.mean(2) + 1e-3)) * k
            off = np.abs(around(around(off))) / np.maximum(around(around(k.astype(np.float32))), 1)
            off = np.clip((off - 0.1) / 0.2, 0, 1)[..., None]
            first = soft * (1 - off) + first * off
        out[at], done[at] = np.where(k[..., None], first, 0), k
    # What no light reaches at all is seen only when a storey is lifted off: it gets a quiet share of the rest.
    rest = np.median(out[done], axis=0) * 0.6 if done.any() else np.zeros(3)
    for at, k, top in dark:  # the upper side of a ceiling lies in the open then, and would be a black hole
        out[at], done[at] = np.where(k[..., None], np.maximum(rest, 0.3) if top else rest, 0), k
    return fill(out, done)


def joints(v, k):
    """Straight dark lines one or two texels wide: there the texel's middle fell into the joint between two tiles or
    panels. The joint is drawn as it is, three millimetres wide; its light must not be a shadow of as many centimetres."""
    out = np.zeros_like(k)
    for ax in (0, 1):
        near = [np.maximum(*(np.where(shifted(k, i * turn, ax), np.roll(v, -i * turn, ax), 0) for i in (1, 2))) for turn in (1, -1)]
        line = k & (v < 0.6 * np.minimum(*near))
        run, whole_ = line.copy(), np.zeros_like(k)
        for i in range(1, 16):  # sixteen texels in a row, or it is something else
            run &= shifted(line, i, 1 - ax)
        for i in range(16):
            whole_ |= shifted(run, -i, 1 - ax)
        out |= whole_
    return out


def quiet(t, k, spp):
    """A strip few texels wide has few neighbours to average: it is evened out over a longer way, but for where the
    light truly changes, as at the edge of a patch of sun."""
    fine = smooth(t, k, spp)
    soft = smooth(np.minimum(t, 5 * smooth(t, k, spp, 9.0)), k, spp, 6.0)
    off = np.log2((fine.mean(2) + 1e-3) / (soft.mean(2) + 1e-3)) * k
    off = np.abs(around(around(off))) / np.maximum(around(around(k.astype(np.float32))), 1)
    off = np.clip((off - 0.4) / 0.4, 0, 1)[..., None]
    return soft * (1 - off) + fine * off


def bands(t, lit):
    """A narrow strip that runs through a wall, such as the reveal of a door, is shut across by what stands in the
    middle of it: each side has the light of its own room. Pairs of masks, the texels of a side and those of them
    to average; none if the strip is of one piece."""
    flip = t.shape[0] > t.shape[1]
    v, k = (m.T if flip else m for m in (t.max(2), lit))
    if len(v) < 4 or v.shape[1] < 3 * len(v):
        return []
    n = k.sum(1)
    row = np.array([np.median(v[j][k[j]]) if n[j] > 0.2 * n.max() else 0 for j in range(len(v))])

    def part(a, b):
        for j in sorted(range(a + 1, b - 1), key=lambda j: row[j]):
            sides = min(row[a:j].max(), row[j + 1:b].max())
            if row[j] < 0.3 * sides and sides > 0.1 * row.max():
                return part(a, j) + part(j, b)
        return [(a, b)]

    found, some = part(0, len(v)), []
    if len(found) < 2:
        return []
    for a, b in found:
        of, seen = np.zeros_like(k), k.copy()
        of[a:b] = True
        seen &= of & (row > 0.6 * row[a:b].max())[:, None]
        if not seen.any():
            return []
        some.append((of.T, seen.T) if flip else (of, seen))
    return some


def enclosed(t, k):
    """The texels of a patch that no ray of light has found: none of their surroundings has been found either, or
    a whole row of them, along a joint. With them go those next to them, which are partly covered. In deep shade a
    good many texels stay black by chance; there only a wide black field counts."""
    v, n = t.max(2), around(around(k.astype(np.float32)))
    black = k & (v < 1e-6)
    if not black.any():
        return black
    lit = k & ~black
    share, mean = around(around(lit.astype(np.float32))) / np.maximum(n, 1), around(around(np.where(k, v, 0))) / np.maximum(n, 1)
    near = np.minimum(mean, 2 * np.percentile(v[lit], 75)) if lit.any() else mean  # shade beside a patch of sun is not shut off
    stray = k & (share < 0.12)  # a few rays have lost their way into a hollow
    for _ in range(3):
        share, near = grow(share), grow(near)
    sure = share > 0.93  # close by, hardly a texel has stayed black by chance
    # A little light leaks through some joints: what is far darker than what lies beside it is shut off as well.
    leak = k & sure & (around(np.where(k, v, 0)) / np.maximum(around(k.astype(np.float32)), 1) < 0.06 * near)
    many = around(around(around(black.astype(np.float32)))) > 0.995 * around(n)
    for _ in range(3):
        many = grow(many) > 0
    row = np.zeros_like(k)
    for ax in (0, 1):  # four in a row
        for turn in (1, -1):
            run = black.copy()
            for i in range(1, 4):
                run &= shifted(black, i * turn, ax)
            for i in range(4):
                row |= shifted(run, -i * turn, ax)
    return k & (grow(black & (many | row & sure) | leak | stray) > 0)


def shifted(m, n, ax):
    """The mask moved by n along an axis; what comes in from outside is False."""
    out, size = np.zeros_like(m), m.shape[ax]
    if abs(n) < size:
        a, b = (slice(n, None), slice(0, size - n)) if n >= 0 else (slice(0, n), slice(-n, None))
        out[(b, slice(None)) if ax == 0 else (slice(None), b)] = m[(a, slice(None)) if ax == 0 else (slice(None), a)]
    return out


def opened(v, n):
    """The picture without its bright spots smaller than 2 n + 1 texels."""
    for _ in range(n):
        v = -grow(-v)
    for _ in range(n):
        v = grow(v)
    return v


def around(m):
    """Sum over the 3 x 3 neighbourhood."""
    for ax in (0, 1):
        p = np.pad(m, [(1, 1) if i == ax else (0, 0) for i in (0, 1)])
        m = p[2:] + p[1:-1] + p[:-2] if ax == 0 else p[:, 2:] + p[:, 1:-1] + p[:, :-2]
    return m


def shrink(k):
    return around(k.astype(np.float32)) > 8.5


def smooth(t, k, spp, s=None):
    """One patch averaged over a few texels, its unknown ones left out."""
    raw = s is None
    s = s or float(np.clip(2.6 * (96 / spp) ** 0.5, 1.2, 3.0))
    g = np.exp(-0.5 * (np.arange(-int(3 * s), int(3 * s) + 1) / s) ** 2)
    # A stray bright sample counts no more than the patch's brightest tenth.
    c = (np.minimum(t, np.percentile(t[k], 95, axis=0) * 1.3) if raw else t) * k[..., None]
    v = np.dstack([c, k.astype(np.float32)])
    for _ in range(2):  # along both axes
        n, total = len(v), np.zeros_like(v)
        for i, weight in enumerate(g, -(len(g) // 2)):
            if abs(i) < n:
                total[max(0, -i):n - max(0, i)] += weight * v[max(0, i):n - max(0, -i)]
        v = total.transpose(1, 0, 2)
    return v[..., :3] / np.maximum(v[..., 3:], 1e-6)


def dimmed(a, reach=64, most=8):
    """Keeps the texels right beside a lamp from being so bright that their neighbours lose all fineness
    in storage: at most `most` times the mean around them. They are white in the picture anyway."""
    h, w, _ = a.shape
    v = a.max(2)
    m = np.pad(v, ((reach, reach), (reach, reach)), 'edge').cumsum(0, np.float64).cumsum(1)
    m = np.pad(m, ((1, 0), (1, 0)))
    n = 2 * reach + 1
    mean = (m[n:, n:] - m[:-n, n:] - m[n:, :-n] + m[:-n, :-n])[:h, :w] / n ** 2
    top = np.maximum(mean * most, 0.02)
    return a * np.minimum(1, top / np.maximum(v, 1e-9))[..., None].astype(a.dtype)


def field(points, normals, c, w, size):
    """The light around each point as a smooth field: in cells of `size` metres, brightness that varies
    with the direction a surface faces, fitted to all samples nearby and read at each point."""
    base = points / size - 0.5
    low = np.floor(base).astype(np.int64)
    part = base - low
    A = np.concatenate([np.ones((len(points), 1)), normals], 1)
    AA = (A[:, :, None] * A[:, None]).reshape(-1, 16)
    Ac = (A[:, :, None] * c[:, None]).reshape(-1, 12)
    corners = [np.array([i, j, k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cells = np.concatenate([low + o for o in corners])
    cells -= cells.min(0)
    span = cells.max(0) + 1
    ids, inv = np.unique(cells @ np.array([span[1] * span[2], span[2], 1]), return_inverse=True)
    inv = inv.reshape(8, -1)
    share = np.stack([np.where(o, part, 1 - part).prod(1) for o in corners])
    left, right = np.zeros((len(ids), 16)), np.zeros((len(ids), 12))
    for i, f in zip(inv, share):
        for k in range(16):
            left[:, k] += np.bincount(i, f * w * AA[:, k], len(ids))
        for k in range(12):
            right[:, k] += np.bincount(i, f * w * Ac[:, k], len(ids))
    n = left[:, :1]
    left = left.reshape(-1, 4, 4) + (n[:, :, None] * 0.04 + 1e-6) * np.diag([0, 1, 1, 1.0]) + 1e-9 * np.eye(4)
    x = np.linalg.solve(left, right.reshape(-1, 4, 3))
    out, total = np.zeros_like(c), np.zeros(len(points))
    for i, f in zip(inv, share):
        f = f * np.minimum(n[i, 0], 3)
        total += f
        for k in range(3):
            out[:, k] += f * (A * x[i, :, k]).sum(1)
    return out / np.maximum(total, 1e-12)[:, None]


def calm(points, normals, faces, c):
    """Light at corners without its noise: evened out along each surface, and where it then differs little
    from the smooth light of its surroundings, or only by itself, replaced by that. Patches of sun and
    deep shade stay."""
    # Corners at one place that face the same way share their light, whatever their finish.
    first, inv = np.unique(np.round(np.hstack([points * 2000, normals * 20])).astype(np.int64), axis=0, return_index=True, return_inverse=True)[1:]
    inv = inv.ravel()
    n = len(first)
    c = np.stack([np.bincount(inv, c[:, k], n) / np.bincount(inv, minlength=n) for k in range(3)], 1)
    P, N, f = points[first], normals[first], inv[faces]
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    e = np.concatenate([e, e[:, ::-1]])
    a, b = e.T
    grey = np.array([0.2126, 0.7152, 0.0722])

    def along(v, w, rounds):
        """Averages over the neighbours on the surface, with a weight per edge."""
        total = 1 + np.bincount(a, w, n)
        for _ in range(rounds):
            v = (v + np.stack([np.bincount(a, w * v[b, k], n) for k in range(v.shape[1])], 1)) / total[:, None]
        return v

    # Corners stuck inside a neighbour see nothing: they take the light of the corners next to them.
    seen = (c @ grey > 3e-4).astype(float)
    has = seen.copy()
    for _ in range(40):  # a fold or a drawer's inside may be many corners deep
        m = np.bincount(a, has[b], n)
        new = (has == 0) & (m > 0)
        if not new.any():
            break
        c[new] = (np.stack([np.bincount(a, has[b] * c[b, k], n) for k in range(3)], 1)[new]) / m[new][:, None]
        has[new] = 1
    trust = np.maximum(seen, 1e-3)
    wide = field(P, N, c, trust, 0.45)
    # A stray bright corner, or one at the very edge of the sun, does not colour its whole neighbourhood.
    y, v = c @ grey, np.maximum(wide @ grey, 1e-4)
    trust = trust / (1 + (y / v / 2.5) ** 4)
    wide = np.maximum(field(P, N, c, trust, 0.45), 0.25 * np.minimum(wide, c.mean(0) * 50).clip(0))
    near = np.maximum(field(P, N, c, trust, 0.18), 0.3 * wide)
    smooth = np.maximum(near, 1e-5)
    bent = np.exp(-6 * ((N[a] - N[b]) ** 2).sum(1))
    v = np.log2(c @ grey + 1e-4)
    own = along(c, bent * np.exp(-((v[a] - v[b]) / 0.9) ** 2), 5)
    # How far the surface really departs from its surroundings, judged over a hand's breadth.
    away = np.log2((own @ grey + 1e-3) / (smooth @ grey + 1e-3))
    away = along(away[:, None], bent, 3)[:, 0]
    t = np.clip((np.abs(away) - 0.35) / 0.65, 0, 1)
    t = (t * t * (3 - 2 * t))[:, None]
    # No corner is left much darker than what is around it: it would smear over the triangles it belongs to.
    return np.maximum(smooth * (1 - t) + own * t, 0.28 * wide)[inv]


def fill(a, known):
    """Spreads the known texels into the empty ones (pull-push), so that nothing bleeds in and
    the picture compresses well."""
    levels = [(a * known[..., None], known.astype(np.float32))]
    while min(levels[-1][1].shape) > 1:
        c, w = levels[-1]
        h2, w2 = (c.shape[0] + 1) // 2, (c.shape[1] + 1) // 2
        pad = ((0, h2 * 2 - c.shape[0]), (0, w2 * 2 - c.shape[1]))
        c, w = np.pad(c, (*pad, (0, 0))), np.pad(w, pad)
        add = lambda m: m[0::2, 0::2] + m[1::2, 0::2] + m[0::2, 1::2] + m[1::2, 1::2]
        levels.append((add(c), add(w)))
    c, w = levels[-1]
    up = c / np.maximum(w[..., None], 1e-9)
    for c, w in reversed(levels[:-1]):
        up = np.repeat(np.repeat(up, 2, 0), 2, 1)
        p = np.pad(up, ((1, 1), (1, 1), (0, 0)), 'edge')  # without steps
        p = (p[2:] + p[1:-1] * 2 + p[:-2]) / 4
        up = ((p[:, 2:] + p[:, 1:-1] * 2 + p[:, :-2]) / 4)[: c.shape[0], : c.shape[1]]
        k = (w > 0)[..., None]
        up = np.where(k, c / np.maximum(w[..., None], 1e-9), up)
    return up


BLOCK = 8
LOW, SPAN = -12.0, 18.0  # gain = 2 ** (LOW + SPAN * byte / 255)


def grow(m):
    """Largest of the 3 x 3 neighbourhood."""
    for ax in (0, 1):
        p = np.pad(m, [(1, 1) if i == ax else (0, 0) for i in (0, 1)], 'edge')
        m = np.maximum(np.maximum(p[2:], p[:-2]), p[1:-1]) if ax == 0 else np.maximum(np.maximum(p[:, 2:], p[:, :-2]), p[:, 1:-1])
    return m


def encode(a):
    """HDR picture -> (8-bit rgb, 8-bit gain at 1/8 size). light = rgb^2 * gain, the gain read
    with the card's own bilinear filter. Sunlit floors and dim corners both keep their steps fine."""
    h, w, _ = a.shape
    bh, bw = h // BLOCK, w // BLOCK
    top = a.max(2).reshape(bh, BLOCK, bw, BLOCK).max((1, 3))
    code = np.clip(np.ceil((np.log2(np.maximum(grow(top), 1e-9)) - LOW) / SPAN * 255), 0, 255).astype(np.uint8)
    c = code.astype(np.float32)
    y, x = (np.arange(h) + 0.5) / BLOCK - 0.5, (np.arange(w) + 0.5) / BLOCK - 0.5
    def axis(v, n):
        f = np.floor(v)
        return np.clip(f, 0, n - 1).astype(int), np.clip(f + 1, 0, n - 1).astype(int), (v - f).astype(np.float32)
    y0, y1, fy = axis(y, bh)
    x0, x1, fx = axis(x, bw)
    rows = c[:, x0] * (1 - fx) + c[:, x1] * fx
    full = rows[y0] * (1 - fy[:, None]) + rows[y1] * fy[:, None]
    gain = np.exp2(LOW + SPAN * full / 255)
    rgb = np.sqrt(np.clip(a / gain[..., None], 0, 1)) * 255
    noise = np.random.default_rng(1).random(rgb.shape[:2], np.float32)[..., None]
    return np.clip(rgb + noise, 0, 255).astype(np.uint8), code
