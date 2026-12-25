# Barro y Bruma - what the second jump changes in the chapter-one map (2026-12-24, claude/capitulo-1-logica.md,
# "Lo que cambia en el segundo salto"). Real metres, scaled 1.4 in Unity like the other buildings.
#   'pira'      PiraPeste: the plague pyre in the fields north of Cenizal. A crib of charred logs burning, three
#               shrouded dead on top, a handcart with one more waiting, a pitchfork, firewood and a scorched patch.
#   'revuelto'  CampamentoMedicoRevuelto: the doctor's camp after he fled (Stage4, medico_huyo). The same camp as
#               ruinas_build.campamento(), turned over: the table on its side, the glassware broken on the ground, the
#               cauldron and the tripod down, the chest open and empty, the cages open, papers everywhere, the fire low.
#   'cruz'      CruzPeste: a red cross daubed on a wall beside the door of a house the plague closed.
# Exec edificio_kit.py, refugios_build.py and ruinas_build.py first (their helpers and build_all), then this file:
#   build_all(kind); unwrap(PIECES); bake([pieces], size, atlas); export(json, meta(), PARTS)
import math, random
from mathutils import Vector


def mats_salto2():
    pmat('char_log', 'logs', ['141210', '141210', '2a2420', '3d332b', '594a3c'], scale=1.0, grime=0.5)
    pmat('ash', 'dirt', ['141210', '2a2420', '3f3e3b', '6e6c66'], scale=2.0)
    pmat('shroud', 'noise', ['9a968c', 'c4bfb2', 'c4bfb2', 'e6e2d4'], scale=3.0, grime=0.35)
    pmat('shroud_burnt', 'noise', ['2a2420', '6e6c66', '9a968c', 'c4bfb2'], scale=4.0, grime=0.6)
    pmat('paint', 'noise', ['6b2a24', '8f4a36', 'b24a36', 'b24a36'], scale=7.0)
    pmat('muck', 'flat', ['4e4b34', '6f6a45', '4e4b34'])
    pmat('rag_red', 'noise', ['3e1a18', '6b2a24', '8f4a36'], scale=5.0)
    # the pyre's tongues: red-orange with a pale edge (the plain 'flame' read as peach from the camera)
    pmat('fire', 'noise', ['8f4a36', 'b24a36', 'b24a36', 'd2ac88'], scale=6.0, glow=True)


def _flat_blob(name, part, cx, cy, r, seed, mat, n=14, z=0.008, jag=0.3):
    """A flat irregular patch on the ground (ash, a spilled puddle)."""
    rnd = random.Random(seed)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r * (1.0 + rnd.uniform(-jag, jag))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.8))
    verts = [(x, y, 0.0) for x, y in pts] + [(x, y, z) for x, y in pts]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    for i in range(n):
        faces.append([i, (i + 1) % n, n + (i + 1) % n, n + i])
    return mesh(name, verts, faces, mat, part)


def _body(name, part, x0, y, z, length, yaw, mat, seed):
    """A shrouded body lying down: legs, torso and head wrapped in one cloth, tied with rope at the neck, waist and
    ankles. x0 is where the feet are; it lies along `yaw` (radians from +x)."""
    rnd = random.Random(seed)
    ux, uy = math.cos(yaw), math.sin(yaw)
    def at(t, up=0.0):
        return (x0 + ux * t, y + uy * t, z + up)
    L = length
    cyl(name + '_legs', at(0.0, 0.1), at(L * 0.48, 0.12), 0.1, mat, part, sides=8, r1=0.14)
    rock(name + '_torso', at(L * 0.66, 0.14), (0.26 * abs(ux) + 0.19 * abs(uy), 0.26 * abs(uy) + 0.19 * abs(ux), 0.15), mat, part,
         seed=seed, squash=1.0)
    rock(name + '_head', at(L * 0.92, 0.13), (0.12, 0.12, 0.11), mat, part, seed=seed + 1, squash=1.0)
    for k, t in enumerate((0.06, 0.45, 0.82)):
        cyl('%s_tie%d' % (name, k), at(L * t - 0.025, 0.12), at(L * t + 0.025, 0.12), 0.13 if k != 2 else 0.11, 'rope', part, sides=8)
    # a fold of cloth trailing off one side
    boxc(name + '_fold', at(L * 0.6, 0.06), (0.18, 0.02, 0.05), mat, part, rot=(0.3, 0.0, yaw + rnd.uniform(-0.4, 0.4)))


def _flame(name, x, y, z, h, w, lean=0.0, yaw=0.0, mat='flame'):
    """A tongue of fire: a thin four-sided spike, wide at the foot (pale flame, or red-orange like the embers)."""
    tip = (x + math.cos(yaw) * lean, y + math.sin(yaw) * lean, z + h)
    cyl(name, (x, y, z), tip, w, mat, 'glow', sides=4, r1=0.006, roll=0.4)


def pira():
    rnd = random.Random(260)
    P = 'ext'
    # ---- the scorched patch: ash in a wide ring, darker towards the middle
    _flat_blob('pira_ash_out', 'floor', 0.1, 0.0, 2.6, 1, 'ash', n=18, z=0.01, jag=0.25)
    _flat_blob('pira_ash_in', 'floor', 0.0, 0.05, 1.6, 2, 'soot', n=14, z=0.02, jag=0.2)
    # ---- the crib: five layers of logs, crossing, the ends charred and split
    W, D = 1.15, 0.78            # half sizes of the crib
    r = 0.095
    z = 0.06
    for layer in range(7):
        along_x = layer % 2 == 0
        n = 4 if along_x else 5
        for i in range(n):
            t = -1.0 + 2.0 * (i + 0.5) / n
            j = rnd.uniform(-0.06, 0.06)
            if along_x:
                y = t * (D - r) + j
                p0, p1 = (-W - rnd.uniform(0.05, 0.25), y, z + r), (W + rnd.uniform(0.05, 0.25), y + rnd.uniform(-0.08, 0.08), z + r)
            else:
                x = t * (W - r) + j
                p0, p1 = (x, -D - rnd.uniform(0.05, 0.2), z + r), (x + rnd.uniform(-0.08, 0.08), D + rnd.uniform(0.05, 0.2), z + r)
            cyl('pira_log_%d_%d' % (layer, i), p0, p1, r * rnd.uniform(0.85, 1.15), 'char_log', P, sides=7, roll=rnd.uniform(0, 1))
        z += 2 * r * 0.92
    top = z + 0.02
    # brushwood stuffed under the bottom layer, glowing
    for k in range(9):
        a = rnd.uniform(0, 2 * math.pi)
        x, y = rnd.uniform(-W + 0.2, W - 0.2), rnd.uniform(-D + 0.15, D - 0.15)
        box('pira_ember_%d' % k, (x - 0.16, y - 0.1, 0.02), (x + 0.16, y + 0.1, 0.12), 'ember', 'glow', rot=(0, 0, a))
    # ---- the dead on top: three bodies in shrouds, the one nearest the fire half burnt
    for k, (y, mat) in enumerate(((-0.42, 'shroud_burnt'), (0.02, 'shroud'), (0.44, 'shroud'))):
        _body('pira_body%d' % k, P, -0.95 + rnd.uniform(-0.05, 0.05), y, top, 1.85, rnd.uniform(-0.05, 0.05), mat, 30 + k)
    # ---- the fire: tongues out of the gaps of the crib on every side, tallest at the front corners, and a few
    # licking up between the bodies
    for k in range(16):
        side = k % 4
        if side == 0:
            x, y = rnd.uniform(-W, W), -D - 0.02
        elif side == 1:
            x, y = W + 0.02, rnd.uniform(-D, D)
        elif side == 2:
            x, y = -W - 0.02, rnd.uniform(-D, D)
        else:
            x, y = rnd.uniform(-W * 0.8, W * 0.8), D * rnd.uniform(-0.6, 0.6)
        zf = rnd.uniform(0.05, 0.4) if side != 3 else top - 0.05
        _flame('pira_flame_%d' % k, x, y, zf, rnd.uniform(0.35, 0.75) if side != 3 else rnd.uniform(0.3, 0.55),
               rnd.uniform(0.07, 0.12), lean=rnd.uniform(-0.12, 0.12), yaw=rnd.uniform(0, 3.14), mat='flame' if k % 4 == 1 else 'fire')
    for k, (x, y) in enumerate(((-W + 0.05, -D + 0.05), (W - 0.1, -D + 0.1))):
        _flame('pira_flame_big_%d' % k, x, y, 0.1, 1.05, 0.17, lean=0.1, yaw=1.2, mat='fire')
        _flame('pira_flame_big2_%d' % k, x + 0.1, y - 0.03, 0.1, 0.6, 0.09, lean=-0.08, yaw=0.3)
    K['lights'].append(((0.0, -0.2, 0.9), 6.0, (1.0, 0.55, 0.25), 1.15, 0.55))
    K['lights'].append(((0.0, 0.3, 1.6), 3.5, (1.0, 0.7, 0.4), 0.6, 0.4))
    for p in ((0.0, 0.05, top + 0.4), (-0.6, -0.15, top + 0.3), (0.55, 0.25, top + 0.3)):
        K['smoke'].append(p)
    K['obs'].append((-W - 0.2, -D - 0.2, W + 0.2, D + 0.2))

    # ---- the handcart east of the pyre, with one more body waiting, tipped forward onto its legs
    cx, cy = W + 1.55, -0.35
    tilt = 0.18
    box('cart_bed', (cx - 0.55, cy - 0.38, 0.42), (cx + 0.55, cy + 0.38, 0.48), 'boards_f', P, rot=(0, tilt, 0))
    for s in (-1, 1):
        box('cart_side_%d' % s, (cx - 0.55, cy + s * 0.38 - 0.02, 0.46), (cx + 0.55, cy + s * 0.38 + 0.02, 0.66), 'boards', P, rot=(0, tilt, 0))
        cyl('cart_wheel_%d' % s, (cx + 0.15, cy + s * 0.47, 0.34), (cx + 0.15, cy + s * 0.52, 0.34), 0.34, 'wood', P, sides=12)
        cyl('cart_hub_%d' % s, (cx + 0.15, cy + s * 0.43, 0.34), (cx + 0.15, cy + s * 0.56, 0.34), 0.06, 'iron', P, sides=6)
        cyl('cart_handle_%d' % s, (cx - 0.5, cy + s * 0.3, 0.55), (cx - 1.25, cy + s * 0.32, 0.38), 0.03, 'wood', P, sides=5)
        cyl('cart_leg_%d' % s, (cx - 0.4, cy + s * 0.3, 0.45), (cx - 0.45, cy + s * 0.3, 0.0), 0.03, 'wood', P, sides=4)
    _body('cart_body', P, cx - 0.62, cy + 0.02, 0.5, 1.5, 0.0, 'shroud', 40)
    K['obs'].append((cx - 1.3, cy - 0.6, cx + 0.6, cy + 0.6))
    # a pitchfork leaning on the cart
    cyl('fork_shaft', (cx + 0.55, cy - 0.55, 0.0), (cx + 0.2, cy - 0.45, 1.45), 0.022, 'wood', P, sides=5)
    for k in range(3):
        cyl('fork_tine_%d' % k, (cx + 0.2 + (k - 1) * 0.045, cy - 0.45, 1.42), (cx + 0.16 + (k - 1) * 0.05, cy - 0.44, 1.7), 0.008, 'iron', P, sides=3)
    cyl('fork_cross', (cx + 0.12, cy - 0.45, 1.43), (cx + 0.28, cy - 0.45, 1.43), 0.012, 'iron', P, sides=3)

    # ---- firewood stacked west of the pyre, a split log and an axe in the block
    wx, wy = -W - 1.3, 0.5
    for row in range(3):
        for i in range(4 - row):
            y = wy - 0.45 + 0.24 * i + 0.12 * row
            cyl('wood_%d_%d' % (row, i), (wx - 0.4, y, 0.11 + row * 0.19), (wx + 0.4, y + rnd.uniform(-0.04, 0.04), 0.11 + row * 0.19),
                0.1, 'logs', P, sides=7, roll=rnd.uniform(0, 1))
    K['obs'].append((wx - 0.45, wy - 0.6, wx + 0.45, wy + 0.45))
    cyl('block', (wx + 0.2, wy - 1.1, 0.0), (wx + 0.2, wy - 1.1, 0.42), 0.22, 'logs', P, sides=9)
    cyl('axe_haft', (wx + 0.2, wy - 1.12, 0.42), (wx + 0.55, wy - 1.25, 0.95), 0.022, 'wood', P, sides=5)
    box('axe_head', (wx + 0.08, wy - 1.16, 0.4), (wx + 0.3, wy - 1.08, 0.5), 'iron', P, rot=(0, 0.5, -0.3))
    K['obs'].append((wx - 0.05, wy - 1.35, wx + 0.45, wy - 0.85))

    # ---- the plague mark: a stake south-west with a red rag tied on it, and a shovel stuck in the ash
    sx, sy = -W - 0.6, -D - 1.2
    cyl('stake', (sx, sy, -0.05), (sx + 0.05, sy, 1.75), 0.04, 'wood', P, sides=5)
    box('stake_rag', (sx + 0.02, sy - 0.02, 1.25), (sx + 0.06, sy + 0.02, 1.65), 'rag_red', P, rot=(0, 0.0, 0.3))
    box('stake_rag2', (sx + 0.05, sy - 0.1, 1.28), (sx + 0.08, sy - 0.02, 1.62), 'rag_red', P, rot=(0.2, 0.0, 0.9))
    cyl('shovel_haft', (W + 0.5, D + 0.7, 0.25), (W + 0.6, D + 0.85, 1.3), 0.022, 'wood', P, sides=5)
    box('shovel_blade', (W + 0.38, D + 0.66, 0.0), (W + 0.62, D + 0.72, 0.3), 'iron', P, rot=(0.15, 0.0, 0.3))
    # bones and a skull that fell out of the fire
    cyl('pbone_a', (-0.4, -D - 0.45, 0.04), (-0.05, -D - 0.6, 0.04), 0.025, 'bone', P, sides=5)
    rock('pskull', (0.35, -D - 0.5, 0.07), (0.08, 0.1, 0.08), 'bone', P, seed=9, squash=1.0)
    for s in (-1, 1):
        box('pskull_eye_%d' % s, (0.35 + s * 0.035 - 0.015, -D - 0.6, 0.07), (0.35 + s * 0.035 + 0.015, -D - 0.58, 0.1), 'soot', P)
    K.update(name='PiraPeste', footprint=(-W, -D, W, D))


# ------------------------------------------------------------------------------------------------ the camp turned over

DROP = ('atable_', 'brazier', 'alem_', 'vrack', 'vial_', 'mortar', 'pestle', 'scale_', 'abook_', 'askull', 'acandle',
        'leech_', 'tlantern', 'cpit_flame', 'cauldron', 'ctri_', 'cchain', 'mstand', 'mask_', 'tbook_', 'mchest_lid',
        'crow_', 'rat_', 'paper_', 'crate_bottle_', 'astool', 'dline_', 'drat_', 'drag_', 'dherb_', 'broken_flask')


def revuelto():
    campamento()
    for ob in list(PIECES):
        if ob.name.startswith(DROP):
            PIECES.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
    rnd = random.Random(2181)
    P = 'ext'
    # lights: only the fire, low; no bubbles (the cauldron is down); the smoke stays, lower
    K['lights'][:] = [((-1.9, -0.75, 0.25), 2.2, (1.0, 0.5, 0.25), 0.45, 0.25)]
    K['bubbles'][:] = []
    K['smoke'][:] = [(-1.9, -0.75, 0.3)]

    # ---- the alchemist's table on its side, its top facing the camera, the trestles kicked over
    ax0, ay0, ax1, ay1 = -1.55, 0.35, 0.05, 1.05
    boxc('rtable_top', ((ax0 + ax1) / 2, ay0 + 0.05, 0.36), (0.8, 0.04, 0.36), 'wood_light', P, rot=(0.12, 0.0, 0.08))
    for k, (x, y, yaw) in enumerate(((ax0 + 0.2, ay1 + 0.1, 0.4), (ax1 - 0.1, ay1 + 0.25, -0.7), (ax0 - 0.3, ay0 + 0.5, 1.9))):
        cyl('rtable_leg_%d' % k, (x, y, 0.035), (x + 0.75 * math.cos(yaw), y + 0.75 * math.sin(yaw), 0.035), 0.035, 'wood', P, sides=5)
    cyl('rtable_leg_up', (ax1 - 0.2, ay0 + 0.2, 0.0), (ax1 - 0.1, ay0 + 0.45, 0.72), 0.035, 'wood', P, sides=5)
    # what was on it, broken on the ground south of the table
    for k in range(16):
        x, y = rnd.uniform(ax0 - 0.4, ax1 + 0.4), rnd.uniform(ay0 - 1.1, ay0 - 0.15)
        mat = 'glass_v' if k % 7 == 0 else ('glass_g' if k % 9 == 4 else 'glass')
        boxc('rshard_%d' % k, (x, y, 0.012), (rnd.uniform(0.02, 0.05), rnd.uniform(0.015, 0.04), 0.01), mat, P, rot=(0, 0, rnd.uniform(0, 3)))
    _flat_blob('rspill_v', 'floor', ax0 + 1.0, ay0 - 0.6, 0.28, 5, 'glass_v', n=10, z=0.006, jag=0.4)
    rock('ralem_flask', (ax0 + 0.2, ay0 - 0.55, 0.06), (0.12, 0.12, 0.11), 'glass_g', P, seed=7, squash=0.55)
    cyl('ralem_pipe', (ax0 + 0.35, ay0 - 0.5, 0.02), (ax0 + 0.8, ay0 - 0.75, 0.02), 0.012, 'glass', P, sides=4)
    cyl('rbrazier', (ax0 - 0.25, ay0 - 0.35, 0.12), (ax0 - 0.05, ay0 - 0.55, 0.12), 0.11, 'iron', P, sides=8, r1=0.13)
    _flat_blob('rcoals', 'floor', ax0 - 0.35, ay0 - 0.75, 0.2, 6, 'soot', n=9, z=0.025, jag=0.4)
    boxc('rvrack', (ax1 - 0.3, ay0 - 0.4, 0.04), (0.22, 0.06, 0.03), 'wood', P, rot=(0, 0, 0.5))
    for k in range(3):
        cyl('rvial_%d' % k, (ax1 - 0.6 + k * 0.18, ay0 - 0.8 - k * 0.06, 0.02), (ax1 - 0.45 + k * 0.18, ay0 - 0.86 - k * 0.06, 0.02),
            0.018, ('glass_v', 'glass', 'glass')[k], P, sides=5)
    cyl('rmortar', (ax0 + 0.6, ay0 - 0.95, 0.08), (ax0 + 0.72, ay0 - 0.88, 0.08), 0.08, 'stone', P, sides=8, r1=0.06)
    cyl('rscale_beam', (ax1 + 0.1, ay0 - 0.95, 0.01), (ax1 + 0.4, ay0 - 1.05, 0.01), 0.008, 'brass', P, sides=4)
    cyl('rscale_pan', (ax1 + 0.5, ay0 - 0.7, 0.0), (ax1 + 0.5, ay0 - 0.7, 0.02), 0.05, 'brass', P, sides=8)
    # the open book face down, its pages torn out and scattered over the camp (some into the tent, some to the water)
    boxc('rbook', (ax0 + 0.95, ay0 - 1.25, 0.02), (0.22, 0.16, 0.02), 'book', P, rot=(0, 0, 0.7))
    for k in range(14):
        x, y = rnd.uniform(-4.6, 0.4), rnd.uniform(-2.2, 2.6)
        boxc('rpage_%d' % k, (x, y, 0.012), (0.1, 0.13, 0.004), 'paper', 'floor', rot=(0, 0, rnd.uniform(0, 3)))
    rock('rskull', (-1.15, -1.55, 0.08), (0.08, 0.1, 0.08), 'bone', P, seed=9, squash=1.0)

    # ---- the fire: the tripod fallen across it, the cauldron on its side, the brew spilled out
    fx, fy = -1.9, -0.75
    for k, (a, l) in enumerate(((0.3, 1.25), (2.6, 1.2), (4.4, 1.1))):
        cyl('rtri_%d' % k, (fx + 0.15 * math.cos(a), fy + 0.15 * math.sin(a), 0.1), (fx + l * math.cos(a + 0.4), fy + l * math.sin(a + 0.4), 0.04),
            0.03, 'wood', P, sides=5)
    cyl('rcauldron', (fx + 0.55, fy - 0.45, 0.24), (fx + 0.85, fy - 0.62, 0.22), 0.26, 'iron', P, sides=10, r1=0.22)
    _flat_blob('rbrew', 'floor', fx + 1.05, fy - 0.8, 0.45, 8, 'muck', n=12, z=0.008, jag=0.35)
    chain('rchain', P, (fx + 0.4, fy - 0.2, 0.03), (fx + 0.9, fy + 0.1, 0.03), links=4, r=0.01, sag=0.0)

    # ---- the tent: the spare mask knocked off its stand, the lantern down, the chest open and empty (he took the
    # books), the cot stripped
    tx0, tx1, ty0, ty1 = -4.9, -2.3, 0.4, 3.2
    mx, my = tx1 - 0.45, ty0 + 0.45
    cyl('rmstand', (mx + 0.1, my - 0.1, 0.03), (mx - 0.9, my + 0.4, 0.03), 0.025, 'wood', 'interior', sides=5)
    rock('rmask_head', (mx - 0.95, my + 0.45, 0.14), (0.14, 0.15, 0.13), 'mask', 'interior', seed=5, squash=1.0)
    cyl('rmask_beak', (mx - 0.95, my + 0.35, 0.14), (mx - 0.7, my + 0.05, 0.08), 0.07, 'leather', 'interior', sides=6, r1=0.012)
    cyl('rlantern', (-3.4, 1.4, 0.07), (-3.3, 1.6, 0.07), 0.07, 'iron', 'interior', sides=6)
    ch = (tx1 - 0.95, ty1 - 0.75)
    # the lid thrown back on its hinges, standing up behind the chest
    box('rmchest_lid', (ch[0] - 0.02, ch[1] + 0.45, 0.48), (ch[0] + 0.77, ch[1] + 0.53, 1.25), 'leather', 'interior', rot=(-0.25, 0, 0))
    box('rmchest_dark', (ch[0] + 0.04, ch[1] + 0.04, 0.46), (ch[0] + 0.71, ch[1] + 0.41, 0.48), 'soot', 'interior')
    boxc('rcandle', (-3.0, 0.9, 0.03), (0.07, 0.025, 0.025), 'candle', 'interior', rot=(0, 0, 0.5))

    # ---- the cages: the crow's hanging open and empty, the rats' crate on its side, the big one as it was
    gx, gy = -3.4, -1.2
    cage('rcrow_cage', P, gx + 0.3, gy + 0.7, 1.15, 0.4, 0.4, 0.46, bars=0.012, door_open=True, mat='wicker')
    rx, ry = gx + 0.15, gy - 0.6
    boxc('rrat_crate', (rx + 0.1, ry - 0.05, 0.25), (0.25, 0.28, 0.25), 'boards', P, rot=(1.45, 0, 0.3))
    cage('rrat_cage', P, rx - 0.55, ry - 0.55, 0.0, 0.4, 0.34, 0.3, bars=0.01, door_open=True)

    # ---- the drying line cut: it hangs from the tent pole to the ground, the herbs trodden into the mud
    lp0 = Vector((-3.6, 0.32, 1.9))
    prev = lp0
    for k in range(1, 6):
        t = k / 5
        q = Vector((-3.6 + 0.6 * t, 0.32 - 0.9 * t, max(0.02, 1.9 * (1 - t) ** 1.6)))
        cyl('rdline_%d' % k, prev, q, 0.007, 'rope', P, sides=3)
        prev = q
    for k in range(6):
        x, y = rnd.uniform(-3.0, -0.8), rnd.uniform(-2.0, -0.9)
        for j in range(3):
            cyl('rherb_%d_%d' % (k, j), (x, y, 0.012), (x + 0.2 * math.cos(j + k), y + 0.2 * math.sin(j + k), 0.012), 0.01, 'grass', P, sides=3)
    K['name'] = 'CampamentoMedicoRevuelto'


# ------------------------------------------------------------------------------------------------ the plague cross

def cruz():
    """A cross daubed in red on a wall, facing south (-y, the camera), the brush strokes uneven, with drips. The
    building's origin is where it meets the wall at ground level."""
    rnd = random.Random(31)
    P = 'ext'
    y0, y1 = -0.012, 0.0
    # (2026-12-24) lower than the first try: on the stone house the eave hid the top of the cross
    zb, zt = 0.5, 1.32             # bottom and top of the upright
    xa, za = 0.27, 1.08            # half width and height of the arm
    t = 0.07                       # half thickness of a stroke
    # the upright in three strokes, a little crooked
    for k in range(3):
        z0 = zb + (zt - zb) * k / 3
        z1 = zb + (zt - zb) * (k + 1) / 3 + 0.02
        dx = rnd.uniform(-0.015, 0.015)
        box('cruz_up_%d' % k, (-t + dx, y0, z0), (t + dx, y1, z1), 'paint', P, rot=(0, rnd.uniform(-0.04, 0.04), 0))
    for k in range(2):
        x0 = -xa + xa * k
        box('cruz_arm_%d' % k, (x0, y0 - 0.001, za - t + rnd.uniform(-0.01, 0.01)), (x0 + xa + 0.02, y1, za + t), 'paint', P,
            rot=(0, rnd.uniform(-0.05, 0.05), 0))
    # drips under the arm ends and the foot, and a spatter
    for k, (x, z, l) in enumerate(((-xa + 0.05, za - t, 0.16), (xa - 0.06, za - t, 0.24), (0.02, zb, 0.2), (-0.03, za - t, 0.1))):
        box('cruz_drip_%d' % k, (x - 0.012, y0, z - l), (x + 0.012, y1, z), 'paint', P)
    for k in range(5):
        x, z = rnd.uniform(-0.35, 0.35), rnd.uniform(zb, zt)
        box('cruz_dot_%d' % k, (x - 0.015, y0, z - 0.015), (x + 0.015, y1, z + 0.015), 'paint', P)
    K.update(name='CruzPeste', footprint=(-0.35, -0.05, 0.35, 0.05))


KINDS.update({'pira': pira, 'revuelto': revuelto, 'cruz': cruz})
_build_all_ruinas = build_all


def build_all(kind):
    """ruinas_build.build_all with this file's materials added."""
    global mats_extra
    base = mats_extra
    def both():
        base()
        mats_salto2()
    mats_extra = both
    try:
        return _build_all_ruinas(kind)
    finally:
        mats_extra = base


_ground_ruinas = ground


def ground():
    """ruinas_build.ground: the turned-over camp also ends at the river bank."""
    g = _ground_ruinas()
    if K.get('name') == 'CampamentoMedicoRevuelto':
        g[0].location.x = -20 + 0.7
    return g
