# Barro y Bruma - the weapons of the backgrounds (claude/trasfondos.md, stage 2), built on heroe_referencia.blend:
# spade, knife, sickle, crook, cudgel and hatchet.
#   ns = {}; exec(open(r"...\tools\blender\hero_armor_build.py", encoding='utf-8').read(), ns)
#   exec(open(r"...\tools\blender\hero_axe_build.py", encoding='utf-8').read(), ns)       # _slab, _tube, back_frame...
#   exec(open(r"...\tools\blender\hero_weapons_build.py", encoding='utf-8').read(), ns); ns['build_weapons']()
#
# Every weapon uses the frame of the sword: an empty on the right hand bone, the right hand at the origin, the
# weapon along -Z and its edge towards +X. For each id (the WeaponDef id):
#   W_<id>          empty on the hand;                   <id>_<part>      its pieces (layer '<id>')
#   W_<id>_Cinto    empty on the hip holder (sheathed);  <id>_<part>_C    copies (layer '<id>_cinto')
#   W_<id>_Espalda  empty on the upper chest (spade and crook, too long for the belt);  <id>_<part>_E  copies
#                   (layer '<id>_espalda')
# The swing trails are made per frame by hero_lanes.py. The knife's layers also dress the surgeon's knife.
import bpy, bmesh, math
from mathutils import Vector, Matrix

W_MATS = {
    'W_Acero': (['4f5a5c', '7d8584', '9a968c', 'c4bfb2'], 'T_Hoja'),        # knife and sickle blades: thin, so light
    'W_Filo': (['7d8584', '9a968c', 'c4bfb2', 'e6e2d4'], 'T_Hoja'),
    'W_Hierro': (['2f3436', '4f5a5c', '7d8584', '9a968c'], 'T_Hoja'),
    'W_Madera': (['2a2420', '3d332b', '594a3c', '7a6650'], 'T_Botas'),
    'W_MaderaClara': (['3d332b', '594a3c', '7a6650', '9c8a70'], 'T_Botas'),  # the crook, so it reads off the cloak
    'W_Cuero': (['141210', '2a2420', '3d332b', '594a3c'], 'T_Botas'),
    'W_Trapo': (['6e6c66', '9a968c', 'c4bfb2', 'c4bfb2'], 'T_Botas'),
}
ONE_HAND = ['cuchillo', 'hoz', 'cayado', 'garrote', 'hachuela']
TWO_HAND = ['pala']
ON_BACK = ['cayado', 'pala']


def _path_tube(points, radii, sides=8):
    """A tube along a polyline in the XZ plane."""
    bm = bmesh.new()
    pts = [Vector((x, 0, z)) for x, z in points]
    rings = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = (b - a).normalized()
        n = Vector((0, 1, 0))
        u = n.cross(t).normalized()
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + n * math.sin(2 * math.pi * k / sides)) * r)
                      for k in range(sides)])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _join(name, bms, mat):
    return _merge_tubes(name, bms, mat)


def _ribbon(line, widths, side0, side1):
    """Outline (x, z) of a blade that follows a centre line: side0..side1 are shares of its width (-1 inner, 1 outer)."""
    pts = [Vector(p) for p in line]
    lo, hi = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = (b - a).normalized()
        n = Vector((-t.y, t.x))
        w = widths[i] * 0.5
        lo.append(tuple(p + n * w * side0))
        hi.append(tuple(p + n * w * side1))
    return lo, hi


def _strip(name, lo, hi, half, mat):
    """A flat curved piece: quads between two lines, so a concave outline is safe."""
    bm = bmesh.new()
    rows = []
    for (ax, az), (bx, bz) in zip(lo, hi):
        rows.append([bm.verts.new((ax, -half, az)), bm.verts.new((bx, -half, bz)),
                     bm.verts.new((bx, half, bz)), bm.verts.new((ax, half, az))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, mat)


# ---- the six of them ------------------------------------------------------------------------------------

def make_cuchillo():
    blade = [(-0.020, 0.0), (0.030, 0.0), (0.033, -0.255), (-0.002, -0.385), (-0.020, -0.300)]
    edge = [(0.012, 0.0), (0.033, 0.0), (0.036, -0.255), (-0.002, -0.388), (0.012, -0.255)]
    return [_slab('cuchillo_Hoja', blade, 0.006, 'W_Acero'),
            _slab('cuchillo_Filo', edge, 0.0075, 'W_Filo'),
            _join('cuchillo_Virola', [_tube('', -0.004, 0.020, 0.022, 0.020, 'W_Hierro')], 'W_Hierro'),
            _join('cuchillo_Mango', [_tube('', 0.020, 0.135, 0.016, 0.019, 'W_Cuero')], 'W_Cuero')]


def make_hoz():
    line = [(0.0, -0.030), (-0.036, -0.120), (-0.048, -0.220), (-0.024, -0.330), (0.045, -0.420), (0.135, -0.458),
            (0.225, -0.432), (0.290, -0.360)]
    w = [0.034, 0.046, 0.056, 0.062, 0.062, 0.054, 0.038, 0.006]
    lo, hi = _ribbon(line, w, -1, 1)
    ilo, ihi = _ribbon(line, w, 0.10, 1.05)       # the inner side is the edge
    return [_strip('hoz_Hoja', lo, hi, 0.006, 'W_Acero'),
            _strip('hoz_Filo', ilo, ihi, 0.0075, 'W_Filo'),
            _join('hoz_Virola', [_tube('', -0.045, 0.0, 0.020, 0.021, 'W_Hierro')], 'W_Hierro'),
            _join('hoz_Mango', [_tube('', 0.0, 0.155, 0.018, 0.021, 'W_Madera')], 'W_Madera')]


def make_cayado():
    c, r = (0.088, -0.800), 0.088
    hook = [(0.0, -0.700)] + [(c[0] - r * math.cos(a), c[1] - r * math.sin(a)) for a in
                              [math.radians(k) for k in (0, 30, 60, 90, 120, 150, 180, 212)]]
    return [_join('cayado_Vara', [_tube('', -0.705, 0.300, 0.021, 0.017, 'W_MaderaClara'), _path_tube(hook, 0.021)], 'W_MaderaClara'),
            _join('cayado_Cuero', [_tube('', -0.020, 0.140, 0.0225, 0.0225, 'W_Cuero')], 'W_Cuero'),
            _join('cayado_Trapo', [_tube('', -0.690, -0.625, 0.029, 0.027, 'W_Trapo')], 'W_Trapo')]


def make_garrote():
    return [_join('garrote_Palo', [_tube('', -0.110, 0.160, 0.021, 0.017, 'W_Madera'),
                                   _tube('', -0.500, -0.110, 0.046, 0.023, 'W_Madera'),
                                   _tube('', -0.585, -0.500, 0.028, 0.046, 'W_Madera')], 'W_Madera'),
            _join('garrote_Hierro', [_tube('', -0.505, -0.462, 0.052, 0.050, 'W_Hierro'),
                                     _tube('', -0.340, -0.302, 0.041, 0.039, 'W_Hierro')], 'W_Hierro'),
            _join('garrote_Cuero', [_tube('', -0.020, 0.120, 0.0235, 0.0225, 'W_Cuero')], 'W_Cuero')]


def make_hachuela():
    edge = [(0.128, -0.510), (0.152, -0.465), (0.160, -0.415), (0.152, -0.362), (0.128, -0.318)]
    inner = [(0.094, -0.502), (0.117, -0.462), (0.124, -0.415), (0.117, -0.367), (0.094, -0.326)]
    body = [(-0.050, -0.452), (-0.022, -0.468), (0.026, -0.468)] + inner + [(0.050, -0.352), (0.024, -0.366), (-0.050, -0.374)]
    return [_slab('hachuela_Cabeza', body, 0.013, 'W_Hierro'),
            _strip('hachuela_Filo', inner, edge, 0.009, 'W_Filo'),
            _join('hachuela_Asta', [_tube('', -0.492, 0.140, 0.017, 0.018, 'W_Madera')], 'W_Madera'),
            _join('hachuela_Cuero', [_tube('', -0.010, 0.120, 0.021, 0.021, 'W_Cuero')], 'W_Cuero')]


def make_pala():
    blade = [(-0.108, -0.285), (0.108, -0.285), (0.114, -0.470), (0.092, -0.590), (0.0, -0.668), (-0.092, -0.590), (-0.114, -0.470)]
    lo = [(0.114, -0.470), (0.092, -0.590), (0.0, -0.668), (-0.092, -0.590), (-0.114, -0.470)]
    hi = [(0.082, -0.470), (0.064, -0.572), (0.0, -0.625), (-0.064, -0.572), (-0.082, -0.470)]
    haft = [_tube('', -0.300, 0.470, 0.016, 0.017, 'W_Madera')]
    bar = _path_tube([(-0.075, 0.485), (0.075, 0.485)], 0.019)
    return [_slab('pala_Hoja', blade, 0.008, 'W_Hierro'),
            _strip('pala_Filo', hi, lo, 0.0105, 'W_Filo'),
            _join('pala_Cubo', [_tube('', -0.430, -0.255, 0.015, 0.025, 'W_Hierro')], 'W_Hierro'),
            _join('pala_Asta', haft + [bar], 'W_Madera'),
            _join('pala_Cuero', [_tube('', -0.010, 0.140, 0.020, 0.020, 'W_Cuero'),
                                 _tube('', 0.330, 0.450, 0.0205, 0.0205, 'W_Cuero')], 'W_Cuero')]


def _put(parts, parent):
    for o in parts:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        for p in o.data.polygons:
            p.use_smooth = False


def _copies(parts, parent, suffix):
    out = []
    for src in parts:
        kill(src.name + suffix)
        c = src.copy()
        c.name = src.name + suffix
        bpy.context.scene.collection.objects.link(c)
        c.parent = parent
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = Matrix.Identity(4)
        out.append(c)
    return out


# where each one hangs at the hip, in the frame of the scabbard holder (mouth at the origin, -Z down along the leg):
# shift along Z, and turned head up or not
HIP = {'cuchillo': (0.02, False), 'hoz': (0.00, False), 'garrote': (0.02, False), 'cayado': (0.00, False),
       'hachuela': (-0.40, True)}


def build_weapons(ids=None):
    for n, (h, base) in W_MATS.items():
        pal_mat(n, h, base=base)
    sword = bpy.data.objects['Sword']
    hip = bpy.data.objects['ScabbardHold']
    back = bpy.data.objects['AxeBackHold']
    made = {}
    for id_ in ids or (ONE_HAND + TWO_HAND):
        parts = globals()['make_' + id_]()
        hand = _empty('W_' + id_, RIG, 'ha.R')
        hand.matrix_parent_inverse = sword.matrix_parent_inverse.copy()
        hand.matrix_basis = sword.matrix_basis.copy()
        _put(parts, hand)
        made[id_] = [o.name for o in parts]
        if id_ in HIP:
            dz, up = HIP[id_]
            e = _empty('W_' + id_ + '_Cinto', hip)
            # the pieces go a little out from the leg (Y), like the scabbard is
            e.matrix_basis = Matrix.Translation((0, 0, dz)) @ (Matrix.Rotation(math.pi, 4, 'Y') if up else Matrix.Identity(4))
            made[id_ + '_cinto'] = [o.name for o in _copies(parts, e, '_C')]
        if id_ in ON_BACK:
            e = _empty('W_' + id_ + '_Espalda', back)
            e.matrix_basis = Matrix.Translation((0, 0, 0.30 if id_ == 'cayado' else 0.10))
            made[id_ + '_espalda'] = [o.name for o in _copies(parts, e, '_E')]
    for names in made.values():          # nobody shows until its layer is rendered
        for n in names:
            bpy.data.objects[n].hide_render = True
    if 'pala_espalda' in made:           # the spade hangs from the same strap as the axe, worn all the time
        kill('pala_Correa')
        c = bpy.data.objects['X_Correa'].copy()
        c.name = 'pala_Correa'
        bpy.context.scene.collection.objects.link(c)
        c.hide_render = False
        made['pala_espalda'].append(c.name)
    return made
