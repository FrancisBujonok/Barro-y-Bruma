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
}
# Pulled towards the camera when stacking (metres): armour sits on the clothes, so on a tie it must win.
BIAS = {'base': 0.0, 'espada': 0.0, 'vaina': 0.0}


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


def layer_names():
    return ['base'] + list(LAYERS.keys())


def render_layers_frame(frames, i, d, tag, out_dir, full_ref=False):
    """Poses frame i in view d and renders every layer (and, for tests, the whole hero as one picture)."""
    pose_frame(frames, i, d)
    got = []
    for L in layer_names():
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
    with open(os.path.join(out_dir, "bones_%s.json" % tag), 'w') as fh:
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
