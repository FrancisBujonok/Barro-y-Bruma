# Barro y Bruma - loose ruins for the "ruinas" terrain (the old RuinedHut box is swapped for one of these).
# A "props" set like the rocks and the ground clutter (edificio_kit.py first, then build_all, unwrap, bake, export).
# Modelled in game metres (scale 1): the hero is about 2.7 m tall.
#   RuinaMuros     the corner of a stone cottage: two broken walls, a window gap, a charred beam, rubble
#   RuinaChimenea  a burnt homestead: only the stone chimney stands, the footing of the walls, charred posts
#   RuinaChoza     a timber hut fallen in: two posts up, the roof slid down to the ground, planks and a barrel
import math, random
from mathutils import Vector

PROPS = ['RuinaMuros', 'RuinaChimenea', 'RuinaChoza']
SPACING = 12.0
for _h in ['1f2a1f', '2b3a2a', '3b4a33', '4f5c40']:
    if _h not in PALETTE:
        PALETTE.append(_h)

OBSTACLES = {}      # prop -> [[x, z, r]] in Unity x, z around its pivot


def origin(i):
    return Vector((i * SPACING, 0.0, 0.0))


def mats():
    pmat('stone', 'stone', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=1.2, grime=0.45,
         moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.62})
    pmat('stone_dark', 'stone', ['141210', '2a2420', '3f3e3b', '6e6c66'], scale=1.4, grime=0.3,
         moss={'cols': ['141210', '2b3a2a', '3b4a33'], 'cut': 0.66})
    pmat('rubble', 'noise', ['2a2420', '3f3e3b', '594a3c', '6e6c66'], scale=3.0, detail=5.0)
    pmat('char', 'noise', ['141210', '141210', '1f1c1a', '2a2420', '6b2a24'], scale=5.0)
    pmat('beam', 'noise', ['141210', '2a2420', '3d332b'], scale=3.0)
    pmat('grey', 'planks', ['141210', '2a2420', '3f3e3b', '594a3c'], size=(1.3, 0.2), axes='zy', mortar=0.035, grime=0.5)
    pmat('grey_x', 'planks', ['141210', '2a2420', '3f3e3b', '594a3c'], size=(1.3, 0.2), axes='zx', mortar=0.035, grime=0.5)
    pmat('thatch', 'fibers', ['141210', '2a2420', '3d332b', '594a3c', '7a6650'], scale=1.0, coords='object',
         stretch=(8.0, 0.6, 8.0), moss={'cols': ['2a2420', '2b3a2a', '3b4a33'], 'cut': 0.7})
    pmat('boards', 'planks', ['2a2420', '3d332b', '594a3c', '7a6650'], size=(1.3, 0.17), axes='zy', mortar=0.03, grime=0.35)
    pmat('iron', 'flat', ['141210', '2f3436', '3f3e3b'])
    pmat('soot', 'flat', ['141210', '141210', '2a2420'])
    pmat('weed', 'noise', ['2b3a2a', '3b4a33', '4f5c40'], scale=8.0)
    pmat('weed_dry', 'noise', ['4e4b34', '6f6a45', '7a6650', '9c8a70'], scale=8.0)
    pmat('leaf', 'noise', ['1f2a1f', '2b3a2a', '3b4a33', '4f5c40'], scale=12.0)
    pmat('bloom', 'flat', ['9c8a70', 'b08a6a', 'd2ac88'])


def boxc(name, c, half, mat, part, rot=(0, 0, 0)):
    c, h = Vector(c), Vector(half)
    return box(name, c - h, c + h, mat, part, rot=rot)


def jag_wall(name, part, a, b, t, h0, h1, seed, gaps=()):
    """A broken stone wall from a to b (ground points): built of blocks whose tops step down unevenly from h0 to h1.
    gaps = (u0, u1, z0, z1) openings along it (u in 0..1)."""
    rnd = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    ang = math.atan2(d.y, d.x)
    n = max(2, int(L / 0.55))
    for k in range(n):
        u0, u1 = k / n, (k + 1) / n
        um = (u0 + u1) / 2
        top = h0 + (h1 - h0) * um + rnd.uniform(-0.35, 0.25)
        top = max(0.35, top)
        segs = [(0.0, top)]
        for (g0, g1, z0, z1) in gaps:
            if g0 <= um <= g1:
                segs = [(0.0, min(top, z0))] + ([(z1, top)] if top > z1 + 0.2 else [])
        c = a + d * um
        for j, (z0, z1) in enumerate(segs):
            if z1 - z0 < 0.05:
                continue
            boxc('%s_%d_%d' % (name, k, j), (c.x, c.y, (z0 + z1) / 2), (L / n / 2 + 0.01, t / 2, (z1 - z0) / 2), 'stone', part, rot=(0, 0, ang))
        # a loose block on top, some of the time
        if rnd.random() < 0.35:
            boxc('%s_top_%d' % (name, k), (c.x + rnd.uniform(-0.1, 0.1), c.y, top + 0.1), (0.2, t / 2 * 0.9, 0.1), 'stone_dark', part,
                 rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), ang + rnd.uniform(-0.3, 0.3)))


def wall_circles(a, b, t, o, step=0.9):
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(1, int(L / step))
    out = []
    for k in range(n):
        p = a + (b - a) * ((k + 0.5) / n) - o
        out.append([round(p.x, 3), round(p.y, 3), round(max(t * 0.6, L / n * 0.55), 3)])
    return out


def rubble(name, part, c, r, n, seed, mat='rubble'):
    rnd = random.Random(seed)
    for k in range(n):
        x, y = c[0] + rnd.gauss(0, r * 0.5), c[1] + rnd.gauss(0, r * 0.5)
        s = rnd.uniform(0.12, 0.35)
        rock('%s_%d' % (name, k), (x, y, s * 0.3), (s, s * 0.8, s * 0.6), rnd.choice((mat, 'stone', 'stone_dark')), part, seed=seed * 31 + k)


def weeds(name, part, c, r, n, seed):
    """Clumps of weeds (2026-12-23; they were round blobs): tufts of grass blades fanning out, some dry with seed
    heads, and now and then a broad-leaved weed (nettle, dock) with its leaves spread low. Each clump is one or two
    light meshes."""
    rnd = random.Random(seed)
    for k in range(n):
        x, y = c[0] + rnd.uniform(-r, r), c[1] + rnd.uniform(-r, r)
        if rnd.random() < 0.28:
            leafy('%s_%d' % (name, k), part, x, y, rnd)
        else:
            tuft('%s_%d' % (name, k), part, x, y, rnd, dry=rnd.random() < 0.35)


def _spike(V, F, b, tp, w):
    i0 = len(V)
    for q in range(3):
        a = 2 * math.pi * q / 3
        V.append((b[0] + w * math.cos(a), b[1] + w * math.sin(a), b[2]))
    V.append(tp)
    for q in range(3):
        F.append((i0 + q, i0 + (q + 1) % 3, i0 + 3))


def tuft(name, part, x, y, rnd, dry=False):
    V, F, heads = [], [], []
    nb = rnd.randint(7, 12)
    h0 = rnd.uniform(0.35, 0.75)
    for j in range(nb):
        a = rnd.uniform(0, 2 * math.pi)
        lean = rnd.uniform(0.05, 0.35) * h0
        h = h0 * rnd.uniform(0.6, 1.1)
        b = (x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), 0.0)
        tp = (x + lean * math.cos(a), y + lean * math.sin(a), h)
        _spike(V, F, b, tp, 0.03)
        if dry and rnd.random() < 0.4:
            heads.append(tp)
    mesh(name, V, F, 'weed_dry' if dry else 'weed', part)
    if heads:
        V, F = [], []
        for tp in heads:
            _spike(V, F, (tp[0], tp[1], tp[2] - 0.1), (tp[0], tp[1], tp[2] + 0.06), 0.03)
        mesh(name + '_seed', V, F, 'bloom', part)


def leafy(name, part, x, y, rnd):
    V, F = [], []
    nl = rnd.randint(5, 7)
    h = rnd.uniform(0.3, 0.6)
    _spike(V, F, (x, y, 0.0), (x, y, h + 0.2), 0.025)
    for j in range(nl):
        a = 2 * math.pi * j / nl + rnd.uniform(-0.3, 0.3)
        z = rnd.uniform(0.05, h)
        L = rnd.uniform(0.22, 0.38) * (1.2 - z / (h + 0.2))
        ca, sa = math.cos(a), math.sin(a)
        # a pointed leaf: four points, rising a little then drooping at the tip
        p0 = (x, y, z)
        p1 = (x + ca * L * 0.45 - sa * 0.08, y + sa * L * 0.45 + ca * 0.08, z + 0.05)
        p2 = (x + ca * L, y + sa * L, z - 0.03)
        p3 = (x + ca * L * 0.45 + sa * 0.08, y + sa * L * 0.45 - ca * 0.08, z + 0.05)
        i0 = len(V)
        V += [p0, p1, p2, p3]
        F += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 3)]
        # and its underside (own vertices a hair below), so it shows from any side
        i1 = len(V)
        V += [(q[0], q[1], q[2] - 0.006) for q in (p0, p1, p2, p3)]
        F += [(i1, i1 + 2, i1 + 1), (i1, i1 + 3, i1 + 2)]
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in V]
    for f in F:
        bm.faces.new([vs[i] for i in f])
    _obj(name, bm, 'leaf', part)


# ------------------------------------------------------------------------------------------------ the props

def ruina_muros(o):
    P = 'RuinaMuros'
    t = 0.45
    # the south-west corner of a cottage, seen from the camera: walls run north and east from it
    A = o + Vector((-2.6, -1.8, 0))
    B = o + Vector((2.8, -1.8, 0))
    C = o + Vector((-2.6, 2.4, 0))
    jag_wall('mw_s', P, A, B, t, 2.6, 0.6, 1, gaps=((0.38, 0.55, 1.0, 1.9),))
    jag_wall('mw_w', P, A, C, t, 2.9, 1.3, 2)
    # a corner stone and a charred beam fallen across into the room
    boxc('mw_quoin', (A.x, A.y, 1.4), (0.3, 0.3, 1.4), 'stone_dark', P)
    cyl('mw_beam', (A.x + 0.4, A.y + 0.5, 2.2), (A.x + 3.4, A.y + 2.6, 0.1), 0.12, 'char', P, sides=6)
    cyl('mw_beam2', (A.x + 1.6, A.y + 3.4, 0.12), (A.x + 4.6, A.y + 2.8, 0.25), 0.1, 'char', P, sides=6)
    rubble('mw_rub', P, (A.x + 2.4, A.y + 0.7), 1.4, 16, 3)
    rubble('mw_rub2', P, (A.x + 0.7, A.y + 2.6), 1.0, 10, 4)
    rubble('mw_rub3', P, (B.x - 0.6, B.y - 0.6), 0.9, 8, 5)
    weeds('mw_weed', P, (o.x + 0.5, o.y + 0.5), 2.2, 9, 6)
    OBSTACLES[P] = wall_circles(A, B, t, o) + wall_circles(A, C, t, o)


def ruina_chimenea(o):
    P = 'RuinaChimenea'
    # the footing of the burnt house: a low ring of stones, broken
    X, Y = 2.6, 2.0
    corners = [(-X, -Y), (X, -Y), (X, Y), (-X, Y), (-X, -Y)]
    for i in range(4):
        a = o + Vector((corners[i][0], corners[i][1], 0))
        b = o + Vector((corners[i + 1][0], corners[i + 1][1], 0))
        jag_wall('cf_%d' % i, P, a, b, 0.4, 0.55, 0.35, 20 + i, gaps=((0.42, 0.62, 0.0, 1.0),) if i == 0 else ())
    # the chimney on the north wall: the only thing left standing
    cx, cy = o.x + 0.8, o.y + Y + 0.1
    box('ch_base', (cx - 0.75, cy - 0.45, 0.0), (cx + 0.75, cy + 0.45, 1.2), 'stone', P)
    box('ch_mouth', (cx - 0.45, cy - 0.47, 0.1), (cx + 0.45, cy - 0.1, 0.95), 'soot', P)
    box('ch_stack', (cx - 0.55, cy - 0.3, 1.2), (cx + 0.55, cy + 0.4, 3.0), 'stone', P)
    box('ch_top', (cx - 0.42, cy - 0.2, 3.0), (cx + 0.42, cy + 0.32, 4.1), 'stone', P)
    box('ch_lip', (cx - 0.5, cy - 0.28, 4.1), (cx + 0.5, cy + 0.4, 4.2), 'stone_dark', P)
    box('ch_soot', (cx - 0.3, cy - 0.11, 4.2), (cx + 0.3, cy + 0.22, 4.21), 'soot', P)
    cyl('ch_bar', (cx - 0.45, cy - 0.3, 0.75), (cx + 0.45, cy - 0.3, 0.75), 0.025, 'iron', P, sides=4)
    cyl('ch_pot', (cx + 0.1, cy - 0.3, 0.4), (cx + 0.1, cy - 0.3, 0.62), 0.14, 'iron', P, sides=8)
    # charred posts where the corners stood, one fallen
    for k, (x, y, h) in enumerate(((-X, -Y, 1.6), (X, -Y, 0.9), (-X, Y, 2.1))):
        cyl('cp_%d' % k, (o.x + x, o.y + y, 0.0), (o.x + x + 0.05, o.y + y, h), 0.13, 'char', P, sides=6, r1=0.08)
    cyl('cp_fallen', (o.x + X, o.y + Y, 0.15), (o.x + X - 2.4, o.y + Y - 1.6, 0.12), 0.12, 'char', P, sides=6)
    rubble('cr_rub', P, (o.x - 0.6, o.y - 0.3), 1.6, 14, 7, mat='char')
    weeds('cr_weed', P, (o.x, o.y), 2.4, 10, 8)
    OBSTACLES[P] = [[round(cx - o.x, 3), round(cy - o.y, 3), 0.75]] + \
        wall_circles(o + Vector((-X, Y, 0)), o + Vector((X, Y, 0)), 0.4, o, step=1.2)


def ruina_choza(o):
    P = 'RuinaChoza'
    X, Y = 2.0, 1.6
    # two corner posts still up, one leaning; the ridge pole fallen from them to the ground
    p1 = o + Vector((-X, Y, 0))
    p2 = o + Vector((X, Y, 0))
    cyl('hp_1', p1, p1 + Vector((0.05, 0.0, 2.3)), 0.11, 'beam', P, sides=6)
    cyl('hp_2', p2, p2 + Vector((-0.35, 0.1, 2.0)), 0.11, 'beam', P, sides=6)
    cyl('hp_ridge', p1 + Vector((0.05, 0.0, 2.25)), o + Vector((X + 0.6, -0.4, 0.2)), 0.09, 'beam', P, sides=6)
    # the roof slid down south as one slope: thatch on rafters, resting on the ground and against the posts
    for k in range(5):
        x = -X + 0.1 + k * (2 * X - 0.2) / 4
        cyl('hr_raft_%d' % k, o + Vector((x, Y - 0.1, 2.0 - k * 0.25)), o + Vector((x + 0.2, -Y - 0.6, 0.05)), 0.05, 'beam', P, sides=5)
    # in three torn pieces: the west one still on the post, the middle one sagged in, the east one slid off
    for k, (x0, x1, tilt, roll, zc, dy) in enumerate(((-X - 0.3, -0.75, 0.55, 0.06, 1.15, 0.0),
                                                      (-0.55, 0.65, 0.32, -0.1, 0.55, -0.35),
                                                      (0.9, X + 0.4, 0.42, 0.18, 0.75, -0.6))):
        th = box('hr_thatch_%d' % k, (x0, -1.7 + k * 0.15, -0.13), (x1, 1.7 - k * 0.2, 0.13), 'thatch', P, rot=(tilt, roll, 0.05 * k))
        th.location = (o.x + (x0 + x1) / 2, o.y - 0.25 + dy, zc)
    # what is left of the walls: planks standing at the back, the rest scattered
    for k in range(6):
        x = -X + 0.3 + k * 0.62
        h = 1.3 - abs(k - 2.5) * 0.25 + (0.3 if k == 1 else 0)
        boxc('hw_plank_%d' % k, (o.x + x, o.y + Y + 0.05, h / 2), (0.28, 0.035, h / 2), 'grey_x', P, rot=(0.0, 0.05 * (k - 2), 0))
    rnd = random.Random(9)
    for k in range(7):
        x, y = o.x + rnd.uniform(-X - 1.2, X + 1.2), o.y + rnd.uniform(-Y - 1.6, -Y - 0.4)
        boxc('hw_loose_%d' % k, (x, y, 0.03), (0.5, 0.09, 0.025), 'grey_x', P, rot=(0, 0, rnd.uniform(0, 3)))
    cyl('h_barrel', (o.x + X + 0.6, o.y + 0.6, 0.27), (o.x + X + 1.1, o.y + 1.2, 0.3), 0.27, 'boards', P, sides=10)
    weeds('h_weed', P, (o.x, o.y - 0.5), 2.2, 9, 10)
    OBSTACLES[P] = [[round(-X, 3), round(Y, 3), 0.25], [round(X - 0.2, 3), round(Y, 3), 0.25],
                    [-1.0, 0.2, 0.9], [1.0, 0.2, 0.9], [round(X + 0.85, 3), 0.9, 0.35]]


def build_all():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    reset()
    OBSTACLES.clear()
    mats()
    ruina_muros(origin(0))
    ruina_chimenea(origin(1))
    ruina_choza(origin(2))
    bpy.context.view_layer.update()
    return len(PIECES)


def ground():
    pmat('ground_ao', 'flat', ['3d332b', '3d332b', '3d332b'])
    bpy.ops.mesh.primitive_plane_add(size=60, location=(SPACING, 0, 0))
    g = bpy.context.active_object
    g.name = 'ground_ao'
    g.data.materials.append(MATS['ground_ao'])
    return [g]


def meta():
    props = {}
    for i, part in enumerate(PROPS):
        c = origin(i)
        vs = [ob.matrix_world @ v.co for ob in PIECES if ob['part'] == part for v in ob.data.vertices]
        xs = [p.x - c.x for p in vs]
        ys = [p.y - c.y for p in vs]
        props[part] = {'obstacles': OBSTACLES.get(part, []),
                       'half': [round(max(abs(min(xs)), max(xs)), 2), round(max(abs(min(ys)), max(ys)), 2)],
                       'axis': 0.0, 'height': round(max(p.z for p in vs), 2)}
    return {'name': 'RuinasSueltas', 'kind': 'props', 'scale': 1.0, 'props': props}


PARTS = {name: {'group': 'props', 'role': 'static', 'pivot': tuple(origin(i))} for i, name in enumerate(PROPS)}
