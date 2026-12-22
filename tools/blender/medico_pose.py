# Barro y Bruma - poses and clips for the plague doctor (art_src/medico_peste/medico_peste.blend).
# The first walk (2026-11-20) lived only in Blender's memory; rebuilt here on 2026-12-22. The hunch is in the mesh
# rest pose, so the base pose is the rest pose.
# Same pose format as the other NPC tools (b, pl, ikR, ikL) plus:
#   skirt  (x, y, z) degrees the coat skirt swings about the waist
#   sash   degrees the sash tail swings (about the armature X axis)
#   vial   True: the Bruma sample vial shows in his left hand
# Load:  g = {}; exec(open(this).read(), g); exec(open('hero_render.py').read(), g)  (then RENDER, npc_sheets)
import bpy, math, os
from mathutils import Matrix, Vector, Euler

RIG = bpy.data.objects['Rig']
ARM = RIG.data
REST = {b.name: b.matrix_local.copy() for b in ARM.bones}
PARENT = {b.name: (b.parent.name if b.parent else None) for b in ARM.bones}
LENGTH = {b.name: b.length for b in ARM.bones}
SCALE = 1.0
SWORD = None


def _depth(n):
    d = 0
    while PARENT[n]:
        n = PARENT[n]
        d += 1
    return d


ORDER = sorted(REST.keys(), key=_depth)


def T(v):
    return Matrix.Translation(Vector(v))


def eul(v):
    return Euler((math.radians(v[0]), math.radians(v[1]), math.radians(v[2])), 'XYZ').to_matrix()


def fk(rot, pl=(0, 0, 0)):
    D = {}
    for n in ORDER:
        p = PARENT[n]
        Dp = D[p] if p else T(pl)
        h = Dp @ REST[n].translation
        R = rot.get(n)
        D[n] = Dp if R is None else T(h) @ R.to_4x4() @ T(-h) @ Dp
    return D


def head(D, n):
    return D[n] @ REST[n].translation


def tail(D, n):
    return D[n] @ (REST[n] @ Vector((0, LENGTH[n], 0)))


def _ccd(rot, pl, chain, end, target, iters=30):
    target = Vector(target)
    for _ in range(iters):
        for n in chain:
            D = fk(rot, pl)
            e = tail(D, end)
            j = head(D, n)
            a, b = e - j, target - j
            if a.length < 1e-5 or b.length < 1e-5:
                continue
            rot[n] = a.rotation_difference(b).to_matrix() @ rot.get(n, Matrix.Identity(3))
        if (tail(fk(rot, pl), end) - target).length < 0.004:
            break


def solve(state):
    rot = {k: eul(v) for k, v in state.get('b', {}).items()}
    pl = state.get('pl', (0, 0, 0))
    if 'ikR' in state:
        _ccd(rot, pl, ['el.R', 'sh.R'], 'wr.R', state['ikR'])
    if 'ikL' in state:
        _ccd(rot, pl, ['el.L', 'sh.L'], 'wr.L', state['ikL'])
    for n in ('ha.R', 'ha.L'):
        if n in state.get('b', {}):
            rot[n] = eul(state['b'][n])
    return rot, pl


def rig_matrix(state, d):
    return Matrix.Rotation(math.radians(45 * d), 4, 'Z') @ Matrix.Diagonal((1.12 * SCALE, SCALE, SCALE, 1))


# ---- pieces that swing on their bone ---------------------------------------------------------------
SWING = {'Skirt': Vector((0, 0, 0.95)), 'SashTail': Vector((0.0, -0.12, 0.95))}
for _n in SWING:
    _o = bpy.data.objects[_n]
    if 'rest_basis' not in _o:
        _o['rest_basis'] = [v for row in _o.matrix_basis for v in row]
BASE = {n: Matrix([bpy.data.objects[n]['rest_basis'][i * 4:i * 4 + 4] for i in range(4)]) for n in SWING}


def swing(name, r):
    o = bpy.data.objects[name]
    R = T(SWING[name]) @ eul(r).to_4x4() @ T(-SWING[name])
    B = REST[o.parent_bone] @ T((0, LENGTH[o.parent_bone], 0)) @ o.matrix_parent_inverse
    o.matrix_basis = B.inverted() @ R @ B @ BASE[name]


# ---- the Bruma sample vial (built once, kept in the .blend) -----------------------------------------
def _toon(name, hexes):
    """A palette material like the others: Diffuse -> Shader to RGB -> BW -> constant ramp -> Emission."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials['M_Lente'].copy()
        m.name = name
    ramp = [n for n in m.node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp
    for e, h in zip(ramp.elements, hexes):
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        e.color = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]
    return m


def ensure_vial():
    if 'Vial' in bpy.data.objects:
        return bpy.data.objects['Vial']
    import bmesh
    glass = _toon('M_Frasco', ['3f3e3b', '6e6c66', '9a968c', 'c4bfb2'])
    brew = _toon('M_Muestra', ['2c2738', '2c2738', '5b5170', '5b5170'])
    cork = _toon('M_Corcho', ['2a2420', '3d332b', '594a3c', '7a6650'])
    me = bpy.data.meshes.new('Vial')
    bm = bmesh.new()
    # body (glass), the violet sample inside, neck and cork; a bit oversized so it reads at 28 px per metre
    k = 1.3
    for r1, r2, z0, z1, mat in ((0.034, 0.034, 0.0, 0.03, 1), (0.036, 0.036, 0.03, 0.095, 1),
                                (0.036, 0.016, 0.095, 0.115, 0), (0.016, 0.016, 0.115, 0.14, 0),
                                (0.018, 0.018, 0.14, 0.165, 2)):
        r1, r2, z0, z1 = r1 * k, r2 * k, z0 * k, z1 * k
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r1, radius2=r2, depth=z1 - z0)
        for v in res['verts']:
            v.co.z += (z0 + z1) / 2
        for f in {f for v in res['verts'] for f in v.link_faces}:
            f.material_index = mat
    bm.to_mesh(me)
    bm.free()
    me.materials.append(glass)
    me.materials.append(brew)
    me.materials.append(cork)
    o = bpy.data.objects.new('Vial', me)
    RIG.users_collection[0].objects.link(o)
    o.parent = RIG
    o.parent_type = 'BONE'
    o.parent_bone = 'ha.L'
    bpy.context.view_layer.update()
    # in the fist, upright, at rest pose
    hand = RIG.matrix_world @ ((ARM.bones['ha.L'].head_local + ARM.bones['ha.L'].tail_local) * 0.5)
    o.matrix_world = Matrix.Translation(hand + Vector((0, -0.01, -0.06)))
    return o


# ---- pose ------------------------------------------------------------------------------------------
def apply(state, d=0):
    for pb in RIG.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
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
    swing('Skirt', state.get('skirt', (0, 0, 0)))
    swing('SashTail', (state.get('sash', 0.0), 0, 0))
    v = ensure_vial()
    v.hide_render = not state.get('vial', False)
    bpy.context.view_layer.update()
    return D


# ---- clips -----------------------------------------------------------------------------------------
HAND_R = (-0.27, -0.10, 0.99)       # rest wrist (tail of wr.R): the cane hand
HAND_L = (0.14, -0.17, 1.10)


def body(breathe=0.0, headx=0, heady=0, headz=0, lean=0.0, roll=0.0, legs=None):
    b = {'waist': (lean * 0.5, roll * 0.5, 0), 'chest': (lean * 0.5 - 1.5 * breathe, roll * 0.3, 0),
         'upchest': (-1.0 * breathe, 0, 0), 'neck': (headx * 0.4, heady * 0.4, headz * 0.4),
         'head': (headx * 0.6, heady * 0.6, headz * 0.6)}
    if legs:
        b.update(legs)
    return b


def st(b, ikR=HAND_R, ikL=HAND_L, skirt=(0, 0, 0), sash=0.0, pl=(0, 0, 0), vial=False):
    return {'b': b, 'ikR': ikR, 'ikL': ikL, 'skirt': skirt, 'sash': sash, 'pl': pl, 'vial': vial}


# idle: slow breath; the beak dips and turns a little, like a bird watching (6 frames)
IDLE = [st(body(breathe=br, headx=hx, heady=hy, headz=hz), sash=sa, pl=(0, 0, 0.003 * br))
        for br, hx, hy, hz, sa in ((-1, 0, 0, 0, 0), (-0.3, 2, 3, 4, 2), (0.6, 3, 5, 6, 3), (1, 2, 4, 4, 2),
                                   (0.4, 0, 0, -2, 0), (-0.6, -1, -2, -3, -2))]


def _walk(i, n=8):
    """Slow and tired: 24 degree stride, the cane moves with the opposite (left) leg, the skirt turns 4 degrees."""
    p = i / n
    q = (p + 0.5) % 1.0
    legs = {}
    for side, ph in (('R', p), ('L', q)):
        fwd = 12 * math.cos(2 * math.pi * ph)
        bend = 6 + 22 * max(0.0, math.sin(2 * math.pi * ph))
        legs['kn.' + side] = (-fwd, 0, 0)
        legs['an.' + side] = (bend, 0, 0)
    # cane planted while the left leg pushes back (q 0 -> 0.5), lifted and brought forward after
    if q < 0.5:
        s = q / 0.5
        hy, hz = -0.16 + 0.2 * s, 0.0
    else:
        s = (q - 0.5) / 0.5
        hy, hz = 0.04 - 0.2 * s, 0.05 * math.sin(math.pi * s)
    hand = (HAND_R[0], HAND_R[1] + hy, HAND_R[2] + hz)
    bob = 0.012 * math.cos(4 * math.pi * p) - 0.012
    roll = 3 * math.cos(2 * math.pi * p)
    return st(body(lean=3, roll=roll, headz=-roll, legs=legs), ikR=hand,
              ikL=(HAND_L[0], HAND_L[1] - 0.05 * math.cos(2 * math.pi * p), HAND_L[2]),
              skirt=(-4 * math.cos(2 * math.pi * p), 0, 4 * math.sin(2 * math.pi * p)),
              sash=10 * math.sin(2 * math.pi * p + 0.6), pl=(0, 0, bob))


WALK = [_walk(i) for i in range(8)]

# examinar (ambient): takes a sample of Bruma from his coat and studies it against the light (8 frames)
EXAMINAR = [
    st(body()),
    st(body(headx=6, lean=2), ikL=(0.19, -0.1, 0.98)),
    st(body(headx=2, lean=1), ikL=(0.12, -0.26, 1.18), vial=True),
    st(body(headx=-6, heady=8, headz=8), ikL=(0.2, -0.3, 1.42), vial=True),
    st(body(headx=-8, heady=14, headz=12), ikL=(0.22, -0.32, 1.46), vial=True, sash=2),
    st(body(headx=-6, heady=-6, headz=8), ikL=(0.18, -0.33, 1.44), vial=True, sash=-2),
    st(body(headx=0, heady=4), ikL=(0.12, -0.26, 1.18), vial=True),
    st(body(headx=4, lean=1), ikL=(0.19, -0.1, 0.98)),
]

# saludo (greeting): a slow, stiff bow with the left hand to the chest; ends back at rest (6 frames)
SALUDO = [
    st(body()),
    st(body(headx=8, lean=4), ikL=(0.08, -0.22, 1.2)),
    st(body(headx=16, lean=10, breathe=0.3), ikL=(0.04, -0.25, 1.24), skirt=(3, 0, 0)),
    st(body(headx=18, lean=12), ikL=(0.04, -0.25, 1.24), skirt=(3, 0, 0)),
    st(body(headx=6, lean=4), ikL=(0.1, -0.2, 1.16)),
    st(body()),
]

CLIPS = {'idle': IDLE, 'walk': WALK, 'examinar': EXAMINAR, 'saludo': SALUDO}
RENDER_DIR = os.path.join(os.path.dirname(bpy.data.filepath), 'render')
