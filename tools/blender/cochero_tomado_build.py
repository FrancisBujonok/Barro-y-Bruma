# Barro y Bruma - the coachman taken (art_src/tomado/cochero_tomado.blend, Unity id CocheroTomado), 2026-12-24.
# If the hero does not bandage the coachman before the first time jump, he comes back as a Taken by the signpost
# (claude/capitulo-1-logica.md). He is the Taken of tomado_build.py with the coachman's colours and his dented
# top hat, so that he is recognised: slate frock-coat vest (the coachman's C_Levita), brown pinstripe trousers
# (C_Pantalon) and the stovepipe hat with the mourning crepe of cochero_build.py, tied to the head bone (it
# follows the Taken's tilted head; the hat band sits a little lower, the Taken's head is rounder).
#
# Rebuild (in Blender, with tomado.blend saved as cochero_tomado.blend and open):
#   g = {}; exec(open(TOOLS + 'cochero_tomado_build.py', encoding='utf-8').read(), g); g['render']()
# Renders 8 directions x idle, walk, attack, death into art_src/tomado/render_cochero (intermediate) and writes
# the sheets to Assets/Characters/CocheroTomado. Then in Unity: BrumaPx/Characters/Rebuild Blender Sets.
import bpy

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
TOOLS = ROOT + "\\tools\\blender\\"
HAT_Z0 = 1.662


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
    rekey('T_Chaleco', ['141210', '2f3436', '4f5a5c', '6e6c66'])
    rekey('T_Calzas', ['141210', '2a2420', '3d332b', '594a3c'])
    if bpy.data.objects.get('C_Galera') is None:
        pm = bpy.app.driver_namespace['pal_mat']
        # T_Boca: a palette material without the texture pass, safe to copy
        pm('C_Galera', ['141210', '141210', '2a2420', '6e6c66'], base='T_Boca')
        pm('C_Crespon', ['141210', '141210', '2a2420', '2a2420'], base='T_Boca')
        cb = dict(ns)
        exec(open(TOOLS + 'cochero_build.py', encoding='utf-8').read(), cb)
        cb['HAT_Z0'] = HAT_Z0
        cb['build_hat']()
        ns['to_bone'](bpy.data.objects['C_Galera'], 'head')     # the crepe band is a child of the hat


def render():
    g = {}
    exec(open(TOOLS + 'enemigos_retex.py', encoding='utf-8').read(), g)
    return g['run']('tomado', 'tomado_build.py', [(0, 'render_cochero', 'CocheroTomado')], infected=False,
                    before=extras)
