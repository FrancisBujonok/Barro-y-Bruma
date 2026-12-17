# Barro y Bruma - Rey Sapo: poses, clips, render and sheets (art_src/rey_sapo/rey_sapo.blend).
# Rebuilt on 2026-12-17: the first pose system (2026-11-20) lived only in memory and was lost.
#   g = {}; exec(open(this).read(), g)
#   g['rest_init']()          -> once: stores the rest shape of limbs/body as the point attribute 'rest_co'
#   g['apply'](pose, view)    -> poses the toad; view 0..7 = yaw view*45 (0 looks at the camera)
#   g['start']()              -> renders every clip x 8 views in the background (driver_namespace['SAPO_JOB'])
#   g['sheets'](unity_dir)    -> pixelizes the renders to the 24-colour palette, writes one sheet per clip + _meta.json
# Rig without bones: SapoRoot carries the body; each limb mesh is made of 4-vertex rings
# (0-3 hip/shoulder, 4-7 knee/elbow, 8-11 ankle/wrist, 12+ toes). The foot stays on the ground where the pose
# puts it and a two-bone IK places the knee ring.
import bpy, math, os, json
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

O = bpy.data.objects
DIR, ROOT, HINGE = O['SapoDir'], O['SapoRoot'], O['JawHinge']
LIMBS = ['Arm.L', 'Arm.R', 'Leg.L', 'Leg.R']
FRONT = ('Arm.L', 'Arm.R')
BLEND_DIR = os.path.dirname(bpy.data.filepath)
RENDER = os.path.join(BLEND_DIR, 'render')
LID_REST = -0.49
REST_OBJ = {}


# ------------------------------------------------------------------------------------------------- rest data

def _reset_transforms():
    DIR.rotation_euler = (0, 0, 0)
    ROOT.location = (0, 0, 0)
    ROOT.rotation_euler = (0, 0, 0)
    ROOT.scale = (1, 1, 1)
    HINGE.rotation_euler = (0, 0, 0)


def _rest(name):
    me = O[name].data
    a = me.attributes.get('rest_co')
    out = np.zeros(len(me.vertices) * 3, np.float32)
    a.data.foreach_get('vector', out)
    return [Vector(v) for v in out.reshape(-1, 3)]


def rest_init(force=False):
    """Stores the rest position (SapoDir space) of every mesh vertex in the point attribute 'rest_co'.
    The materials read it, so the mottling sticks to the skin whatever the pose; the limbs are rebuilt from it."""
    _reset_transforms()
    for n in LIMBS:
        _set_limb_rest(n)
    bpy.context.view_layer.update()
    for o in O:
        if o.type != 'MESH' or DIR not in _ancestors(o):
            continue
        me = o.data
        if 'rest_co' in me.attributes and not force:
            continue
        if 'rest_co' in me.attributes:
            me.attributes.remove(me.attributes['rest_co'])
        a = me.attributes.new('rest_co', 'FLOAT_VECTOR', 'POINT')
        mw = o.matrix_world
        flat = []
        for v in me.vertices:
            flat.extend(mw @ v.co)
        a.data.foreach_set('vector', flat)


def _ancestors(o):
    out = []
    while o.parent:
        o = o.parent
        out.append(o)
    return out


def _set_limb_rest(n):
    me = O[n].data
    if 'rest_co' in me.attributes:
        rest = _rest(n)
        for v, r in zip(me.vertices, rest):
            v.co = r
        me.update()


# ------------------------------------------------------------------------------------------------- limbs

def _centre(pts, idx):
    c = Vector()
    for i in idx:
        c += pts[i]
    return c / len(idx)


def _limb(n, B, Binv, foot=(0, 0, 0), lift=0.0, yaw=0.0, splay=0.0, pitch=0.0):
    """B: SapoRoot local matrix (pose). The foot group goes to its rest place + foot (SapoDir space), lifted,
    turned by yaw and kept flat on the ground; ring 1 hangs from a two-bone IK between hip and ankle."""
    rest = _rest(n)
    me = O[n].data
    H0, K0, A0 = _centre(rest, range(0, 4)), _centre(rest, range(4, 8)), _centre(rest, range(8, 12))
    side = 1.0 if H0.x > 0 else -1.0
    off = Vector(foot) + Vector((side * splay, 0, lift))
    rot = Matrix.Rotation(math.radians(yaw * side), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X')
    # where the foot group ends up, in SapoRoot space
    foot_m = Binv @ Matrix.Translation(A0 + off) @ rot @ Matrix.Translation(-A0)
    A = foot_m @ A0
    H = H0
    L1, L2 = (K0 - H0).length, (A0 - K0).length
    d = A - H
    dist = d.length
    reach = (L1 + L2) * 0.995
    if dist > reach:   # cannot reach: the whole foot comes up with the leg
        shift = d.normalized() * (dist - reach)
        foot_m = Matrix.Translation(-shift) @ foot_m
        A = foot_m @ A0
        d = A - H
        dist = d.length
    dist = max(dist, abs(L1 - L2) + 0.02)
    ax = d.normalized()
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pole = (K0 - H0)
    pole = pole - ax * pole.dot(ax)
    if pole.length < 1e-4:
        pole = Vector((side, 0, 0))
    K = H + ax * a + pole.normalized() * h
    q1 = (K0 - H0).rotation_difference(K - H)
    q2 = (A0 - K0).rotation_difference(A - K)
    qk = q1.slerp(q2, 0.5)
    for i, v in enumerate(me.vertices):
        r = rest[i]
        if i < 4:
            v.co = r
        elif i < 8:
            v.co = K + qk @ (r - K0)
        else:
            v.co = foot_m @ r
    me.update()


# ------------------------------------------------------------------------------------------------- pose

# Second phase (below half health): the throat sac swells red and raw, the pustules swell, the posture rises.
P2_CLIPS = ('p2idle', 'crawl2', 'bite2', 'hop', 'tongue', 'death')


def _sac_material(p2):
    sac = O['ThroatSac']
    base = bpy.data.materials['S_Saco']
    red = bpy.data.materials.get('S_SacoRojo')
    if red is None:
        red = base.copy()
        red.name = 'S_SacoRojo'
        t = {}
        exec(open(os.path.join(os.path.dirname(BLEND_DIR), '..', 'tools', 'blender', 'rey_sapo_tex.py')).read(), t)
        t['build'](red, dict(base='deoo', mott=(6.0, 0.3), warts=(8.0, 0.25, 0.3), layers=[('patch', 'dddj', dict(scale=6.0, thr=0.62))],
                             gloss=('h', 0.3, 0.68)))
    sac.data.materials[0] = red if p2 else base


def _pustules(p2):
    k = 1.4 if p2 else 1.0
    for o in O:
        if o.name.startswith('Pustule.') or o.name.startswith('Drip_Pustule.'):
            if 'base_scale' not in o:
                o['base_scale'] = list(o.scale)
            b = o['base_scale']
            o.scale = (b[0] * k, b[1] * k, b[2] * k)


def _rest_basis(o):
    if o == ROOT:
        return Matrix.Identity(4)
    if o == HINGE:
        return Matrix.Translation(HINGE.location)
    if 'rest_basis' not in o:
        o['rest_basis'] = [v for row in o.matrix_basis for v in row]
    f = o['rest_basis']
    return Matrix([f[0:4], f[4:8], f[8:12], f[12:16]])


def _rest_world(o):
    m = o.matrix_parent_inverse @ _rest_basis(o)
    p = o.parent
    while p is not None and p != DIR:
        m = p.matrix_parent_inverse @ _rest_basis(p) @ m
        p = p.parent
    return m


def _detach(name, where):
    """where None: back on the body. Else (x, y, z, rx, ry, rz): the piece's centre goes there (SapoDir space),
    turned by those degrees: the crown that flies off and rolls, the victim's leg that falls from the mouth."""
    o = O[name]
    if where is None:
        o.matrix_basis = _rest_basis(o)
        return
    c = Vector()
    pts = _rest(name)
    for v in pts:
        c += v
    c /= len(pts)
    R = Euler([math.radians(a) for a in where[3:6]], 'XYZ').to_matrix().to_4x4()
    rest_mw = _rest_world(o)
    # rest_co already includes the rest world matrix, so undo it to get the piece from its own origin
    o.matrix_world = DIR.matrix_world @ Matrix.Translation(Vector(where[:3])) @ R @ Matrix.Translation(-c) @ rest_mw


DEFAULT = dict(z=0.0, fwd=0.0, side=0.0, pitch=0.0, roll=0.0, sq=1.0, jaw=0.0, sac=1.0, lids=0.0,
               tongue=0.0, dead_tongue=False, puddle=0.0, feet=None, crown=None, victim=None)


def apply(pose, view, p2=False):
    p = dict(DEFAULT)
    p.update(pose)
    _sac_material(p2)
    _pustules(p2)
    if p2 and not p['dead_tongue'] and p.get('lids', 0) < 0.5:
        p['pitch'] += 5
        p['z'] += 0.05
    DIR.rotation_euler = (0, 0, math.radians(45 * view))
    sq = p['sq']
    sxy = 1.0 / math.sqrt(sq)
    ROOT.location = (p['side'], -p['fwd'], p['z'])
    # pitch: nose up is positive (the head points to -Y)
    ROOT.rotation_euler = (-math.radians(p['pitch']), math.radians(p['roll']), 0)
    ROOT.scale = (sxy, sxy, sq)
    bpy.context.view_layer.update()
    B = ROOT.matrix_basis.copy()
    Binv = B.inverted()
    feet = p['feet'] or {}
    for n in LIMBS:
        _limb(n, B, Binv, **feet.get(n, {}))
    HINGE.rotation_euler = (math.radians(p['jaw']), 0, 0)
    O['ThroatSac'].scale = (1.06 * p['sac'], 0.68 * p['sac'], 0.64 * (0.5 + 0.5 * p['sac']))
    for lid in ('Lid.L', 'Lid.R'):
        O[lid].rotation_euler = (LID_REST + p['lids'] * 0.9, 0, 0)
    t = p['tongue']
    O['TongueLash'].hide_render = t <= 0.01
    O['TongueLash'].scale = (1.0, max(0.01, t), 1.0)
    O['TongueDead'].hide_render = not p['dead_tongue']
    _detach('Crown', p['crown'])
    for n in ('VictimLeg', 'VictimBoot'):
        _detach(n, p['victim'])
    pud = O['Puddle']
    pud.hide_render = p['puddle'] <= 0.01
    for c in pud.children:
        c.hide_render = pud.hide_render
    pud.scale = (1.05 * max(0.01, p['puddle']), 1.05 * max(0.01, p['puddle']), 1.0)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------- clips

def gait(ph, stride, lift):
    """One foot over a crawl cycle (0..1): stance pushes back, swing comes forward in the air."""
    ph %= 1.0
    if ph < 0.5:
        k = ph / 0.5
        return dict(foot=(0, -stride + 2 * stride * k, 0), lift=0.0)
    k = (ph - 0.5) / 0.5
    return dict(foot=(0, stride - 2 * stride * k, 0), lift=math.sin(math.pi * k) * lift)


def crawl_pose(i, n, stride, lift, bob, extra=None):
    ph = i / n
    feet = {'Arm.L': gait(ph, stride, lift), 'Leg.R': gait(ph + 0.08, stride, lift),
            'Arm.R': gait(ph + 0.5, stride, lift), 'Leg.L': gait(ph + 0.58, stride, lift)}
    pose = dict(z=bob * math.cos(4 * math.pi * ph), roll=4 * math.sin(2 * math.pi * ph),
                side=0.04 * math.sin(2 * math.pi * ph), feet=feet, jaw=3)
    if extra:
        pose.update(extra)
    return pose


def front(foot=(0, 0, 0), lift=0.0, **k):
    d = dict(foot=foot, lift=lift)
    d.update(k)
    return {'Arm.L': d, 'Arm.R': dict(d)}


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out[k] = v
    return out


IDLE = [dict(sq=1 + 0.03 * math.sin(2 * math.pi * i / 6), sac=1 + 0.18 * math.sin(2 * math.pi * i / 6),
             jaw=2 + 2 * math.sin(2 * math.pi * i / 6), lids=0.0) for i in range(6)]

P2IDLE = [dict(sq=0.96 + 0.05 * math.sin(2 * math.pi * i / 6), z=-0.04, pitch=-4,
               roll=3 * math.sin(2 * math.pi * i / 6), sac=1.05 + 0.3 * math.sin(2 * math.pi * i / 6),
               jaw=11 + 7 * math.sin(2 * math.pi * i / 6), lids=0.25) for i in range(6)]

CRAWL = [crawl_pose(i, 6, 0.3, 0.28, 0.05) for i in range(6)]
CRAWL2 = [crawl_pose(i, 6, 0.38, 0.34, 0.08, dict(pitch=-6, jaw=12, lids=0.25)) for i in range(6)]

# bite: 0 rest, 1-3 rears up (3 held), 4-5 lunge and snap, 6-7 back
def bite(k):
    return [
        dict(),
        dict(pitch=8 * k, fwd=-0.12 * k, z=0.05, jaw=12 * k, sac=1.1, feet=front((0, 0.08, 0), 0.08)),
        dict(pitch=16 * k, fwd=-0.25 * k, z=0.1, jaw=26 * k, sac=1.2, feet=front((0, 0.15, 0), 0.18)),
        dict(pitch=22 * k, fwd=-0.35 * k, z=0.14, jaw=34 * k, sac=1.25, lids=0.1, feet=front((0, 0.2, 0), 0.3)),
        dict(pitch=-10 * k, fwd=0.55 * k, z=0.06, jaw=44 * k, sq=0.97, feet=front((0, -0.45 * k, 0), 0.0)),
        dict(pitch=-15 * k, fwd=0.7 * k, z=-0.02, jaw=4, sq=0.92, feet=front((0, -0.55 * k, 0), 0.0)),
        dict(pitch=-6 * k, fwd=0.35 * k, jaw=8, sq=0.97, feet=front((0, -0.3 * k, 0), 0.0)),
        dict(pitch=-2, fwd=0.1 * k, jaw=4, feet=front((0, -0.1 * k, 0), 0.0)),
    ]


BITE = bite(1.0)
BITE2 = [merge(p, dict(z=p.get('z', 0) - 0.04, lids=0.25)) for p in bite(1.25)]
BITE2[4]['jaw'] = 55
BITE2[3]['jaw'] = 42

# hop: the game moves the boss and drops the slam; the sprite only rises (up to 1.25 m) and squashes
_up = dict(foot=(0, 0.15, 0), lift=0.0)
HOP = [
    dict(sq=0.9, z=-0.05, jaw=4),
    dict(sq=0.8, z=-0.12, pitch=10, jaw=6, sac=1.2),
    dict(sq=1.12, z=0.5, pitch=18, jaw=10, feet={'Leg.L': dict(foot=(0, 0.35, 0)), 'Leg.R': dict(foot=(0, 0.35, 0)),
                                                 'Arm.L': dict(foot=(0, 0.0, 0.5)), 'Arm.R': dict(foot=(0, 0.0, 0.5))}),
    dict(sq=1.06, z=1.25, pitch=8, jaw=12, feet={n: dict(foot=(0, 0.25 if n.startswith('Leg') else -0.1, 1.05)) for n in LIMBS}),
    dict(sq=1.0, z=1.1, pitch=-6, jaw=16, feet={n: dict(foot=(0, 0.1 if n.startswith('Leg') else -0.35, 0.85)) for n in LIMBS}),
    dict(sq=1.02, z=0.55, pitch=-12, jaw=20, feet={n: dict(foot=(0, 0.0 if n.startswith('Leg') else -0.4, 0.3)) for n in LIMBS}),
    dict(sq=0.76, z=-0.06, pitch=-4, jaw=26, sac=1.3, feet={n: dict(splay=0.25) for n in LIMBS}),
    dict(sq=0.9, z=-0.03, jaw=10, sac=1.1, feet={n: dict(splay=0.1) for n in LIMBS}),
]

# tongue: 2.5 m straight; frames 4-5 are the reach, the game grabs during them
TONGUE = [
    dict(),
    dict(pitch=6, jaw=18, sac=1.3, fwd=-0.08),
    dict(pitch=10, jaw=36, sac=1.45, fwd=-0.15),
    dict(pitch=-2, jaw=42, tongue=0.5, sac=0.9),
    dict(pitch=-6, jaw=44, tongue=1.0, sac=0.8, fwd=0.08, feet=front((0, -0.15, 0))),
    dict(pitch=-6, jaw=44, tongue=0.95, sac=0.8, fwd=0.08, feet=front((0, -0.15, 0))),
    dict(pitch=0, jaw=38, tongue=0.45, sac=0.95),
    dict(jaw=14, tongue=0.08),
]

_SPLAY = lambda k: {n: dict(splay=k) for n in LIMBS}
_LEG_DOWN = (-0.55, -2.05, 0.1, 80, 0, 25)
DEATH = [
    dict(pitch=14, jaw=30, fwd=-0.1, sac=1.35, lids=-0.3, feet=front((0, 0.1, 0), 0.15)),
    dict(pitch=20, jaw=40, fwd=-0.18, z=0.08, roll=4, sac=1.5, lids=-0.3, feet=front((0, 0.15, 0), 0.25)),
    dict(pitch=10, jaw=34, roll=-8, sq=0.95, sac=1.3, lids=0.2),
    dict(pitch=-4, jaw=30, roll=-12, z=-0.05, sq=0.82, sac=1.1, lids=0.35, feet=_SPLAY(0.2),
         crown=(0.6, -1.3, 2.3, 30, 40, 20)),
    dict(pitch=-9, jaw=42, roll=-14, z=-0.08, sq=0.62, sac=0.45, lids=0.5, feet=_SPLAY(0.42),
         crown=(1.2, -1.8, 1.9, 120, 60, 80), victim=(-0.4, -1.95, 0.45, 50, 0, 15)),
    dict(pitch=-12, jaw=44, roll=-15, z=-0.12, sq=0.64, sac=0.35, lids=0.7, feet=_SPLAY(0.55),
         crown=(1.6, -2.2, 0.7, 200, 70, 130), victim=_LEG_DOWN),
    dict(pitch=-12, jaw=44, roll=-15, z=-0.14, sq=0.6, sac=0.3, lids=0.9, dead_tongue=True, puddle=0.35,
         feet=_SPLAY(0.62), crown=(1.85, -2.45, 0.14, 85, 0, 150), victim=_LEG_DOWN),
    dict(pitch=-12, jaw=44, roll=-15, z=-0.15, sq=0.58, sac=0.3, lids=1.0, dead_tongue=True, puddle=0.6,
         feet=_SPLAY(0.66), crown=(2.0, -2.6, 0.12, 95, 0, 205), victim=_LEG_DOWN),
    dict(pitch=-12, jaw=44, roll=-15, z=-0.15, sq=0.58, sac=0.3, lids=1.0, dead_tongue=True, puddle=0.85,
         feet=merge(_SPLAY(0.66), {'Leg.R': dict(splay=0.66, lift=0.28, foot=(0, 0.15, 0))}),
         crown=(2.05, -2.65, 0.12, 90, 0, 215), victim=_LEG_DOWN),
    dict(pitch=-12, jaw=44, roll=-15, z=-0.15, sq=0.58, sac=0.3, lids=1.0, dead_tongue=True, puddle=1.0,
         feet=_SPLAY(0.68), crown=(2.05, -2.65, 0.12, 90, 0, 215), victim=_LEG_DOWN),
]

CLIPS = {'idle': IDLE, 'crawl': CRAWL, 'bite': BITE, 'death': DEATH, 'p2idle': P2IDLE,
         'crawl2': CRAWL2, 'bite2': BITE2, 'hop': HOP, 'tongue': TONGUE}


# ------------------------------------------------------------------------------------------------- render

def render_frame(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def start(clips=None, views=8):
    names = clips or list(CLIPS.keys())
    jobs = [(n, d, i) for n in names for d in range(views) for i in range(len(CLIPS[n]))]
    st = {'jobs': jobs, 'k': 0, 'done': False, 'err': None}
    bpy.app.driver_namespace['SAPO_JOB'] = st

    def tick():
        try:
            if st['k'] >= len(st['jobs']):
                st['done'] = True
                apply({}, 1)
                return None
            n, d, i = st['jobs'][st['k']]
            apply(CLIPS[n][i], d, n in P2_CLIPS)
            render_frame(os.path.join(RENDER, "%s_d%d_f%d.png" % (n, d, i + 1)))
            st['k'] += 1
            return 0.01
        except Exception:
            import traceback
            st['err'] = traceback.format_exc()
            return None
    bpy.app.timers.register(tick, first_interval=0.1)
    return len(jobs)


# ------------------------------------------------------------------------------------------------- pixelize

PAL = ['#141210', '#2a2420', '#3d332b', '#594a3c', '#7a6650', '#9c8a70', '#3f3e3b', '#6e6c66', '#9a968c',
       '#c4bfb2', '#2f3436', '#4f5a5c', '#7d8584', '#3e1a18', '#6b2a24', '#8f4a36', '#b08a6a', '#d2ac88',
       '#e6e2d4', '#2c2738', '#5b5170', '#4e4b34', '#6f6a45', '#b24a36']
PRGB = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PAL], np.int32)
F = 4


def px_load(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = (a.reshape(h, w, 4)[::-1] * 255 + 0.5).astype(np.uint8)  # top row first
    return a


def px_save(arr, path):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("px_tmp", w, h, alpha=True)
    im.pixels.foreach_set((arr[::-1].astype(np.float32) / 255.0).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def pixelize(a):
    """4x render -> sprite: each 4x4 block takes its most frequent palette colour (half solid or empty),
    lone pixels join their neighbours, black outline outside. Same rules as tools/blender/pixelize.py."""
    H, W = a.shape[0] // F, a.shape[1] // F
    rgb = a[..., :3].astype(np.int32)
    d = ((rgb[..., None, :] - PRGB[None, None]) ** 2).sum(-1)
    idx = d.argmin(-1)                                    # palette index of every render pixel
    solid = a[..., 3] >= 128
    idx = np.where(solid, idx, -1).reshape(H, F, W, F).transpose(0, 2, 1, 3).reshape(H, W, F * F)
    nsolid = (idx >= 0).sum(-1)
    counts = np.zeros((H, W, len(PAL)), np.int32)
    for k in range(F * F):
        v = idx[..., k]
        m = v >= 0
        np.add.at(counts, (np.nonzero(m)[0], np.nonzero(m)[1], v[m]), 1)
    best = counts.argmax(-1)
    keep = nsolid * 2 >= F * F
    out = np.where(keep, best, -1)
    # clean: a pixel with 3-4 neighbours of one other colour takes it
    cp = out.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            c = cp[y, x]
            if c < 0:
                continue
            nb = [cp[y, x + 1], cp[y, x - 1], cp[y + 1, x], cp[y - 1, x]]
            nb = [v for v in nb if v >= 0 and v != c]
            if len(nb) >= 3:
                vals, cnt = np.unique(nb, return_counts=True)
                if cnt.max() >= 3:
                    out[y, x] = vals[cnt.argmax()]
    img = np.zeros((H, W, 4), np.uint8)
    m = out >= 0
    img[m, :3] = PRGB[out[m]]
    img[m, 3] = 255
    pad = np.pad(m, 1)
    near = pad[1:-1, 2:] | pad[1:-1, :-2] | pad[2:, 1:-1] | pad[:-2, 1:-1]
    edge = near & ~m
    img[edge, :3] = PRGB[0]
    img[edge, 3] = 255
    return img


def feet_px():
    """Where the ground under the toad's centre lands in the pixelized cell (x from left, y from top)."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    c = world_to_camera_view(s, s.camera, Vector((0, 0, 0)))
    cell = s.render.resolution_x // F
    return c.x * cell, (1 - c.y) * cell


def sheets(unity_dir, clips=None, views=8):
    os.makedirs(unity_dir, exist_ok=True)
    names = clips or list(CLIPS.keys())
    fx, fy = feet_px()
    cell = bpy.context.scene.render.resolution_x // F
    meta = {"views": views, "clips": []}
    for name in names:
        n = len(CLIPS[name])
        cells = {}
        x0, y0, x1, y1 = cell, cell, 0, 0
        for d in range(views):
            for i in range(n):
                img = pixelize(px_load(os.path.join(RENDER, "%s_d%d_f%d.png" % (name, d, i + 1))))
                cells[(d, i)] = img
                ys, xs = np.nonzero(img[..., 3])
                if len(xs):
                    x0, x1 = min(x0, xs.min()), max(x1, xs.max() + 1)
                    y0, y1 = min(y0, ys.min()), max(y1, ys.max() + 1)
        x0, y0, x1, y1 = int(max(0, x0 - 1)), int(max(0, y0 - 1)), int(min(cell, x1 + 1)), int(min(cell, y1 + 1))
        w, h = x1 - x0, y1 - y0
        sheet = np.zeros((views * h, n * w, 4), np.uint8)
        for (d, i), img in cells.items():
            sheet[d * h:(d + 1) * h, i * w:(i + 1) * w] = img[y0:y1, x0:x1]
        px_save(sheet, os.path.join(unity_dir, name + ".png"))
        meta["clips"].append({"name": name, "frames": n, "dirs": views, "w": w, "h": h,
                              "feetX": int(round(fx - x0)), "feetY": int(round(y1 - fy))})
    with open(os.path.join(unity_dir, "_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    return meta
