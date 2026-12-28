# Barro y Bruma - icono del dedal de Ines (claude/perdibles-cap1.md, 2026-12-28): lo que el hombre del pozo ata a la
# soga. Mismo metodo que hud_iconos_build.py (camara ortografica a 30 grados y 45 de giro, materiales de 4 tonos de la
# paleta). Se corre en Blender con heroe_referencia.blend abierto (NO guardarlo):
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_perdibles.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/icon_dedal_ines_<16|20>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Hud/icon_dedal_ines_<px>.png
import bpy, math
from mathutils import Matrix, Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"


def build():
    ns = {}
    exec(open(ROOT + r"\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
    ns['cleanup']()
    src = bpy.data.scenes['BrumaSprite']
    sc = bpy.data.scenes.new('Iconos')
    bpy.context.window.scene = sc
    sc.render.engine = src.render.engine
    sc.view_settings.view_transform = src.view_settings.view_transform
    sun = bpy.data.objects.get('Sol')
    if sun:
        sc.collection.objects.link(sun)
    coll = bpy.data.collections.new('IconItems')
    sc.collection.children.link(coll)
    P, G, pal4 = ns['_prim'], ns['_group'], ns['pal4']
    items = {}

    # Dedal de plata gastada, volcado hacia atras para que se vea la boca oscura (parado se leia como una campana):
    # copa angosta, dos hileras de hoyuelos, el borde vuelto y un hilo rojo que sale de adentro
    silver = pal4('679i')
    parts = [
        P('cyl', 'ded_cuerpo', coll, silver, loc=(0, 0, 0.27), r1=0.21, r2=0.16, d=0.4, seg=16),
        P('sphere', 'ded_copa', coll, silver, loc=(0, 0, 0.465), scale=(0.162, 0.162, 0.11), r=1, smooth=True),
        P('torus', 'ded_borde', coll, pal4('789i'), loc=(0, 0, 0.075), R=0.21, r=0.034),
        P('cyl', 'ded_boca', coll, pal4('0001'), loc=(0, 0, 0.062), r1=0.195, d=0.03, seg=16),
        P('torus', 'ded_hilo', coll, pal4('defo'), loc=(0.13, 0.0, -0.02), rot=(math.radians(70), 0, math.radians(45)), R=0.12, r=0.026),
    ]
    for row, (z, r, n) in enumerate(((0.41, 0.176, 7), (0.27, 0.2, 7))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * row) / n
            parts.append(P('sphere', 'ded_hoyo%d_%d' % (row, k), coll, pal4('6666'),
                           loc=(r * math.cos(a), r * math.sin(a), z), scale=(0.046, 0.046, 0.046), r=1))
    # la camara mira desde (+x, -y): girar sobre la derecha de la pantalla lleva la copa hacia atras
    piv = Vector((0, 0, 0.27))
    turn = (Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-62), 4, Vector((1, 1, 0)).normalized())
            @ Matrix.Rotation(math.radians(20), 4, Vector((1, -1, 0)).normalized()) @ Matrix.Translation(-piv))
    bpy.context.view_layer.update()
    for o in parts:
        o.matrix_world = turn @ o.matrix_world
    items['dedal_ines'] = G('dedal_ines', coll, parts)
    return ns['render_icons'](items)
