# Barro y Bruma - the hero's war axe (two hands), built on heroe_referencia.blend.
#   ns = {}; exec(open(r"...\tools\blender\hero_armor_build.py", encoding='utf-8').read(), ns)
#   exec(open(r"...\tools\blender\hero_axe_build.py", encoding='utf-8').read(), ns); ns['build_axe']()
# Needs hero_armor_build.py in the same namespace (pal_mat, region, wrap, make, over, Rest, kill).
#
# Objects:
#   Axe           empty on the right hand bone, same frame as the sword: the right hand holds it at the origin,
#                 the haft runs along +Z (left hand towards +Z), the head is at -Z and its edge faces +X.
#   AxeHaft, AxeHead, AxeEdge, AxeWrap, AxeCap        children of Axe (layer 'hacha')
#   AxeBackHold   empty on the upper chest: the same axe hung on the back, over the cloak, head above the right
#   AxeBack       shoulder, edge to his right. Copies <part>_B under AxeBack (layer 'hacha_espalda').
#   X_Correa      leather strap from the right shoulder across the chest to the left hip, deformed by the rig
#                 like the tunic (layer 'hacha_espalda').
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

AXE_PARTS = ['AxeHaft', 'AxeHead', 'AxeEdge', 'AxeWrap', 'AxeCap']

AXE_MATS = {
    'X_Hierro': (['2f3436', '4f5a5c', '7d8584', '9a968c'], 'T_Hoja'),     # iron of the head
    'X_Filo': (['7d8584', '9a968c', 'c4bfb2', 'e6e2d4'], 'T_Hoja'),       # the ground edge, so the head reads
    'X_Asta': (['2a2420', '3d332b', '594a3c', '7a6650'], 'T_Botas'),      # oiled haft, darker than the tunic
    'X_Cuero': (['141210', '2a2420', '3d332b', '594a3c'], 'T_Botas'),     # grip wraps and strap
}

# Head outline in the axe's XZ plane (x = towards the edge, z = along the haft, head at -Z).
EDGE = [(0.200, -0.475), (0.225, -0.430), (0.236, -0.380), (0.231, -0.330), (0.215, -0.287), (0.190, -0.252)]
EDGE_IN = [(0.163, -0.468), (0.188, -0.428), (0.199, -0.380), (0.195, -0.332), (0.180, -0.292), (0.155, -0.258)]
BODY = ([(-0.070, -0.425), (-0.028, -0.448), (0.030, -0.448)] + EDGE_IN +
        [(0.100, -0.278), (0.060, -0.300), (0.030, -0.318), (-0.028, -0.318), (-0.070, -0.336)])

GRIP_L = 0.38          # where the left wrist goes along +Z in two-handed poses (the sword uses 0.13)


def axe_materials():
    for n, (h, base) in AXE_MATS.items():
        pal_mat(n, h, base=base)


def _slab(name, outline, half, mat):
    """A flat piece: the outline (x, z) extruded from y = -half to +half."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, -half, z)) for x, z in outline]
    hi = [bm.verts.new((x, half, z)) for x, z in outline]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, mat)


def _tube(name, z0, z1, r0, r1, mat, sides=8):
    bm = bmesh.new()
    rings = []
    for z, r in ((z0, r0), (z1, r1)):
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), z))
                      for k in range(sides)])
    a, b = rings
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(sides):
        j = (k + 1) % sides
        bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _obj(name, bm, mat):
    kill(name)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(bpy.data.materials[mat])
    return ob


def _merge_tubes(name, parts, mat):
    bm = bmesh.new()
    for p in parts:
        me = bpy.data.meshes.new('_t')
        p.to_mesh(me)
        p.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return _obj(name, bm, mat)


def build_axe_parts(parent):
    haft = _merge_tubes('AxeHaft', [_tube('', -0.470, 0.470, 0.015, 0.017, 'X_Asta')], 'X_Asta')
    wrap = _merge_tubes('AxeWrap', [_tube('', -0.010, 0.150, 0.0195, 0.0195, 'X_Cuero'),
                                    _tube('', 0.330, 0.470, 0.0205, 0.0205, 'X_Cuero')], 'X_Cuero')
    cap = _merge_tubes('AxeCap', [_tube('', 0.465, 0.520, 0.022, 0.019, 'X_Hierro')], 'X_Hierro')
    head = _slab('AxeHead', BODY, 0.011, 'X_Hierro')
    sock = bmesh.new()       # the eye of the head around the haft, thicker than the blade
    me = bpy.data.meshes.new('_s')
    _box(sock, (-0.027, -0.021, -0.452), (0.027, 0.021, -0.314))
    sock.to_mesh(me)
    sock.free()
    bm = bmesh.new()
    bm.from_mesh(head.data)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bm.to_mesh(head.data)
    bm.free()
    edge = _slab('AxeEdge', EDGE + EDGE_IN[::-1], 0.008, 'X_Filo')
    for o in (haft, wrap, cap, head, edge):
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        for p in o.data.polygons:
            p.use_smooth = False
    return [haft, wrap, cap, head, edge]


def _box(bm, a, b):
    vs = [bm.verts.new((x, y, z)) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def _empty(name, parent, bone=None):
    kill(name)
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    if bone:
        e.parent_type = 'BONE'
        e.parent_bone = bone
    e.matrix_parent_inverse = Matrix.Identity(4)
    return e


def bone_tail_rest(bone):
    b = RIG.data.bones[bone]
    return b.matrix_local @ Matrix.Translation((0, b.length, 0))


# --- on the back -----------------------------------------------------------------------------------------
HEAD_AT = Vector((-0.215, 0.0, 1.69))     # middle of the head, above and behind the right shoulder (y set below)
BUTT_AT = Vector((0.150, 0.0, 0.93))      # the butt cap behind the left hip
CLEAR = 0.035                             # metres behind the cloak


def back_frame():
    """Axe frame on the back (armature space, at rest): -Z towards the head, +X the edge (his right, down)."""
    d = (HEAD_AT - BUTT_AT).normalized()            # towards the head
    z = -d
    x = Vector((-1, 0, 0)) - d * Vector((-1, 0, 0)).dot(d)    # in the back's plane, to his right
    x.normalize()
    y = z.cross(x)
    if y.y < 0:      # local Y (the flat of the blade) points back, away from his body
        y = -y
        x = -x
    # head centre is at local z = -0.38: origin = head - 0.38 * (towards head)
    o = HEAD_AT - d * 0.38
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = o
    return M


def fit_behind_cloak(M):
    """Moves the frame back (+Y) until every point of the axe is CLEAR behind the cloak and the hood at rest."""
    tree = bvh_of(['Cloak', 'Hood', 'Body', 'Tunic'])
    need = 0.0
    for z in [-0.47 + 0.05 * k for k in range(21)]:
        for x in (0.0, 0.12, 0.22):
            if x > 0 and not (-0.48 < z < -0.25):
                continue
            p = M @ Vector((x, 0, z))
            hit = tree.ray_cast(Vector((p.x, 2.0, p.z)), Vector((0, -1, 0)), 4.0)[0]
            if hit is not None:
                need = max(need, hit.y + CLEAR - p.y)
    M = M.copy()
    M.translation.y += need
    return M


def build_back(parts):
    hold = _empty('AxeBackHold', RIG, 'upchest')
    for n in ('Cloak', 'ScarfTail'):      # measure against the cloak hanging at rest, not a posed swing
        o = bpy.data.objects[n]
        if 'rest_basis' in o:
            o.matrix_basis = Matrix([o['rest_basis'][i * 4:i * 4 + 4] for i in range(4)])
    with Rest():
        M = fit_behind_cloak(back_frame())
    hold.matrix_basis = bone_tail_rest('upchest').inverted() @ M
    back = _empty('AxeBack', hold)
    back.matrix_basis = Matrix.Identity(4)
    for src in parts:
        kill(src.name + '_B')
        c = src.copy()
        c.name = src.name + '_B'
        bpy.context.scene.collection.objects.link(c)
        c.parent = back
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = src.matrix_basis.copy()
    return M


def build_strap():
    """A 7 cm leather strap (2 pixels: a thinner one vanishes when the render is voted down) on the tunic,
    from the right shoulder (front and back) to the left hip,
    over the torso armour (the doublet stands 2 cm out) and under the hood and the cloak."""
    a = Vector((-0.16, 0, 1.40))
    b = Vector((0.17, 0, 0.94))
    ab = b - a

    def keep(co, gw):
        p = Vector((co.x, 0, co.z))
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + ab * t)).length < 0.09 and -0.1 < t < 1.1
    bm = region('Tunic', keep)
    n = Vector((-ab.z, 0, ab.x)).normalized()      # across the strap, in the front plane
    cut(bm, a + n * 0.036, -n)
    cut(bm, a - n * 0.036, n)
    cut(bm, a, ab.normalized())                     # ends at the shoulder and at the hip
    cut(bm, b, -ab.normalized())
    wrap(bm, bvh_of(['Tunic', 'Body']), 0.026, under=over())
    return make('X_Correa', bm, ['X_Cuero'], 'Tunic', solid=0.005, levels=0)


def build_axe():
    axe_materials()
    sword = bpy.data.objects['Sword']
    axe = _empty('Axe', RIG, 'ha.R')
    axe.matrix_parent_inverse = sword.matrix_parent_inverse.copy()
    axe.matrix_basis = sword.matrix_basis.copy()
    parts = build_axe_parts(axe)
    M = build_back(parts)
    with Rest():
        strap = build_strap()
    return [o.name for o in parts] + ['AxeBackHold', 'AxeBack', strap.name], M
