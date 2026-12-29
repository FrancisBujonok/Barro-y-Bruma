# Barro y Bruma - the coats of the backgrounds (claude/abrigos.md), built on heroe_referencia.blend. A coat is what
# goes over everything: something on the head and something on the shoulders. Eight of them, one per background; the
# red hooded cloak the hero always had is now one more (the deserter's).
#   ns = {}; exec(open(r"...\tools\blender\hero_armor_build.py", encoding='utf-8').read(), ns)
#   exec(open(r"...\tools\blender\hero_coats_build.py", encoding='utf-8').read(), ns); ns['build_coats']()
#
# It also gives the body a face and hair (H_*), seen under the hats and when he wears no coat, and the shadowed face
# of the hoods (S_Rostro and the two glowing eyes), which is a layer of its own.
#
# Pieces of three kinds, all in ARMATURE space with the rig at rest (he faces -Y, metres):
#   shell   made from a region of the body or the tunic pushed outwards, weights copied, bends with him;
#   cape    hangs from the old cloak: every vertex is a place (u, v) on the cloak's grid (27 columns from his left
#           front edge round the back to his right, 15 rows from the shoulders down) and a distance off it.
#           hero_pose.follow_cloak puts it there in every pose, so it swings, wraps and rolls with the same cloth;
#   rigid   stuck to a bone (hats, ears, the pedlar's bundle).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

# coat -> objects. 'capa_roja' keeps the pieces it always had.
COATS = {
    'capa_roja': ['Hood', 'Cloak', 'Scarf', 'ScarfTail'],
    'capote_luto': [], 'capa_corta': [], 'manto_hierbas': [], 'delantal_cirujano': [],
    'sayal_penitente': [], 'gaban_buhonero': [], 'piel_lobo': [],
}

C_MATS = {
    # the body without a coat
    'H_Piel': ['594a3c', 'b08a6a', 'd2ac88', 'd2ac88'],
    'H_Pelo': ['141210', '2a2420', '3d332b', '594a3c'],
    'H_Ojo': ['141210', '141210', '141210', '141210'],
    'S_Negro': ['141210', '141210', '141210', '141210'],
    # gravedigger: soot black, clay on the hem
    'C_Luto': ['141210', '2a2420', '3f3e3b', '3f3e3b'],
    'C_LutoClaro': ['2a2420', '3f3e3b', '6e6c66', '6e6c66'],
    'C_Barro': ['2a2420', '3d332b', '594a3c', '7a6650'],
    'C_Lienzo': ['6e6c66', '9a968c', 'c4bfb2', 'c4bfb2'],
    # thief: slate
    'C_Pizarra': ['141210', '2f3436', '4f5a5c', '4f5a5c'],
    'C_PizarraClara': ['2f3436', '4f5a5c', '7d8584', '7d8584'],
    'C_Remiendo': ['3d332b', '594a3c', '7a6650', '9c8a70'],
    # herbalist: olive and straw
    'C_Oliva': ['2a2420', '4e4b34', '6f6a45', '6f6a45'],
    'C_OlivaOscura': ['141210', '2a2420', '4e4b34', '4e4b34'],
    'C_Paja': ['594a3c', '9c8a70', 'b08a6a', 'b08a6a'],
    'C_PajaOscura': ['594a3c', '7a6650', '9c8a70', '9c8a70'],
    'C_Flor': ['9a968c', 'c4bfb2', 'e6e2d4', 'e6e2d4'],
    # surgeon: linen, dried blood, a dark coat under it
    'C_Lino': ['9a968c', 'c4bfb2', 'e6e2d4', 'e6e2d4'],
    'C_Sangre': ['3e1a18', '6b2a24', '8f4a36', '8f4a36'],
    'C_Casaca': ['141210', '2a2420', '3d332b', '3d332b'],
    # penitent: sackcloth, an ash cross, rope
    'C_Saco': ['3d332b', '7a6650', '9c8a70', '9c8a70'],
    'C_SacoClaro': ['594a3c', '9c8a70', 'b08a6a', 'b08a6a'],
    'C_Ceniza': ['141210', '2a2420', '2a2420', '3f3e3b'],
    'C_Soga': ['7a6650', 'b08a6a', 'd2ac88', 'd2ac88'],
    # pedlar: patches of whatever there was
    'C_Pano': ['2a2420', '594a3c', '7a6650', '7a6650'],
    'C_ParcheRojo': ['3e1a18', '6b2a24', '8f4a36', '8f4a36'],
    'C_ParcheVerde': ['2a2420', '4e4b34', '6f6a45', '6f6a45'],
    'C_ParcheAzul': ['2f3436', '4f5a5c', '7d8584', '7d8584'],
    'C_ParcheOcre': ['7a6650', '9c8a70', 'b08a6a', 'd2ac88'],
    'C_Lona': ['594a3c', '9c8a70', 'b08a6a', 'd2ac88'],
    'C_Hierro': ['141210', '2f3436', '4f5a5c', '7d8584'],
    'C_Pluma': ['6b2a24', 'b24a36', 'b24a36', 'b24a36'],
    # hunter: a wolf
    'C_Lobo': ['2a2420', '594a3c', '6e6c66', '6e6c66'],
    'C_LoboLomo': ['141210', '2a2420', '3f3e3b', '3f3e3b'],
    'C_LoboClaro': ['594a3c', '9a968c', '9a968c', 'c4bfb2'],
    'C_Sombrero': ['141210', '141210', '2a2420', '2a2420'],
}

COLS, ROWS = 27, 15                  # the grid of the cloak


def coat_materials():
    for n, h in C_MATS.items():
        pal_mat(n, h)


# ---------------------------------------------------------------------------------------------- pieces
def new_object(name, bm, mats, mat_of=None, smooth_=True):
    kill(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if mat_of:
        for f in bm.faces:
            f.material_index = mat_of(f)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth_
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    return ob


def rigid(name, bone, bm, mats, mat_of=None, smooth_=False):
    """A piece stuck to a bone. bm is in rig space at rest."""
    ob = new_object(name, bm, mats, mat_of, smooth_)
    b = RIG.data.bones[bone]
    ob.parent = RIG
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    return ob


def lathe(profile, seg=16, at=(0, 0, 0), squash=1.0, wave=None):
    """Surface of revolution about Z: profile [(radius, z)]. wave(angle, radius) adds height (a drooping brim)."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            dz = wave(a, r) if wave else 0.0
            ring.append(bm.verts.new((at[0] + r * math.cos(a), at[1] + r * math.sin(a) * squash, at[2] + z + dz)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


def blob(at, r, seg=10, rings=7, lump=0.0, seed=0):
    bm = bmesh.new()
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in res['verts']:
        k = 1.0 + lump * noise.noise(v.co * 1.7 + Vector((seed, 0, 0)))
        v.co = Vector((at[0] + v.co.x * r[0] * k, at[1] + v.co.y * r[1] * k, at[2] + v.co.z * r[2] * k))
    return bm


def bar(a, b, r0, r1=None, seg=7):
    """A round bar (or a cone) from a to b."""
    a, b = Vector(a), Vector(b)
    r1 = r0 if r1 is None else r1
    t = (b - a).normalized()
    u = t.orthogonal().normalized()
    w = t.cross(u)
    bm = bmesh.new()
    rs = []
    for p, r in ((a, r0), (b, r1)):
        rs.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * max(r, 0.001))
                   for k in range(seg)])
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((rs[0][k], rs[0][j], rs[1][j], rs[1][k]))
    bm.faces.new(rs[0][::-1])
    bm.faces.new(rs[1])
    return bm


def join(*parts):
    """[(bm, material index)] or bm in one bmesh, keeping each part's material index."""
    out = bmesh.new()
    for p in parts:
        bm, m = p if isinstance(p, tuple) else (p, None)
        if m is not None:
            for f in bm.faces:
                f.material_index = m
        me = bpy.data.meshes.new('_tmp')
        bm.to_mesh(me)
        bm.free()
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
    return out


def tilt(bm, about, x=0.0, y=0.0, z=0.0):
    R = (Matrix.Translation(about) @ Matrix.Rotation(math.radians(z), 4, 'Z') @ Matrix.Rotation(math.radians(y), 4, 'Y')
         @ Matrix.Rotation(math.radians(x), 4, 'X') @ Matrix.Translation(-Vector(about)))
    bmesh.ops.transform(bm, matrix=R, verts=bm.verts)
    return bm


def own(f):
    return f.material_index


def cape(name, hem, mats, mat_of, cols=(0.0, 26.0), n=(40, 18), off=0.004, top=0.0, thick=0.012):
    """A cape hung from the cloak. hem(u) is the row where the column u ends; off a distance or off(u, v)."""
    N, M = n
    cl = bpy.data.objects['Cloak']
    bm = bmesh.new()
    uv = []
    grid = []
    for j in range(M + 1):
        row = []
        for i in range(N + 1):
            u = cols[0] + (cols[1] - cols[0]) * i / N
            v = top + (hem(u) - top) * j / M
            row.append(bm.verts.new((0, 0, 0)))
            uv.append((u, v, off(u, v) if callable(off) else off))
        grid.append(row)
    bm.verts.index_update()
    for j in range(M):
        for i in range(N):
            f = bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
            q = [uv[x.index] for x in f.verts]
            f.material_index = mat_of(sum(a[0] for a in q) / 4, sum(a[1] for a in q) / 4)
    kill(name)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob.parent, ob.parent_type, ob.parent_bone = cl.parent, cl.parent_type, cl.parent_bone
    ob.matrix_parent_inverse = cl.matrix_parent_inverse.copy()
    ob.matrix_basis = cl.matrix_basis.copy()
    ob['capa_uv'] = [c for t in uv for c in t]
    s = ob.modifiers.new('Grosor', 'SOLIDIFY')
    s.thickness = thick
    s.offset = 1.0
    follow = bpy.app.driver_namespace['HL']['follow_cloak']
    follow(ob)
    return ob


def shell(name, src, keep, margin, mats, mat_of=None, cuts=(), weights='Tunic', solid=0.006, reach=0.06, passes=3,
          edit=None, under=False, levels=1):
    """A piece grown from the body or the tunic at rest: the faces that pass keep(co, groups), cut by planes."""
    bm = region(src, keep)
    for co, no in cuts:
        cut(bm, Vector(co), Vector(no))
    wrap(bm, bvh_of(['Tunic', 'Body', 'Gloves'] if weights != 'Body' else ['Tunic', 'Body', 'Gloves']), margin,
         reach=reach, passes=passes, under=over() if under else None)
    if edit:
        edit(bm)
    return make(name, bm, mats, weights, solid=solid, levels=levels, mat_of=mat_of)


def hood_copy(name, mats, move, mat_of=None, thick=0.012):
    """The red hood's mesh with its vertices moved: move(i, co) -> co."""
    kill(name)
    src = bpy.data.objects['Hood']
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = ob.data.name = name
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.clear()
    for m in mats:
        ob.data.materials.append(bpy.data.materials[m])
    for i, v in enumerate(ob.data.vertices):
        v.co = move(i, v.co.copy())
    for p in ob.data.polygons:
        p.material_index = mat_of(p) if mat_of else 0
    for m in ob.modifiers:
        if m.type == 'SOLIDIFY':
            m.thickness = thick
    return ob


def shoulders(name, low, margin, mats, mat_of=None, half=0.225, edit=None, high=1.47):
    """A cape over the shoulders, closed in front: low(co) is the height of its hem."""
    def e(bm):
        for v in bm.verts:
            z = low(v.co)
            if v.co.z < z:
                v.co.z = z
        if edit:
            edit(bm)
    return shell(name, 'Tunic', lambda co, gw: co.z > 0.98 and abs(co.x) < half + 0.03, margin, mats, mat_of,
                 cuts=[((0, 0, 1.00), (0, 0, 1)), ((-half, 0, 0), (1, 0, 0)), ((half, 0, 0), (-1, 0, 0))], edit=e)


def spikes(points, length, r=0.02, seed=1, sag=0.5):
    """Tufts of fur: thin cones from [(point, direction)], a little uneven."""
    rnd = random.Random(seed)
    parts = []
    for p, d in points:
        d = Vector(d).normalized() + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), -sag + rnd.uniform(-0.2, 0.2)))
        L = length * rnd.uniform(0.7, 1.25)
        p = Vector(p)
        parts.append(bar(p - d.normalized() * 0.015, p + d.normalized() * L, r * rnd.uniform(0.8, 1.2), 0.002, seg=5))
    return join(*parts)


# ---------------------------------------------------------------------------------------------- the body without a coat
def front_y(x, z):
    """Where the front of the body is at (x, z)."""
    t = bvh_of(['Body'])
    hit, _, _, _ = t.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)), 2.0)
    return hit.y if hit else -0.09


def build_face():
    made = []
    head = lambda co, gw: dominant(gw) in ('head', 'crown', 'neck')
    made.append(shell('H_Cara', 'Body', lambda co, gw: co.z > 1.37 and abs(co.x) < 0.09, 0.004, ['H_Piel'], weights='Body',
                      cuts=[((0, 0, 1.40), (0, 0, 1))], solid=0.0, levels=0, passes=1))

    def hair(bm):                        # a mop: uneven, longer at the nape
        for v in bm.verts:
            n = noise.noise(v.co * 16.0)
            v.co += v.normal * (0.007 * n)
    made.append(shell('H_Pelo', 'Body', lambda co, gw: head(co, gw) and (co.z > 1.612 or (co.y > 0.012 and co.z > 1.50)), 0.013,
                      ['H_Pelo'], weights='Body', solid=0.004, passes=1, edit=hair))
    eyes = []
    for s in (-1, 1):
        x = 0.036 * s
        eyes.append(blob((x, front_y(x, 1.575) - 0.004, 1.575), (0.014, 0.008, 0.016), seg=8, rings=5))
    made.append(rigid('H_Ojos', 'head', join(*eyes), ['H_Ojo']))
    # inside a hood there is no face: a black hollow and the two eyes that glow (Eye.L, Eye.R)
    made.append(shell('S_Rostro', 'Body', lambda co, gw: head(co, gw) and co.z > 1.42, 0.009, ['S_Negro'], weights='Body',
                      cuts=[((0, 0, 1.44), (0, 0, 1))], solid=0.0, levels=0, passes=1))
    return made


# ---------------------------------------------------------------------------------------------- the eight
def build_capote_luto():
    """Gravedigger: a wide black hat, a cape of mourning to the calves with the clay of the graves on its hem, a
    short cape over the shoulders and a strip of linen at the neck."""
    hat = join((lathe([(0.250, 0.000), (0.245, 0.014), (0.118, 0.020), (0.112, 0.085), (0.098, 0.118), (0.060, 0.128)], seg=18,
                      at=(0, -0.004, 1.652), wave=lambda a, r: -0.030 * (r / 0.25) ** 2 * abs(math.cos(a)) if r > 0.2 else 0.0), 0),
               (lathe([(0.1245, 0.016), (0.1215, 0.060)], seg=18, at=(0, -0.004, 1.652)), 1))
    tilt(hat, (0, 0, 1.65), x=5)
    return [rigid('capote_Sombrero', 'crown', hat, ['C_Sombrero', 'C_Luto'], own),
            cape('capote_Manto', lambda u: 13.2 + 0.35 * math.sin(u * 2.1), ['C_Luto', 'C_Barro'],
                 lambda u, v: 1 if v > 11.6 + 0.5 * math.sin(u * 1.7) + 0.4 * math.sin(u * 3.9) else 0, off=0.004),
            shoulders('capote_Esclavina', lambda co: 1.175 + 0.10 * (abs(co.x) / 0.225) ** 2, 0.040, ['C_LutoClaro']),
            rigid('capote_Panuelo', 'neck', lathe([(0.082, 0.0), (0.096, 0.022), (0.080, 0.046)], seg=14, at=(0, 0.0, 1.425)),
                  ['C_Lienzo'])]


def build_capa_corta():
    """Thief: a hood with a long tail and a short cape, longer on one side, mended, that leaves the legs free."""
    def move(i, co):
        co = Vector((co.x * 0.94, co.y, co.z))
        if i in (10, 11):
            co.z += 0.015
        if i in (16, 17, 18, 19):            # the tail of the hood hangs further down
            co.z -= 0.10
            co.y += 0.03
        return co
    rnd = random.Random(4)
    tears = [rnd.uniform(-0.5, 0.5) for _ in range(28)]

    def hem(u):
        k = int(min(26, u))
        return 5.6 + 2.6 * (1.0 - u / 26.0) + (tears[k] * (1 - (u - k)) + tears[k + 1] * (u - k)) * 1.3

    def m(u, v):
        if 16.0 < u < 19.6 and 3.0 < v < 5.0:
            return 1
        if 6.4 < u < 9.4 and 5.4 < v < 7.2:
            return 1
        return 2 if v < 0.9 else 0
    return [hood_copy('corta_Capucha', ['C_Pizarra'], move),
            cape('corta_Capa', hem, ['C_Pizarra', 'C_Remiendo', 'C_PizarraClara'], m, n=(52, 12), off=0.004),
            rigid('corta_Bufanda', 'neck', lathe([(0.080, 0.0), (0.100, 0.020), (0.092, 0.052), (0.074, 0.062)], seg=14,
                                                  at=(0, -0.006, 1.408)), ['C_PizarraClara'])]


def build_manto_hierbas():
    """Herbalist: a straw hat, an olive shawl crossed in front and pointed behind, and bunches of what he picked."""
    crown = lathe([(0.265, 0.000), (0.262, 0.012), (0.224, 0.025), (0.186, 0.038), (0.150, 0.050), (0.110, 0.066), (0.098, 0.110),
                   (0.050, 0.138)], seg=20, at=(0, -0.004, 1.632), wave=lambda a, r: 0.012 * math.sin(3 * a) if r > 0.2 else 0.0)
    for f in crown.faces:                 # plaited in rounds: one light, one dark
        c = f.calc_center_median()
        f.material_index = 3 if 0.186 < math.hypot(c.x, c.y + 0.004) < 0.226 else 0
    hat = join(crown,
               (lathe([(0.1165, 0.058), (0.1110, 0.086)], seg=18, at=(0, -0.004, 1.632)), 1),
               (blob((0.100, -0.075, 1.735), (0.030, 0.030, 0.050), seg=7, rings=5), 1),
               (blob((0.120, -0.055, 1.778), (0.022, 0.022, 0.024), seg=6, rings=4), 2))
    tilt(hat, (0, 0, 1.63), x=4)

    def bunch(p, s, k):
        """A bunch hung upside down: stalks tied above, leaves below, a few flowers."""
        x, y, z = p
        return [(bar((x, y, z), (x, y, z - 0.05 * s), 0.012 * s, 0.026 * s), 1),
                (blob((x, y, z - 0.105 * s), (0.050 * s, 0.045 * s, 0.075 * s), seg=8, rings=6, lump=0.5, seed=k), 0),
                (blob((x + 0.016, y + 0.028, z - 0.165 * s), (0.026 * s, 0.026 * s, 0.028 * s), seg=6, rings=4), 2)]
    low = []
    for k, (x, y, z, s) in enumerate([(-0.215, 0.020, 0.985, 1.3), (-0.185, 0.120, 0.975, 1.2), (0.165, 0.130, 0.975, 1.2),
                                      (0.075, 0.185, 0.970, 1.35), (-0.060, 0.190, 0.965, 1.35)]):
        low += bunch((x, y, z), s, k)
    return [rigid('manto_Sombrero', 'crown', hat, ['C_Paja', 'C_ParcheVerde', 'C_Flor', 'C_PajaOscura'], own),
            cape('manto_Chal', lambda u: 4.6 + 2.4 * max(0.0, 1.0 - abs(u - 13.0) / 11.0) + 0.40 * math.sin(u * 2.7),
                 ['C_Oliva', 'C_OlivaOscura'], lambda u, v: 1 if v > 3.9 + 2.4 * max(0.0, 1.0 - abs(u - 13.0) / 11.0) else 0,
                 n=(52, 14), off=0.006),
            shoulders('manto_Cruce', lambda co: 1.10 + 0.55 * abs(co.x) if co.y < 0 else 1.18, 0.040, ['C_Oliva', 'C_OlivaOscura'],
                      mat_of=lambda f: 1 if abs(f.calc_center_median().x + 0.45 * (f.calc_center_median().z - 1.20)) < 0.020
                      and f.calc_center_median().y < 0 else 0),
            rigid('manto_Atados', 'waist', join(*low), ['C_ParcheVerde', 'C_PajaOscura', 'C_Flor'], own)]


def skirt(name, z0, z1, a0, a1, r, mats, mat_of, n=(12, 8), wave=0.0):
    """A hanging front (an apron, the fall of a habit): a sheet round the front from angle a0 to a1 (0 = straight ahead,
    + = his left), from z0 to z1. It hangs from the hips and is carried by both thighs, more by the nearer one."""
    N, M = n
    kill(name)
    bm = bmesh.new()
    grid = []
    for j in range(M + 1):
        t = j / M
        row = []
        for i in range(N + 1):
            a = math.radians(a0 + (a1 - a0) * i / N)
            rx, ry = r(t)
            w = wave * t * math.sin(5 * a)
            row.append(bm.verts.new(((rx + w) * math.sin(a), -(ry + w) * math.cos(a), z0 + (z1 - z0) * t)))
        grid.append(row)
    bm.verts.index_update()
    for j in range(M):
        for i in range(N):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.material_index = mat_of(f.calc_center_median())
    me = bpy.data.meshes.new(name)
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
    g = {b: ob.vertex_groups.new(name=b) for b in ('waist', 'pelvis', 'kn.R', 'kn.L')}
    for v in me.vertices:
        t = max(0.0, min(1.0, (0.92 - v.co.z) / 0.30))
        s = max(0.0, min(1.0, 0.5 + v.co.x / 0.20))
        g['waist'].add([v.index], (1 - t), 'REPLACE')
        g['kn.L'].add([v.index], t * s, 'REPLACE')
        g['kn.R'].add([v.index], t * (1 - s), 'REPLACE')
    a = ob.modifiers.new('Armature', 'ARMATURE')
    a.object = RIG
    w = ob.modifiers.new('Piernas', 'SHRINKWRAP')       # a leg that comes forward carries the cloth, never goes through it
    w.target = bpy.data.objects['Body']
    w.wrap_method = 'NEAREST_SURFACEPOINT'
    w.wrap_mode = 'OUTSIDE'
    w.offset = 0.022
    ob.modifiers.new('Suave', 'SMOOTH').iterations = 2
    s = ob.modifiers.new('Grosor', 'SOLIDIFY')
    s.thickness = 0.008
    s.offset = 1.0
    return ob


def build_delantal():
    """Barber surgeon: a linen cap and a linen apron down to the knees, stained, over a dark coat; the ties cross on his
    back. No cape: he works with his hands."""
    head = lambda co, gw: dominant(gw) in ('head', 'crown')
    cap = shell('delantal_Cofia', 'Body', lambda co, gw: head(co, gw) and (co.z > 1.600 or (co.y > 0.02 and co.z > 1.515)), 0.030,
                ['C_Lino'], weights='Body', solid=0.006, passes=1)

    def blood(c):
        n = noise.noise(Vector((c.x * 9.0 + 3.1, c.z * 7.0, 0.7)))
        return 1 if n > 0.16 and c.z < 1.24 and abs(c.x) < 0.17 else 0
    coat = shell('delantal_Casaca', 'Tunic', lambda co, gw: True, 0.026, ['C_Casaca'],
                 edit=lambda bm: None)
    bib = shell('delantal_Peto', 'Tunic', lambda co, gw: co.y < 0.03 and 0.90 < co.z < 1.36 and abs(co.x) < 0.17, 0.040,
                ['C_Lino', 'C_Sangre'], cuts=[((0, 0, 0.94), (0, 0, 1)), ((0, 0, 1.335), (0, 0, -1)), ((-0.115, 0, 0), (1, 0, 0)),
                                              ((0.115, 0, 0), (-1, 0, 0))], mat_of=lambda f: blood(f.calc_center_median()))
    front = skirt('delantal_Falda', 1.00, 0.50, -78, 78, lambda t: (0.185 + 0.035 * t, 0.150 + 0.045 * t), ['C_Lino', 'C_Sangre'], blood,
                  n=(20, 12))

    def back(f):
        c = f.calc_center_median()
        k = (c.z - 1.00) / 0.36
        cross = min(abs(c.x - (0.13 - 0.26 * k)), abs(c.x + (0.13 - 0.26 * k)))
        return cross < 0.022 or 0.985 < c.z < 1.03
    ties = region('Tunic', lambda co, gw: co.y > -0.02 and 0.94 < co.z < 1.40 and abs(co.x) < 0.17)
    bmesh.ops.subdivide_edges(ties, edges=list(ties.edges), cuts=2, use_grid_fill=True)
    ties.normal_update()
    bmesh.ops.delete(ties, geom=[f for f in ties.faces if not back(f)], context='FACES')
    wrap(ties, bvh_of(['Tunic', 'Body']), 0.040, passes=0)
    straps = make('delantal_Tiras', ties, ['C_Lino'], 'Tunic', solid=0.006, levels=0)
    bow = join(blob((0.045, 0.165, 1.008), (0.042, 0.020, 0.026), seg=8, rings=5), blob((-0.045, 0.165, 1.008), (0.042, 0.020, 0.026), seg=8, rings=5),
               bar((0.016, 0.165, 1.00), (0.050, 0.185, 0.80), 0.017, 0.021), bar((-0.016, 0.165, 1.00), (-0.040, 0.185, 0.84), 0.017, 0.021))
    return [cap, coat, bib, front, straps, rigid('delantal_Lazo', 'waist', bow, ['C_Lino'])]


def build_sayal():
    """Penitent: a pointed hood and a habit of sackcloth tied with a rope, a cross of ash on the back."""
    def move(i, co):
        if i in (10, 11):
            co.z += 0.115
            co.y += 0.050
            co.x *= 0.55
        if i in (12, 13, 14, 15):
            co.z += 0.045
            co.y += 0.020
        return co

    def cross(u, v):
        if v < 0.8:
            return 1
        if abs(u - 13.0) < 1.35 and 2.0 < v < 9.6:
            return 2
        if abs(u - 13.0) < 5.0 and 3.7 < v < 5.3:
            return 2
        return 0
    habit = shell('sayal_Pecho', 'Tunic', lambda co, gw: True, 0.030, ['C_Saco'])
    fall = skirt('sayal_Falda', 0.98, 0.34, -95, 95, lambda t: (0.190 + 0.060 * t, 0.155 + 0.060 * t), ['C_Saco'], lambda c: 0,
                 n=(22, 12), wave=0.010)
    rope = join(lathe([(0.205, 0.0), (0.216, 0.016), (0.205, 0.032)], seg=20, at=(0, 0, 0.985), squash=0.80),
                bar((-0.050, -0.178, 0.99), (-0.062, -0.205, 0.66), 0.013), bar((-0.085, -0.170, 0.99), (-0.100, -0.198, 0.74), 0.013),
                blob((-0.062, -0.205, 0.655), (0.022, 0.022, 0.026), seg=6, rings=4), blob((-0.100, -0.198, 0.735), (0.022, 0.022, 0.026), seg=6, rings=4),
                blob((-0.056, -0.190, 0.84), (0.020, 0.020, 0.020), seg=6, rings=4))
    return [hood_copy('sayal_Capucha', ['C_Saco'], move),
            cape('sayal_Manto', lambda u: 12.6 + 0.5 * math.sin(u * 2.3) + 0.4 * math.sin(u * 5.1), ['C_Saco', 'C_SacoClaro', 'C_Ceniza'], cross,
                 n=(54, 28), off=0.004),
            habit, fall, rigid('sayal_Soga', 'waist', rope, ['C_Soga'])]


def build_gaban():
    """Pedlar: a coat of patches, a soft hat with a feather, and on his back what was saved of the business: a bundle, a
    rolled blanket and a pan."""
    hat = join((lathe([(0.225, 0.000), (0.222, 0.016), (0.118, 0.020), (0.120, 0.075), (0.088, 0.128), (0.030, 0.135)], seg=18,
                      at=(0, -0.004, 1.648), wave=lambda a, r: (0.055 * max(0.0, math.cos(a - 0.5)) - 0.030 * max(0.0, -math.cos(a - 0.5))) if r > 0.2 else 0.0), 0),
               (lathe([(0.1215, 0.018), (0.1235, 0.046)], seg=18, at=(0, -0.004, 1.648)), 1),
               (bar((0.115, 0.020, 1.675), (0.165, 0.160, 1.850), 0.016, 0.026, seg=5), 2),
               (bar((0.165, 0.160, 1.850), (0.150, 0.215, 1.875), 0.026, 0.004, seg=5), 2))
    tilt(hat, (0, 0, 1.65), x=3, y=-4)
    MATS = ['C_Pano', 'C_ParcheRojo', 'C_ParcheVerde', 'C_ParcheAzul', 'C_ParcheOcre']

    def patch(a, b):
        n = noise.cell(Vector((a + 0.37, b + 0.21, 5.3)))
        return 0 if n < 0.38 else 1 + min(3, int((n - 0.38) / 0.155))

    def of(f):
        c = f.calc_center_median()
        a = math.atan2(c.y, c.x) * 0.20
        return patch(math.floor(a / 0.125), math.floor(c.z / 0.115))
    coat = shell('gaban_Cuerpo', 'Tunic', lambda co, gw: True, 0.030, MATS, mat_of=of)
    tails = cape('gaban_Faldon', lambda u: 9.4 + 0.3 * math.sin(u * 2.0), MATS,
                 lambda u, v: patch(math.floor(u / 3.1) + 20, math.floor(v / 1.75) + 7), n=(52, 18), off=-0.010, top=0.6)
    X = 0.0
    pack = join((blob((X, 0.275, 1.185), (0.195, 0.135, 0.215), seg=12, rings=8, lump=0.35, seed=2), 0),
                (blob((X - 0.02, 0.285, 1.365), (0.150, 0.110, 0.095), seg=10, rings=6, lump=0.3, seed=6), 1),
                (bar((-0.285, 0.245, 1.470), (0.285, 0.245, 1.470), 0.072, seg=10), 2),
                (bar((-0.200, 0.245, 1.470), (-0.140, 0.245, 1.470), 0.0755, seg=10), 3),
                (bar((0.140, 0.245, 1.470), (0.200, 0.245, 1.470), 0.0755, seg=10), 3),
                (bar((-0.095, 0.245, 1.470), (-0.070, 0.245, 1.470), 0.078, seg=10), 5),
                (bar((0.070, 0.245, 1.470), (0.095, 0.245, 1.470), 0.078, seg=10), 5),
                (tilt(lathe([(0.082, 0.0), (0.090, 0.020)], seg=12, at=(0.225, 0.290, 1.130)), (0.225, 0.290, 1.130), y=90, z=20), 4),
                (bar((0.228, 0.296, 1.215), (0.200, 0.262, 1.350), 0.011), 4))
    straps = region('Tunic', lambda co, gw: co.y < 0.03 and 1.02 < co.z < 1.44 and 0.03 < abs(co.x) < 0.17)
    bmesh.ops.delete(straps, geom=[f for f in straps.faces if not 0.085 < abs(f.calc_center_median().x) < 0.135], context='FACES')
    wrap(straps, bvh_of(['Tunic', 'Body']), 0.044, passes=0)
    return [rigid('gaban_Sombrero', 'crown', hat, ['C_Pano', 'C_ParcheAzul', 'C_Pluma'], own), coat, tails,
            rigid('gaban_Fardo', 'upchest', pack, ['C_Lona', 'C_ParcheVerde', 'C_ParcheAzul', 'C_ParcheRojo', 'C_Hierro', 'C_Casaca'], own),
            make('gaban_Correas', straps, ['C_Casaca'], 'Tunic', solid=0.008, levels=0)]


def build_piel():
    """Hunter: the whole hide of a wolf. Its head is the hood (ears, brow and muzzle over his face), the forelegs hang in
    front, the dark back runs down to the tail."""
    def move(i, co):
        co = Vector((co.x * 1.06, co.y, co.z))
        if i in (6, 7):                          # the brow comes forward
            co.y -= 0.030
            co.z += 0.012
        if i in (12, 13, 14, 15, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 16, 17, 18, 19):
            co.y -= 0.045                        # no tail on this hood
        return co
    hood = hood_copy('piel_Capucha', ['C_Lobo', 'C_LoboLomo'], move,
                     mat_of=lambda p: 1 if abs(p.center.x) < 0.05 and p.center.y > -0.05 else 0, thick=0.020)
    skull = join((bar((-0.078, 0.010, 1.735), (-0.112, 0.000, 1.850), 0.040, 0.004, seg=6), 0),
                 (bar((0.078, 0.010, 1.735), (0.112, 0.000, 1.850), 0.040, 0.004, seg=6), 0),
                 (bar((-0.080, -0.022, 1.745), (-0.108, -0.026, 1.815), 0.020, 0.003, seg=5), 2),
                 (bar((0.080, -0.022, 1.745), (0.108, -0.026, 1.815), 0.020, 0.003, seg=5), 2),
                 (bar((0, -0.105, 1.725), (0, -0.245, 1.668), 0.056, 0.030, seg=8), 1),
                 (blob((0, -0.250, 1.672), (0.020, 0.016, 0.016), seg=6, rings=4), 3),
                 (blob((-0.052, -0.135, 1.738), (0.013, 0.012, 0.012), seg=6, rings=4), 3),
                 (blob((0.052, -0.135, 1.738), (0.013, 0.012, 0.012), seg=6, rings=4), 3))
    rnd = random.Random(11)
    fringe = [rnd.uniform(0.0, 1.0) for _ in range(60)]

    def hem(u):
        """The outline of a hide: hind legs at the sides, the tail in the middle."""
        a = abs(u - 13.0)
        z = 8.4
        z = max(z, 11.2 - 1.3 * abs(a - 8.2)) if a > 5.0 else z
        z = max(z, 13.4 - 2.6 * a) if a < 2.2 else z
        k = int(u * 2) % 59
        return z + 0.55 * fringe[k] - (0.9 if a > 11 else 0.0)

    def fur(u, v):
        a = abs(u - 13.0)
        if a < 1.9 + 0.35 * math.sin(v * 2.0):
            return 1
        return 2 if v > hem(u) - 1.0 or a > 11.6 else 0
    ruff = shoulders('piel_Hombros', lambda co: 1.185 + 0.05 * (abs(co.x) / 0.225) ** 2, 0.045, ['C_Lobo', 'C_LoboClaro'],
                     mat_of=lambda f: 1 if f.calc_center_median().z < 1.235 else 0)
    pts = []
    for k in range(30):
        a = 2 * math.pi * k / 30
        pts.append(((0.245 * math.cos(a), 0.165 * math.sin(a), 1.31 - 0.05 * abs(math.cos(a))), (math.cos(a), math.sin(a), -0.3)))
    for k in range(18):
        a = 2 * math.pi * k / 18
        pts.append(((0.150 * math.cos(a), 0.130 * math.sin(a), 1.43), (math.cos(a), math.sin(a), 0.1)))
    tufts = rigid('piel_Mechones', 'upchest', spikes(pts, 0.075, 0.026, seed=3), ['C_Lobo', 'C_LoboClaro'],
                  mat_of=lambda f: 1 if int(f.calc_center_median().x * 23 + f.calc_center_median().y * 31) % 3 == 0 else 0)
    paws = join((bar((-0.080, -0.150, 1.300), (-0.105, -0.185, 1.030), 0.034, 0.026, seg=7), 0),
                (bar((0.080, -0.150, 1.300), (0.105, -0.185, 1.060), 0.034, 0.026, seg=7), 0),
                (blob((-0.107, -0.188, 1.015), (0.032, 0.028, 0.036), seg=7, rings=5), 1),
                (blob((0.107, -0.188, 1.045), (0.032, 0.028, 0.036), seg=7, rings=5), 1))
    return [hood, rigid('piel_Cabeza', 'crown', skull, ['C_Lobo', 'C_LoboClaro', 'C_LoboLomo', 'S_Negro'], own),
            cape('piel_Lomo', hem, ['C_Lobo', 'C_LoboLomo', 'C_LoboClaro'], fur, n=(104, 20), off=0.006, thick=0.022),
            ruff, tufts, rigid('piel_Patas', 'upchest', paws, ['C_Lobo', 'C_LoboClaro'], own)]


BUILD = {'capote_luto': build_capote_luto, 'capa_corta': build_capa_corta, 'manto_hierbas': build_manto_hierbas,
         'delantal_cirujano': build_delantal, 'sayal_penitente': build_sayal, 'gaban_buhonero': build_gaban,
         'piel_lobo': build_piel}


def build_coats(only=None):
    """Builds the face and the coats (or only those listed). Returns {coat: [object names]}."""
    _OVER.clear()
    coat_materials()
    bpy.app.driver_namespace['HL']['set_cloak']((0, 0, 0))
    out = {}
    with Rest():
        if not only:
            out['cuerpo'] = [o.name for o in build_face()]
        for k, fn in BUILD.items():
            if not only or k in only:
                out[k] = [o.name for o in fn()]
    return out
