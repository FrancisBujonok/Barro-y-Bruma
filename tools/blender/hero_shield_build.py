# Barro y Bruma - the hero's wooden shield, built on heroe_referencia.blend.
#   ns = {}; exec(open(r"...\tools\blender\hero_armor_build.py", encoding='utf-8').read(), ns)
#   exec(open(r"...\tools\blender\hero_axe_build.py", encoding='utf-8').read(), ns)       # _empty, _tube, ...
#   exec(open(r"...\tools\blender\hero_shield_build.py", encoding='utf-8').read(), ns); ns['build_shield']()
#
# A round shield of planks with an iron boss, held by a grip behind the boss in the left fist (like the shields
# of the age), so the hand alone turns it. Objects:
#   Shield          empty on the left hand bone. Its origin is the grip; the face looks along its -Y, its +Z
#                   is the shield's up (the planks run along it).
#   ShieldBoard, ShieldRim, ShieldBoss              children of Shield (layer 'escudo')
#   ShieldBackHold  empty on the upper chest: the shield hung on his back over the cloak, face out, when the
#   ShieldBack      sword is sheathed. Copies <part>_B under ShieldBack (layer 'escudo_espalda').
import bpy, bmesh, math
from mathutils import Vector, Matrix

SHIELD_PARTS = ['ShieldBoard', 'ShieldRim', 'ShieldBoss']
R = 0.28                 # radius: 0.56 m across, 16 pixels
FACE = -0.075            # the face, in front of the fist (local Y); the boss stands out of it
PLANK = 0.08             # 7 planks
BAND = 0.045             # half height of the painted band

SHIELD_MATS = {
    'E_Tabla': (['3d332b', '594a3c', '7a6650', '9c8a70'], 'T_Botas'),
    'E_TablaOsc': (['2a2420', '3d332b', '594a3c', '7a6650'], 'T_Botas'),
    'E_Pintura': (['2a2420', '3e1a18', '6b2a24', '8f4a36'], 'T_Botas'),      # worn red, the hero's colour
    'E_Hierro': (['2f3436', '4f5a5c', '7d8584', 'c4bfb2'], 'T_Hoja'),
}


def shield_materials():
    for n, (h, base) in SHIELD_MATS.items():
        pal_mat(n, h, base=base)


def _dome(x, z):
    return FACE - 0.022 * max(0.0, 1.0 - (x * x + z * z) / (R * R))


def build_board():
    """The planks: a grid clipped to the circle, the face slightly domed, 2 cm thick. Material per cell:
    the painted band across the middle, otherwise alternate planks light and dark."""
    bm = bmesh.new()
    step = 0.02
    n = int(round(2 * R / step))
    verts = {}

    def v(i, k):
        if (i, k) not in verts:
            x, z = -R + i * step, -R + k * step
            verts[(i, k)] = bm.verts.new((x, _dome(x, z), z))
        return verts[(i, k)]
    for i in range(n):
        for k in range(n):
            cx, cz = -R + (i + 0.5) * step, -R + (k + 0.5) * step
            if cx * cx + cz * cz > (R - 0.006) ** 2:
                continue
            f = bm.faces.new((v(i, k), v(i + 1, k), v(i + 1, k + 1), v(i, k + 1)))
            if abs(cz) < BAND:
                f.material_index = 2
            else:
                f.material_index = int(math.floor((cx + R) / PLANK)) % 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:            # every face looks out of the shield (-Y)
        if f.normal.y > 0:
            f.normal_flip()
    ob = _obj('ShieldBoard', bm, 'E_Tabla')
    for m in ('E_TablaOsc', 'E_Pintura'):
        ob.data.materials.append(bpy.data.materials[m])
    s = ob.modifiers.new('Grosor', 'SOLIDIFY')
    s.thickness = 0.02
    s.offset = -1.0               # into the shield, towards the fist
    s.use_rim = True
    return ob


def build_rim():
    """Iron rim: a flat ring around the edge, a little in front of the planks."""
    bm = bmesh.new()
    seg = 40
    rings = []
    for (r, y) in ((R - 0.022, FACE - 0.004), (R + 0.006, FACE - 0.004), (R + 0.006, FACE + 0.024), (R - 0.022, FACE + 0.024)):
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), y, r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj('ShieldRim', bm, 'E_Hierro')


def build_boss():
    """Iron boss: a dome of 7 cm radius over the fist, standing 5 cm out of the face."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.07)
    drop = [v for v in bm.verts if v.co.y > 0.001]          # keep the half that looks out (-Y)
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    for v in bm.verts:
        v.co.y = v.co.y * 0.7 + _dome(0, 0) + 0.004
    # close the back
    edges = [e for e in bm.edges if e.is_boundary]
    bmesh.ops.holes_fill(bm, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj('ShieldBoss', bm, 'E_Hierro')


# --- in the left fist, at rest the face looks out to his left and a little forward ----------------------
REST_NORMAL = Vector((0.92, -0.38, 0.0)).normalized()


def frame(normal, up, origin):
    """Shield frame in armature space: -Y = normal (where the face looks), +Z = up."""
    y = -normal.normalized()
    z = (up - y * up.dot(y)).normalized()
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = origin
    return M


def hand_grip_rest():
    b = RIG.data.bones['ha.L']
    return b.tail_local.copy()


# --- on the back -------------------------------------------------------------------------------------------
BACK_CENTRE = Vector((0.0, 0.0, 1.10))
BACK_CLEAR = 0.035


def fit_back(M):
    """Moves the frame back (+Y) until the whole board is BACK_CLEAR behind the cloak and the hood at rest."""
    tree = bvh_of(['Cloak', 'Hood', 'Body', 'Tunic'])
    need = 0.0
    for k in range(24):
        a = 2 * math.pi * k / 24
        for r in (0.0, R * 0.5, R):
            for y in (FACE, FACE + 0.024):
                p = M @ Vector((r * math.cos(a), y, r * math.sin(a)))
                hit = tree.ray_cast(Vector((p.x, 2.0, p.z)), Vector((0, -1, 0)), 4.0)[0]
                if hit is not None:
                    need = max(need, hit.y + BACK_CLEAR - p.y)
    M = M.copy()
    M.translation.y += need
    return M


def build_shield():
    shield_materials()
    sh = _empty('Shield', RIG, 'ha.L')
    with Rest():
        M = frame(REST_NORMAL, Vector((0, 0, 1)), hand_grip_rest())
    sh.matrix_basis = bone_tail_rest('ha.L').inverted() @ M
    parts = [build_board(), build_rim(), build_boss()]
    for o in parts:
        o.parent = sh
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        for p in o.data.polygons:
            p.use_smooth = False
    # on the back: face out (+Y), its up following the slope of the back a little
    hold = _empty('ShieldBackHold', RIG, 'upchest')
    for n in ('Cloak', 'ScarfTail'):
        o = bpy.data.objects[n]
        if 'rest_basis' in o:
            o.matrix_basis = Matrix([o['rest_basis'][i * 4:i * 4 + 4] for i in range(4)])
    with Rest():
        # the board centre sits FACE in front of the grip: place the grip so that the centre lands on BACK_CENTRE
        Mb = frame(Vector((0, 1, 0)), Vector((0, 0.18, 1.0)), Vector((0, 0, 0)))
        Mb.translation = BACK_CENTRE - Mb.to_3x3() @ Vector((0, FACE, 0))
        Mb = fit_back(Mb)
    hold.matrix_basis = bone_tail_rest('upchest').inverted() @ Mb
    back = _empty('ShieldBack', hold)
    back.matrix_basis = Matrix.Identity(4)
    for src in parts:
        kill(src.name + '_B')
        c = src.copy()
        c.name = src.name + '_B'
        bpy.context.scene.collection.objects.link(c)
        c.parent = back
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = Matrix.Identity(4)
    return [o.name for o in parts] + ['ShieldBackHold', 'ShieldBack'], Mb
