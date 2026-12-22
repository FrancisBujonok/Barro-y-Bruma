# Barro y Bruma - texture pass for the Blender enemies (2026-12-22), the same idea as the Rey Sapo's
# (rey_sapo_tex.py) for figures of about 40 pixels: only what survives at that size.
#   skin     mottled pallor and, on the infected, patches of Bruma (violet) that eat the shadows
#   cloth    grime blotches and stains, mud up the shins
#   leather  scuffs and mud
#   fur      (the hound) mottled coat with darker streaks; mud only on the paws (upgrade(mud_h=0.06))
# Every layer stays inside the 24-colour palette and the constant 4-tone ramps. Blotches use the Generated
# coordinates (the mesh before the armature bends it), so they stick to the cloth while it walks; the mud uses
# the world height, so it is always where the ground is.
#   g = {}; exec(open(this).read(), g); g['upgrade'](infected=True)   (in an enemy .blend; idempotent)
import bpy

PAL = ['141210', '2a2420', '3d332b', '594a3c', '7a6650', '9c8a70', '3f3e3b', '6e6c66', '9a968c', 'c4bfb2',
       '2f3436', '4f5a5c', '7d8584', '3e1a18', '6b2a24', '8f4a36', 'b08a6a', 'd2ac88', 'e6e2d4', '2c2738',
       '5b5170', '4e4b34', '6f6a45', 'b24a36']
POS = (0.0, 0.16, 0.4, 0.72)
MUD = ['2a2420', '3d332b', '594a3c', '7a6650']      # dried marsh mud: lighter than the dark trousers, so it reads
BRUMA = ['141210', '2c2738', '2c2738', '5b5170']

SKIN = ('piel', 'carne', 'cara', 'brazo')
CLOTH = ('camisa', 'calza', 'falda', 'delantal', 'mandil', 'tunica', 'túnica', 'tabardo', 'capa', 'manto', 'panuelo',
         'pañuelo', 'sobreveste', 'gambeson', 'capucha', 'ropa', 'pantalon', 'chaleco', 'trapo', 'harapo', 'jubon', 'abrigo', 'camison')
LEATHER = ('cuero', 'bota', 'zapato', 'calzado', 'correa')
FUR = ('pelaje', 'pelo')          # the hound


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def to_hex(c):
    s = [(x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055) for x in c[:3]]
    rgb = [int(round(max(0, min(1, x)) * 255)) for x in s]
    best = min(PAL, key=lambda h: sum((int(h[i * 2:i * 2 + 2], 16) - rgb[i]) ** 2 for i in range(3)))
    return best


def darker(keys):
    """The same ramp one step darker in the light (for grime): the lit tones move down one, the shadow stays."""
    return [keys[0], keys[1], keys[1], keys[2]]


class G:
    def __init__(self, nt):
        self.nt = nt
        self.x = -1600

    def node(self, t, **props):
        n = self.nt.nodes.new(t)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (self.x, -300)
        self.x += 150
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=None, c=None):
        m = self.node('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.link(v, m.inputs[i])
        return m.outputs[0]

    def noise(self, vec, scale, detail=2.0):
        n = self.node('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        self.link(vec, n.inputs['Vector'])
        return n.outputs['Fac']

    def ramp(self, keys, val):
        r = self.node('ShaderNodeValToRGB')
        cr = r.color_ramp
        cr.interpolation = 'CONSTANT'
        while len(cr.elements) < 4:
            cr.elements.new(0.5)
        for e, p, k in zip(cr.elements, POS, keys):
            e.position = p
            e.color = lin(k)
        self.link(val, r.inputs['Fac'])
        return r.outputs['Color']

    def mix(self, fac, a, b):
        m = self.node('ShaderNodeMixRGB', blend_type='MIX')
        self.link(fac, m.inputs['Fac'])
        self.link(a, m.inputs[1])
        self.link(b, m.inputs[2])
        return m.outputs[0]


def _chain(mat):
    """The toon chain every palette material has: returns (BW node output, ramp node, emission node)."""
    nt = mat.node_tree
    ramp = [n for n in nt.nodes if n.type == 'VALTORGB']
    emi = [n for n in nt.nodes if n.type == 'EMISSION']
    bw = [n for n in nt.nodes if n.type == 'RGBTOBW']
    if not ramp or not emi or not bw:
        return None
    return bw[0], ramp[0], emi[0]


def kind_of(name):
    n = name.lower()
    if any(k in n for k in FUR):
        return 'fur'
    if any(k in n for k in SKIN):
        return 'skin'
    if any(k in n for k in LEATHER):
        return 'leather'
    if any(k in n for k in CLOTH):
        return 'cloth'
    return None


def build(mat, kind, infected, mud_h=None):
    ch = _chain(mat)
    if ch is None:
        return False
    bw, ramp, emi = ch
    nt = mat.node_tree
    if 'base_keys' not in mat:
        mat['base_keys'] = [to_hex(e.color) for e in ramp.color_ramp.elements][:4]
    keys = list(mat['base_keys'])
    # clear an earlier pass: keep the base chain, drop what this script added
    for n in list(nt.nodes):
        if n.get('tex_pass'):
            nt.nodes.remove(n)
    g = G(nt)
    before = set(nt.nodes)
    tc = g.node('ShaderNodeTexCoord')
    gen = tc.outputs['Generated']
    geo = g.node('ShaderNodeNewGeometry')
    sep = g.node('ShaderNodeSeparateXYZ')
    g.link(geo.outputs['Position'], sep.inputs[0])
    z = sep.outputs['Z']

    L = bw.outputs[0]
    mott = {'skin': (5.0, 0.22), 'cloth': (4.0, 0.3), 'leather': (5.0, 0.25), 'fur': (7.0, 0.3)}[kind]
    n = g.noise(gen, mott[0], 3.0)
    L = g.math('MULTIPLY_ADD', n, mott[1], L)
    L = g.math('ADD', L, -0.5 * mott[1])
    col = g.ramp(keys, L)

    if kind == 'fur':
        # darker streaks along the coat (stretched noise), the lit tones one step down
        st_ = g.node('ShaderNodeMapping')
        st_.inputs['Scale'].default_value = (1.0, 0.35, 1.0)
        g.link(gen, st_.inputs['Vector'])
        streak = g.math('GREATER_THAN', g.noise(st_.outputs[0], 9.0, 2.0), 0.6)
        col = g.mix(streak, col, g.ramp(darker(keys), L))
    if kind == 'cloth':
        stains = g.math('GREATER_THAN', g.noise(gen, 3.0, 2.0), 0.64)
        col = g.mix(stains, col, g.ramp(darker(keys), L))
    if kind == 'skin' and infected:
        # Bruma patches: bigger where the light is low, so the violet sits in the shadows like a bruise
        pn = g.noise(gen, 2.6, 2.0)
        lowlight = g.math('LESS_THAN', bw.outputs[0], 0.62)
        patch = g.math('GREATER_THAN', pn, 0.53)
        both = g.math('MULTIPLY', patch, lowlight)
        col = g.mix(both, col, g.ramp(BRUMA, L))
    # mud up the legs: below 0.32 m (0.45 for boots), the edge broken by noise
    h = 0.45 if kind == 'leather' else 0.36
    if mud_h is not None:
        h = mud_h
    mn = g.noise(gen, 6.0, 2.0)
    zz = g.math('MULTIPLY_ADD', mn, 0.18, z)
    mud = g.math('LESS_THAN', zz, h + 0.09)
    col = g.mix(mud, col, g.ramp(MUD, L))

    for nd in set(nt.nodes) - before:
        nd['tex_pass'] = True
    g.link(col, emi.inputs['Color'])
    return True


def upgrade(infected=False, only=None, mud_h=None):
    done = []
    for m in bpy.data.materials:
        if m.users == 0 or not m.use_nodes:
            continue
        if only and m.name not in only:
            continue
        k = kind_of(m.name)
        if k and build(m, k, infected, mud_h):
            done.append((m.name, k))
    return done


def restore():
    """Back to the plain ramps (undo the pass)."""
    for m in bpy.data.materials:
        if not m.use_nodes or 'base_keys' not in m:
            continue
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.get('tex_pass'):
                nt.nodes.remove(n)
        ch = _chain(m)
        if ch:
            bw, ramp, emi = ch
            nt.links.new(ramp.outputs['Color'], emi.inputs['Color'])
