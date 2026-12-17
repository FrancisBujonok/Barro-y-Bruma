# Barro y Bruma - Rey Sapo: skin, cloak and crown materials (2026-12-17).
# Same toon chain as before (Diffuse -> Shader to RGB -> BW -> constant ramp -> Emission), with the 24-colour
# palette only, plus layers read from the point attribute 'rest_co' (rey_sapo_pose.rest_init) so they stick to
# the body in every pose:
#   mottling (noise moves the light value before the ramp), warts (darker Voronoi spots), swamp slime running
#   down the flanks, mud on feet and belly, Bruma veins (violet) creeping from the pustules, and a wet highlight
#   (glossy lobe -> one light colour). Sizes are chosen so they survive the 4x pixelization (>= 2 game pixels).
#   g = {}; exec(open(this).read(), g); g['upgrade_all']()
import bpy

HEX = {'0': '#141210', '1': '#2a2420', '2': '#3d332b', '3': '#594a3c', '4': '#7a6650', '5': '#9c8a70',
       '6': '#3f3e3b', '7': '#6e6c66', '8': '#9a968c', '9': '#c4bfb2', 'a': '#2f3436', 'b': '#4f5a5c',
       'c': '#7d8584', 'd': '#3e1a18', 'e': '#6b2a24', 'f': '#8f4a36', 'g': '#b08a6a', 'h': '#d2ac88',
       'i': '#e6e2d4', 'j': '#2c2738', 'k': '#5b5170', 'm': '#4e4b34', 'n': '#6f6a45', 'o': '#b24a36'}
POS = (0.0, 0.16, 0.4, 0.72)


def lin(k):
    h = HEX[k]
    out = []
    for i in (1, 3, 5):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out + [1.0]


SPECS = {
    'S_Piel': dict(base='0amn', mott=(2.6, 0.2), warts=(5.0, 0.22, 0.2),
                   layers=[('streak', '0mnn', dict(scale=(4, 4, 0.6), thr=0.64, zmax=1.15)),    # wet slime runs
                           ('low', '0123', dict(h=0.42, amp=0.5, scale=3.0)),                   # mud
                           ('veins', '0jjk', dict(scale=4.0, w=0.08, thr=0.56))],               # Bruma veins
                   gloss=('c', 0.22, 0.7)),
    'S_Panza': dict(base='3459', mott=(5.0, 0.3), warts=(7.0, 0.28, 0.3),
                    layers=[('low', '1234', dict(h=0.3, amp=0.35, scale=3.0))], gloss=None),
    'S_Saco': dict(base='3459', mott=(5.0, 0.25), warts=(8.0, 0.25, 0.25), layers=[], gloss=('i', 0.3, 0.7)),
    'S_Manto': dict(base='0def', mott=(3.0, 0.3), warts=None,
                    layers=[('streak', '0dde', dict(scale=(9, 9, 1.2), thr=0.58, zmax=9.0)),   # folds / rot
                            ('low', '0123', dict(h=0.95, amp=0.45, scale=4.0)),                 # muddy hem
                            ('patch', '0jkk', dict(scale=5.0, thr=0.7))],                       # Bruma stains
                    gloss=None),
    'S_Corona': dict(base='14gh', mott=(9.0, 0.25), warts=None,
                     layers=[('patch', 'abc8', dict(scale=7.0, thr=0.6))],                      # verdigris
                     gloss=('i', 0.2, 0.75)),
    'S_Pustula': dict(base='0jkk', mott=(6.0, 0.2), warts=None, layers=[], gloss=('8', 0.25, 0.6)),
    'S_Lengua': dict(base='0def', mott=(6.0, 0.25), warts=None, layers=[], gloss=('o', 0.3, 0.55)),
    'S_Bilis': dict(base='0jkk', mott=(3.0, 0.35), warts=None, layers=[], gloss=('8', 0.15, 0.7)),
    'S_Costra': dict(base='01d3', mott=(7.0, 0.3), warts=None, layers=[], gloss=None),
}


class G:
    def __init__(self, mat):
        self.nt = mat.node_tree
        self.x = -1400

    def node(self, t, **props):
        n = self.nt.nodes.new(t)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (self.x, 0)
        self.x += 160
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

    def noise(self, vec, scale, detail=2.0, stretch=None):
        if stretch:
            mp = self.node('ShaderNodeMapping')
            mp.inputs['Scale'].default_value = stretch
            self.link(vec, mp.inputs['Vector'])
            vec = mp.outputs[0]
        n = self.node('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        self.link(vec, n.inputs['Vector'])
        return n.outputs['Fac']

    def voronoi(self, vec, scale, feature='F1'):
        v = self.node('ShaderNodeTexVoronoi', feature=feature)
        v.inputs['Scale'].default_value = scale
        self.link(vec, v.inputs['Vector'])
        return v.outputs['Distance']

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
        if isinstance(a, list):
            m.inputs[1].default_value = a
        else:
            self.link(a, m.inputs[1])
        if isinstance(b, list):
            m.inputs[2].default_value = b
        else:
            self.link(b, m.inputs[2])
        return m.outputs[0]


def build(mat, spec):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = G(mat)
    attr = g.node('ShaderNodeAttribute', attribute_name='rest_co')
    attr.attribute_type = 'GEOMETRY'
    pos = attr.outputs['Vector']
    sep = g.node('ShaderNodeSeparateXYZ')
    g.link(pos, sep.inputs[0])
    z = sep.outputs['Z']

    diff = g.node('ShaderNodeBsdfDiffuse')
    s2r = g.node('ShaderNodeShaderToRGB')
    g.link(diff.outputs[0], s2r.inputs[0])
    bw = g.node('ShaderNodeRGBToBW')
    g.link(s2r.outputs['Color'], bw.inputs[0])
    L = bw.outputs[0]

    if spec.get('mott'):
        sc, amt = spec['mott']
        n = g.noise(pos, sc, 3.0)
        L = g.math('MULTIPLY_ADD', n, amt, bw.outputs[0])
        L = g.math('ADD', L, -0.5 * amt)
    if spec.get('warts'):
        sc, r, dark = spec['warts']
        d = g.voronoi(pos, sc)
        m = g.math('LESS_THAN', d, r)
        L = g.math('MULTIPLY_ADD', m, -dark, L)

    col = g.ramp(spec['base'], L)
    for kind, keys, p in spec.get('layers', []):
        if kind == 'low':
            n = g.noise(pos, p['scale'], 2.0)
            off = g.math('MULTIPLY_ADD', n, p['amp'], z)          # z + noise*amp
            mask = g.math('LESS_THAN', off, p['h'] + 0.5 * p['amp'])
        elif kind == 'streak':
            n = g.noise(pos, 1.0, 2.0, stretch=p['scale'])
            m1 = g.math('GREATER_THAN', n, p['thr'])
            m2 = g.math('LESS_THAN', z, p['zmax'])
            mask = g.math('MULTIPLY', m1, m2)
        elif kind == 'patch':
            n = g.noise(pos, p['scale'], 2.0)
            mask = g.math('GREATER_THAN', n, p['thr'])
        elif kind == 'veins':
            e = g.voronoi(pos, p['scale'], 'DISTANCE_TO_EDGE')
            m1 = g.math('LESS_THAN', e, p['w'])
            n = g.noise(pos, 2.2, 2.0)
            m2 = g.math('GREATER_THAN', n, p['thr'])
            mask = g.math('MULTIPLY', m1, m2)
        else:
            continue
        col = g.mix(mask, col, g.ramp(keys, L))

    if spec.get('gloss'):
        key, rough, thr = spec['gloss']
        gl = g.node('ShaderNodeBsdfGlossy')
        gl.inputs['Roughness'].default_value = rough
        s2 = g.node('ShaderNodeShaderToRGB')
        g.link(gl.outputs[0], s2.inputs[0])
        b2 = g.node('ShaderNodeRGBToBW')
        g.link(s2.outputs['Color'], b2.inputs[0])
        m = g.math('GREATER_THAN', b2.outputs[0], thr)
        col = g.mix(m, col, lin(key))

    em = g.node('ShaderNodeEmission')
    g.link(col, em.inputs['Color'])
    out = g.node('ShaderNodeOutputMaterial')
    g.link(em.outputs[0], out.inputs['Surface'])


def upgrade_all(only=None):
    done = []
    for name, spec in SPECS.items():
        if only and name not in only:
            continue
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        build(m, spec)
        done.append(name)
    return done
