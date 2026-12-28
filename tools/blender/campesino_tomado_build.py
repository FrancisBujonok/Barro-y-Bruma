# Barro y Bruma - the farmhand taken (art_src/tomado/campesino_tomado.blend, Unity id CampesinoTomado), 2026-12-28.
# If the hero does not cure the farmhand of Cenizal before the second time jump, he is the Taken of the burnt field
# (claude/perdibles-cap1.md). Like the coachman (cochero_tomado_build.py) he is the Taken of tomado_build.py, dressed
# so that he is recognised: the straw hair, the ragged shirt, the rope belt and the bare feet of the farmhand
# (build_campesino of infectado_build.py, the body the villager of aldeanos_build.py was made from).
#
# Rebuild (in Blender):
#   g = {}; exec(open(TOOLS + 'campesino_tomado_build.py', encoding='utf-8').read(), g); g['open_copy'](); g['render']()
# Renders 8 directions x idle, walk, attack, death into art_src/tomado/render_campesino (intermediate) and writes
# the sheets to Assets/Characters/CampesinoTomado. Then in Unity: BrumaPx/Characters/Rebuild Blender Sets.
import bpy, os

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
TOOLS = ROOT + "\\tools\\blender\\"
BLEND = ROOT + "\\art_src\\tomado\\campesino_tomado.blend"

SHIRT = ['2a2420', '594a3c', '7a6650', '9c8a70']
SKIN = ['3d332b', '7a6650', 'b08a6a', 'd2ac88']


def open_copy():
    """Opens campesino_tomado.blend (the first time, a copy of tomado.blend)."""
    if not os.path.exists(BLEND):
        bpy.ops.wm.open_mainfile(filepath=ROOT + "\\art_src\\tomado\\tomado.blend")
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    else:
        bpy.ops.wm.open_mainfile(filepath=BLEND)


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def extras(ns):
    """Called by enemigos_retex.run before the texture pass (idempotent)."""
    def rekey(name, keys):
        m = bpy.data.materials[name]
        m['base_keys'] = list(keys)          # the texture pass builds its ramps from these
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB' and not n.get('tex_pass'):
                for e, h in zip(n.color_ramp.elements, keys):
                    e.color = _lin(h)
    rekey('T_Chaleco', SHIRT)                                    # no vest: the shirt goes all the way down
    rekey('T_Calzas', ['141210', '2a2420', '3d332b', '594a3c'])
    if bpy.data.objects.get('I3_Pelo') is None:
        pm = bpy.app.driver_namespace['pal_mat']
        # T_Boca: a palette material without the texture pass, safe to copy
        pm('I_PeloPaja', ['141210', '3d332b', '594a3c', '7a6650'], base='T_Boca')
        pm('I_Camisa', SHIRT, base='T_Boca')
        pm('I_Soga', ['2a2420', '594a3c', '7a6650', '9c8a70'], base='T_Boca')
        pm('I_Piel', SKIN, base='T_Boca')
        cb = dict(ns)
        exec(open(TOOLS + 'infectado_build.py', encoding='utf-8').read(), cb)
        cb['build_campesino']()
    # his own hair, sleeves and feet instead of the plain Taken's hair, sleeves and boots; bare forearms
    for n in ('T_Pelo', 'T_Manga.R', 'T_Manga.L', 'Boots'):
        o = bpy.data.objects.get(n)
        if o is not None:
            o.hide_render = o.hide_viewport = True
    for n in ('T_Puno.R', 'T_Puno.L'):
        bpy.data.objects[n].data.materials[0] = bpy.data.materials['T_Piel']


def render():
    g = {}
    exec(open(TOOLS + 'enemigos_retex.py', encoding='utf-8').read(), g)
    return g['run']('tomado', 'tomado_build.py', [(0, 'render_campesino', 'CampesinoTomado')], infected=False,
                    before=extras)
