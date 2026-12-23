# Barro y Bruma - Granja saqueada (k11): a farmhouse the looters went through. Timber frame over plaster on a
# stone footing, a sagging thatch with a hole; the door hanging off one hinge. Inside: the table overturned, the
# shelf pulled down, the chest broken open, sacks slashed, straw everywhere, a cold hearth. East of it the
# pantry, a stone store with its door kicked in (the "Despensa de la granja", k49, is picked up in its open crate).
# West a broken pigsty, north a haystack and an overturned hay cart, south a field of dead wheat with a scarecrow
# (the Emboscador of the farm, k37, waits in it).
# Exec edificio_kit.py, then refugios_build.py (its helpers), then this file:
#   build_all('granja'); unwrap(PIECES); bake(...); export(json, meta(), PARTS)
import math, random
from mathutils import Vector


def granja_mats():
    pmat('crop', 'noise', ['7a6650', '9c8a70', 'b08a6a', '6f6a45'], scale=9.0)
    pmat('crop_dark', 'noise', ['3d332b', '594a3c', '4e4b34'], scale=9.0)
    pmat('crop_head', 'noise', ['9c8a70', 'b08a6a', 'd2ac88'], scale=12.0)
    pmat('feather', 'flat', ['9a968c', 'c4bfb2', 'e6e2d4'])
    pmat('hen', 'noise', ['594a3c', '7a6650', '9a968c'], scale=8.0)
    pmat('rag', 'noise', ['3e1a18', '594a3c', '6e6c66'], scale=5.0)
    pmat('sackcloth', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=6.0)


def cold_hearth_north(x0, x1):
    """The hearth on the north wall, cold: ash and a black pot knocked over."""
    y = S['Y'] - S['t'] / 2
    box('hearth_base', (x0, y - 0.6, FLOOR), (x1, y, 0.3), 'stone', 'interior')
    box('hearth_a', (x0, y - 0.42, 0.3), (x0 + 0.22, y, 1.3), 'stone', 'interior')
    box('hearth_b', (x1 - 0.22, y - 0.42, 0.3), (x1, y, 1.3), 'stone', 'interior')
    box('hearth_back', (x0 + 0.22, y - 0.1, 0.3), (x1 - 0.22, y, 1.3), 'soot', 'interior')
    box('hearth_mantel', (x0 - 0.06, y - 0.52, 1.3), (x1 + 0.06, y, 1.44), 'wood', 'interior')
    box('hearth_hood', (x0 + 0.1, y - 0.32, 1.44), (x1 - 0.1, y, S['H']), 'stone', 'interior')
    box('hearth_ash', (x0 + 0.26, y - 0.4, 0.3), (x1 - 0.26, y - 0.1, 0.33), 'ash', 'interior')
    xc = (x0 + x1) / 2
    cyl('hearth_pot', (xc + 0.5, y - 0.9, FLOOR + 0.13), (xc + 0.75, y - 1.05, FLOOR + 0.16), 0.13, 'iron', 'interior', sides=8)
    OBS.append((x0, y - 0.65, x1, y))


def open_chest(name, x0, y0, x1, y1, search):
    """A chest broken open: the lid torn back, a band hanging, rags spilling out."""
    box(name, (x0, y0, FLOOR), (x1, y1, 0.5), 'wood', 'interior')
    box(name + '_in', (x0 + 0.05, y0 + 0.05, 0.38), (x1 - 0.05, y1 - 0.05, 0.49), 'soot', 'interior')
    boxc(name + '_lid', ((x0 + x1) / 2, y1 + 0.12, 0.62), ((x1 - x0) / 2 + 0.02, 0.04, 0.24), 'wood_light', 'interior', rot=(-0.35, 0, 0))
    box(name + '_band', (x0 + 0.1, y0 - 0.03, FLOOR), (x0 + 0.16, y1 + 0.03, 0.52), 'iron', 'interior')
    boxc(name + '_rag', (x0 - 0.2, (y0 + y1) / 2, FLOOR + 0.02), (0.28, 0.2, 0.015), 'wool_r', 'interior', rot=(0, 0, 0.6))
    OBS.append((x0, y0, x1, y1))
    SEARCH.append(search + ((x0 + x1) / 2, y0 - 0.2))


def straw_mess(cx, cy, n, seed, part='interior', spread=0.9):
    rnd = random.Random(seed)
    z0 = FLOOR if part == 'interior' else 0.0
    for k in range(n):
        x, y = cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-spread * 0.7, spread * 0.7)
        boxc('straw_%d_%d' % (seed, k), (x, y, z0 + 0.012), (rnd.uniform(0.15, 0.35), rnd.uniform(0.08, 0.16), 0.012), 'straw', part, rot=(0, 0, rnd.uniform(0, 3)))


def fence_line(name, pts, h, broken=(), seed=0):
    """Posts and two rails between consecutive points; `broken` = indices of spans with a rail down."""
    rnd = random.Random(seed)
    for i, (x, y) in enumerate(pts):
        lean = rnd.uniform(-0.08, 0.08)
        cyl('%s_post_%d' % (name, i), (x, y, 0.0), (x + lean, y + lean * 0.5, h), 0.06, 'beam', 'ext', sides=5)
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        for j, z in enumerate((h * 0.45, h * 0.85)):
            if i in broken and j == 1:
                # the top rail is down: lying across the bottom one into the mud
                cyl('%s_rail_%d_%d' % (name, i, j), (x0, y0, z), (x1 + 0.2, y1 - 0.3, 0.05), 0.04, 'wood', 'ext', sides=4)
                continue
            cyl('%s_rail_%d_%d' % (name, i, j), (x0, y0, z), (x1, y1, z + rnd.uniform(-0.05, 0.05)), 0.04, 'wood', 'ext', sides=4)
        OBS.append((min(x0, x1) - 0.08, min(y0, y1) - 0.08, max(x0, x1) + 0.08, max(y0, y1) + 0.08))


def wheel_flat(name, c, r, part='ext', broken=0, rot=0.0):
    n = 12
    for k in range(n - broken):
        a0, a1 = 2 * math.pi * k / n + rot, 2 * math.pi * (k + 1) / n + rot
        cyl('%s_rim_%d' % (name, k), (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0), c[2]), (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1), c[2]), 0.045, 'wood', part, sides=5)
    for k in range(6 - (1 if broken else 0)):
        a = 2 * math.pi * k / 6 + rot
        cyl('%s_spoke_%d' % (name, k), c, (c[0] + r * 0.95 * math.cos(a), c[1] + r * 0.95 * math.sin(a), c[2]), 0.025, 'wood', part, sides=4)
    cyl('%s_hub' % name, (c[0], c[1], c[2] - 0.1), (c[0], c[1], c[2] + 0.1), 0.09, 'wood_light', part, sides=8)


def style_granja():
    S.update(name='GranjaSaqueada', X=3.4, Y=2.4, t=0.2, H=2.4, ridge=4.4, door=(-0.5, 0.5), door_h=2.0,
             wins={'S': [(-2.5, -1.8, 1.0, 1.5), (1.6, 2.3, 1.0, 1.5)], 'E': [(-0.4, 0.3, 1.0, 1.45)]},
             wall_x='plaster', wall_y='plaster', stone_to=0.8)
    granja_mats()
    X, Y, t, H = S['X'], S['Y'], S['t'], S['H']
    shell()
    timber_frame()
    floor('dirt')
    roof('thatch', rows=6, holes={(1, 2, 1), (1, 3, 1), (-1, 4, 2)}, sag=0.12, over_y=0.6, over_x=0.45)
    door_leaf(*S['door'], S['door_h'], hang=0.1)

    # ------------------------------------------------------------------ inside: turned over and emptied
    cold_hearth_north(-2.9, -1.8)
    table(-0.9, -0.2, 0.5, 0.5, 31, overturned=True)
    stool(-1.4, -0.9, 31)
    cyl('stool_down', (0.9, -1.1, FLOOR + 0.17), (1.2, -0.75, FLOOR + 0.2), 0.16, 'wood_light', 'interior', sides=8)
    bed(X - 2.1, Y - 1.05, X - 0.2, Y - 0.2, 'wool', frame=True)
    straw_mess(X - 1.4, Y - 1.4, 10, 3)
    shelf_north(-1.4, 0.4, 1.45, 32, search=('Estante', 'el estante', 'estante'), collapsed=True)
    open_chest('chest', -X + 0.25, -Y + 0.3, -X + 1.0, -Y + 0.8, ('Arcón saqueado', 'el arcón', 'cofre'))
    for k, (x, y) in enumerate(((X - 0.5, -Y + 0.5), (X - 0.95, -Y + 0.45))):
        rock('slashed_%d' % k, (x, y, FLOOR + 0.12), (0.25, 0.2, 0.16), 'sackcloth', 'interior', seed=90 + k, squash=1.0)
    straw_mess(X - 0.8, -Y + 0.9, 8, 4, spread=0.6)
    for k in range(6):
        a = k * 1.1
        cyl('shard_%d' % k, (0.9 + 0.5 * math.cos(a), 0.9 + 0.3 * math.sin(a), FLOOR + 0.02), (0.98 + 0.5 * math.cos(a), 0.95 + 0.3 * math.sin(a), FLOOR + 0.03), 0.04, 'clay', 'interior', sides=4)
    S['rest'] = (0.0, 0.0)
    S['smoke'] = []
    S['lights'] = []

    # ------------------------------------------------------------------ the pantry: a stone store, door kicked in
    # its open crate stands where the pantry loot (k49) lies: real (6.64, -2.93) from the house centre
    px0, px1, py0, py1, ph = 4.7, 8.1, -4.4, -1.4, 1.9
    tw = 0.3
    box('pan_N', (px0, py1 - tw, 0.0), (px1, py1, ph), 'stone', 'pantry')
    box('pan_E', (px1 - tw, py0, 0.0), (px1, py1, ph), 'stone', 'pantry')
    box('pan_S', (px0 + 1.0, py0, 0.0), (px1, py0 + tw, 0.5), 'stone', 'pantry')                  # broken low
    for k, (x, h) in enumerate(((px0 + 1.4, 0.7), (px0 + 2.2, 0.85), (px0 + 2.9, 0.62))):
        box('pan_S_jag_%d' % k, (x - 0.25, py0, 0.5), (x + 0.25, py0 + tw, h), 'stone', 'pantry')
    box('pan_W_a', (px0, py1 - 1.1, 0.0), (px0 + tw, py1, ph), 'stone', 'pantry')
    box('pan_W_b', (px0, py0, 0.0), (px0 + tw, py0 + 0.6, ph), 'stone', 'pantry')
    box('pan_lintel', (px0, py0 + 0.6, ph - 0.3), (px0 + tw, py1 - 1.1, ph), 'beam', 'pantry')
    # the lean-to roof fell in: its boards lie across the floor and the walls (none left standing over the
    # pantry, so the camera always sees the hero inside it), one rafter still bridging the side walls
    rnd = random.Random(23)
    for k in range(5):
        x = px0 + 0.5 + k * 0.6
        boxc('pan_roof_%d' % k, (x, (py0 + py1) / 2 + rnd.uniform(-0.6, 0.6), 0.12 + 0.25 * (k % 2)), (0.27, 1.2, 0.03), 'boards_f', 'pantry',
             rot=(rnd.uniform(-0.35, 0.35), rnd.uniform(-0.15, 0.15), rnd.uniform(-0.4, 0.4)))
    cyl('pan_rafter', (px0 + 0.2, py1 - 0.15, ph - 0.1), (px1 - 0.2, py1 - 0.15, ph - 0.05), 0.07, 'beam', 'pantry', sides=5)
    # the kicked-in door on the ground, the opened crate (the loot), barrels stove in, empty hooks
    boxc('pan_door', (px0 - 0.7, py0 + 1.0, 0.06), (0.4, 0.75, 0.04), 'boards_x', 'ext', rot=(0, 0, 0.4))
    lx, ly = 6.64, -2.93
    box('pan_crate', (lx - 0.35, ly - 0.25, 0.0), (lx + 0.35, ly + 0.25, 0.45), 'boards', 'pantry')
    boxc('pan_crate_lid', (lx + 0.55, ly - 0.15, 0.06), (0.36, 0.26, 0.03), 'boards', 'pantry', rot=(0, 0, 0.5))
    rock('pan_crate_sack', (lx, ly, 0.45), (0.22, 0.17, 0.12), 'sackcloth', 'pantry', seed=77, squash=1.0)
    OBS.append((lx - 0.4, ly - 0.3, lx + 0.4, ly + 0.3))
    for k, (x, y) in enumerate(((px1 - 0.55, py1 - 0.6), (px1 - 0.6, py1 - 1.25))):
        cyl('pan_barrel_%d' % k, (x, y, 0.0), (x, y, 0.75), 0.27, 'boards', 'pantry', sides=10)
        OBS.append((x - 0.3, y - 0.3, x + 0.3, y + 0.3))
    barrel('pan_barrel_c', px1 - 1.4, py1 - 0.55, part='pantry', search=('Barril', 'el barril', 'barril'))
    cyl('pan_staves', (px1 - 1.0, py0 + 0.9, 0.04), (px1 - 0.2, py0 + 0.6, 0.06), 0.04, 'boards', 'pantry', sides=4)
    for k in range(4):
        x = px0 + 0.8 + k * 0.6
        cyl('pan_hook_%d' % k, (x, py1 - 0.35, ph - 0.05), (x, py1 - 0.35, ph - 0.4), 0.015, 'iron', 'pantry', sides=3)
    straw_mess((px0 + px1) / 2, (py0 + py1) / 2, 8, 5, part='pantry', spread=1.2)
    OBS.extend([(px0, py1 - tw, px1, py1), (px1 - tw, py0, px1, py1), (px0 + 1.0, py0, px1, py0 + tw),
                (px0, py1 - 1.1, px0 + tw, py1), (px0, py0, px0 + tw, py0 + 0.6)])

    # ------------------------------------------------------------------ the pigsty, west
    sx, sy = -X - 3.6, -0.6
    pen = [(sx - 1.6, sy - 1.5), (sx + 1.6, sy - 1.5), (sx + 1.6, sy + 1.8), (sx - 1.6, sy + 1.8), (sx - 1.6, sy - 1.5)]
    fence_line('sty', pen[:3], 0.9, broken=(0,), seed=4)
    fence_line('sty_b', pen[2:], 0.9, broken=(1,), seed=5)
    box('trough', (sx - 0.9, sy + 1.2, 0.0), (sx + 0.6, sy + 1.55, 0.32), 'wood', 'ext')
    OBS.append((sx - 0.9, sy + 1.2, sx + 0.6, sy + 1.55))
    straw_mess(sx, sy, 12, 6, part='ext', spread=1.3)
    # a dead hen and feathers by the door, the way the looters left
    for k in range(10):
        a = k * 0.7
        boxc('feather_%d' % k, (0.9 + 0.8 * math.cos(a) * (0.4 + k * 0.07), -Y - 1.0 + 0.5 * math.sin(a), 0.01), (0.05, 0.02, 0.005), 'feather', 'ext', rot=(0, 0, a))
    rock('hen', (1.3, -Y - 1.2, 0.1), (0.18, 0.12, 0.1), 'hen', 'ext', seed=88, squash=1.0)

    # ------------------------------------------------------------------ north: haystack and the overturned hay cart
    cyl('haystack', (-1.2, Y + 2.0, 0.0), (-1.2, Y + 2.0, 1.9), 1.2, 'straw', 'ext', sides=12, r1=0.25)
    rock('haystack_top', (-1.2, Y + 2.0, 1.8), (0.4, 0.4, 0.3), 'straw', 'ext', seed=12, squash=1.0)
    cyl('haystack_pole', (-1.2, Y + 2.0, 1.5), (-1.15, Y + 2.0, 2.5), 0.04, 'beam', 'ext', sides=4)
    OBS.append((-2.4, Y + 1.1, 0.0, Y + 2.9))
    cx, cy = 2.4, Y + 2.2
    boxc('cart_bed', (cx, cy, 0.55), (1.2, 0.06, 0.6), 'boards_x', 'ext', rot=(0, 0, 0.2))
    boxc('cart_side', (cx + 0.1, cy - 0.5, 0.06), (1.2, 0.5, 0.04), 'boards_f', 'ext', rot=(0, 0, 0.2))
    wheel_flat('cart_wheel', (cx + 1.5, cy - 1.0, 0.06), 0.55, broken=2, rot=0.4)
    cyl('cart_shaft', (cx - 1.1, cy - 0.3, 0.1), (cx - 2.4, cy - 0.9, 0.05), 0.045, 'wood', 'ext', sides=5)
    straw_mess(cx, cy - 1.0, 10, 7, part='ext', spread=1.2)
    OBS.append((cx - 1.3, cy - 0.35, cx + 1.3, cy + 0.35))

    # ------------------------------------------------------------------ south: dead wheat and the scarecrow
    # 2026-12-23: each sheaf is two light meshes (stalks with their foot, and the bent heads) instead of about
    # ten pieces: from some 11,000 triangles and 13 minutes of baking down to a fraction, the same look
    rnd = random.Random(17)
    for row in range(6):
        y = -Y - 2.6 - row * 0.75
        for k in range(14):
            x = -4.4 + k * 0.42 + rnd.uniform(-0.08, 0.08)
            if rnd.random() < 0.12:
                continue                                   # trampled
            sheaf('wheat_%d_%d' % (row, k), x, y, rnd, 'crop_dark' if rnd.random() < 0.3 else 'crop')
    scx, scy = -1.6, -Y - 4.6
    cyl('scare_post', (scx, scy, 0.0), (scx, scy, 2.2), 0.05, 'beam', 'ext', sides=5)
    cyl('scare_arm', (scx - 0.75, scy, 1.6), (scx + 0.75, scy, 1.65), 0.04, 'beam', 'ext', sides=4)
    rock('scare_head', (scx, scy, 2.05), (0.17, 0.15, 0.2), 'sackcloth', 'ext', seed=55, squash=1.0)
    cyl('scare_hat', (scx, scy, 2.18), (scx + 0.02, scy, 2.38), 0.18, 'straw', 'ext', sides=7, r1=0.05)
    boxc('scare_coat', (scx, scy - 0.02, 1.25), (0.32, 0.06, 0.42), 'rag', 'ext')
    for k, s in enumerate((-1, 1)):
        boxc('scare_sleeve_%d' % k, (scx + s * 0.5, scy - 0.02, 1.5), (0.22, 0.05, 0.12), 'rag', 'ext', rot=(0, s * 0.3, 0))
    OBS.append((scx - 0.12, scy - 0.12, scx + 0.12, scy + 0.12))



def sheaf(name, x, y, rnd, mat):
    """A sheaf of dead wheat as two meshes: stalks (thin crossed blades fanning out of a low foot of dry leaves)
    and the bent heads."""
    V, F = [], []
    # foot: a low five-sided pyramid of dry leaves
    base = len(V)
    for i in range(5):
        a = 2 * math.pi * i / 5 + rnd.uniform(-0.2, 0.2)
        V.append((x + 0.15 * math.cos(a), y + 0.12 * math.sin(a), 0.0))
    V.append((x, y, 0.2))
    for i in range(5):
        F.append((base + i, base + (i + 1) % 5, base + 5))
    heads = []
    for j in range(5):
        h = rnd.uniform(0.55, 0.95)
        lx, ly = rnd.uniform(-0.14, 0.14), rnd.uniform(-0.1, 0.1)
        b = (x + lx * 0.4, y + ly * 0.4, 0.0)
        tp = (x + lx * 2.2, y + ly * 2.0, h)
        # a thin three-sided spike, wide at the foot and pointed at the top (seen from every side)
        i0 = len(V)
        for q in range(3):
            a = 2 * math.pi * q / 3
            V.append((b[0] + 0.024 * math.cos(a), b[1] + 0.024 * math.sin(a), b[2]))
        V.append(tp)
        for q in range(3):
            F.append((i0 + q, i0 + (q + 1) % 3, i0 + 3))
        if rnd.random() < 0.7:
            heads.append(tp)
    mesh(name, V, F, mat, 'ext')
    if heads:
        V, F = [], []
        for tp in heads:
            e = (tp[0] + rnd.uniform(-0.12, 0.12), tp[1] - 0.05, tp[2] - 0.12)
            i0 = len(V)
            for q in range(3):
                a = 2 * math.pi * q / 3
                V.append((tp[0] + 0.035 * math.cos(a), tp[1] + 0.035 * math.sin(a), tp[2]))
            V.append(e)
            for q in range(3):
                F.append((i0 + q, i0 + (q + 1) % 3, i0 + 3))
        mesh(name + '_heads', V, F, 'crop_head', 'ext')

STYLES['granja'] = style_granja
PARTS['pantry'] = {'group': 'cabin', 'role': 'static'}
