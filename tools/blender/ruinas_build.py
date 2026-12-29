# Barro y Bruma - three places of the chapter map, in the building pipeline (real metres, scaled 1.4 in Unity):
#   'campamento'  Pequeno campamento del medico de la peste (k218): an oilcloth tent, the alchemist's table with an
#                 alembic over a brazier, cages (crow, rats, and a big one, empty, with chains), a fire with a cauldron,
#                 a drying line, crates; on the bank of the Rio Ceniza (the water starts at real x ~ +0.7).
#   'torre'       Torre derruida (k8): a round stone tower broken off at the top, the south-west side fallen in a heap;
#                 inside the survivor's corner (bedroll, small fire, bandages), a broken stair, fallen beams.
#   'capilla'     Capilla en ruinas (k9): a stone chapel, the roof fallen in, a breach in the south wall, pews, altar,
#                 a toppled saint; a cemetery to the south with headstones, crosses and an open grave.
#   'capilla_rio' Capilla del rio (refuge a4): the same chapel, its north wall broken instead, a travellers' fire in
#                 the nave (the rest point), a smaller graveyard.
# Exec edificio_kit.py, then refugios_build.py (its helpers: wall, gable, roof, barrel, chest, crates, fire_pit...),
# then this file. build_all(kind); unwrap(PIECES); bake(...); export(json, meta(), PARTS)
import math, random
from mathutils import Vector

K = {}            # what meta() needs for the current kind
BASE_PARTS = {k: dict(v) for k, v in PARTS.items() if not k.startswith('wall_') and k not in ('door', 'wheel')}


def mats_extra():
    pmat('canvas', 'noise', ['141210', '2a2420', '3d332b', '3f3e3b', '594a3c'], scale=2.2, grime=0.6, detail=4.0)
    pmat('leather', 'noise', ['141210', '2a2420', '3d332b'], scale=5.0)
    pmat('canvas_in', 'noise', ['2a2420', '3d332b', '594a3c'], scale=2.2)
    pmat('glass', 'flat', ['4f5a5c', '7d8584', '9a968c'])
    pmat('glass_g', 'flat', ['3b4a33', '4f5c40', '666043'], glow=True)
    pmat('glass_v', 'flat', ['5b5170', '8a7ab0', '8a7ab0'], glow=True)
    pmat('brew', 'flat', ['3b4a33', '4f5c40', '666043'], glow=True)
    pmat('candle', 'flat', ['9a968c', 'c4bfb2', 'e6e2d4'])
    pmat('crow', 'noise', ['141210', '141210', '2f3436'], scale=6.0)
    pmat('rat', 'noise', ['3f3e3b', '594a3c', '6e6c66'], scale=7.0)
    pmat('mask', 'noise', ['141210', '2a2420', '3d332b'], scale=4.0)
    pmat('brass', 'noise', ['594a3c', '7a6650', 'b08a6a'], scale=6.0)
    pmat('paper', 'noise', ['9a968c', 'c4bfb2', 'b08a6a'], scale=5.0)
    pmat('book', 'noise', ['3e1a18', '2a2420', '594a3c'], scale=4.0)
    pmat('blood', 'flat', ['3e1a18', '3e1a18', '6b2a24'])
    pmat('slate', 'shingles', ['141210', '2f3436', '3f3e3b', '4f5a5c'], size=(0.3, 0.2), axes='xy', mortar=0.05,
         moss={'cols': ['141210', '2b3a2a', '3b4a33'], 'cut': 0.7})
    pmat('ashlar', 'bricks', ['141210', '2a2420', '3f3e3b', '594a3c', '6e6c66'], size=(0.7, 0.36), axes='xz', mortar=0.03, grime=0.75,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.7})
    pmat('ashlar_y', 'bricks', ['141210', '2a2420', '3f3e3b', '594a3c', '6e6c66'], size=(0.7, 0.36), axes='yz', mortar=0.03, grime=0.75,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.7})
    pmat('flags', 'bricks', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], size=(0.6, 0.45), axes='xy', mortar=0.03, grime=0.6,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.66})
    pmat('grave', 'noise', ['2a2420', '3f3e3b', '6e6c66', '7d8584'], scale=2.6, grime=0.6,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.62})
    pmat('mound', 'dirt', ['2a2420', '3d332b', '594a3c', '3b4a33'], scale=1.6)
    pmat('grass', 'noise', ['2b3a2a', '3b4a33', '4f5c40', '666043'], scale=8.0)
    pmat('rust', 'noise', ['141210', '2a2420', '3d332b', '594a3c', '6b2a24'], scale=6.0)
    pmat('bronze', 'noise', ['141210', '2f3436', '3b4a33', '4f5a5c', '594a3c'], scale=4.0)
    pmat('robe', 'noise', ['3f3e3b', '6e6c66', '9a968c'], scale=3.0, grime=0.5)


def boxr(name, c, half, yaw, mat, part):
    """A box by its centre, turned around z."""
    return boxc(name, c, half, mat, part, rot=(0, 0, yaw))


def side_of(nx, ny):
    if abs(nx) > abs(ny):
        return 'E' if nx > 0 else 'W'
    return 'N' if ny > 0 else 'S'


def split_box(name, c, half, yaw, mat, side, z0, z1):
    """An upright block from z0 to z1, split at BASE into the part that stays and the part that fades."""
    cx, cy = c
    if z0 < BASE:
        zz = min(z1, BASE)
        boxr(name + '_b', (cx, cy, (z0 + zz) / 2), (half[0], half[1], (zz - z0) / 2), yaw, mat, 'wall_%s_base' % side)
    if z1 > BASE:
        zz = max(z0, BASE)
        boxr(name + '_u', (cx, cy, (zz + z1) / 2), (half[0], half[1], (z1 - zz) / 2), yaw, mat, 'wall_%s_up' % side)


def blade(name, part, base, h, lean, r=0.016, mat='grass'):
    a = Vector(base)
    tip = a + Vector((lean[0], lean[1], h))
    cyl(name, a, tip, r, mat, part, sides=4, r1=0.003)


def tuft(name, part, c, seed, n=6, h=0.3):
    rnd = random.Random(seed)
    for k in range(n):
        ang = rnd.uniform(0, 2 * math.pi)
        b = (c[0] + math.cos(ang) * 0.06, c[1] + math.sin(ang) * 0.06, c[2])
        blade('%s_%d' % (name, k), part, b, rnd.uniform(h * 0.6, h), (math.cos(ang) * 0.1, math.sin(ang) * 0.1))


def candle(name, part, x, y, z, h=0.14, lit=True):
    cyl(name, (x, y, z), (x, y, z + h), 0.025, 'candle', part, sides=6)
    if lit:
        cyl(name + '_fl', (x, y, z + h), (x, y, z + h + 0.06), 0.014, 'flame', 'glow', sides=4, r1=0.003)


def flask(name, part, x, y, z, r, neck, mat):
    rock(name, (x, y, z + r), (r, r, r * 0.95), mat, part, seed=int(abs(x * 97 + y * 31)) % 50, squash=1.0)
    cyl(name + '_neck', (x, y, z + r * 1.6), (x, y, z + r * 1.6 + neck), r * 0.3, 'glass', part, sides=6)


def cage(name, part, x0, y0, z0, w, d, h, bars=0.025, door_open=False, roof=True, mat='iron'):
    """A cage of bars: a base, corner posts, bars on every side (the front -y side opens if door_open)."""
    x1, y1, z1 = x0 + w, y0 + d, z0 + h
    box(name + '_base', (x0, y0, z0), (x1, y1, z0 + 0.05), 'wood' if mat == 'iron' else mat, part)
    if roof:
        # an open frame on top, so the cage reads as bars and not as a box
        for k, (pa, pb) in enumerate((((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)))):
            cyl('%s_rim%d' % (name, k), (pa[0], pa[1], z1), (pb[0], pb[1], z1), bars * 1.6, mat, part, sides=4)
    for k, (x, y) in enumerate(((x0, y0), (x1, y0), (x0, y1), (x1, y1))):
        cyl('%s_post%d' % (name, k), (x, y, z0), (x, y, z1), bars * 1.5, mat, part, sides=4)
    n_w, n_d = max(2, int(w / 0.24)), max(2, int(d / 0.24))
    for i in range(1, n_w):
        x = x0 + w * i / n_w
        cyl('%s_bn%d' % (name, i), (x, y1, z0), (x, y1, z1), bars, mat, part, sides=4)
        if not door_open:
            cyl('%s_bs%d' % (name, i), (x, y0, z0), (x, y0, z1), bars, mat, part, sides=4)
    for i in range(1, n_d):
        y = y0 + d * i / n_d
        cyl('%s_bw%d' % (name, i), (x0, y, z0), (x0, y, z1), bars, mat, part, sides=4)
        cyl('%s_be%d' % (name, i), (x1, y, z0), (x1, y, z1), bars, mat, part, sides=4)
    if door_open:
        # the front swung open on its hinge at x0
        for i in range(1, n_w):
            t = w * i / n_w
            cyl('%s_door%d' % (name, i), (x0 - t * 0.55, y0 - t * 0.83, z0 + 0.05), (x0 - t * 0.55, y0 - t * 0.83, z1 - 0.04), bars, mat, part, sides=4)
        cyl('%s_door_top' % name, (x0, y0, z1 - 0.06), (x0 - w * 0.55, y0 - w * 0.83, z1 - 0.06), bars * 1.3, mat, part, sides=4)
        cyl('%s_door_bot' % name, (x0, y0, z0 + 0.08), (x0 - w * 0.55, y0 - w * 0.83, z0 + 0.08), bars * 1.3, mat, part, sides=4)


def chain(name, part, p0, p1, links=8, r=0.018, sag=0.15):
    p0, p1 = Vector(p0), Vector(p1)
    prev = p0
    for k in range(1, links + 1):
        t = k / links
        q = p0.lerp(p1, t) - Vector((0, 0, math.sin(math.pi * t) * sag))
        cyl('%s_%d' % (name, k), prev, q, r, 'iron', part, sides=4)
        prev = q


# ================================================================================================= the doctor's camp

def campamento():
    rnd = random.Random(218)
    P = 'ext'
    # ---- the tent: ridge along y, open to the south (the camera), back gable closed
    tx0, tx1, ty0, ty1, tz = -4.9, -2.3, 0.4, 3.2, 2.15
    tcx = (tx0 + tx1) / 2
    half = (tx1 - tx0) / 2
    slope_len = math.hypot(half + 0.15, tz - 0.05)
    ang = math.atan2(tz - 0.05, half + 0.15)
    for s in (-1, 1):
        # one slope of oilcloth, sagging a little between the poles
        for j in range(3):
            y0 = ty0 - 0.1 + (ty1 - ty0 + 0.2) * j / 3
            y1 = ty0 - 0.1 + (ty1 - ty0 + 0.2) * (j + 1) / 3
            sag = 0.05 if j == 1 else 0.0
            ob = box('tent_%d_%d' % (s, j), (-0.025, y0, -slope_len / 2), (0.025, y1 + 0.01, slope_len / 2), 'canvas', 'roof',
                     rot=(0, -s * (math.pi / 2 - ang), 0))
            ob.location = (tcx + s * (half + 0.15) / 2 + s * sag * 0.3, (y0 + y1 + 0.01) / 2, (tz + 0.05) / 2 - sag)
        # the hem stays on the ground: a fold weighed with stones
        box('tent_hem_%d' % s, (tcx + s * (half + 0.15) - 0.08, ty0 - 0.1, 0.0), (tcx + s * (half + 0.15) + 0.08, ty1 + 0.1, 0.06), 'canvas', 'ext')
        for k in range(4):
            rock('tent_stone_%d_%d' % (s, k), (tcx + s * (half + 0.3), ty0 + 0.2 + k * 0.8, 0.06), (0.09, 0.08, 0.07), 'stone_dark', 'ext', seed=k + 3 * s)
    # back gable, and the front flaps tied back
    prism('tent_back', [(tcx - half - 0.15, 0.03), (tcx + half + 0.15, 0.03), (tcx, tz)], 'y', ty1 + 0.05, ty1 + 0.1, 'canvas', 'roof')
    for s in (-1, 1):
        prism('tent_flap_%d' % s, [(tcx + s * (half + 0.15), 0.03), (tcx + s * (half - 0.35), 0.03), (tcx + s * 0.25, tz - 0.25)], 'y',
              ty0 - 0.16, ty0 - 0.1, 'canvas', 'roof')
        cyl('tent_tie_%d' % s, (tcx + s * (half - 0.2), ty0 - 0.13, 1.0), (tcx + s * (half - 0.05), ty0 - 0.13, 1.05), 0.02, 'rope', 'roof', sides=4)
    for k, y in enumerate((ty0 - 0.08, ty1 + 0.02)):
        cyl('tent_pole_%d' % k, (tcx, y, 0.0), (tcx, y, tz + 0.18), 0.045, 'wood', 'ext', sides=6)
    cyl('tent_ridge', (tcx, ty0 - 0.2, tz + 0.04), (tcx, ty1 + 0.15, tz + 0.04), 0.035, 'wood', 'roof', sides=6)
    # guy ropes to stakes
    for k, (y, sx) in enumerate(((ty0 - 0.08, 0), (ty1 + 0.02, 0))):
        yy = y - 1.2 if k == 0 else y + 1.2
        cyl('tent_guy_%d' % k, (tcx, y, tz + 0.12), (tcx, yy, 0.12), 0.01, 'rope', 'ext', sides=3)
        cyl('tent_stake_%d' % k, (tcx, yy, -0.05), (tcx, yy, 0.25), 0.025, 'wood', 'ext', sides=4)
    # ---- inside the tent: groundsheet, a cot, the chest, books, the spare mask on a stand, a lantern
    box('tent_floor', (tx0 + 0.1, ty0, 0.0), (tx1 - 0.1, ty1, 0.03), 'canvas_in', 'floor')
    box('cot_frame', (tx0 + 0.25, ty0 + 0.6, 0.0), (tx0 + 1.05, ty1 - 0.2, 0.32), 'wood', 'interior')
    box('cot_cloth', (tx0 + 0.28, ty0 + 0.65, 0.32), (tx0 + 1.02, ty1 - 0.25, 0.38), 'linen', 'interior')
    box('cot_blanket', (tx0 + 0.27, ty0 + 0.65, 0.38), (tx0 + 1.03, ty1 - 0.9, 0.44), 'wool', 'interior')
    box('cot_pillow', (tx0 + 0.35, ty1 - 0.6, 0.38), (tx0 + 0.95, ty1 - 0.3, 0.46), 'linen', 'interior')
    K['obs'].append((tx0 + 0.2, ty0 + 0.55, tx0 + 1.1, ty1 - 0.15))
    ch = (tx1 - 0.95, ty1 - 0.75)
    box('mchest', (ch[0], ch[1], 0.0), (ch[0] + 0.75, ch[1] + 0.45, 0.48), 'wood', 'interior')
    box('mchest_lid', (ch[0] - 0.02, ch[1] - 0.02, 0.48), (ch[0] + 0.77, ch[1] + 0.47, 0.56), 'leather', 'interior')
    for k in range(2):
        box('mchest_band%d' % k, (ch[0] + 0.15 + k * 0.4, ch[1] - 0.03, 0.0), (ch[0] + 0.2 + k * 0.4, ch[1] + 0.48, 0.58), 'brass', 'interior')
    K['obs'].append((ch[0], ch[1], ch[0] + 0.75, ch[1] + 0.45))
    K['search'].append(('Arcón del médico', 'el arcón', 'cofre', ch[0] + 0.37, ch[1] + 0.22))
    for k in range(4):
        box('tbook_%d' % k, (ch[0] + 0.1, ch[1] + 0.05, 0.56 + k * 0.06), (ch[0] + 0.45 - k * 0.03, ch[1] + 0.35, 0.61 + k * 0.06), 'book' if k % 2 else 'leather', 'interior',
            rot=(0, 0, 0.1 * k))
    # the spare mask on a stand, beak to the camera: a hood, two round glass eyes and the long beak
    mx, my = tx1 - 0.45, ty0 + 0.45
    cyl('mstand', (mx, my, 0.0), (mx, my, 1.25), 0.025, 'wood', 'interior', sides=5)
    rock('mask_head', (mx, my, 1.38), (0.14, 0.15, 0.16), 'mask', 'interior', seed=5, squash=1.0)
    cyl('mask_beak', (mx, my - 0.1, 1.36), (mx + 0.02, my - 0.48, 1.24), 0.07, 'leather', 'interior', sides=6, r1=0.012)
    for s in (-1, 1):
        cyl('mask_eye_%d' % s, (mx + s * 0.06, my - 0.12, 1.43), (mx + s * 0.06, my - 0.16, 1.43), 0.035, 'glass', 'interior', sides=6)
    cyl('mask_hat', (mx, my, 1.5), (mx, my, 1.53), 0.24, 'mask', 'interior', sides=10)
    cyl('mask_crown', (mx, my, 1.53), (mx, my, 1.72), 0.12, 'mask', 'interior', sides=10, r1=0.11)
    box('mask_cape', (mx - 0.16, my - 0.08, 0.8), (mx + 0.16, my + 0.1, 1.25), 'leather', 'interior')
    # lantern from the ridge
    cyl('tlantern_chain', (tcx, (ty0 + ty1) / 2, tz), (tcx, (ty0 + ty1) / 2, 1.65), 0.008, 'iron', 'interior', sides=3)
    box('tlantern', (tcx - 0.07, (ty0 + ty1) / 2 - 0.07, 1.45), (tcx + 0.07, (ty0 + ty1) / 2 + 0.07, 1.65), 'iron', 'interior')
    box('tlantern_light', (tcx - 0.045, (ty0 + ty1) / 2 - 0.045, 1.48), (tcx + 0.045, (ty0 + ty1) / 2 + 0.045, 1.6), 'flame', 'glow')
    K['lights'].append(((tcx, (ty0 + ty1) / 2, 1.5), 2.4, (1.0, 0.7, 0.4), 0.55, 0.15))
    for k in range(3):
        box('paper_%d' % k, (tcx - 0.3 + k * 0.25, ty0 + 0.2 + k * 0.15, 0.03), (tcx - 0.1 + k * 0.25, ty0 + 0.45 + k * 0.15, 0.035), 'paper', 'floor', rot=(0, 0, 0.3 * k))

    # ---- the alchemist's table, near the water; the doctor stands behind it (north), facing the camera
    ax0, ay0, ax1, ay1 = -1.55, 0.35, 0.05, 1.05
    box('atable_top', (ax0, ay0, 0.78), (ax1, ay1, 0.86), 'wood_light', 'ext')
    for k, x in enumerate((ax0 + 0.15, ax1 - 0.15)):
        # trestles: two slanted legs a side
        for s in (-1, 1):
            cyl('atable_leg_%d_%d' % (k, s), (x, (ay0 + ay1) / 2 + s * 0.28, 0.0), (x, (ay0 + ay1) / 2 + s * 0.05, 0.78), 0.035, 'wood', 'ext', sides=5)
    K['obs'].append((ax0, ay0, ax1, ay1))
    z = 0.86
    # alembic over a little brazier: the round flask, its helm and the long pipe down to a receiving flask
    bx, by = ax0 + 0.35, ay0 + 0.35
    cyl('brazier', (bx, by, z), (bx, by, z + 0.12), 0.11, 'iron', 'ext', sides=8, r1=0.13)
    box('brazier_coals', (bx - 0.07, by - 0.07, z + 0.12), (bx + 0.07, by + 0.07, z + 0.14), 'ember', 'glow')
    for k in range(3):
        a = k * 2.094
        cyl('alem_leg_%d' % k, (bx + 0.12 * math.cos(a), by + 0.12 * math.sin(a), z), (bx + 0.08 * math.cos(a), by + 0.08 * math.sin(a), z + 0.2), 0.01, 'iron', 'ext', sides=3)
    rock('alem_flask', (bx, by, z + 0.31), (0.12, 0.12, 0.11), 'glass_g', 'ext', seed=7, squash=1.0)
    cyl('alem_helm', (bx, by, z + 0.4), (bx, by, z + 0.56), 0.05, 'glass', 'ext', sides=6, r1=0.07)
    cyl('alem_pipe', (bx + 0.05, by, z + 0.52), (bx + 0.5, by - 0.05, z + 0.25), 0.012, 'glass', 'ext', sides=4)
    flask('alem_recv', 'ext', bx + 0.55, by - 0.06, z, 0.07, 0.08, 'glass_v')
    # a rack of vials: some violet (Bruma), some green, some empty
    vx, vy = ax0 + 0.95, ay1 - 0.18
    box('vrack', (vx - 0.02, vy - 0.06, z), (vx + 0.42, vy + 0.06, z + 0.04), 'wood', 'ext')
    box('vrack_top', (vx - 0.02, vy - 0.06, z + 0.1), (vx + 0.42, vy + 0.06, z + 0.12), 'wood', 'ext')
    for k in range(6):
        m = ['glass_v', 'glass_g', 'glass', 'glass_v', 'glass_v', 'glass'][k]
        cyl('vial_%d' % k, (vx + 0.035 + k * 0.068, vy, z + 0.02), (vx + 0.035 + k * 0.068, vy, z + 0.2 + 0.02 * (k % 2)), 0.018, m, 'ext', sides=5)
    # mortar, scales, an open book, a skull, a jar of leeches, a candle
    cyl('mortar', (ax0 + 0.2, ay1 - 0.2, z), (ax0 + 0.2, ay1 - 0.2, z + 0.1), 0.07, 'stone', 'ext', sides=8, r1=0.09)
    cyl('pestle', (ax0 + 0.2, ay1 - 0.2, z + 0.06), (ax0 + 0.27, ay1 - 0.15, z + 0.2), 0.015, 'wood', 'ext', sides=4)
    sx, sy = ax1 - 0.35, ay0 + 0.25
    cyl('scale_post', (sx, sy, z), (sx, sy, z + 0.3), 0.012, 'brass', 'ext', sides=4)
    cyl('scale_beam', (sx - 0.15, sy, z + 0.3), (sx + 0.15, sy, z + 0.3), 0.008, 'brass', 'ext', sides=4)
    for s in (-1, 1):
        cyl('scale_pan_%d' % s, (sx + s * 0.15, sy, z + 0.14), (sx + s * 0.15, sy, z + 0.16), 0.05, 'brass', 'ext', sides=8)
        cyl('scale_str_%d' % s, (sx + s * 0.15, sy, z + 0.16), (sx + s * 0.15, sy, z + 0.3), 0.003, 'iron', 'ext', sides=3)
    box('abook_l', (ax0 + 0.65, ay0 + 0.08, z), (ax0 + 0.85, ay0 + 0.36, z + 0.04), 'paper', 'ext', rot=(0, 0.12, 0))
    box('abook_r', (ax0 + 0.85, ay0 + 0.08, z), (ax0 + 1.05, ay0 + 0.36, z + 0.04), 'paper', 'ext', rot=(0, -0.12, 0))
    box('abook_cover', (ax0 + 0.63, ay0 + 0.06, z - 0.005), (ax0 + 1.07, ay0 + 0.38, z + 0.01), 'book', 'ext')
    rock('askull', (ax1 - 0.18, ay1 - 0.2, z + 0.08), (0.08, 0.1, 0.08), 'bone', 'ext', seed=9, squash=1.0)
    for s in (-1, 1):
        box('askull_eye_%d' % s, (ax1 - 0.18 + s * 0.035 - 0.015, ay1 - 0.3, z + 0.08), (ax1 - 0.18 + s * 0.035 + 0.015, ay1 - 0.28, z + 0.11), 'soot', 'ext')
    candle('acandle', 'ext', ax1 - 0.1, ay1 - 0.45, z, 0.16)
    cyl('leech_jar', (ax0 + 0.45, ay1 - 0.15, z), (ax0 + 0.45, ay1 - 0.15, z + 0.2), 0.07, 'glass', 'ext', sides=8)
    cyl('leech_mud', (ax0 + 0.45, ay1 - 0.15, z + 0.01), (ax0 + 0.45, ay1 - 0.15, z + 0.08), 0.062, 'soot', 'ext', sides=8)
    K['lights'].append(((bx, by, z + 0.25), 1.6, (0.55, 0.8, 0.4), 0.5, 0.2))
    K['lights'].append(((ax1 - 0.1, ay1 - 0.45, z + 0.25), 1.6, (1.0, 0.7, 0.4), 0.45, 0.3))
    K['lights'].append(((vx + 0.2, vy, z + 0.12), 1.3, (0.55, 0.42, 0.85), 0.4, 0.0))
    K['occupant'] = ((ax0 + ax1) / 2, ay1 + 0.45)
    cyl('astool', ((ax0 + ax1) / 2 + 0.4, ay1 + 0.5, 0.42), ((ax0 + ax1) / 2 + 0.4, ay1 + 0.5, 0.47), 0.15, 'wood_light', 'ext', sides=8)
    for j in range(3):
        a = j * 2.094
        cyl('astool_leg_%d' % j, ((ax0 + ax1) / 2 + 0.4 + 0.09 * math.cos(a), ay1 + 0.5 + 0.09 * math.sin(a), 0.42),
            ((ax0 + ax1) / 2 + 0.4 + 0.13 * math.cos(a), ay1 + 0.5 + 0.13 * math.sin(a), 0.0), 0.02, 'wood', 'ext', sides=4)

    # ---- the fire with a cauldron on a tripod (bubbles and smoke), two logs to sit on
    fx, fy = -1.9, -0.75
    for k in range(9):
        a = 2 * math.pi * k / 9
        rock('cpit_%d' % k, (fx + 0.45 * math.cos(a), fy + 0.45 * math.sin(a), 0.04), (0.12, 0.1, 0.09), 'stone_dark', 'ext', seed=70 + k, squash=0.8)
    box('cpit_ash', (fx - 0.32, fy - 0.32, 0.0), (fx + 0.32, fy + 0.32, 0.02), 'soot', 'ext')
    box('cpit_embers', (fx - 0.18, fy - 0.18, 0.02), (fx + 0.18, fy + 0.18, 0.06), 'ember', 'glow')
    box('cpit_flame', (fx - 0.07, fy - 0.06, 0.06), (fx + 0.06, fy + 0.07, 0.32), 'flame', 'glow', rot=(0, 0, 0.4))
    for k in range(3):
        a = k * 2.094 + 0.3
        cyl('ctri_%d' % k, (fx + 0.6 * math.cos(a), fy + 0.6 * math.sin(a), 0.0), (fx, fy, 1.25), 0.03, 'wood', 'ext', sides=5)
    chain('cchain', 'ext', (fx, fy, 1.22), (fx, fy, 0.78), links=4, r=0.01, sag=0.0)
    cyl('cauldron', (fx, fy, 0.42), (fx, fy, 0.74), 0.26, 'iron', 'ext', sides=10, r1=0.22)
    cyl('cauldron_brew', (fx, fy, 0.7), (fx, fy, 0.72), 0.2, 'brew', 'glow', sides=10)
    K['obs'].append((fx - 0.6, fy - 0.6, fx + 0.6, fy + 0.6))
    K['lights'].append(((fx, fy, 0.5), 3.4, (1.0, 0.6, 0.3), 0.9, 0.45))
    K['bubbles'].append(((fx, fy, 0.73), 0.17))
    K['smoke'].append((fx, fy, 0.9))
    for k, (x, y, yaw) in enumerate(((fx - 1.05, fy - 0.15, 1.4), (fx + 0.15, fy - 1.05, 0.2))):
        cyl('seat_log_%d' % k, (x - 0.45 * math.cos(yaw), y - 0.45 * math.sin(yaw), 0.17), (x + 0.45 * math.cos(yaw), y + 0.45 * math.sin(yaw), 0.17),
            0.17, 'logs', 'ext', sides=7)

    # ---- the cages, west of the fire: a crow in a wicker cage on a hook, rats on a crate, and the big empty one
    gx, gy = -3.4, -1.2
    cyl('hook_post', (gx, gy + 0.9, 0.0), (gx, gy + 0.9, 1.95), 0.05, 'wood', 'ext', sides=6)
    cyl('hook_arm', (gx, gy + 0.9, 1.9), (gx + 0.55, gy + 0.9, 1.9), 0.035, 'wood', 'ext', sides=5)
    cyl('hook_rope', (gx + 0.5, gy + 0.9, 1.9), (gx + 0.5, gy + 0.9, 1.62), 0.01, 'rope', 'ext', sides=3)
    cage('crow_cage', 'ext', gx + 0.3, gy + 0.7, 1.15, 0.4, 0.4, 0.46, bars=0.012, mat='wicker')
    rock('crow_body', (gx + 0.5, gy + 0.9, 1.33), (0.08, 0.12, 0.09), 'crow', 'ext', seed=2, squash=1.0)
    rock('crow_head', (gx + 0.5, gy + 0.82, 1.45), (0.05, 0.05, 0.05), 'crow', 'ext', seed=3, squash=1.0)
    cyl('crow_beak', (gx + 0.5, gy + 0.78, 1.45), (gx + 0.5, gy + 0.71, 1.43), 0.015, 'soot', 'ext', sides=4, r1=0.003)
    cyl('crow_tail', (gx + 0.5, gy + 1.0, 1.3), (gx + 0.5, gy + 1.1, 1.2), 0.03, 'crow', 'ext', sides=4, r1=0.01)
    K['obs'].append((gx - 0.15, gy + 0.75, gx + 0.15, gy + 1.05))
    # rats: a little iron cage on a crate
    rx, ry = gx + 0.15, gy - 0.6
    boxc('rat_crate', (rx, ry, 0.25), (0.28, 0.25, 0.25), 'boards', 'ext', rot=(0, 0, 0.1))
    cage('rat_cage', 'ext', rx - 0.2, ry - 0.18, 0.5, 0.4, 0.34, 0.3, bars=0.01)
    for k in range(3):
        rock('rat_%d' % k, (rx - 0.1 + k * 0.1, ry - 0.08 + 0.06 * (k % 2), 0.59), (0.06, 0.035, 0.035), 'rat', 'ext', seed=20 + k, squash=1.0)
        cyl('rat_tail_%d' % k, (rx - 0.15 + k * 0.1, ry - 0.08, 0.57), (rx - 0.23 + k * 0.1, ry, 0.56), 0.006, 'meat', 'ext', sides=3)
    K['obs'].append((rx - 0.3, ry - 0.27, rx + 0.3, ry + 0.27))
    # the big cage: man-sized, its door open, chains and manacles inside, straw and a bone
    bx0, by0 = gx - 1.15, gy - 0.4
    cage('big_cage', 'ext', bx0, by0, 0.0, 1.05, 0.95, 1.75, bars=0.025, door_open=True)
    box('big_straw', (bx0 + 0.08, by0 + 0.08, 0.05), (bx0 + 0.97, by0 + 0.87, 0.1), 'straw', 'ext')
    chain('big_chain_a', 'ext', (bx0 + 0.3, by0 + 0.95, 1.2), (bx0 + 0.45, by0 + 0.6, 0.12), links=6, r=0.014, sag=0.05)
    chain('big_chain_b', 'ext', (bx0 + 0.75, by0 + 0.95, 1.2), (bx0 + 0.65, by0 + 0.55, 0.12), links=6, r=0.014, sag=0.05)
    for k, x in enumerate((bx0 + 0.45, bx0 + 0.65)):
        cyl('manacle_%d' % k, (x, by0 + 0.55, 0.1), (x, by0 + 0.62, 0.1), 0.05, 'iron', 'ext', sides=6)
    cyl('big_bone', (bx0 + 0.25, by0 + 0.3, 0.13), (bx0 + 0.55, by0 + 0.2, 0.13), 0.025, 'bone', 'ext', sides=5)
    K['obs'].append((bx0, by0, bx0 + 1.05, by0 + 0.95))

    # ---- supplies: crates of bottles (searchable), a water barrel, sacks by the tent
    crates('scrates', -2.05, 1.0, part='ext', search=('Cajón de frascos', 'los cajones', 'botica'))
    for k in range(3):
        flask('crate_bottle_%d' % k, 'ext', -2.0 + k * 0.17, 0.95, 0.5, 0.05, 0.08, 'glass' if k != 1 else 'glass_g')
    barrel('wbarrel', -1.55, 2.0, h=0.85, part='ext')
    sack('ssack_a', -2.15, 2.15, part='ext')
    sack('ssack_b', -2.1, 2.6, part='ext', mat='leather')

    # ---- the drying line from the tent's front pole to a stake: herbs, two dead rats, rags
    lp0 = Vector((tcx, ty0 - 0.08, 1.9))
    lp1 = Vector((-0.6, -1.9, 1.7))
    cyl('dline_post', (lp1.x, lp1.y, 0.0), (lp1.x, lp1.y, lp1.z + 0.1), 0.04, 'wood', 'ext', sides=5)
    K['obs'].append((lp1.x - 0.12, lp1.y - 0.12, lp1.x + 0.12, lp1.y + 0.12))
    prev = lp0
    for k in range(1, 9):
        t = k / 8
        q = lp0.lerp(lp1, t) - Vector((0, 0, math.sin(math.pi * t) * 0.25))
        cyl('dline_%d' % k, prev, q, 0.007, 'rope', 'ext', sides=3)
        prev = q
    for k in range(7):
        t = (k + 1) / 8
        q = lp0.lerp(lp1, t) - Vector((0, 0, math.sin(math.pi * t) * 0.25))
        if k in (2, 5):
            rock('drat_%d' % k, (q.x, q.y, q.z - 0.13), (0.035, 0.035, 0.07), 'rat', 'ext', seed=40 + k, squash=1.0)
            cyl('drat_tail_%d' % k, (q.x, q.y, q.z - 0.01), (q.x, q.y, q.z - 0.06), 0.005, 'meat', 'ext', sides=3)
        elif k == 3:
            box('drag_%d' % k, (q.x - 0.08, q.y - 0.01, q.z - 0.3), (q.x + 0.08, q.y + 0.01, q.z), 'linen', 'ext', rot=(0, 0, 0.6))
        else:
            for j in range(4):
                cyl('dherb_%d_%d' % (k, j), (q.x, q.y, q.z), (q.x + (j - 1.5) * 0.02, q.y, q.z - 0.22), 0.01, 'grass', 'ext', sides=3)

    # ---- by the water: a bucket, and a rope from a stake down into the river with a sampling jar on it
    cyl('bucket', (-0.2, -0.6, 0.0), (-0.2, -0.6, 0.32), 0.16, 'boards', 'ext', sides=8, r1=0.18)
    cyl('bucket_water', (-0.2, -0.6, 0.27), (-0.2, -0.6, 0.29), 0.165, 'glass', 'ext', sides=8)
    K['obs'].append((-0.38, -0.78, -0.02, -0.42))
    cyl('rstake', (0.25, -1.35, -0.05), (0.25, -1.35, 0.45), 0.035, 'wood', 'ext', sides=4)
    prev = Vector((0.25, -1.35, 0.4))
    end = Vector((1.15, -1.5, -0.45))
    for k in range(1, 6):
        t = k / 5
        q = prev.lerp(end, 1.0 / (6 - k)) - Vector((0, 0, 0.05 * math.sin(math.pi * t)))
        cyl('rrope_%d' % k, prev, q, 0.008, 'rope', 'ext', sides=3)
        prev = q
    flask('rjar', 'ext', end.x, end.y, end.z - 0.18, 0.08, 0.06, 'glass_v')

    # ---- ground litter: a broken flask, a few papers, tufts of grass at the edges
    rock('broken_flask', (-0.9, -1.4, 0.04), (0.06, 0.05, 0.04), 'glass', 'ext', seed=31, squash=0.6)
    for k, (x, y) in enumerate(((-5.3, -0.6), (-4.6, -1.9), (-0.4, 2.8), (-5.4, 3.2), (-2.6, -2.4), (0.2, 1.6))):
        tuft('ctuft_%d' % k, 'ext', (x, y, 0.0), k, n=7, h=0.35)

    K.update(name='CampamentoMedico', footprint=(tx0 + 0.1, ty0, tx1 - 0.1, ty1))
    K['obs'] += [(tx0 - 0.05, ty0 - 0.05, tx0 + 0.15, ty1 + 0.1), (tx1 - 0.15, ty0 + 0.2, tx1 + 0.05, ty1 + 0.1), (tx0, ty1 - 0.05, tx1, ty1 + 0.12)]


# ================================================================================================= the broken tower

T_RO, T_T = 2.8, 0.65
T_RI = T_RO - T_T
T_SEG = 20


def torre():
    rnd = random.Random(8)
    P = 'interior'
    door_a, door_w = -math.pi / 2, 0.34          # the doorway faces south (the road comes from there)
    seg = 2 * math.pi / T_SEG
    half_len = T_RO * math.sin(seg / 2) + 0.03
    for i in range(T_SEG):
        a = i * seg + seg / 2 - math.pi
        nx, ny = math.cos(a), math.sin(a)
        side = side_of(nx, ny)
        # a broken top: tall at the back (north), low where the south-west fell; stepped, uneven blocks
        deg = math.degrees(a) % 360
        if 185 <= deg <= 250:
            h = 0.55 + rnd.uniform(0.0, 0.6)          # the breach: only the footing left
        else:
            h = 2.2 + 4.3 * max(0.0, math.sin(a)) ** 0.8 + rnd.uniform(-0.35, 0.35)
            if 250 < deg < 300:
                h = min(h, 2.9 + rnd.uniform(0.0, 0.5))
        rc = T_RO - T_T / 2
        c = (rc * nx, rc * ny)
        is_door = abs(math.atan2(math.sin(a - door_a), math.cos(a - door_a))) < door_w
        z0 = 0.0
        if is_door:
            z0 = 2.15
            # the jambs: dressed stones each side of the doorway
            if h <= z0 + 0.2:
                continue
        split_box('tw_%d' % i, c, (T_T / 2, half_len, 0), a, 'stone', side, z0, h)
        # top course: one or two loose blocks
        if rnd.random() < 0.6 and h > 1.0:
            boxr('tw_top_%d' % i, (c[0], c[1], h + 0.12), (T_T / 2 * 0.8, half_len * rnd.uniform(0.3, 0.6), 0.12), a + rnd.uniform(-0.2, 0.2), 'stone',
                 'wall_%s_up' % side)
        # arrow slits on the tall north half: dark slots inside and out
        if math.sin(a) > 0.5 and i % 3 == 0:
            for zz in (2.0, 4.3):
                if zz + 0.7 < h:
                    for k, r in enumerate((T_RO + 0.005, T_RI - 0.005)):
                        boxr('slit_%d_%d_%d' % (i, int(zz * 10), k), (r * nx, r * ny, zz + 0.35), (0.01, 0.07, 0.35), a, 'soot', 'wall_%s_up' % side)
        if not is_door:
            K['obs'].append((c[0] - 0.42, c[1] - 0.42, c[0] + 0.42, c[1] + 0.42))
    # the lintel over the doorway, and a broken door leaf leaning outside
    dx = T_RO * math.cos(door_a)
    boxr('lintel', (0.0, -T_RO + T_T / 2, 2.25), (0.95, T_T / 2 + 0.03, 0.12), 0.0, 'stone_dark', 'wall_S_up')
    for s in (-1, 1):
        split_box('jamb_%d' % s, (s * 0.72, -T_RO + T_T / 2), (0.12, T_T / 2 + 0.04, 0), 0.0, 'stone_dark', 'S', 0.0, 2.15)
    boxr('door_fallen', (1.4, -T_RO - 0.8, 0.06), (0.5, 0.95, 0.05), 0.4, 'boards_x', 'ext')
    # floor: packed earth with a few old flags; rubble patches
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=T_SEG, radius=T_RI + 0.05)
    _obj('tfloor', bm, 'dirt', 'floor', loc=(0, 0, 0.02))
    for k in range(9):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.3, T_RI - 0.4)
        boxr('tflag_%d' % k, (r * math.cos(a), r * math.sin(a), 0.035), (0.28, 0.2, 0.02), rnd.uniform(0, 3), 'flags', 'floor')
    # the stair: stones cantilevered from the inside of the wall, climbing anticlockwise from the east to the
    # north, broken off where the upper floor fell
    for k in range(13):
        a = math.radians(-20 + k * 10)
        r = T_RI - 0.38
        z = 0.24 * (k + 1)
        boxr('stair_%d' % k, (r * math.cos(a), r * math.sin(a), z - 0.1), (0.4, 0.26, 0.1), a, 'stone_dark', 'interior')
    K['obs'].append((T_RI - 0.85, -0.9, T_RI, 0.4))
    # the upper floor: beam sockets and stubs in the north wall, one beam fallen across, planks on the floor
    for k, x in enumerate((-1.2, 0.0, 1.2)):
        yb = math.sqrt(max(0.1, T_RI ** 2 - x * x))
        L = [1.1, 0.5, 1.6][k]
        boxr('ubeam_%d' % k, (x, yb - L / 2 + 0.1, 3.5), (0.11, L / 2, 0.12), 0.0, 'beam', 'interior')
    cyl('fallen_beam', (-1.6, 1.0, 0.1), (0.9, -0.3, 1.2), 0.11, 'char', 'interior', sides=6)
    for k in range(6):
        boxr('uplank_%d' % k, (rnd.uniform(-1.3, 1.0), rnd.uniform(-1.0, 1.2), 0.06 + 0.03 * k), (0.6, 0.1, 0.02), rnd.uniform(0, 3), 'boards_f', 'interior')
    # rubble inside the breach and spilling out of it to the south-west
    for k in range(16):
        a = math.radians(rnd.uniform(190, 245))
        r = rnd.uniform(T_RI - 0.6, T_RO + 1.8)
        s = rnd.uniform(0.18, 0.42)
        z = max(0.1, 0.9 - abs(r - T_RO) * 0.45) * rnd.uniform(0.5, 1.0)
        boxr('rubble_%d' % k, (r * math.cos(a), r * math.sin(a), z * 0.5 + s * 0.4), (s, s * 0.7, s * 0.55), rnd.uniform(0, 3),
             'stone', 'ext' if r > T_RO else 'interior')
    for k in range(5):
        a = math.radians(195 + k * 12)
        blob('rheap_%d' % k, 'ext', ((T_RO + 0.6) * math.cos(a), (T_RO + 0.6) * math.sin(a), 0.0), (0.9, 0.7, 0.55), 80 + k, 'stone', n=18)
    K['obs'].append((-T_RO - 1.5, -T_RO * 0.8, -T_RO + 0.6, 0.0))
    # a stub of the old curtain wall going east, broken
    for k in range(4):
        h = [1.8, 1.4, 1.0, 0.55][k]
        boxr('curtain_%d' % k, (T_RO + 0.4 + k * 0.85, 0.6, h / 2), (0.42, 0.35, h / 2), 0.0, 'stone', 'ext')
    K['obs'].append((T_RO, 0.25, T_RO + 3.8, 0.95))

    # ---- the survivor's corner, north-west: bedroll, a small fire, his pack, bandages, a pot
    sx, sy = -1.0, 0.9
    box('sroll_mat', (sx - 0.45, sy - 0.1, 0.02), (sx + 0.45, sy + 0.95, 0.07), 'pelt', 'interior', rot=(0, 0, 0.5))
    box('sroll_blanket', (sx - 0.4, sy + 0.0, 0.07), (sx + 0.4, sy + 0.55, 0.13), 'wool', 'interior', rot=(0, 0, 0.5))
    cyl('sroll_pillow', (sx - 0.55, sy + 0.95, 0.12), (sx - 0.1, sy + 1.2, 0.12), 0.08, 'linen', 'interior', sides=6)
    fx, fy = 0.25, 0.45
    fire_pit(fx, fy, r=0.3, seed=1)
    K['lights'].append(((fx, fy, 0.5), 3.0, (1.0, 0.6, 0.3), 0.85, 0.45))
    K['smoke'].append((fx, fy, 0.7))
    rock('spack', (sx + 0.7, sy + 0.95, 0.25), (0.22, 0.16, 0.26), 'leather', 'interior', seed=12, squash=1.0)
    cyl('spack_roll', (sx + 0.52, sy + 0.95, 0.52), (sx + 0.88, sy + 0.95, 0.52), 0.08, 'wool', 'interior', sides=6)
    cyl('spot', (fx + 0.35, fy + 0.15, 0.03), (fx + 0.35, fy + 0.15, 0.2), 0.11, 'iron', 'interior', sides=8)
    for k in range(4):
        box('rag_%d' % k, (sx + 0.2 + k * 0.12, sy - 0.45, 0.03), (sx + 0.32 + k * 0.12, sy - 0.3, 0.05), 'linen' if k % 2 else 'blood', 'interior',
            rot=(0, 0, 0.4 * k))
    cyl('waterskin', (sx + 0.95, sy + 0.3, 0.1), (sx + 1.25, sy + 0.4, 0.1), 0.09, 'leather', 'interior', sides=6)
    K['obs'].append((sx - 0.5, sy - 0.15, sx + 0.95, sy + 1.25))
    K['occupant'] = (-0.2, -0.35)
    K['rest'] = None
    # old things of the tower: a chest under the fallen beam, a barrel, a broken weapon rack with a rusty spear
    cx, cy = 1.0, 1.25
    box('tchest', (cx, cy, 0.02), (cx + 0.8, cy + 0.5, 0.52), 'wood', 'interior', rot=(0, 0, -0.5))
    box('tchest_lid', (cx - 0.02, cy - 0.02, 0.52), (cx + 0.82, cy + 0.52, 0.6), 'wood_light', 'interior', rot=(0, 0, -0.5))
    K['obs'].append((cx - 0.1, cy - 0.3, cx + 0.95, cy + 0.6))
    K['search'].append(('Arcón viejo', 'el arcón', 'cofre', cx + 0.4, cy + 0.15))
    barrel('tbarrel', -1.55, -0.6, h=0.75, part='interior', search=('Barril', 'el barril', 'barril'))
    K['obs'].append((-1.83, -0.88, -1.27, -0.32))
    box('wrack', (-0.6, 1.8, 0.02), (0.4, 1.9, 1.3), 'wood', 'interior', rot=(0.15, 0, 0))
    cyl('wspear', (-0.4, 1.7, 0.05), (0.2, 1.5, 1.9), 0.02, 'wood', 'interior', sides=4)
    cyl('wspear_tip', (0.2, 1.5, 1.9), (0.25, 1.48, 2.1), 0.03, 'rust', 'interior', sides=4, r1=0.003)
    # outside: moss streaks, grass at the foot, crows' droppings: tufts around the wall
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        if -2.0 < a < -1.1:
            continue
        tuft('ttuft_%d' % k, 'ext', ((T_RO + 0.15) * math.cos(a), (T_RO + 0.15) * math.sin(a), 0.0), k, n=6, h=0.4)
    s = T_RI * 0.7
    K.update(name='TorreDerruida', footprint=(-s, -s, s, s))


# ================================================================================================= the chapel

def chapel_setup(kind):
    # nave 8 x 5 m, walls 3.4 m, gables to 5.6 m; the door in the west front (the camera sees it)
    S.update(style=kind, name='CapillaRuinas' if kind == 'capilla' else 'CapillaRio', X=4.0, Y=2.5, t=0.5, H=3.4, ridge=5.6,
             door=(9.0, 9.0), wall_x='ashlar', wall_y='ashlar_y')


def capilla(kind='capilla'):
    rio = kind == 'capilla_rio'
    rnd = random.Random(9 if not rio else 4)
    chapel_setup(kind)
    X, Y, t, H = S['X'], S['Y'], S['t'], S['H']
    lancets = [(-2.6, -2.1, 1.3, 2.75), (-0.25, 0.25, 1.3, 2.75), (2.1, 2.6, 1.3, 2.75)]
    ops = {'S': list(lancets), 'N': list(lancets), 'E': [(-0.35, 0.35, 1.1, 3.0)], 'W': [(-0.65, 0.65, 0.0, 2.35)]}
    # the breach: a jagged gap, in the south wall (ruins) or the north wall (by the river)
    breach = 'S' if not rio else 'N'
    ops[breach] = [o for o in ops[breach] if not (0.3 < o[0] < 3.0)]
    ops[breach] += [(0.55, 1.05, 1.2, H + 0.01), (1.05, 2.2, 0.55, H + 0.01), (2.2, 2.85, 0.95, H + 0.01)]
    for side in 'SNEW':
        wall(side, ops[side])
    # the nave walls stop the hero (2026-12-16: they had no obstacles and could be walked through): only the door
    # in the west front is open; the breach keeps its footing and is choked with rubble outside
    hw = t / 2
    OBS.append((-X - hw, Y - hw, X + hw, Y + hw))          # north
    OBS.append((-X - hw, -Y - hw, X + hw, -Y + hw))        # south
    OBS.append((X - hw, -Y - hw, X + hw, Y + hw))          # east
    OBS.append((-X - hw, -Y - hw, -X + hw, -0.65))         # west, beside the door
    OBS.append((-X - hw, 0.65, -X + hw, Y + hw))
    # pointed heads over the lancets and the door: two leaning stones
    for side in 'SNEW':
        along_x = side in 'SN'
        w = (-Y if side == 'S' else Y) if along_x else (-X if side == 'W' else X)
        for i, (u0, u1, z0, z1) in enumerate(ops[side]):
            if z1 > H:
                continue
            m = (u0 + u1) / 2
            hw = (u1 - u0) / 2
            for s in (-1, 1):
                if along_x:
                    boxc('arch_%s_%d_%d' % (side, i, s), (m + s * hw * 0.5, w, z1 + hw * 0.45), (hw * 0.62, t / 2 + 0.03, 0.06), 'stone_dark',
                         'wall_%s_up' % side, rot=(0, s * 0.75, 0))
                else:
                    boxc('arch_%s_%d_%d' % (side, i, s), (w, m + s * hw * 0.5, z1 + hw * 0.45), (t / 2 + 0.03, hw * 0.62, 0.06), 'stone_dark',
                         'wall_%s_up' % side, rot=(-s * 0.75, 0, 0))
            if z0 > 0.1:
                if along_x:
                    box('sill_%s_%d' % (side, i), (u0 - 0.06, w - t / 2 - 0.05, z0 - 0.08), (u1 + 0.06, w + t / 2 + 0.05, z0), 'stone_dark', 'wall_%s_up' % side)
                    box('pane_%s_%d' % (side, i), (u0, w - 0.01, z0), (u1, w + 0.01, z1), 'soot', 'wall_%s_up' % side)
                else:
                    box('sill_%s_%d' % (side, i), (w - t / 2 - 0.05, u0 - 0.06, z0 - 0.08), (w + t / 2 + 0.05, u1 + 0.06, z0), 'stone_dark', 'wall_%s_up' % side)
                    box('pane_%s_%d' % (side, i), (w - 0.01, u0, z0), (w + 0.01, u1, z1), 'soot', 'wall_%s_up' % side)
    # gables; a round window in the west one; the bell-cote on top, its bell gone
    gable('W', 'ashlar_y')
    gable('E', 'ashlar_y')
    cyl('rose_w', (-X - t / 2 - 0.02, 0, 4.2), (-X + t / 2 + 0.02, 0, 4.2), 0.42, 'soot', 'wall_W_up', sides=10)
    cyl('rose_ring', (-X - t / 2 - 0.04, 0, 4.2), (-X - t / 2 - 0.01, 0, 4.2), 0.5, 'stone_dark', 'wall_W_up', sides=10)
    for s in (-1, 1):
        box('belcote_%d' % s, (-X - t / 2, s * 0.45 - 0.14, S['ridge'] - 0.1), (-X + t / 2, s * 0.45 + 0.14, S['ridge'] + 1.0), 'ashlar_y', 'wall_W_up')
    prism('belcote_roof', [(-0.7, S['ridge'] + 1.0), (0.7, S['ridge'] + 1.0), (0.0, S['ridge'] + 1.45)], 'x', -X - t / 2 - 0.05, -X + t / 2 + 0.05, 'stone_dark', 'wall_W_up')
    cyl('bell_beam', (-X, -0.35, S['ridge'] + 0.85), (-X, 0.35, S['ridge'] + 0.85), 0.04, 'beam', 'wall_W_up', sides=5)
    # the bell lies cracked in front of the door
    cyl('bell', (-X - 1.6, 1.1, 0.0), (-X - 1.55, 1.1, 0.62), 0.38, 'bronze', 'ext', sides=10, r1=0.18)
    box('bell_crack', (-X - 1.95, 1.05, 0.05), (-X - 1.6, 1.12, 0.5), 'soot', 'ext', rot=(0, 0.3, 0))
    K['obs'].append((-X - 2.0, 0.7, -X - 1.2, 1.5))
    # buttresses between the lancets (they fade with their wall)
    for side, yy in (('S', -Y), ('N', Y)):
        o = -1 if side == 'S' else 1
        for k, x in enumerate((-3.5, -1.2, 1.2, 3.5)):
            if side == breach and 0.3 < x < 3.0:
                continue
            split_box('buttress_%s_%d' % (side, k), (x, yy + o * (t / 2 + 0.25)), (0.25, 0.25, 0), 0.0, 'ashlar', side, 0.0, 2.6 - 0.4 * (k % 2))
            boxc('buttress_cap_%s_%d' % (side, k), (x, yy + o * (t / 2 + 0.2), 2.62 - 0.4 * (k % 2)), (0.27, 0.3, 0.06), 'stone_dark', 'wall_%s_up' % side,
                 rot=(o * 0.4, 0, 0))
            K['obs'].append((x - 0.28, yy + o * t / 2 - 0.02 if o > 0 else yy - t / 2 - 0.52, x + 0.28, yy + t / 2 + 0.52 if o > 0 else yy - t / 2 + 0.02))
    # what is left of the roof: rafters (some broken), purlins, and a patch of slates on the north slope
    R = S['ridge']
    for k in range(7):
        x = -X + 0.3 + k * (2 * X - 0.6) / 6
        for s in (-1, 1):
            if (k, s) in ((2, -1), (3, -1), (4, 1), (3, 1)) and not rio:
                continue
            if rio and (k, s) in ((1, 1), (5, -1), (4, -1)):
                continue
            broken = rnd.random() < 0.3
            y1 = s * (Y + 0.35) * (0.55 if broken else 1.0)
            z1 = R - (R - H) * abs(y1) / (Y + 0.1) - 0.05
            cyl('crafter_%d_%d' % (k, s), (x, 0.0, R - 0.05), (x, y1, z1), 0.06, 'beam', 'roof', sides=5)
    cyl('cridge', (-X + 0.1, 0.0, R - 0.02), (X - 0.1, 0.0, R - 0.02), 0.08, 'beam', 'roof', sides=6)
    slope = math.atan2(R - H, Y + 0.1)
    Ls = math.hypot(Y + 0.4, R - H)
    patch = (-X - 0.1, 0.4) if not rio else (-0.6, X + 0.1)
    ob = box('slates_n', (patch[0], -Ls / 2, -0.05), (patch[1], Ls / 2, 0.05), 'slate', 'roof', rot=(-slope, 0, 0))
    ob.location = ((patch[0] + patch[1]) / 2, (Y + 0.4) / 2, (R + H) / 2 + 0.05)
    if rio:
        ob = box('slates_s', (-X - 0.1, -Ls * 0.3, -0.05), (-1.6, Ls * 0.3, 0.05), 'slate', 'roof', rot=(slope, 0, 0))
        ob.location = ((-X - 0.1 - 1.6) / 2, -(Y + 0.4) * 0.7, H + (R - H) * 0.3 + 0.05)
    # crumbling wall tops: loose blocks along the heads of the walls, moss tufts
    for k in range(10):
        side = rnd.choice('SN')
        x = rnd.uniform(-X + 0.3, X - 0.3)
        if side == breach and 0.4 < x < 3.0:
            continue
        yy = -Y if side == 'S' else Y
        boxc('wtop_%d' % k, (x, yy, H + 0.12), (rnd.uniform(0.15, 0.35), t / 2 * 0.8, 0.12), 'ashlar', 'wall_%s_up' % side, rot=(0, 0, rnd.uniform(-0.15, 0.15)))
    # rubble out of the breach
    bo = -1 if breach == 'S' else 1
    for k in range(14):
        x = rnd.uniform(0.4, 3.0)
        d = rnd.uniform(-0.8, 1.6)
        s = rnd.uniform(0.15, 0.35)
        boxc('crubble_%d' % k, (x, bo * (Y + d), s * 0.5 + 0.05 * (1.6 - abs(d))), (s, s * 0.75, s * 0.5), 'ashlar', 'ext' if d > 0.3 else 'interior',
             rot=(0, 0, rnd.uniform(0, 3)))
    for k in range(3):
        blob('cheap_%d' % k, 'ext', (0.9 + k * 0.85, bo * (Y + 0.6), 0.0), (0.7, 0.55, 0.45), 90 + k, 'ashlar', n=16)
    K['obs'].append((0.4, bo * Y - 0.25 if bo > 0 else -Y - 1.4, 3.0, bo * Y + 1.4 if bo > 0 else -Y + 0.25))

    # ---- floor: cracked flags with grass in the joints
    box('cfloor', (-X + t / 2, -Y + t / 2, 0.0), (X - t / 2, Y - t / 2, FLOOR), 'flags', 'floor')
    box('cthreshold', (-X - t / 2, -0.65, 0.0), (-X + t / 2, 0.65, FLOOR + 0.02), 'stone_dark', 'floor')
    for k in range(10):
        tuft('cgrass_%d' % k, 'floor', (rnd.uniform(-X + 0.6, X - 0.6), rnd.uniform(-Y + 0.5, Y - 0.5), FLOOR), 50 + k, n=5, h=0.25)
    # ---- the altar at the east end: a stone block on a step, a torn cloth, candlesticks, a cross on the wall
    ax = X - t / 2
    box('astep', (ax - 1.5, -1.3, FLOOR), (ax, 1.3, 0.2), 'stone_dark', 'interior')
    box('altar', (ax - 1.05, -0.8, 0.2), (ax - 0.3, 0.8, 1.15), 'ashlar_y', 'interior')
    box('altar_top', (ax - 1.12, -0.88, 1.15), (ax - 0.23, 0.88, 1.25), 'stone_dark', 'interior')
    box('altar_cloth', (ax - 1.14, -0.5, 0.75), (ax - 0.25, 0.5, 1.27), 'wool_r', 'interior')
    box('altar_cloth_tear', (ax - 1.15, -0.1, 0.72), (ax - 1.13, 0.15, 0.95), 'wool_r', 'interior', rot=(0.3, 0, 0))
    for k, y in enumerate((-0.6, 0.6)):
        cyl('astick_%d' % k, (ax - 0.6, y, 1.25), (ax - 0.6, y, 1.5), 0.025, 'brass', 'interior', sides=5)
        candle('acandle_%d' % k, 'interior', ax - 0.6, y, 1.5, 0.12 if rio else 0.04, lit=rio)
    box('wcross_v', (ax - 0.04, -0.06, 1.6), (ax, 0.06, 2.9), 'wood', 'interior')
    box('wcross_h', (ax - 0.04, -0.4, 2.35), (ax, 0.4, 2.47), 'wood', 'interior')
    K['obs'].append((ax - 1.5, -1.3, ax, 1.3))
    # a toppled saint by the altar, head broken off
    cyl('saint_body', (ax - 1.9, 1.5, 0.22), (ax - 3.3, 1.15, 0.22), 0.22, 'robe', 'interior', sides=8, r1=0.16)
    rock('saint_head', (ax - 3.75, 0.7, 0.14), (0.12, 0.12, 0.13), 'robe', 'interior', seed=14, squash=1.0)
    box('saint_plinth', (ax - 1.0, 1.35, FLOOR), (ax - 0.4, 1.95, 0.7), 'stone_dark', 'interior')
    K['obs'].append((ax - 3.4, 0.98, ax - 1.85, 1.72))
    K['obs'].append((ax - 1.0, 1.34, ax - 0.4, 1.96))
    # pews: two rows of four, some broken or overturned; a fallen beam across them
    pews = []
    for k in range(4):
        x = -2.6 + k * 1.1
        for s in (-1, 1):
            y0, y1 = (s * 0.55, s * (Y - t / 2 - 0.3)) if s > 0 else (s * (Y - t / 2 - 0.3), s * 0.55)
            state = 'ok'
            r = rnd.random()
            if r < 0.22:
                state = 'over'
            elif r < 0.4:
                state = 'broken'
            if breach == ('S' if s < 0 else 'N') and 0.3 < x < 3.0:
                state = 'broken'
            if rio and k == 0:
                continue                       # by the river: the first pews burnt for firewood
            pews.append((x, y0, y1, state))
    for i, (x, y0, y1, state) in enumerate(pews):
        if state == 'over':
            box('pew_seat_%d' % i, (x - 0.2, y0, 0.0), (x + 0.2, y1, 0.08), 'wood', 'interior', rot=(0, 0, 0.12))
            box('pew_back_%d' % i, (x + 0.2, y0 + 0.1, 0.0), (x + 0.75, y1 - 0.1, 0.06), 'wood', 'interior', rot=(0, 0, 0.1))
            # (2026-12-28: no hitbox. The boards lie flat on the floor and the hero walks over them; it shut the nave)
            continue
        if state == 'broken':
            ym = (y0 + y1) / 2
            box('pew_seat_%d' % i, (x - 0.2, y0, 0.42), (x + 0.2, ym, 0.48), 'wood', 'interior')
            box('pew_seat2_%d' % i, (x - 0.2, ym, FLOOR), (x + 0.2, y1, 0.1), 'wood', 'interior', rot=(0.2, 0, 0))
        else:
            box('pew_seat_%d' % i, (x - 0.2, y0, 0.42), (x + 0.2, y1, 0.48), 'wood', 'interior')
            box('pew_back_%d' % i, (x + 0.16, y0, 0.48), (x + 0.22, y1, 0.95), 'wood', 'interior')
        for j, y in enumerate((y0 + 0.08, y1 - 0.08)):
            box('pew_leg_%d_%d' % (i, j), (x - 0.18, y - 0.04, FLOOR), (x + 0.18, y + 0.04, 0.42), 'wood', 'interior')
        K['obs'].append((x - 0.22, min(y0, y1), x + 0.24, max(y0, y1)))
    cyl('cfallen_beam', (-1.0, -Y + 0.4, 0.15), (1.6, 0.8, 1.0), 0.13, 'beam', 'interior', sides=6)
    # the font by the door, and a lectern on its side
    cyl('font_ped', (-X + 0.9, -1.6, FLOOR), (-X + 0.9, -1.6, 0.75), 0.12, 'stone_dark', 'interior', sides=8)
    cyl('font_bowl', (-X + 0.9, -1.6, 0.75), (-X + 0.9, -1.6, 0.98), 0.24, 'ashlar_y', 'interior', sides=8, r1=0.3)
    cyl('font_water', (-X + 0.9, -1.6, 0.94), (-X + 0.9, -1.6, 0.96), 0.24, 'soot', 'interior', sides=8)
    K['obs'].append((-X + 0.62, -1.88, -X + 1.18, -1.32))
    box('lectern', (ax - 2.4, -1.3, FLOOR), (ax - 1.9, -0.9, 0.2), 'wood', 'interior', rot=(0, 0, 0.6))
    cyl('lectern_post', (ax - 2.2, -1.1, 0.12), (ax - 2.9, -1.5, 0.15), 0.05, 'wood', 'interior', sides=6)
    # things to search
    if not rio:
        box('alms', (-X + 0.4, 1.4, FLOOR), (-X + 0.85, 1.85, 0.75), 'wood', 'interior')
        box('alms_band', (-X + 0.38, 1.38, 0.55), (-X + 0.87, 1.87, 0.62), 'iron', 'interior')
        K['obs'].append((-X + 0.38, 1.38, -X + 0.87, 1.87))
        K['search'].append(('Cepillo de limosnas', 'el cepillo', 'cajon', -X + 0.62, 1.62))
        box('vestry_chest', (ax - 1.2, -Y + t / 2 + 0.05, FLOOR), (ax - 0.35, -Y + t / 2 + 0.55, 0.6), 'wood', 'interior')
        box('vestry_lid', (ax - 1.22, -Y + t / 2 + 0.03, 0.6), (ax - 0.33, -Y + t / 2 + 0.57, 0.68), 'wood_light', 'interior')
        K['obs'].append((ax - 1.2, -Y + t / 2, ax - 0.35, -Y + t / 2 + 0.55))
        K['search'].append(('Arcón de la sacristía', 'el arcón', 'armario', ax - 0.78, -Y + t / 2 + 0.3))
    else:
        # travellers sleep in the nave: a fire ringed with stones (smoke out of the open roof), two bedrolls
        fx, fy = -1.9, 0.0
        fire_pit(fx, fy, r=0.4, seed=4)
        K['lights'].append(((fx, fy, 0.55), 3.6, (1.0, 0.6, 0.3), 0.9, 0.45))
        K['smoke'].append((fx, fy, 0.7))
        K['rest'] = (fx + 0.9, fy - 0.2)
        for k, (x, y, yaw) in enumerate(((fx - 0.5, 1.3, 0.2), (fx + 1.4, -1.3, -0.3))):
            boxc('broll_%d' % k, (x, y, FLOOR + 0.04), (0.42, 0.95, 0.04), 'wool' if k else 'pelt', 'interior', rot=(0, 0, yaw + math.pi / 2))
        barrel('rbarrel', -X + 0.55, 1.65, h=0.75, part='interior', search=('Barril', 'el barril', 'barril'))
        K['obs'].append((-X + 0.27, 1.37, -X + 0.83, 1.93))
        rock('rbasket', (ax - 2.2, 1.7, FLOOR + 0.18), (0.25, 0.25, 0.2), 'wicker', 'interior', seed=6, squash=1.0)
        K['search'].append(('Canasto', 'el canasto', 'canasto', ax - 2.2, 1.7))
        K['obs'].append((ax - 2.47, 1.43, ax - 1.93, 1.97))
    # the door leaf lies fallen outside, half on the threshold
    boxc('cdoor_fallen', (-X - 1.05, -0.2, 0.06), (0.95, 0.62, 0.05), 'boards', 'ext', rot=(0, 0, 0.25))

    graveyard(rio)
    K.update(name=S['name'], footprint=(-X + t / 2, -Y + t / 2, X - t / 2, Y - t / 2))
    K['walls'] = True


def headstone(name, x, y, kind, seed, tilt=0.0):
    rnd = random.Random(seed)
    P = 'ext'
    yaw = 0.0 if kind == 'round' else rnd.uniform(-0.12, 0.12)
    if kind == 'round':
        tilt = 0.0
    # the mound in front of the stone (south of it), with grass
    blob(name + '_mound', P, (x, y - 0.75, 0.0), (0.42, 0.85, 0.16), seed, 'mound', n=14, under=0.05)
    if kind == 'round':
        ob = boxc(name, (x, y, 0.38), (0.3, 0.08, 0.38), 'grave', P, rot=(tilt, 0, yaw))
        cyl(name + '_top', (x, y - 0.08, 0.76), (x, y + 0.08, 0.76), 0.3, 'grave', P, sides=10, roll=0.0)
        bpy.context.view_layer.update()
    elif kind == 'cross':
        boxc(name, (x, y, 0.5), (0.07, 0.07, 0.5), 'grave', P, rot=(tilt, 0, yaw))
        boxc(name + '_arm', (x, y, 0.72), (0.26, 0.07, 0.07), 'grave', P, rot=(tilt, 0, yaw))
    elif kind == 'wood':
        boxc(name, (x, y, 0.55), (0.04, 0.04, 0.55), 'wood', P, rot=(tilt * 1.5, 0.12, yaw))
        boxc(name + '_arm', (x, y, 0.82), (0.24, 0.035, 0.04), 'wood', P, rot=(tilt * 1.5, 0.12, yaw))
    elif kind == 'slab':
        boxc(name, (x, y, 0.3), (0.25, 0.09, 0.3), 'grave', P, rot=(tilt, 0, yaw))
    elif kind == 'fallen':
        boxc(name, (x, y - 0.3, 0.06), (0.28, 0.35, 0.06), 'grave', P, rot=(0, 0, yaw))
    if kind != 'fallen':
        K['obs'].append((x - 0.25, y - 0.12, x + 0.25, y + 0.12))


def graveyard(rio):
    """South of the chapel: a low drystone wall (fallen in places), a gate, rows of graves, an open grave, a calvary."""
    X, Y = S['X'], S['Y']
    rnd = random.Random(29 if not rio else 31)
    x0, x1 = (-4.6, 4.4) if not rio else (-4.6, 0.6)
    y0, y1 = (-9.9, -3.6) if not rio else (-7.4, -3.6)
    # the wall: south and the two ends, with gaps where it fell; a gate in the west end
    def wall_run(a, b, horizontal, at, name):
        n = int(abs(b - a) / 0.5)
        for k in range(n):
            if rnd.random() < 0.15:
                continue
            u = a + (k + 0.5) * (b - a) / n
            h = rnd.uniform(0.35, 0.65)
            c = (u, at, h / 2) if horizontal else (at, u, h / 2)
            boxc('%s_%d' % (name, k), c, (0.28, 0.2, h / 2) if horizontal else (0.2, 0.28, h / 2), 'stone', 'ext', rot=(0, 0, rnd.uniform(-0.12, 0.12)))
    wall_run(x0, x1, True, y0, 'gwall_s')
    wall_run(y0, y1 - 1.0, False, x1, 'gwall_e')
    wall_run(y0, y0 + (y1 - y0) * 0.35, False, x0, 'gwall_w0')
    wall_run(y0 + (y1 - y0) * 0.6, y1, False, x0, 'gwall_w1')
    K['obs'] += [(x0, y0 - 0.22, x1, y0 + 0.22), (x1 - 0.22, y0, x1 + 0.22, y1 - 1.0)]
    K['obs'] += [(x0 - 0.22, y0, x0 + 0.22, y0 + (y1 - y0) * 0.35), (x0 - 0.22, y0 + (y1 - y0) * 0.6, x0 + 0.22, y1)]
    # the gate: two posts and a rusted iron leaf hanging open
    gy0, gy1 = y0 + (y1 - y0) * 0.35, y0 + (y1 - y0) * 0.6
    for k, y in enumerate((gy0, gy1)):
        boxc('gpost_%d' % k, (x0, y, 0.55), (0.16, 0.16, 0.55), 'stone_dark', 'ext')
    for k in range(6):
        u = k / 5
        cyl('gbar_%d' % k, (x0 - 0.8 * u * 0.7, gy1 - 0.8 * u * 0.7, 0.05), (x0 - 0.8 * u * 0.7, gy1 - 0.8 * u * 0.7, 0.95), 0.015, 'rust', 'ext', sides=4)
    cyl('gbar_top', (x0, gy1, 0.92), (x0 - 0.56, gy1 - 0.56, 0.92), 0.02, 'rust', 'ext', sides=4)
    cyl('gbar_bot', (x0, gy1, 0.12), (x0 - 0.56, gy1 - 0.56, 0.12), 0.02, 'rust', 'ext', sides=4)
    # rows of graves, stones to the north of their mounds; the camera sees them face on
    kinds = ['round', 'cross', 'wood', 'slab', 'round', 'wood', 'fallen', 'cross', 'slab', 'wood', 'round', 'wood']
    rows = [y1 - 0.45, y1 - 2.45] if not rio else [y1 - 0.45]
    if not rio:
        rows.append(y1 - 4.45)
    k = 0
    open_grave = None
    for r, yy in enumerate(rows):
        xs = [x0 + 0.9 + j * 1.15 for j in range(int((x1 - x0 - 1.0) / 1.15))]
        for j, xx in enumerate(xs):
            if yy - 1.5 < y0:
                break
            if r == 1 and j == 3 and not rio:
                open_grave = (xx, yy)
                continue
            if r == 1 and j == 4 and not rio:
                continue                       # room for the calvary
            if rnd.random() < 0.12:
                continue
            tilt = rnd.uniform(-0.18, 0.18) if rnd.random() < 0.5 else 0.0
            headstone('grave_%d' % k, xx + rnd.uniform(-0.12, 0.12), yy, kinds[k % len(kinds)], 300 + k, tilt)
            k += 1
    if rio:
        # by the river only a few graves and an open one, freshly dug
        open_grave = (x0 + 2.6, y1 - 1.9)
    if open_grave:
        gx, gy = open_grave
        box('ograve_pit', (gx - 0.4, gy - 1.6, 0.0), (gx + 0.4, gy - 0.2, 0.012), 'soot', 'ext')
        for s in (-1, 1):
            box('ograve_lip_%d' % s, (gx + s * 0.4 - 0.05, gy - 1.6, 0.0), (gx + s * 0.4 + 0.05, gy - 0.2, 0.05), 'mound', 'ext')
        blob('ograve_heap', 'ext', (gx - 0.95, gy - 0.9, 0.0), (0.45, 0.75, 0.4), 77, 'mound', n=16, under=0.05)
        cyl('shovel_handle', (gx - 0.95, gy - 0.6, 0.3), (gx - 1.1, gy - 0.5, 1.2), 0.025, 'wood', 'ext', sides=4)
        boxc('shovel_blade', (gx - 0.93, gy - 0.61, 0.2), (0.11, 0.015, 0.14), 'rust', 'ext', rot=(0, -0.15, 0))
        headstone('ograve_stone', gx, gy, 'wood', 999, 0.15)
        K['obs'].append((gx - 1.4, gy - 1.65, gx - 0.5, gy - 0.15))
    if not rio:
        # the calvary: a tall stone cross on three steps
        cx, cy = x0 + 0.9 + 4 * 1.15 + 0.3, y1 - 2.6
        for k in range(3):
            w = 0.75 - k * 0.2
            box('calv_step_%d' % k, (cx - w, cy - w, k * 0.18), (cx + w, cy + w, (k + 1) * 0.18), 'stone_dark', 'ext')
        boxc('calv_shaft', (cx, cy, 0.54 + 1.0), (0.11, 0.11, 1.0), 'grave', 'ext')
        boxc('calv_arm', (cx, cy, 2.05), (0.5, 0.11, 0.11), 'grave', 'ext')
        K['obs'].append((cx - 0.75, cy - 0.75, cx + 0.75, cy + 0.75))
    else:
        # a lantern on a post at the gate, lit: the travellers keep it
        cyl('glant_post', (x0 + 0.4, gy0 - 0.3, 0.0), (x0 + 0.4, gy0 - 0.3, 1.6), 0.04, 'wood', 'ext', sides=5)
        box('glant', (x0 + 0.33, gy0 - 0.37, 1.35), (x0 + 0.47, gy0 - 0.23, 1.55), 'iron', 'ext')
        box('glant_light', (x0 + 0.355, gy0 - 0.345, 1.38), (x0 + 0.445, gy0 - 0.255, 1.5), 'flame', 'glow')
        K['lights'].append(((x0 + 0.4, gy0 - 0.3, 1.45), 2.4, (1.0, 0.7, 0.4), 0.6, 0.2))
        K['obs'].append((x0 + 0.3, gy0 - 0.4, x0 + 0.5, gy0 - 0.2))
    # grass on the mounds and along the wall
    for j in range(16):
        tuft('gtuft_%d' % j, 'ext', (rnd.uniform(x0 + 0.3, x1 - 0.3), rnd.uniform(y0 + 0.3, y1 - 0.2), 0.0), 200 + j, n=6, h=0.35)


# ================================================================================================= common

KINDS = {'campamento': campamento, 'torre': torre, 'capilla': lambda: capilla('capilla'), 'capilla_rio': lambda: capilla('capilla_rio')}


def build_all(kind):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    S.clear()
    OBS.clear()
    SEARCH.clear()
    EXTRA_PARTS.clear()
    K.clear()
    K.update(obs=OBS, search=SEARCH, lights=[], smoke=[], bubbles=[], occupant=None, rest=None, walls=False)
    S.update(X=1.0, Y=1.0, t=0.2, H=2.5, ridge=3.0, door=(9.0, 9.0), style=kind)
    mats()
    mats_extra()
    KINDS[kind]()
    PARTS.clear()
    PARTS.update({k: dict(v) for k, v in BASE_PARTS.items()})
    for side in 'SNEW':
        n = {'S': (0, -1, 0), 'N': (0, 1, 0), 'E': (1, 0, 0), 'W': (-1, 0, 0)}[side]
        PARTS['wall_%s_up' % side] = {'group': 'cabin', 'role': 'cut', 'normal': n}
        PARTS['wall_%s_base' % side] = {'group': 'cabin', 'role': 'static'}
    used = set(ob['part'] for ob in PIECES)
    for k in list(PARTS.keys()):
        if k not in used:
            PARTS.pop(k)
    bpy.context.view_layer.update()
    return len(PIECES)


def ground():
    pmat('ground_ao', 'flat', ['3d332b', '3d332b', '3d332b'])
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = 'ground_ao'
    g.data.materials.append(MATS['ground_ao'])
    if K.get('name') == 'CampamentoMedico':
        # the river: no ground east of the bank
        g.location.x = -20 + 0.7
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
    anchors = {}
    if K.get('occupant'):
        anchors['occupant'] = U(K['occupant'][0], K['occupant'][1], 0)
        anchors['occupantGroup'] = 'cabin'
    if K.get('rest'):
        anchors['rest'] = U(K['rest'][0], K['rest'][1], 0)
    if anchors:
        info['anchors'] = anchors
    if K['smoke']:
        info['smoke'] = [U(*p) for p in K['smoke']]
    if K['bubbles']:
        info['bubbles'] = [{'pos': U(*p), 'radius': r} for (p, r) in K['bubbles']]
    return info
