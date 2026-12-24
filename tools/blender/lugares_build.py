# Barro y Bruma - three places of the chapter map, in the building pipeline (real metres, scaled 1.4 in Unity):
#   'establo'  Establo quemado (k85): the charred frame of a stable, the roof fallen in, stalls, burnt hay, bones.
#   'carreta'  Carreta volcada (k76): a merchant's cart on its side, a wheel off, goods spilled, arrows in the boards,
#              the merchant under his cloak and his satchel (the note about the Toad King).
#   'altar'    Altar torcido (k83): a leaning slab on a heap of stones, crooked standing stones in a ring, a squat
#              crowned frog idol, offerings (bones, fish, bowls, candles), charms on cords.
# build_all(kind); unwrap(PIECES); bake(...); export(json, meta(), PARTS)   (edificio_kit.py first)
import math, random
from mathutils import Vector

LEAF = ['1f2a1f', '2b3a2a', '3b4a33', '4f5c40']
for _h in LEAF:
    if _h not in PALETTE:
        PALETTE.append(_h)

K = {}
OBS = []
SEARCH = []


def mats():
    pmat('char', 'noise', ['141210', '141210', '1f1c1a', '2a2420', '6b2a24'], scale=5.0)
    pmat('char_beam', 'logs', ['141210', '1f1c1a', '2a2420', '3d332b'], scale=1.0)
    pmat('beam', 'noise', ['141210', '2a2420', '3d332b'], scale=3.0)
    pmat('wood', 'noise', ['2a2420', '3d332b', '594a3c'], scale=3.0)
    pmat('wood_light', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=3.0)
    pmat('boards', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(1.3, 0.17), axes='zy', mortar=0.03, grime=0.35)
    pmat('boards_x', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(1.3, 0.17), axes='zx', mortar=0.03, grime=0.35)
    pmat('boards_f', 'planks', ['2a2420', '3d332b', '594a3c'], size=(1.6, 0.2), axes='xy', mortar=0.03, grime=0.3)
    pmat('ash', 'dirt', ['141210', '1f1c1a', '3f3e3b', '6e6c66'], scale=2.0)
    pmat('straw', 'noise', ['7a6650', '9c8a70', 'b08a6a'], scale=9.0)
    pmat('straw_burnt', 'noise', ['141210', '3d332b', '594a3c', '7a6650'], scale=9.0)
    pmat('bone', 'noise', ['9a968c', 'c4bfb2', 'c4bfb2'], scale=6.0)
    pmat('iron', 'flat', ['141210', '2f3436', '3f3e3b'])
    pmat('stone', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=1.6, grime=0.4,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.66})
    pmat('stone_dark', 'stone', ['141210', '2a2420', '3f3e3b', '6e6c66'], scale=1.8, grime=0.3,
         moss={'cols': ['141210', '2b3a2a', '3b4a33'], 'cut': 0.6})
    pmat('monolith', 'noise', ['141210', '2a2420', '3f3e3b', '6e6c66', '7d8584'], scale=2.2, grime=0.5, detail=5.0,
         moss={'cols': ['141210', '2b3a2a', '3b4a33'], 'cut': 0.62})
    pmat('idol', 'stone', ['1f2a1f', '2a2420', '3b4a33', '4f5c40', '6e6c66'], scale=2.5, mortar=0.03)
    pmat('crown', 'noise', ['3d332b', '7a6650', 'b08a6a'], scale=6.0)
    pmat('cloak', 'noise', ['141210', '2a2420', '2f3436', '3f3e3b'], scale=4.0)
    pmat('linen', 'noise', ['594a3c', '6e6c66', '9a968c'], scale=5.0)
    pmat('leather', 'noise', ['141210', '2a2420', '3d332b'], scale=5.0)
    pmat('rope', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=8.0)
    pmat('cloth_r', 'stripes', ['3e1a18', '6b2a24', '3d332b', '6b2a24'], scale=2.5, dir='Y')
    pmat('clay', 'noise', ['3e1a18', '6b2a24', '8f4a36'], scale=6.0)
    pmat('fish', 'noise', ['3f3e3b', '6e6c66', '9a968c'], scale=7.0)
    pmat('fletch', 'flat', ['9a968c', 'c4bfb2', 'c4bfb2'])
    pmat('mud', 'noise', ['141210', '1d2622', '28342e', '2a2420'], scale=2.5)
    pmat('soot', 'flat', ['141210', '141210', '2a2420'])
    pmat('flame', 'flat', ['d2ac88', 'e6e2d4', 'd2ac88'], glow=True)
    pmat('glow_v', 'flat', ['5b5170', '8a7ab0', '8a7ab0'], glow=True)


def blob(name, part, c, size, seed, mat, n=20, jag=0.2, under=0.5):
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
    return _obj(name, bm, mat, part, loc=c)


def boxc(name, c, half, mat, part, rot=(0, 0, 0)):
    c, h = Vector(c), Vector(half)
    return box(name, c - h, c + h, mat, part, rot=rot)


def patch(name, cx, cy, rx, ry, mat, part, seed, z=0.006):
    """An irregular flat patch on the ground (ash, mud)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    c = bm.verts.new((0, 0, z))
    n = 14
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


def wheel(name, c, axis_rot, r, part, broken=0):
    """A cart wheel: rim of segments, spokes, hub. axis_rot = (rx, ry, rz) turns a wheel lying in the XZ plane."""
    from mathutils import Euler
    E = Euler(axis_rot).to_matrix()
    c = Vector(c)
    n = 12
    for k in range(n - broken):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + E @ Vector((r * math.cos(a0), 0, r * math.sin(a0)))
        p1 = c + E @ Vector((r * math.cos(a1), 0, r * math.sin(a1)))
        cyl('%s_rim_%d' % (name, k), p0, p1, 0.045, 'wood', part, sides=5)
    for k in range(6 - (1 if broken else 0)):
        a = 2 * math.pi * k / 6
        cyl('%s_spoke_%d' % (name, k), c, c + E @ Vector((r * 0.95 * math.cos(a), 0, r * 0.95 * math.sin(a))), 0.025, 'wood', part, sides=4)
    cyl('%s_hub' % name, c + E @ Vector((0, -0.12, 0)), c + E @ Vector((0, 0.12, 0)), 0.09, 'wood_light', part, sides=8)


# ------------------------------------------------------------------------------------------------ establo

def establo():
    P = 'main'
    X, Y = 3.6, 2.6
    patch('ash_floor', 0.0, 0.0, X + 0.8, Y + 0.7, 'ash', P, 1)
    rnd = random.Random(2)
    # charred posts, some broken short, some leaning
    posts = [(-X, -Y, 2.3), (0.0, -Y, 0.9), (X, -Y, 1.6), (-X, 0.0, 2.6), (X, 0.0, 2.1), (-X, Y, 2.5), (0.0, Y, 2.9), (X, Y, 1.2),
             (-1.2, -Y, 0.5), (1.2, Y, 2.0)]
    for k, (x, y, h) in enumerate(posts):
        lean = (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15))
        cyl('post_%d' % k, (x, y, 0.0), (x + lean[0], y + lean[1], h), 0.13, 'char_beam', P, sides=7)
        OBS.append((x - 0.18, y - 0.18, x + 0.18, y + 0.18))
    # what is left of the top beams, and rafters fallen to the ground
    cyl('plate_n', (-X, Y, 2.5), (0.0, Y, 2.85), 0.11, 'char_beam', P, sides=6)
    cyl('plate_w', (-X, -Y, 2.25), (-X, Y, 2.5), 0.11, 'char_beam', P, sides=6)
    cyl('ridge_fallen', (-X + 0.3, -0.2, 2.5), (X - 0.4, 0.4, 0.15), 0.12, 'char_beam', P, sides=6)
    for k in range(6):
        x = -X + 0.6 + k * 1.15
        a = rnd.uniform(-0.6, 0.6)
        L = rnd.uniform(1.4, 2.6)
        p0 = Vector((x, rnd.uniform(-1.6, 1.6), 0.08))
        p1 = p0 + Vector((math.sin(a) * L * 0.4, math.cos(a) * L, rnd.uniform(0.0, 0.9)))
        cyl('rafter_%d' % k, p0, p1, 0.07, 'char', P, sides=5)
    # a corner of roof still hanging from the west plate, charred planks
    boxc('roof_scrap', (-X + 0.7, Y - 0.9, 2.0), (0.8, 1.0, 0.04), 'char', P, rot=(0.5, -0.4, 0.1))
    # stalls along the north: partitions burnt to stumps
    for k, x in enumerate((-2.2, -0.8, 0.6, 2.0)):
        h = (0.9, 0.5, 1.1, 0.35)[k]
        box('stall_%d' % k, (x - 0.05, Y - 1.6, 0.0), (x + 0.05, Y - 0.1, h), 'char', P)
        OBS.append((x - 0.08, Y - 1.6, x + 0.08, Y - 0.1))
    box('manger', (-3.2, Y - 0.55, 0.0), (-1.2, Y - 0.15, 0.6), 'char', P)
    OBS.append((-3.2, Y - 0.55, -1.2, Y - 0.15))
    # burnt and unburnt hay, a trough, a pitchfork, a cart wheel against a post
    for k, (x, y, s, m) in enumerate(((1.5, -0.8, 0.7, 'straw_burnt'), (2.6, 1.3, 0.5, 'straw'), (-0.4, 1.4, 0.5, 'straw_burnt'))):
        blob('hay_%d' % k, P, (x, y, 0.0), (s, s * 0.8, s * 0.55), 30 + k, m, n=18)
    OBS.append((0.8, -1.4, 2.2, -0.2))
    box('trough', (X + 0.3, -1.8, 0.0), (X + 0.7, -0.4, 0.45), 'wood', P)
    OBS.append((X + 0.3, -1.8, X + 0.7, -0.4))
    cyl('fork_haft', (2.9, -1.9, 0.0), (2.4, -1.1, 1.5), 0.02, 'wood', P, sides=4)
    for k in range(3):
        cyl('fork_tine_%d' % k, (2.4 + 0.04 * (k - 1), -1.1, 1.5), (2.38 + 0.04 * (k - 1), -1.0, 1.75), 0.008, 'iron', P, sides=3)
    wheel('wheel', (X + 0.25, 0.45, 0.6), (0.0, 0.25, 1.4), 0.6, P)
    # a horse that did not get out: skull and ribs in the ash
    hx, hy = 0.4, 0.6
    blob('horse_skull', P, (hx, hy, 0.12), (0.32, 0.12, 0.13), 40, 'bone', n=16)
    for k in range(7):
        x = hx + 0.5 + k * 0.14
        for s in (-1, 1):
            cyl('rib_%d_%d' % (k, s), (x, hy, 0.25), (x + 0.04, hy + s * 0.38, 0.03), 0.018, 'bone', P, sides=3)
    cyl('spine', (hx + 0.4, hy, 0.26), (hx + 1.6, hy, 0.2), 0.03, 'bone', P, sides=4)
    # an iron-bound chest that came through the fire
    box('chest', (-3.1, -2.1, 0.0), (-2.4, -1.6, 0.5), 'char', P)
    box('chest_lid', (-3.12, -2.12, 0.5), (-2.38, -1.58, 0.57), 'char', P, rot=(0.0, 0.0, 0.05))
    for k in range(2):
        box('chest_band_%d' % k, (-3.0 + 0.4 * k, -2.14, 0.0), (-2.94 + 0.4 * k, -1.56, 0.59), 'iron', P)
    OBS.append((-3.15, -2.15, -2.35, -1.55))
    SEARCH.append(('Arcón chamuscado', 'el arcón chamuscado', 'cofre', -2.75, -1.85))
    SEARCH.append(('Pesebre', 'el pesebre', 'canasto', -2.2, Y - 0.35))
    establo_mas()
    K.update(name='EstabloQuemado', footprint=(-X, -Y, X, Y), lights=[])


# ------------------------------------------------------------------------------------------------ carreta

def carreta():
    P = 'main'
    # the cart on its right side: the bed stands up like a wall, its floor facing south (to the camera)
    L, W, D = 3.0, 1.4, 0.5             # bed length, width, side height
    yb = 0.2                            # where the floor of the bed is now
    boxc('bed_floor', (0.0, yb, W / 2 + 0.05), (L / 2, 0.05, W / 2), 'boards_x', P, rot=(0, 0, 0.0))
    boxc('bed_side_up', (0.0, yb + D / 2, W + 0.08), (L / 2, D / 2, 0.04), 'boards_f', P)
    boxc('bed_side_down', (0.0, yb + D / 2, 0.06), (L / 2, D / 2, 0.04), 'boards_f', P)
    boxc('bed_end_a', (-L / 2, yb + D / 2, W / 2 + 0.05), (0.04, D / 2, W / 2), 'boards', P)
    boxc('bed_end_b', (L / 2, yb + D / 2, W / 2 + 0.05), (0.04, D / 2, W / 2), 'boards', P)
    # axle with one wheel still on (sticking up) and one lying in the grass
    cyl('axle', (0.4, yb - 0.25, 0.08), (0.4, yb - 0.25, W + 0.25), 0.05, 'wood', P, sides=6)
    wheel('wheel_up', (0.4, yb - 0.3, W + 0.35), (math.pi / 2, 0.0, 0.0), 0.7, P)
    wheel('wheel_ground', (2.6, -1.4, 0.06), (math.pi / 2, 0.0, 0.3), 0.7, P, broken=2)
    # the shafts, one snapped
    cyl('shaft_a', (L / 2, yb - 0.2, 0.25), (L / 2 + 1.8, yb - 0.5, 0.06), 0.045, 'wood', P, sides=5)
    cyl('shaft_b', (L / 2, yb - 0.2, W - 0.15), (L / 2 + 0.9, yb - 0.3, W - 0.6), 0.045, 'wood', P, sides=5)
    cyl('shaft_b_end', (L / 2 + 1.2, yb - 0.7, 0.05), (L / 2 + 2.0, yb - 0.9, 0.08), 0.045, 'wood', P, sides=5)
    OBS.append((-L / 2 - 0.1, yb - 0.4, L / 2 + 0.1, yb + D + 0.1))
    # arrows stuck in the floor of the cart (an ambush)
    rnd = random.Random(7)
    for k in range(6):
        x = rnd.uniform(-1.2, 1.2)
        z = rnd.uniform(0.3, 1.3)
        p0 = Vector((x, yb - 0.06, z))
        d = Vector((rnd.uniform(-0.15, 0.15), -1.0, rnd.uniform(-0.1, 0.25))).normalized()
        cyl('arrow_%d' % k, p0, p0 + d * 0.55, 0.008, 'wood_light', P, sides=3)
        boxc('fletch_%d' % k, p0 + d * 0.52, (0.004, 0.05, 0.03), 'fletch', P)
    # spilled goods: crates (one broken open), sacks, a barrel rolled away, cloth
    for k, (x, y, r) in enumerate(((-1.2, -0.9, 0.3), (-0.4, -1.3, -0.5))):
        boxc('crate_%d' % k, (x, y, 0.25), (0.25, 0.25, 0.25), 'boards', P, rot=(0, 0, r))
        OBS.append((x - 0.32, y - 0.32, x + 0.32, y + 0.32))
    for k, (x, y, r) in enumerate(((0.5, -1.6, 0.2), (0.8, -1.9, 1.3), (0.2, -2.0, -0.7))):
        boxc('board_%d' % k, (x, y, 0.02), (0.3, 0.06, 0.015), 'boards_f', P, rot=(0, 0, r))
    for k, (x, y) in enumerate(((-2.0, -0.2), (-2.3, -0.7))):
        rock('sack_%d' % k, (x, y, 0.15), (0.3, 0.22, 0.22), 'linen', P, seed=60 + k, squash=1.0)
    OBS.append((-2.6, -1.0, -1.7, 0.1))
    cyl('barrel', (1.9, -2.6, 0.27), (2.5, -2.4, 0.27), 0.26, 'boards', P, sides=10)
    OBS.append((1.6, -2.9, 2.7, -2.1))
    boxc('cloth', (-0.9, -1.9, 0.01), (0.5, 0.35, 0.01), 'cloth_r', P, rot=(0, 0, 0.4))
    for k in range(5):
        rock('apple_%d' % k, (-0.7 + 0.2 * k, -2.2 + 0.07 * k, 0.04), (0.04, 0.04, 0.04), 'clay', P, seed=70 + k, squash=1.0)
    # the merchant, face down under his cloak, his satchel open by his hand
    mx, my = 1.0, -0.85                 # in front of the cart, where the camera sees him
    blob('body', P, (mx, my, 0.0), (0.85, 0.3, 0.22), 80, 'cloak', n=22, under=0.2)
    blob('hood', P, (mx - 0.85, my + 0.05, 0.0), (0.18, 0.17, 0.14), 81, 'cloak', n=14, under=0.2)
    blob('boot_a', P, (mx + 0.88, my - 0.1, 0.0), (0.16, 0.07, 0.08), 82, 'leather', n=12, under=0.2)
    blob('boot_b', P, (mx + 0.85, my + 0.15, 0.0), (0.16, 0.07, 0.08), 83, 'leather', n=12, under=0.2)
    OBS.append((mx - 1.0, my - 0.3, mx + 1.0, my + 0.3))
    boxc('satchel', (mx - 0.5, my - 0.55, 0.08), (0.2, 0.12, 0.08), 'leather', P, rot=(0, 0, 0.3))
    boxc('note', (mx - 0.15, my - 0.75, 0.01), (0.1, 0.07, 0.004), 'linen', P, rot=(0, 0, -0.4))
    SEARCH.append(('Morral del comerciante', 'el morral del comerciante', 'comerciante', mx - 0.5, my - 0.55))
    SEARCH.append(('Cajones', 'los cajones', 'cajon', -0.8, -1.1))
    carreta_mas()
    K.update(name='CarretaVolcada', footprint=(-2.6, -2.6, 2.8, 1.4), lights=[])


# ------------------------------------------------------------------------------------------------ altar

def altar():
    P = 'main'
    patch('mud', 0.0, 0.0, 3.2, 2.8, 'mud', P, 3)
    rnd = random.Random(5)
    # heap of stones under a leaning slab
    for k in range(10):
        a = 2 * math.pi * k / 10
        rock('heap_%d' % k, (0.9 * math.cos(a), 0.6 * math.sin(a), 0.15), (0.32, 0.3, 0.24), 'stone', P, seed=10 + k, squash=0.7)
    boxc('slab', (0.0, 0.0, 0.62), (1.1, 0.65, 0.11), 'stone_dark', P, rot=(0.06, -0.14, 0.1))
    OBS.append((-1.2, -0.8, 1.2, 0.8))
    # the idol: a squat crowned frog, mouth wide
    ix, iy, iz = 0.1, 0.2, 0.78
    blob('idol_body', P, (ix, iy, iz), (0.55, 0.46, 0.48), 20, 'idol', n=26, under=0.3)
    blob('idol_head', P, (ix, iy - 0.1, iz + 0.55), (0.46, 0.36, 0.26), 21, 'idol', n=20)
    for s in (-1, 1):
        blob('idol_eye_%d' % s, P, (ix + s * 0.26, iy - 0.14, iz + 0.78), (0.12, 0.12, 0.1), 22 + s, 'idol', n=12)
        rock('idol_pupil_%d' % s, (ix + s * 0.27, iy - 0.25, iz + 0.79), (0.04, 0.025, 0.04), 'glow_v', 'glow', seed=24 + s)
        blob('idol_leg_%d' % s, P, (ix + s * 0.46, iy - 0.22, iz - 0.05), (0.18, 0.26, 0.13), 26 + s, 'idol', n=12)
    boxc('idol_mouth', (ix, iy - 0.45, iz + 0.47), (0.33, 0.012, 0.03), 'soot', P)
    for k in range(5):
        a = -0.6 + k * 0.3
        cyl('crown_%d' % k, (ix + 0.24 * math.sin(a), iy - 0.1 + 0.15 * math.cos(a), iz + 0.76), (ix + 0.27 * math.sin(a), iy - 0.1 + 0.17 * math.cos(a), iz + 1.05),
            0.045, 'crown', P, sides=4, r1=0.008)
    cyl('crown_band', (ix - 0.27, iy - 0.1, iz + 0.78), (ix + 0.27, iy - 0.1, iz + 0.78), 0.04, 'crown', P, sides=5)
    # offerings on the slab and at its foot: bones, fish, bowls, candles
    for k, (x, y) in enumerate(((-0.7, -0.35), (0.65, -0.4), (-0.5, 0.3))):
        cyl('bowl_%d' % k, (x, y, 0.72), (x, y, 0.8), 0.1, 'clay', P, sides=8, r1=0.13)
    for k, (x, y) in enumerate(((-0.25, -0.45), (0.85, -0.05))):
        blob('fish_%d' % k, P, (x, y, 0.76), (0.15, 0.05, 0.04), 30 + k, 'fish', n=12)
    for k in range(4):
        x = -1.4 + k * 0.9
        cyl('offer_bone_%d' % k, (x, -1.0, 0.03), (x + 0.3, -1.1 + 0.1 * k, 0.04), 0.022, 'bone', P, sides=4)
    blob('skull', P, (1.3, -0.9, 0.08), (0.12, 0.14, 0.1), 35, 'bone', n=14)
    for k, (x, y, h) in enumerate(((-0.9, -0.15, 0.14), (-0.75, 0.05, 0.1), (0.8, 0.2, 0.16), (0.45, -0.55, 0.08), (-1.3, -1.1, 0.12))):
        z = 0.72 if abs(x) < 1.0 and abs(y) < 0.6 else 0.0
        cyl('candle_%d' % k, (x, y, z), (x, y, z + h), 0.03, 'linen', P, sides=6)
        box('candle_flame_%d' % k, (x - 0.012, y - 0.012, z + h), (x + 0.012, y + 0.012, z + h + 0.05), 'flame', 'glow')
    SEARCH.append(('Ofrendas', 'las ofrendas', 'ofrendas', 0.0, -0.75))
    # crooked standing stones in a ring, one fallen; cords with charms between two of them
    stones = []
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        x, y = 2.5 * math.cos(a), 2.1 * math.sin(a)
        h = rnd.uniform(1.3, 2.1)
        lean = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25))
        if k == 4:
            blob('standing_%d' % k, P, (x, y, 0.0), (0.9, 0.35, 0.32), 60 + k, 'monolith', n=20, jag=0.15, under=0.2)
            OBS.append((x - 0.8, y - 0.8, x + 0.8, y + 0.8))
            continue
        ob = blob('standing_%d' % k, P, (x, y, 0.0), (0.3, 0.25, h), 60 + k, 'monolith', n=22, jag=0.15, under=0.05)
        ob.rotation_euler = (lean[0], lean[1], a)
        OBS.append((x - 0.3, y - 0.3, x + 0.3, y + 0.3))
        stones.append((x, y, h))
    for i in range(2):
        (x0, y0, h0), (x1, y1, h1) = stones[i], stones[i + 1]
        for j in range(8):
            t0, t1 = j / 8, (j + 1) / 8
            sag0 = math.sin(math.pi * t0) * 0.35
            sag1 = math.sin(math.pi * t1) * 0.35
            cyl('cord_%d_%d' % (i, j), (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, h0 * 0.85 - sag0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, h0 * 0.85 - sag1),
                0.008, 'rope', P, sides=3)
        for j in range(3):
            t = 0.25 + j * 0.25
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = h0 * 0.85 - math.sin(math.pi * t) * 0.35
            cyl('charm_str_%d_%d' % (i, j), (x, y, z), (x, y, z - 0.15), 0.004, 'rope', P, sides=3)
            blob('charm_%d_%d' % (i, j), P, (x, y, z - 0.2), (0.04, 0.03, 0.05), 50 + i * 3 + j, 'bone', n=10)
    altar_mas()
    K.update(name='AltarTorcido', footprint=(-2.8, -2.4, 2.8, 2.4),
             lights=[((0.0, -0.2, 1.0), 3.2, (1.0, 0.65, 0.35), 0.55, 0.35), ((ix, iy - 0.4, iz + 0.8), 2.0, (0.55, 0.42, 0.85), 0.5, 0.0)])


KINDS = {'establo': establo, 'carreta': carreta, 'altar': altar}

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
    for v in MORE.values():
        v.clear()
    mats()
    mats_more()
    KINDS[kind]()
    bpy.context.view_layer.update()
    return len(PIECES)


def ground():
    pmat('ground_ao', 'flat', ['3d332b', '3d332b', '3d332b'])
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = 'ground_ao'
    g.data.materials.append(MATS['ground_ao'])
    return [g]


def meta():
    info = {
        'name': K['name'],
        'footprint': UB(*K['footprint']),
        'obstacles': {'cabin': [UB(*o) for o in OBS]},
        'lights': [{'group': 'cabin', 'pos': U(*p), 'radius': r, 'color': list(c), 'intensity': i, 'flicker': f}
                   for (p, r, c, i, f) in K['lights']],
        'searchables': [{'name': n, 'what': w, 'table': tb, 'at': U(x, y, 0), 'group': 'cabin'} for (n, w, tb, x, y) in SEARCH],
    }
    info['lights'] += [{'group': 'cabin', 'pos': U(*p), 'radius': r, 'color': list(c), 'intensity': i, 'flicker': f}
                       for (p, r, c, i, f) in MORE['lights']]
    if MORE['smoke']:
        info['smoke'] = [U(*p) for p in MORE['smoke']]
    if MORE['bubbles']:
        info['bubbles'] = [{'pos': U(*p), 'radius': r} for (p, r) in MORE['bubbles']]
    if MORE['perches']:
        info['perches'] = [U(*p) for p in MORE['perches']]
    return info


# ================================================================================================= 2026-11-29: more of each place
# Each place grows outwards with a scene around it: the stable a corral, a burnt hay wagon and embers still
# smoking; the cart a dead ox in its yoke, a dead guard and a dead bandit, the tree the bandits felled, goods
# strewn along the road; the altar an outer ring of toad totems, a path of candles, the cultists' lean-to with a
# brewing cauldron, a sacrificial post with chains.

MORE = {'lights': [], 'smoke': [], 'bubbles': [], 'perches': []}
MODELLED_CROWS = False


def mats_more():
    pmat('ember', 'flat', ['6b2a24', 'b24a36', 'd2ac88'], glow=True)
    pmat('rusty', 'noise', ['141210', '3e1a18', '594a3c', '6b2a24'], scale=6.0)
    pmat('ox', 'noise', ['141210', '2a2420', '3d332b', '594a3c'], scale=3.0)
    pmat('gambeson', 'noise', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=4.0)
    pmat('bark', 'logs', ['141210', '2a2420', '3d332b', '594a3c'], scale=1.0)
    pmat('wood_cut', 'noise', ['594a3c', '7a6650', '9c8a70', 'b08a6a'], scale=5.0)
    pmat('wine', 'noise', ['141210', '3e1a18', '3e1a18', '6b2a24'], scale=3.0)
    pmat('hide', 'noise', ['2a2420', '3d332b', '594a3c', '7a6650'], scale=3.5)
    pmat('robe', 'noise', ['141210', '1f1c1a', '2a2420', '3b4a33'], scale=4.0)
    pmat('brew_g', 'flat', ['3b4a33', '4f5c40', '666043'], glow=True)
    pmat('toad_skull', 'noise', ['6e6c66', '9a968c', 'c4bfb2'], scale=5.0)
    pmat('coins', 'noise', ['7a6650', 'b08a6a', 'd2ac88'], scale=12.0)
    pmat('crow', 'noise', ['141210', '141210', '2f3436'], scale=6.0)
    pmat('grass', 'noise', ['2b3a2a', '3b4a33', '4f5c40', '666043'], scale=8.0)
    pmat('mud_b', 'noise', ['141210', '2a2420', '3d332b', '594a3c'], scale=2.5)


def m_skull(name, c, s=1.0, seed=0, mat='bone'):
    c = Vector(c)
    blob(name, 'main', c, (0.11 * s, 0.13 * s, 0.11 * s), seed, mat, n=14, jag=0.1)
    for k, sx in enumerate((-1, 1)):
        boxc('%s_eye%d' % (name, k), c + Vector((sx * 0.04 * s, -0.11 * s, 0.02 * s)), (0.022 * s, 0.022 * s, 0.022 * s), 'soot', 'main')


def m_crown(name, c, r):
    c = Vector(c)
    n = 7
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + Vector((r * math.cos(a0), r * math.sin(a0), 0))
        p1 = c + Vector((r * math.cos(a1), r * math.sin(a1), 0))
        cyl('%s_b%d' % (name, k), p0, p1, r * 0.18, 'crown', 'main', sides=4)
        cyl('%s_s%d' % (name, k), p0, p0 + Vector((0, 0, r * 0.7)), r * 0.14, 'crown', 'main', sides=4, r1=0.004)


def m_crow(name, c, yaw, seed):
    # 2026-12-24: the crows are live now (PerchedCrows in Unity, claude/ambiente-vivo.md); the place only keeps the
    # spot where one sits, and the crow comes and goes. MODELLED_CROWS = True brings the old static ones back.
    if not MODELLED_CROWS:
        MORE['perches'].append(tuple(c))
        return
    c = Vector(c)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    rock(name, c + Vector((0, 0, 0.09)), (0.07, 0.07, 0.08), 'crow', 'main', seed=seed, squash=1.0)
    rock(name + '_h', c + d * 0.07 + Vector((0, 0, 0.18)), (0.045, 0.045, 0.045), 'crow', 'main', seed=seed + 1, squash=1.0)
    cyl(name + '_beak', c + d * 0.11 + Vector((0, 0, 0.18)), c + d * 0.17 + Vector((0, 0, 0.17)), 0.014, 'soot', 'main', sides=4, r1=0.003)
    cyl(name + '_tail', c - d * 0.06 + Vector((0, 0, 0.07)), c - d * 0.16 + Vector((0, 0, 0.02)), 0.03, 'crow', 'main', sides=4, r1=0.01)


def m_helmet(name, c, r=0.16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS')
    return _obj(name, bm, 'rusty', 'main', loc=c)


def m_fence(name, pts, h=1.0, broken=(), seed=0, mat='beam', obs=True):
    """Posts at each point and two rails between them; rails listed in broken hang from one end to the ground."""
    rnd = random.Random(seed)
    for k, (x, y) in enumerate(pts):
        lean = (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12))
        cyl('%s_post_%d' % (name, k), (x, y, -0.05), (x + lean[0], y + lean[1], h + rnd.uniform(-0.15, 0.1)), 0.07, mat, 'main', sides=5)
    for k in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        if k in broken:
            cyl('%s_rail_%d' % (name, k), (x0, y0, h * 0.85), (x1 - (x1 - x0) * 0.1, y1 - (y1 - y0) * 0.1, 0.06), 0.045, mat, 'main', sides=4)
            continue
        for j, z in enumerate((h * 0.5, h * 0.88)):
            cyl('%s_rail_%d_%d' % (name, k, j), (x0, y0, z), (x1, y1, z + rnd.uniform(-0.05, 0.05)), 0.045, mat, 'main', sides=4)
        if obs:
            OBS.append((min(x0, x1) - 0.1, min(y0, y1) - 0.1, max(x0, x1) + 0.1, max(y0, y1) + 0.1))


def m_ember(name, x, y, seed, smoke=True):
    patch(name + '_ash', x, y, 0.55, 0.45, 'ash', 'main', seed, z=0.012)
    patch(name + '_glow', x, y, 0.28, 0.22, 'ember', 'glow', seed + 1, z=0.02)
    for k in range(3):
        a = k * 2.1 + seed
        cyl('%s_brand_%d' % (name, k), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), 0.05), (x - 0.15 * math.cos(a), y - 0.15 * math.sin(a), 0.1), 0.05, 'char', 'main', sides=5)
    MORE['lights'].append(((x, y, 0.3), 2.2, (1.0, 0.5, 0.25), 0.55, 0.5))
    if smoke:
        MORE['smoke'].append((x, y, 0.25))


# ------------------------------------------------------------------------------------------------ establo

def establo_mas():
    rnd = random.Random(201)
    X, Y = 3.6, 2.6
    # the corral east of the stable: weathered fence, a rail down here and there, the gate lying in the mud
    x0, x1, y0, y1 = 4.9, 9.8, -3.2, 3.0
    patch('corral_mud', (x0 + x1) / 2, (y0 + y1) / 2, 2.6, 3.0, 'mud_b', 'main', 202)
    north = [(x0 + k * (x1 - x0) / 4, y1) for k in range(5)]
    east = [(x1, y1 - k * (y1 - y0) / 5) for k in range(6)]
    south = [(x1 - k * (x1 - x0) / 4, y0) for k in range(5)]
    m_fence('fn', north, broken=(2,), seed=1)
    m_fence('fe', east, broken=(1, 4), seed=2)
    m_fence('fs', south[:3], seed=3)                      # the gap of the gate at the south-west corner
    m_fence('fw', [(x0, y0 + 1.6), (x0, y0 + 3.2), (x0, y1)], seed=4, mat='char_beam')
    boxc('gate', (x0 + 0.9, y0 - 0.9, 0.05), (0.9, 0.55, 0.05), 'boards_f', 'main', rot=(0, 0, 0.35))
    # a hay rack in the corral, a water barrel, hoof-trodden mud
    for k in range(5):
        x = 7.0 + k * 0.25
        cyl('rack_%d' % k, (x, 1.6, 0.4), (x + 0.05, 2.0, 1.15), 0.025, 'beam', 'main', sides=4)
    box('rack_base', (6.9, 1.5, 0.0), (8.2, 2.1, 0.4), 'boards', 'main')
    blob('rack_hay', 'main', (7.55, 1.8, 0.5), (0.6, 0.25, 0.25), 203, 'straw', n=14)
    OBS.append((6.9, 1.5, 8.2, 2.1))
    cyl('cbarrel', (8.9, -2.3, 0.0), (8.9, -2.3, 0.8), 0.3, 'boards', 'main', sides=10)
    OBS.append((8.6, -2.6, 9.2, -2.0))
    # a saddle and its bags thrown over the corral's west rail, a horse collar on a stable post
    boxc('saddle', (x0, 1.2, 0.98), (0.3, 0.22, 0.08), 'leather', 'main', rot=(0.25, 0, 0))
    for s in (-1, 1):
        boxc('saddlebag_%d' % s, (x0 + s * 0.22, 1.2, 0.72), (0.06, 0.16, 0.18), 'leather', 'main')
    SEARCH.append(('Alforjas', 'las alforjas', 'canasto', x0 - 0.3, 1.2))
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        cyl('collar_%d' % k, (X + 0.15, 0.25 * math.cos(a0), 1.5 + 0.32 * math.sin(a0)), (X + 0.15, 0.25 * math.cos(a1), 1.5 + 0.32 * math.sin(a1)),
            0.06, 'leather', 'main', sides=4)
    # the burnt hay wagon on the west side, one wheel gone so it sits crooked
    wx, wy = -6.4, -0.4
    boxc('wagon_bed', (wx, wy, 0.75), (1.3, 0.7, 0.05), 'char', 'main', rot=(0.08, 0.05, 0.1))
    for s in (-1, 1):
        boxc('wagon_side_%d' % s, (wx, wy + s * 0.68, 1.0), (1.3, 0.04, 0.25), 'char', 'main', rot=(0.08, 0.05, 0.1))
    for k, (dx, dy, keep) in enumerate(((-0.9, -0.75, True), (0.9, -0.75, True), (-0.9, 0.75, True), (0.9, 0.75, False))):
        if keep:
            wheel('wwheel_%d' % k, (wx + dx, wy + dy, 0.5), (0.0, 0.0, 0.1), 0.48, 'main', broken=k)
    blob('wagon_hay', 'main', (wx, wy, 1.05), (1.1, 0.55, 0.4), 204, 'straw_burnt', n=18)
    cyl('wagon_shaft', (wx + 1.3, wy, 0.6), (wx + 2.9, wy + 0.3, 0.05), 0.05, 'char', 'main', sides=5)
    OBS.append((wx - 1.4, wy - 0.85, wx + 1.4, wy + 0.85))
    # a ladder against the north plate, rungs burnt through
    for s in (-1, 1):
        cyl('ladder_%d' % s, (-1.6 + s * 0.22, Y + 0.6, 0.0), (-1.6 + s * 0.22, Y + 0.05, 2.5), 0.04, 'char', 'main', sides=4)
    for k in range(6):
        if k == 3:
            continue
        t = (k + 0.5) / 6
        cyl('rung_%d' % k, (-1.82, Y + 0.6 - 0.55 * t, 2.5 * t), (-1.38, Y + 0.6 - 0.55 * t, 2.5 * t), 0.025, 'char', 'main', sides=4)
    # embers still smoking in the ash
    m_ember('ember_a', 1.9, 0.6, 210)
    m_ember('ember_b', -2.0, -0.6, 213)
    m_ember('ember_c', -6.2, -0.1, 216, smoke=False)
    # tools dropped in the panic: buckets, a shovel, horseshoes
    for k, (x, y) in enumerate(((3.3, -3.1), (4.2, -2.6))):
        cyl('bucket_%d' % k, (x, y, 0.0), (x + 0.2 * k, y, 0.3 - 0.25 * k), 0.15, 'char', 'main', sides=8, r1=0.17)
    cyl('shovel', (-4.4, -2.4, 0.03), (-3.4, -2.9, 0.06), 0.025, 'wood', 'main', sides=4)
    boxc('shovel_blade', (-3.3, -2.95, 0.04), (0.11, 0.14, 0.012), 'iron', 'main', rot=(0, 0, 0.45))
    for k, (x, y) in enumerate(((2.2, -2.7), (-0.6, -3.0), (6.1, 0.2))):
        for j in range(5):
            a0, a1 = math.pi * j / 5, math.pi * (j + 1) / 5
            cyl('shoe_%d_%d' % (k, j), (x + 0.07 * math.cos(a0), y + 0.07 * math.sin(a0), 0.015), (x + 0.07 * math.cos(a1), y + 0.07 * math.sin(a1), 0.015), 0.012, 'iron', 'main', sides=3)
    # the stable boy's grave at the north-west: a mound, a cross of two laths, a horseshoe hung on it
    gx, gy = -5.6, 3.3
    blob('grave_mound', 'main', (gx, gy - 0.6, 0.0), (0.4, 0.85, 0.18), 220, 'mud', n=14, under=0.05)
    boxc('grave_cross', (gx, gy, 0.55), (0.04, 0.04, 0.55), 'wood', 'main', rot=(0.1, 0.05, 0))
    boxc('grave_arm', (gx, gy, 0.82), (0.24, 0.035, 0.04), 'wood', 'main', rot=(0.1, 0.05, 0))
    OBS.append((gx - 0.2, gy - 0.12, gx + 0.2, gy + 0.12))
    # crows on the posts and beams
    m_crow('crow_a', (-X, Y, 2.5), -1.2, 230)
    m_crow('crow_b', (X, 0.0, 2.1), 2.4, 232)
    m_crow('crow_c', (x1, y1, 1.0), -2.0, 234)


# ------------------------------------------------------------------------------------------------ carreta

def carreta_mas():
    rnd = random.Random(301)
    L = 3.0
    # the ox, dead in its yoke at the end of the shafts, arrows in its flank
    ox, oy = 4.5, -0.6
    blob('ox_body', 'main', (ox, oy, 0.0), (1.15, 0.55, 0.55), 302, 'ox', n=24, under=0.2)
    blob('ox_head', 'main', (ox + 1.25, oy - 0.25, 0.0), (0.38, 0.26, 0.28), 303, 'ox', n=16, under=0.3)
    for s in (-1, 1):
        cyl('ox_horn_%d' % s, (ox + 1.3, oy - 0.25 + s * 0.2, 0.32), (ox + 1.25, oy - 0.25 + s * 0.45, 0.55), 0.04, 'bone', 'main', sides=4, r1=0.008)
    for k, (dx, dy) in enumerate(((-0.6, -0.5), (0.6, -0.5), (-0.7, -0.35), (0.7, -0.45))):
        cyl('ox_leg_%d' % k, (ox + dx, oy + dy, 0.18), (ox + dx * 1.25, oy + dy - 0.55, 0.12), 0.07, 'ox', 'main', sides=5)
    cyl('ox_yoke', (ox + 0.95, oy - 0.9, 0.55), (ox + 0.95, oy + 0.7, 0.62), 0.07, 'wood', 'main', sides=6)
    for k in range(3):
        p0 = Vector((ox - 0.4 + k * 0.4, oy - 0.45, 0.45))
        d = Vector((rnd.uniform(-0.2, 0.2), -1.0, 0.35)).normalized()
        cyl('ox_arrow_%d' % k, p0, p0 + d * 0.5, 0.008, 'wood_light', 'main', sides=3)
        boxc('ox_fletch_%d' % k, p0 + d * 0.48, (0.004, 0.05, 0.03), 'fletch', 'main')
    patch('ox_blood', ox + 0.3, oy - 0.7, 0.9, 0.5, 'wine', 'main', 304, z=0.01)
    OBS.append((ox - 1.2, oy - 0.6, ox + 1.6, oy + 0.6))
    m_crow('crow_ox', (ox - 0.2, oy, 0.55), 0.6, 305)
    # the guard who fought: on his back west of the cart, spear and shield fallen by him
    gx, gy = -3.6, 0.9
    blob('guard_body', 'main', (gx, gy, 0.0), (0.82, 0.3, 0.22), 310, 'gambeson', n=22, under=0.2)
    m_helmet('guard_helm', (gx - 1.0, gy + 0.15, 0.02))
    blob('guard_head', 'main', (gx - 0.85, gy, 0.0), (0.15, 0.15, 0.12), 311, 'linen', n=12, under=0.2)
    cyl('guard_spear', (gx - 0.6, gy - 0.9, 0.04), (gx + 1.6, gy - 0.4, 0.05), 0.025, 'wood', 'main', sides=4)
    cyl('guard_spear_tip', (gx + 1.6, gy - 0.4, 0.05), (gx + 1.85, gy - 0.35, 0.05), 0.04, 'iron', 'main', sides=4, r1=0.004)
    ob = cyl('guard_shield', (0, 0, -0.03), (0, 0, 0.03), 0.38, 'cloth_r', 'main', sides=10)
    ob.location = (gx + 0.4, gy + 0.75, 0.06)
    for k in range(2):
        p0 = Vector((gx + 0.1 + k * 0.3, gy + 0.05, 0.2))
        cyl('guard_arrow_%d' % k, p0, p0 + Vector((0.05, -0.1, 0.45)), 0.008, 'wood_light', 'main', sides=3)
    OBS.append((gx - 1.0, gy - 0.3, gx + 0.9, gy + 0.3))
    SEARCH.append(('Cadáver del guardia', 'al guardia', 'armario', gx, gy - 0.4))
    # the tree the bandits felled across the road, dragged half aside, the axe cut showing
    tx0, ty0, tx1, ty1 = -5.5, 3.2, 1.8, 4.4
    cyl('felled', (tx0, ty0, 0.3), (tx1, ty1, 0.26), 0.32, 'bark', 'main', sides=9, r1=0.24)
    cyl('felled_cut', (tx0 - 0.02, ty0, 0.3), (tx0 + 0.01, ty0, 0.3), 0.31, 'wood_cut', 'main', sides=9)
    for k, (t, a, ln) in enumerate(((0.3, 1.2, 0.9), (0.55, -1.0, 1.2), (0.75, 1.8, 0.8), (0.9, -0.4, 1.0))):
        p = Vector((tx0 + (tx1 - tx0) * t, ty0 + (ty1 - ty0) * t, 0.35))
        cyl('felled_branch_%d' % k, p, p + Vector((math.cos(a) * ln * 0.4, math.sin(a) * ln, 0.25)), 0.08, 'bark', 'main', sides=5, r1=0.03)
    blob('felled_stump_chips', 'main', (tx0 - 0.6, ty0 - 0.4, 0.0), (0.5, 0.35, 0.05), 320, 'wood_cut', n=12, under=0.1)
    for k in range(4):
        t = (k + 0.5) / 4
        x, y = tx0 + (tx1 - tx0) * t, ty0 + (ty1 - ty0) * t
        OBS.append((x - 1.0, y - 0.45, x + 1.0, y + 0.45))
    # a bandit the guard took with him, by the trunk, his bow and quiver
    bx, by = -1.4, 2.6
    blob('bandit_body', 'main', (bx, by, 0.0), (0.75, 0.28, 0.2), 330, 'cloak', n=20, under=0.2)
    blob('bandit_hood', 'main', (bx + 0.78, by + 0.1, 0.0), (0.17, 0.16, 0.13), 331, 'cloak', n=12, under=0.2)
    for k in range(6):
        a0, a1 = -1.1 + 2.2 * k / 6, -1.1 + 2.2 * (k + 1) / 6
        cyl('bow_%d' % k, (bx - 0.3 + 0.75 * math.sin(a0), by - 0.55 + 0.12 * math.cos(a0), 0.03), (bx - 0.3 + 0.75 * math.sin(a1), by - 0.55 + 0.12 * math.cos(a1), 0.03), 0.018, 'wood', 'main', sides=4)
    cyl('quiver', (bx + 0.4, by - 0.45, 0.06), (bx + 0.9, by - 0.6, 0.08), 0.07, 'leather', 'main', sides=6)
    OBS.append((bx - 0.8, by - 0.3, bx + 1.0, by + 0.3))
    # goods strewn west along the road: a bolt of cloth unrolled, a smashed barrel and its wine, shards, coins, a lantern
    boxc('cloth_bolt', (-4.6, -1.6, 0.01), (1.3, 0.22, 0.008), 'cloth_r', 'main', rot=(0, 0, 0.25))
    cyl('cloth_roll', (-3.3, -1.25, 0.1), (-3.3, -1.75, 0.1), 0.1, 'cloth_r', 'main', sides=8)
    patch('wine', -5.6, -0.5, 0.9, 0.6, 'wine', 'main', 340, z=0.01)
    for k in range(6):
        a = 2 * math.pi * k / 6
        boxc('stave_%d' % k, (-5.6 + 0.45 * math.cos(a), -0.5 + 0.35 * math.sin(a), 0.03), (0.04, 0.3, 0.02), 'boards', 'main', rot=(0, 0, a))
    cyl('barrel_hoop', (-5.5, -0.4, 0.02), (-5.5, -0.4, 0.05), 0.3, 'rusty', 'main', sides=10)
    for k in range(7):
        rock('shard_%d' % k, (-2.8 + rnd.uniform(-0.8, 0.8), -2.6 + rnd.uniform(-0.4, 0.4), 0.02), (0.06, 0.05, 0.03), 'clay', 'main', seed=350 + k, squash=0.6)
    for k in range(12):
        x, y = rnd.uniform(-1.6, 0.2), rnd.uniform(-3.2, -2.4)
        cyl('coin_%d' % k, (x, y, 0.005), (x, y, 0.018), 0.035, 'coins', 'main', sides=6)
    box('lantern', (-2.1, -3.2, 0.0), (-1.9, -3.0, 0.22), 'iron', 'main', rot=(0, 1.3, 0.2))
    m_crow('crow_cart', (0.4, 0.45, 1.5), -2.2, 360)


# ------------------------------------------------------------------------------------------------ altar

def altar_mas():
    rnd = random.Random(401)
    patch('mud_wide', 0.0, 0.3, 5.2, 4.6, 'mud', 'main', 402, z=0.003)
    # the outer ring: stakes with toad skulls, some crowned with brass
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.45
        if abs(math.sin(a) + 1.0) < 0.25:
            continue                            # the gap for the candle path, to the south
        x, y = 4.7 * math.cos(a), 4.2 * math.sin(a)
        h = rnd.uniform(1.8, 2.4)
        top = Vector((x + rnd.uniform(-0.1, 0.1), y + rnd.uniform(-0.1, 0.1), h))
        cyl('totem_%d' % k, (x, y, -0.1), top, 0.06, 'wood', 'main', sides=5, r1=0.04)
        blob('totem_skull_%d' % k, 'main', top + Vector((0, 0, 0.02)), (0.28, 0.23, 0.1), 410 + k, 'toad_skull', n=16, jag=0.08)
        for s in (-1, 1):
            boxc('totem_eye_%d_%d' % (k, s), top + Vector((s * 0.13, -0.12, 0.06)), (0.06, 0.035, 0.05), 'soot', 'main')
        if k % 2 == 0:
            m_crown('totem_crown_%d' % k, top + Vector((0, 0.02, 0.13)), 0.1)
        cyl('totem_cord_%d' % k, top + Vector((0, 0, -0.5)), top + Vector((0.1, -0.1, -0.9)), 0.008, 'rope', 'main', sides=3)
        blob('totem_charm_%d' % k, 'main', top + Vector((0.1, -0.1, -0.97)), (0.04, 0.03, 0.06), 420 + k, 'bone', n=10)
        OBS.append((x - 0.2, y - 0.2, x + 0.2, y + 0.2))
    # the path of candles from the south, on flat stones; two small toad statues guard its start
    for k in range(6):
        y = -6.4 + k * 0.6
        for s in (-1, 1):
            x = s * (0.65 + 0.05 * math.sin(k * 1.7))
            rock('pstone_%d_%d' % (k, s), (x, y, 0.03), (0.15, 0.13, 0.05), 'stone', 'main', seed=430 + k * 2 + (s > 0))
            h = rnd.uniform(0.06, 0.16)
            cyl('pcandle_%d_%d' % (k, s), (x, y, 0.05), (x, y, 0.05 + h), 0.03, 'linen', 'main', sides=6)
            if (k + s) % 3 != 0:
                box('pflame_%d_%d' % (k, s), (x - 0.012, y - 0.012, 0.05 + h), (x + 0.012, y + 0.012, 0.1 + h), 'flame', 'glow')
    MORE['lights'].append(((0.0, -5.0, 0.4), 3.0, (1.0, 0.65, 0.35), 0.5, 0.35))
    for s in (-1, 1):
        sx, sy = s * 1.3, -6.8
        blob('statue_body_%d' % s, 'main', (sx, sy, 0.0), (0.3, 0.26, 0.32), 440 + s, 'idol', n=18, under=0.2)
        blob('statue_head_%d' % s, 'main', (sx, sy - 0.06, 0.35), (0.26, 0.2, 0.15), 442 + s, 'idol', n=14)
        OBS.append((sx - 0.3, sy - 0.3, sx + 0.3, sy + 0.3))
    # the cultists' lean-to at the north-west: forked poles, a ridge, hides over branches; a bedroll, a robe on a peg
    lx, ly = -4.6, 3.6
    for s in (-1, 1):
        cyl('lean_pole_%d' % s, (lx + s * 1.1, ly - 0.5, 0.0), (lx + s * 1.1, ly - 0.5, 1.6), 0.05, 'wood', 'main', sides=5)
    cyl('lean_ridge', (lx - 1.3, ly - 0.5, 1.6), (lx + 1.3, ly - 0.5, 1.6), 0.045, 'wood', 'main', sides=5)
    for k in range(6):
        x = lx - 1.0 + k * 0.4
        cyl('lean_branch_%d' % k, (x, ly - 0.5, 1.6), (x + 0.05, ly + 0.8, 0.0), 0.03, 'wood', 'main', sides=4)
    ob = boxc('lean_hide', (lx, ly + 0.17, 0.82), (1.1, 0.03, 0.85), 'hide', 'main', rot=(-0.89, 0, 0))
    box('lean_bed', (lx - 0.8, ly - 0.3, 0.0), (lx + 0.6, ly + 0.4, 0.07), 'cloak', 'main')
    boxc('lean_robe', (lx + 1.2, ly - 0.55, 1.1), (0.18, 0.05, 0.45), 'robe', 'main')
    OBS.append((lx - 1.2, ly - 0.6, lx + 1.2, ly + 0.8))
    # their cauldron on a tripod, a green brew bubbling over a small fire
    cx, cy = -3.6, 1.7
    for k in range(7):
        a = 2 * math.pi * k / 7
        rock('cring_%d' % k, (cx + 0.38 * math.cos(a), cy + 0.38 * math.sin(a), 0.04), (0.1, 0.09, 0.08), 'stone', 'main', seed=450 + k)
    box('cfire', (cx - 0.15, cy - 0.15, 0.02), (cx + 0.15, cy + 0.15, 0.08), 'ember', 'glow')
    for k in range(3):
        a = k * 2.094
        cyl('ctri_%d' % k, (cx + 0.5 * math.cos(a), cy + 0.5 * math.sin(a), 0.0), (cx, cy, 1.1), 0.025, 'wood', 'main', sides=4)
    cyl('ccauldron', (cx, cy, 0.3), (cx, cy, 0.58), 0.22, 'iron', 'main', sides=10, r1=0.19)
    cyl('cbrew', (cx, cy, 0.55), (cx, cy, 0.57), 0.17, 'brew_g', 'glow', sides=10)
    MORE['lights'].append(((cx, cy, 0.5), 2.6, (0.55, 0.8, 0.4), 0.6, 0.3))
    MORE['bubbles'].append(((cx, cy, 0.58), 0.14))
    MORE['smoke'].append((cx, cy, 0.8))
    OBS.append((cx - 0.5, cy - 0.5, cx + 0.5, cy + 0.5))
    # the sacrificial post to the east: chains and manacles, a dark stain at its foot
    px, py = 3.9, 0.6
    cyl('spost', (px, py, -0.1), (px + 0.05, py, 2.1), 0.13, 'char_beam', 'main', sides=7)
    patch('spost_stain', px, py - 0.2, 0.7, 0.5, 'wine', 'main', 460, z=0.008)
    for s in (-1, 1):
        prev = Vector((px - 0.12, py + s * 0.1, 1.7))
        for j in range(5):
            q = prev + Vector((-0.05, s * 0.05, -0.28))
            cyl('schain_%d_%d' % (s, j), prev, q, 0.015, 'iron', 'main', sides=4)
            prev = q
        cyl('smanacle_%d' % s, prev, prev + Vector((0, 0, -0.08)), 0.05, 'iron', 'main', sides=6)
    cyl('srope', (px - 0.15, py - 0.1, 0.5), (px - 0.7, py - 0.4, 0.02), 0.02, 'rope', 'main', sides=3)
    OBS.append((px - 0.2, py - 0.2, px + 0.2, py + 0.2))
    # a bowl heaped with brass crowns at the idol's feet (the hoard the Toad King keeps grows from here)
    bx, by = 0.3, -1.25
    cyl('cbowl', (bx, by, 0.0), (bx, by, 0.18), 0.22, 'clay', 'main', sides=10, r1=0.3)
    m_crown('bowl_crown_a', (bx - 0.05, by, 0.2), 0.11)
    m_crown('bowl_crown_b', (bx + 0.12, by + 0.06, 0.24), 0.1)
    for k in range(6):
        x, y = bx + rnd.uniform(-0.45, 0.45), by + rnd.uniform(-0.35, 0.2)
        cyl('acoin_%d' % k, (x, y, 0.005), (x, y, 0.018), 0.035, 'coins', 'main', sides=6)
    SEARCH.append(('Cuenco de coronas', 'el cuenco', 'ofrendas', bx, by))
    m_skull('altar_skull2', (-1.6, -1.6, 0.08), 1.0, 470)
    m_crow('crow_altar', (2.5 * math.cos(0.3), 2.1 * math.sin(0.3), 1.9), 2.6, 480)
