# Barro y Bruma - posing tool for the Blender hero (art_src/heroe_blender/heroe_referencia.blend).
# Run inside Blender: exec(open(r"...\tools\blender\hero_pose.py").read())
#
# A pose ("state") is a dict:
#   b     {bone: (x, y, z)} rotations in degrees, in ARMATURE axes, applied about the bone's posed head
#         on top of what its parents did. Axes: the hero faces -Y, +X is his left, +Z up.
#         Arms and legs hang down, so -X swings them forward; for the right arm +Y lifts it outwards
#         (to his right), for the left arm -Y does. On the spine +X leans forward, +Z turns his chest
#         towards his left.
#   pl    pelvis offset (x, y, z) in metres (hip drop, sway).
#   ikR / ikL  target for the right / left hand (armature space). Solved on the shoulder and elbow.
#   sw    (blade_dir, edge_dir): where the blade points and where its edge faces (armature space).
#         Solved on the right hand bone after the arm IK.
#   gripL True: the left hand goes to the grip, under the right hand (two-handed blows).
#   rig   {fwd, up, pitch, roll, yaw, piv, sq}: whole-body offsets (metres, degrees). pitch tips him
#         forward about piv, roll leans him to his left, yaw turns him (degrees, + = to his left).
#         sq squashes him about the feet (+0.1 = 10 % shorter and a little wider; negative stretches).
#   sword 'hand' (default), 'sheath', or a float s in 0..1: sheathed sword pulled out by s.
#   wpn   'axe': ikR / sw / gripL drive the war axe (hero_axe_build.py) instead of the sword. Leave it out for
#         the sword. gripL may then be a number: where the left wrist goes along the haft (default GRIP_L_AXE).
#   axe   'hand' or 'back' (default): the axe in his hands or hung on his back. ikR 'axeback' / sw 'axeback'
#         put the right hand and the axe exactly where the axe hangs on his back (to pick it up or hang it).
#   shL   (normal, up): where the face of the shield looks and where its top points (armature space). Solved on
#         the left hand bone after the left arm (hero_shield_build.py: the shield is held by a grip in the fist).
#   shield 'hand' or 'back'. Default: on his back while the sword is sheathed (or with the axe), else in hand.
import bpy, math, json, os
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion

RIG = bpy.data.objects['Rig']
ARM = RIG.data
REST = {b.name: b.matrix_local.copy() for b in ARM.bones}
PARENT = {b.name: (b.parent.name if b.parent else None) for b in ARM.bones}
LENGTH = {b.name: b.length for b in ARM.bones}


def _depth(n):
    d = 0
    while PARENT[n]:
        n = PARENT[n]
        d += 1
    return d


ORDER = sorted(REST.keys(), key=_depth)
SWORD = bpy.data.objects['Sword']
SWORD_LOCAL = SWORD.matrix_parent_inverse @ SWORD.matrix_basis if 'SWORD_LOCAL' not in globals() else SWORD_LOCAL


def T(v):
    return Matrix.Translation(Vector(v))


def eul(v):
    return Euler((math.radians(v[0]), math.radians(v[1]), math.radians(v[2])), 'XYZ').to_matrix()


def fk(rot, pl=(0, 0, 0)):
    """rot: {bone: 3x3 Matrix (global)}. Returns {bone: 4x4 delta in armature space}."""
    D = {}
    for n in ORDER:
        p = PARENT[n]
        Dp = D[p] if p else T(pl)
        h = Dp @ REST[n].translation
        R = rot.get(n)
        if R is None:
            D[n] = Dp
        else:
            D[n] = T(h) @ R.to_4x4() @ T(-h) @ Dp
    return D


def head(D, n):
    return D[n] @ REST[n].translation


def tail(D, n):
    return D[n] @ (REST[n] @ Vector((0, LENGTH[n], 0)))


def sword_matrix(D):
    return D['ha.R'] @ REST['ha.R'] @ T((0, LENGTH['ha.R'], 0)) @ SWORD_LOCAL


AXE = bpy.data.objects.get('Axe')
AXE_LOCAL = (AXE.matrix_parent_inverse @ AXE.matrix_basis) if AXE else None
AXE_PARTS = ['AxeHaft', 'AxeHead', 'AxeEdge', 'AxeWrap', 'AxeCap']
GRIP_L_AXE = 0.38


def weapon_matrix(D, state):
    if state.get('wpn') == 'axe':
        return D['ha.R'] @ REST['ha.R'] @ T((0, LENGTH['ha.R'], 0)) @ AXE_LOCAL
    return sword_matrix(D)


SHIELD = bpy.data.objects.get('Shield')
SHIELD_LOCAL = (SHIELD.matrix_parent_inverse @ SHIELD.matrix_basis) if SHIELD else None
SHIELD_PARTS = ['ShieldBoard', 'ShieldRim', 'ShieldBoss']


def shield_matrix(D):
    return D['ha.L'] @ REST['ha.L'] @ T((0, LENGTH['ha.L'], 0)) @ SHIELD_LOCAL


def axe_back_rest():
    """The axe frame on his back, in armature space at rest (AxeBackHold on the upper chest)."""
    hold = bpy.data.objects['AxeBackHold']
    return REST['upchest'] @ T((0, LENGTH['upchest'], 0)) @ hold.matrix_parent_inverse @ hold.matrix_basis


def _ccd(rot, pl, chain, end, target, iters=24):
    target = Vector(target)
    for _ in range(iters):
        for n in chain:
            D = fk(rot, pl)
            e = tail(D, end)
            j = head(D, n)
            a, b = e - j, target - j
            if a.length < 1e-5 or b.length < 1e-5:
                continue
            q = a.rotation_difference(b)
            rot[n] = q.to_matrix() @ rot.get(n, Matrix.Identity(3))
        if (tail(fk(rot, pl), end) - target).length < 0.004:
            break


def _frame(d, e):
    d = Vector(d).normalized()
    e = Vector(e)
    e = (e - d * e.dot(d)).normalized()
    n = d.cross(e)
    return Matrix((d, e, n)).transposed()


def solve(state):
    rot = {k: eul(v) for k, v in state.get('b', {}).items()}
    pl = state.get('pl', (0, 0, 0))
    if 'ikR' in state:
        tgt = state['ikR']
        if isinstance(tgt, str):     # 'grip': the hand goes to the sheathed grip
            D = fk(rot, pl)
            sv = state.get('sword', 'sheath')
            s = 0.0 if sv in ('hand', 'sheath') else float(sv)
            if tgt == 'axeback':     # the right hand on the axe hung on his back (its grip, at the origin)
                tgt = D['upchest'] @ axe_back_rest().translation
            else:
                tgt = D['pelvis'] @ (hold_rest() @ Vector((0, 0, 0.62 * s + 0.09)))
        _ccd(rot, pl, ['el.R', 'sh.R'], 'wr.R', tgt)
    if 'sw' in state:
        D = fk(rot, pl)
        if state['sw'] == 'axeback':
            B = D['upchest'].to_3x3() @ axe_back_rest().to_3x3()
            d, e = B @ Vector((0, 0, -1)), B @ Vector((1, 0, 0))
        else:
            d, e = state['sw']
        S = weapon_matrix(D, state).to_3x3()
        cur = _frame(S @ Vector((0, 0, -1)), S @ Vector((1, 0, 0)))
        want = _frame(d, e)
        Q = want @ cur.transposed()
        rot['ha.R'] = Q @ rot.get('ha.R', Matrix.Identity(3))
    if state.get('gripL'):
        D = fk(rot, pl)
        g = state['gripL']
        if g is True:
            g = GRIP_L_AXE if state.get('wpn') == 'axe' else 0.13
        g = weapon_matrix(D, state) @ Vector((0, 0, g))
        _ccd(rot, pl, ['el.L', 'sh.L'], 'wr.L', g)
    elif 'ikL' in state:
        _ccd(rot, pl, ['el.L', 'sh.L'], 'wr.L', state['ikL'])
    if 'shL' in state:
        n, up = state['shL']
        D = fk(rot, pl)
        S = shield_matrix(D).to_3x3()
        cur = _frame(S @ Vector((0, -1, 0)), S @ Vector((0, 0, 1)))
        want = _frame(n, up)
        Q = want @ cur.transposed()
        rot['ha.L'] = Q @ rot.get('ha.L', Matrix.Identity(3))
    return rot, pl


def rig_matrix(state, d):
    r = state.get('rig', {})
    piv = Vector(r.get('piv', (0, 0, 0.9)))
    pitch = Matrix.Rotation(math.radians(r.get('pitch', 0)), 4, 'X')    # + = tip forward (towards -Y)
    roll = Matrix.Rotation(math.radians(r.get('roll', 0)), 4, 'Y')
    yaw = Matrix.Rotation(math.radians(r.get('yaw', 0)), 4, 'Z')
    sq = r.get('sq', 0.0)
    squash = Matrix.Diagonal((1 + 0.6 * sq, 1 + 0.6 * sq, 1 - sq, 1))
    return (Matrix.Rotation(math.radians(45 * d), 4, 'Z') @ T((0, -r.get('fwd', 0), r.get('up', 0)))
            @ T(piv) @ pitch @ T(-piv) @ roll @ yaw @ squash @ Matrix.Diagonal((1.14, 1, 1, 1)))


def apply(state, d=0):
    rot, pl = solve(state)
    D = fk(rot, pl)
    for n in ORDER:
        pb = RIG.pose.bones[n]
        pose = D[n] @ REST[n]
        p = PARENT[n]
        if p:
            ppose = D[p] @ REST[p]
            rel = REST[p].inverted() @ REST[n]
            pb.matrix_basis = rel.inverted() @ ppose.inverted() @ pose
        else:
            pb.matrix_basis = REST[n].inverted() @ pose
    RIG.matrix_world = rig_matrix(state, d)
    set_sword(state.get('sword', 'hand'))
    set_axe(state.get('axe', 'back'))
    set_shield(state.get('shield', 'back' if state.get('sword', 'hand') != 'hand' else 'hand'))
    set_weapons(state)
    if state.get('cloaksim'):
        set_cloak((0, 0, 0))      # the simulated shape is measured on the cloak hanging straight from the torso
    elif 'cloak' in state:
        set_cloak(state['cloak'])
    else:   # keep the cloak hanging when he leans: undo most of the spine's forward lean
        b = state.get('b', {})
        lean = sum(b.get(n, (0, 0, 0))[0] for n in ('waist', 'chest', 'upchest'))
        set_cloak((-0.8 * lean, 0, 0))
    set_cloak_sim(state.get('cloaksim'))     # first: it puts the rest shape back when leaving a simulated pose
    set_cloak_wrap(state.get('cloakwrap'))
    follow_cloak()                           # the capes of the other coats hang from the cloak
    bpy.context.view_layer.update()
    return D


# ---- scabbard and sheathed sword -------------------------------------------------------------------

SWORD_PARTS = ['Blade', 'Grip', 'Guard', 'Pommel']


def ensure_scabbard():
    """Leather scabbard on the left hip, tip back and down, and a copy of the sword inside it."""
    if 'Scabbard' in bpy.data.objects:
        return
    import bmesh
    mat_sc = bpy.data.materials.get('T_Vaina') or bpy.data.materials['T_Botas'].copy()
    mat_sc.name = 'T_Vaina'
    mat_tip = bpy.data.materials['T_Hebilla']
    # Holder empty on the waist bone: its -Z is the scabbard axis (mouth at the origin).
    hold = bpy.data.objects.new('ScabbardHold', None)
    bpy.context.scene.collection.objects.link(hold)
    hold.parent = RIG
    hold.parent_type = 'BONE'
    hold.parent_bone = 'pelvis'
    # pelvis bone: head (0,1,0.93) tail (0,0,0.93), so bone space Y points to -Y in armature space.
    # Place it in armature space and convert.
    mouth = Vector((0.185, -0.06, 0.985))
    axis = Vector((0.10, 0.36, -0.93)).normalized()     # down, a little back and out
    edge = Vector((0, 0, 1)).cross(axis).normalized()
    z = -axis
    x = edge
    y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = mouth
    bone_tail = REST['pelvis'] @ T((0, LENGTH['pelvis'], 0))
    hold.matrix_parent_inverse = Matrix.Identity(4)
    hold.matrix_basis = bone_tail.inverted() @ M
    # Scabbard mesh: a flat tapered box along -Z of the holder, 0.66 m long.
    bm = bmesh.new()
    L, w0, w1, t = 0.66, 0.034, 0.024, 0.016
    vs = []
    for z_, w in ((0.02, w0), (-L, w1)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(bm.verts.new((sx * w, sy * t, z_)))
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new('Scabbard')
    bm.to_mesh(me)
    sc = bpy.data.objects.new('Scabbard', me)
    sc.data.materials.append(mat_sc)
    bpy.context.scene.collection.objects.link(sc)
    sc.parent = hold
    # metal chape at the tip
    bm = bmesh.new()
    vs = []
    for z_, w in ((-L + 0.07, w1 + 0.004), (-L - 0.01, w1 * 0.6)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(bm.verts.new((sx * w, sy * (t + 0.003), z_)))
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new('Chape')
    bm.to_mesh(me)
    ch = bpy.data.objects.new('Chape', me)
    ch.data.materials.append(mat_tip)
    bpy.context.scene.collection.objects.link(ch)
    ch.parent = hold
    # Sheathed copy of the sword: an empty under the holder, blade along -Z like the real one.
    ss = bpy.data.objects.new('SwordSheath', None)
    bpy.context.scene.collection.objects.link(ss)
    ss.parent = hold
    for n in SWORD_PARTS:
        src = bpy.data.objects[n]
        c = src.copy()
        c.name = n + '_S'
        bpy.context.scene.collection.objects.link(c)
        c.parent = ss
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = src.matrix_basis.copy()


CLOAK_PIVOT = Vector((0, 0.03, 1.40))
CLOAK_PARTS = ['Cloak', 'ScarfTail']
# The rest placement is kept on the objects themselves, so reloading this file never picks up a posed cloak.
for _n in CLOAK_PARTS:
    _o = bpy.data.objects[_n]
    if 'rest_basis' not in _o:
        _o['rest_basis'] = [v for row in _o.matrix_basis for v in row]
CLOAK_BASE = {n: Matrix([bpy.data.objects[n]['rest_basis'][i * 4:i * 4 + 4] for i in range(4)]) for n in CLOAK_PARTS}


def set_cloak(r):
    """Swing the cloak (and scarf tail) about the neck, in torso axes. +X sends the hem backwards."""
    R = T(CLOAK_PIVOT) @ eul(r).to_4x4() @ T(-CLOAK_PIVOT)
    for n in CLOAK_PARTS:
        o = bpy.data.objects[n]
        B = REST[o.parent_bone] @ T((0, LENGTH[o.parent_bone], 0)) @ o.matrix_parent_inverse
        o.matrix_basis = B.inverted() @ R @ B @ CLOAK_BASE[n]


# ---- the cloak bends (session 9) ---------------------------------------------------------------------
# set_cloak only swings the cloak as one piece about the neck. In a spin that reads as a board, so a pose can
# also bend it: 'cloakwrap': (twist, flare, lift, ripple, lobes, phase). Measured in the torso at rest, from
# the shoulders (nothing moves) down to the hem (everything does):
#   twist   degrees about the body's upright axis, growing towards the hem (the hem lags the spin);
#   flare   metres outward from that axis at the hem (it opens like a skirt);
#   lift    metres up at the hem (a spinning hem rises);
#   ripple  metres in and out along the hem, `lobes` waves round it, shifted by `phase` degrees.
# The rest shape lives on the mesh itself ('rest_co'), so any pose without the key puts it back exactly.

def _cloak_rest_frame():
    o = bpy.data.objects['Cloak']
    B = REST[o.parent_bone] @ T((0, LENGTH[o.parent_bone], 0)) @ o.matrix_parent_inverse @ CLOAK_BASE['Cloak']
    return o, B


def set_cloak_wrap(w):
    o, B = _cloak_rest_frame()
    me = o.data
    if 'rest_co' not in o:
        o['rest_co'] = [c for v in me.vertices for c in v.co]
    rest = o['rest_co']
    n = len(me.vertices)
    if not w:
        if o.get('wrapped'):
            me.vertices.foreach_set('co', list(rest))
            me.update()
            o['wrapped'] = False
        return
    twist, flare, lift, ripple, lobes, phase = (list(w) + [0, 0, 0, 0, 5, 0])[:6]
    Bi = B.inverted()
    pts = [B @ Vector(rest[3 * i:3 * i + 3]) for i in range(n)]
    top = max(p.z for p in pts)
    bot = min(p.z for p in pts)
    ax, ay = CLOAK_PIVOT.x, CLOAK_PIVOT.y
    out = []
    for p in pts:
        t = max(0.0, min(1.0, (top - p.z) / (top - bot)))
        dx, dy = p.x - ax, p.y - ay
        r = math.hypot(dx, dy)
        a = math.atan2(dy, dx)
        a2 = a + math.radians(twist) * t ** 1.5
        r2 = r + flare * t * t + ripple * t * t * math.sin(lobes * a + math.radians(phase))
        q = Vector((ax + r2 * math.cos(a2), ay + r2 * math.sin(a2), p.z + lift * t * t))
        out.extend(Bi @ q)
    me.vertices.foreach_set('co', out)
    me.update()
    o['wrapped'] = True
    o['simmed'] = False


# ---- the cloak as cloth (2026-12-22) ------------------------------------------------------------------
# hero_cloak_sim.py runs a cloth simulation over a clip (the rolls) and stores the cloak's and the scarf tail's
# shape for each frame in art_src/heroe_blender/cloak_sim/<clip>.json, in the meshes' own coordinates. A pose with
# 'cloaksim': (clip, frame) puts that shape on; any other pose puts the rest shape back.
_CLOAK_SIM = {}


def _sim_shapes(clip):
    if clip not in _CLOAK_SIM:
        p = os.path.join(SRC, "cloak_sim", clip + ".json")
        _CLOAK_SIM[clip] = json.load(open(p))['shapes'] if os.path.exists(p) else None
    return _CLOAK_SIM[clip]


def set_cloak_sim(key):
    for n in CLOAK_PARTS:
        o = bpy.data.objects[n]
        me = o.data
        rk = 'rest_co' if n == 'Cloak' else 'rest_co_sim'
        if rk not in o:
            o[rk] = [c for v in me.vertices for c in v.co]
        shape = None
        if key:
            sh = _sim_shapes(key[0])
            if sh and n in sh and key[1] < len(sh[n]):
                shape = sh[n][key[1]]
        if shape is not None:
            me.vertices.foreach_set('co', shape)
            me.update()
            o['simmed'] = True
            o['wrapped'] = False
        elif o.get('simmed'):
            me.vertices.foreach_set('co', list(o[rk]))
            me.update()
            o['simmed'] = False


# ---- the capes of the other coats (2026-12-29, hero_coats_build.py) ----------------------------------------
# Each vertex of such a cape is a place on the cloak's grid (u: column 0..26 from his left front edge round the back,
# v: row 0..14 from the shoulders down) and a distance off it, kept on the object as 'capa_uv'. Whatever moved the cloak
# (the swing, the wrap of the axe's spin, the cloth of the rolls) moves them the same way.
CLOAK_COLS, CLOAK_ROWS = 27, 15


def follow_cloak(only=None):
    cl = bpy.data.objects['Cloak']
    obs = [only] if only else [o for o in bpy.data.objects if 'capa_uv' in o]
    if not obs:
        return
    co = np.empty(len(cl.data.vertices) * 3, np.float32)
    cl.data.vertices.foreach_get('co', co)
    G = co.reshape(CLOAK_ROWS, CLOAK_COLS, 3).astype(np.float64)
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))       # out of the body: down the cloth x along it
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    k = abs(cl.matrix_basis.determinant()) ** (1 / 3.0) or 1.0
    for o in obs:
        t = np.array(o['capa_uv'].to_list() if hasattr(o['capa_uv'], 'to_list') else list(o['capa_uv'])).reshape(-1, 3)
        u, v = t[:, 0], t[:, 1]
        i = np.clip(np.floor(u).astype(int), 0, CLOAK_COLS - 2)
        j = np.clip(np.floor(v).astype(int), 0, CLOAK_ROWS - 2)
        a, b = (u - i)[:, None], (v - j)[:, None]                      # past an edge the last cell goes on straight

        def at(A):
            return ((A[j, i] * (1 - a) + A[j, i + 1] * a) * (1 - b) + (A[j + 1, i] * (1 - a) + A[j + 1, i + 1] * a) * b)
        P = at(G) + at(n) * (t[:, 2:3] / k)
        o.data.vertices.foreach_set('co', P.astype(np.float32).reshape(-1))
        o.data.update()
        o.matrix_basis = cl.matrix_basis.copy()


def hold_rest():
    hold = bpy.data.objects['ScabbardHold']
    return REST['pelvis'] @ T((0, LENGTH['pelvis'], 0)) @ hold.matrix_parent_inverse @ hold.matrix_basis


def set_sword(mode):
    hand = mode == 'hand'
    for n in SWORD_PARTS:
        bpy.data.objects[n].hide_render = not hand
        c = bpy.data.objects.get(n + '_S')
        if c:
            c.hide_render = hand
    ss = bpy.data.objects.get('SwordSheath')
    if ss:
        s = 0.0 if mode in ('hand', 'sheath') else float(mode)
        ss.location = (0, 0, 0.62 * s)


def set_axe(mode):
    """'hand': the axe in his hands; anything else: hung on his back. Each lives in its own layer, so the one
    not in use is simply never rendered (the sword's clips never render the axe layers)."""
    hand = mode == 'hand'
    for n in AXE_PARTS:
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = not hand
        c = bpy.data.objects.get(n + '_B')
        if c:
            c.hide_render = hand


def set_shield(mode):
    """'hand': in the left fist; 'back': hung on his back. Like the axe, each place is its own layer."""
    hand = mode == 'hand'
    for n in SHIELD_PARTS:
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = not hand
        c = bpy.data.objects.get(n + '_B')
        if c:
            c.hide_render = hand


# The weapons of the backgrounds (hero_weapons_build.py). One hand: they go where the sword goes. The spade goes
# where the axe goes. The crook is put away on his back: at the hip only while the hand is still pushing it down.
WEAPONS_1H = ['cuchillo', 'hoz', 'cayado', 'garrote', 'hachuela']
WEAPONS_2H = ['pala']


def set_weapons(state):
    """Shows the pieces in hand or put away. state['roll'] (degrees, optional): the weapon turned in the fist, so
    that a sickle or a hatchet strikes with its edge (hero_lanes.py works it out for the blows)."""
    if 'W_pala' not in bpy.data.objects:
        return
    sword, axe = state.get('sword', 'hand'), state.get('axe', 'back')
    sliding = sword not in ('hand', 'sheath')
    for id_ in WEAPONS_1H + WEAPONS_2H:
        hand = (axe if id_ in WEAPONS_2H else sword) == 'hand'
        e = bpy.data.objects['W_' + id_]
        if 'base' not in e:
            e['base'] = [v for row in e.matrix_basis for v in row]
        b = e['base']
        e.matrix_basis = (Matrix([b[i * 4:i * 4 + 4] for i in range(4)])
                          @ Matrix.Rotation(math.radians(state.get('roll', 0.0)), 4, 'Z'))
        for c in e.children:
            c.hide_render = not hand
        hip = bpy.data.objects.get('W_' + id_ + '_Cinto')
        back = bpy.data.objects.get('W_' + id_ + '_Espalda')
        if hip:
            if 'z' not in hip:
                hip['z'] = hip.location.z
            hip.location.z = hip['z'] + (0.62 * float(sword) if sliding else 0.0)
            for c in hip.children:
                c.hide_render = hand or (back is not None and not sliding)
        if back:
            for c in back.children:
                c.hide_render = hand or (id_ in WEAPONS_1H and sliding)


def sheath_grip(D=None):
    """Armature-space position of the sheathed grip (to put the hand there)."""
    bpy.context.view_layer.update()
    g = bpy.data.objects['Grip_S'].matrix_world.translation
    return RIG.matrix_world.inverted() @ g
