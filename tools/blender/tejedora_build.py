# Barro y Bruma - the weaver of Cenizal (art_src/aldeanos/tejedora.blend, Unity id Tejedora), 2026-12-28.
# The sister of the village woman, nailed up with their sick father in the house of the loom at the second time jump
# (claude/perdibles-cap1.md). She is the woman of aldeanos_build.py with the RED scarf of the infected woman
# (Infectado2), on purpose: if the hero comes too late, the infected woman with the red scarf inside is her. She
# stoops more than her sister (days without sleep) and her portrait is thinner, with heavier lids.
#
# Rebuild (in Blender):
#   g = {}; exec(open(TOOLS + 'tejedora_build.py', encoding='utf-8').read(), g); g['open_copy'](); g['render']()
#   when it is done (driver_namespace['RETEX']['done']):  g['portraits']()
# Writes Assets/Characters/Tejedora and Assets/Resources/Retratos/tejedora_*.png. Then in Unity:
# BrumaPx/Characters/Rebuild Blender Sets.
import bpy, os

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
TOOLS = ROOT + "\\tools\\blender\\"
BLEND = ROOT + "\\art_src\\aldeanos\\tejedora.blend"
RED = ['141210', '3e1a18', '6b2a24', '8f4a36']


def open_copy():
    """Opens tejedora.blend (the first time, a copy of aldeanos.blend)."""
    if not os.path.exists(BLEND):
        bpy.ops.wm.open_mainfile(filepath=ROOT + "\\art_src\\aldeanos\\aldeanos.blend")
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    else:
        bpy.ops.wm.open_mainfile(filepath=BLEND)


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def extras(ns):
    """Called by enemigos_retex.run before the texture pass (idempotent): the villager's living colours, red scarf."""
    ns['extras'](ns)
    m = bpy.data.materials['I_Panuelo']
    m['base_keys'] = list(RED)
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB' and not n.get('tex_pass'):
            for e, h in zip(n.color_ramp.elements, RED):
                e.color = _lin(h)
    ns['STYLES'][2] = dict(ns['STYLES'][2], hunch=11)


def render():
    g = {}
    exec(open(TOOLS + 'enemigos_retex.py', encoding='utf-8').read(), g)
    return g['run']('aldeanos', 'aldeanos_build.py', [(2, 'render_tejedora', 'Tejedora')], infected=False,
                    before=extras)


def portraits():
    """Three moods, from the aldeana's set-up with a thinner, more tired face."""
    a = {}
    exec(open(TOOLS + 'aldeanos_build.py', encoding='utf-8').read(), a)
    p = dict(a['PORTRAITS'][2], key='tejedora')
    p['face'] = dict(p['face'], flat=0.3, jaw=0.3, chin=0.2, cheek=0.06, socket=0.2, nose_len=0.38, folds=0.35,
                     forehead=0.45, crows=0.5, mouth_w=0.2, lip=0.65)
    p['moods'] = dict(neutral=dict(lid=0.58, brow_in=0.7, brow_out=-0.2, smile=-0.3, gaze=(0.3, -0.1)),
                      amable=dict(lid=0.56, low_lid=0.45, brow_in=0.6, brow_out=-0.1, smile=0.35, gaze=(0.35, 0.0)),
                      tenso=dict(lid=0.9, brow_in=1.0, brow_out=-0.3, brow_knit=0.6, smile=-0.6, open=0.35,
                                 gaze=(0.5, 0.2)))
    a['PORTRAITS'][2] = p
    return a['portraits']((2,))
