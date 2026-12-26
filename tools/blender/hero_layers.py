# Barro y Bruma - the Blender hero split into layers (body, weapons, armour) that Unity stacks at run time.
# Needs hero_pose.py, hero_render.py and hero_clips.py loaded first in the same namespace. Run inside Blender.
#
# Each layer is rendered alone (the other layers hidden) with its colour and its position pass. The position
# pass gives a depth per pixel, so the layers can be stacked in any combination and still cover each other
# right in every view and frame (the sword passes in front of or behind the body on its own). The outline is
# drawn once, around the stacked picture, never per layer.
import bpy, os, json, time
import numpy as np

LAYER_DIR = os.path.join(SRC, "layers")

# Objects of each layer. 'base' is always worn: body, clothes under the armour, hood, cloak, scarf, belt.
# A smear (swing trail) belongs to the weapon in hand.
LAYERS = {
    'espada': ['Blade', 'Grip', 'Guard', 'Pommel', 'Smear'],
    'vaina': ['Scabbard', 'Chape', 'Blade_S', 'Grip_S', 'Guard_S', 'Pommel_S'],
    # war axe (hero_axe_build.py): in his hands with its own trail, and hung on his back with the chest strap
    'hacha': ['AxeHaft', 'AxeHead', 'AxeEdge', 'AxeWrap', 'AxeCap', 'SmearX'],
    'hacha_espalda': ['AxeHaft_B', 'AxeHead_B', 'AxeEdge_B', 'AxeWrap_B', 'AxeCap_B', 'X_Correa'],
    # wooden shield (hero_shield_build.py): in the left fist with the trail of a bash, and hung on his back
    'escudo': ['ShieldBoard', 'ShieldRim', 'ShieldBoss', 'SmearE'],
    'escudo_espalda': ['ShieldBoard_B', 'ShieldRim_B', 'ShieldBoss_B'],
    # the weapons of the backgrounds (hero_weapons_build.py), in hand and put away. They are rendered several at a
    # time by hero_lanes.py, which keeps them in layers/armas instead of layers/render.
    'cuchillo': ['cuchillo_Hoja', 'cuchillo_Filo', 'cuchillo_Virola', 'cuchillo_Mango', 'cuchillo_Estela'],
    'cuchillo_cinto': ['cuchillo_Hoja_C', 'cuchillo_Filo_C', 'cuchillo_Virola_C', 'cuchillo_Mango_C'],
    'hoz': ['hoz_Hoja', 'hoz_Filo', 'hoz_Virola', 'hoz_Mango', 'hoz_Estela'],
    'hoz_cinto': ['hoz_Hoja_C', 'hoz_Filo_C', 'hoz_Virola_C', 'hoz_Mango_C'],
    'cayado': ['cayado_Vara', 'cayado_Cuero', 'cayado_Trapo', 'cayado_Estela'],
    'cayado_espalda': ['cayado_Vara_E', 'cayado_Cuero_E', 'cayado_Trapo_E',
                       'cayado_Vara_C', 'cayado_Cuero_C', 'cayado_Trapo_C'],
    'garrote': ['garrote_Palo', 'garrote_Hierro', 'garrote_Cuero', 'garrote_Estela'],
    'garrote_cinto': ['garrote_Palo_C', 'garrote_Hierro_C', 'garrote_Cuero_C'],
    'hachuela': ['hachuela_Cabeza', 'hachuela_Filo', 'hachuela_Asta', 'hachuela_Cuero', 'hachuela_Estela'],
    'hachuela_cinto': ['hachuela_Cabeza_C', 'hachuela_Filo_C', 'hachuela_Asta_C', 'hachuela_Cuero_C'],
    'pala': ['pala_Hoja', 'pala_Filo', 'pala_Cubo', 'pala_Asta', 'pala_Cuero', 'pala_Estela'],
    'pala_espalda': ['pala_Hoja_E', 'pala_Filo_E', 'pala_Cubo_E', 'pala_Asta_E', 'pala_Cuero_E', 'pala_Correa'],
    # armour (hero_armor_build.py): the layer id is the ArmorDef id
    'capucha_cuero': ['A_CapuchaCuero'],
    'cofia_malla': ['A_CofiaMalla'],
    'jubon_cuero': ['A_JubonCuero'],
    'cota_malla': ['A_CotaMalla'],
    'mangas_cuero': ['A_MangasCuero'],
    'mangas_malla': ['A_MangasMalla'],
    'polainas_cuero': ['A_PolainasCuero'],
    'grebas_malla': ['A_GrebasMalla'],
}
# Pulled towards the camera when stacking (metres). Two pieces of armour can sit almost at the same depth
# (the short sleeves of the hauberk and the sleeves of the arms slot, both a centimetre over the tunic): the
# nearest would change pixel by pixel. The bias gives a fixed order: head (its shoulder cape) over arms over
# torso over legs. Baked into the exported depth, so Unity needs nothing.
BIAS = {'base': 0.0, 'espada': 0.0, 'vaina': 0.0,
        'capucha_cuero': 0.03, 'cofia_malla': 0.03, 'mangas_cuero': 0.02, 'mangas_malla': 0.02}


# layers rendered by hero_lanes.py: start_render leaves them alone and start_export takes them from layers/armas
LANE_LAYERS = ['cuchillo', 'cuchillo_cinto', 'hoz', 'hoz_cinto', 'cayado', 'cayado_espalda', 'garrote', 'garrote_cinto',
               'hachuela', 'hachuela_cinto', 'pala', 'pala_espalda']


def drawable():
    return [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT')]


def layer_of(name):
    for k, objs in LAYERS.items():
        if name in objs:
            return k
    return 'base'


def cam_forward():
    M = bpy.context.scene.camera.matrix_world
    f = -M.col[2].xyz
    return np.array(f.normalized(), np.float32)


def _render_layer(layer, path_color, path_pos):
    """Renders one layer of the posed hero. The pose's own hiding is kept. The base is always worn, so while
    another layer renders the base stays in the scene as a holdout: it casts its shadow and cuts away, sub-pixel
    exact, every part of the layer it hides (a hand around the grip, the cloak in front of the mail). The
    optional layers never cast shadows (a piece that is not worn cannot darken the others)."""
    keep = {}
    for o in drawable():
        keep[o.name] = (o.hide_render, o.is_holdout, o.visible_shadow)
        mine = layer_of(o.name)
        if mine != 'base':
            o.visible_shadow = False
        if mine != layer:
            if mine == 'base':
                o.is_holdout = True        # cuts out what the body hides, sub-pixel exact, and still casts shadow
            else:
                o.hide_render = True
    try:
        if not any(not o.hide_render and not o.is_holdout for o in drawable()):
            return False               # nothing of this layer in this frame (sword sheathed, ...)
        sc = bpy.context.scene
        vl = bpy.context.view_layer
        sc.render.filepath = path_color
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGBA'
        sc.render.image_settings.color_depth = '8'
        bpy.ops.render.render(write_still=True)
        vt = sc.view_settings.view_transform
        vl.material_override = pos_material()
        sc.view_settings.view_transform = 'Raw'
        sc.render.image_settings.color_depth = '16'
        sc.render.filepath = path_pos
        bpy.ops.render.render(write_still=True)
        vl.material_override = None
        sc.view_settings.view_transform = vt
        sc.render.image_settings.color_depth = '8'
        return True
    finally:
        for n, (h, c, s) in keep.items():
            o = bpy.data.objects.get(n)
            if o:
                o.hide_render, o.is_holdout, o.visible_shadow = h, c, s


def layer_names(lanes=False):
    """The base and every optional layer; those of hero_lanes.py only with lanes=True."""
    return ['base'] + [L for L in LAYERS if lanes or L not in LANE_LAYERS]


def render_layers_frame(frames, i, d, tag, out_dir, full_ref=False, only=None, skip_done=False):
    """Poses frame i in view d and renders every layer (or only those listed; with skip_done, a layer whose
    position pass is already on disk is not rendered again). For tests, also the whole hero as one picture."""
    todo = [L for L in (only or layer_names())
            if not (skip_done and os.path.exists(os.path.join(out_dir, "pos_%s__%s.png" % (tag, L))))]
    if not todo and not full_ref:
        return []
    pose_frame(frames, i, d)
    got = []
    for L in todo:
        if _render_layer(L, os.path.join(out_dir, "%s__%s.png" % (tag, L)), os.path.join(out_dir, "pos_%s__%s.png" % (tag, L))):
            got.append(L)
    if full_ref:      # the whole hero at once, with the same shadow rule, to measure what stacking loses
        keep = {o.name: o.visible_shadow for o in drawable()}
        for o in drawable():
            if layer_of(o.name) != 'base':
                o.visible_shadow = False
        render_frame(os.path.join(out_dir, "%s__full.png" % tag))
        for n, v in keep.items():
            bpy.data.objects[n].visible_shadow = v
    bones = os.path.join(out_dir, "bones_%s.json" % tag)
    if not (skip_done and os.path.exists(bones)):
        with open(bones, 'w') as fh:
            json.dump(bones_world(), fh)
    clear_smear()
    return got


# ---- what a layer keeps per pixel ---------------------------------------------------------------

def layer_cells(a, pos, fwd, f=4, dstat='topmean'):
    """What a layer keeps per final pixel so Unity can redo the vote of the whole picture:
    top = most common palette colour of the block (-1 if none), cover = covered sub-pixels (0..f*f),
    count = sub-pixels of the top colour, depth = nearest covered point (metres along the camera)."""
    H, W = a.shape[0] // f, a.shape[1] // f
    rgb = np.round(np.clip(a[..., :3], 0, 1) * 255).astype(np.int32)
    alpha = a[..., 3] >= 0.5
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    u, inv = np.unique(key, return_inverse=True)
    uc = np.stack([u >> 16, (u >> 8) & 255, u & 255], -1)
    near = ((uc[:, None, :] - PAL[None]) ** 2).sum(-1).argmin(-1)
    idx = near[inv.reshape(key.shape)]
    idx[~alpha] = -1
    blk = idx[:H * f, :W * f].reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)
    counts = (blk[..., None] == np.arange(len(PAL))).sum(2)
    cover = (blk >= 0).sum(2)
    top = np.where(cover > 0, counts.argmax(-1), -1)
    count = counts.max(-1)
    P = (pos[..., :3] - 0.5) / 0.2
    dep = (P * fwd[None, None]).sum(-1)
    cov = (pos[..., 3] > 0.5) & alpha
    dep = np.where(cov, dep, np.nan)
    db = dep[:H * f, :W * f].reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)
    with np.errstate(all='ignore'):
        if dstat == 'min':
            dv = np.nanmin(db, -1)
        elif dstat == 'mean':
            dv = np.nanmean(db, -1)
        elif dstat == 'median':
            dv = np.nanmedian(db, -1)
        else:   # mean depth of the sub-pixels that show the top colour: the depth of what this layer would show
            dv = np.nanmean(np.where(blk == top[..., None], db, np.nan), -1)
    depth = np.where(cover > 0, np.nan_to_num(dv, nan=np.inf), np.inf)
    return top, cover, count, depth


def palette_index_hi(a):
    """Palette index of every rendered (sub-)pixel, -1 where empty."""
    rgb = np.round(np.clip(a[..., :3], 0, 1) * 255).astype(np.int32)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    u, inv = np.unique(key, return_inverse=True)
    uc = np.stack([u >> 16, (u >> 8) & 255, u & 255], -1)
    near = ((uc[:, None, :] - PAL[None]) ** 2).sum(-1).argmin(-1)
    idx = near[inv.reshape(key.shape)]
    idx[a[..., 3] < 0.5] = -1
    return idx


def base_hidden(a_layer, base_idx, base_top, f=4):
    """Sub-pixels of the base's top colour that this layer covers (the base is always worn, so this is fixed)."""
    H, W = base_top.shape
    cov = a_layer[..., 3] >= 0.5
    m = cov[:H * f, :W * f] & (base_idx[:H * f, :W * f] >= 0)
    bb = base_idx[:H * f, :W * f].reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)
    mm = m.reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)
    return ((bb == base_top[..., None]) & mm).sum(-1)


def clean_isolated(col):
    """A pixel whose 4 neighbours hold 3 or more of one other colour takes it (as in hero_render.pixelize)."""
    pad = np.pad(col, 1, constant_values=-1)
    nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]], -1)
    res = col.copy()
    for c in range(len(PAL)):
        m = ((nb == c).sum(-1) >= 3) & (col >= 0) & (col != c)
        res[m] = c
    return res


def outline(col):
    body = col >= 0
    H, W = col.shape
    pad = np.pad(body, 1)
    ring = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~body
    img = np.zeros((H, W, 4), np.uint8)
    img[body, :3] = PAL[col[body]]
    img[body, 3] = 255
    img[ring, :3] = PAL[0]
    img[ring, 3] = 255
    return img


def stack_vote(cells, f=4, bias=None, hidden=None):
    """cells: list of (name, top, cover, count, depth). Redoes the vote of a block of the whole picture:
    layers go front to back; each one only sees what the layers in front left uncovered. The pixel is solid
    when half the block is covered, and takes the colour with the most visible sub-pixels.
    Returns (rgba with outline, owner index or -1)."""
    bias = bias or BIAS
    n = f * f
    H, W = cells[0][1].shape
    L = len(cells)
    # The base goes last: what it hides is already cut out of the other layers. The others sort by depth.
    D = np.stack([np.where(c[2] > 0, (1e3 if c[0] == 'base' else c[4] - bias.get(c[0], 0.0)), np.inf) for c in cells])
    order = np.argsort(D, axis=0)
    left = np.ones((H, W), np.float32)           # share of the block still uncovered
    covered = np.zeros((H, W), np.float32)
    best = np.zeros((H, W), np.float32)
    col = np.full((H, W), -1, np.int32)
    owner = np.full((H, W), -1, np.int32)
    for r in range(L):
        k = order[r]
        top = np.choose(k, [c[1] for c in cells])
        cov = np.choose(k, [c[2] for c in cells]) / float(n)
        cnt = np.choose(k, [c[3] for c in cells]) / float(n)
        if hidden is not None:     # the base: its top colour minus what the worn layers cut away (exact)
            is_base = np.choose(k, [np.full((H, W), c[0] == 'base') for c in cells])
            cut = sum(hidden.values()) / float(n) if hidden else 0.0
            score = np.where(is_base, np.maximum(cnt - cut, 0.0), cnt * left)
        else:
            score = cnt * left
        m = (top >= 0) & (score > best)
        best[m] = score[m]
        col[m] = top[m]
        owner[m] = k[m]
        covered += cov * left
        left *= (1.0 - cov)
    col[covered * 2 < 1.0 - 1e-6] = -1
    owner[col < 0] = -1
    col = clean_isolated(col)
    return outline(col), owner


# ---- fidelity test: stacked layers against the whole hero rendered at once ---------------------------

TEST_DIR = os.path.join(LAYER_DIR, "_test")


def test_jobs(clips, names, dirs=range(8)):
    jobs = []
    for n in names:
        for d in dirs:
            for i in range(len(clips[n])):
                jobs.append((n, d, i))
    return jobs


def start_test(clips, names, dirs=range(8)):
    """Renders layers + whole picture for every frame, in the background. Writes _test/_done.txt at the end."""
    os.makedirs(TEST_DIR, exist_ok=True)
    done = os.path.join(TEST_DIR, "_done.txt")
    if os.path.exists(done):
        os.remove(done)
    st = {'jobs': test_jobs(clips, names, dirs), 'k': 0, 't0': time.time(), 'err': None, 'clips': clips}
    bpy.app.driver_namespace['LAYER_TEST'] = st

    def tick():
        try:
            if st['k'] >= len(st['jobs']):
                with open(done, 'w') as fh:
                    fh.write("%d frames in %.0f s\n" % (len(st['jobs']), time.time() - st['t0']))
                return None
            n, d, i = st['jobs'][st['k']]
            render_layers_frame(st['clips'][n], i, d, "%s_d%d_f%d" % (n, d, i + 1), TEST_DIR, full_ref=True)
            st['k'] += 1
            return 0.01
        except Exception as e:
            import traceback
            st['err'] = traceback.format_exc()
            with open(done, 'w') as fh:
                fh.write("ERROR\n" + st['err'])
            return None

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(st['jobs'])


def compare_vote(tag, dstat='topmean', use_hidden=True):
    fwd = cam_forward()
    ref, _ = pixelize(px_load(os.path.join(TEST_DIR, tag + "__full.png")))
    cells = []
    hidden = {}
    base_a = px_load(os.path.join(TEST_DIR, "%s__base.png" % tag))
    base_idx = palette_index_hi(base_a)
    for L in layer_names():
        p = os.path.join(TEST_DIR, "%s__%s.png" % (tag, L))
        if not os.path.exists(p):
            continue
        top, cov, cnt, dep = layer_cells(px_load(p), px_load(os.path.join(TEST_DIR, "pos_%s__%s.png" % (tag, L))), fwd,
                                         dstat=dstat)
        cells.append((L, top, cov, cnt, dep))
    btop = cells[0][1]
    for L in layer_names()[1:]:
        p = os.path.join(TEST_DIR, "%s__%s.png" % (tag, L))
        if os.path.exists(p):
            hidden[L] = base_hidden(px_load(p), base_idx, btop)
    img, owner = stack_vote(cells, hidden=hidden if use_hidden else None)
    return ref, img, owner


def diff_count(ref, img):
    a = ref[..., 3] > 0
    b = img[..., 3] > 0
    shape = int((a != b).sum())
    both = a & b
    color = int((np.abs(ref[..., :3].astype(int) - img[..., :3].astype(int)).sum(-1)[both] > 0).sum())
    return shape, color, int(a.sum())


def start_report(jobs):
    """Compares every test frame in the background (a few per tick) and writes _test/_report.json and
    _test/_peores.png (the worst frames: whole render | stacked | differences in magenta)."""
    out = os.path.join(TEST_DIR, "_report.json")
    if os.path.exists(out):
        os.remove(out)
    st = {'k': 0, 'clips': {}, 'frames': [], 'err': None}
    bpy.app.driver_namespace['LAYER_REPORT'] = st

    def tick():
        try:
            for _ in range(4):
                if st['k'] >= len(jobs):
                    finish()
                    return None
                n, d, i = jobs[st['k']]
                tag = "%s_d%d_f%d" % (n, d, i + 1)
                ref, img, own = compare_vote(tag)
                sh, co, tot = diff_count(ref, img)
                c = st['clips'].setdefault(n, [0, 0, 0])
                c[0] += sh; c[1] += co; c[2] += tot
                st['frames'].append((sh + co, tag))
                st['k'] += 1
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            with open(out, 'w') as fh:
                fh.write(st['err'])
            return None

    def finish():
        rep = {'clips': {n: {'shape': c[0], 'colour': c[1], 'pixels': c[2],
                             'percent': round(100.0 * (c[0] + c[1]) / max(1, c[2]), 3)} for n, c in st['clips'].items()},
               'worst': sorted(st['frames'], reverse=True)[:8]}
        tot = [sum(c[i] for c in st['clips'].values()) for i in range(3)]
        rep['total'] = {'shape': tot[0], 'colour': tot[1], 'pixels': tot[2],
                        'percent': round(100.0 * (tot[0] + tot[1]) / max(1, tot[2]), 3)}
        with open(out, 'w') as fh:
            json.dump(rep, fh, indent=1)
        rows = []
        for _, tag in rep['worst'][:4]:
            ref, img, own = compare_vote(tag)
            dm = (np.abs(ref[..., :3].astype(int) - img[..., :3].astype(int)).sum(-1) > 0) | \
                 ((ref[..., 3] > 0) != (img[..., 3] > 0))
            mark = np.zeros_like(ref)
            mark[..., 3] = 255
            mark[..., :3] = 40
            mark[(ref[..., 3] > 0) | (img[..., 3] > 0), :3] = 90
            mark[dm] = [255, 0, 255, 255]
            ys, xs = np.nonzero(ref[..., 3] | img[..., 3])
            y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
            rows.append(np.concatenate([ref[y0:y1, x0:x1], img[y0:y1, x0:x1], mark[y0:y1, x0:x1]], 1))
        W = max(r.shape[1] for r in rows)
        rows = [np.pad(r, ((0, 2), (0, W - r.shape[1]), (0, 0))) for r in rows]
        px_save(np.concatenate(rows, 0), os.path.join(TEST_DIR, "_peores.png"))

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(jobs)


# ---- production render -------------------------------------------------------------------------------

RENDER_DIR = os.path.join(LAYER_DIR, "render")


def start_render(clips, names=None, views=8, only=None):
    """Renders every layer of every frame in the background (or only the layers listed). Resumable: a frame
    whose bones file exists is skipped; with `only`, a layer whose files exist is skipped. Writes
    layers/render/_done.txt at the end (or ERROR and the traceback)."""
    os.makedirs(RENDER_DIR, exist_ok=True)
    done = os.path.join(RENDER_DIR, "_done.txt")
    if os.path.exists(done):
        os.remove(done)
    names = names or list(clips.keys())
    jobs = [(n, d, i) for n in names for d in range(views) for i in range(len(clips[n]))]
    st = {'jobs': jobs, 'k': 0, 't0': time.time(), 'err': None, 'clips': clips, 'skipped': 0}
    bpy.app.driver_namespace['LAYER_RENDER'] = st

    def tick():
        try:
            while st['k'] < len(jobs):
                n, d, i = jobs[st['k']]
                tag = "%s_d%d_f%d" % (n, d, i + 1)
                st['k'] += 1
                if only:
                    if all(os.path.exists(os.path.join(RENDER_DIR, "pos_%s__%s.png" % (tag, L))) for L in only):
                        st['skipped'] += 1
                        continue
                    render_layers_frame(st['clips'][n], i, d, tag, RENDER_DIR, only=only, skip_done=True)
                    return 0.01
                if os.path.exists(os.path.join(RENDER_DIR, "bones_%s.json" % tag)):
                    st['skipped'] += 1
                    continue
                render_layers_frame(st['clips'][n], i, d, tag, RENDER_DIR)
                return 0.01
            with open(done, 'w') as fh:
                fh.write("%d frames (%d already there) in %.0f s\n" % (len(jobs), st['skipped'], time.time() - st['t0']))
            return None
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            with open(done, 'w') as fh:
                fh.write("ERROR\n" + st['err'])
            return None

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(jobs)



def start_render_plan(clips, plan, views=8):
    """Renders in steps and exports each step to Unity as soon as it is rendered, so the game can use a step
    while the next one renders. plan: [(clip names, layers or None for all), ...]. Resumable like start_render
    (frames or layers already on disk are skipped). Progress in layers/render/_plan.txt; 'DONE' or 'ERROR' at
    the end."""
    os.makedirs(RENDER_DIR, exist_ok=True)
    log = os.path.join(RENDER_DIR, "_plan.txt")
    st = {'step': 0, 'k': 0, 'phase': 'render', 't0': time.time(), 'ts': time.time(), 'err': None, 'skipped': 0,
          'lines': [], 'plan': plan, 'clips': clips}
    bpy.app.driver_namespace['LAYER_PLAN'] = st

    def jobs(step):
        names, only = plan[step]
        return [(n, d, i) for n in names for d in range(views) for i in range(len(clips[n]))], only

    def write(extra=''):
        js, _ = jobs(st['step']) if st['step'] < len(plan) else ([], None)
        with open(log, 'w') as fh:
            fh.write("\n".join(st['lines']) + "\n")
            if st['step'] < len(plan):
                fh.write("step %d/%d %s: %d/%d frames (%d skipped), %.0f s in this step\n" % (
                    st['step'] + 1, len(plan), st['phase'], st['k'], len(js), st['skipped'], time.time() - st['ts']))
            fh.write(extra)

    def tick():
        try:
            if st['step'] >= len(plan):
                write("DONE in %.0f s\n" % (time.time() - st['t0']))
                return None
            js, only = jobs(st['step'])
            if st['phase'] == 'render':
                while st['k'] < len(js):
                    n, d, i = js[st['k']]
                    tag = "%s_d%d_f%d" % (n, d, i + 1)
                    st['k'] += 1
                    want = only or layer_names()
                    have_bones = os.path.exists(os.path.join(RENDER_DIR, "bones_%s.json" % tag))
                    if have_bones and all(os.path.exists(os.path.join(RENDER_DIR, "pos_%s__%s.png" % (tag, L)))
                                          or not _layer_can_show(L, clips[n][i]) for L in want):
                        st['skipped'] += 1
                        continue
                    render_layers_frame(clips[n], i, d, tag, RENDER_DIR, only=want, skip_done=True)
                    if st['k'] % 25 == 0:
                        write()
                    return 0.01
                st['phase'] = 'export'
                write()
                start_export(clips, names=plan[st['step']][0])
                return 1.0
            # export: start_export writes layers/_ref/_done.txt when it ends
            done = os.path.join(REF_DIR, "_done.txt")
            if not os.path.exists(done):
                return 1.0
            with open(done) as fh:
                res = fh.read().strip()
            if res.startswith('ERROR'):
                raise RuntimeError(res)
            st['lines'].append("step %d/%d: %d frames rendered (%d skipped) and exported in %.0f s (%s)" % (
                st['step'] + 1, len(plan), len(js) - st['skipped'], st['skipped'], time.time() - st['ts'], res))
            st['step'] += 1
            st['k'] = 0
            st['skipped'] = 0
            st['phase'] = 'render'
            st['ts'] = time.time()
            write()
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            write("ERROR\n" + st['err'])
            return None

    write()
    bpy.app.timers.register(tick, first_interval=0.1)
    return [len(jobs(k)[0]) for k in range(len(plan))]


def _layer_can_show(L, state):
    """False when a layer has nothing to show in this pose (an empty render is never written to disk, so it
    must not count as missing): the weapon in hand with it sheathed, a back piece with it in hand, ..."""
    sword = state.get('sword', 'hand')
    if L == 'espada':
        return sword == 'hand'
    if L == 'hacha':
        return state.get('axe') == 'hand'
    if L == 'hacha_espalda':
        return True                       # the chest strap is always there
    if L == 'escudo':
        return state.get('shield', 'back' if sword != 'hand' else 'hand') == 'hand'
    if L == 'escudo_espalda':
        return state.get('shield', 'back' if sword != 'hand' else 'hand') != 'hand'
    return True

# ---- export for Unity --------------------------------------------------------------------------------
#
# Assets/Resources/HeroCapas/
#   _meta.json                  views, zones, layers (id, item), clips (name, frames, w, h, feetX, feetY, layers)
#   <layer>/<clip>.bytes        PNG, one cell per frame (columns) and view (rows), top row first:
#                               R = top colour + 1 (0 = nothing), G = covered sub-pixels, B = sub-pixels of the top
#                               colour, A = sub-pixels of the base's top colour this layer hides (0 for the base)
#   <layer>/<clip>_prof.bytes   PNG, depth of the optional layers: R = high byte, G = low byte (65535 = nothing)
#   base/<clip>_zonas.bytes     PNG, body zones of the base (same format as the old _zonas sheets)
# Every layer of a clip shares the same crop, so the cells line up.

UNITY_LAYERS = os.path.join(ROOT, r"Assets\Resources\HeroCapas")
REF_DIR = os.path.join(LAYER_DIR, "_ref")
ITEM = {L: L.split('_')[0] for L in LANE_LAYERS}        # hoz_cinto and hoz are the item 'hoz'
ITEM.update({'base': '', 'espada': 'arma_ligera', 'vaina': 'arma_ligera',      # the armour layers are their own item
        'hacha': 'arma_pesada', 'hacha_espalda': 'arma_pesada', 'escudo': 'escudo', 'escudo_espalda': 'escudo'})
DEPTH_MIN, DEPTH_SPAN = -4.0, 8.0          # metres along the camera mapped to 0..65534
SUB = 16                                   # sub-pixels per final pixel (4 x 4)


def quant_depth(d):
    q = np.round((d - DEPTH_MIN) / DEPTH_SPAN * 65534.0)
    q = np.clip(q, 0, 65534).astype(np.int64)
    return np.where(np.isfinite(d), q, 65535)


def compose_packed(layers):
    """The exact stacking Unity does, in integers. layers: list of (id, data HxWx4 uint8, depth HxW int or None),
    the base first. Returns (colour index HxW, -1 = empty; owner HxW, index into layers, -1 = empty)."""
    H, W = layers[0][1].shape[:2]
    base = layers[0]
    opt = layers[1:]
    # optional layers sort by depth (nearest first, stable on ties); the base always goes last
    if opt:
        Dq = np.stack([o[2] for o in opt])                             # O,H,W
        order = np.argsort(Dq, axis=0, kind='stable') + 1
    else:
        order = np.zeros((0, H, W), np.int64)
    order = np.concatenate([order, np.zeros((1, H, W), np.int64)], 0)  # L,H,W (0 = base)
    L = order.shape[0]
    Dn = np.int64(SUB) ** L
    top = np.stack([l[1][..., 0].astype(np.int64) - 1 for l in layers])
    cov = np.stack([l[1][..., 1].astype(np.int64) for l in layers])
    cnt = np.stack([l[1][..., 2].astype(np.int64) for l in layers])
    hid = sum(l[1][..., 3].astype(np.int64) for l in opt) if opt else np.zeros((H, W), np.int64)
    left = np.full((H, W), Dn, np.int64)
    covered = np.zeros((H, W), np.int64)
    best = np.zeros((H, W), np.int64)
    col = np.full((H, W), -1, np.int64)
    owner = np.full((H, W), -1, np.int64)
    for r in range(L):
        k = order[r]
        t = np.take_along_axis(top, k[None], 0)[0]
        c = np.take_along_axis(cov, k[None], 0)[0]
        n = np.take_along_axis(cnt, k[None], 0)[0]
        score = np.where(k == 0, np.maximum(n - hid, 0) * Dn, n * left)
        m = (t >= 0) & (score > best)
        best[m] = score[m]
        col[m] = t[m]
        owner[m] = k[m]
        covered += c * left
        left = left * (SUB - c) // SUB
    empty = covered * 2 < SUB * Dn
    col[empty] = -1
    owner[empty] = -1
    col = clean_isolated(col)
    owner[col < 0] = -1
    return col, owner


def start_export(clips, names=None, layers=None, views=8):
    """Builds the Unity files from layers/render, one view of one clip per tick. Also writes, for each clip,
    the stacked picture of all these layers (layers/_ref/<clip>.png and <clip>_zonas.png) to check Unity
    against, bit for bit. Writes HeroCapas/_meta.json and layers/_ref/_done.txt at the end."""
    names = names or list(clips.keys())
    layers = layers or layer_names(lanes=True)
    os.makedirs(REF_DIR, exist_ok=True)
    done = os.path.join(REF_DIR, "_done.txt")
    if os.path.exists(done):
        os.remove(done)
    fwd = cam_forward()
    st = {'q': [(n, d) for n in names for d in range(views)], 'k': 0, 'cells': {}, 'meta': [], 'err': None,
          't0': time.time()}
    bpy.app.driver_namespace['LAYER_EXPORT'] = st

    def load_view(n, d):
        for L, arr in lane_cells(n, d).items():          # already packed by hero_lanes.py
            if L in layers:
                for i in range(len(clips[n])):
                    st['cells'][(n, d, i, L)] = (arr[0][i], arr[1][i])
        for i in range(len(clips[n])):
            tag = "%s_d%d_f%d" % (n, d, i + 1)
            base_a = px_load(os.path.join(RENDER_DIR, "%s__base.png" % tag))
            base_pos = px_load(os.path.join(RENDER_DIR, "pos_%s__base.png" % tag))
            base_idx = palette_index_hi(base_a)
            with open(os.path.join(RENDER_DIR, "bones_%s.json" % tag)) as fh:
                bones = json.load(fh)
            for L in layers:
                if L in LANE_LAYERS:
                    continue
                p = os.path.join(RENDER_DIR, "%s__%s.png" % (tag, L))
                if L == 'base':
                    a, pos = base_a, base_pos
                elif os.path.exists(p):
                    a, pos = px_load(p), px_load(os.path.join(RENDER_DIR, "pos_%s__%s.png" % (tag, L)))
                else:
                    continue
                top, cover, count, depth = layer_cells(a, pos, fwd)
                data = np.zeros(top.shape + (4,), np.uint8)
                data[..., 0] = top + 1
                data[..., 1] = cover
                data[..., 2] = count
                if L != 'base':
                    btop = st['cells'][(n, d, i, 'base')][0][..., 0].astype(np.int64) - 1
                    data[..., 3] = base_hidden(a, base_idx, btop)
                    dq = quant_depth(np.where(cover > 0, depth - BIAS.get(L, 0.0), np.inf))
                else:
                    dq = None
                    z = zones_np(base_pos, bones)
                    z[cover == 0] = 0
                    st['cells'][(n, d, i, 'zones')] = z
                st['cells'][(n, d, i, L)] = (data, dq)

    def finish_clip(n):
        nf = len(clips[n])
        present = [L for L in layers if any((n, d, i, L) in st['cells'] for d in range(views) for i in range(nf))]
        x0, y0, x1, y1 = CELL, CELL, 0, 0
        for key, val in st['cells'].items():
            if key[0] != n or key[3] == 'zones':
                continue
            ys, xs = np.nonzero(val[0][..., 1])
            if len(xs):
                x0, x1 = min(x0, xs.min()), max(x1, xs.max() + 1)
                y0, y1 = min(y0, ys.min()), max(y1, ys.max() + 1)
        # room for the outline (1) and one empty pixel (1) on every side
        x0, y0 = max(0, x0 - 2), max(0, y0 - 2)
        x1, y1 = min(CELL, x1 + 2), min(CELL, y1 + 2)
        w, h = int(x1 - x0), int(y1 - y0)
        sheets = {L: np.zeros((views * h, nf * w, 4), np.uint8) for L in present}
        depths = {L: np.full((views * h, nf * w), 65535, np.int64) for L in present if L != 'base'}
        zs = np.zeros((views * h, nf * w, 4), np.uint8)
        for d in range(views):
            for i in range(nf):
                ys, xs = slice(d * h, (d + 1) * h), slice(i * w, (i + 1) * w)
                for L in present:
                    v = st['cells'].get((n, d, i, L))
                    if v is None:
                        continue
                    sheets[L][ys, xs] = v[0][y0:y1, x0:x1]
                    if L != 'base':
                        depths[L][ys, xs] = v[1][y0:y1, x0:x1]
                zs[ys, xs] = st['cells'][(n, d, i, 'zones')][y0:y1, x0:x1]
        for L in present:
            os.makedirs(os.path.join(UNITY_LAYERS, L), exist_ok=True)
            save_bytes(sheets[L], os.path.join(UNITY_LAYERS, L, n + ".bytes"))
            if L != 'base':
                dd = np.zeros((views * h, nf * w, 4), np.uint8)
                dd[..., 0] = depths[L] >> 8
                dd[..., 1] = depths[L] & 255
                dd[..., 3] = 255
                save_bytes(dd, os.path.join(UNITY_LAYERS, L, n + "_prof.bytes"))
        save_bytes(zs, os.path.join(UNITY_LAYERS, 'base', n + "_zonas.bytes"))
        # reference: everything stacked
        col, owner = compose_packed([(L, sheets[L], depths.get(L)) for L in present])
        img = outline(col.astype(np.int32))
        px_save(img, os.path.join(REF_DIR, n + ".png"))
        zr = zs.copy()
        zr[(owner != 0)] = 0
        px_save(zr, os.path.join(REF_DIR, n + "_zonas.png"))
        entry = {'name': n, 'frames': nf, 'w': w, 'h': h, 'feetX': int(FEET[0] - x0),
                 'feetY': int(FEET[1] - (CELL - y1)), 'layers': present}
        entry.update(hit_frames(n))
        st['meta'].append(entry)
        for key in [k for k in st['cells'] if k[0] == n]:
            del st['cells'][key]

    def tick():
        try:
            if st['k'] >= len(st['q']):
                # exporting only some clips keeps the others (and their layers) in _meta.json
                old, clips_out, layer_ids = os.path.join(UNITY_LAYERS, "_meta.json"), list(st['meta']), list(layers)
                if os.path.exists(old):
                    with open(old) as fh:
                        prev = json.load(fh)
                    mine = set(c['name'] for c in clips_out)
                    clips_out = [c for c in prev.get('clips', []) if c['name'] not in mine] + clips_out
                    for l in prev.get('layers', []):
                        if l['id'] not in layer_ids:
                            layer_ids.append(l['id'])
                meta = {'views': views, 'zones': ZONE_IDS, 'depthMin': DEPTH_MIN, 'depthSpan': DEPTH_SPAN,
                        'layers': [{'id': L, 'item': ITEM.get(L, L)} for L in layer_ids], 'clips': clips_out}
                with open(os.path.join(UNITY_LAYERS, "_meta.json"), 'w') as fh:
                    json.dump(meta, fh, indent=1)
                with open(done, 'w') as fh:
                    fh.write("%d clips in %.0f s\n" % (len(st['meta']), time.time() - st['t0']))
                return None
            n, d = st['q'][st['k']]
            load_view(n, d)
            st['k'] += 1
            if d == views - 1:
                finish_clip(n)
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            with open(done, 'w') as fh:
                fh.write("ERROR\n" + st['err'])
            return None

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(st['q'])


def hit_frames(name):
    """The blow of an attack clip for the game: frames [hitFrom, hitTo) are the ones with the trail (SMEAR in
    hero_clips.py). Unity times the attack on them; the axe's and the sword's blows land on different frames."""
    hit = SMEAR.get(name)
    return {'hitFrom': int(min(hit)), 'hitTo': int(max(hit) + 1)} if hit else {}


def add_hit_frames():
    """Writes hitFrom / hitTo into HeroCapas/_meta.json for every clip there (for exports made before the
    meta carried them)."""
    path = os.path.join(UNITY_LAYERS, "_meta.json")
    with open(path) as fh:
        meta = json.load(fh)
    n = 0
    for c in meta['clips']:
        h = hit_frames(c['name'])
        if h and (c.get('hitFrom'), c.get('hitTo')) != (h['hitFrom'], h['hitTo']):
            c.update(h)
            n += 1
    with open(path, 'w') as fh:
        json.dump(meta, fh, indent=1)
    return n


def save_bytes(arr, path):
    """Writes a PNG under a .bytes name (Unity imports it as raw data, not as a texture)."""
    tmp = os.path.join(LAYER_DIR, "_tmp_save.png")      # outside Assets, so Unity never imports it
    os.makedirs(LAYER_DIR, exist_ok=True)
    px_save(arr, tmp)
    os.replace(tmp, path)


# ---- preview of combinations (the same stacking as the game) -----------------------------------------

PREV_DIR = os.path.join(LAYER_DIR, "_prev")


def start_preview(clips, picks, combos, out_png, rerender=True):
    """picks: [(clip, frame index, view)]. combos: [[layer ids worn besides the base]]. Renders every layer of
    every pick (background), then writes one image: a row per combo, a column per pick, at game size."""
    os.makedirs(PREV_DIR, exist_ok=True)
    st = {'k': 0, 'err': None, 'done': False}
    bpy.app.driver_namespace['LAYER_PREVIEW'] = st
    fwd = cam_forward()

    def tick():
        try:
            if rerender and st['k'] < len(picks):
                n, i, d = picks[st['k']]
                render_layers_frame(clips[n], i, d, "%s_d%d_f%d" % (n, d, i + 1), PREV_DIR)
                st['k'] += 1
                return 0.01
            cells = []
            for (n, i, d) in picks:
                tag = "%s_d%d_f%d" % (n, d, i + 1)
                base_a = px_load(os.path.join(PREV_DIR, "%s__base.png" % tag))
                base_idx = palette_index_hi(base_a)
                got = {}
                for L in layer_names():
                    p = os.path.join(PREV_DIR, "%s__%s.png" % (tag, L))
                    if not os.path.exists(p):
                        continue
                    a = px_load(p)
                    top, cover, count, depth = layer_cells(a, px_load(os.path.join(PREV_DIR, "pos_%s__%s.png" % (tag, L))), fwd)
                    data = np.zeros(top.shape + (4,), np.uint8)
                    data[..., 0] = top + 1
                    data[..., 1] = cover
                    data[..., 2] = count
                    if L != 'base':
                        data[..., 3] = base_hidden(a, base_idx, got['base'][0][..., 0].astype(np.int64) - 1)
                        dq = quant_depth(np.where(cover > 0, depth - BIAS.get(L, 0.0), np.inf))
                    else:
                        dq = None
                    got[L] = (data, dq)
                cells.append(got)
            imgs = []
            for combo in combos:
                row = []
                for got in cells:
                    order = ['base'] + [L for L in layer_names() if L in combo and L in got]
                    col, owner = compose_packed([(L, got[L][0], got[L][1]) for L in order])
                    row.append(outline(col.astype(np.int32)))
                imgs.append(row)
            # crop every column to what any combo draws, 1 pixel apart
            cols = []
            for c in range(len(picks)):
                a = np.zeros((CELL, CELL), bool)
                for r in imgs:
                    a |= r[c][..., 3] > 0
                ys, xs = np.nonzero(a)
                cols.append((ys.min(), ys.max() + 1, xs.min(), xs.max() + 1))
            H = max(c[1] - c[0] for c in cols)
            rows = []
            for r in imgs:
                parts = []
                for c, im in zip(cols, r):
                    y0, y1, x0, x1 = c
                    part = np.zeros((H, x1 - x0 + 2, 4), np.uint8)
                    part[H - (y1 - y0):, 1:1 + x1 - x0] = im[y0:y1, x0:x1]
                    parts.append(part)
                rows.append(np.concatenate(parts, 1))
                rows.append(np.zeros((2, rows[-1].shape[1], 4), np.uint8))
            px_save(np.concatenate(rows, 0), out_png)
            st['done'] = True
            return None
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            return None

    bpy.app.timers.register(tick, first_interval=0.1)
    return len(picks)
