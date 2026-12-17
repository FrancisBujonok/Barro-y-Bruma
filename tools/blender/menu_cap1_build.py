# Barro y Bruma - start menu of chapter 1: the place of the accident (Blender scene, rendered to 480 x 270).
# A mountain road at nightfall in the rain. The passenger coach lies on its side at the edge of the road, a front
# wheel off, the trunks fallen from the roof and burst open, the traces cut: the horses ran. By the coach, the
# crossroads post with its boards, one hanging, and a lantern still burning: the only warm light. Behind, the road
# climbs into the pass and disappears under a rockslide (the way back is closed). Pines and dead trees in the fog.
# The left third of the picture stays dark and empty: the title and the options go there.
#
# Uso (en Blender):  exec(open(KIT).read()); exec(open(ESTE).read()); build_scene(); render_menu(OUT)
# Blender: X east, Y north, Z up. Metres.
import bpy, bmesh, math, random
from mathutils import Vector, Euler, Matrix

LEAF = ['1f2a1f', '2b3a2a', '3b4a33', '4f5c40', '1f1c1a']
for _h in LEAF:
    if _h not in PALETTE:
        PALETTE.append(_h)


# ------------------------------------------------------------------------------------------------ materials

def menu_mats():
    pmat('mud', 'dirt', ['141210', '1f1c1a', '2a2420', '3d332b'], scale=1.2)
    pmat('road', 'dirt', ['1f1c1a', '2a2420', '3d332b', '594a3c'], scale=0.9)
    pmat('puddle', 'flat', ['2f3436', '4f5a5c', '4f5a5c'])
    pmat('grass', 'noise', ['1f2a1f', '2b3a2a', '3b4a33', '4e4b34'], scale=3.0)
    pmat('grass_dark', 'noise', ['141210', '1f2a1f', '2b3a2a'], scale=3.0)
    pmat('stone', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=0.8, grime=0.3,
         moss={'cols': ['1f2a1f', '2b3a2a', '3b4a33'], 'cut': 0.66})
    pmat('cliff', 'noise', ['141210', '2a2420', '3f3e3b', '4f5a5c', '6e6c66'], scale=0.35, detail=6.0,
         moss={'cols': ['141210', '1f2a1f', '2b3a2a'], 'cut': 0.6})
    pmat('far', 'noise', ['2f3436', '3f3e3b', '4f5a5c'], scale=0.2)
    pmat('pine', 'noise', ['141210', '1f2a1f', '2b3a2a', '3b4a33'], scale=6.0, detail=5.0)
    pmat('pine_tip', 'noise', ['2b3a2a', '3b4a33', '4f5c40', '4e4b34'], scale=7.0, detail=5.0)
    pmat('bark', 'logs', ['141210', '2a2420', '3d332b'], scale=1.0)
    pmat('deadwood', 'noise', ['141210', '2a2420', '3f3e3b', '6e6c66'], scale=3.0)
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
    pmat('board', 'planks', ['3d332b', '594a3c', '7a6650'], size=(2.0, 0.3), axes='xz', mortar=0.0, grime=0.2)
    pmat('leather', 'noise', ['141210', '2a2420', '3d332b'], scale=5.0)
    pmat('rope', 'noise', ['594a3c', '7a6650', '9c8a70'], scale=8.0)
    pmat('cloth_r', 'stripes', ['3e1a18', '6b2a24', '3d332b', '6b2a24'], scale=2.5, dir='Y')
    pmat('linen', 'noise', ['594a3c', '6e6c66', '9a968c'], scale=5.0)
    pmat('paper', 'flat', ['9a968c', 'c4bfb2', 'c4bfb2'])
    pmat('flame', 'flat', ['d2ac88', 'e6e2d4', 'd2ac88'], glow=True)
    for name in ('flame',):
        m = MATS[name]
        nt = m.node_tree
        bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        bsdf.inputs['Emission Strength'].default_value = 6.0
        link = [l for l in nt.links if l.to_socket == bsdf.inputs['Base Color']][0]
        nt.links.new(link.from_socket, bsdf.inputs['Emission Color'])


def boxc(name, c, half, mat, part='main', rot=(0, 0, 0)):
    c, h = Vector(c), Vector(half)
    return box(name, c - h, c + h, mat, part, rot=rot)


# ------------------------------------------------------------------------------------------------ ground

CAM_AT = Vector((1.4, 0.2, 2.0))
CAM_LOOK = Vector((-3.0, 8.0, 2.05))
SIGN_AT = (-9.0, 11.4)
BASE_ART = r'C:\Users\franc\Documents\PixelGame\BrumaPx\art_src\menu'

ROAD = [(-62, 46), (-44, 34), (-30, 24), (-18, 15), (-8, 8), (2, 2), (12, -4), (24, -10)]
SIDE = [(3, 2), (10, 9), (16, 18), (20, 30)]          # the branch to the north-east at the crossroads


def _dist_poly(p, pts):
    best = 1e9
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        best = min(best, (p - (a + ab * t)).length)
    return best


def ground_height(x, y):
    """Rolling ground that rises into the mountains to the west and north-west."""
    p = Vector((x, y))
    h = 0.25 * math.sin(x * 0.31) * math.cos(y * 0.27) + 0.15 * math.sin(x * 0.9 + y * 0.7)
    west = max(0.0, (-x - 14.0)) * 0.22 + max(0.0, (y - 20.0)) * 0.12
    h += west
    # the ditch the coach slid into, along the north side of the road
    dd = (p - Vector((-3.6, 9.2))).length
    if dd < 3.2:
        h -= (1.0 - dd / 3.2) ** 1.5 * 0.75
    d = min(_dist_poly(p, ROAD), _dist_poly(p, SIDE))
    if d < 4.5:
        h -= (1.0 - d / 4.5) ** 2 * 0.35        # the road sits a little lower, worn in
    return h


def ground():
    n, size = 120, 140.0
    bm = bmesh.new()
    verts = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -size * 0.6 + size * i / n
            y = -size * 0.35 + size * j / n
            row.append(bm.verts.new((x, y, ground_height(x, y))))
        verts.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    g = _obj('ground', bm, 'grass', 'main')
    # road and its branch: a ribbon of mud with two ruts and puddles in them
    for k, pts in enumerate((ROAD, SIDE)):
        road_ribbon('road_%d' % k, pts, 3.4 if k == 0 else 2.4)
    rnd = random.Random(5)
    for k in range(26):
        a, b = rnd.randrange(len(ROAD) - 1), rnd.random()
        A, B = Vector(ROAD[a]), Vector(ROAD[a + 1])
        p = A + (B - A) * b
        side = (B - A).normalized()
        nrm = Vector((-side.y, side.x))
        q = p + nrm * rnd.choice((-0.75, 0.75)) + side * rnd.uniform(-1, 1)
        if q.x < -36:
            continue
        puddle('puddle_%d' % k, q.x, q.y, rnd.uniform(0.4, 1.4), rnd.uniform(0.25, 0.5), math.atan2(side.y, side.x), 600 + k)
    return g


def road_ribbon(name, pts, half):
    bm = bmesh.new()
    rows = []
    steps = 6
    seq = []
    for a, b in zip(pts, pts[1:]):
        for s in range(steps):
            seq.append(Vector(a).lerp(Vector(b), s / steps))
    seq.append(Vector(pts[-1]))
    for k, p in enumerate(seq):
        q = seq[min(k + 1, len(seq) - 1)] - seq[max(k - 1, 0)]
        q.normalize()
        nrm = Vector((-q.y, q.x))
        row = []
        for u in (-1.0, -0.5, -0.22, 0.22, 0.5, 1.0):
            w = p + nrm * u * half
            z = ground_height(w.x, w.y) + 0.03
            if abs(abs(u) - 0.5) < 0.01:
                z -= 0.05                                   # the ruts
            row.append(bm.verts.new((w.x, w.y, z)))
        rows.append(row)
    for j in range(len(rows) - 1):
        for i in range(5):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    return _obj(name, bm, 'road', 'main')


def puddle(name, cx, cy, rx, ry, rot, seed):
    rnd = random.Random(seed)
    bm = bmesh.new()
    z = ground_height(cx, cy) + 0.045
    c = bm.verts.new((0, 0, 0))
    vs = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        k = rnd.uniform(0.7, 1.15)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        vs.append(bm.verts.new((x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot), 0)))
    for i in range(12):
        bm.faces.new((c, vs[i], vs[(i + 1) % 12]))
    return _obj(name, bm, 'puddle', 'main', loc=(cx, cy, z))


# ------------------------------------------------------------------------------------------------ the coach

def wheel(name, c, rot, r, broken=0, spokes=10, parent=None):
    """A carriage wheel lying in its local XZ plane; rot turns it."""
    E = Euler(rot).to_matrix()
    c = Vector(c)
    obs = []
    n = 16
    for k in range(n - broken):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + E @ Vector((r * math.cos(a0), 0, r * math.sin(a0)))
        p1 = c + E @ Vector((r * math.cos(a1), 0, r * math.sin(a1)))
        obs.append(cyl('%s_rim%d' % (name, k), p0, p1, 0.045, 'wheel', 'main', sides=5))
        obs.append(cyl('%s_tyre%d' % (name, k), p0 * 1.0 + (p0 - c).normalized() * 0.035, p1 + (p1 - c).normalized() * 0.035, 0.022, 'iron', 'main', sides=4))
    for k in range(spokes - (2 if broken else 0)):
        a = 2 * math.pi * k / spokes
        obs.append(cyl('%s_sp%d' % (name, k), c, c + E @ Vector((r * 0.95 * math.cos(a), 0, r * 0.95 * math.sin(a))), 0.02, 'wheel', 'main', sides=4))
    obs.append(cyl('%s_hub' % name, c + E @ Vector((0, -0.13, 0)), c + E @ Vector((0, 0.13, 0)), 0.1, 'brass', 'main', sides=8))
    if parent:
        for o in obs:
            o.parent = parent
    return obs


def coach():
    """Built upright around the origin (long axis X, front to +X), then tipped on its side."""
    root = bpy.data.objects.new('Carruaje', None)
    bpy.context.scene.collection.objects.link(root)
    P = []
    L, W, Hb = 2.3, 1.45, 1.35          # body
    z0 = 0.75                           # bottom of the body above the ground
    # body: side silhouette with a bowed belly and a slight flare at the top
    prof = [(-L / 2, z0 + 0.15), (-L / 2 + 0.25, z0), (L / 2 - 0.25, z0), (L / 2, z0 + 0.15),
            (L / 2 + 0.06, z0 + Hb), (-L / 2 - 0.06, z0 + Hb)]
    P.append(prism('body', prof, 'y', -W / 2, W / 2, 'coach_panel', 'main'))
    # roof with an overhang and a rail; trunks were strapped on it
    P.append(boxc('roof', (0, 0, z0 + Hb + 0.05), (L / 2 + 0.14, W / 2 + 0.08, 0.05), 'coach'))
    for s in (-1, 1):
        P.append(cyl('rail_%d' % s, (-L / 2, s * (W / 2 - 0.02), z0 + Hb + 0.28), (L / 2, s * (W / 2 - 0.02), z0 + Hb + 0.28), 0.018, 'brass', 'main', sides=5))
        for k in range(5):
            x = -L / 2 + L * k / 4
            P.append(cyl('railpost_%d_%d' % (s, k), (x, s * (W / 2 - 0.02), z0 + Hb + 0.1), (x, s * (W / 2 - 0.02), z0 + Hb + 0.28), 0.014, 'brass', 'main', sides=4))
    # the rust-red stripe along the waist and the door on each side
    for s in (-1, 1):
        y = s * (W / 2 + 0.01)
        P.append(boxc('stripe_%d' % s, (0, y, z0 + 0.55), (L / 2 - 0.05, 0.012, 0.05), 'coach_trim'))
        P.append(boxc('door_%d' % s, (0.05, y, z0 + 0.62), (0.38, 0.015, 0.55), 'coach'))
        P.append(boxc('win_%d' % s, (0.05, y + s * 0.01, z0 + 0.9), (0.26, 0.012, 0.2), 'glass'))
        P.append(boxc('handle_%d' % s, (-0.25, y + s * 0.03, z0 + 0.62), (0.05, 0.02, 0.015), 'brass'))
        for x in (-L / 2 + 0.25, L / 2 - 0.25):
            P.append(boxc('sidewin_%d_%d' % (s, int(x * 10)), (x, y + s * 0.005, z0 + 0.92), (0.16, 0.01, 0.17), 'glass'))
    # the driver's box at the front, raised, with the footboard; lamps either side
    P.append(boxc('box', (L / 2 + 0.35, 0, z0 + 0.95), (0.32, W / 2 - 0.05, 0.12), 'coach'))
    P.append(boxc('seat', (L / 2 + 0.25, 0, z0 + 1.15), (0.2, W / 2 - 0.1, 0.06), 'leather'))
    P.append(boxc('foot', (L / 2 + 0.75, 0, z0 + 0.55), (0.18, W / 2 - 0.1, 0.03), 'wood'))
    for s in (-1, 1):
        P.append(cyl('foot_st_%d' % s, (L / 2 + 0.6, s * 0.5, z0 + 0.85), (L / 2 + 0.85, s * 0.5, z0 + 0.55), 0.025, 'iron', 'main', sides=4))
        P.append(boxc('lamp_%d' % s, (L / 2 + 0.08, s * (W / 2 + 0.1), z0 + 1.15), (0.07, 0.07, 0.12), 'iron'))
        P.append(boxc('lampglass_%d' % s, (L / 2 + 0.08, s * (W / 2 + 0.1), z0 + 1.15), (0.075, 0.05, 0.08), 'glass'))
    # under-carriage: perch, axles, leaf springs as flat bars
    P.append(cyl('perch', (-L / 2 - 0.1, 0, z0 - 0.25), (L / 2 + 0.5, 0, z0 - 0.25), 0.05, 'wood', 'main', sides=6))
    ax_r, ax_f = -L / 2 + 0.35, L / 2 + 0.2
    rr, rf = 0.72, 0.55
    P.append(cyl('axle_r', (ax_r, -W / 2 - 0.15, rr), (ax_r, W / 2 + 0.15, rr), 0.045, 'iron', 'main', sides=6))
    for s in (-1, 1):
        P.append(boxc('spring_%d' % s, (ax_r, s * 0.55, (rr + z0) / 2 + 0.02), (0.38, 0.03, 0.025), 'iron', rot=(0, 0.0, 0)))
        P.append(boxc('springf_%d' % s, (ax_f - 0.1, s * 0.5, z0 - 0.1), (0.3, 0.03, 0.025), 'iron'))
    # the two rear wheels; the front axle snapped: one front wheel still on, bent
    wl = wheel('wheel_rl', (ax_r, -W / 2 - 0.2, rr), (0, 0, 0), rr)
    wr = wheel('wheel_rr', (ax_r, W / 2 + 0.2, rr), (0, 0, 0), rr)
    wf = wheel('wheel_fl', (ax_f, -W / 2 - 0.15, rf), (0, 0.25, 0.18), rf, broken=3)
    P += wl + wr + wf
    P.append(cyl('axle_f', (ax_f, -W / 2 - 0.1, rf), (ax_f, 0.1, rf + 0.05), 0.04, 'iron', 'main', sides=6))
    P.append(cyl('axle_f_snap', (ax_f + 0.05, 0.25, rf + 0.08), (ax_f + 0.1, 0.55, rf - 0.05), 0.04, 'iron', 'main', sides=6))
    # the pole that went to the horses, snapped
    P.append(cyl('pole', (ax_f, 0, rf), (ax_f + 1.4, 0.15, rf - 0.35), 0.05, 'wood', 'main', sides=6))
    P.append(cyl('pole_splint', (ax_f + 1.4, 0.15, rf - 0.35), (ax_f + 1.55, 0.2, rf - 0.32), 0.03, 'wood_light', 'main', sides=4, r1=0.005))
    for o in P:
        o.parent = root
    # slid off the road into the ditch: leaning away from the camera, nose down on the snapped front axle,
    # side on, so the doors, the stripe and the big wheels read at once
    root.rotation_euler = (math.radians(-28), math.radians(7), math.radians(34))
    root.location = (-3.2, 7.8, ground_height(-3.2, 7.8) - 0.42)
    return root


def coach_spill():
    """Around the coach: the front wheel that came off, trunks from the roof, clothes, papers, the cut traces,
    hoof prints running off."""
    gx, gy = -3.2, 7.8
    rnd = random.Random(42)
    zg = lambda x, y: ground_height(x, y)
    # the other front wheel, flat on the road
    wheel('wheel_loose', (gx + 3.2, gy - 2.6, zg(gx + 3.2, gy - 2.6) + 0.06), (math.pi / 2, 0, 0.6), 0.55, broken=2)
    # trunks: one shut, one burst open, a hatbox rolled away
    t1 = (gx + 1.4, gy - 1.7)
    boxc('trunk_a', (t1[0], t1[1], zg(*t1) + 0.24), (0.42, 0.26, 0.24), 'leather', rot=(0, 0, 0.5))
    for k, dx in enumerate((-0.25, 0.25)):
        boxc('trunk_a_band%d' % k, (t1[0] + dx * math.cos(0.5), t1[1] + dx * math.sin(0.5), zg(*t1) + 0.24), (0.025, 0.27, 0.25), 'brass', rot=(0, 0, 0.5))
    t2 = (gx + 2.6, gy - 0.6)
    boxc('trunk_b', (t2[0], t2[1], zg(*t2) + 0.14), (0.4, 0.25, 0.14), 'leather', rot=(0, 0, -0.3))
    boxc('trunk_b_lid', (t2[0] + 0.1, t2[1] + 0.42, zg(*t2) + 0.3), (0.4, 0.03, 0.24), 'leather', rot=(1.0, 0, -0.3))
    for k in range(5):
        x, y = t2[0] + rnd.uniform(-1.2, 1.6), t2[1] + rnd.uniform(-1.4, -0.2)
        boxc('cloth_%d' % k, (x, y, zg(x, y) + 0.03), (rnd.uniform(0.2, 0.4), rnd.uniform(0.15, 0.3), 0.012), rnd.choice(('cloth_r', 'linen', 'linen')), rot=(0, 0, rnd.uniform(0, 3)))
    for k in range(9):
        x, y = gx + rnd.uniform(0.5, 4.5), gy + rnd.uniform(-3.5, -0.8)
        boxc('paper_%d' % k, (x, y, zg(x, y) + 0.04), (0.1, 0.07, 0.003), 'paper', rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 3)))
    hb = (gx + 4.2, gy - 1.4)
    ob = cyl('hatbox', (hb[0], hb[1] - 0.15, zg(*hb) + 0.18), (hb[0], hb[1] + 0.15, zg(*hb) + 0.18), 0.18, 'cloth_r', 'main', sides=10)
    # the traces, cut: leather straps lying along the road, and the swingletree
    for k in range(3):
        x0, y0 = gx + 3.6 + k * 0.3, gy + 0.6 - k * 0.2
        pts = [(x0 + i * 0.5, y0 - i * 0.35 + 0.15 * math.sin(i * 1.3 + k), 0.05) for i in range(6)]
        for i in range(5):
            a, b = pts[i], pts[i + 1]
            cyl('trace_%d_%d' % (k, i), (a[0], a[1], zg(a[0], a[1]) + 0.04), (b[0], b[1], zg(b[0], b[1]) + 0.04), 0.03, 'leather', 'main', sides=4)
    cyl('swingle', (gx + 3.3, gy + 0.2, zg(gx + 3.3, gy) + 0.06), (gx + 3.6, gy + 1.3, zg(gx + 3.6, gy + 1.3) + 0.06), 0.045, 'wood', 'main', sides=5)
    # the coach lamp, fallen and still burning on the mud: a second, small warm light
    lx, ly = gx + 1.0, gy - 2.9
    boxc('lamp_fallen', (lx, ly, zg(lx, ly) + 0.08), (0.12, 0.07, 0.07), 'iron', rot=(0, 0, 0.8))
    boxc('lamp_fallen_flame', (lx + 0.02, ly - 0.02, zg(lx, ly) + 0.09), (0.04, 0.03, 0.04), 'flame')
    return (lx, ly, zg(lx, ly) + 0.15)


# ------------------------------------------------------------------------------------------------ the crossroads post

def signpost():
    x, y = SIGN_AT
    z = ground_height(x, y)
    cyl('post', (x, y, z - 0.3), (x, y, z + 2.9), 0.1, 'wood', 'main', sides=7)
    cyl('post_cap', (x, y, z + 2.9), (x, y, z + 3.08), 0.12, 'wood', 'main', sides=7, r1=0.02)
    # three boards: west (back to the pass), north-east (the branch), east (on to Cenizal); the west one hangs
    def board(name, h, yaw, tilt=0.0, length=1.1):
        c = Vector((x, y, z + h))
        d = Vector((math.cos(yaw), math.sin(yaw), 0))
        mid = c + d * (length / 2 + 0.08)
        ob = boxc(name, mid, (length / 2, 0.025, 0.11), 'board', rot=(tilt, 0, yaw))
        tip = c + d * (length + 0.08)
        prism(name + '_tip', [(-0.11, 0), (0.11, 0), (0, 0.16)], 'x', -0.025, 0.025, 'board', 'main')
        t = PIECES[-1]
        t.location = tip
        t.rotation_euler = (math.pi / 2 + tilt, 0, yaw - math.pi / 2)
        t.rotation_euler = Euler((0, -math.pi / 2, 0)).to_matrix().to_euler()
        t.rotation_euler = (0, 0, 0)
        t.matrix_world = Matrix.Translation(tip) @ Euler((tilt, 0, yaw)).to_matrix().to_4x4() @ Euler((0, math.pi / 2, 0)).to_matrix().to_4x4()
        return ob
    board('board_east', 2.35, math.radians(-25))
    board('board_ne', 2.05, math.radians(55))
    board('board_west', 1.6, math.radians(150), tilt=math.radians(28), length=0.95)
    # the iron arm with the lantern, towards the road
    ax, ay = x - 0.15, y + 0.05
    cyl('arm', (x, y, z + 2.55), (x - 0.75, y + 0.35, z + 2.55), 0.025, 'iron', 'main', sides=4)
    cyl('arm_brace', (x, y, z + 2.2), (x - 0.55, y + 0.26, z + 2.55), 0.018, 'iron', 'main', sides=4)
    lx, ly, lz = x - 0.7, y + 0.33, z + 2.2
    cyl('chain', (lx, ly, z + 2.55), (lx, ly, lz + 0.22), 0.01, 'iron', 'main', sides=3)
    boxc('lantern_top', (lx, ly, lz + 0.19), (0.11, 0.11, 0.035), 'iron')
    boxc('lantern_base', (lx, ly, lz - 0.17), (0.1, 0.1, 0.03), 'iron')
    for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        cyl('lantern_bar%d' % i, (lx + dx * 0.09, ly + dy * 0.09, lz - 0.15), (lx + dx * 0.09, ly + dy * 0.09, lz + 0.16), 0.012, 'iron', 'main', sides=3)
    boxc('lantern_flame', (lx, ly, lz), (0.06, 0.06, 0.1), 'flame')
    # a few stones at its foot, a milestone-ish slab
    for k in range(4):
        rock('post_stone%d' % k, (x + math.cos(k * 1.7) * 0.35, y + math.sin(k * 1.7) * 0.35, z + 0.05), (0.18, 0.15, 0.12), 'stone', 'main', seed=70 + k)
    return (lx, ly, lz)


# ------------------------------------------------------------------------------------------------ the pass and the slide

def mountains():
    rnd = random.Random(11)
    # cliff walls lining the pass on both sides
    for k in range(34):
        t = k / 33
        side = 1 if k % 2 else -1
        a = Vector(ROAD[0]).lerp(Vector(ROAD[2]), t)
        d = (Vector(ROAD[0]) - Vector(ROAD[3])).normalized()
        nrm = Vector((-d.y, d.x))
        c = a + nrm * side * rnd.uniform(13, 22)
        h = rnd.uniform(7, 16) * (1.2 - 0.5 * t)
        rock('cliff_%d' % k, (c.x, c.y, ground_height(c.x, c.y) + h * 0.3), (rnd.uniform(4, 7), rnd.uniform(4, 7), h), 'cliff', 'main', seed=100 + k, squash=1.0)
    # far peaks
    for k in range(9):
        c = Vector((-95 + k * 13 + rnd.uniform(-4, 4), 70 + rnd.uniform(-8, 12)))
        h = rnd.uniform(30, 55)
        rock('peak_%d' % k, (c.x, c.y, h * 0.2), (rnd.uniform(14, 22), rnd.uniform(10, 16), h), 'far', 'main', seed=200 + k, squash=1.0)
    # the rockslide across the road in the pass
    sx, sy = -30.0, 24.0
    for k in range(40):
        r = rnd.uniform(0.6, 2.6) if k < 30 else rnd.uniform(2.5, 4.0)
        x, y = sx + rnd.gauss(0, 4.5), sy + rnd.gauss(0, 3.5)
        rock('slide_%d' % k, (x, y, ground_height(x, y) + r * 0.4), (r, r * rnd.uniform(0.7, 1.1), r * 0.8), 'stone', 'main', seed=300 + k)
    for k in range(4):
        x, y = sx + rnd.uniform(-5, 5), sy + rnd.uniform(-3, 3)
        a = rnd.uniform(0, math.pi)
        cyl('slide_log%d' % k, (x, y, ground_height(x, y) + 1.2), (x + 5 * math.cos(a), y + 5 * math.sin(a), ground_height(x, y) + 0.6 + rnd.uniform(0, 1.5)), 0.25, 'deadwood', 'main', sides=6, r1=0.12)


def _hull(points, verts, faces):
    """Adds the convex hull of the points to the shared verts/faces lists (one mesh per tree, not one per clump)."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in points]
    res = bmesh.ops.convex_hull(bm, input=vs)
    junk = list(set(res['geom_interior']) | set(res['geom_unused']))
    bmesh.ops.delete(bm, geom=[g for g in junk if isinstance(g, bmesh.types.BMVert)], context='VERTS')
    base = len(verts)
    bm.verts.index_update()
    for v in bm.verts:
        verts.append(tuple(v.co))
    for f in bm.faces:
        faces.append([base + v.index for v in f.verts])
    bm.free()


def _clump(c, along, length, width, thick, rnd, verts, faces, n=14):
    """A flattened, ragged spray of needles: a hull of points spread along a branch."""
    side = Vector((-along.y, along.x, 0)).normalized()
    pts = []
    for _ in range(n):
        a = rnd.uniform(-1, 1)
        b = rnd.gauss(0, 0.5)
        h = rnd.gauss(0, 0.5)
        k = 1.0 - abs(a) * 0.55
        pts.append(c + along * (a * length * 0.5) + side * (b * width * k) + Vector((0, 0, h * thick * k - abs(a) * thick * 0.4)))
    _hull(pts, verts, faces)


def pine(k, x, y, z, h, rnd):
    """A spruce/fir: a straight trunk and whorls of drooping branches, each one a few sprays of needles.
    The skirts are uneven (missing branches, longer and shorter ones, bare twigs low down), so the outline is
    ragged and the light goes into it, not a cone."""
    cyl('pine_t%d' % k, (x, y, z - 0.2), (x, y, z + h * 0.97), 0.03 * h, 'bark', 'main', sides=6, r1=0.02)
    dark_v, dark_f, tip_v, tip_f = [], [], [], []
    lean = Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
    whorls = int(h / 0.45)
    for w in range(whorls):
        t = (w + rnd.uniform(-0.25, 0.25)) / whorls
        if t < 0.12:
            continue
        zc = z + h * (0.12 + 0.86 * t)
        trunk = Vector((x, y, zc)) + lean * (zc - z)
        # length: widest a third of the way up, thinning to the top; a little noise per whorl
        L = h * 0.3 * (1.0 - t) ** 0.85 * rnd.uniform(0.8, 1.15) + 0.25
        nb = rnd.randint(7, 9) if t < 0.8 else rnd.randint(4, 6)
        a0 = rnd.uniform(0, 2 * math.pi)
        # a dark core around the trunk, so the tree is not see-through between its branches
        core = [trunk + Vector((math.cos(i * 1.3 + w) * L * rnd.uniform(0.25, 0.4), math.sin(i * 1.3 + w) * L * rnd.uniform(0.25, 0.4), rnd.uniform(-0.3, 0.3) * h * 0.06)) for i in range(10)]
        _hull(core, dark_v, dark_f)
        for b in range(nb):
            if rnd.random() < 0.08 and t < 0.8:
                continue                                  # a missing branch: a gap in the skirt
            a = a0 + 2 * math.pi * b / nb + rnd.uniform(-0.25, 0.25)
            d = Vector((math.cos(a), math.sin(a), 0))
            Lb = L * rnd.uniform(0.75, 1.2)
            droop = Lb * (0.25 + 0.35 * (1 - t))
            tip = trunk + d * Lb + Vector((0, 0, -droop + 0.08 * Lb))
            if t < 0.2 and rnd.random() < 0.3:
                # low and dead: a bare twig, no needles
                cyl('pine_dead%d_%d_%d' % (k, w, b), trunk, tip, 0.035, 'deadwood', 'main', sides=3, r1=0.008)
                continue
            mid = trunk.lerp(tip, 0.5) + Vector((0, 0, droop * 0.25))
            along = (tip - trunk).normalized()
            # inner spray (dark, near the trunk), outer spray and the tip (lighter, where the light catches)
            _clump(trunk.lerp(mid, 0.6), along, Lb * 0.6, Lb * 0.32, Lb * 0.18, rnd, dark_v, dark_f)
            _clump(mid.lerp(tip, 0.45), along, Lb * 0.6, Lb * 0.28, Lb * 0.15, rnd, tip_v if t > 0.2 else dark_v, tip_f if t > 0.2 else dark_f)
            if rnd.random() < 0.85:
                _clump(tip, along, Lb * 0.35, Lb * 0.18, Lb * 0.09, rnd, tip_v, tip_f, n=10)
    # the leader at the top
    top = Vector((x, y, z + h)) + lean * h
    _clump(top - Vector((0, 0, 0.35)), Vector((0, 0, 1)), 0.9, 0.18, 0.18, rnd, tip_v, tip_f, n=12)
    if dark_v:
        mesh('pine_in%d' % k, dark_v, dark_f, 'pine', 'main')
    if tip_v:
        mesh('pine_out%d' % k, tip_v, tip_f, 'pine_tip', 'main')


def trees():
    rnd = random.Random(23)
    placed = []
    for k in range(140):
        x, y = rnd.uniform(-70, 40), rnd.uniform(-20, 60)
        p = Vector((x, y))
        if min(_dist_poly(p, ROAD), _dist_poly(p, SIDE)) < 5.0:
            continue
        if (p - Vector((-3, 7))).length < 7 or (p - Vector(SIGN_AT)).length < 4:
            continue
        if (p - Vector((CAM_AT.x, CAM_AT.y))).length < 11:     # nothing right in front of the lens
            continue
        if any((p - q).length < 3.2 for q in placed):
            continue
        placed.append(p)
        z = ground_height(x, y)
        if rnd.random() < 0.78:
            h = rnd.uniform(7, 13)
            pine(k, x, y, z, h, random.Random(1000 + k))
        else:
            h = rnd.uniform(5, 9)
            cyl('dead_t%d' % k, (x, y, z - 0.2), (x, y, z + h), 0.2, 'deadwood', 'main', sides=6, r1=0.05)
            for b in range(4):
                bz = z + h * rnd.uniform(0.35, 0.85)
                a = rnd.uniform(0, 2 * math.pi)
                ln = rnd.uniform(1.0, 2.4)
                cyl('dead_b%d_%d' % (k, b), (x, y, bz), (x + ln * math.cos(a), y + ln * math.sin(a), bz + ln * 0.6), 0.07, 'deadwood', 'main', sides=4, r1=0.015)
    # shrubs and rocks near the road
    for k in range(40):
        x, y = rnd.uniform(-20, 20), rnd.uniform(-8, 22)
        p = Vector((x, y))
        if _dist_poly(p, ROAD) < 3.2 or (p - Vector((-3, 7))).length < 4:
            continue
        if rnd.random() < 0.5:
            rock('stone_%d' % k, (x, y, ground_height(x, y)), (rnd.uniform(0.3, 0.9),) * 2 + (0.5,), 'stone', 'main', seed=400 + k)
        else:
            rock('shrub_%d' % k, (x, y, ground_height(x, y) + 0.2), (0.7, 0.6, 0.6), 'grass_dark', 'main', seed=500 + k, squash=0.8)


# ------------------------------------------------------------------------------------------------ light, camera, world

def lighting(lantern, lamp):
    # the flames sit around the point lights: they must not block them
    for ob in PIECES:
        if ob.get('mat') == 'flame' or ob.name.startswith('lantern_bar'):
            ob.visible_shadow = False
    for ob in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(ob, do_unlink=True)
    def light(name, kind, loc, energy, color, size=0.1, rot=None):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if kind in ('POINT', 'SPOT'):
            ld.shadow_soft_size = size
        else:
            ld.angle = size
        ob = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        if rot:
            ob.rotation_euler = rot
        return ob
    # cold light of the last of the day behind the mountains (back-left), and a faint sky fill
    light('Moon', 'SUN', (0, 0, 20), 2.6, (0.55, 0.62, 0.75), size=0.05, rot=(math.radians(62), 0, math.radians(-128)))
    light('Fill', 'SUN', (0, 0, 20), 0.8, (0.45, 0.5, 0.6), size=0.6, rot=(math.radians(35), 0, math.radians(40)))
    light('Lantern', 'POINT', lantern, 320.0, (1.0, 0.62, 0.32), size=0.05)
    light('Lamp', 'POINT', lamp, 55.0, (1.0, 0.58, 0.3), size=0.03)
    w = bpy.context.scene.world or bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = hexlin('2f3436')
    bg.inputs['Strength'].default_value = 1.4


def camera():
    cam = bpy.data.objects.get('MenuCam')
    if cam is None:
        cam = bpy.data.objects.new('MenuCam', bpy.data.cameras.new('MenuCam'))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = 28
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.1
    cam.data.clip_end = 400
    cam.location = CAM_AT
    d = CAM_LOOK - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.shift_x = -0.16       # the subjects slide right: the left third stays for the menu
    cam.data.shift_y = 0.0
    bpy.context.scene.camera = cam
    return cam


def scene_settings():
    sc = bpy.context.scene
    # Cycles on the CPU: EEVEE froze Blender twice on this machine with this scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.use_adaptive_sampling = True
    sc.render.resolution_x = 960
    sc.render.resolution_y = 540
    sc.render.resolution_percentage = 100
    sc.render.filter_size = 0.0
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.film_transparent = False
    vl = sc.view_layers[0]
    vl.use_pass_mist = True
    sc.world.mist_settings.start = 8.0
    sc.world.mist_settings.depth = 90.0
    sc.world.mist_settings.falloff = 'QUADRATIC'



def build_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            coll.remove(d)
    reset()
    menu_mats()
    ground()
    coach()
    lamp = coach_spill()
    lantern = signpost()
    mountains()
    trees()
    lighting(lantern, lamp)
    camera()
    scene_settings()
    try:
        import os
        path = os.path.join(BASE_ART, 'menu_cap1.blend')
        os.makedirs(BASE_ART, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
    except Exception as e:
        print('no se guardó el .blend:', e)
    return len(PIECES)


# ------------------------------------------------------------------------------------------------ render

def _depth_material():
    """Emits the distance to the camera / 100 (a mist pass that does not need the compositor)."""
    m = bpy.data.materials.get('DepthPass') or bpy.data.materials.new('DepthPass')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    cd = nt.nodes.new('ShaderNodeCameraData')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 0.01
    nt.links.new(cd.outputs['View Distance'], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def render_menu(out_dir, lantern_levels=(140.0,)):
    """Colour render(s) at 960 x 540 (2x of 480 x 270) (one per lantern strength, for the flicker) and a depth render.
    Files: color_0.png, color_1.png... and depth.png (16-bit, distance/100)."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    lan = bpy.data.objects.get('Lantern')
    for i, e in enumerate(lantern_levels):
        if lan:
            lan.data.energy = e
        sc.render.filepath = os.path.join(out_dir, 'color_%d.png' % i)
        bpy.ops.render.render(write_still=True)
    # depth: everything with the depth material, sky far away, raw colours
    vl = sc.view_layers[0]
    old_over = vl.material_override
    vt = sc.view_settings.view_transform
    w = sc.world.node_tree.nodes['Background']
    wc, ws = tuple(w.inputs['Color'].default_value), w.inputs['Strength'].default_value
    vl.material_override = _depth_material()
    sc.view_settings.view_transform = 'Raw'
    w.inputs['Color'].default_value = (1, 1, 1, 1)
    w.inputs['Strength'].default_value = 1.0
    sc.render.image_settings.color_depth = '16'
    sc.render.filepath = os.path.join(out_dir, 'depth.png')
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        vl.material_override = old_over
        sc.view_settings.view_transform = vt
        w.inputs['Color'].default_value = wc
        w.inputs['Strength'].default_value = ws
        sc.render.image_settings.color_depth = '8'
    return out_dir


def preview(path, pct=50, samples=12):
    sc = bpy.context.scene
    sc.render.resolution_percentage = pct
    old = sc.cycles.samples
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    sc.render.resolution_percentage = 100
    sc.cycles.samples = old
