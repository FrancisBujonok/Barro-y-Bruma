# Barro y Bruma - the wall of the city, seen from Cenizal (chapter 1 only shows its outside).
# Built with edificio_kit.py (exec it first in the same namespace). Everything here is in game metres (scale 1.0;
# the hero is 2.7 m tall). Each piece is a prop with its front on y = 0, looking south (-y) and running along x:
#   MurallaTramoA/B/C  8 m of curtain wall (A plain, B with the banner of the city, C damaged and patched)
#   MurallaTorre       round tower (also used at the corner)
#   MurallaPuerta      the great gate, shut: two towers, portcullis down over the leaves
#   MurallaFin         the broken end of the wall, against the cliffs
# Build: exec the kit and this, muralla_all(), unwrap(PIECES, 0.002), bake([PIECES], 2048, atlas.png) (12 min) and
# export(building.json, muralla_meta(), muralla_parts()); then the menu BrumaPx > Buildings in Unity.
# Unity (CityWall.cs) lays them along the wall cells of the map (letter 'u').
import math, random

WALL_H, WALL_T = 5.6, 2.6
SPOT = {'MurallaTramoA': (0, 0), 'MurallaTramoB': (0, 14), 'MurallaTramoC': (0, 28), 'MurallaTorre': (14, 0),
        'MurallaPuerta': (30, 0), 'MurallaFin': (14, 20)}
TOWERS = {'MurallaTorre': [(0.0, 1.3, 2.7)], 'MurallaPuerta': [(-4.7, 1.2, 2.3), (4.7, 1.2, 2.3)]}
_cur = [None, 0]


def m_mats():
    grey = ['2f3436', '3f3e3b', '6e6c66', '7d8584', '9a968c']
    pmat('ashlar', 'bricks', grey, size=(1.05, 0.5), axes='xz', mortar=0.035, offset=0.5, grime=0.3, scale=0.8,
         moss={'cols': ['3d332b', '4e4b34', '4e4b34'], 'cut': 0.74})
    pmat('ashlar_y', 'bricks', grey, size=(1.05, 0.5), axes='yz', mortar=0.035, offset=0.5, grime=0.3, scale=0.8)
    pmat('plinth', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=0.62, mortar=0.04, grime=0.5,
         moss={'cols': ['3d332b', '4e4b34', '6f6a45'], 'cut': 0.62})
    pmat('cap', 'noise', ['3f3e3b', '6e6c66', '6e6c66', '9a968c'], scale=1.6)
    pmat('walk', 'stone', ['2a2420', '3f3e3b', '6e6c66'], scale=0.9, mortar=0.05)
    pmat('soot', 'flat', ['141210', '141210', '2a2420'])
    pmat('iron', 'flat', ['141210', '2f3436', '2f3436'])
    pmat('oak', 'planks', ['141210', '2a2420', '3d332b', '594a3c'], size=(2.6, 0.32), axes='zx', mortar=0.04, grime=0.25)
    pmat('plank', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(2.2, 0.22), axes='xz', mortar=0.03)
    pmat('beam', 'logs', ['141210', '2a2420', '3d332b'], scale=1.5)
    pmat('cloth', 'noise', ['3e1a18', '6b2a24', '6b2a24', '8f4a36'], scale=1.4, coords='object')
    pmat('gold', 'flat', ['7a6650', '9c8a70', 'b08a6a'])
    pmat('rubble', 'noise', ['3f3e3b', '6e6c66', '9a968c'], scale=2.4)
    pmat('ember', 'noise', ['b24a36', 'd2ac88', 'b24a36'], scale=8.0, glow=True)
    pmat('flame', 'flat', ['d2ac88', 'e6e2d4', 'd2ac88'], glow=True)
    for name, ts in TOWERS.items():
        ox, oy = SPOT[name]
        for k, (x, y, r) in enumerate(ts):
            pmat('round_%s_%d' % (name, k), 'bricks', grey, size=(1.0, 0.5), axes='cyl', center=(ox + x, oy + y), radius=r,
                 mortar=0.035, offset=0.5, grime=0.3, scale=0.8, moss={'cols': ['3d332b', '4e4b34', '4e4b34'], 'cut': 0.74})


def begin(name):
    _cur[0], _cur[1] = name, len(PIECES)


def end():
    ox, oy = SPOT[_cur[0]]
    for ob in PIECES[_cur[1]:]:
        ob.location.x += ox
        ob.location.y += oy


def merlons(name, x0, x1, y, z, part, period=2.0, w=1.1, h=1.15, d=0.55, skip=()):
    n = int(round((x1 - x0) / period))
    p = (x1 - x0) / n
    for k in range(n):
        if k in skip:
            continue
        c = x0 + p * (k + 0.5)
        box('%s_m%d' % (name, k), (c - w / 2, y, z), (c + w / 2, y + d, z + h), 'ashlar', part)
        box('%s_mc%d' % (name, k), (c - w / 2 - 0.06, y - 0.06, z + h), (c + w / 2 + 0.06, y + d + 0.06, z + h + 0.14), 'cap', part)


def buttress(x, part, h=4.2, w=0.95, d=0.6):
    pts = [(-d, 0.0), (0.05, 0.0), (0.05, h + 0.75), (0.0, h + 0.75), (-d, h)]
    prism('but%.1f' % x, pts, 'x', x - w / 2, x + w / 2, 'ashlar_y', part)
    prism('butp%.1f' % x, [(-d - 0.16, 0.0), (0.0, 0.0), (0.0, 0.95), (-d, 0.95), (-d - 0.16, 0.7)], 'x', x - w / 2 - 0.12, x + w / 2 + 0.12, 'plinth', part)


def curtain(part, x0=-4.0, x1=4.0, skip=(), slit=True):
    H, T = WALL_H, WALL_T
    box('body', (x0, 0.0, 0.0), (x1, T, H), 'ashlar', part)
    prism('foot', [(-0.3, 0.0), (0.05, 0.0), (0.05, 1.1), (0.0, 1.1), (-0.3, 0.65)], 'x', x0, x1, 'plinth', part)
    # corbels and the parapet that stands out over them
    n = int((x1 - x0) / 1.0)
    for k in range(n):
        c = x0 + (k + 0.5) * (x1 - x0) / n
        prism('corb%d' % k, [(-0.3, H), (0.0, H), (0.0, H - 0.55), (-0.3, H - 0.18)], 'x', c - 0.17, c + 0.17, 'cap', part)
    box('parapet', (x0, -0.3, H), (x1, 0.25, H + 0.6), 'ashlar', part)
    box('walk', (x0, 0.25, H), (x1, T, H + 0.05), 'walk', part)
    box('back', (x0, T - 0.3, H), (x1, T, H + 0.6), 'ashlar', part)
    merlons('mer', x0, x1, -0.3, H + 0.6, part, skip=skip)
    if slit:
        for x in (x0 + 2.6, x1 - 1.6):
            box('slit%.1f' % x, (x - 0.07, -0.02, 2.7), (x + 0.07, 0.03, 3.9), 'soot', part)
            box('slith%.1f' % x, (x - 0.24, -0.02, 3.2), (x + 0.24, 0.03, 3.34), 'soot', part)


def emblem(x, y, z, s, part):
    """The sign of the city: a gate under a star of ash (three plain shapes that read at 20 px per metre)."""
    box('em_a%.1f' % x, (x - 0.34 * s, y - 0.02, z), (x - 0.18 * s, y, z + 0.62 * s), 'gold', part)
    box('em_b%.1f' % x, (x + 0.18 * s, y - 0.02, z), (x + 0.34 * s, y, z + 0.62 * s), 'gold', part)
    box('em_c%.1f' % x, (x - 0.34 * s, y - 0.02, z + 0.62 * s), (x + 0.34 * s, y, z + 0.78 * s), 'gold', part)
    ob = box('em_d%.1f' % x, (-0.12 * s, -0.01, -0.12 * s), (0.12 * s, 0.01, 0.12 * s), 'gold', part, rot=(0, math.radians(45), 0))
    ob.location = (x, y - 0.01, z + 1.08 * s)


def banner(x, z1, w, h, part, y=-0.36):
    cyl('ban_pole%.1f' % x, (x - w / 2 - 0.15, y, z1), (x + w / 2 + 0.15, y, z1), 0.05, 'iron', part, sides=6)
    pts = [(x - w / 2, z1), (x + w / 2, z1), (x + w / 2, z1 - h), (x + w * 0.18, z1 - h + 0.35), (x, z1 - h - 0.05), (x - w * 0.2, z1 - h + 0.3), (x - w / 2, z1 - h + 0.1)]
    prism('ban%.1f' % x, pts, 'y', y - 0.03, y + 0.01, 'cloth', part)
    emblem(x, y - 0.03, z1 - 1.55, 1.0, part)


def tramo_a():
    begin('MurallaTramoA')
    curtain('MurallaTramoA')
    buttress(-4.0 + 0.48, 'MurallaTramoA')
    end()


def tramo_b():
    p = 'MurallaTramoB'
    begin(p)
    curtain(p, slit=False)
    buttress(-4.0 + 0.48, p)
    banner(0.6, 5.2, 1.5, 3.1, p)
    box('drain', (2.9, -0.28, 4.2), (3.15, 0.0, 4.4), 'cap', p)
    box('drain_s', (2.95, -0.015, 1.1), (3.1, 0.01, 4.2), 'plinth', p)
    end()


def tramo_c():
    p = 'MurallaTramoC'
    rnd = random.Random(12)
    begin(p)
    curtain(p, skip=(1, 2), slit=False)
    buttress(-4.0 + 0.48, p)
    # the gap in the battlements is closed with planks, and a prop of timber holds a bulge of the wall
    box('hoard', (-2.1, -0.36, WALL_H + 0.5), (2.2, -0.28, WALL_H + 1.5), 'plank', p)
    for x in (-1.9, 0.1, 2.0):
        box('hoardp%.1f' % x, (x - 0.09, -0.44, WALL_H + 0.1), (x + 0.09, -0.34, WALL_H + 1.75), 'beam', p)
    box('patch', (0.5, -0.06, 1.7), (2.6, 0.02, 3.2), 'plank', p)
    for x, z in ((0.45, 1.6), (0.45, 3.15)):
        box('patchb%.1f' % z, (x, -0.12, z), (x + 2.3, -0.02, z + 0.16), 'beam', p)
    cyl('shore_a', (1.0, -1.5, 0.05), (1.0, -0.1, 2.5), 0.12, 'beam', p, sides=6)
    cyl('shore_b', (2.2, -1.5, 0.05), (2.2, -0.1, 2.5), 0.12, 'beam', p, sides=6)
    box('shore_c', (0.7, -1.62, 0.0), (2.5, -1.38, 0.14), 'beam', p)
    for k in range(9):
        x = rnd.uniform(-2.6, 0.2)
        rock('rub%d' % k, (x, rnd.uniform(-1.0, -0.35), 0.1), (rnd.uniform(0.16, 0.42), rnd.uniform(0.15, 0.35), rnd.uniform(0.15, 0.32)), 'rubble', p, seed=90 + k, squash=0.9)
    end()


def round_tower(part, k, x, y, r, h, name, slits=True):
    mat = 'round_%s_%d' % (name, k)
    cyl('tw%d' % k, (x, y, 0), (x, y, h), r, mat, part, sides=20)
    cyl('twf%d' % k, (x, y, 0), (x, y, 1.1), r + 0.42, 'plinth', part, sides=20, r1=r + 0.02)
    cyl('twc%d' % k, (x, y, h - 0.55), (x, y, h), r + 0.02, 'cap', part, sides=20, r1=r + 0.34)
    cyl('twp%d' % k, (x, y, h), (x, y, h + 0.6), r + 0.34, mat, part, sides=20)
    cyl('tww%d' % k, (x, y, h + 0.6), (x, y, h + 0.62), r - 0.1, 'walk', part, sides=20)
    n = 9
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        c = (x + math.sin(a) * (r + 0.1), y - math.cos(a) * (r + 0.1))
        ob = box('twm%d_%d' % (k, i), (-0.5, -0.24, 0), (0.5, 0.24, 1.1), 'ashlar', part, rot=(0, 0, a))
        ob.location = (c[0], c[1], h + 0.6 + 0.55)
        ob = box('twmc%d_%d' % (k, i), (-0.56, -0.3, 0), (0.56, 0.3, 0.14), 'cap', part, rot=(0, 0, a))
        ob.location = (c[0], c[1], h + 0.6 + 1.17)
    if slits:
        for a, z in ((-0.55, 3.0), (0.7, 4.6), (0.15, 6.2)):
            if z > h - 1.6:
                continue
            for w, dz0, dz1 in ((0.07, 0.0, 1.2), (0.22, 0.5, 0.64)):
                ob = box('tws%d_%.1f_%.2f' % (k, z, w), (-w, -0.05, 0), (w, 0.05, dz1 - dz0), 'soot', part, rot=(0, 0, a))
                ob.location = (x + math.sin(a) * r, y - math.cos(a) * r, z + (dz0 + dz1) / 2)


def torre():
    p = 'MurallaTorre'
    begin(p)
    x, y, r = TOWERS[p][0]
    round_tower(p, 0, x, y, r, 7.6, p)
    end()


def puerta():
    p = 'MurallaPuerta'
    begin(p)
    for k, (x, y, r) in enumerate(TOWERS[p]):
        round_tower(p, k, x, y, r, 7.8, p)
    # curtain out to both ends of the piece
    for s in (-1, 1):
        x0, x1 = (-8.0, -5.5) if s < 0 else (5.5, 8.0)
        box('gside%d' % s, (x0, 0.0, 0.0), (x1, WALL_T, WALL_H), 'ashlar', p)
        box('gsidep%d' % s, (x0, -0.3, WALL_H), (x1, 0.25, WALL_H + 0.6), 'ashlar', p)
        box('gsidew%d' % s, (x0, 0.25, WALL_H), (x1, WALL_T, WALL_H + 0.05), 'walk', p)
        merlons('gsm%d' % s, x0, x1, -0.3, WALL_H + 0.6, p, period=2.5)
        prism('gsf%d' % s, [(-0.3, 0.0), (0.05, 0.0), (0.05, 1.1), (0.0, 1.1), (-0.3, 0.65)], 'x', x0, x1, 'plinth', p)
    # the block between the towers, with its pointed arch
    aw, spring, top, H = 2.15, 2.9, 5.0, 7.2
    arc = []
    for i in range(0, 9):                                   # right side of the arch, from the spring up to the point
        t = i / 8.0
        arc.append((aw * math.cos(t * math.pi / 2) ** 0.9, spring + (top - spring) * math.sin(t * math.pi / 2)))
    pts = [(aw, 0.0), (3.0, 0.0), (3.0, H), (-3.0, H), (-3.0, 0.0), (-aw, 0.0)] + [(-x, z) for x, z in arc[:-1]] + [(0.0, top)] + [(x, z) for x, z in reversed(arc[:-1])]
    prism('gfront', pts, 'y', 0.0, 1.0, 'ashlar', p)
    # voussoirs around the arch, a little proud of the wall
    ring = [(-aw, 1.6), (-aw, 2.25)] + [(-x, z) for x, z in arc[:-1]] + [(0.0, top)] + [(x, z) for x, z in reversed(arc[:-1])] + [(aw, 2.25), (aw, 1.6)]
    for i in range(len(ring) - 1):
        (ax, az), (bx, bz) = ring[i], ring[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        nx, nz = -dz / L, dx / L                            # away from the opening
        q = [(ax, az), (bx, bz), (bx + nx * 0.42, bz + nz * 0.42), (ax + nx * 0.42, az + nz * 0.42)]
        prism('gv%d' % i, q, 'y', -0.1, 0.12, 'cap' if i % 2 else 'rubble', p)
    box('gback', (-3.0, 1.0, 0.0), (3.0, WALL_T, H), 'ashlar', p)
    # the leaves, shut, with their iron; and the portcullis let down in front of them
    box('leaf_l', (-aw, 0.8, 0.0), (-0.03, 0.95, top), 'oak', p)
    box('leaf_r', (0.03, 0.8, 0.0), (aw, 0.95, top), 'oak', p)
    for z in (0.7, 1.9, 3.1):
        box('band%.1f' % z, (-aw, 0.75, z), (aw, 0.82, z + 0.16), 'iron', p)
    n = 8
    for i in range(n):
        x = -aw + (i + 0.5) * 2 * aw / n
        zt = spring + (top - spring) * math.sqrt(max(0.0, 1 - (abs(x) / aw) ** 2))
        box('pc_v%d' % i, (x - 0.05, 0.38, 0.12), (x + 0.05, 0.48, zt), 'iron', p)
        cyl('pc_t%d' % i, (x, 0.43, 0.14), (x, 0.43, -0.1), 0.07, 'iron', p, sides=4, r1=0.01)
    for z in (0.55, 1.35, 2.15, 2.95, 3.75, 4.45):
        hw = aw if z <= spring else aw * math.sqrt(max(0.0, 1 - ((z - spring) / (top - spring)) ** 2))
        box('pc_h%.1f' % z, (-hw, 0.36, z), (hw, 0.5, z + 0.1), 'iron', p)
    # above the arch: the shield of the city between two slits, the row of machicolations and the battlements
    pts = [(-0.75, 6.75), (0.75, 6.75), (0.75, 5.85), (0.0, 5.2), (-0.75, 5.85)]
    prism('shield', pts, 'y', -0.16, 0.02, 'cloth', p)
    emblem(0.0, -0.16, 5.72, 0.8, p)
    for x in (-1.75, 1.75):
        box('gslit%.1f' % x, (x - 0.08, -0.02, 5.5), (x + 0.08, 0.03, 6.6), 'soot', p)
    for i in range(6):
        c = -2.5 + i
        prism('gcorb%d' % i, [(-0.45, H), (0.0, H), (0.0, H - 0.6), (-0.45, H - 0.2)], 'x', c - 0.18, c + 0.18, 'cap', p)
    box('gpar', (-3.0, -0.45, H), (3.0, 0.1, H + 0.55), 'ashlar', p)
    box('gwalk', (-3.0, 0.1, H), (3.0, WALL_T, H + 0.05), 'walk', p)
    merlons('gm', -3.0, 3.0, -0.45, H + 0.55, p, period=2.0)
    # banners on the towers and iron baskets with fire on both sides of the arch
    for x in (-4.7, 4.7):
        banner(x, 6.9, 1.35, 2.9, p, y=-1.16)
    for s in (-1, 1):
        x = s * 2.72
        cyl('cress_a%d' % s, (x, 0.0, 2.1), (x, -0.55, 2.35), 0.05, 'iron', p, sides=5)
        cyl('cress_b%d' % s, (x, -0.55, 2.3), (x, -0.55, 2.62), 0.1, 'iron', p, sides=7, r1=0.24)
        cyl('fire_a%d' % s, (x, -0.55, 2.56), (x, -0.55, 2.68), 0.2, 'ember', p + '_glow', sides=7)
        cyl('fire_b%d' % s, (x, -0.55, 2.66), (x, -0.55, 3.12), 0.15, 'flame', p + '_glow', sides=5, r1=0.02)
    # the worn step of the threshold
    box('gstep', (-aw, -0.5, 0.0), (aw, 0.4, 0.1), 'walk', p)
    end()


def fin():
    p = 'MurallaFin'
    rnd = random.Random(5)
    begin(p)
    # the wall steps down in ruins towards the rocks (on +x side it meets the next stretch)
    hs = [(4.0, 2.2, WALL_H), (2.2, 0.8, 4.6), (0.8, -0.6, 3.4), (-0.6, -2.0, 1.9), (-2.0, -3.2, 0.9)]
    for k, (a, b, h) in enumerate(hs):
        box('fb%d' % k, (b, 0.02 * k, 0.0), (a, WALL_T - 0.1 * k, h), 'ashlar', p)
        box('ft%d' % k, (b, 0.1, h), (a, WALL_T - 0.1 * k - 0.1, h + 0.06), 'walk', p)
    prism('foot', [(-0.3, 0.0), (0.05, 0.0), (0.05, 1.1), (0.0, 1.1), (-0.3, 0.65)], 'x', -0.6, 4.0, 'plinth', p)
    box('parapet', (2.4, -0.3, WALL_H), (4.0, 0.25, WALL_H + 0.6), 'ashlar', p)
    merlons('mer', 2.4, 4.0, -0.3, WALL_H + 0.6, p, period=1.6)
    for k in range(26):
        x = rnd.uniform(-4.0, 2.4)
        y = rnd.uniform(-1.0, 2.4)
        s = rnd.uniform(0.22, 0.6)
        rock('fr%d' % k, (x, y, s * 0.35 + (0.35 if rnd.random() < 0.3 else 0)), (s, s * rnd.uniform(0.7, 1.0), s * 0.8), 'rubble', p, seed=300 + k, squash=0.9)
    end()


def muralla_all():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    m_mats()
    tramo_a(); tramo_b(); tramo_c(); torre(); puerta(); fin()
    bpy.context.view_layer.update()
    return len(PIECES)


def muralla_parts():
    out = {}
    for n, (ox, oy) in SPOT.items():
        out[n] = {'pivot': (ox, oy, 0)}
        out[n + '_glow'] = {'pivot': (ox, oy, 0)}
    return out


def muralla_meta():
    """For export(): 'far' makes the wall loom in the fog past the visible island (PPToonTex _Far)."""
    return {'name': 'Muralla', 'kind': 'props', 'scale': 1.0, 'far': 1.0, 'warm': 0.22, 'cool': 0.4, 'props': muralla_info()}


def muralla_info():
    """Hitboxes and lights by prop (x, z on the ground, Unity axes). The wall itself is blocked by the map cells
    ('u'), so only what stands out of its face needs a box or a circle."""
    but = [-3.52, -0.36, 0.6, 0.42]
    fire = [{'pos': [s * 2.72, 2.8, -0.75], 'radius': 5.5, 'color': [1.0, 0.6, 0.3], 'intensity': 0.95, 'flicker': 0.35} for s in (-1, 1)]
    return {
        'MurallaTramoA': {'half': [4.0, 1.3], 'height': 7.4, 'obstacles': [], 'boxes': [but], 'wall': True},
        'MurallaTramoB': {'half': [4.0, 1.3], 'height': 7.4, 'obstacles': [], 'boxes': [but], 'wall': True},
        'MurallaTramoC': {'half': [4.0, 1.3], 'height': 7.4, 'obstacles': [], 'boxes': [but, [1.6, -0.8, 0.95, 0.85], [-1.2, -0.5, 1.5, 0.45]], 'wall': True},
        'MurallaTorre': {'half': [2.7, 2.7], 'height': 9.5, 'obstacles': [[0.0, 1.3, 3.0]], 'boxes': [], 'wall': True},
        'MurallaPuerta': {'half': [8.0, 1.3], 'height': 9.6, 'obstacles': [[-4.7, 1.2, 2.6], [4.7, 1.2, 2.6]], 'boxes': [], 'lights': fire, 'wall': True},
        'MurallaFin': {'half': [4.0, 1.3], 'height': 6.0, 'obstacles': [], 'boxes': [[-0.4, -0.4, 3.4, 0.5]], 'wall': True},
    }
