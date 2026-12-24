# Barro y Bruma - the crow that comes down to the bodies (CrowFlock in Unity): model, poses and sheets.
# A small low-poly crow on a hierarchy of empties (no armature: it only needs to bob, peck and flap), drawn in the
# palette with the same 4-tone ramp materials as the NPCs and rendered by npc_sheets in 8 views.
#   1. open any NPC/enemy .blend for its camera, sun and render settings (sabueso.blend)
#   2. g = {}; exec(open(TB + 'cuervo_build.py').read(), g); g['build']()      -> saves art_src/cuervo/cuervo.blend
#   3. g['sheets_start']() ... when driver_namespace['SHEET_JOB']['done']: g['sheets_write']()
# Clips: idle (4, looks about), peck (4), fly (4, one wing beat).
import bpy, bmesh, math, os
from mathutils import Matrix, Vector, Euler

ROOT = r"C:/Users/franc/Documents/PixelGame/BrumaPx"
TB = ROOT + "/tools/blender/"
CU_SRC = ROOT + "/art_src/cuervo"
CU_UNITY = ROOT + "/Assets/Characters/Cuervo"
SCALE = 1.25            # a little bigger than life so it still reads at 28 px a metre

KEEP_TYPES = {'CAMERA', 'LIGHT'}


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def pal_mat(name, hexes):
    """The NPC material: diffuse light -> grey -> 4 constant palette steps, emitted."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    em = nt.nodes.new('ShaderNodeEmission')
    r = ramp.color_ramp
    r.interpolation = 'CONSTANT'
    while len(r.elements) < 4:
        r.elements.new(0.5)
    for e, pos, h in zip(r.elements, (0.0, 0.16, 0.4, 0.72), hexes):
        e.position = pos
        e.color = _lin(h)
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs[0], bw.inputs[0])
    nt.links.new(bw.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def _empty(name, parent, loc):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.empty_display_size = 0.03
    return o


def _mesh(name, bm, mat, parent, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    me.materials.append(bpy.data.materials[mat])
    return o


def _ellipsoid(bm, c, r, segs=12, rings=8, rot=None):
    m = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in m['verts']:
        p = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
        if rot is not None:
            p = rot @ p
        v.co = p + Vector(c)


def _slab(bm, outline, thick):
    """A flat polygon in the XY plane (a wing, a tail) with some thickness."""
    top = [bm.verts.new((x, y, thick * 0.5)) for x, y in outline]
    bot = [bm.verts.new((x, y, -thick * 0.5)) for x, y in outline]
    bm.faces.new(top)
    bm.faces.new(bot[::-1])
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top[i], top[j], bot[j], bot[i]))


def _tube(bm, a, b, r, sides=5):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    ra = [bm.verts.new(a + (u * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)]
    rb = [bm.verts.new(b + (u * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)]
    for k in range(sides):
        bm.faces.new((ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k]))


WING = [(0.0, -0.02), (0.1, -0.035), (0.2, -0.035), (0.3, -0.02), (0.38, 0.01), (0.46, 0.06), (0.45, 0.10),
        (0.41, 0.09), (0.40, 0.13), (0.35, 0.11), (0.33, 0.145), (0.28, 0.12), (0.25, 0.14), (0.2, 0.12),
        (0.1, 0.12), (0.0, 0.1)]


def build():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type not in KEEP_TYPES:
            bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    pal_mat('CU_Pluma', ['141210', '141210', '2f3436', '3f3e3b'])        # black, a slate sheen where lit
    pal_mat('CU_Ala', ['141210', '2f3436', '3f3e3b', '4f5a5c'])          # wing tops catch a little more
    pal_mat('CU_Pico', ['141210', '2a2420', '3f3e3b', '6e6c66'])         # beak and legs

    rig = _empty('Rig', None, (0, 0, 0))
    torso = _empty('CU_Torso', rig, (0, 0, 0.13))
    neck = _empty('CU_Cuello', torso, (0, -0.10, 0.07))
    sh_l = _empty('CU_Hombro.L', torso, (0.058, -0.06, 0.05))
    sh_r = _empty('CU_Hombro.R', torso, (-0.058, -0.06, 0.05))
    tailp = _empty('CU_ColaP', torso, (0, 0.10, 0.0))

    bm = bmesh.new()
    _ellipsoid(bm, (0, -0.005, 0.01), (0.062, 0.125, 0.066), 14, 10, Euler((math.radians(-8), 0, 0)).to_matrix())
    _mesh('CU_Cuerpo', bm, 'CU_Pluma', torso)

    bm = bmesh.new()
    _ellipsoid(bm, (0, -0.03, 0.035), (0.04, 0.05, 0.043), 12, 8)
    # throat feathers: a small shaggy bulge under the beak
    _ellipsoid(bm, (0, -0.045, 0.005), (0.03, 0.03, 0.022), 8, 6)
    _mesh('CU_Cabeza', bm, 'CU_Pluma', neck)

    bm = bmesh.new()
    base = [(-0.013, -0.068, 0.045), (0.013, -0.068, 0.045), (0.011, -0.068, 0.022), (-0.011, -0.068, 0.022)]
    bv = [bm.verts.new(p) for p in base]
    tip = bm.verts.new((0, -0.135, 0.026))
    for i in range(4):
        bm.faces.new((bv[i], bv[(i + 1) % 4], tip))
    bm.faces.new(bv[::-1])
    _mesh('CU_Pico', bm, 'CU_Pico', neck, smooth=False)

    bm = bmesh.new()
    _slab(bm, [(-0.026, 0.0), (0.026, 0.0), (0.05, 0.15), (0.0, 0.165), (-0.05, 0.15)], 0.012)
    o = _mesh('CU_Cola', bm, 'CU_Pluma', tailp, smooth=False)

    for side, sh in ((1, sh_l), (-1, sh_r)):
        bm = bmesh.new()
        _slab(bm, [(x * side, y) for x, y in (WING if side > 0 else WING[::-1])], 0.012)
        _mesh('CU_Ala.' + ('L' if side > 0 else 'R'), bm, 'CU_Ala', sh, smooth=False)

    bm = bmesh.new()
    for s in (1, -1):
        _tube(bm, (0.022 * s, -0.005, 0.085), (0.026 * s, -0.012, 0.004), 0.006, 4)
        for dx, dy in ((0.0, -0.05), (0.018 * s, -0.035), (-0.012 * s, -0.04), (0.0, 0.03)):
            _tube(bm, (0.026 * s, -0.012, 0.004), (0.026 * s + dx, -0.012 + dy, 0.002), 0.004, 4)
    _mesh('CU_Patas', bm, 'CU_Pico', rig, smooth=False)

    os.makedirs(CU_SRC, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=CU_SRC + '/cuervo.blend')
    return 'ok'


# ---------------------------------------------------------------------------------------------- poses
def _o(n):
    return bpy.data.objects[n]


def _fold(side):
    """Wing pivot rotation that lays the wing along the body side, tips crossing over the tail."""
    if side > 0:
        m = Matrix.Rotation(math.radians(-90), 3, 'Y') @ Matrix.Rotation(math.radians(90), 3, 'Z')
    else:
        m = Matrix.Rotation(math.radians(90), 3, 'Y') @ Matrix.Rotation(math.radians(-90), 3, 'Z')
    return Matrix.Rotation(math.radians(10), 3, 'X') @ Matrix.Rotation(math.radians(-4 * side), 3, 'Z') @ m


def _set(o, rot3, scale=1.0):
    loc = o.location.copy()
    o.matrix_basis = Matrix.Translation(loc) @ rot3.to_4x4() @ Matrix.Diagonal((scale, scale, scale, 1.0))


def apply(state, d=0):
    """state: pitch (torso, deg, + nose up), neck (pitch, + up; yaw), wings ('fold' or flap angle deg, + up),
    legs (bool), tail (deg, + tip down), lift (m)."""
    rig = _o('Rig')
    rig.matrix_world = (Matrix.Rotation(math.radians(45 * d), 4, 'Z') @ Matrix.Translation((0, 0, state.get('lift', 0.0)))
                        @ Matrix.Diagonal((1.14 * SCALE, SCALE, SCALE, 1.0)))
    # + pitch lifts the front (the crow faces -Y, so that is a negative turn about X)
    _set(_o('CU_Torso'), Matrix.Rotation(math.radians(-state.get('pitch', 18)), 3, 'X'))
    npitch, nyaw = state.get('neck', (0, 0))
    _set(_o('CU_Cuello'), Matrix.Rotation(math.radians(nyaw), 3, 'Z') @ Matrix.Rotation(math.radians(-npitch), 3, 'X'))
    _set(_o('CU_ColaP'), Matrix.Rotation(math.radians(-state.get('tail', 0)), 3, 'X'))
    w = state.get('wings', 'fold')
    for side, n in ((1, 'CU_Hombro.L'), (-1, 'CU_Hombro.R')):
        if w == 'fold':
            _set(_o(n), _fold(side), 0.56)
        else:
            a = float(w)
            # flap about the body axis, the tips sweeping back a little on the down beat
            sweep = Matrix.Rotation(math.radians(-side * (8 if a < 0 else 0)), 3, 'Z')
            _set(_o(n), Matrix.Rotation(math.radians(-a * side), 3, 'Y') @ sweep)
    legs = state.get('legs', True)
    _o('CU_Patas').hide_render = not legs
    bpy.context.view_layer.update()


IDLE = [dict(pitch=18, neck=(5, 0)), dict(pitch=18, neck=(8, 28)), dict(pitch=17, neck=(3, 30)),
        dict(pitch=18, neck=(6, -22))]
PECK = [dict(pitch=12, neck=(0, 0)), dict(pitch=-8, neck=(-40, 0), tail=5), dict(pitch=-22, neck=(-70, 0), tail=14),
        dict(pitch=-6, neck=(-30, 0), tail=4)]
FLY = [dict(pitch=0, neck=(10, 0), wings=62, legs=False, tail=-2, lift=0.02),
       dict(pitch=2, neck=(8, 0), wings=18, legs=False, tail=0, lift=0.03),
       dict(pitch=4, neck=(6, 0), wings=-38, legs=False, tail=2, lift=0.04),
       dict(pitch=2, neck=(8, 0), wings=8, legs=False, tail=0, lift=0.03)]
CLIPS = {'idle': IDLE, 'peck': PECK, 'fly': FLY}


# ---------------------------------------------------------------------------------------------- sheets
def _ns():
    g = globals()
    if 'render_frame' not in g:
        exec(open(TB + 'hero_render.py', encoding='utf-8').read(), g)
        exec(open(TB + 'npc_sheets.py', encoding='utf-8').read(), g)
    g["RENDER"] = CU_SRC + '/render'
    os.makedirs(g['RENDER'], exist_ok=True)
    return g


def sheets_start():
    g = _ns()
    return g['start'](g)


def sheets_write():
    g = _ns()
    return g["sheets"](g, CU_UNITY)
