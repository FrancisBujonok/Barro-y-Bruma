# Barro y Bruma - loads the Blender hero tools into one namespace (run inside Blender, heroe_referencia.blend open):
#   exec(open(r"C:\Users\franc\Documents\PixelGame\BrumaPx\tools\blender\hero_load.py", encoding='utf-8').read())
#   g = bpy.app.driver_namespace['HL_reload']()       # g['CLIPS'] has every clip (sword, sheathed and axe)
# Reloading reads the files again, so changes to them take effect without restarting Blender.
import bpy, os

HERO_TOOLS = r"C:\Users\franc\Documents\PixelGame\BrumaPx\tools\blender"
HERO_FILES = ['hero_pose.py', 'hero_render.py', 'hero_clips.py', 'hero_layers.py', 'hero_lanes.py', 'hero_stack.py', 'hero_cloak_sim.py']


def HL_reload():
    g = {'__name__': 'hero_tools'}
    for f in HERO_FILES:
        with open(os.path.join(HERO_TOOLS, f), encoding='utf-8') as fh:
            exec(compile(fh.read(), f, 'exec'), g)
    g['CLIPS'] = g['build']()
    bpy.app.driver_namespace['HL'] = g
    return g


bpy.app.driver_namespace['HL_reload'] = HL_reload
