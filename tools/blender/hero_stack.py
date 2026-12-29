# Barro y Bruma - the whole hero in layers, in one run (2026-12-29). Loaded by hero_load.py after hero_lanes.py.
#
# Until now the red hood and cloak were part of the body: every other layer was cut by them, so no other coat could take
# their place. Now the body is only the body (clothes, face and hair) and the coat is one more layer
# (hero_coats_build.py). That changes what every layer keeps, so they are all rendered again, here, in one go:
#   - up to nine copies of the posed hero stand side by side, each with one thing on (a coat, a piece of armour, a
#     weapon) and one with nothing. One render gives colour and position of the nine;
#   - a sub-pixel belongs to the thing when it is not where the bare body is. So the body cuts it exactly, as before;
#   - what a coat only darkens (the face under a brim, the chest under a hood) is a second layer, '<coat>_sombra', that
#     lies on the body and goes under any armour;
#   - armour and weapons take the shadow of the old hood and cloak, as always (copies that only cast shadow), so they
#     look the same under any coat.
#
#   g = bpy.app.driver_namespace['HL_reload'](); g['start_stack']()          # renders what is missing (background)
#   g['start_write']()                                                       # writes Assets/Resources/HeroCapas
#   progress in layers/capas/_progreso.txt; both end with DONE or ERROR
#
# Each clip is kept in layers/capas/<clip>.npz without the depth bias, so BIAS can be changed and written again without
# rendering. To redo one coat: start_stack(only=['capa_corta', 'capa_corta_sombra'], redo=True).
import bpy, os, json, time, math
import numpy as np

STACK_DIR = os.path.join(LAYER_DIR, "capas")
LCOLS, LROWS = 9, 1         # in a row: stacked in rows the pictures drift a fifth of a pixel each
SAME = 0.002               # metres: nearer than this to the bare body along the camera, it is the body

COAT_OBJECTS = {
    'capa_roja': ['Hood', 'Cloak', 'Scarf', 'ScarfTail'],
    'capote_luto': 'capote_', 'capa_corta': 'corta_', 'manto_hierbas': 'manto_', 'delantal_cirujano': 'delantal_',
    'sayal_penitente': 'sayal_', 'gaban_buhonero': 'gaban_', 'piel_lobo': 'piel_',
}
HOODED = ['capa_roja', 'capa_corta', 'sayal_penitente', 'piel_lobo']        # inside them there is no face
CASTERS = ['Hood', 'Cloak', 'Scarf', 'ScarfTail']                          # what shades armour and weapons

STACK = dict(LAYERS)
STACK['hacha_espalda'] = [n for n in LAYERS['hacha_espalda'] if n != 'X_Correa']
STACK['pala_espalda'] = [n for n in LAYERS['pala_espalda'] if n != 'pala_Correa']
STACK['hacha_correa'] = ['X_Correa']                                        # the straps go under the coat
STACK['pala_correa'] = ['pala_Correa']
STACK['rostro_sombra'] = ['S_Rostro', 'Eye.L', 'Eye.R']
for _c, _p in COAT_OBJECTS.items():
    STACK[_c] = _p if isinstance(_p, list) else sorted(o.name for o in bpy.data.objects if o.name.startswith(_p))

STACK_ITEM = dict({L: ITEM.get(L, L) for L in STACK}, base='', rostro_sombra='|'.join(HOODED),
                  hacha_correa='arma_pesada', pala_correa='pala', **{c + '_sombra': c for c in COAT_OBJECTS})

# Metres towards the camera when stacking. The coat goes over the armour, what hangs outside it over the coat.
STACK_BIAS = {'capucha_cuero': 0.03, 'cofia_malla': 0.03, 'mangas_cuero': 0.02, 'mangas_malla': 0.02,
              'rostro_sombra': 0.01, 'hacha_correa': 0.012, 'pala_correa': 0.012}
STACK_BIAS.update({c: 0.045 for c in COAT_OBJECTS})
STACK_BIAS.update({L: 0.07 for L in STACK if L.endswith('_espalda') or L.endswith('_cinto') or L == 'vaina'})


# What goes on the head is cut by the bald head: hair pressed under a hood must not come through it.
ON_HEAD = list(COAT_OBJECTS) + ['rostro_sombra', 'capucha_cuero', 'cofia_malla']
HAIR = ['H_Pelo', 'H_Ojos']
BALD = '*'                 # the lane of the bare body without hair


def in_stack(name):
    return any(name in v for v in STACK.values())


def layers_for(clip):
    """What a clip can show, from what it showed until now (_meta.json), plus the coats."""
    with open(os.path.join(UNITY_LAYERS, "_meta.json")) as fh:
        meta = json.load(fh)
    old = [c for c in meta['clips'] if c['name'] == clip][0]['layers']
    out = [L for L in old if L in STACK and L not in COAT_OBJECTS and L != 'rostro_sombra' and not L.endswith('_correa')]
    out += [s for s, b in (('hacha_correa', 'hacha_espalda'), ('pala_correa', 'pala_espalda')) if b in out or s in old]
    return list(COAT_OBJECTS) + ['rostro_sombra'] + out


# ---- the scene -------------------------------------------------------------------------------------------

def stack_on():
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    cam = sc.camera
    keep = {'loc': cam.location.copy(), 'scale': cam.data.ortho_scale, 'res': (sc.render.resolution_x, sc.render.resolution_y),
            'fmt': sc.render.image_settings.file_format, 'depth': sc.render.image_settings.color_depth, 'pos': vl.use_pass_position,
            'flags': {o.name: (o.is_holdout, o.visible_shadow, o.hide_render) for o in drawable()}}
    if hasattr(sc.render.image_settings, 'media_type'):
        keep['media'] = sc.render.image_settings.media_type
        sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth = '32'
    sc.render.image_settings.exr_codec = 'NONE'
    vl.use_pass_position = True
    R = cam.matrix_world.to_3x3()
    right, up = R.col[0].normalized(), R.col[1].normalized()
    step = keep['scale']
    far = right * (LANE_FAR * step)
    keep['at'] = [far + right * ((c - (LCOLS - 1) / 2.0) * step) + up * (((LROWS - 1) / 2.0 - r) * step)
                  for r in range(LROWS) for c in range(LCOLS)]
    cam.location = keep['loc'] + far
    cam.data.ortho_scale = step * max(LCOLS, LROWS)
    sc.render.resolution_x, sc.render.resolution_y = SIDE * LCOLS, SIDE * LROWS
    # what casts the old shadow without being seen: copies that share the mesh of the hood and the cloak
    for n in CASTERS:
        src = bpy.data.objects[n]
        c = src.copy()
        c.name = 'Sombra_' + n
        sc.collection.objects.link(c)
        c.visible_camera = False
        c.hide_render = False
    for o in drawable():
        o.is_holdout = False
        o.visible_shadow = True
        o.hide_render = False                # the pose hides again what does not go with it
    body = [o.name for o in drawable() if not in_stack(o.name) and not o.name.startswith('Sombra_')]
    keep['body'] = body
    _collection('Carril_Base', body)
    _collection('Carril_Calvo', [n for n in body if n not in HAIR])
    _collection('Carril_Sombra', ['Sombra_' + n for n in CASTERS])
    for k, at in enumerate(keep['at']):
        _instancer('Carril_%d_Cuerpo' % k, bpy.data.collections['Carril_Base'], at)
        _instancer('Carril_%d_Sombra' % k, bpy.data.collections['Carril_Sombra'], at)
    return keep


def stack_off(keep):
    sc = bpy.context.scene
    cam = sc.camera
    cam.location, cam.data.ortho_scale = keep['loc'], keep['scale']
    sc.render.resolution_x, sc.render.resolution_y = keep['res']
    if 'media' in keep:
        sc.render.image_settings.media_type = keep['media']
    sc.render.image_settings.file_format = keep['fmt']
    sc.render.image_settings.color_depth = keep['depth']
    bpy.context.view_layer.use_pass_position = keep['pos']
    for n, (h, s, r) in keep['flags'].items():
        o = bpy.data.objects.get(n)
        if o:
            o.is_holdout, o.visible_shadow, o.hide_render = h, s, r
    for o in [o for o in bpy.data.objects if o.name.startswith('Carril_') or o.name.startswith('Sombra_')]:
        bpy.data.objects.remove(o)
    for c in [c for c in bpy.data.collections if c.name.startswith('Carril_')]:
        bpy.data.collections.remove(c)
    clear_smear()
    for id_ in TRAIL:
        kill_trail(id_)


def pose_all(frames, i, d):
    """The frame's pose with the trail of every weapon in hand and of the shield's bash."""
    clear_smear()
    for id_ in TRAIL:
        kill_trail(id_)
    st = frames[i]
    if (st.get('smear') or st.get('smearE')) and i > 0:
        hands = [id_ for id_ in TRAIL if (st.get('axe') if id_ == 'pala' else st.get('sword', 'hand')) == 'hand']
        apply(dict(frames[i - 1], roll=st.get('roll', 0.0)), d)
        bpy.context.view_layer.update()
        A = {id_: bpy.data.objects['W_' + id_].matrix_world.copy() for id_ in hands}
        Ma, Sa = weapon_world(st), shield_world()
        apply(st, d)
        bpy.context.view_layer.update()
        if st.get('smear'):
            build_smear(Ma, weapon_world(st), name='SmearX' if st.get('wpn') == 'axe' else 'Smear')
            for id_ in hands:
                SMEAR_SHAPE[id_ + '_Estela'] = TRAIL[id_]
                build_smear(A[id_], bpy.data.objects['W_' + id_].matrix_world.copy(), name=id_ + '_Estela')
        if st.get('smearE'):
            build_lune(Sa, shield_world(), name='SmearE')
    else:
        apply(st, d)
    for n in CASTERS:
        s = bpy.data.objects.get('Sombra_' + n)
        if s:
            s.matrix_basis = bpy.data.objects[n].matrix_basis.copy()
    bpy.context.view_layer.update()


def seen(L):
    return any(n in bpy.data.objects and not bpy.data.objects[n].hide_render for n in STACK[L])


_LUT = {}


def _index(rgb8):
    """Palette index of every sub-pixel (HxW packed colours), remembering the colours already looked up."""
    u, inv = np.unique(rgb8, return_inverse=True)
    out = np.empty(len(u), np.int16)
    for k, c in enumerate(u.tolist()):
        if c not in _LUT:
            v = np.array([c >> 16, (c >> 8) & 255, c & 255])
            _LUT[c] = int(((PAL - v) ** 2).sum(-1).argmin())
        out[k] = _LUT[c]
    return out[inv].reshape(rgb8.shape)


def render_nine(part, keep, tag):
    """part: up to 9 layer ids (None = nothing on). Returns [(idx SIDExSIDE int16, -1 empty; pos SIDExSIDEx3)]."""
    import OpenImageIO as oiio
    for k in range(LCOLS * LROWS):
        on = k < len(part)
        L = part[k] if on else None
        b = bpy.data.objects['Carril_%d_Cuerpo' % k]
        b.hide_render = not on
        b.instance_collection = bpy.data.collections['Carril_Calvo' if L == BALD or L in ON_HEAD else 'Carril_Base']
        bpy.data.objects['Carril_%d_Sombra' % k].hide_render = not (L and L != BALD and L not in COAT_OBJECTS)
        e = bpy.data.objects.get('Carril_%d_Cosa' % k)
        if L and L != BALD:
            objs = [x for x in STACK[L] if x in bpy.data.objects]
            for x in objs:
                bpy.data.objects[x].visible_shadow = L in COAT_OBJECTS
            _instancer('Carril_%d_Cosa' % k, _collection('Carril_C%d' % k, objs), keep['at'][k]).hide_render = False
        elif e:
            e.hide_render = True
    sc = bpy.context.scene
    path = os.path.join(STACK_DIR, "_%s.exr" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    inp = oiio.ImageInput.open(path)
    got = {}
    k = 0
    while inp.seek_subimage(k, 0):
        spec = inp.spec()
        a = np.asarray(inp.read_image(k, 0, 0, spec.nchannels, 'float')).reshape(spec.height, spec.width, spec.nchannels)
        for j, m in enumerate(spec.channelnames):
            got[tuple(m.split('.')[-2:])] = a[..., j]
        k += 1
    inp.close()
    A = got[('Combined', 'A')] >= 0.5
    out = []
    for k in range(len(part)):
        r, c = divmod(k, LCOLS)
        s = (slice(r * SIDE, (r + 1) * SIDE), slice(c * SIDE, (c + 1) * SIDE))
        al = A[s]
        idx = np.full((SIDE, SIDE), -1, np.int16)
        pos = np.zeros((SIDE, SIDE, 3), np.float32)
        ys, xs = np.nonzero(al)
        if len(xs):
            q = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
            m = al[q]
            col = [_srgb8(got[('Combined', ch)][s][q]).astype(np.int32) for ch in 'RGB']
            v = _index((col[0] << 16) | (col[1] << 8) | col[2])
            v[~m] = -1
            idx[q] = v
            P = np.stack([got[('Position', ch)][s][q] for ch in 'XYZ'], -1) - np.array(keep['at'][k], np.float32)
            P[~m] = 0
            pos[q] = P
        out.append((idx, pos))
    return out


# ---- cells -----------------------------------------------------------------------------------------------

def _cells(n):
    """Cell number of every sub-pixel of a SIDE picture."""
    y, x = np.mgrid[0:SIDE, 0:SIDE]
    return ((y // n) * CELL + x // n).astype(np.int64)


_CELL_OF = _cells(4)


def pack_cells(idx, dep, bidx=None, btop=None):
    """idx, dep: the sub-pixels of a layer (-1 empty). Returns (data CELLxCELLx4, depth CELLxCELL uint16 without bias)."""
    data = np.zeros((CELL * CELL, 4), np.uint8)
    dq = np.full(CELL * CELL, 65535, np.uint16)
    m = idx >= 0
    if m.any():
        c, v, z = _CELL_OF[m], idx[m].astype(np.int64), dep[m].astype(np.float64)
        n = len(PAL)
        cnt = np.bincount(c * n + v, minlength=CELL * CELL * n).reshape(-1, n)
        cover = cnt.sum(1)
        top = cnt.argmax(1)
        best = cnt.max(1)
        on = cover > 0
        data[on, 0] = top[on] + 1
        data[on, 1] = cover[on]
        data[on, 2] = best[on]
        mine = v == top[c]
        mean = np.bincount(c[mine], weights=z[mine], minlength=CELL * CELL) / np.maximum(best, 1)
        dq[on] = quant_depth(mean[on]).astype(np.uint16)
        if bidx is not None:
            hide = bidx[m] == btop[c]
            data[:, 3] = np.bincount(c[hide], minlength=CELL * CELL).astype(np.uint8)
            data[~on, 3] = 0
    return data.reshape(CELL, CELL, 4), dq.reshape(CELL, CELL)


def zone_cells(mask, pos, bones):
    """Body zones of the sub-pixels in mask, four samples per cell (same picture as hero_render.zones_np, much cheaper)."""
    s = (slice(1, None, 2), slice(1, None, 2))
    p = np.zeros((SIDE // 2, SIDE // 2, 4), np.float32)
    p[..., :3] = pos[s] * 0.2 + 0.5
    p[..., 3] = mask[s]
    ys, xs = np.nonzero(p[..., 3])
    out = np.zeros((CELL, CELL, 4), np.uint8)
    if not len(xs):
        return out
    y0, y1, x0, x1 = ys.min() // 2, ys.max() // 2 + 1, xs.min() // 2, xs.max() // 2 + 1
    out[y0:y1, x0:x1] = zones_np(p[y0 * 2:y1 * 2, x0 * 2:x1 * 2], bones, f=2)
    return out


def stack_frame(frames, i, d, layers, keep):
    """{layer: (data, depth)} and {layer: zones} of a frame, 'base' included."""
    pose_all(frames, i, d)
    bones = bones_world()
    fwd = cam_forward()
    todo = [None, BALD] + [L for L in layers if seen(L)]
    got, n = [], LCOLS * LROWS
    for p in range(0, len(todo), n):
        got += render_nine(todo[p:p + n], keep, 'capas')
    bidx, bpos = got[0]
    bdep = (bpos * fwd).sum(-1)
    data, dq = pack_cells(bidx, bdep)
    btop = data[..., 0].reshape(-1).astype(np.int64) - 1
    out, zones = {'base': (data, None)}, {'base': zone_cells(bidx >= 0, bpos, bones)}
    hidx, hpos = got[1]
    hdep = (hpos * fwd).sum(-1)
    skin = (hidx >= 0) & (np.abs(hdep - bdep) < SAME)          # the bald body where no hair covers it
    for L, (idx, pos) in zip(todo[2:], got[2:]):
        dep = (pos * fwd).sum(-1)
        if L in ON_HEAD:
            body = (hidx >= 0) & (idx >= 0) & (np.abs(dep - hdep) < SAME)
        else:
            body = (bidx >= 0) & (idx >= 0) & (np.abs(dep - bdep) < SAME)
        mine = np.where(body, -1, idx)
        out[L] = pack_cells(mine, dep, bidx, btop)
        if L in COAT_OBJECTS:
            zones[L] = zone_cells(mine >= 0, pos, bones)
            # where the coat only changes the tone of the body; one or two sub-pixels in a cell are noise of the shadow
            dark = body & skin & (idx != bidx)
            few = np.bincount(_CELL_OF[dark], minlength=CELL * CELL) < 3
            out[L + '_sombra'] = pack_cells(np.where(dark & ~few[_CELL_OF], idx, -1), dep, bidx, btop)
    return out, zones


# ---- the run ---------------------------------------------------------------------------------------------

def stack_log(lines, last=''):
    with open(os.path.join(STACK_DIR, "_progreso.txt"), 'w') as fh:
        fh.write("\n".join(lines[-60:]) + "\n" + last)


def start_stack(names=None, only=None, redo=False, views=8):
    """Renders every clip that has no .npz yet, one frame per tick. only: just these layers, added to the .npz there is."""
    os.makedirs(STACK_DIR, exist_ok=True)
    clips = add_rolls(CLIPS)
    names = names or list(clips.keys())
    names = [n for n in names if redo or not os.path.exists(os.path.join(STACK_DIR, n + ".npz"))]
    jobs = [(n, d, i) for n in names for d in range(views) for i in range(len(clips[n]))]
    st = {'k': 0, 'jobs': jobs, 't0': time.time(), 'err': None, 'cells': {}, 'zones': {}, 'keep': None, 'lines': [], 'stop': False}
    bpy.app.driver_namespace['STACK'] = st

    def tick():
        try:
            if st['keep'] is None:
                st['keep'] = stack_on()
            if st['k'] >= len(jobs) or st['stop']:
                stack_off(st['keep'])
                stack_log(st['lines'], "%d/%d cuadros, %.0f s\n%s\n" % (st['k'], len(jobs), time.time() - st['t0'],
                                                                        'STOP' if st['stop'] else 'DONE'))
                return None
            n, d, i = jobs[st['k']]
            nf = len(clips[n])
            want = [L for L in layers_for(n) if not only or L in only]
            got, zones = stack_frame(clips[n], i, d, want, st['keep'])
            for L, (data, dq) in got.items():
                if L not in st['cells']:
                    st['cells'][L] = (np.zeros((views, nf, CELL, CELL, 4), np.uint8), np.full((views, nf, CELL, CELL), 65535, np.uint16))
                st['cells'][L][0][d, i] = data
                if dq is not None:
                    st['cells'][L][1][d, i] = dq
            for L, z in zones.items():
                st['zones'].setdefault(L, np.zeros((views, nf, CELL, CELL, 4), np.uint8))[d, i] = z
            st['k'] += 1
            if d == views - 1 and i == nf - 1:
                path = os.path.join(STACK_DIR, n + ".npz")
                z = {}
                if only and os.path.exists(path):
                    with np.load(path) as old:
                        z = {k: old[k] for k in old.files}
                for L, (a, b) in st['cells'].items():
                    if a[..., 1].any():
                        z[L + ':capa'], z[L + ':prof'] = a, b
                for L, a in st['zones'].items():
                    z[L + ':zona'] = a
                np.savez_compressed(path + ".tmp.npz", **z)
                os.replace(path + ".tmp.npz", path)
                st['cells'], st['zones'] = {}, {}
                st['lines'].append("%s: %d capas, %.0f s" % (n, sum(k.endswith(':capa') for k in z), time.time() - st['t0']))
            if st['k'] % 10 == 0 or not st['cells']:
                stack_log(st['lines'], "%d/%d cuadros, %.0f s\n" % (st['k'], len(jobs), time.time() - st['t0']))
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            try:
                stack_off(st['keep'])
            except Exception:
                pass
            stack_log(st['lines'], "ERROR\n" + st['err'])
            return None

    stack_log([], "0/%d cuadros\n" % len(jobs))
    bpy.app.timers.register(tick, first_interval=0.1)
    return len(jobs)


# ---- for Unity -------------------------------------------------------------------------------------------

def biased(dq, L):
    b = int(round(STACK_BIAS.get(L, 0.0) / DEPTH_SPAN * 65534.0))
    q = dq.astype(np.int64)
    return np.where(q == 65535, 65535, np.clip(q - b, 0, 65534))


def load_clip(n):
    with np.load(os.path.join(STACK_DIR, n + ".npz")) as z:
        return {k: z[k] for k in z.files}


def picture(z, d, i, items):
    """One frame of a loaded clip as the game stacks it (colour index), wearing these items."""
    ids = [L for L in STACK_ITEM if L == 'base' or (set(STACK_ITEM[L].split('|')) & set(items) and L + ':capa' in z)]
    ids = ['base'] + [L for L in ids if L != 'base']
    col, own = compose_packed([(L, z[L + ':capa'][d, i], None if L == 'base' else biased(z[L + ':prof'][d, i], L)) for L in ids])
    return col, own, ids


def write_stack_clip(n, views=8):
    """The files of a clip in HeroCapas, all its layers with one common crop. Returns its entry for _meta.json."""
    z = load_clip(n)
    ids = [L for L in ['base'] + [k for k in STACK_ITEM if k != 'base'] if L + ':capa' in z]
    any_ = np.zeros((CELL, CELL), bool)
    for L in ids:
        any_ |= (z[L + ':capa'][..., 1] > 0).any((0, 1))
    ys, xs = np.nonzero(any_)
    x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), min(CELL, xs.max() + 3), min(CELL, ys.max() + 3)
    w, h, nf = int(x1 - x0), int(y1 - y0), z['base:capa'].shape[1]

    def sheet(a):
        b = a[:, :, y0:y1, x0:x1]                                  # views, frames, h, w, 4
        return b.transpose(0, 2, 1, 3, 4).reshape(views * h, nf * w, 4)
    for L in ids:
        _bytes_save(sheet(z[L + ':capa']), os.path.join(UNITY_LAYERS, L, n + ".bytes"))
        if L != 'base':
            q = biased(z[L + ':prof'], L)
            p = np.zeros(q.shape + (4,), np.uint8)
            p[..., 0], p[..., 1], p[..., 3] = q >> 8, q & 255, 255
            _bytes_save(sheet(p), os.path.join(UNITY_LAYERS, L, n + "_prof.bytes"))
        if L + ':zona' in z:
            a = z[L + ':zona'].copy()
            a[z[L + ':capa'][..., 1] == 0] = 0
            _bytes_save(sheet(a), os.path.join(UNITY_LAYERS, L, n + "_zonas.bytes"))
    e = {'name': n, 'frames': nf, 'w': w, 'h': h, 'feetX': int(FEET[0] - x0), 'feetY': int(FEET[1] - (CELL - y1)), 'layers': ids}
    e.update(hit_frames(n))
    return e


def start_write(names=None):
    """Writes every clip of layers/capas to Assets/Resources/HeroCapas and the new _meta.json, one clip per tick."""
    names = names or [n for n in CLIPS if os.path.exists(os.path.join(STACK_DIR, n + ".npz"))]
    st = {'k': 0, 'meta': [], 't0': time.time()}

    def tick():
        try:
            if st['k'] < len(names):
                st['meta'].append(write_stack_clip(names[st['k']]))
                st['k'] += 1
                stack_log([], "escritura %d/%d\n" % (st['k'], len(names)))
                return 0.01
            path = os.path.join(UNITY_LAYERS, "_meta.json")
            clips = st['meta']
            if len(names) < len(CLIPS):
                with open(path) as fh:
                    mine = set(names)
                    clips = [c for c in json.load(fh)['clips'] if c['name'] not in mine] + clips
            used = [L for L in STACK_ITEM if any(L in c['layers'] for c in clips)]
            used = ['base'] + [L for L in used if L != 'base']
            with open(path, 'w') as fh:
                json.dump({'views': 8, 'zones': ZONE_IDS, 'depthMin': DEPTH_MIN, 'depthSpan': DEPTH_SPAN,
                           'layers': [{'id': L, 'item': STACK_ITEM[L], 'zones': L == 'base' or L in COAT_OBJECTS} for L in used],
                           'clips': clips}, fh, indent=1)
            stack_log([], "escritura DONE, %d clips en %.0f s\n" % (len(names), time.time() - st['t0']))
            return None
        except Exception:
            import traceback
            stack_log([], "escritura ERROR\n" + traceback.format_exc())
            return None

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(names)
