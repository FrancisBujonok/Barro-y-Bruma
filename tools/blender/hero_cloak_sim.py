# Barro y Bruma - cloth for the hero's cloak and scarf tail in the roll (2026-12-22).
# Until now the roll swung the cloak as one stiff piece about the neck (set_cloak), so it turned like a board.
# This simulates it as cloth: particles on the vertices of the cloak (405) and of the scarf tail (5), position
# based dynamics, played over the roll as the game plays it.
#   - The body goes through the clip's poses with the game's timing (HeroCombat: 3.6 m in 0.8 s, eased out with
#     DodgeTimer's curve 1-(1-u)^1.6; the 10 frames take the RollTiming shares), interpolated in between, and it
#     really travels those 3.6 m forward: the cloak trails behind because the body runs away from it.
#   - The neck and shoulder band of the cloak (and the knot of the scarf) are pinned to the torso; under them a
#     soft band blends into free cloth.
#   - Gravity, air drag, stretch and bend constraints along the mesh, collision with capsules on the bones (sized
#     from the body meshes) and with the ground. A faint pull towards the hanging shape keeps the drape of heavy
#     wool over the half second (it does not decide the motion).
#   - The shape at each frame (the middle of its time on screen) is stored per clip in art_src/heroe_blender/
#     cloak_sim/<clip>.json, in the mesh's own coordinates. A pose with 'cloaksim': (clip, frame) puts it on
#     (hero_pose.set_cloak_sim); the views only turn the whole rig, so one run serves the 8 views.
# Load after the hero tools, in the same namespace:
#   g = bpy.app.driver_namespace['HL_reload'](); exec(open(this).read(), g); g['simulate']('roll')
import bpy, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector

SIM_DIR = os.path.join(SRC, "cloak_sim")
DODGE_DIST, DODGE_TIME, DODGE_EASE = 3.6, 0.8, 0.6   # keep in step with HeroCombatProfile
ROLL_TIMING = [0.8, 0.85, 0.95, 1.0, 1.0, 0.9, 1.1, 1.0, 0.95, 1.05]   # HeroSpriteDriver.RollTiming
HZ = 300                      # simulation steps per second
ITERS = 12                    # constraint passes per step
PREWARM = 0.45                # seconds standing in the first pose before the roll, so the cloth settles
GRAVITY = np.array([0.0, 0.0, -9.81])
DRAG = 2.2                    # air drag, 1/s (wool is heavy: a little)
BEND = 0.18                   # stiffness of the skip-one constraints (0 = a sheet of silk, 1 = a board)
AIR = 9.0                     # air pushing on the face of the cloth (1/s): a panel moving flat-on billows
FLUTTER = 0.9                 # turbulence on that push (share), so a fast panel ripples instead of staying flat
MEMORY = 0.0025               # pull towards the hanging shape, per step, on the free cloth
MARGIN = 0.012                # cloth thickness kept off the body, metres
GROUND = 0.012

# bones that push the cloth away: (bone, from, to) along the bone (0 head, 1 tail)
COLLIDERS = ['waist', 'chest', 'upchest', 'neck', 'head', 'el.R', 'wr.R', 'el.L', 'wr.L', 'kn.R', 'an.R', 'kn.L', 'an.L']
BODY_MESHES = ['Body', 'Tunic', 'Boots', 'Gloves']
DEFAULT_R = {'waist': 0.15, 'chest': 0.16, 'upchest': 0.16, 'neck': 0.06, 'head': 0.10, 'el': 0.06, 'wr': 0.05,
             'kn': 0.09, 'an': 0.07}


# ---- the body over time --------------------------------------------------------------------------------

def _lerp(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def _nrm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / l for c in v)


def lerp_state(a, b, f):
    """A pose between two poses. Numbers blend; switches (sword, gripL, ...) are the nearer pose's; a hand IK
    target or a blade direction that only one of them has is also the nearer one's."""
    near = a if f < 0.5 else b
    out = {k: v for k, v in near.items() if k not in ('b', 'pl', 'rig', 'ikR', 'ikL', 'sw', 'shL')}
    ba, bb = a.get('b', {}), b.get('b', {})
    out['b'] = {n: _lerp(ba.get(n, (0, 0, 0)), bb.get(n, (0, 0, 0)), f) for n in set(ba) | set(bb)}
    out['pl'] = _lerp(a.get('pl', (0, 0, 0)), b.get('pl', (0, 0, 0)), f)
    ra, rb = a.get('rig', {}), b.get('rig', {})
    rig = {}
    for k in set(ra) | set(rb):
        if k == 'piv':
            rig[k] = _lerp(ra.get(k, (0, 0, 0.9)), rb.get(k, (0, 0, 0.9)), f)
        else:
            rig[k] = ra.get(k, 0.0) + (rb.get(k, 0.0) - ra.get(k, 0.0)) * f
    out['rig'] = rig
    for k in ('ikR', 'ikL'):
        va, vb = a.get(k), b.get(k)
        if isinstance(va, (tuple, list)) and isinstance(vb, (tuple, list)):
            out[k] = _lerp(va, vb, f)
        elif near.get(k) is not None:
            out[k] = near[k]
    for k in ('sw', 'shL'):
        va, vb = a.get(k), b.get(k)
        if isinstance(va, (tuple, list)) and isinstance(vb, (tuple, list)) and isinstance(va[0], (tuple, list)) \
                and isinstance(vb[0], (tuple, list)):
            out[k] = (_nrm(_lerp(va[0], vb[0], f)), _nrm(_lerp(va[1], vb[1], f)))
        elif near.get(k) is not None:
            out[k] = near[k]
    return out


def unwrap_pitch(frames):
    """The roll's pitch goes 3, 30, ..., 322 and then 4 (one turn later): make it keep going up (364...)."""
    out, last, add = [], None, 0.0
    for s in frames:
        s = dict(s)
        rig = dict(s.get('rig', {}))
        p = rig.get('pitch', 0.0) + add
        if last is not None and p < last - 180:
            add += 360.0
            p += 360.0
        rig['pitch'] = p
        s['rig'] = rig
        last = p
        out.append(s)
    return out


def frame_times(n):
    w = ROLL_TIMING if n == len(ROLL_TIMING) else [1.0] * n
    tot = sum(w)
    starts = np.cumsum([0.0] + w[:-1]) / tot * DODGE_TIME
    mids = starts + np.array(w) / tot * DODGE_TIME * 0.5
    return mids


def travel(t):
    """Metres covered forward at time t (the game's dodge)."""
    if t <= 0:
        return 0.0
    u = min(1.0, t / DODGE_TIME)
    return DODGE_DIST * (1.0 - (1.0 - u) ** (1.0 + DODGE_EASE))


def body_at(frames, keys, t):
    if t <= keys[0]:
        return frames[0]
    if t >= keys[-1]:
        return frames[-1]
    j = int(np.searchsorted(keys, t)) - 1
    f = (t - keys[j]) / (keys[j + 1] - keys[j])
    f = f * f * (3 - 2 * f)           # ease in and out of each pose
    return lerp_state(frames[j], frames[j + 1], f)


def world_of(state, t):
    """Rig world matrix (the game's travel added) and the posed bone matrices (armature space)."""
    rot, pl = solve(state)
    D = fk(rot, pl)
    W = Matrix.Translation((0.0, -travel(t), 0.0)) @ rig_matrix(state, 0)
    return W, D


# ---- the cloth -------------------------------------------------------------------------------------------

def _rest_local(o):
    key = 'rest_co' if o.name == 'Cloak' else 'rest_co_sim'
    if key not in o:
        o[key] = [c for v in o.data.vertices for c in v.co]
    return np.array(o[key], np.float64).reshape(-1, 3)


def _object_world(o, W, D):
    pb = o.parent_bone
    return W @ D[pb] @ REST[pb] @ T((0, LENGTH[pb], 0)) @ o.matrix_parent_inverse @ CLOAK_BASE[o.name]


def _xf(M, P):
    A = np.array(M, np.float64)
    return P @ A[:3, :3].T + A[:3, 3]


class Cloth:
    def __init__(self, o, pin_band, soft_band):
        self.o = o
        self.local = _rest_local(o)
        me = o.data
        self.edges = np.array([e.vertices[:] for e in me.edges], np.int64)
        # height down the cloth, measured in the torso at rest: 0 at the top, 1 at the hem
        B = REST[o.parent_bone] @ T((0, LENGTH[o.parent_bone], 0)) @ o.matrix_parent_inverse @ CLOAK_BASE[o.name]
        P = _xf(B, self.local)
        top, bot = P[:, 2].max(), P[:, 2].min()
        self.t = np.clip((top - P[:, 2]) / max(1e-6, top - bot), 0, 1)
        self.pin = np.clip((soft_band - self.t) / max(1e-6, soft_band - pin_band), 0, 1)   # 1 pinned .. 0 free
        # skip-one pairs for bending: two neighbours of a vertex roughly in line through it
        nb = [[] for _ in range(len(P))]
        for a, b in self.edges:
            nb[a].append(b)
            nb[b].append(a)
        pairs = set()
        for v, ns in enumerate(nb):
            for i in range(len(ns)):
                for j in range(i + 1, len(ns)):
                    a, b = ns[i], ns[j]
                    da, db = P[a] - P[v], P[b] - P[v]
                    c = np.dot(da, db) / (np.linalg.norm(da) * np.linalg.norm(db) + 1e-9)
                    if c < -0.7:
                        pairs.add((min(a, b), max(a, b)))
        self.bend = np.array(sorted(pairs), np.int64).reshape(-1, 2)
        me.calc_loop_triangles()
        self.tris = np.array([lt.vertices[:] for lt in me.loop_triangles], np.int64).reshape(-1, 3)
        self.phase = np.random.default_rng(7).uniform(0, 6.283, len(P))
        self.clock = 0.0

    def start(self, X):
        self.x = X.copy()
        self.prev = X.copy()
        self.rest_e = np.linalg.norm(X[self.edges[:, 0]] - X[self.edges[:, 1]], axis=1)
        self.rest_b = np.linalg.norm(X[self.bend[:, 0]] - X[self.bend[:, 1]], axis=1) if len(self.bend) else np.zeros(0)
        self.allow = None

    def _project(self, idx, rest, k):
        if len(idx) == 0:
            return
        a, b = idx[:, 0], idx[:, 1]
        d = self.x[b] - self.x[a]
        l = np.linalg.norm(d, axis=1) + 1e-9
        wa, wb = 1.0 - self.pin[a], 1.0 - self.pin[b]
        ws = wa + wb + 1e-9
        corr = (d * ((l - rest) / l)[:, None]) * k
        dx = np.zeros_like(self.x)
        cnt = np.zeros(len(self.x))
        np.add.at(dx, a, corr * (wa / ws)[:, None])
        np.add.at(dx, b, -corr * (wb / ws)[:, None])
        np.add.at(cnt, a, 1)
        np.add.at(cnt, b, 1)
        self.x += dx / np.maximum(cnt, 1)[:, None] * 1.6

    def _collide(self, caps):
        P0, P1, R = caps
        x = self.x
        seg = P1 - P0
        L2 = (seg * seg).sum(1) + 1e-9
        w = x[:, None, :] - P0[None]
        u = np.clip((w * seg[None]).sum(2) / L2[None], 0, 1)
        q = P0[None] + u[..., None] * seg[None]
        dv = x[:, None, :] - q
        dist = np.linalg.norm(dv, axis=2) + 1e-9
        if self.allow is None:                     # cloth that starts inside a capsule may stay as deep as it starts
            self.allow = np.minimum(R[None] + MARGIN, np.maximum(dist - 0.004, 0.0))
            self.allow = np.where(dist < R[None] + MARGIN, self.allow, R[None] + MARGIN)
        pen = self.allow - dist
        hit = pen > 0
        if not hit.any():
            return
        push = np.where(hit, pen, 0.0)[..., None] * dv / dist[..., None]
        k = np.argmax(np.where(hit, pen, -1), axis=1)
        sel = push[np.arange(len(x)), k] * (1.0 - self.pin)[:, None]
        moved = np.linalg.norm(sel, axis=1) > 0
        self.x += sel
        # friction on the body: the cloth sliding over it loses part of its speed
        self.prev[moved] += (self.x[moved] - self.prev[moved]) * 0.15

    def normals(self):
        n = np.zeros_like(self.x)
        if len(self.tris) == 0:
            return n
        a, b, c = self.x[self.tris[:, 0]], self.x[self.tris[:, 1]], self.x[self.tris[:, 2]]
        fn = np.cross(b - a, c - a)
        for k in range(3):
            np.add.at(n, self.tris[:, k], fn)
        return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)

    def step(self, target, caps, dt, mem):
        v = (self.x - self.prev) * (1.0 - DRAG * dt)
        if len(self.tris):
            # the air resists the cloth moving across its own face (not along it): a panel pushed flat-on
            # bows and ripples, which is what makes a cape read as cloth and not as a board
            self.clock += dt
            n = self.normals()
            vn = (v * n).sum(1)
            gust = 1.0 + FLUTTER * np.sin(self.clock * 38.0 + self.phase) * np.sin(self.clock * 23.0 + self.phase * 1.7)
            v = v - n * (vn * np.clip(AIR * dt * gust, 0.0, 0.9))[:, None]
        self.prev = self.x.copy()
        free = (1.0 - self.pin)[:, None]
        self.x = self.x + (v + GRAVITY * dt * dt) * free + (target - self.x) * (1.0 - free)
        self.x += (target - self.x) * (mem * free)
        for _ in range(ITERS):
            self._project(self.edges, self.rest_e, 1.0)
            self._project(self.bend, self.rest_b, BEND)
            self._collide(caps)
            low = self.x[:, 2] < GROUND
            if low.any():
                self.x[low, 2] = GROUND
                self.prev[low, 0:2] += (self.x[low, 0:2] - self.prev[low, 0:2]) * 0.5   # it drags on the ground


def body_radii():
    """Radius of each collider bone: how far the body meshes reach around it at rest (armature space)."""
    rig = bpy.data.objects['Rig']
    Ri = rig.matrix_world.inverted()
    out = {}
    pts = {n: [] for n in COLLIDERS}
    for name in BODY_MESHES:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        M = Ri @ o.matrix_world
        gi = {vg.index: vg.name for vg in o.vertex_groups}
        for v in o.data.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None)
            if best is None or best.weight < 0.5:
                continue
            n = gi.get(best.group)
            if n in pts:
                pts[n].append(M @ v.co)
    for n in COLLIDERS:
        h = REST[n].translation
        tl = REST[n] @ Vector((0, LENGTH[n], 0))
        s = tl - h
        ds = []
        for p in pts[n]:
            u = max(0.0, min(1.0, (p - h).dot(s) / s.length_squared))
            ds.append((p - (h + s * u)).length)
        m = float(np.percentile(ds, 60)) if len(ds) > 20 else 0.0
        base = DEFAULT_R[n.split('.')[0]]
        # weights shared between bones leave some groups almost empty: then the default; else kept near it
        out[n] = base if m < 0.02 else min(max(m, 0.7 * base), 1.3 * base)
    return out


def capsules(W, D, radii):
    P0, P1, R = [], [], []
    for n in COLLIDERS:
        M = W @ D[n] @ REST[n]
        P0.append(tuple(M @ Vector((0, 0, 0))))
        P1.append(tuple(M @ Vector((0, LENGTH[n], 0))))
        R.append(radii[n])
    return np.array(P0), np.array(P1), np.array(R)


def simulate(clip, write=True, log=None):
    """Runs the cloth over one roll clip and writes cloak_sim/<clip>.json. Returns the stored shapes."""
    t0 = time.time()
    frames = unwrap_pitch([{k: v for k, v in s.items() if k not in ('cloak', 'cloakwrap', 'cloaksim')}
                           for s in CLIPS[clip]])
    keys = frame_times(len(frames))
    radii = body_radii()
    cloak = Cloth(bpy.data.objects['Cloak'], 0.07, 0.24)
    scarf = Cloth(bpy.data.objects['ScarfTail'], 0.05, 0.12)
    cloths = [cloak, scarf]
    dt = 1.0 / HZ
    t = -PREWARM
    W, D = world_of(frames[0], 0.0)
    for c in cloths:
        c.start(_xf(_object_world(c.o, W, D), c.local))
    out = {c.o.name: [] for c in cloths}
    k = 0
    end = keys[-1] + 1e-6
    while t <= end:
        st = body_at(frames, keys, t)
        W, D = world_of(st, t)
        caps = capsules(W, D, radii)
        mem = MEMORY * (4.0 if t < 0 else 1.0)       # settle faster while standing
        for c in cloths:
            target = _xf(_object_world(c.o, W, D), c.local)
            c.step(target, caps, dt, mem)
        # store at the middle of each frame's time on screen
        while k < len(keys) and t + dt > keys[k]:
            Wk, Dk = world_of(frames[k], keys[k])
            for c in cloths:
                Mi = np.array(_object_world(c.o, Wk, Dk).inverted(), np.float64)
                # the body at the stored moment is the key pose; the cloth is where the run left it
                out[c.o.name].append(np.round(_xf(Matrix(Mi.tolist()), c.x), 5).ravel().tolist())
            k += 1
        t += dt
    if write:
        os.makedirs(SIM_DIR, exist_ok=True)
        with open(os.path.join(SIM_DIR, clip + ".json"), 'w') as fh:
            json.dump({'clip': clip, 'hz': HZ, 'frames': len(keys), 'shapes': out}, fh)
    if log is not None:
        log.append("%s: %d frames, %.1f s" % (clip, len(keys), time.time() - t0))
    return out
