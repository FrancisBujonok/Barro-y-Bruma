# Barro y Bruma - two places of the start of chapter 1, in the building pipeline (real metres, scaled 1.4 in Unity):
#   'carruaje'  Carruaje roto (k2): the passenger coach of the start menu, now in the game. It lies on its side in
#               the ditch south of the road, undercarriage to the camera, a front wheel off, the traces cut, the
#               trunks fallen from the roof (one burst open where the cargo of the coach, k41, is picked up) and
#               the coach lamp fallen on the mud, still burning.
#   'derrumbe'  Derrumbe del paso (k59): the rockslide that closed the pass the coach came through. A heap of
#               boulders and scree from cliff to cliff across the road, broken pines, the ruts going under it.
#               The origin is the east face (where the walkable road meets the blocked cells); it runs west.
# Use (edificio_kit.py first): build_all(kind); ground(); unwrap(PIECES); bake([PIECES], 1024, png);
#                              export(json, meta(), PARTS)
import math, random
from mathutils import Vector, Euler

LEAF = ['1f2a1f', '2b3a2a', '3b4a33', '4f5c40']
for _h in LEAF:
    if _h not in PALETTE:
        PALETTE.append(_h)

K = {}
OBS = []
SEARCH = []
LIGHTS = []


def mats():
    pmat('mud', 'noise', ['141210', '1f1c1a', '2a2420', '3d332b'], scale=2.5)
    pmat('scree', 'dirt', ['2a2420', '3d332b', '3f3e3b', '594a3c', '6e6c66'], scale=1.4)
    pmat('stone', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=1.6, grime=0.4,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.66})
    pmat('boulder', 'noise', ['141210', '2a2420', '3f3e3b', '6e6c66', '7d8584'], scale=1.6, grime=0.4, detail=5.0,
         moss={'cols': ['141210', '2b3a2a', '3b4a33'], 'cut': 0.64})
    pmat('fresh', 'noise', ['3f3e3b', '6e6c66', '7d8584', '9a968c'], scale=2.2, detail=5.0)
    pmat('bark', 'logs', ['141210', '2a2420', '3d332b', '594a3c'], scale=1.0)
    pmat('wood_cut', 'noise', ['594a3c', '7a6650', '9c8a70', 'b08a6a'], scale=5.0)
    pmat('pine', 'noise', ['141210', '1f2a1f', '2b3a2a', '3b4a33'], scale=2.5)
    pmat('roots', 'noise', ['141210', '2a2420', '3d332b'], scale=4.0)
    # the coach: black lacquer gone dull, a rust-red stripe, brass fittings
    pmat('coach', 'noise', ['141210', '1f1c1a', '2a2420', '2f3436'], scale=3.0)
    pmat('coach_panel', 'planks', ['141210', '2a2420', '2f3436', '3f3e3b'], size=(1.8, 0.24), axes='xz', mortar=0.02, grime=0.3)
    pmat('coach_trim', 'flat', ['3e1a18', '6b2a24', '6b2a24'])
    pmat('brass', 'noise', ['594a3c', '7a6650', 'b08a6a'], scale=8.0)
    pmat('glass', 'flat', ['141210', '2f3436', '4f5a5c'])
    pmat('wheel', 'noise', ['2a2420', '3d332b', '594a3c'], scale=3.0)
    pmat('iron', 'flat', ['141210', '2f3436', '3f3e3b'])
    pmat('wood', 'noise', ['2a2420', '3d332b', '594a3c'], scale=3.0)
    pmat('wood_light', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=3.0)
    pmat('leather', 'noise', ['141210', '2a2420', '3d332b'], scale=5.0)
    pmat('cloth_r', 'stripes', ['3e1a18', '6b2a24', '3d332b', '6b2a24'], scale=2.5, dir='Y')
    pmat('linen', 'noise', ['594a3c', '6e6c66', '9a968c'], scale=5.0)
    pmat('paper', 'flat', ['9a968c', 'c4bfb2', 'c4bfb2'])
    pmat('flame', 'flat', ['d2ac88', 'e6e2d4', 'd2ac88'], glow=True)


def boxc(name, c, half, mat, part='main', rot=(0, 0, 0)):
    c, h = Vector(c), Vector(half)
    return box(name, c - h, c + h, mat, part, rot=rot)


def patch(name, cx, cy, rx, ry, mat, part, seed, z=0.006):
    """An irregular flat patch on the ground (mud, scree)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    c = bm.verts.new((0, 0, z))
    n = 16
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = rnd.uniform(0.75, 1.15)
        vs.append(bm.verts.new((rx * k * math.cos(a), ry * k * math.sin(a), z)))
    for i in range(n):
        bm.faces.new((c, vs[i], vs[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return _obj(name, bm, mat, part, loc=(cx, cy, 0))


def hull(name, c, size, seed, mat, part='main', n=22, jag=0.22, under=0.35, rot=(0, 0, 0)):
    """A broken block of rock: the convex hull of points on a squashed ellipsoid (flat faces, like split stone)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    vs = []
    for _ in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        if d.length < 1e-6:
            continue
        d.normalize()
        k = 1.0 + rnd.uniform(-jag, jag)
        p = Vector((d.x * size[0] * k, d.y * size[1] * k, d.z * size[2] * k))
        if p.z < 0:
            p.z *= under
        vs.append(bm.verts.new(p))
    res = bmesh.ops.convex_hull(bm, input=vs)
    junk = list(set(res['geom_interior']) | set(res['geom_unused']))
    bmesh.ops.delete(bm, geom=[g for g in junk if isinstance(g, bmesh.types.BMVert)], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return _obj(name, bm, mat, part, loc=c, rot=rot)


def wheel(name, c, rot, r, broken=0, spokes=10, parent=None):
    """A coach wheel lying in its local XZ plane; rot turns it."""
    E = Euler(rot).to_matrix()
    c = Vector(c)
    obs = []
    n = 16
    for k in range(n - broken):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + E @ Vector((r * math.cos(a0), 0, r * math.sin(a0)))
        p1 = c + E @ Vector((r * math.cos(a1), 0, r * math.sin(a1)))
        obs.append(cyl('%s_rim%d' % (name, k), p0, p1, 0.05, 'wheel', 'main', sides=5))
        obs.append(cyl('%s_tyre%d' % (name, k), p0 + (p0 - c).normalized() * 0.04, p1 + (p1 - c).normalized() * 0.04, 0.025, 'iron', 'main', sides=4))
    for k in range(spokes - (2 if broken else 0)):
        a = 2 * math.pi * k / spokes
        obs.append(cyl('%s_sp%d' % (name, k), c, c + E @ Vector((r * 0.95 * math.cos(a), 0, r * 0.95 * math.sin(a))), 0.025, 'wheel', 'main', sides=4))
    obs.append(cyl('%s_hub' % name, c + E @ Vector((0, -0.13, 0)), c + E @ Vector((0, 0.13, 0)), 0.1, 'brass', 'main', sides=8))
    if parent:
        for o in obs:
            o.parent = parent
    return obs


# ------------------------------------------------------------------------------------------------ the coach

def coach_body():
    """Built upright (long axis X, front to +X), parented to an empty that tips it onto its left side."""
    root = bpy.data.objects.new('Carruaje', None)
    bpy.context.scene.collection.objects.link(root)
    P = []
    L, W, Hb = 2.3, 1.45, 1.35
    z0 = 0.75
    prof = [(-L / 2, z0 + 0.15), (-L / 2 + 0.25, z0), (L / 2 - 0.25, z0), (L / 2, z0 + 0.15),
            (L / 2 + 0.06, z0 + Hb), (-L / 2 - 0.06, z0 + Hb)]
    P.append(prism('body', prof, 'y', -W / 2, W / 2, 'coach_panel', 'main'))
    P.append(boxc('roof', (0, 0, z0 + Hb + 0.05), (L / 2 + 0.14, W / 2 + 0.08, 0.05), 'coach'))
    for s in (-1, 1):
        P.append(cyl('rail_%d' % s, (-L / 2, s * (W / 2 - 0.02), z0 + Hb + 0.28), (L / 2, s * (W / 2 - 0.02), z0 + Hb + 0.28), 0.022, 'brass', 'main', sides=5))
        for k in range(5):
            x = -L / 2 + L * k / 4
            P.append(cyl('railpost_%d_%d' % (s, k), (x, s * (W / 2 - 0.02), z0 + Hb + 0.1), (x, s * (W / 2 - 0.02), z0 + Hb + 0.28), 0.016, 'brass', 'main', sides=4))
    # the side that now faces the sky (left, y-) gets the door, the stripe and the windows; the other lies in the mud
    s = -1
    y = s * (W / 2 + 0.01)
    P.append(boxc('stripe', (0, y, z0 + 0.55), (L / 2 - 0.05, 0.014, 0.06), 'coach_trim'))
    P.append(boxc('door', (0.05, y, z0 + 0.62), (0.38, 0.018, 0.55), 'coach'))
    P.append(boxc('win', (0.05, y + s * 0.012, z0 + 0.9), (0.26, 0.012, 0.2), 'glass'))
    P.append(boxc('handle', (-0.25, y + s * 0.03, z0 + 0.62), (0.05, 0.02, 0.015), 'brass'))
    for x in (-L / 2 + 0.25, L / 2 - 0.25):
        P.append(boxc('sidewin_%d' % int(x * 10), (x, y + s * 0.006, z0 + 0.92), (0.16, 0.012, 0.17), 'glass'))
    P.append(boxc('stripe_low', (0, -y, z0 + 0.55), (L / 2 - 0.05, 0.014, 0.06), 'coach_trim'))
    # the driver's box, the footboard and the lamp left on the coach
    P.append(boxc('box', (L / 2 + 0.35, 0, z0 + 0.95), (0.32, W / 2 - 0.05, 0.12), 'coach'))
    P.append(boxc('seat', (L / 2 + 0.25, 0, z0 + 1.15), (0.2, W / 2 - 0.1, 0.06), 'leather'))
    P.append(boxc('foot', (L / 2 + 0.75, 0, z0 + 0.55), (0.18, W / 2 - 0.1, 0.03), 'wood'))
    for sy in (-1, 1):
        P.append(cyl('foot_st_%d' % sy, (L / 2 + 0.6, sy * 0.5, z0 + 0.85), (L / 2 + 0.85, sy * 0.5, z0 + 0.55), 0.025, 'iron', 'main', sides=4))
    P.append(boxc('lamp', (L / 2 + 0.08, -(W / 2 + 0.1), z0 + 1.15), (0.07, 0.07, 0.12), 'iron'))
    P.append(boxc('lampglass', (L / 2 + 0.08, -(W / 2 + 0.1), z0 + 1.15), (0.075, 0.05, 0.08), 'glass'))
    # the undercarriage, now facing the camera
    P.append(cyl('perch', (-L / 2 - 0.1, 0, z0 - 0.25), (L / 2 + 0.5, 0, z0 - 0.25), 0.06, 'wood', 'main', sides=6))
    ax_r, ax_f = -L / 2 + 0.35, L / 2 + 0.2
    rr, rf = 0.72, 0.55
    P.append(cyl('axle_r', (ax_r, -W / 2 - 0.15, rr), (ax_r, W / 2 + 0.15, rr), 0.05, 'iron', 'main', sides=6))
    for sy in (-1, 1):
        P.append(boxc('spring_%d' % sy, (ax_r, sy * 0.55, (rr + z0) / 2 + 0.02), (0.38, 0.035, 0.03), 'iron'))
        P.append(boxc('springf_%d' % sy, (ax_f - 0.1, sy * 0.5, z0 - 0.1), (0.3, 0.035, 0.03), 'iron'))
    # the upper rear wheel stands up into the air (lying as a disc); the lower one is crushed under the body
    P += wheel('wheel_up', (ax_r, -W / 2 - 0.2, rr), (0, 0, 0), rr)
    P += wheel('wheel_fl', (ax_f, -W / 2 - 0.15, rf), (0, 0.25, 0.18), rf, broken=3)
    P.append(cyl('axle_f', (ax_f, -W / 2 - 0.1, rf), (ax_f, 0.1, rf + 0.05), 0.045, 'iron', 'main', sides=6))
    P.append(cyl('axle_f_snap', (ax_f + 0.05, 0.25, rf + 0.08), (ax_f + 0.1, 0.55, rf - 0.05), 0.045, 'iron', 'main', sides=6))
    P.append(cyl('pole', (ax_f, 0, rf), (ax_f + 1.4, 0.15, rf - 0.35), 0.055, 'wood', 'main', sides=6))
    P.append(cyl('pole_splint', (ax_f + 1.4, 0.15, rf - 0.35), (ax_f + 1.6, 0.2, rf - 0.32), 0.035, 'wood_light', 'main', sides=4, r1=0.006))
    for o in P:
        o.parent = root
    # on its left side: upright z (the roof) goes north, the undercarriage south to the camera, a little nose-down
    root.rotation_euler = (math.radians(-90), math.radians(-6), 0)
    root.location = (0.0, -1.05, W / 2 + 0.02)
    bpy.context.view_layer.update()
    return root


def carruaje():
    mats()
    coach_body()
    # the ditch: dark mud under the coach and the ruts it ploughed coming off the road (to the north)
    patch('ditch', 0.2, -0.1, 2.6, 1.7, 'mud', 'main', 5, z=0.008)
    for k, x in enumerate((-0.7, 0.6)):
        boxc('rut_%d' % k, (x, 1.6, 0.012), (0.12, 1.0, 0.006), 'mud', rot=(0, 0, 0.15))
    OBS.append((-1.45, -0.55, 1.7, 1.05))
    OBS.append((1.7, -0.3, 2.6, 0.55))                 # the driver's box and the snapped axle
    rnd = random.Random(42)
    # the other front wheel, lying flat by the road
    wheel('wheel_loose', (2.9, 1.5, 0.06), (math.pi / 2, 0, 0.6), 0.55, broken=2)
    # trunks: one shut, one burst open (the cargo of the coach is picked up there: k41 lies 3 m south)
    t1 = (-1.9, -1.7)
    boxc('trunk_a', (t1[0], t1[1], 0.24), (0.42, 0.26, 0.24), 'leather', rot=(0, 0, 0.5))
    for k, dx in enumerate((-0.25, 0.25)):
        boxc('trunk_a_band%d' % k, (t1[0] + dx * math.cos(0.5), t1[1] + dx * math.sin(0.5), 0.24), (0.025, 0.27, 0.25), 'brass', rot=(0, 0, 0.5))
    OBS.append((t1[0] - 0.5, t1[1] - 0.45, t1[0] + 0.5, t1[1] + 0.45))
    t2 = (0.0, -3.0)
    boxc('trunk_b', (t2[0], t2[1], 0.14), (0.4, 0.25, 0.14), 'leather', rot=(0, 0, -0.3))
    boxc('trunk_b_lid', (t2[0] + 0.12, t2[1] + 0.4, 0.3), (0.4, 0.03, 0.24), 'leather', rot=(1.0, 0, -0.3))
    boxc('trunk_b_band', (t2[0], t2[1], 0.15), (0.03, 0.26, 0.15), 'brass', rot=(0, 0, -0.3))
    OBS.append((t2[0] - 0.45, t2[1] - 0.32, t2[0] + 0.45, t2[1] + 0.32))
    for k in range(6):
        x, y = t2[0] + rnd.uniform(-1.3, 1.5), t2[1] + rnd.uniform(-0.9, 0.9)
        boxc('cloth_%d' % k, (x, y, 0.03), (rnd.uniform(0.2, 0.4), rnd.uniform(0.15, 0.3), 0.014), rnd.choice(('cloth_r', 'linen', 'linen')), rot=(0, 0, rnd.uniform(0, 3)))
    for k in range(10):
        x, y = rnd.uniform(-1.5, 3.0), rnd.uniform(-3.2, -0.9)
        boxc('paper_%d' % k, (x, y, 0.02), (0.1, 0.07, 0.004), 'paper', rot=(0, 0, rnd.uniform(0, 3)))
    cyl('hatbox', (1.6, -2.3, 0.18), (1.6, -2.0, 0.18), 0.18, 'cloth_r', 'main', sides=10)
    # the traces, cut: leather straps running off along the road, and the swingletree
    for k in range(3):
        x0, y0 = 3.2 + k * 0.25, 0.9 - k * 0.25
        pts = [(x0 + i * 0.5, y0 + 0.25 * i + 0.15 * math.sin(i * 1.3 + k)) for i in range(6)]
        for i in range(5):
            a, b = pts[i], pts[i + 1]
            cyl('trace_%d_%d' % (k, i), (a[0], a[1], 0.04), (b[0], b[1], 0.04), 0.03, 'leather', 'main', sides=4)
    cyl('swingle', (3.0, 0.2, 0.06), (3.3, 1.3, 0.06), 0.05, 'wood', 'main', sides=5)
    # the coach lamp, fallen and still burning on the mud
    lx, ly = 1.1, -1.6
    boxc('lamp_fallen', (lx, ly, 0.08), (0.12, 0.07, 0.07), 'iron', rot=(0, 0, 0.8))
    boxc('lamp_fallen_glass', (lx, ly, 0.08), (0.125, 0.05, 0.05), 'glass', rot=(0, 0, 0.8))
    boxc('lamp_fallen_flame', (lx + 0.02, ly - 0.02, 0.1), (0.045, 0.035, 0.045), 'flame', 'glow')
    LIGHTS.append(((lx, ly, 0.3), 3.2, (1.0, 0.62, 0.32), 0.8, 0.45))
    K.update(name='CarruajeRoto', footprint=(-2.6, -3.6, 4.6, 2.6))


# ------------------------------------------------------------------------------------------------ the rockslide

def derrumbe():
    mats()
    rnd = random.Random(7)
    # the heap: highest against the cliffs (west), low scree running out onto the road (east, x > 0)
    def top(x, y):
        h = 3.4 * max(0.0, min(1.0, (-x + 1.2) / 6.0)) + 0.9 * (abs(y) / 4.6) ** 2
        return max(0.15, h)
    # no flat patch of scree under it: on the toon ground it read as a slab; the pebbles carry the scree
    k = 0
    # big blocks first, the base of the heap
    for i in range(26):
        x, y = rnd.uniform(-6.5, -0.4), rnd.uniform(-4.8, 4.8)
        s = rnd.uniform(0.9, 1.7)
        z = max(0.0, top(x, y) - s * 0.9)
        hull('block_%d' % k, (x, y, z), (s * rnd.uniform(0.9, 1.3), s * rnd.uniform(0.7, 1.1), s * rnd.uniform(0.6, 0.9)), 100 + k,
             rnd.choice(('boulder', 'boulder', 'stone')), rot=(0, 0, rnd.uniform(0, 3.1)))
        k += 1
    # middle stones on the slope
    for i in range(46):
        x, y = rnd.uniform(-5.5, 0.6), rnd.uniform(-4.6, 4.6)
        s = rnd.uniform(0.35, 0.8)
        z = max(0.0, top(x, y) - s * 0.5)
        hull('stone_%d' % k, (x, y, z), (s, s * rnd.uniform(0.7, 1.1), s * rnd.uniform(0.55, 0.85)), 100 + k,
             rnd.choice(('boulder', 'stone', 'fresh')), n=16, rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3.1)))
        k += 1
    # fresh-broken faces near the top, where the cliff gave way
    for i in range(8):
        x, y = rnd.uniform(-6.0, -3.5), rnd.uniform(-3.5, 3.5)
        s = rnd.uniform(0.6, 1.1)
        hull('fresh_%d' % k, (x, y, top(x, y) - s * 0.3), (s, s * 0.8, s * 0.7), 100 + k, 'fresh', n=14)
        k += 1
    # stones that rolled out onto the road (these stop the hero: the cells behind stop him anyway)
    for i, (x, y, s) in enumerate(((0.9, -1.6, 0.55), (1.6, 0.4, 0.42), (0.6, 2.4, 0.6), (2.2, -0.9, 0.3),
                                    (1.1, 3.6, 0.35), (2.6, 1.7, 0.25), (0.7, -3.4, 0.5))):
        hull('rolled_%d' % i, (x, y, 0.0), (s, s * 0.85, s * 0.7), 300 + i, rnd.choice(('boulder', 'stone')), n=16, rot=(0, 0, rnd.uniform(0, 3)))
        if s >= 0.4:
            OBS.append((x - s * 0.85, y - s * 0.75, x + s * 0.85, y + s * 0.75))
    for i in range(30):
        x, y = rnd.uniform(-0.5, 3.2), rnd.uniform(-4.0, 4.0)
        s = rnd.uniform(0.07, 0.16)
        hull('pebble_%d' % i, (x, y, 0.0), (s, s, s * 0.7), 400 + i, rnd.choice(('stone', 'fresh', 'scree')), n=10)
    # pines torn down with the slide: trunks across the heap, roots up, a few green boughs still on
    for i, (x0, y0, x1, y1, z0, z1) in enumerate(((-4.6, -3.8, 0.4, -1.6, 2.3, 0.35), (-5.4, 2.9, -0.6, 4.1, 2.6, 0.8),
                                                  (-2.8, -0.4, 1.4, 0.9, 1.9, 0.25))):
        cyl('trunk_%d' % i, (x0, y0, z0), (x1, y1, z1), 0.24, 'bark', 'main', sides=7, r1=0.13)
        boxc('cut_%d' % i, (x1, y1, z1), (0.02, 0.12, 0.12), 'wood_cut', rot=(0, 0, math.atan2(y1 - y0, x1 - x0)))
        for r in range(5):
            a = r * 1.26 + i
            cyl('root_%d_%d' % (i, r), (x0, y0, z0), (x0 - 0.5 + 0.7 * math.cos(a), y0 + 0.7 * math.sin(a), z0 + 0.3 + 0.4 * math.sin(a * 2)), 0.07, 'roots', 'main', sides=4, r1=0.02)
        d = Vector((x1 - x0, y1 - y0, z1 - z0))
        for b in range(4):
            t = 0.45 + b * 0.12
            p = Vector((x0, y0, z0)) + d * t
            side = 1 if b % 2 else -1
            q = p + Vector((-d.y, d.x, 0)).normalized() * side * 0.8 + Vector((0, 0, 0.25))
            cyl('bough_%d_%d' % (i, b), p, q, 0.05, 'bark', 'main', sides=4, r1=0.02)
            hull('needles_%d_%d' % (i, b), q, (0.45, 0.35, 0.2), 500 + i * 10 + b, 'pine', n=14, under=0.8)
    OBS.append((-0.6, -4.6, 0.6, 4.6))                  # the foot of the heap
    K.update(name='Derrumbe', footprint=(-7.2, -5.4, 3.4, 5.4))


# ------------------------------------------------------------------------------------------------ build and export

KINDS = {'carruaje': carruaje, 'derrumbe': derrumbe}

PARTS = {
    'main': {'group': 'cabin', 'role': 'static'},
    'glow': {'group': 'cabin', 'role': 'static', 'glowColor': 'd2ac88'},
}


def build_all(kind):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    K.clear()
    OBS.clear()
    SEARCH.clear()
    LIGHTS.clear()
    KINDS[kind]()
    bpy.context.view_layer.update()
    return len(PIECES)


def ground():
    """A temporary floor so the feet of everything get their occlusion (not baked, not exported)."""
    pmat('ground_ao', 'flat', ['3d332b', '3d332b', '3d332b'])
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = 'ground_ao'
    g.data.materials.append(MATS['ground_ao'])
    return [g]


def meta():
    return {
        'name': K['name'],
        'footprint': UB(*K['footprint']),
        'obstacles': {'cabin': [UB(*o) for o in OBS]},
        'lights': [{'group': 'cabin', 'pos': U(*p), 'radius': r, 'color': list(c), 'intensity': i, 'flicker': f}
                   for (p, r, c, i, f) in LIGHTS],
        'searchables': [{'name': n, 'what': w, 'table': tb, 'at': U(x, y, 0), 'group': 'cabin'} for (n, w, tb, x, y) in SEARCH],
    }
