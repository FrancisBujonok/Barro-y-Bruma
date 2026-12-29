# Barro y Bruma - iconos de los ocho abrigos (claude/abrigos.md, 2026-12-29). Salen de los mismos modelos que viste el
# heroe: se copian ya posados (quieto, de pie), sin el cuerpo, y se retratan con la camara de los iconos.
# Se corre con heroe_referencia.blend abierto y sin ningun render andando; no guarda nada:
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_abrigos.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/icon_<id>_<16|20>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Hud/icon_<id>_<px>.png
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"

# desde donde se mira cada uno, en grados: 40 es bien de frente y 215 bien de espalda
FRENTE, ESPALDA = 40, 215
GIRO = {'capote_luto': 200, 'capa_corta': ESPALDA, 'manto_hierbas': ESPALDA, 'delantal_cirujano': FRENTE,
        'capa_roja': ESPALDA, 'sayal_penitente': ESPALDA, 'gaban_buhonero': 200, 'piel_lobo': ESPALDA}
FUERA = {'delantal_cirujano': ('delantal_Cofia', 'delantal_Casaca')}      # con la cofia y la casaca parecia un hongo
CLARO = {'C_Sombrero': 'C_Luto'}       # el sombrero negro no se despega del fondo de la casilla: un tono mas claro
LUZ = (-0.23, 0.87, -0.85)
ANCHO, ALTO = 1.3, 0.9         # mas anchas y mas bajas que las del heroe: llenan mejor el cuadrado


def build(only=None, giro=None, sizes=(16, 20), tag=''):
    g = bpy.app.driver_namespace['HL_reload']()
    ns = {}
    exec(open(ROOT + r"\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
    win = bpy.context.window_manager.windows[0]
    antes = win.scene
    clips = g['add_rolls'](g['CLIPS'])
    g['pose_all'](clips['idle'], 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    copias = {}
    for coat, objs in g['COAT_OBJECTS'].items():
        if only and coat not in only:
            continue
        nombres = objs if isinstance(objs, list) else sorted(o.name for o in bpy.data.objects if o.name.startswith(objs))
        copias[coat] = []
        for n in nombres:
            if n in FUERA.get(coat, ()):
                continue
            src = bpy.data.objects[n]
            ev = src.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            me.transform(src.matrix_world)
            for k, m in enumerate(me.materials):
                if m and m.name in CLARO:
                    me.materials[k] = bpy.data.materials[CLARO[m.name]]
            copias[coat].append((n, me))
    sc = bpy.data.scenes.new('IconosAbrigos')
    win.scene = sc
    sc.render.engine = antes.render.engine
    sc.view_settings.view_transform = antes.view_settings.view_transform
    sc.render.filter_size = 0.0
    coll = bpy.data.collections.new('IconItems')
    sc.collection.children.link(coll)
    # luz propia, de frente y desde arriba a la izquierda de la imagen: la del heroe deja el frente en sombra
    ld = bpy.data.lights.new('AbrigosLuz', 'SUN')
    ld.energy, ld.angle = 3.4, 0.02
    luz = bpy.data.objects.new('AbrigosLuz', ld)
    luz.rotation_euler = Vector(LUZ).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(luz)
    hechos, mallas = [], []
    for coat, partes in copias.items():
        obs = []
        for n, me in partes:
            o = bpy.data.objects.new('ic_' + n, me)
            coll.objects.link(o)
            obs.append(o)
            mallas.append(me)
        items = {coat + tag: ns['_group'](coat, coll, obs)}
        a = (giro or GIRO)[coat]
        # se gira la prenda y no la camara, para que la luz siempre venga de arriba a la izquierda
        for o in obs:
            o.matrix_world = Matrix.Diagonal((ANCHO, ANCHO, ALTO, 1.0)) @ Matrix.Rotation(a * 0.0174533, 4, 'Z')
        hechos += ns['render_icons'](items, sizes=sizes)
        for o in obs + [items[coat + tag]]:
            bpy.data.objects.remove(o, do_unlink=True)
    win.scene = antes
    bpy.data.objects.remove(luz, do_unlink=True)
    bpy.data.lights.remove(ld)
    bpy.data.collections.remove(coll)
    bpy.data.scenes.remove(sc)
    for me in mallas:
        bpy.data.meshes.remove(me)
    return hechos
