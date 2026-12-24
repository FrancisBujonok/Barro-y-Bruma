# Barro y Bruma - portrait heads for the dialogue box (2026-12-23).
# The sprite heads are blobs with two dots for eyes: at 28 px per metre that is all they need, but a portrait
# shows the face at about 32 px wide. This builds a proper head in the same place as the sprite head (same
# centre and size, so the hair, hats, hoods, beards and masks of the sprite still fit around it), with a nose,
# brows, lids, a mouth, ears and folds, and rebuilds lids, brows, mouth and gaze for each expression.
# Everything it makes is called 'R_*', hangs from the 'head' bone and only renders for portraits.
#
#   ns = {}; exec(<npc>_pose.py, ns); exec(hero_render.py, ns); exec(this, ns)
#   ns['portrait_setup'](HEAD_C, HEAD_R, FACE, skin='C_Piel', hair='C_Pelo', hide=['C_Cabeza', 'Eye.L', 'Eye.R'])
#   ns['render_portraits'](out_dir, prefix, EXPRESSIONS, base_state)
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

PORTRAIT_PX = 64            # final size of a portrait
PORTRAIT_SPAN = 0.25        # metres covered by the portrait camera (the head and a little of the shoulders)

_P = {}                     # current setup: centre, radii, face params, materials


# ---------------------------------------------------------------------------------------------- materials
def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def pal_mat(name, hexes, base=None):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[base or _P['skin']].copy()
        m.name = name
    r = [n for n in m.node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp
    for e, h in zip(r.elements, hexes):
        e.color = _lin(h)
    return m


def portrait_mats(iris=('141210', '2a2420', '3d332b', '594a3c'), lips=('2a2420', '3d332b', '594a3c', '7a6650')):
    pal_mat('R_Linea', ['141210', '141210', '2a2420', '3d332b'])
    pal_mat('R_Blanco', ['6e6c66', '9a968c', 'c4bfb2', 'c4bfb2'])
    pal_mat('R_Iris', list(iris))
    pal_mat('R_Labio', list(lips))
    pal_mat('R_Boca', ['141210', '141210', '2a2420', '3e1a18'])
    pal_mat('R_Pliegue', ['2a2420', '2a2420', '3d332b', '594a3c'])   # wrinkles: a skin crease, not an ink line
    pal_mat('R_Sangre', ['141210', '3e1a18', '6b2a24', '6b2a24'])


# ---------------------------------------------------------------------------------------------- helpers
def _kill(name):
    o = bpy.data.objects.get(name)
    if o:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)


def _obj(name, bm, material, smooth=True):
    _kill(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials[material])
    rig = bpy.data.objects['Rig']
    b = rig.data.bones['head']
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = 'head'
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    ob['portrait'] = 1
    return ob


def _g(v, s):
    return math.exp(-(v * v) / (2 * s * s))


def _deform(x, f, z, F):
    """Unit head (x right, f forward, z up) -> shaped head, still in unit space."""
    if z < 0:
        k = (-z) ** 1.5
        x *= 1 - F['jaw'] * k
        if f < 0:
            f *= 1 - 0.3 * k
    if f > 0.55:
        f = 0.55 + (f - 0.55) * (1 - F['flat'])
    w = max(0.0, f - 0.2)
    f += F['brow'] * _g(z - 0.24, 0.09) * _g(x, 0.75) * w
    for s in (-1, 1):
        f -= F['socket'] * _g(x - s * 0.36, 0.15) * _g(z - 0.07, 0.11) * w
        f += F['cheek'] * _g(x - s * 0.52, 0.16) * _g(z + 0.14, 0.14) * w
    f += F['muzzle'] * _g(x, 0.38) * _g(z + 0.5, 0.16) * w
    if z < -0.55 and f > 0:
        f += F['chin'] * _g(x, 0.28) * min(1.0, (-z - 0.55) / 0.25) * w
    x *= 1 - F['temple'] * _g(z - 0.35, 0.18) * (1 if abs(x) > 0.5 else 0.4)
    return x, f, z


def _world(x, f, z):
    """Unit shaped coordinates -> armature rest space."""
    C, R = _P['C'], _P['R']
    return Vector((C.x + x * R[0], C.y - f * R[1], C.z + z * R[2]))


def surface(x, z, lift=0.0):
    """Point on the shaped face for a unit (x, z), lifted along the forward axis by `lift` (unit)."""
    f0 = math.sqrt(max(0.0, 1 - x * x - z * z))
    x2, f2, z2 = _deform(x, f0, z, _P['F'])
    return _world(x2, f2 + lift, z2)


def _tube(bm, pts, r, sides=5):
    """A thin tube through points (armature space)."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a).normalized()
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r)
                      for k in range(sides)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(sides):
            bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def _ellipsoid(bm, c, r, segs=12, rings=8, rot=None):
    m = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in m['verts']:
        p = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
        if rot is not None:
            p = rot @ p
        v.co = p + Vector(c)
    return m['verts']


# ---------------------------------------------------------------------------------------------- the fixed head
DEFAULT_FACE = dict(jaw=0.32, flat=0.45, brow=0.10, socket=0.10, cheek=0.06, muzzle=0.05, chin=0.08, temple=0.08,
                    nose_len=0.34, nose_proj=0.22, nose_w=0.13, nose_droop=0.0, nose_hook=0.0,
                    eye_x=0.36, eye_z=0.06, eye_r=0.15, ear=1.0, folds=0.0, forehead=0.0, crows=0.0,
                    mouth_w=0.26, mouth_z=-0.5, lip=1.0)


def build_head():
    F = _P['F']
    bm = bmesh.new()
    m = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in m['verts']:
        x, y, z = v.co
        x2, f2, z2 = _deform(x, -y, z, F)
        v.co = _world(x2, f2, z2)
    _obj('R_Cabeza', bm, _P['skin'])
    # nose: a ridge from between the eyes to the tip, triangular in section, with two wings at the base
    bm = bmesh.new()
    n = 6
    top_z, tip_z = F['eye_z'] + 0.04, F['eye_z'] + 0.04 - F['nose_len']
    rows = []
    for i in range(n + 1):
        t = i / n
        z = top_z + (tip_z - top_z) * t
        proj = F['nose_proj'] * (0.25 + 0.75 * t ** 0.8) + F['nose_hook'] * math.sin(math.pi * t) * 0.6
        if t > 0.85:
            z -= F['nose_droop'] * (t - 0.85) / 0.15
        w = F['nose_w'] * (0.45 + 0.55 * t)
        base = surface(0.0, z)
        ridge = base + Vector((0, -proj * _P['R'][1], 0))
        left = surface(-w, z, 0.0) + Vector((0, 0.002, 0))
        right = surface(w, z, 0.0) + Vector((0, 0.002, 0))
        rows.append([bm.verts.new(left), bm.verts.new(ridge), bm.verts.new(right)])
    for A, B in zip(rows[:-1], rows[1:]):
        bm.faces.new((A[0], A[1], B[1], B[0]))
        bm.faces.new((A[1], A[2], B[2], B[1]))
    tip = rows[-1]
    under = bm.verts.new(surface(0.0, tip_z - 0.03, 0.02))
    bm.faces.new((tip[0], under, tip[1]))
    bm.faces.new((tip[1], under, tip[2]))
    for s in (-1, 1):
        c = surface(s * F['nose_w'] * 0.95, tip_z + 0.02, 0.05)
        _ellipsoid(bm, c, (0.012, 0.012, 0.01), 8, 6)
    _obj('R_Nariz', bm, _P['skin'])
    # ears
    bm = bmesh.new()
    for s in (-1, 1):
        c = _world(s * 0.98, -0.06, -0.02)
        _ellipsoid(bm, c, (0.012 * F['ear'], 0.022 * F['ear'], 0.032 * F['ear']), 10, 8)
    _obj('R_Orejas', bm, _P['skin'])
    # eyeballs (the whites), sitting in the sockets
    bm = bmesh.new()
    for s in (-1, 1):
        c = surface(s * F['eye_x'], F['eye_z'], -F['eye_r'] * 0.55)
        r = F['eye_r'] * _P['R'][0]
        _ellipsoid(bm, c, (r * 1.15, r, r * 0.8), 12, 8)
    _obj('R_Ojos', bm, 'R_Blanco')
    # age: folds from the nose wings to the mouth corners, forehead lines, crow's feet
    bm = bmesh.new()
    any_line = False
    if F['folds'] > 0:
        for s in (-1, 1):
            x0, z0 = F['nose_w'] + 0.05, tip_z + 0.01
            x1, z1 = F['mouth_w'] + 0.05, F['mouth_z'] - 0.02
            pts = [surface(s * (x0 + (x1 - x0) * t + 0.05 * math.sin(math.pi * t)), z0 + (z1 - z0) * t, 0.01)
                   for t in (0.0, 0.33, 0.66, 1.0)]
            _tube(bm, pts, 0.0028 * F['folds'], 4)
            any_line = True
    if F['forehead'] > 0:
        for k, z in enumerate((0.42, 0.52)):
            pts = [surface(x, z + 0.02 * math.cos(x * 3), 0.006) for x in (-0.32, -0.12, 0.08, 0.28)]
            _tube(bm, pts, 0.0022 * F['forehead'], 4)
            any_line = True
    if F['crows'] > 0:
        for s in (-1, 1):
            for dz in (-0.05, 0.03):
                pts = [surface(s * (F['eye_x'] + 0.2), F['eye_z'] + dz, 0.004), surface(s * (F['eye_x'] + 0.3), F['eye_z'] + dz * 1.8, 0.0)]
                _tube(bm, pts, 0.0022 * F['crows'], 4)
                any_line = True
    if any_line:
        _obj('R_Arrugas', bm, 'R_Pliegue')
    else:
        bm.free()
        _kill('R_Arrugas')
    # wound: a gash over the brow on the face's left (+x, the right of the frame) and the blood run down the cheek
    bm = bmesh.new()
    if F.get('wound', 0) > 0:
        w = F['wound']
        _tube(bm, [surface(0.22, 0.52, 0.01), surface(0.36, 0.44, 0.01), surface(0.48, 0.40, 0.01)], 0.0035 * w, 4)
        _tube(bm, [surface(0.46, 0.38, 0.008), surface(0.52, 0.12, 0.008), surface(0.55, -0.12, 0.008),
                   surface(0.52, -0.4, 0.008)], 0.0026 * w, 4)
        _obj('R_Herida', bm, 'R_Sangre')
    else:
        bm.free()
        _kill('R_Herida')


# ---------------------------------------------------------------------------------------------- the expression
NEUTRAL = dict(lid=0.55, lid_tilt=0.0, low_lid=0.0, gaze=(0.0, 0.0), brow_in=0.0, brow_out=0.0, brow_knit=0.0,
               smile=0.0, open=0.0, mouth_skew=0.0, teeth=False, head=(0, 0, 0))


def build_expression(e):
    F = _P['F']
    ex = dict(NEUTRAL)
    ex.update(e)
    # iris and pupil: a dark disk on the front of each eye, shifted for the gaze
    bm = bmesh.new()
    for s in (-1, 1):
        gx, gz = ex['gaze']
        c = surface(s * F['eye_x'] + gx * 0.07, F['eye_z'] + gz * 0.05, F['eye_r'] * 0.3)
        r = F['eye_r'] * _P['R'][0]
        _ellipsoid(bm, c, (r * 0.5, r * 0.28, r * 0.56), 10, 6)
    _obj('R_Iris', bm, 'R_Iris')
    # lids: shells over the eyeballs, cut where the lid edge is; `lid` 1 = wide open, 0 = shut
    bm = bmesh.new()
    for s in (-1, 1):
        c = surface(s * F['eye_x'], F['eye_z'], -F['eye_r'] * 0.55)
        r = F['eye_r'] * _P['R'][0] * 1.22
        verts = _ellipsoid(bm, (0, 0, 0), (r * 1.12, r, r * 0.85), 16, 12)
        cut = -0.75 + 1.3 * ex['lid']                     # height of the lid edge, -1..1 of the shell
        tilt = ex['lid_tilt'] * s                          # + raises the outer corner (sad), - drops it (angry)
        dead = [v for v in verts if v.co.z / (r * 0.85) < cut + tilt * (v.co.x / (r * 1.12)) * 0.6]
        low = -0.95 + 0.6 * ex['low_lid']
        keep_low = [v for v in verts if v.co.z / (r * 0.85) < low]
        for v in verts:
            v.co += c
        bmesh.ops.delete(bm, geom=[v for v in dead if v not in keep_low], context='VERTS')
    _obj('R_Parpados', bm, _P['skin'])
    # lid lines: a dark lash line along the edge of the upper lid
    bm = bmesh.new()
    for s in (-1, 1):
        pts = []
        for t in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.25):
            x = s * (F['eye_x'] + t * F['eye_r'] * 1.05)
            tt = min(t, 1.0)
            zz = F['eye_z'] + F['eye_r'] * 0.85 * (-0.75 + 1.3 * ex['lid'] + ex['lid_tilt'] * tt * 0.6) * math.cos(tt * 1.1) * 0.95
            if t > 1.0:
                zz -= F['eye_r'] * 0.12
            pts.append(surface(x, zz, 0.035))
        _tube(bm, pts, 0.0024 * F.get('lash', 1.6), 4)
    _obj('R_Pestanas', bm, 'R_Linea')
    # brows: arcs above the eyes; inner and outer ends move up or down, `knit` pulls the inner ends together
    bm = bmesh.new()
    for s in (-1, 1):
        pts = []
        for t in (0.0, 0.33, 0.66, 1.0):
            x = s * (0.12 - 0.04 * ex['brow_knit'] + t * 0.5)
            lift = ex['brow_in'] * (1 - t) + ex['brow_out'] * t
            z = F['eye_z'] + F.get('brow_z', 0.24) + 0.05 * math.sin(math.pi * t) + lift * 0.1 - 0.05 * ex['brow_knit'] * (1 - t)
            pts.append(surface(x, z, 0.05))
        _tube(bm, pts, 0.0042 * _P.get('brow_w', 1.0), 5)
    _obj('R_Cejas', bm, _P['hair'])
    # mouth: the lip line (corners up with smile, down with frown), the lower lip, the open mouth
    bm = bmesh.new()
    w = F['mouth_w']
    pts = []
    for t in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0):
        z = F['mouth_z'] + ex['smile'] * 0.07 * (t * t) - ex['smile'] * 0.012 + ex['mouth_skew'] * 0.04 * t
        pts.append(surface(t * w, z, 0.025))
    _tube(bm, pts, 0.0032 if ex['open'] < 0.1 else 0.0024, 4)
    _obj('R_Boca', bm, 'R_Linea')
    bm = bmesh.new()
    if ex['open'] > 0.05:
        c = surface(0.0, F['mouth_z'] - 0.06 * ex['open'], 0.01)
        _ellipsoid(bm, c, (w * 0.8 * _P['R'][0], 0.008, 0.09 * ex['open'] * _P['R'][2] + 0.003), 12, 6)
        _obj('R_BocaAbierta', bm, 'R_Boca')
    else:
        bm.free()
        _kill('R_BocaAbierta')
    bm = bmesh.new()
    if F['lip'] > 0:
        c = surface(0.0, F['mouth_z'] - 0.08 - 0.1 * ex['open'], 0.0)
        _ellipsoid(bm, c, (w * 0.55 * _P['R'][0], 0.008, 0.012 * F['lip']), 12, 6)
        _obj('R_LabioInf', bm, 'R_Labio')
    else:
        bm.free()
        _kill('R_LabioInf')
    if ex['teeth'] and ex['open'] > 0.05:
        bm = bmesh.new()
        c = surface(0.0, F['mouth_z'] - 0.02, 0.015)
        _ellipsoid(bm, c, (w * 0.6 * _P['R'][0], 0.006, 0.006), 10, 4)
        _obj('R_Dientes', bm, 'R_Blanco')
    else:
        _kill('R_Dientes')


# ---------------------------------------------------------------------------------------------- setup and render
def portrait_setup(head_c, head_r, face=None, skin='C_Piel', hair='C_Pelo', hide=(), brow_w=1.0, iris=None, lips=None):
    F = dict(DEFAULT_FACE)
    if face:
        F.update(face)
    _P.clear()
    _P.update(C=Vector(head_c), R=tuple(head_r), F=F, skin=skin, hair=hair, hide=list(hide), brow_w=brow_w)
    kw = {}
    if iris:
        kw['iris'] = iris
    if lips:
        kw['lips'] = lips
    portrait_mats(**kw)
    build_head()


def portrait_cutout(names, top=0.30, side=0.62, bottom=-1.1, depth=0.25, copy_suffix='_R', windows=None):
    """Portrait copies of hair, hoods or beards with a window cut in front of the face: the sprite hair is built
    to read as a silhouette at 28 px per metre and its bangs hide the eyes at portrait size. Faces whose centre is in
    front of the face (unit coordinates of the head: |x| < side, bottom < z < top, forward > depth) are removed.
    The originals hide while the portrait renders."""
    C, R = _P['C'], _P['R']
    rig = bpy.data.objects['Rig']
    made = []
    for n in names:
        src = bpy.data.objects.get(n)
        if src is None or src.type != 'MESH':
            continue
        _kill(n + copy_suffix)
        me = src.data.copy()
        ob = src.copy()                                   # keeps parenting, vertex groups and modifiers
        ob.data = me
        ob.name = n + copy_suffix
        for k in list(ob.keys()):
            del ob[k]
        bpy.context.scene.collection.objects.link(ob)
        # vertex positions in armature rest space: the bone parent with the rig at rest
        b = rig.data.bones[src.parent_bone] if src.parent_type == 'BONE' else None
        Mrest = (b.matrix_local @ Matrix.Translation((0, b.length, 0)) @ src.matrix_basis) if b else src.matrix_basis
        bm = bmesh.new()
        bm.from_mesh(me)
        dead = []
        wins = windows or [dict(top=top, side=side, bottom=bottom, depth=depth)]

        def inside(p):
            p = Mrest @ p
            ux, uf, uz = (p.x - C.x) / R[0], -(p.y - C.y) / R[1], (p.z - C.z) / R[2]
            for w in wins:
                if (abs(ux) < w['side'] * max(0.3, 1.0 - 0.25 * max(0.0, uz)) and w['bottom'] < uz < w['top']
                        and uf > w['depth']):
                    return True
            return False
        # a face goes when its centre or any corner is in the window: the sprite hair is low-poly, and big strands
        # whose centre sits above the window still hang over the brows
        if len(bm.faces):
            for f in bm.faces:
                if inside(f.calc_center_median()) or any(inside(v.co) for v in f.verts):
                    dead.append(f)
            bmesh.ops.delete(bm, geom=dead, context='FACES')
        else:
            # skin-modifier bodies (edges only): deleting a vertex drops its whole segment and leaves a gap at the
            # neck, so the vertices inside are pulled down to the bottom of the window and thinned instead
            dead = [v for v in bm.verts if inside(v.co)]
            inv = Mrest.inverted()
            floor_z = min(w['bottom'] for w in wins)
            for v in dead:
                p = Mrest @ v.co
                p.z = C.z + floor_z * R[2]
                v.co = inv @ p
            bm.to_mesh(me)
            bm.free()
            bm = None
            if me.skin_vertices:
                sk = me.skin_vertices[0].data
                for i, v in enumerate(me.vertices):
                    pw = Mrest @ v.co
                    if abs(pw.z - (C.z + floor_z * R[2])) < 1e-5:
                        sk[i].radius = (sk[i].radius[0] * 0.6, sk[i].radius[1] * 0.6)
        if bm is not None:
            bm.to_mesh(me)
            bm.free()
        ob['portrait'] = 1
        _P['hide'].append(n)
        made.append((ob.name, len(dead)))
    return made


def portrait_trim(names, above=-0.85, copy_suffix='_R'):
    """Portrait copies of body meshes cut below the chin: the sprite bodies carry a rough head of their own that
    the sprite head covers, and the smaller portrait head lets it poke through the forehead."""
    return portrait_cutout(names, top=99.0, side=99.0, bottom=above, depth=-99.0, copy_suffix=copy_suffix)


def portrait_objects():
    return [o for o in bpy.data.objects if o.get('portrait')]


def show_portrait(on):
    """Portrait mode: the R_* head renders and the sprite head (and whatever `hide` lists) does not."""
    for o in portrait_objects():
        o.hide_render = not on
        o.hide_viewport = not on
    for n in _P.get('hide', []):
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = on


def portrait_camera(yaw=-20.0, pitch=89.0, span=PORTRAIT_SPAN, drop=0.0, side=0.0, offset=(0.0, 0.0, 0.0)):
    """Ortho camera looking at the head from the front, turned `yaw` degrees towards the right of the frame so the
    face looks into the dialogue box, a little from above."""
    sc = bpy.context.scene
    pc = bpy.data.objects.get('PortraitCam')
    if pc is None:
        pc = bpy.data.objects.new('PortraitCam', bpy.data.cameras.new('PortraitCam'))
        sc.collection.objects.link(pc)
    rig = bpy.data.objects['Rig']
    hb = rig.pose.bones['head']
    c = rig.matrix_world @ ((hb.head + hb.tail) * 0.5)
    c = c + Vector((side, 0, -drop)) + Vector(offset)
    pc.data.type = 'ORTHO'
    pc.data.ortho_scale = span
    pc.data.clip_end = 50
    pc.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    pc.location = c + (pc.rotation_euler.to_matrix() @ Vector((0, 0, 1))) * 6
    return pc


def _sun(name):
    sc = bpy.context.scene
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        sc.collection.objects.link(o)
    o['portrait_light'] = 1
    return o


def portrait_light(on, cam=None, energy=3.0, azim=-20.0, elev=35.0, fill=0.0, shadow=False):
    """Key light for portraits, from the camera swung `azim` degrees and raised `elev`; the scene suns go off
    meanwhile. Cast shadows are off by default: at 64 px the shadow of the brow and the lids merges eyes, brows and
    lashes into one dark band, while plain shading keeps the planes of the face in the 4-tone ramps. `fill` lights the
    other side weakly so the shadow side sits on the second tone instead of the outline colour."""
    key, fl = _sun('PortraitKey'), _sun('PortraitFill')
    suns = [o for o in bpy.data.objects if o.type == 'LIGHT' and not o.get('portrait_light')]
    if on:
        cr = cam.rotation_euler
        key.rotation_euler = (math.radians(90 - elev), 0, cr.z + math.radians(-azim))
        key.data.energy = energy
        key.data.use_shadow = shadow
        key.hide_render = False
        fl.rotation_euler = (math.radians(80), 0, cr.z + math.radians(55))
        fl.data.energy = fill
        fl.data.use_shadow = False
        fl.hide_render = fill <= 0
        for o in suns:
            o['was_hidden'] = o.hide_render
            o.hide_render = True
    else:
        key.hide_render = True
        fl.hide_render = True
        for o in suns:
            o.hide_render = bool(o.get('was_hidden', False))


def render_portrait(path_png, cam_kw=None, light_kw=None):
    """Renders the current pose and expression to a 64 x 64 palette portrait (4x votes, cleanup, outline)."""
    g = bpy.app.driver_namespace['PORT_NS']
    sc = bpy.context.scene
    old = (sc.camera, sc.render.resolution_x, sc.render.resolution_y)
    sc.camera = portrait_camera(**(cam_kw or {}))
    sc.render.resolution_x = sc.render.resolution_y = PORTRAIT_PX * 4
    raw = path_png[:-4] + '_raw.png'
    show_portrait(True)
    portrait_light(True, sc.camera, **(light_kw or {}))
    g['render_frame'](raw)
    portrait_light(False)
    img, _ = g['pixelize'](g['px_load'](raw), 4)
    g['px_save'](img, path_png)
    show_portrait(False)
    sc.camera, sc.render.resolution_x, sc.render.resolution_y = old
    return path_png
