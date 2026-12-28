# Barro y Bruma - what stands outside the houses of Cenizal, the quarter outside the wall of the city (2026-12-28).
# Built with edificio_kit.py (exec it first in the same namespace), in game metres (scale 1.0; the hero is 2.7 m tall).
# They replace the old primitive prefabs (Well, Cart, Lantern, Fence) everywhere on the map, and add what makes the
# square read as a poor quarter waiting at a shut gate. Unity: Resources/Props/<name> (BuildingImporter, kind "props").
# Build: exec the kit and this, cenizal_all(), unwrap(PIECES, 0.003), bake([PIECES], 1024, atlas.png) and
# export(building.json, {'name': 'CenizalCosas', 'kind': 'props', 'scale': 1.0, 'props': cenizal_info()}, cenizal_parts()).
import math, random

NAMES = ['Pozo', 'PozoSeco', 'Carro', 'CarroVacio', 'Farol', 'Valla', 'VallaRota', 'Tendedero', 'Lenera', 'Puesto',
         'Carpa', 'Brasero', 'EntradaCenizal', 'Bultos', 'Avisos', 'Abrevadero']
SPOTC = {n: ((k % 4) * 12.0, (k // 4) * 9.0) for k, n in enumerate(NAMES)}
_now = [None, 0]


def c_mats():
    pmat('stone', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66', '9a968c'], scale=0.95, mortar=0.05, grime=0.35)
    pmat('stone_dark', 'noise', ['3f3e3b', '6e6c66', '6e6c66', '9a968c'], scale=2.2)
    pmat('flags', 'stone', ['2a2420', '3d332b', '594a3c', '6e6c66'], scale=0.6, mortar=0.05)
    pmat('soot', 'flat', ['141210', '141210', '2a2420'])
    pmat('water', 'noise', ['2f3436', '2f3436', '4f5a5c', '7d8584'], scale=2.5)
    pmat('wood', 'noise', ['2a2420', '3d332b', '594a3c'], scale=2.4)
    pmat('wood_light', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=2.4)
    pmat('beam', 'logs', ['141210', '2a2420', '3d332b', '594a3c'], scale=1.5)
    pmat('bark', 'logs', ['2a2420', '3d332b', '594a3c'], scale=2.5)
    pmat('cut', 'noise', ['7a6650', '9c8a70', 'b08a6a'], scale=5.0)
    pmat('boards_x', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(1.9, 0.2), axes='xy', mortar=0.03)
    pmat('boards_z', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(1.9, 0.2), axes='xz', mortar=0.03)
    pmat('stake', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(2.6, 0.23), axes='zx', mortar=0.04, grime=0.2)
    pmat('shingle', 'shingles', ['141210', '2a2420', '3f3e3b', '4f5a5c'], size=(0.3, 0.42), axes='xy', mortar=0.06,
         coords='object', moss={'cols': ['3d332b', '4e4b34', '4e4b34'], 'cut': 0.7})
    pmat('iron', 'flat', ['141210', '2f3436', '3f3e3b'])
    pmat('rope', 'noise', ['7a6650', '9c8a70', 'b08a6a'], scale=9.0)
    pmat('straw', 'noise', ['7a6650', '9c8a70', 'b08a6a'], scale=6.0)
    pmat('sack', 'noise', ['594a3c', '7a6650', '9c8a70', '9c8a70'], scale=3.0)
    pmat('linen', 'noise', ['6e6c66', '9a968c', 'c4bfb2', 'c4bfb2'], scale=2.4)
    pmat('canvas', 'noise', ['594a3c', '7a6650', '7a6650', '9c8a70'], scale=1.6)
    pmat('wool', 'stripes', ['2f3436', '4f5a5c', '3d332b', '4f5a5c'], scale=0.5, dir='X')
    pmat('red', 'noise', ['3e1a18', '6b2a24', '6b2a24', '8f4a36'], scale=2.0)
    pmat('awning', 'stripes', ['6b2a24', '9a968c', '6b2a24', '9a968c'], scale=0.17, dir='X', distortion=0.1)
    pmat('clay', 'noise', ['3e1a18', '6b2a24', '8f4a36'], scale=5.0)
    pmat('green', 'noise', ['3d332b', '4e4b34', '6f6a45'], scale=6.0)
    pmat('paper', 'noise', ['9a968c', 'c4bfb2', 'e6e2d4'], scale=5.0)
    pmat('ember', 'noise', ['b24a36', 'd2ac88', 'b24a36'], scale=8.0, glow=True)
    pmat('flame', 'flat', ['d2ac88', 'e6e2d4', 'd2ac88'], glow=True)


def begin(n):
    _now[0], _now[1] = n, len(PIECES)


def end():
    ox, oy = SPOTC[_now[0]]
    for ob in PIECES[_now[1]:]:
        ob.location.x += ox
        ob.location.y += oy


def tilt(name, c, half, mat, part, rot):
    ob = box(name, (-half[0], -half[1], -half[2]), half, mat, part, rot=rot)
    ob.location = c
    return ob


def sack(name, x, y, r, part, seed, z=0.0, mat='sack'):
    rock(name, (x, y, z + r * 0.75), (r, r * 0.8, r * 1.05), mat, part, seed=seed, squash=1.0)


def wheel(name, x, y, z, r, part, rot=(0, 0, 0)):
    """A spoked wheel standing across y."""
    n = 14
    for k in range(n):
        a = 2 * math.pi * k / n
        ob = box('%s_r%d' % (name, k), (-r * math.pi / n * 1.12, -0.06, -0.07), (r * math.pi / n * 1.12, 0.06, 0.07), 'wood', part, rot=(0, -a + math.pi / 2, 0))
        ob.location = (x + math.cos(a) * (r - 0.07), y, z + math.sin(a) * (r - 0.07))
    for k in range(4):
        a = math.pi * k / 4
        ob = box('%s_s%d' % (name, k), (-r + 0.1, -0.035, -0.04), (r - 0.1, 0.035, 0.04), 'wood_light', part, rot=(0, -a, 0))
        ob.location = (x, y, z)
    cyl(name + '_hub', (x, y - 0.13, z), (x, y + 0.13, z), 0.13, 'iron', part, sides=8)


def well_ring(p, dry=False):
    n = 13
    for lv in range(3):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (lv % 2)) / n
            ob = box('wr%d_%d' % (lv, k), (-0.31, -0.2, -0.17), (0.31, 0.2, 0.17), 'stone' if (k + lv) % 3 else 'stone_dark', p, rot=(0, 0, a))
            ob.location = (math.sin(a) * 1.12, -math.cos(a) * 1.12, 0.17 + 0.32 * lv)
    cyl('wdark', (0, 0, 0.0), (0, 0, 0.62), 0.98, 'soot' if dry else 'water', p, sides=16)
    cyl('wskirt', (0, 0, 0.0), (0, 0, 0.05), 2.35, 'flags', p, sides=18)


def pozo():
    p = 'Pozo'
    begin(p)
    well_ring(p)
    for s in (-1, 1):
        box('wp%d' % s, (s * 1.18 - 0.11, -0.11, 0.0), (s * 1.18 + 0.11, 0.11, 3.0), 'beam', p)
        cyl('wb%d' % s, (s * 1.12, 0.0, 2.3), (s * 0.55, 0.0, 2.9), 0.06, 'wood', p, sides=4)
    box('wtop', (-1.45, -0.1, 2.9), (1.45, 0.1, 3.08), 'beam', p)
    cyl('waxle', (-1.5, 0, 1.95), (1.35, 0, 1.95), 0.07, 'wood_light', p, sides=6)
    cyl('wcoil', (-0.45, 0, 1.95), (0.35, 0, 1.95), 0.16, 'rope', p, sides=8)
    cyl('wrope', (0.1, 0.0, 1.85), (0.1, 0.0, 1.0), 0.03, 'rope', p, sides=4)
    cyl('wcrank', (-1.5, 0, 1.95), (-1.5, -0.32, 1.72), 0.045, 'iron', p, sides=5)
    # roof of shingles
    for s in (-1, 1):
        for r in range(3):
            t = (r + 0.5) / 3
            tilt('wroof%d_%d' % (s, r), (0, s * (0.08 + 1.0 * t), 3.72 - 0.72 * t + 0.02 * (2 - r)), (1.75, 0.24, 0.04), 'shingle', p, (-s * math.radians(37), 0, 0))
    cyl('wridge', (-1.8, 0, 3.8), (1.8, 0, 3.8), 0.08, 'beam', p, sides=5)
    # the bucket on the rim, and the trough where wounds and clothes are washed
    cyl('wbucket', (0.55, -1.0, 0.98), (0.55, -1.0, 1.32), 0.17, 'boards_z', p, sides=8, r1=0.21)
    cyl('wbucketw', (0.55, -1.0, 1.29), (0.55, -1.0, 1.33), 0.17, 'water', p, sides=8)
    box('tr_a', (-3.05, -1.05, 0.0), (-1.55, -0.85, 0.62), 'stone_dark', p)
    box('tr_b', (-3.05, -0.35, 0.0), (-1.55, -0.15, 0.62), 'stone_dark', p)
    box('tr_c', (-3.05, -0.85, 0.0), (-2.87, -0.35, 0.62), 'stone_dark', p)
    box('tr_d', (-1.73, -0.85, 0.0), (-1.55, -0.35, 0.62), 'stone_dark', p)
    box('tr_w', (-2.87, -0.85, 0.0), (-1.73, -0.35, 0.5), 'water', p)
    box('tr_cl', (-2.65, -1.1, 0.35), (-2.2, -0.86, 0.66), 'linen', p)
    end()


def pozo_seco():
    p = 'PozoSeco'
    begin(p)
    well_ring(p, dry=True)
    box('dp1', (-1.29, -0.11, 0.0), (-1.07, 0.11, 2.6), 'beam', p)
    tilt('dp2', (1.2, 0.0, 0.75), (0.11, 0.11, 0.75), 'beam', p, (0, math.radians(8), 0))
    cyl('dax', (-1.18, 0, 2.45), (1.6, -0.5, 0.95), 0.08, 'wood', p, sides=6)
    cyl('dcoil', (-0.5, -0.13, 2.08), (0.1, -0.24, 1.76), 0.15, 'rope', p, sides=8)
    cyl('drope', (0.0, -0.22, 1.75), (0.0, -0.1, 0.5), 0.03, 'rope', p, sides=4)
    tilt('dboard', (-0.35, 0.5, 1.0), (0.95, 0.16, 0.03), 'boards_x', p, (0, 0, 0.25))
    for k, (x, y) in enumerate(((1.8, -1.0), (1.45, -1.45), (-1.7, -1.1))):
        rock('dr%d' % k, (x, y, 0.12), (0.3, 0.25, 0.25), 'stone_dark', p, seed=70 + k)
    end()


def cart_body(p, tiltx=0.0):
    box('cb', (-1.45, -0.72, 0.85), (1.35, 0.72, 0.97), 'boards_x', p)
    for s in (-1, 1):
        box('cs%d' % s, (-1.45, s * 0.72 - 0.04, 0.97), (1.35, s * 0.72 + 0.04, 1.42), 'boards_z', p)
        for x in (-1.35, -0.1, 1.2):
            box('cp%d%.1f' % (s, x), (x - 0.05, s * 0.78 - 0.05, 0.75), (x + 0.05, s * 0.78 + 0.05, 1.55), 'beam', p)
        cyl('csh%d' % s, (1.2, s * 0.45, 0.9), (3.1, s * 0.4, 0.45), 0.06, 'wood', p, sides=5)
    box('cback', (-1.49, -0.72, 0.97), (-1.41, 0.72, 1.35), 'boards_z', p)
    cyl('cax', (0, -0.95, 0.68), (0, 0.95, 0.68), 0.07, 'iron', p, sides=6)


def carro():
    p = 'Carro'
    begin(p)
    cart_body(p)
    wheel('wa', 0, -0.92, 0.68, 0.68, p)
    wheel('wb', 0, 0.92, 0.68, 0.68, p)
    cyl('cleg', (2.9, 0, 0.0), (2.6, 0, 0.6), 0.05, 'wood', p, sides=4)
    sack('s1', -0.95, -0.25, 0.4, p, 1, 0.97)
    sack('s2', -0.9, 0.35, 0.36, p, 2, 0.97)
    sack('s3', -0.25, 0.2, 0.38, p, 3, 0.97)
    box('cch', (0.25, -0.5, 0.97), (0.95, 0.05, 1.42), 'wood_light', p)
    box('cchl', (0.22, -0.53, 1.42), (0.98, 0.08, 1.52), 'wood', p)
    cyl('croll', (0.15, 0.4, 1.12), (1.15, 0.4, 1.12), 0.2, 'red', p, sides=8)
    cyl('croll2', (0.2, 0.3, 1.45), (1.05, 0.38, 1.45), 0.15, 'wool', p, sides=8)
    cyl('cpot', (-0.35, -0.48, 0.97), (-0.35, -0.48, 1.3), 0.17, 'iron', p, sides=8, r1=0.2)
    end()


def carro_vacio():
    p = 'CarroVacio'
    begin(p)
    cart_body(p)
    wheel('wa', 0, 0.92, 0.68, 0.68, p)
    # the near wheel came off and leans on the side; the axle rests on a stone
    wheel('wb', 0, 0, 0, 0.66, p)
    for ob in PIECES[-19:]:
        loc = ob.location.copy()
        ob.location = (loc.x - 0.75, -1.12 - loc.z * 0.28, 0.66 + loc.z * 0.95)
        ob.rotation_euler.x += 0.28
    rock('cst', (0, -0.95, 0.28), (0.34, 0.26, 0.45), 'stone_dark', p, seed=8, squash=1.0)
    for k in range(5):
        tilt('cstr%d' % k, (-1.0 + k * 0.45, -0.2 + 0.1 * (k % 3), 1.0), (0.3, 0.2, 0.05), 'straw', p, (0, 0, k * 0.9))
    end()


def lantern(p, x, y, z, s=1.0):
    """An iron lantern hanging with its top at z."""
    box('lt%.1f%.1f' % (x, y), (x - 0.2 * s, y - 0.2 * s, z - 0.14), (x + 0.2 * s, y + 0.2 * s, z), 'iron', p)
    cyl('ltc%.1f%.1f' % (x, y), (x, y, z), (x, y, z + 0.16), 0.12, 'iron', p, sides=5, r1=0.02)
    box('lb%.1f%.1f' % (x, y), (x - 0.2 * s, y - 0.2 * s, z - 0.62), (x + 0.2 * s, y + 0.2 * s, z - 0.55), 'iron', p)
    for dx in (-1, 1):
        for dy in (-1, 1):
            box('lc%.1f%.1f%d%d' % (x, y, dx, dy), (x + dx * 0.17 * s - 0.03, y + dy * 0.17 * s - 0.03, z - 0.56), (x + dx * 0.17 * s + 0.03, y + dy * 0.17 * s + 0.03, z - 0.13), 'iron', p)
    box('lf%.1f%.1f' % (x, y), (x - 0.13 * s, y - 0.13 * s, z - 0.54), (x + 0.13 * s, y + 0.13 * s, z - 0.16), 'flame', p + '_glow')


def farol():
    p = 'Farol'
    begin(p)
    for k in range(5):
        a = k * 1.26
        rock('fst%d' % k, (math.cos(a) * 0.24, math.sin(a) * 0.24, 0.08), (0.2, 0.17, 0.2), 'stone_dark', p, seed=30 + k)
    box('fpost', (-0.09, -0.09, 0.0), (0.09, 0.09, 3.15), 'beam', p)
    box('farm', (-0.25, -0.06, 2.88), (0.85, 0.06, 3.0), 'beam', p)
    cyl('fbr', (0.05, 0, 2.35), (0.55, 0, 2.88), 0.045, 'wood', p, sides=4)
    cyl('fch', (0.68, 0, 2.88), (0.68, 0, 2.66), 0.025, 'iron', p, sides=4)
    lantern(p, 0.68, 0.0, 2.6)
    end()


def valla():
    p = 'Valla'
    rnd = random.Random(3)
    begin(p)
    for k, x in enumerate((-1.9, -0.65, 0.65, 1.9)):
        h = 1.35 + rnd.uniform(-0.12, 0.16)
        tilt('vp%d' % k, (x, 0, h / 2), (0.09, 0.09, h / 2), 'beam', p, (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.06, 0.06), 0))
    for k, z in enumerate((0.45, 0.8, 1.12)):
        cyl('vr%d' % k, (-2.1, -0.1 if k != 1 else 0.1, z + rnd.uniform(-0.05, 0.05)), (2.1, -0.1 if k != 1 else 0.1, z + rnd.uniform(-0.05, 0.05)), 0.055, 'wood', p, sides=5)
    end()


def valla_rota():
    p = 'VallaRota'
    begin(p)
    for k, (x, h, a) in enumerate(((-1.9, 1.4, 0.03), (-0.65, 1.25, -0.08), (0.75, 0.6, 0.12), (1.9, 1.35, 0.16))):
        tilt('vp%d' % k, (x, 0, h / 2), (0.09, 0.09, h / 2), 'beam', p, (0, a, 0))
    cyl('vr0', (-2.1, -0.1, 0.5), (0.2, -0.1, 0.42), 0.055, 'wood', p, sides=5)
    cyl('vr1', (-2.1, 0.1, 0.95), (0.9, 0.1, 0.05), 0.055, 'wood', p, sides=5)
    cyl('vr2', (0.6, -0.35, 0.06), (2.2, -0.12, 0.5), 0.055, 'wood', p, sides=5)
    end()


def tendedero():
    p = 'Tendedero'
    rnd = random.Random(4)
    begin(p)
    for s in (-1, 1):
        box('tp%d' % s, (s * 2.0 - 0.08, -0.08, 0.0), (s * 2.0 + 0.08, 0.08, 2.35), 'beam', p)
        box('tc%d' % s, (s * 2.0 - 0.06, -0.45, 2.2), (s * 2.0 + 0.06, 0.45, 2.3), 'wood', p)
    for y in (-0.38, 0.38):
        cyl('tl%.1f' % y, (-2.0, y, 2.27), (2.0, y, 2.27), 0.02, 'rope', p, sides=4)
    x = -1.75
    for k, (w, h, m) in enumerate(((0.85, 1.35, 'linen'), (0.6, 0.8, 'red'), (0.95, 1.5, 'linen'), (0.5, 0.95, 'wool'))):
        y = -0.38
        pts = [(x, 2.28), (x + w, 2.28), (x + w - 0.03, 2.28 - h), (x + w * 0.5, 2.28 - h - 0.06), (x + 0.04, 2.28 - h + 0.05)]
        prism('tcl%d' % k, pts, 'y', y - 0.03, y + 0.03, m, p)
        x += w + rnd.uniform(0.08, 0.16)
    prism('tcl9', [(-1.2, 2.28), (0.0, 2.28), (-0.05, 1.05), (-1.15, 1.0)], 'y', 0.35, 0.41, 'canvas', p)
    cyl('tbk', (1.4, -0.75, 0.0), (1.4, -0.75, 0.38), 0.28, 'boards_z', p, sides=9, r1=0.33)
    rock('tbkc', (1.4, -0.75, 0.4), (0.24, 0.22, 0.16), 'linen', p, seed=6)
    end()


def lenera():
    p = 'Lenera'
    rnd = random.Random(9)
    begin(p)
    for row in range(4):
        for k in range(6 - (row % 2)):
            y = 0.35
            x = -1.35 + k * 0.46 + (row % 2) * 0.23
            r = rnd.uniform(0.18, 0.225)
            cyl('ll%d_%d' % (row, k), (x, -0.5, 0.2 + row * 0.36), (x, 0.9, 0.2 + row * 0.36), r, 'bark', p, sides=7)
            cyl('lc%d_%d' % (row, k), (x, -0.52, 0.2 + row * 0.36), (x, -0.5, 0.2 + row * 0.36), r * 0.82, 'cut', p, sides=7)
    for x in (-1.7, 1.45):
        box('lp%.1f' % x, (x - 0.07, -0.55, 0.0), (x + 0.07, -0.42, 2.15), 'beam', p)
        box('lq%.1f' % x, (x - 0.07, 0.8, 0.0), (x + 0.07, 0.93, 1.75), 'beam', p)
    tilt('lroof', (-0.12, 0.18, 2.08), (1.95, 0.95, 0.05), 'boards_x', p, (-0.27, 0, 0))
    cyl('lblk', (2.5, -0.7, 0.0), (2.5, -0.7, 0.55), 0.34, 'bark', p, sides=9)
    cyl('lblkc', (2.5, -0.7, 0.55), (2.5, -0.7, 0.57), 0.3, 'cut', p, sides=9)
    cyl('lax', (2.48, -0.7, 0.62), (2.05, -0.85, 1.25), 0.035, 'wood_light', p, sides=5)
    tilt('laxh', (2.5, -0.7, 0.68), (0.16, 0.04, 0.1), 'iron', p, (0, 0.6, 0.3))
    for k in range(4):
        tilt('lsp%d' % k, (2.9 + 0.25 * (k % 2), -1.1 + k * 0.28, 0.08), (0.24, 0.07, 0.07), 'cut', p, (0, 0, k * 1.1))
    end()


def puesto():
    p = 'Puesto'
    begin(p)
    for x in (-1.6, 1.6):
        box('pp%.1f' % x, (x - 0.08, -0.95, 0.0), (x + 0.08, -0.79, 2.45), 'beam', p)
        box('pq%.1f' % x, (x - 0.08, 0.85, 0.0), (x + 0.08, 1.01, 3.0), 'beam', p)
    box('ptab', (-1.75, -1.0, 0.95), (1.75, 0.25, 1.05), 'boards_x', p)
    box('pfr', (-1.6, -0.92, 0.35), (1.6, -0.84, 0.95), 'boards_z', p)
    a = math.atan2(0.55, 1.85)
    tilt('paw', (-0.2, 0.02, 2.77), (1.75, 1.12, 0.035), 'awning', p, (a, 0, 0))
    prism('ptorn', [(1.3, 2.36), (1.9, 2.5), (1.72, 1.75), (1.45, 1.55)], 'y', -1.06, -1.02, 'awning', p)
    for k, x in enumerate((-1.6, -0.85, -0.1, 0.65)):
        prism('pfl%d' % k, [(x - 0.3, 2.42), (x + 0.4, 2.42), (x + 0.05, 2.12)], 'y', -1.1, -1.05, 'awning', p)
    # almost nothing left to sell
    for k, (x, y) in enumerate(((-1.25, -0.4), (-0.55, -0.45))):
        box('pcr%d' % k, (x - 0.3, y - 0.25, 1.05), (x + 0.3, y + 0.25, 1.24), 'wood_light', p)
    for k in range(4):
        rock('pr%d' % k, (-1.4 + 0.2 * k, -0.4, 1.28), (0.1, 0.1, 0.1), 'green' if k % 2 else 'clay', p, seed=40 + k)
    cyl('pjar', (0.6, -0.3, 1.05), (0.6, -0.3, 1.45), 0.15, 'clay', p, sides=8, r1=0.1)
    cyl('pbar', (2.25, -0.35, 0.0), (2.25, -0.35, 0.95), 0.33, 'boards_z', p, sides=10)
    cyl('pbarh', (2.25, -0.35, 0.68), (2.25, -0.35, 0.74), 0.345, 'iron', p, sides=10)
    sack('psk', -2.2, -0.2, 0.34, p, 44)
    end()


def carpa():
    p = 'Carpa'
    begin(p)
    # a lean-to of canvas open to the south-west, with the bedding of those who wait
    a = math.atan2(1.9, 2.1)
    tilt('cv', (0, 0.35, 1.1), (1.75, 1.42, 0.035), 'canvas', p, (-a, 0, 0))
    prism('cvs', [(-0.72, 2.1), (1.38, 0.02), (0.2, 0.02)], 'x', 1.72, 1.77, 'canvas', p)
    tilt('cvp', (-0.6, 0.55, 0.98), (0.42, 0.36, 0.035), 'linen', p, (-a, 0, 0.1))
    for x in (-1.7, 1.7):
        cyl('cpo%.1f' % x, (x, -0.72, 0.0), (x, -0.68, 2.2), 0.065, 'beam', p, sides=5)
        cyl('cro%.1f' % x, (x, -0.7, 2.12), (x * 1.18, -1.75, 0.03), 0.02, 'rope', p, sides=4)
    cyl('cri', (-1.85, -0.7, 2.14), (1.85, -0.7, 2.14), 0.055, 'beam', p, sides=5)
    box('cbed', (-1.35, -0.55, 0.0), (0.35, 0.35, 0.16), 'straw', p)
    box('cbl', (-0.95, -0.58, 0.16), (0.38, 0.36, 0.26), 'red', p)
    sack('cpk', 1.05, -0.05, 0.36, p, 52)
    cyl('cpot', (0.95, -0.85, 0.0), (0.95, -0.85, 0.34), 0.18, 'iron', p, sides=8, r1=0.22)
    end()


def brasero():
    p = 'Brasero'
    begin(p)
    for k in range(3):
        a = k * 2.094 + 0.5
        cyl('bl%d' % k, (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.0), (math.cos(a) * 0.24, math.sin(a) * 0.24, 0.85), 0.04, 'iron', p, sides=4)
    cyl('bb', (0, 0, 0.62), (0, 0, 1.05), 0.26, 'iron', p, sides=10, r1=0.44)
    cyl('be', (0, 0, 1.0), (0, 0, 1.1), 0.38, 'ember', p + '_glow', sides=10)
    cyl('bf1', (0.05, 0, 1.08), (0.02, 0.02, 1.75), 0.2, 'flame', p + '_glow', sides=6, r1=0.02)
    cyl('bf2', (-0.14, -0.08, 1.08), (-0.2, -0.1, 1.45), 0.12, 'ember', p + '_glow', sides=5, r1=0.02)
    for k in range(3):
        cyl('blg%d' % k, (-0.35 + 0.1 * k, -0.3 + k * 0.25, 1.05), (0.4, 0.1 - 0.15 * k, 1.12), 0.05, 'bark', p, sides=5)
    end()


def entrada():
    """The timber gateway where the south road enters Cenizal: 7 m of clear passage, stakes on both sides."""
    p = 'EntradaCenizal'
    rnd = random.Random(21)
    begin(p)
    for s in (-1, 1):
        x = s * 3.75
        box('gp%d' % s, (x - 0.21, -0.21, 0.0), (x + 0.21, 0.21, 4.6), 'beam', p)
        for k in range(6):
            a = k * 1.05
            rock('gs%d_%d' % (s, k), (x + math.cos(a) * 0.42, math.sin(a) * 0.42, 0.16), (0.3, 0.26, 0.34), 'stone_dark', p, seed=60 + k)
        cyl('gb%d' % s, (x - s * 0.1, 0, 3.4), (x - s * 1.25, 0, 4.3), 0.1, 'beam', p, sides=5)
        # palisade of sharpened stakes, lower as it goes away from the road
        for k in range(12):
            sx = x + s * (0.5 + k * 0.31)
            h = 2.5 - 0.05 * k + rnd.uniform(-0.2, 0.2)
            cyl('st%d_%d' % (s, k), (sx, rnd.uniform(-0.04, 0.04), 0.0), (sx + rnd.uniform(-0.05, 0.05), 0, h), 0.155, 'stake', p, sides=6)
            cyl('sp%d_%d' % (s, k), (sx, 0, h), (sx, 0, h + 0.34), 0.155, 'cut', p, sides=6, r1=0.01)
        for z in (0.8, 1.75):
            cyl('sr%d%.1f' % (s, z), (x, 0.2, z), (x + s * 4.1, 0.2, z - 0.05), 0.065, 'wood', p, sides=5)
    box('gt', (-4.45, -0.18, 4.35), (4.45, 0.18, 4.68), 'beam', p)
    # the board of the quarter, hung from two chains: three roofs under a wall
    for x in (-0.95, 0.95):
        cyl('gc%.1f' % x, (x, 0, 4.36), (x, 0, 3.98), 0.03, 'iron', p, sides=4)
    box('gbd', (-1.3, -0.07, 3.0), (1.3, 0.07, 4.0), 'boards_z', p)
    for k in range(3):
        c = -0.78 + 0.78 * k
        prism('gbr%d' % k, [(c - 0.3, 3.38), (c + 0.3, 3.38), (c, 3.7)], 'y', -0.1, -0.06, 'red', p)
        box('gbh%d' % k, (c - 0.2, -0.1, 3.14), (c + 0.2, -0.06, 3.38), 'linen', p)
    box('gbw', (-1.15, -0.1, 3.8), (1.15, -0.06, 3.88), 'stone_dark', p)
    for s in (-1, 1):
        cyl('gla%d' % s, (s * 3.75, 0, 3.0), (s * 3.75, -0.65, 3.0), 0.05, 'iron', p, sides=5)
        lantern(p, s * 3.75, -0.62, 2.92)
    end()


def bultos():
    p = 'Bultos'
    begin(p)
    box('bch', (-1.2, -0.3, 0.0), (-0.2, 0.35, 0.55), 'wood', p)
    box('bchl', (-1.24, -0.34, 0.55), (-0.16, 0.39, 0.7), 'wood_light', p)
    for x in (-1.0, -0.42):
        box('bchb%.1f' % x, (x - 0.04, -0.36, 0.0), (x + 0.04, 0.4, 0.72), 'iron', p)
    sack('bs1', 0.35, 0.1, 0.42, p, 81)
    sack('bs2', 0.95, -0.25, 0.34, p, 82, mat='linen')
    sack('bs3', -0.65, 0.05, 0.3, p, 83, 0.7, mat='red')
    cyl('brl', (0.1, 0.62, 0.2), (1.35, 0.62, 0.2), 0.2, 'wool', p, sides=8)
    # a chair on its side and a bird cage: what they could carry
    box('bc1', (1.45, -0.1, 0.4), (1.52, 0.4, 0.9), 'wood_light', p)
    box('bc2', (1.45, -0.1, 0.36), (1.95, 0.4, 0.43), 'wood_light', p)
    for k, (x, y) in enumerate(((1.5, -0.05), (1.9, -0.05), (1.5, 0.35), (1.9, 0.35))):
        box('bcl%d' % k, (x - 0.03, y - 0.03, 0.0), (x + 0.03, y + 0.03, 0.4), 'wood', p)
    end()


def avisos():
    p = 'Avisos'
    begin(p)
    for x in (-0.95, 0.95):
        box('ap%.1f' % x, (x - 0.08, -0.08, 0.0), (x + 0.08, 0.08, 2.75), 'beam', p)
    box('ab', (-1.1, -0.1, 1.1), (1.1, -0.02, 2.35), 'boards_z', p)
    for s in (-1, 1):
        tilt('ar%d' % s, (0, s * 0.2, 2.72), (1.35, 0.28, 0.035), 'shingle', p, (-s * 0.6, 0, 0))
    for k, (x, z, w, h) in enumerate(((-0.85, 1.35, 0.42, 0.6), (-0.3, 1.55, 0.36, 0.5), (0.72, 1.7, 0.28, 0.4))):
        box('apap%d' % k, (x, -0.13, z), (x + w, -0.1, z + h), 'paper', p)
    # the order that shut the gate, with the red cross of the plague
    box('aor', (0.12, -0.13, 1.25), (0.62, -0.1, 2.05), 'paper', p)
    box('ax1', (0.33, -0.15, 1.45), (0.41, -0.13, 1.95), 'red', p)
    box('ax2', (0.2, -0.15, 1.7), (0.54, -0.13, 1.78), 'red', p)
    end()


def abrevadero():
    p = 'Abrevadero'
    begin(p)
    for y in (-0.38, 0.38):
        box('ta%.1f' % y, (-1.3, y - 0.07, 0.18), (1.3, y + 0.07, 0.72), 'boards_z', p)
    for x in (-1.3, 1.3):
        box('tb%.1f' % x, (x - 0.07, -0.42, 0.1), (x + 0.07, 0.42, 0.78), 'wood', p)
    for x in (-0.9, 0.9):
        box('tc%.1f' % x, (x - 0.12, -0.5, 0.0), (x + 0.12, 0.5, 0.18), 'beam', p)
    box('tw', (-1.23, -0.31, 0.2), (1.23, 0.31, 0.6), 'water', p)
    for k in range(5):
        rock('th%d' % k, (1.95 + 0.25 * (k % 2), -0.35 + k * 0.2, 0.18 + 0.12 * (k % 2)), (0.42, 0.32, 0.3), 'straw', p, seed=90 + k)
    end()


def cenizal_all():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    c_mats()
    pozo(); pozo_seco(); carro(); carro_vacio(); farol(); valla(); valla_rota(); tendedero(); lenera(); puesto()
    carpa(); brasero(); entrada(); bultos(); avisos(); abrevadero()
    bpy.context.view_layer.update()
    return len(PIECES)


def cenizal_parts():
    out = {}
    for n, (ox, oy) in SPOTC.items():
        out[n] = {'pivot': (ox, oy, 0)}
        out[n + '_glow'] = {'pivot': (ox, oy, 0)}
    return out


def cenizal_info():
    """Hitboxes: circles [x, z, r] (they turn with the prop at any angle) fitted to the foot of each one."""
    def L(half, height, obs, light=None):
        d = {'half': half, 'height': height, 'obstacles': obs, 'boxes': []}
        if light:
            d['lights'] = light
        return d
    warm = [1.0, 0.62, 0.3]
    fence = [[-2.0 + 0.8 * k, 0.0, 0.24] for k in range(6)]
    return {
        'Pozo': L([1.35, 1.35], 3.8, [[0, 0, 1.32], [-2.65, -0.6, 0.5], [-1.95, -0.6, 0.5]]),
        'PozoSeco': L([1.35, 1.35], 2.2, [[0, 0, 1.32]]),
        'Carro': L([1.6, 0.95], 1.7, [[-0.85, 0, 0.88], [0, 0, 0.98], [0.75, 0, 0.88], [1.7, 0, 0.5], [2.6, 0, 0.42]]),
        'CarroVacio': L([1.6, 1.0], 1.5, [[-0.85, -0.2, 1.0], [0, 0, 1.05], [0.75, 0, 0.88], [1.7, 0, 0.5], [2.6, 0, 0.42]]),
        'Farol': L([0.3, 0.3], 3.1, [[0, 0, 0.3]], [{'pos': [0.68, 2.3, 0.0], 'radius': 5.5, 'color': warm, 'intensity': 1.0, 'flicker': 0.25}]),
        'Valla': L([2.1, 0.2], 1.4, fence),
        'VallaRota': L([2.1, 0.25], 1.3, [[-2.0, 0, 0.24], [-1.2, 0, 0.24], [-0.4, 0, 0.24], [0.75, 0, 0.24], [1.9, 0, 0.24]]),
        'Tendedero': L([2.1, 0.45], 2.3, [[-2.0, 0, 0.22], [2.0, 0, 0.22], [1.4, -0.75, 0.34]]),
        'Lenera': L([1.8, 0.8], 2.2, [[-1.1, 0.2, 0.78], [-0.1, 0.2, 0.82], [0.9, 0.2, 0.78], [2.5, -0.7, 0.38]]),
        'Puesto': L([1.8, 1.0], 2.6, [[-1.35, -0.35, 0.68], [-0.45, -0.35, 0.68], [0.45, -0.35, 0.68], [1.35, -0.35, 0.68], [2.25, -0.35, 0.36], [-2.2, -0.2, 0.34], [-1.6, 0.93, 0.16], [1.6, 0.93, 0.16]]),
        'Carpa': L([1.8, 1.2], 2.1, [[-1.1, 0.4, 0.85], [-0.2, 0.4, 0.95], [0.7, 0.4, 0.95], [1.4, 0.6, 0.7]]),
        'Brasero': L([0.45, 0.45], 1.2, [[0, 0, 0.46]], [{'pos': [0, 1.5, 0], 'radius': 5.0, 'color': [1.0, 0.6, 0.3], 'intensity': 0.95, 'flicker': 0.35}]),
        'EntradaCenizal': L([4.4, 0.3], 0.0, [[-3.75, 0, 0.5], [3.75, 0, 0.5]] + [[s * (4.5 + 0.55 * k), 0, 0.3] for s in (-1, 1) for k in range(7)],
                            [{'pos': [s * 3.75, 2.65, -0.62], 'radius': 5.0, 'color': warm, 'intensity': 0.95, 'flicker': 0.25} for s in (-1, 1)]),
        'Bultos': L([1.5, 0.6], 1.2, [[-0.7, 0.05, 0.55], [0.35, 0.2, 0.5], [0.95, 0.1, 0.5], [1.7, 0.15, 0.34]]),
        'Avisos': L([1.1, 0.2], 2.7, [[-0.75, 0, 0.3], [0, 0, 0.3], [0.75, 0, 0.3]]),
        'Abrevadero': L([1.4, 0.5], 0.9, [[-0.9, 0, 0.52], [0, 0, 0.52], [0.9, 0, 0.52], [2.05, 0, 0.55]]),
    }
