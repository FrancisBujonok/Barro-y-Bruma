# Barro y Bruma - renders several weapon layers of the hero in one go. Loaded by hero_load.py after hero_layers.py.
#
# start_render (hero_layers.py) draws each layer alone, two renders per layer: with six new weapons that was more
# than two hours. Here up to six copies of the posed hero stand side by side ("lanes"), each one with a different
# weapon and all of them as a holdout that cuts it and shades it, and one render gives the colour and the position
# of the six. The lanes are whole pictures apart (512 pixels), so every pixel is the one start_render would give.
#
#   g = bpy.app.driver_namespace['HL_reload'](); g['start_lanes'](g['CLIPS'])        # everything that is missing
#   progress in layers/armas/_progreso.txt; ends with DONE or ERROR
#
# Each clip is kept in layers/armas/<clip>.npz (the packed cells of its lane layers) and written to
# Assets/Resources/HeroCapas next to the layers that were there; if a weapon reaches further than the old cells,
# they are all given a little more room (same picture, new margins).
import bpy, os, json, time, math, zlib
import numpy as np
from mathutils import Vector, Matrix

ARMAS_DIR = os.path.join(LAYER_DIR, "armas")
LANE_COLS, LANE_ROWS = 3, 2
LANE_FAR = 20              # lanes stand this many pictures to the right, away from the real hero
SIDE = CELL * 4            # one picture, in rendered pixels

# trail of each weapon in its own frame: inner point at the old end, at the new end, outer point (as SMEAR_SHAPE)
TRAIL = {'cuchillo': ((0, 0, -0.33), (0, 0, -0.16), (0, 0, -0.39)),
         'hoz': ((0.10, 0, -0.42), (0, 0, -0.22), (0.13, 0, -0.47)),
         'cayado': ((0, 0, -0.84), (0, 0, -0.64), (0.05, 0, -0.89)),        # wood does not flash: a thin trail
         'garrote': ((0, 0, -0.55), (0, 0, -0.40), (0, 0, -0.59)),
         'hachuela': ((0.10, 0, -0.41), (0.02, 0, -0.22), (0.16, 0, -0.42)),
         'pala': ((0, 0, -0.62), (0, 0, -0.44), (0, 0, -0.67))}


def layers_of_clip(name):
    """Lane layers a clip can need: the ones in hand of its family, and the ones put away."""
    if name.endswith('_h'):
        return ['pala', 'pala_espalda']
    away = [L for L in LANE_LAYERS if '_' in L]
    if name.endswith('_s'):
        return away
    return [L for L in LANE_LAYERS if '_' not in L and L != 'pala'] + [L for L in away if L != 'pala_espalda']


def shows(layer):
    """After the pose is applied: is there anything of this layer to render?"""
    return any(n in bpy.data.objects and not bpy.data.objects[n].hide_render for n in LAYERS[layer])


# ---- the edge towards the blow ---------------------------------------------------------------------------

def add_rolls(clips):
    """The sword's blows do not care which side of the blade leads. For the others, state['roll'] turns the weapon
    in the fist so +X (the edge) leads the blow: worked out on the frames with a trail, kept before and after."""
    for n, frames in clips.items():
        hits = [i for i in SMEAR.get(n, []) if 0 < i < len(frames)]
        if not hits or n.endswith('_h'):
            continue
        roll = {}
        for i in hits:
            apply(frames[i - 1], 0)
            A = weapon_world(frames[i - 1]).to_3x3()
            apply(frames[i], 0)
            B = weapon_world(frames[i]).to_3x3()
            a, b = (A @ Vector((0, 0, -1))).normalized(), (B @ Vector((0, 0, -1))).normalized()
            t = b * a.dot(b) - a                     # where the far end is going when it arrives
            if t.length < 0.05:
                continue
            x, y = (B @ Vector((1, 0, 0))).normalized(), (B @ Vector((0, 1, 0))).normalized()
            roll[i] = math.degrees(math.atan2(t.dot(y), t.dot(x)))
        if not roll:
            continue
        ks = sorted(roll)
        for i, st in enumerate(frames):
            if i in roll:
                r = roll[i]
            elif i < ks[0]:
                r = roll[ks[0]] * (1.0 if i == ks[0] - 1 else 0.5)
            else:
                r = roll[[k for k in ks if k < i][-1]]
                if i == len(frames) - 1:
                    r *= 0.5
            frames[i] = dict(st, roll=r)
    return clips


# ---- the lanes in the scene ------------------------------------------------------------------------------

def _collection(name, objs):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in list(c.objects):
        if o.name not in objs:
            c.objects.unlink(o)
    for n in objs:
        o = bpy.data.objects.get(n)
        if o and o.name not in c.objects:
            c.objects.link(o)
    return c


def _instancer(name, coll, at):
    e = bpy.data.objects.get(name)
    if e is None:
        e = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(e)
    e.instance_type = 'COLLECTION'
    e.instance_collection = coll
    e.location = at
    return e


def lanes_on():
    """Puts the lanes, the wide camera and the picture format. Returns what lanes_off needs."""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    cam = sc.camera
    keep = {'loc': cam.location.copy(), 'scale': cam.data.ortho_scale, 'res': (sc.render.resolution_x, sc.render.resolution_y),
            'fmt': sc.render.image_settings.file_format, 'depth': sc.render.image_settings.color_depth,
            'pos': vl.use_pass_position, 'flags': {o.name: (o.is_holdout, o.visible_shadow) for o in drawable()}}
    if hasattr(sc.render.image_settings, 'media_type'):
        keep['media'] = sc.render.image_settings.media_type
        sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth = '32'
    vl.use_pass_position = True
    R = cam.matrix_world.to_3x3()
    right, up = R.col[0].normalized(), R.col[1].normalized()
    step = keep['scale']
    far = right * (LANE_FAR * step)
    keep['at'] = [far + right * ((c - (LANE_COLS - 1) / 2.0) * step) + up * (((LANE_ROWS - 1) / 2.0 - r) * step)
                  for r in range(LANE_ROWS) for c in range(LANE_COLS)]
    cam.location = keep['loc'] + far
    cam.data.ortho_scale = step * LANE_COLS
    sc.render.resolution_x, sc.render.resolution_y = SIDE * LANE_COLS, SIDE * LANE_ROWS
    base = [o.name for o in drawable() if layer_of(o.name) == 'base']
    for o in drawable():
        if o.name in base:
            o.is_holdout = True
        else:
            o.visible_shadow = False
    bc = _collection('Carril_Base', base)
    for k, at in enumerate(keep['at']):
        _instancer('Carril_%d_Cuerpo' % k, bc, at)
    return keep


def lanes_off(keep):
    sc = bpy.context.scene
    cam = sc.camera
    cam.location, cam.data.ortho_scale = keep['loc'], keep['scale']
    sc.render.resolution_x, sc.render.resolution_y = keep['res']
    if 'media' in keep:
        sc.render.image_settings.media_type = keep['media']
    sc.render.image_settings.file_format = keep['fmt']
    sc.render.image_settings.color_depth = keep['depth']
    bpy.context.view_layer.use_pass_position = keep['pos']
    for n, (h, s) in keep['flags'].items():
        o = bpy.data.objects.get(n)
        if o:
            o.is_holdout, o.visible_shadow = h, s
    for o in [o for o in bpy.data.objects if o.name.startswith('Carril_')]:
        bpy.data.objects.remove(o)
    for c in [c for c in bpy.data.collections if c.name.startswith('Carril_')]:
        bpy.data.collections.remove(c)
    for id_ in TRAIL:
        kill_trail(id_)


def kill_trail(id_):
    o = bpy.data.objects.get(id_ + '_Estela')
    if o:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)


def pose_lanes(frames, i, d):
    """The frame's pose, with the trail of every weapon in hand (a frame with 'smear')."""
    for id_ in TRAIL:
        kill_trail(id_)
    st = frames[i]
    hands = [id_ for id_ in TRAIL if (st.get('axe') if id_ == 'pala' else st.get('sword', 'hand')) == 'hand']
    if st.get('smear') and i > 0:
        # both ends of the sweep with the turn of this frame, so the trail is the arc of the blow and not of the fist
        apply(dict(frames[i - 1], roll=st.get('roll', 0.0)), d)
        bpy.context.view_layer.update()
        A = {id_: bpy.data.objects['W_' + id_].matrix_world.copy() for id_ in hands}
        apply(st, d)
        bpy.context.view_layer.update()
        for id_ in hands:
            SMEAR_SHAPE[id_ + '_Estela'] = TRAIL[id_]
            build_smear(A[id_], bpy.data.objects['W_' + id_].matrix_world.copy(), name=id_ + '_Estela')
            bpy.data.objects[id_ + '_Estela'].visible_shadow = False
    else:
        apply(st, d)
    bpy.context.view_layer.update()


def _srgb8(a):
    a = np.clip(a, 0, 1)
    return np.round(np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-9), 1 / 2.4) - 0.055) * 255.0)


def render_lanes(frames, i, d, layers, keep):
    """{layer: (colour SIDExSIDEx4 float 0..1, depth along the camera SIDExSIDE)} for the layers that show."""
    import OpenImageIO as oiio
    pose_lanes(frames, i, d)
    todo = [L for L in layers if shows(L)]
    out = {}
    path = os.path.join(ARMAS_DIR, "_carriles.exr")
    fwd = cam_forward()
    sc = bpy.context.scene
    n = LANE_COLS * LANE_ROWS
    for p in range(0, len(todo), n):
        part = todo[p:p + n]
        for k in range(n):
            e = bpy.data.objects['Carril_%d_Cuerpo' % k]
            e.hide_render = k >= len(part)
            if k < len(part):
                objs = [x for x in LAYERS[part[k]] if x in bpy.data.objects]
                _instancer('Carril_%d_Arma' % k, _collection('Carril_%d' % k, objs), keep['at'][k]).hide_render = False
            elif bpy.data.objects.get('Carril_%d_Arma' % k):
                bpy.data.objects['Carril_%d_Arma' % k].hide_render = True
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        inp = oiio.ImageInput.open(path)
        got = {}
        k = 0
        while inp.seek_subimage(k, 0):               # one part per pass: ViewLayer.Combined.R, ...
            spec = inp.spec()
            a = np.asarray(inp.read_image(k, 0, 0, spec.nchannels, 'float')).reshape(spec.height, spec.width, spec.nchannels)
            for j, m in enumerate(spec.channelnames):
                got[tuple(m.split('.')[-2:])] = a[..., j]
            k += 1
        inp.close()

        def ch(kind, c):
            return got[(kind, c)]
        col = np.stack([_srgb8(ch('Combined', c)) for c in 'RGB'] + [np.where(ch('Combined', 'A') >= 0.5, 255.0, 0.0)], -1)
        dep = sum(ch('Position', c) * float(f) for c, f in zip('XYZ', fwd))
        for k, L in enumerate(part):
            r, c = divmod(k, LANE_COLS)
            ys, xs = slice(r * SIDE, (r + 1) * SIDE), slice(c * SIDE, (c + 1) * SIDE)
            out[L] = ((col[ys, xs] / 255.0).astype(np.float32), dep[ys, xs])
    return out


def lane_pack(col, dep, base_idx, base_top):
    """The packed cells of one layer in one frame, the same numbers start_export writes."""
    f = 4
    data = np.zeros((CELL, CELL, 4), np.uint8)
    dq = np.full((CELL, CELL), 65535, np.uint16)
    ys, xs = np.nonzero(col[..., 3] >= 0.5)
    if not len(xs):
        return data, dq
    y0, y1, x0, x1 = ys.min() // f, ys.max() // f + 1, xs.min() // f, xs.max() // f + 1
    sy, sx = slice(y0 * f, y1 * f), slice(x0 * f, x1 * f)
    a = col[sy, sx]
    # layer_cells takes the position picture: give it one whose depth along the camera is this one
    pos = np.zeros(a.shape, np.float32)
    pos[..., :3] = dep[sy, sx, None] * cam_forward()[None, None] * 0.2 + 0.5
    pos[..., 3] = a[..., 3]
    top, cover, count, depth = layer_cells(a, pos, cam_forward())
    c = data[y0:y1, x0:x1]
    c[..., 0], c[..., 1], c[..., 2] = top + 1, cover, count
    c[..., 3] = base_hidden(a, base_idx[sy, sx], base_top[y0:y1, x0:x1])
    dq[y0:y1, x0:x1] = quant_depth(np.where(cover > 0, depth, np.inf)).astype(np.uint16)
    return data, dq


def base_of(tag):
    """The base's sub-pixels and top colours of a frame, from its render on disk."""
    a = px_load(os.path.join(RENDER_DIR, "%s__base.png" % tag))
    idx = palette_index_hi(a)
    f = 4
    blk = idx.reshape(CELL, f, CELL, f).transpose(0, 2, 1, 3).reshape(CELL, CELL, f * f)
    counts = (blk[..., None] == np.arange(len(PAL))).sum(2)
    top = np.where((blk >= 0).any(2), counts.argmax(-1), -1)
    return idx, top


def preview_sheet(clips, picks1, picks2, out):
    """One row per weapon, one column per pose [(clip, view, frame)], at game size: the base from disk and the weapon,
    stacked as Unity does. picks1 for the one-hand weapons, picks2 for the spade. Call add_rolls(clips) first."""
    keep = lanes_on()
    cells = {}
    try:
        for (n, d, i) in sorted(set(picks1 + picks2)):
            got = render_lanes(clips[n], i, d, layers_of_clip(n), keep)
            tag = "%s_d%d_f%d" % (n, d, i + 1)
            idx, top = base_of(tag)
            t, c, k, _ = layer_cells(px_load(os.path.join(RENDER_DIR, "%s__base.png" % tag)),
                                     px_load(os.path.join(RENDER_DIR, "pos_%s__base.png" % tag)), cam_forward())
            bd = np.zeros((CELL, CELL, 4), np.uint8)
            bd[..., 0], bd[..., 1], bd[..., 2] = t + 1, c, k
            cells[(n, d, i)] = (bd, {L: lane_pack(v[0], v[1], idx, top) for L, v in got.items()})
    finally:
        lanes_off(keep)
    rows = []
    for id_ in TRAIL:
        row = []
        for p in (picks2 if id_ == 'pala' else picks1):
            bd, got = cells[p]
            col, _ = compose_packed([('base', bd, None)] + [(L, v[0], v[1].astype(np.int64)) for L, v in got.items() if ITEM[L] == id_])
            row.append(outline(col.astype(np.int32)))
        rows.append(np.concatenate(row, 1))
    px_save(np.concatenate(rows, 0), out)


# ---- storage ---------------------------------------------------------------------------------------------

def lane_cells(n, d):
    """{layer: (data of every frame, depth of every frame)} of one view, from layers/armas (for start_export)."""
    p = os.path.join(ARMAS_DIR, n + ".npz")
    if not os.path.exists(p):
        return {}
    with np.load(p) as z:
        return {k[:-5]: (z[k][d], z[k[:-5] + '_prof'][d].astype(np.int64)) for k in z.files if k.endswith('_capa')}


def _bytes_load(path):
    a = px_load(path)
    return np.round(a * 255.0).astype(np.uint8)


def _bytes_save(arr, path):
    """RGBA uint8 as a PNG under a .bytes name (no colour handling of any kind)."""
    import struct
    h, w = arr.shape[:2]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), arr.reshape(h, w * 4)], 1).tobytes()

    def chunk(t, b):
        return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b) & 0xffffffff)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                 + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def write_clip(n, frames, views=8):
    """Adds the lane layers of a clip to HeroCapas. Old layers are only touched when the cells have to grow."""
    path = os.path.join(UNITY_LAYERS, "_meta.json")
    with open(path) as fh:
        meta = json.load(fh)
    e = [c for c in meta['clips'] if c['name'] == n][0]
    x0 = FEET[0] - e['feetX']
    y1 = CELL - (FEET[1] - e['feetY'])
    x1, y0 = x0 + e['w'], y1 - e['h']
    got = {}
    for d in range(views):
        for L, (data, dq) in lane_cells(n, d).items():
            got.setdefault(L, []).append((data, dq))
    nx0, ny0, nx1, ny1 = x0, y0, x1, y1
    for L, v in got.items():
        m = np.stack([a[0][..., 1] for a in v]).max((0, 1))
        ys, xs = np.nonzero(m)
        if len(xs):
            nx0, nx1 = min(nx0, max(0, xs.min() - 2)), max(nx1, min(CELL, xs.max() + 3))
            ny0, ny1 = min(ny0, max(0, ys.min() - 2)), max(ny1, min(CELL, ys.max() + 3))
    nf, w, h, W, H = len(frames), e['w'], e['h'], int(nx1 - nx0), int(ny1 - ny0)
    grew = (W, H) != (w, h)
    if grew:
        def pad(p, empty):
            if not os.path.exists(p):
                return
            a = _bytes_load(p)
            b = np.zeros((views * H, nf * W, 4), np.uint8)
            b[...] = empty
            for d in range(views):
                for i in range(nf):
                    Y, X = d * H + int(y0 - ny0), i * W + int(x0 - nx0)
                    b[Y:Y + h, X:X + w] = a[d * h:(d + 1) * h, i * w:(i + 1) * w]
            _bytes_save(b, p)
        for L in e['layers']:
            if L in LANE_LAYERS:
                continue
            pad(os.path.join(UNITY_LAYERS, L, n + ".bytes"), (0, 0, 0, 0))
            if L != 'base':
                pad(os.path.join(UNITY_LAYERS, L, n + "_prof.bytes"), (255, 255, 0, 255))
        pad(os.path.join(UNITY_LAYERS, 'base', n + "_zonas.bytes"), (0, 0, 0, 0))
    for L, v in got.items():
        s = np.zeros((views * H, nf * W, 4), np.uint8)
        p = np.zeros_like(s)
        for d, (data, dq) in enumerate(v):
            for i in range(nf):
                Y, X = slice(d * H, (d + 1) * H), slice(i * W, (i + 1) * W)
                s[Y, X] = data[i][ny0:ny1, nx0:nx1]
                q = dq[i][ny0:ny1, nx0:nx1]
                p[Y, X, 0], p[Y, X, 1], p[Y, X, 3] = q >> 8, q & 255, 255
        _bytes_save(s, os.path.join(UNITY_LAYERS, L, n + ".bytes"))
        _bytes_save(p, os.path.join(UNITY_LAYERS, L, n + "_prof.bytes"))
    e.update({'w': W, 'h': H, 'feetX': int(FEET[0] - nx0), 'feetY': int(FEET[1] - (CELL - ny1)),
              'layers': [L for L in e['layers'] if L not in LANE_LAYERS] + [L for L in LANE_LAYERS if L in got]})
    have = [l['id'] for l in meta['layers']]
    for L in got:
        if L not in have:
            meta['layers'].append({'id': L, 'item': ITEM[L]})
    with open(path, 'w') as fh:
        json.dump(meta, fh, indent=1)
    return grew


# ---- the run ---------------------------------------------------------------------------------------------

def start_lanes(clips, names=None, views=8, redo=False):
    """Renders and writes the lane layers of every clip that does not have them yet, in the background."""
    os.makedirs(ARMAS_DIR, exist_ok=True)
    add_rolls(clips)
    log = os.path.join(ARMAS_DIR, "_progreso.txt")
    names = [n for n in (names or list(clips.keys())) if redo or not os.path.exists(os.path.join(ARMAS_DIR, n + ".npz"))]
    jobs = [(n, d, i) for n in names for d in range(views) for i in range(len(clips[n]))]
    st = {'k': 0, 'jobs': jobs, 't0': time.time(), 'err': None, 'cells': {}, 'keep': None, 'lines': []}
    bpy.app.driver_namespace['LANES'] = st

    def write(last=''):
        with open(log, 'w') as fh:
            fh.write("\n".join(st['lines']) + "\n%d/%d cuadros, %.0f s\n%s" % (st['k'], len(jobs), time.time() - st['t0'], last))

    def tick():
        try:
            if st['keep'] is None:
                st['keep'] = lanes_on()
            if st['k'] >= len(jobs):
                lanes_off(st['keep'])
                write("DONE\n")
                return None
            n, d, i = jobs[st['k']]
            nf = len(clips[n])
            layers = layers_of_clip(n)
            got = render_lanes(clips[n], i, d, layers, st['keep'])
            idx, top = base_of("%s_d%d_f%d" % (n, d, i + 1))
            for L, (col, dep) in got.items():
                if L not in st['cells']:
                    st['cells'][L] = (np.zeros((views, nf, CELL, CELL, 4), np.uint8), np.full((views, nf, CELL, CELL), 65535, np.uint16))
                data, dq = lane_pack(col, dep, idx, top)
                st['cells'][L][0][d, i], st['cells'][L][1][d, i] = data, dq
            st['k'] += 1
            if d == views - 1 and i == nf - 1:
                z = {}
                for L, (a, b) in st['cells'].items():
                    z[L + '_capa'], z[L + '_prof'] = a, b
                np.savez_compressed(os.path.join(ARMAS_DIR, n + ".npz"), **z)
                st['cells'] = {}
                grew = write_clip(n, clips[n], views)
                st['lines'].append("%s: %s%s" % (n, ", ".join(sorted(k[:-5] for k in z if k.endswith('_capa'))), " (mas margen)" if grew else ""))
                write()
            elif st['k'] % 20 == 0:
                write()
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            try:
                lanes_off(st['keep'])
            except Exception:
                pass
            write("ERROR\n" + st['err'])
            return None

    write()
    bpy.app.timers.register(tick, first_interval=0.1)
    return len(jobs)
