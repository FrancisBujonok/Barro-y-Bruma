# Barro y Bruma - what grows where the Bruma does not go away (the foci of claude/capitulo-1-logica.md, etapa 5),
# so that a focus reads as a sick place and not as a round stain on any ground (2026-12-24). A "props" set like the
# rocks and the ground clutter: exec edificio_kit.py, then this file, then
#   build_all(); unwrap(PIECES); bake([PIECES], 512, atlas); export(json, meta(), PARTS)
# Modelled in game metres (scale 1): the hero is about 2.7 m tall. Only the 24 colours of the palette.
# The names end in "Foco": the cave's props set already has a HongosBruma, and props of every set share Resources/Props.
#   HongosFoco   a clump of pale stalked fungi with violet-black caps and pale spots, on a mound of dark soil
#   PastoFoco   a tuft of withered grass, grey and bent over, the blades broken
#   HuesosFoco   the bones of a small animal (a ribcage, a skull, a leg) crusted with violet growth
import math, random
from mathutils import Vector

PROPS = ['HongosFoco', 'PastoFoco', 'HuesosFoco']
SPACING = 4.0
OBSTACLES = {}


def origin(i):
    return Vector((i * SPACING, 0.0, 0.0))


def mats():
    pmat('stalk', 'noise', ['6e6c66', '9a968c', 'c4bfb2', 'e6e2d4'], scale=6.0)
    pmat('cap', 'noise', ['141210', '2c2738', '2c2738', '5b5170'], scale=5.0)
    pmat('spot', 'flat', ['9a968c', 'c4bfb2', 'e6e2d4'])
    pmat('soil', 'noise', ['141210', '2a2420', '2c2738', '3d332b'], scale=4.0)
    pmat('dead', 'noise', ['3f3e3b', '6e6c66', '9a968c', '7a6650'], scale=8.0)
    pmat('dead_dark', 'noise', ['2a2420', '3f3e3b', '594a3c'], scale=8.0)
    pmat('bone', 'noise', ['9a968c', 'c4bfb2', 'c4bfb2', 'e6e2d4'], scale=6.0)
    pmat('crust', 'noise', ['141210', '2c2738', '5b5170', '5b5170'], scale=7.0)
    pmat('soot', 'flat', ['141210', '141210', '2a2420'])


def _spike(name, part, base, top, w, mat):
    """A thin blade: a three-sided spike from base to top."""
    cyl(name, base, top, w, mat, part, sides=3, r1=0.004)


def hongos(o):
    P = 'HongosFoco'
    rnd = random.Random(11)
    rock('hb_mound', (o.x, o.y, 0.0), (0.32, 0.26, 0.09), 'soil', P, seed=3, squash=1.0)
    caps = [(0.0, 0.0, 0.34, 0.12), (0.13, 0.06, 0.24, 0.09), (-0.12, 0.08, 0.2, 0.08), (0.05, -0.13, 0.17, 0.07),
            (-0.09, -0.1, 0.13, 0.06), (0.2, -0.06, 0.11, 0.05), (-0.2, 0.0, 0.09, 0.045)]
    for k, (x, y, h, r) in enumerate(caps):
        lean = rnd.uniform(-0.05, 0.05)
        top = (o.x + x + lean, o.y + y + lean * 0.5, h)
        cyl('hb_stalk%d' % k, (o.x + x, o.y + y, 0.02), top, r * 0.28, 'stalk', P, sides=6, r1=r * 0.2)
        rock('hb_cap%d' % k, (top[0], top[1], top[2] + r * 0.25), (r, r, r * 0.55), 'cap', P, seed=20 + k, squash=1.0)
        for j in range(2 if r > 0.07 else 1):
            a = rnd.uniform(0, 2 * math.pi)
            box('hb_spot%d_%d' % (k, j), (top[0] + math.cos(a) * r * 0.5 - 0.012, top[1] + math.sin(a) * r * 0.5 - 0.012, top[2] + r * 0.45),
                (top[0] + math.cos(a) * r * 0.5 + 0.012, top[1] + math.sin(a) * r * 0.5 + 0.012, top[2] + r * 0.5), 'spot', P)
    OBSTACLES[P] = []


def pasto(o):
    P = 'PastoFoco'
    rnd = random.Random(5)
    for k in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.0, 0.14)
        bx, by = o.x + math.cos(a) * d, o.y + math.sin(a) * d
        h = rnd.uniform(0.28, 0.55)
        # bent over: the tip falls away from the middle, some broken short
        fall = rnd.uniform(0.15, 0.35) * (0.4 if k % 5 == 0 else 1.0)
        tip = (bx + math.cos(a) * fall, by + math.sin(a) * fall, h * (0.45 if k % 4 == 0 else 0.75))
        _spike('pm_blade%d' % k, P, (bx, by, 0.0), tip, rnd.uniform(0.014, 0.022), 'dead' if k % 3 else 'dead_dark')
    rock('pm_root', (o.x, o.y, 0.0), (0.12, 0.1, 0.04), 'dead_dark', P, seed=7, squash=1.0)
    OBSTACLES[P] = []


def huesos(o):
    P = 'HuesosFoco'
    rnd = random.Random(8)
    # the ribcage of something the size of a dog, lying on its side along x
    cyl('hu_spine', (o.x - 0.32, o.y, 0.06), (o.x + 0.3, o.y + 0.02, 0.07), 0.025, 'bone', P, sides=6)
    for k in range(6):
        x = o.x - 0.2 + k * 0.085
        for s in (-1, 1):
            mid = (x + 0.01, o.y + s * 0.13, 0.12)
            cyl('hu_rib%d_%d' % (k, s), (x, o.y + s * 0.02, 0.07), mid, 0.012, 'bone', P, sides=4)
            cyl('hu_ribb%d_%d' % (k, s), mid, (x + 0.02, o.y + s * 0.17, 0.01), 0.011, 'bone', P, sides=4)
    rock('hu_skull', (o.x + 0.42, o.y + 0.06, 0.06), (0.09, 0.06, 0.055), 'bone', P, seed=4, squash=1.0)
    cyl('hu_snout', (o.x + 0.48, o.y + 0.06, 0.05), (o.x + 0.6, o.y + 0.08, 0.035), 0.035, 'bone', P, sides=6, r1=0.022)
    box('hu_eye', (o.x + 0.47, o.y + 0.0, 0.07), (o.x + 0.5, o.y + 0.012, 0.09), 'soot', P)
    cyl('hu_leg', (o.x - 0.45, o.y - 0.2, 0.02), (o.x - 0.12, o.y - 0.3, 0.02), 0.018, 'bone', P, sides=5)
    # the violet growth crusting the bones and the ground under them
    for k in range(7):
        x, y = o.x + rnd.uniform(-0.35, 0.45), o.y + rnd.uniform(-0.15, 0.15)
        rock('hu_crust%d' % k, (x, y, 0.03), (rnd.uniform(0.04, 0.08), rnd.uniform(0.03, 0.06), 0.03), 'crust', P, seed=30 + k, squash=1.0)
    OBSTACLES[P] = []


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
    hongos(origin(0))
    pasto(origin(1))
    huesos(origin(2))
    bpy.context.view_layer.update()
    return len(PIECES)


def ground():
    pmat('ground_ao', 'flat', ['3d332b', '3d332b', '3d332b'])
    bpy.ops.mesh.primitive_plane_add(size=30, location=(SPACING, 0, 0))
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
    return {'name': 'BrumaFoco', 'kind': 'props', 'scale': 1.0, 'props': props}


PARTS = {name: {'group': 'props', 'role': 'static', 'pivot': tuple(origin(i))} for i, name in enumerate(PROPS)}
