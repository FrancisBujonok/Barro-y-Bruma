# Barro y Bruma - the Toad King's lair: a props set (game units, scale 1) like the rocks and the trees.
# Exec edificio_kit.py, then lugares_build.py (its blob, boxc, patch helpers and materials), then this file.
# build_all(); unwrap(PIECES); bake([...], 1024, atlas); export(json, meta(), PARTS)
#   BocaCueva      the mouth: two jagged rock pillars under a heavy lintel, roots and slime hanging, darkness inside
#   Empalados      three stakes at the threshold: a crowned toad skull and two human skulls, bones on cords
#   Estalagmitas   a cluster of wet stalagmites on a rock foot
#   Columna        a cave pillar: a stalagmite and a stalactite grown together
#   NidoSapo       the king's bed: a rim of mud and rotten reeds around a trodden hollow, bones in it
#   Botin          his hoard: brass crowns, coins, a burst chest, shields, helmets, a sword
#   HuesosMonton   a heap of bones and skulls with a rusty helmet
#   Restos         what is left of a traveller: ribcage, skull, cloak, boots, pack, a broken sword
#   HongosBruma    violet Bruma mushrooms on a mossy stone (the code adds their light)
#   Huevos         toad spawn: a mass of green eggs in jelly on a wet patch
import math, random
from mathutils import Vector

PROPS = ['BocaCueva', 'Empalados', 'Estalagmitas', 'Columna', 'NidoSapo', 'Botin', 'HuesosMonton', 'Restos', 'HongosBruma', 'Huevos']
ORIGINS = {'BocaCueva': (0, 0), 'Empalados': (12, 0), 'Estalagmitas': (17, 0), 'Columna': (22, 0), 'NidoSapo': (0, 12),
           'Botin': (8, 12), 'HuesosMonton': (13, 12), 'Restos': (18, 12), 'HongosBruma': (23, 12), 'Huevos': (28, 12)}
EXTRA = ['5b5170', '8a7ab0', '3b4a33', '4f5c40', '666043', '1d2622', '28342e']
for _h in EXTRA:
    if _h not in PALETTE:
        PALETTE.append(_h)
OBST = {}


def origin(name):
    x, y = ORIGINS[name]
    return Vector((x, y, 0.0))


def cave_mats():
    pmat('cave_rock', 'noise', ['141210', '1f1c1a', '2a2420', '3f3e3b', '594a3c'], scale=1.6, grime=0.6, detail=5.0,
         moss={'cols': ['141210', '1d2622', '28342e'], 'cut': 0.6})
    pmat('cave_dark', 'noise', ['141210', '141210', '1f1c1a', '2a2420'], scale=2.0)
    pmat('void', 'flat', ['0c0a09', '0c0a09', '0c0a09'])
    pmat('wet_stone', 'noise', ['1f1c1a', '2a2420', '3f3e3b', '6e6c66', '7d8584'], scale=3.0, grime=0.3)
    pmat('slime', 'noise', ['141210', '1d2622', '28342e', '3b4a33'], scale=5.0)
    pmat('root', 'noise', ['141210', '2a2420', '3d332b'], scale=6.0)
    pmat('reed_rot', 'noise', ['2a2420', '3d332b', '594a3c', '4e4b34'], scale=7.0)
    pmat('brass', 'noise', ['3d332b', '7a6650', 'b08a6a', 'd2ac88'], scale=6.0)
    pmat('coins', 'noise', ['7a6650', 'b08a6a', 'd2ac88'], scale=12.0)
    pmat('rusty', 'noise', ['141210', '3e1a18', '594a3c', '6b2a24'], scale=6.0)
    pmat('shield_a', 'stripes', ['3e1a18', '6b2a24', '2a2420', '594a3c'], scale=3.0, dir='X')
    pmat('shield_b', 'noise', ['2f3436', '4f5a5c', '3f3e3b'], scale=3.0)
    pmat('bruma_cap', 'noise', ['5b5170', '8a7ab0', '8a7ab0', 'c4bfb2'], scale=8.0)
    pmat('stem', 'noise', ['9a968c', 'c4bfb2'], scale=6.0)
    pmat('egg', 'noise', ['3b4a33', '4f5c40', '666043', '7e7752'], scale=9.0)
    pmat('egg_eye', 'flat', ['141210', '141210', '141210'])
    pmat('toad_skull', 'noise', ['6e6c66', '9a968c', 'c4bfb2'], scale=5.0)


def cone(name, part, base, h, r, mat, sides=7, tilt=(0.0, 0.0), r_top=0.02):
    b = Vector(base)
    top = b + Vector((tilt[0], tilt[1], h))
    return cyl(name, b, top, r, mat, part, sides=sides, r1=r_top)


def skull(name, part, c, s, seed, mat='bone', face=(0.0, -1.0)):
    c = Vector(c)
    blob(name, part, c, (0.11 * s, 0.13 * s, 0.11 * s), seed, mat, n=14, jag=0.1)
    fx, fy = face
    for k, sx in enumerate((-1, 1)):
        p = c + Vector((fx * 0.11 * s + sx * 0.04 * s * -fy, fy * 0.11 * s + sx * 0.04 * s * fx, 0.02 * s))
        boxc('%s_eye%d' % (name, k), p, (0.022 * s, 0.022 * s, 0.022 * s), 'soot', part)
    boxc(name + '_jaw', c + Vector((fx * 0.08 * s, fy * 0.08 * s, -0.08 * s)), (0.05 * s, 0.05 * s, 0.025 * s), mat, part)


def long_bone(name, part, p0, p1, r=0.025):
    cyl(name, p0, p1, r, 'bone', part, sides=4)
    for k, p in enumerate((p0, p1)):
        rock('%s_k%d' % (name, k), p, (r * 1.6, r * 1.6, r * 1.6), 'bone', part, seed=k + len(name), squash=1.0)


def crown(name, part, c, r, tilt=(0.0, 0.0)):
    c = Vector(c)
    n = 7
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + Vector((r * math.cos(a0), r * math.sin(a0), tilt[0] * math.cos(a0) + tilt[1] * math.sin(a0)))
        p1 = c + Vector((r * math.cos(a1), r * math.sin(a1), tilt[0] * math.cos(a1) + tilt[1] * math.sin(a1)))
        cyl('%s_band%d' % (name, k), p0, p1, r * 0.18, 'brass', part, sides=4)
        cone('%s_spike%d' % (name, k), part, p0, r * 0.7, r * 0.14, 'brass', sides=4)


# ================================================================================================= the mouth

def boca():
    P = 'BocaCueva'
    o = origin(P)
    W, H, D = 6.4, 4.0, 3.0
    rnd = random.Random(55)
    # the pillars: stacked jagged masses either side
    for s in (-1, 1):
        x = s * (W / 2 + 1.25)
        for k, (z, sz) in enumerate(((0.0, (1.5, 1.9, 2.2)), (2.2, (1.35, 1.7, 1.6)), (3.6, (1.5, 1.8, 1.4)))):
            blob('%s_pil_%d_%d' % (P, s, k), P, o + Vector((x + s * rnd.uniform(-0.2, 0.3), rnd.uniform(-0.3, 0.3), z)), sz, 100 + k + 10 * s,
                 'cave_rock', n=22, jag=0.22, under=0.3)
        # the inner face of the jamb, dark and wet, running into the hill
        boxc('%s_jamb_%d' % (P, s), o + Vector((s * (W / 2 + 0.05), 0.4, H / 2)), (0.25, D / 2, H / 2 + 0.2), 'cave_dark', P)
        OBST.setdefault(P, []).append([s * (W / 2 + 1.25), 0.0, 1.45])
        OBST[P].append([s * (W / 2 + 1.0), 1.3, 1.1])
    # the lintel: a heavy slab and masses above it, merging into the mountain
    blob(P + '_lintel', P, o + Vector((0, -0.2, H + 0.75)), (W / 2 + 1.9, 1.6, 1.0), 120, 'cave_rock', n=26, jag=0.18, under=0.6)
    for k in range(4):
        blob('%s_cap_%d' % (P, k), P, o + Vector((-W / 2 + k * (W / 3) + rnd.uniform(-0.4, 0.4), 0.4, H + 1.7 + rnd.uniform(0, 0.6))),
             (1.7, 1.6, 1.1), 130 + k, 'cave_rock', n=18, jag=0.25)
    # darkness inside: the back plate, the underside of the lintel and the floor running in
    box(P + '_void', o + Vector((-W / 2 - 0.1, D / 2 - 0.1, -0.02)), o + Vector((W / 2 + 0.1, D / 2 + 0.2, H + 0.3)), 'void', P)
    box(P + '_ceil', o + Vector((-W / 2 - 0.1, -0.6, H - 0.05)), o + Vector((W / 2 + 0.1, D / 2 + 0.2, H + 0.25)), 'cave_dark', P)
    box(P + '_floor_in', o + Vector((-W / 2, 0.2, -0.02)), o + Vector((W / 2, D / 2, 0.02)), 'void', P)
    # roots and slime hanging from the lip of the lintel
    for k in range(12):
        x = -W / 2 + 0.3 + k * (W - 0.6) / 11 + rnd.uniform(-0.15, 0.15)
        L = rnd.uniform(0.6, 1.8)
        prev = o + Vector((x, -1.25, H + 0.1))
        for j in range(3):
            q = prev + Vector((rnd.uniform(-0.08, 0.08), rnd.uniform(-0.05, 0.05), -L / 3))
            cyl('%s_root_%d_%d' % (P, k, j), prev, q, 0.035 - j * 0.008, 'root', P, sides=4)
            prev = q
    for k in range(8):
        x = -W / 2 + 0.6 + k * (W - 1.2) / 7
        cone('%s_drip_%d' % (P, k), P, o + Vector((x, -1.1, H + 0.12)), -rnd.uniform(0.25, 0.6), 0.07, 'slime', sides=5)
    # moss and slime trails down the pillars, a slick of slime running out of the mouth
    patch(P + '_slick', o.x, o.y - 1.6, 2.4, 1.4, 'slime', P, 57, z=0.01)
    patch(P + '_mud', o.x, o.y - 1.8, 4.6, 2.2, 'mud', P, 58, z=0.006)
    # a few bones and a skull dropped at the threshold
    for k in range(5):
        a = rnd.uniform(0, math.pi)
        p0 = o + Vector((rnd.uniform(-2.4, 2.4), rnd.uniform(-2.6, -0.8), 0.03))
        long_bone('%s_bone_%d' % (P, k), P, p0, p0 + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, 0.0)))
    skull(P + '_skull', P, o + Vector((1.6, -2.0, 0.1)), 1.0, 59)


def empalados():
    P = 'Empalados'
    o = origin(P)
    rnd = random.Random(61)
    stakes = [(0.0, 0.0, 2.6, 'toad'), (-0.9, 0.35, 1.9, 'man'), (0.85, 0.45, 2.1, 'man')]
    for k, (x, y, h, kind) in enumerate(stakes):
        b = o + Vector((x, y, -0.1))
        top = b + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), h))
        cyl('%s_stake_%d' % (P, k), b, top, 0.06, 'wood', P, sides=5, r1=0.04)
        cone('%s_tip_%d' % (P, k), P, top, 0.22, 0.04, 'wood', sides=4)
        if kind == 'toad':
            # a broad flat toad skull with big eye holes and a little brass crown
            blob('%s_tskull' % P, P, top + Vector((0, 0, -0.05)), (0.32, 0.26, 0.12), 62, 'toad_skull', n=18, jag=0.08)
            for s in (-1, 1):
                boxc('%s_teye_%d' % (P, s), top + Vector((s * 0.15, -0.14, 0.03)), (0.07, 0.04, 0.06), 'soot', P)
            boxc('%s_tmouth' % P, top + Vector((0, -0.24, -0.07)), (0.24, 0.02, 0.02), 'soot', P)
            crown('%s_crown' % P, P, top + Vector((0, 0.02, 0.08)), 0.11)
        else:
            skull('%s_skull_%d' % (P, k), P, top + Vector((0, 0, -0.06)), 1.2, 63 + k)
        # cords with bones and a rag
        for j in range(2):
            z = h * (0.62 - 0.12 * j)
            cyl('%s_cord_%d_%d' % (P, k, j), b + Vector((0, 0, z)), b + Vector((0.12, -0.1, z - 0.35)), 0.008, 'rope', P, sides=3)
            long_bone('%s_cbone_%d_%d' % (P, k, j), P, b + Vector((0.12, -0.1, z - 0.36)), b + Vector((0.14, -0.1, z - 0.62)), r=0.018)
        OBST.setdefault(P, []).append([x, y, 0.28])
    boxc(P + '_rag', o + Vector((0.08, -0.07, 1.6)), (0.12, 0.01, 0.3), 'cloth_r', P, rot=(0, 0.15, 0.2))
    patch(P + '_mud', o.x, o.y + 0.2, 1.5, 0.9, 'mud', P, 64)


# ================================================================================================= inside

def estalagmitas():
    P = 'Estalagmitas'
    o = origin(P)
    rnd = random.Random(71)
    blob(P + '_foot', P, o, (1.0, 0.85, 0.35), 72, 'cave_rock', n=18, under=0.2)
    for k, (x, y, h, r) in enumerate(((0.0, 0.0, 2.4, 0.42), (0.55, 0.25, 1.5, 0.3), (-0.5, 0.3, 1.1, 0.26), (0.3, -0.5, 0.8, 0.22),
                                       (-0.35, -0.45, 1.7, 0.3), (0.85, -0.25, 0.55, 0.16))):
        cone('%s_%d' % (P, k), P, o + Vector((x, y, 0.1)), h, r, 'wet_stone', sides=7, tilt=(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)))
        # a ring of slime at the foot of the tall ones
        if h > 1.4:
            cyl('%s_ring_%d' % (P, k), o + Vector((x, y, 0.1)), o + Vector((x, y, 0.22)), r * 1.15, 'slime', P, sides=7, r1=r * 0.95)
    OBST[P] = [[0.0, 0.0, 0.75]]


def columna():
    P = 'Columna'
    o = origin(P)
    blob(P + '_foot', P, o, (1.1, 1.0, 0.5), 81, 'cave_rock', n=20, under=0.2)
    cyl(P + '_low', o + Vector((0, 0, 0.2)), o + Vector((0.05, 0.03, 2.9)), 0.75, 'wet_stone', P, sides=9, r1=0.28)
    cyl(P + '_waist', o + Vector((0.05, 0.03, 2.8)), o + Vector((0.06, 0.02, 3.4)), 0.28, 'wet_stone', P, sides=8, r1=0.32)
    cyl(P + '_high', o + Vector((0.06, 0.02, 3.3)), o + Vector((0.1, -0.05, 5.8)), 0.32, 'wet_stone', P, sides=9, r1=0.95)
    blob(P + '_cap', P, o + Vector((0.1, -0.05, 5.8)), (1.1, 1.0, 0.45), 82, 'cave_rock', n=18)
    # flowstone folds down one side and a smaller stalagmite at the foot
    for k in range(4):
        a = -1.2 + k * 0.5
        cyl('%s_fold_%d' % (P, k), o + Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0.3)), o + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 2.4)), 0.12,
            'wet_stone', P, sides=5, r1=0.05)
    cone(P + '_small', P, o + Vector((0.9, -0.5, 0.1)), 0.9, 0.2, 'wet_stone')
    OBST[P] = [[0.0, 0.0, 0.85]]


def nido():
    P = 'NidoSapo'
    o = origin(P)
    rnd = random.Random(91)
    patch(P + '_hollow', o.x, o.y, 2.4, 2.0, 'mud', P, 92, z=0.01)
    patch(P + '_slime', o.x + 0.3, o.y - 0.2, 1.3, 1.0, 'slime', P, 93, z=0.016)
    # the rim: lumps of mud and reeds heaped around
    for k in range(14):
        a = 2 * math.pi * k / 14 + rnd.uniform(-0.1, 0.1)
        r = rnd.uniform(2.3, 2.7)
        blob('%s_rim_%d' % (P, k), P, o + Vector((r * math.cos(a), r * 0.85 * math.sin(a), 0.0)), (0.7, 0.5, rnd.uniform(0.25, 0.45)), 94 + k, 'mud', n=14, under=0.2)
    # rotten reeds and straw laid every which way
    for k in range(60):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.3, 2.6)
        p = o + Vector((r * math.cos(a), r * 0.85 * math.sin(a), 0.05 + (0.25 if r > 2.1 else 0.0)))
        d = rnd.uniform(0, math.pi)
        L = rnd.uniform(0.5, 1.1)
        cyl('%s_reed_%d' % (P, k), p, p + Vector((math.cos(d) * L, math.sin(d) * L, rnd.uniform(-0.05, 0.1))), 0.018, 'reed_rot', P, sides=3)
    # bones in it: a skull, ribs, long bones, a crushed shield
    skull(P + '_skull', P, o + Vector((-0.8, -0.6, 0.1)), 1.1, 95)
    for k in range(6):
        a = rnd.uniform(0, math.pi)
        p0 = o + Vector((rnd.uniform(-1.6, 1.6), rnd.uniform(-1.3, 1.3), 0.05))
        long_bone('%s_bone_%d' % (P, k), P, p0, p0 + Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.0)))
    cyl(P + '_shield', o + Vector((1.1, 0.7, 0.04)), o + Vector((1.12, 0.72, 0.1)), 0.42, 'shield_a', P, sides=10)


def botin():
    P = 'Botin'
    o = origin(P)
    rnd = random.Random(101)
    # a heap of coins and brass under everything
    blob(P + '_heap', P, o, (1.2, 0.9, 0.38), 102, 'coins', n=22, jag=0.1, under=0.1)
    for k in range(26):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.9, 1.7)
        p = o + Vector((r * math.cos(a), r * 0.8 * math.sin(a), 0.01))
        cyl('%s_coin_%d' % (P, k), p, p + Vector((0, 0, 0.015)), 0.04, 'brass', P, sides=6)
    # the burst chest on top, lid thrown back
    c = o + Vector((0.2, 0.25, 0.28))
    boxc(P + '_chest', c + Vector((0, 0, 0.22)), (0.42, 0.26, 0.24), 'wood', P, rot=(0, 0, 0.2))
    boxc(P + '_lid', c + Vector((-0.02, 0.36, 0.62)), (0.43, 0.04, 0.24), 'wood', P, rot=(-0.35, 0, 0.2))
    for k in range(2):
        boxc('%s_band_%d' % (P, k), c + Vector((-0.2 + 0.4 * k, 0, 0.22)), (0.03, 0.28, 0.25), 'rusty', P, rot=(0, 0, 0.2))
    blob(P + '_gold', P, c + Vector((0, 0, 0.44)), (0.36, 0.2, 0.08), 103, 'coins', n=12)
    # crowns: one on the heap, one rolled away, one on a skull
    crown(P + '_crown_a', P, o + Vector((-0.6, -0.2, 0.36)), 0.14, tilt=(0.05, 0.02))
    crown(P + '_crown_b', P, o + Vector((1.25, -0.55, 0.06)), 0.13, tilt=(0.08, -0.04))
    skull(P + '_skull', P, o + Vector((-0.95, 0.35, 0.18)), 1.0, 104)
    crown(P + '_crown_c', P, o + Vector((-0.95, 0.35, 0.3)), 0.12)
    # shields leaning on the heap, helmets, a sword stuck in, candlesticks and goblets
    for k, (x, y, rot, m) in enumerate(((0.95, 0.5, (1.2, 0, 0.6), 'shield_a'), (-0.3, 0.75, (1.35, 0, -0.2), 'shield_b'))):
        ob = cyl('%s_shield_%d' % (P, k), (0, 0, -0.03), (0, 0, 0.03), 0.38, m, P, sides=10)
        ob.location = o + Vector((x, y, 0.35))
        ob.rotation_euler = rot
    for k, (x, y) in enumerate(((0.55, -0.55), (-0.4, -0.65))):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=0.17)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS')
        _obj('%s_helm_%d' % (P, k), bm, 'rusty', P, loc=o + Vector((x, y, 0.2 - 0.12 * k)))
    cyl(P + '_sword', o + Vector((-0.1, -0.1, 0.25)), o + Vector((-0.2, -0.05, 1.25)), 0.025, 'shield_b', P, sides=4)
    cyl(P + '_guard', o + Vector((-0.3, -0.05, 1.08)), o + Vector((-0.1, -0.05, 1.1)), 0.02, 'brass', P, sides=4)
    for k, (x, y) in enumerate(((0.8, -0.1), (-1.1, -0.35))):
        cyl('%s_goblet_%d' % (P, k), o + Vector((x, y, 0.15 + 0.1 * (1 - k))), o + Vector((x, y, 0.3 + 0.1 * (1 - k))), 0.06, 'brass', P, sides=6, r1=0.03)
    cyl(P + '_candlestick', o + Vector((1.4, 0.2, 0.0)), o + Vector((1.4, 0.2, 0.6)), 0.03, 'brass', P, sides=5)
    OBST[P] = [[0.2, 0.25, 0.75]]


def huesos():
    P = 'HuesosMonton'
    o = origin(P)
    rnd = random.Random(111)
    blob(P + '_dirt', P, o, (0.7, 0.6, 0.12), 112, 'mud', n=12, under=0.1)
    for k in range(16):
        a = rnd.uniform(0, math.pi)
        r = rnd.uniform(0.0, 0.7)
        b = rnd.uniform(0, 2 * math.pi)
        p0 = o + Vector((r * math.cos(b), r * math.sin(b), 0.08 + 0.15 * (0.7 - r)))
        long_bone('%s_b_%d' % (P, k), P, p0, p0 + Vector((math.cos(a) * 0.42, math.sin(a) * 0.42, rnd.uniform(-0.06, 0.06))))
    for k, (x, y, z) in enumerate(((0.0, -0.1, 0.25), (0.35, 0.2, 0.15), (-0.4, 0.15, 0.12))):
        skull('%s_skull_%d' % (P, k), P, o + Vector((x, y, z)), 1.0, 113 + k)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=0.16)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS')
    _obj(P + '_helm', bm, 'rusty', P, loc=o + Vector((0.55, -0.3, 0.04)))


def restos():
    P = 'Restos'
    o = origin(P)
    rnd = random.Random(121)
    patch(P + '_cloak', o.x - 0.1, o.y + 0.1, 0.8, 0.5, 'cloak', P, 122, z=0.015)
    cyl(P + '_spine', o + Vector((-0.5, 0, 0.12)), o + Vector((0.4, 0.05, 0.1)), 0.03, 'bone', P, sides=4)
    for k in range(6):
        x = -0.35 + k * 0.1
        for s in (-1, 1):
            cyl('%s_rib_%d_%d' % (P, k, s), o + Vector((x, 0.0, 0.14)), o + Vector((x + 0.03, s * 0.24, 0.02)), 0.014, 'bone', P, sides=3)
    skull(P + '_skull', P, o + Vector((-0.72, 0.05, 0.1)), 1.0, 123, face=(-0.6, -0.8))
    for k in range(2):
        long_bone('%s_leg_%d' % (P, k), P, o + Vector((0.45, -0.1 + 0.2 * k, 0.04)), o + Vector((0.95, -0.2 + 0.35 * k, 0.04)))
    for k, (x, y) in enumerate(((1.05, -0.25), (1.1, 0.2))):
        blob('%s_boot_%d' % (P, k), P, o + Vector((x, y, 0.0)), (0.16, 0.08, 0.09), 124 + k, 'leather', n=12, under=0.2)
    blob(P + '_pack', P, o + Vector((-0.2, 0.6, 0.0)), (0.26, 0.2, 0.22), 126, 'leather', n=14, under=0.2)
    cyl(P + '_blade', o + Vector((0.2, -0.55, 0.03)), o + Vector((0.75, -0.7, 0.03)), 0.022, 'shield_b', P, sides=4)
    cyl(P + '_hilt', o + Vector((0.12, -0.53, 0.03)), o + Vector((-0.1, -0.48, 0.03)), 0.02, 'leather', P, sides=4)


def hongos_bruma():
    P = 'HongosBruma'
    o = origin(P)
    rnd = random.Random(131)
    blob(P + '_stone', P, o, (0.5, 0.42, 0.25), 132, 'cave_rock', n=14, under=0.2)
    for k in range(10):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.0, 0.5)
        b = o + Vector((r * math.cos(a), r * math.sin(a), 0.12 + max(0.0, 0.22 - r * 0.4)))
        h = rnd.uniform(0.1, 0.35)
        cap = rnd.uniform(0.05, 0.13)
        top = b + Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, h))
        cyl('%s_stem_%d' % (P, k), b, top, cap * 0.25, 'stem', P, sides=5, r1=cap * 0.2)
        cyl('%s_cap_%d' % (P, k), top - Vector((0, 0, cap * 0.15)), top + Vector((0, 0, cap * 0.55)), cap, 'bruma_cap', P, sides=8, r1=cap * 0.3)


def huevos():
    P = 'Huevos'
    o = origin(P)
    rnd = random.Random(141)
    patch(P + '_wet', o.x, o.y, 1.0, 0.75, 'slime', P, 142, z=0.01)
    for k in range(28):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.0, 0.75) ** 0.8
        s = rnd.uniform(0.07, 0.12)
        p = o + Vector((r * math.cos(a), r * 0.75 * math.sin(a), s * 0.7 + (0.12 if r < 0.4 else 0.0)))
        rock('%s_egg_%d' % (P, k), p, (s, s, s), 'egg', P, seed=143 + k, squash=1.0)
        if k % 2 == 0:
            boxc('%s_eye_%d' % (P, k), p + Vector((0, -s * 0.8, s * 0.1)), (s * 0.25, s * 0.15, s * 0.25), 'egg_eye', P)


BUILDERS = {'BocaCueva': boca, 'Empalados': empalados, 'Estalagmitas': estalagmitas, 'Columna': columna, 'NidoSapo': nido,
            'Botin': botin, 'HuesosMonton': huesos, 'Restos': restos, 'HongosBruma': hongos_bruma, 'Huevos': huevos}


def build_all():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    OBST.clear()
    mats()
    cave_mats()
    for name in PROPS:
        BUILDERS[name]()
    bpy.context.view_layer.update()
    return len(PIECES)


def meta():
    props = {}
    for part in PROPS:
        c = origin(part)
        vs = [ob.matrix_world @ v.co for ob in PIECES if ob['part'] == part for v in ob.data.vertices]
        xs = [p.x - c.x for p in vs]
        ys = [p.y - c.y for p in vs]
        props[part] = {'obstacles': OBST.get(part, []),
                       'half': [round(max(abs(min(xs)), max(xs)), 2), round(max(abs(min(ys)), max(ys)), 2)],
                       'axis': 0.0, 'height': round(max(p.z for p in vs), 2)}
    return {'name': 'Cueva', 'kind': 'props', 'scale': 1.0, 'warm': 0.08, 'cool': 0.4, 'props': props}


PARTS = {name: {'group': 'props', 'role': 'static', 'pivot': tuple(origin(name))} for name in PROPS}


def ground():
    pmat('ground_ao', 'flat', ['141210', '141210', '141210'])
    bpy.ops.mesh.primitive_plane_add(size=80, location=(10, 6, 0))
    g = bpy.context.active_object
    g.name = 'ground_ao'
    g.data.materials.append(MATS['ground_ao'])
    return [g]
