# Barro y Bruma - the 8 armour pieces of the hero, built on heroe_referencia.blend. Each piece is its own object
# (A_<Id>), deformed by the rig like the tunic, and is a layer of its own in hero_layers.py.
#   exec(open(r"...\tools\blender\hero_armor_build.py", encoding='utf-8').read(), ns); ns['build_all']()
# Everything is authored in ARMATURE space with the rig at rest (the hero faces -Y).
#
# How a piece is made: a region of the body (or of the tunic) at rest is pushed out along its normals past
# every piece of base clothing under it (rays against the tunic, gloves, boots and body), plus a margin; clean
# cuts with planes; the weights come from the body or the tunic (data transfer), so it bends like them.
# Hood, cloak, scarf and belt are left out of the rays: they go over the armour.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

RIG = bpy.data.objects['Rig']

# pieces: object name -> (item id, slot). The item id is the ArmorDef id in Unity.
PIECES = {
    'A_CapuchaCuero': ('capucha_cuero', 'cabeza'),
    'A_CofiaMalla': ('cofia_malla', 'cabeza'),
    'A_JubonCuero': ('jubon_cuero', 'torso'),
    'A_CotaMalla': ('cota_malla', 'torso'),
    'A_MangasCuero': ('mangas_cuero', 'brazos'),
    'A_MangasMalla': ('mangas_malla', 'brazos'),
    'A_PolainasCuero': ('polainas_cuero', 'piernas'),
    'A_GrebasMalla': ('grebas_malla', 'piernas'),
}

ROW = 0.07          # metres between two rows of mail (two final pixels)

MATS = {
    'A_Cuero': ['2a2420', '3d332b', '594a3c', '7a6650'],
    'A_CueroOscuro': ['141210', '2a2420', '3d332b', '594a3c'],
    'A_Malla': ['2f3436', '4f5a5c', '7d8584', '9a968c'],
    'A_Hierro': ['2f3436', '4f5a5c', '7d8584', 'c4bfb2'],
    # the head pieces sit in the shadow of the hood: one step lighter, or they vanish against the dark face
    'A_MallaCabeza': ['4f5a5c', '7d8584', '9a968c', 'c4bfb2'],
    'A_CueroCabeza': ['3d332b', '594a3c', '7a6650', '9c8a70'],
}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def pal_mat(name, hexes, base='T_Botas'):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[base].copy()
        m.name = name
    r = [n for n in m.node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp
    for e, h in zip(r.elements, hexes):
        e.color = lin(h)
    return m


def materials():
    for n, h in MATS.items():
        pal_mat(n, h)
    for n in ('A_Malla', 'A_MallaCabeza'):
        add_rows(bpy.data.materials[n])


def add_rows(m):
    """Mail: every other row a little darker, so the links read as rows of rings."""
    nt = m.node_tree
    if 'Fila' not in nt.nodes:
        bw = [n for n in nt.nodes if n.type == 'RGBTOBW'][0]
        ramp = [n for n in nt.nodes if n.type == 'VALTORGB'][0]
        at = nt.nodes.new('ShaderNodeAttribute'); at.name = 'Fila'; at.attribute_name = 'fila'
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.name = 'FilaFuerza'
        mul.inputs[1].default_value = 0.16
        sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'
        nt.links.new(at.outputs['Fac'], fr.inputs[0])
        nt.links.new(fr.outputs[0], gt.inputs[0])
        nt.links.new(gt.outputs[0], mul.inputs[0])
        nt.links.new(bw.outputs[0], sub.inputs[0])
        nt.links.new(mul.outputs[0], sub.inputs[1])
        nt.links.new(sub.outputs[0], ramp.inputs['Fac'])


def kill(name):
    o = bpy.data.objects.get(name)
    if o:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)


class Rest:
    """Puts the rig at rest (world identity, rest pose) while building, and back afterwards."""
    def __enter__(self):
        self.mw = RIG.matrix_world.copy()
        self.pp = RIG.data.pose_position
        RIG.matrix_world = Matrix.Identity(4)
        RIG.data.pose_position = 'REST'
        bpy.context.view_layer.update()
        return self

    def __exit__(self, *a):
        RIG.matrix_world = self.mw
        RIG.data.pose_position = self.pp
        bpy.context.view_layer.update()


def rest_mesh(name, subsurf=False):
    """Evaluated mesh of a base object at rest, in rig space (the rig sits at identity while building)."""
    o = bpy.data.objects[name]
    subs = [m for m in o.modifiers if m.type == 'SUBSURF']
    keep = [m.show_viewport for m in subs]
    for m in subs:
        m.show_viewport = subsurf
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    for m, k in zip(subs, keep):
        m.show_viewport = k
    return me


def bvh_of(names):
    bm = bmesh.new()
    for n in names:
        me = rest_mesh(n, subsurf=True)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    bm.normal_update()
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def region(src, keep, subsurf=True):
    """bmesh of the faces of a base object whose vertices all pass keep(co, groups: {name: weight}).
    With subsurf the source is taken smoothed (dense enough to cut cleanly)."""
    me = rest_mesh(src, subsurf=subsurf)
    o = bpy.data.objects[src]
    names = [g.name for g in o.vertex_groups]
    ok = []
    for v in me.vertices:
        gw = {names[g.group]: g.weight for g in v.groups}
        ok.append(keep(v.co, gw))
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bm.verts.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(ok[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update()
    return bm


def dominant(gw):
    return max(gw.items(), key=lambda t: t[1])[0] if gw else ''


def wrap(bm, tree, margin, reach=0.06, start=0.004, passes=3, under=None, gap=0.006):
    """Pushes every vertex out along its normal past the base layers that wrap the same limb: it follows the
    ray through surfaces that face the same way (cloth around this part) and stops at the first one that faces
    back (another part of the body, an arm against the torso). Then smooths, so the shell has no lumps."""
    bm.normal_update()
    moved = []
    for v in bm.verts:
        n = v.normal.normalized()
        o = v.co - n * start
        far = 0.0
        pos = o
        left = reach + start
        while left > 0:
            hit, hn, _, _ = tree.ray_cast(pos, n, left)
            if hit is None or hn.dot(n) < 0.25:
                break
            far = max(far, (hit - o).length - start)
            step = (hit - pos).length + 0.001
            pos = hit + n * 0.001
            left -= step
        off = max(far, 0.0) + margin
        if under is not None:      # stay under this layer (the red hood) wherever it is above us
            hit, _, _, d = under.ray_cast(v.co - n * start, n, off + start + 0.02)
            if hit is not None:
                off = max(min(off, d - start - gap), max(far, 0.0) + 0.002)
        moved.append(v.co + n * off)
    for v, p in zip(bm.verts, moved):
        v.co = p
    if passes:
        smooth(bm, passes, 0.5)


def cut(bm, co, no):
    """Cuts with a plane and keeps the side the normal points to."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_inner=True)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')


def smooth(bm, times=2, f=0.5):
    for _ in range(times):
        bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=f, use_axis_x=True, use_axis_y=True, use_axis_z=True)


def set_rows(bm, fn):
    """Float attribute 'fila' (rows of mail) per vertex: fn(co) in metres, divided by ROW."""
    lay = bm.verts.layers.float.get('fila') or bm.verts.layers.float.new('fila')
    for v in bm.verts:
        v[lay] = fn(v.co) / ROW


def make(name, bm, mats, weights_from, solid=0.006, levels=1, mat_of=None):
    """Object from bm (rig space), parented to the rig, weights copied from weights_from, rig deformed."""
    kill(name)
    me = bpy.data.meshes.new(name)
    if mat_of:
        for f in bm.faces:
            f.material_index = mat_of(f)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob.parent = RIG
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    src = bpy.data.objects[weights_from]
    for g in src.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    # weights from the source at rest (evaluated, so the body's skin counts)
    tmp_me = rest_mesh(weights_from, subsurf=True)
    tmp = bpy.data.objects.new('_W_' + name, tmp_me)
    bpy.context.scene.collection.objects.link(tmp)
    for g in src.vertex_groups:
        tmp.vertex_groups.new(name=g.name)
    dt = ob.modifiers.new('Pesos', 'DATA_TRANSFER')
    dt.object = tmp
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src = 'ALL'
    dt.layers_vgroup_select_dst = 'NAME'
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.datalayout_transfer(modifier='Pesos')
        bpy.ops.object.modifier_apply(modifier='Pesos')
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(tmp_me)
    if solid:
        s = ob.modifiers.new('Grosor', 'SOLIDIFY')
        s.thickness = solid
        s.offset = 1.0
        s.use_rim = True
    if levels:
        ob.modifiers.new('Suave', 'SUBSURF').levels = levels
        ob.modifiers[-1].render_levels = levels
    a = ob.modifiers.new('Armature', 'ARMATURE')
    a.object = RIG
    return ob


TORSO = ('pelvis', 'waist', 'chest', 'upchest', 'neck')
_OVER = {}


def over():
    """What goes over every armour piece: the red hood and the cloak (the pieces stay under them)."""
    if 'tree' not in _OVER:
        _OVER['tree'] = bvh_of(['Hood', 'Cloak'])
    return _OVER['tree']
FRONT = -1.0                         # the hero faces -Y


def bone_pt(name, t):
    b = RIG.data.bones[name]
    return b.head_local.lerp(b.tail_local, t)


def bone_dir(name):
    b = RIG.data.bones[name]
    return (b.tail_local - b.head_local).normalized()


# ---------------------------------------------------------------------------------------------- torso
def build_cota():
    """Mail hauberk: the tunic's shape a little out, short sleeves, hem to mid-thigh with slits front and back."""
    bm = region('Tunic', lambda co, gw: True)
    wrap(bm, bvh_of(['Tunic', 'Body']), 0.009, under=over())
    # slits in the hem, front and back
    drop = [f for f in bm.faces if abs(f.calc_center_median().x) < 0.035 and f.calc_center_median().z < 0.80]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    set_rows(bm, lambda co: co.z)
    return make('A_CotaMalla', bm, ['A_Malla'], 'Tunic')


def build_jubon():
    """Leather doublet: from the shoulders to the hips over the tunic, no sleeves, chest doubled, a dark closure."""
    bm = region('Tunic', lambda co, gw: abs(co.x) < 0.2)
    cut(bm, Vector((0, 0, 0.90)), Vector((0, 0, 1)))
    cut(bm, Vector((-0.175, 0, 0)), Vector((1, 0, 0)))        # armholes: the sleeves of the tunic stay out
    cut(bm, Vector((0.175, 0, 0)), Vector((-1, 0, 0)))
    wrap(bm, bvh_of(['Tunic', 'Body']), 0.012, under=over())
    for v in bm.verts:                         # double leather on the chest: a little further out
        if v.co.y * FRONT > 0.02 and 1.10 < v.co.z < 1.34:
            k = min(1.0, (v.co.z - 1.10) / 0.06) * min(1.0, (1.34 - v.co.z) / 0.06)
            v.co += Vector((0, FRONT * 0.008 * k, 0))
    return make('A_JubonCuero', bm, ['A_Cuero', 'A_CueroOscuro'], 'Tunic',
                mat_of=lambda f: 1 if (abs(f.calc_center_median().x) < 0.022 and f.calc_center_median().y * FRONT > 0)
                or f.calc_center_median().z < 0.93 else 0)


# ---------------------------------------------------------------------------------------------- arms
ARM_GROUPS = ('sh.R', 'el.R', 'wr.R', 'ha.R', 'sh.L', 'el.L', 'wr.L', 'ha.L')


def arm_region():
    """Both arms of the body from the shoulder joint to the wrist (cut across each bone)."""
    bm = region('Body', lambda co, gw: dominant(gw) in ARM_GROUPS and abs(co.x) > 0.12)
    for s in ('R', 'L'):
        sx = -1 if s == 'R' else 1
        # shoulder: keep what is further out than the joint (a plane across the upper arm, near its top)
        co = bone_pt('el.' + s, 0.0)
        side = [v for v in bm.verts if v.co.x * sx > 0]
        n = (bone_pt('el.' + s, 1.0) - co).normalized()
        cut_side(bm, co - n * 0.03, n, sx)
        # wrist: keep what is above the hand
        co = bone_pt('wr.' + s, 0.95)
        cut_side(bm, co, -bone_dir('wr.' + s), sx)
    return bm


def cut_side(bm, co, no, sx):
    """Like cut() but only for the vertices of one side (x sign sx): the other arm is left alone."""
    geom = [v for v in bm.verts if v.co.x * sx > 0.05]
    edges = [e for e in bm.edges if all(v.co.x * sx > 0.05 for v in e.verts)]
    faces = [f for f in bm.faces if all(v.co.x * sx > 0.05 for v in f.verts)]
    res = bmesh.ops.bisect_plane(bm, geom=geom + edges + faces, plane_co=co, plane_no=no, clear_inner=False)
    drop = [f for f in bm.faces if all(v.co.x * sx > 0.05 for v in f.verts)
            and (f.calc_center_median() - co).dot(no) < 0]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')


def forearm_t(co, s):
    """0 at the elbow, 1 at the wrist, along the forearm bone."""
    a, b = bone_pt('wr.' + s, 0.0), bone_pt('wr.' + s, 1.0)
    return (co - a).dot(b - a) / (b - a).length_squared


def build_mangas_cuero():
    """Leather sleeves tied down to the wrist: three dark ties on the forearm, one above the elbow."""
    bm = arm_region()
    wrap(bm, bvh_of(['Tunic', 'Gloves', 'Body']), 0.010, under=over())

    def m(f):
        c = f.calc_center_median()
        s = 'R' if c.x < 0 else 'L'
        t = forearm_t(c, s)
        ties = any(abs(t - k) < 0.055 for k in (0.30, 0.58, 0.86))
        above = abs(c.z - (bone_pt('el.' + s, 0.80).z)) < 0.018
        return 1 if ties or above else 0
    return make('A_MangasCuero', bm, ['A_Cuero', 'A_CueroOscuro'], 'Body', mat_of=m)


def build_mangas_malla():
    """Mail sleeves from the shoulder to the wrist, with a leather cuff."""
    bm = arm_region()
    wrap(bm, bvh_of(['Tunic', 'Gloves', 'Body']), 0.008, under=over())
    set_rows(bm, lambda co: co.z)

    def m(f):
        c = f.calc_center_median()
        return 1 if forearm_t(c, 'R' if c.x < 0 else 'L') > 0.80 else 0
    return make('A_MangasMalla', bm, ['A_Malla', 'A_CueroOscuro'], 'Body', mat_of=m)


# ---------------------------------------------------------------------------------------------- legs
LEG_GROUPS = ('hip.R', 'kn.R', 'an.R', 'hip.L', 'kn.L', 'an.L')


def leg_region(top=0.86, bottom=0.10):
    bm = region('Body', lambda co, gw: dominant(gw) in LEG_GROUPS and co.z < top + 0.04)
    cut(bm, Vector((0, 0, top)), Vector((0, 0, -1)))
    cut(bm, Vector((0, 0, bottom)), Vector((0, 0, 1)))
    return bm


def build_polainas():
    """Leather gaiters from the thigh to the ankle, over the boot shafts, held by straps."""
    bm = leg_region(0.84, 0.10)
    wrap(bm, bvh_of(['Body', 'Boots']), 0.010, under=over())
    straps = (0.17, 0.27, 0.37, 0.56, 0.74)
    return make('A_PolainasCuero', bm, ['A_Cuero', 'A_CueroOscuro'], 'Body',
                mat_of=lambda f: 1 if any(abs(f.calc_center_median().z - k) < 0.016 for k in straps) else 0)


def build_grebas():
    """Mail chausses from the thigh down into the boots, with an iron knee cop on each knee."""
    bm = leg_region(0.84, 0.30)
    wrap(bm, bvh_of(['Body']), 0.008, under=over())
    set_rows(bm, lambda co: co.z)
    lay = bm.verts.layers.float.get('fila')
    # knee cops: a shallow dome in front of each knee
    for s in ('R', 'L'):
        c = bone_pt('kn.' + s, 1.0)
        r = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
        for v in r['verts']:
            v.co = Vector((c.x + v.co.x * 0.050, c.y - 0.055 + v.co.y * 0.028, c.z + 0.01 + v.co.z * 0.055))
            v[lay] = 0.0
        for f in {f for v in r['verts'] for f in v.link_faces}:
            f.material_index = 1
    return make('A_GrebasMalla', bm, ['A_Malla', 'A_Hierro'], 'Body',
                mat_of=lambda f: f.material_index)


# ---------------------------------------------------------------------------------------------- head
HEAD_GROUPS = ('head', 'crown', 'neck', 'upchest')


def head_region():
    bm = region('Body', lambda co, gw: dominant(gw) in HEAD_GROUPS and co.z > 1.30 and abs(co.x) < 0.13)
    cut(bm, Vector((0, 0, 1.32)), Vector((0, 0, 1)))
    return bm


def face_hole(bm, top=1.596, chin=1.515, half=0.060):
    """Opens the face: an oval around eyes, nose and mouth. The hood shows the face from about z 1.49 to 1.60
    and 0.115 to each side, so what is left of the piece frames the face inside the hood: brow, cheeks, chin."""
    cz, hz = (top + chin) / 2, (top - chin) / 2
    drop = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y * FRONT > 0.02 and ((c.x / half) ** 2 + ((c.z - cz) / hz) ** 2) < 1.0:
            drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context='FACES')


def mantle(margin):
    """The shoulder cape of a coif: from the neck over the shoulders, down below the edge of the red hood
    (about z 1.27) so it shows on the chest and the shoulders. Made from the top of the tunic, pushed out past
    the torso armour (cota 0.009, doublet up to 0.02), still under the hood."""
    bm = region('Tunic', lambda co, gw: co.z > 1.14 and abs(co.x) < 0.24)
    cut(bm, Vector((0, 0, 1.20)), Vector((0, 0, 1)))
    cut(bm, Vector((-0.215, 0, 0)), Vector((1, 0, 0)))
    cut(bm, Vector((0.215, 0, 0)), Vector((-1, 0, 0)))
    wrap(bm, bvh_of(['Tunic', 'Body']), margin, under=over())
    for v in bm.verts:                  # a ragged, rounded hem: lower in front and at the back than at the sides
        if v.co.z < 1.26:
            k = abs(v.co.x) / 0.215
            v.co.z = max(v.co.z, 1.205 + 0.04 * k * k)
    return bm


def merge(a, b):
    me = bpy.data.meshes.new('_tmp')
    b.to_mesh(me)
    b.free()
    a.from_mesh(me)
    bpy.data.meshes.remove(me)
    return a


def build_cofia():
    """Mail coif under the hood: it frames the face, covers the neck and falls over the shoulders."""
    bm = head_region()
    wrap(bm, bvh_of(['Body']), 0.012, under=over())
    face_hole(bm)
    bm = merge(bm, mantle(0.03))
    set_rows(bm, lambda co: co.z)
    return make('A_CofiaMalla', bm, ['A_MallaCabeza', 'A_Malla'], 'Body',
                mat_of=lambda f: 0 if f.calc_center_median().z > 1.40 else 1)


def build_capucha():
    """Leather hood under the red one, closed up to the neck, with a short leather cape over the shoulders
    and a dark strap across the throat."""
    bm = head_region()
    wrap(bm, bvh_of(['Body']), 0.014, under=over())
    face_hole(bm, top=1.598, chin=1.52, half=0.058)
    bm = merge(bm, mantle(0.032))

    def m(f):
        c = f.calc_center_median()
        if c.y * FRONT > 0.0 and 1.43 < c.z < 1.465:
            return 2                                   # strap across the throat
        if c.z < 1.225:
            return 2                                   # dark rolled hem of the cape
        return 0 if c.z > 1.40 else 1
    return make('A_CapuchaCuero', bm, ['A_CueroCabeza', 'A_Cuero', 'A_CueroOscuro'], 'Body', mat_of=m)


def build_all():
    _OVER.clear()
    materials()
    with Rest():
        made = [build_capucha(), build_cofia(), build_jubon(), build_cota(), build_mangas_cuero(),
                build_mangas_malla(), build_polainas(), build_grebas()]
    return [o.name for o in made]
