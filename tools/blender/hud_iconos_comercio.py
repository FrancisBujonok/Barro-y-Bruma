# Barro y Bruma - iconos del comercio (capitulo 1, etapa 3, 2026-12-24): monedas, brebaje del medico y frasco del
# medico. Mismo metodo que hud_iconos_build.py (camara ortografica a 30 grados y 45 de giro, materiales de 4 tonos de
# la paleta). Se corre en Blender con heroe_referencia.blend abierto (NO guardarlo despues):
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_comercio.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/icon_<nombre>_<16|20>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Hud/icon_<nombre>_<px>.png
import bpy, math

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

    # Monedas: bolsa de cuero atada, una pila de cuatro monedas de plata gastada delante y una suelta
    parts = [P('sphere', 'mon_bolsa', coll, pal4('1234'), loc=(-0.05, 0.08, 0.2), scale=(0.27, 0.25, 0.24), r=1, smooth=True),
             P('cyl', 'mon_cuello', coll, pal4('1234'), loc=(-0.05, 0.08, 0.45), r1=0.08, r2=0.13, d=0.12, seg=12),
             P('sphere', 'mon_boca', coll, pal4('1234'), loc=(-0.05, 0.08, 0.53), scale=(0.15, 0.13, 0.06), r=1),
             P('torus', 'mon_cordel', coll, pal4('2349'), loc=(-0.05, 0.08, 0.42), R=0.09, r=0.028)]
    bx, by = 0.2, -0.22
    for i in range(4):
        parts.append(P('cyl', 'mon_pila%d' % i, coll, pal4('0678' if i % 2 == 0 else '1689'),
                       loc=(bx + 0.012 * (i % 2), by, 0.03 + i * 0.058), r1=0.18, d=0.055, seg=20))
    parts.append(P('cyl', 'mon_pila_cara', coll, pal4('789i'), loc=(bx, by, 0.03 + 3 * 0.058 + 0.03), r1=0.13, d=0.01, seg=16))
    parts.append(P('cyl', 'mon_pila_suelta', coll, pal4('0678'), loc=(bx - 0.36, by + 0.05, 0.02), r1=0.15, d=0.045, seg=16))
    items['monedas'] = G('monedas', coll, parts)

    # Brebaje del medico: matraz redondo con caldo verde oscuro, corcho y etiqueta atada (lo que "la frena")
    items['brebaje_medico'] = G('brebaje_medico', coll, [
        P('sphere', 'bre_vidrio', coll, pal4('a7c9'), scale=(0.27, 0.27, 0.25), r=1, smooth=True),
        P('sphere', 'bre_liquido', coll, pal4('1mn5'), loc=(0, 0, -0.01), scale=(0.278, 0.278, 0.22), r=1, smooth=True),
        P('cyl', 'bre_cuello', coll, pal4('a7c9'), loc=(0, 0, 0.33), r1=0.07, d=0.24, seg=12),
        P('cyl', 'bre_corcho', coll, pal4('3459'), loc=(0, 0, 0.48), r1=0.085, r2=0.07, d=0.09, seg=10),
        P('cube', 'bre_etiqueta', coll, pal4('589i'), loc=(0.2, -0.2, 0.18), rot=(0.2, 0.1, 0.6), scale=(0.2, 0.02, 0.13)),
        P('torus', 'bre_cordel', coll, pal4('2349'), loc=(0, 0, 0.3), R=0.075, r=0.02)])

    # Frasco del medico (el regalo "para el"): ampolla fina de vidrio violaceo, lacre negro con una gota, cinta roja
    items['frasco_medico'] = G('frasco_medico', coll, [
        P('sphere', 'fra_cuerpo', coll, pal4('jkk9'), scale=(0.15, 0.15, 0.3), r=1, smooth=True),
        P('cyl', 'fra_cuello', coll, pal4('jk79'), loc=(0, 0, 0.36), r1=0.05, d=0.2, seg=10),
        P('cyl', 'fra_lacre', coll, pal4('0012'), loc=(0, 0, 0.48), r1=0.085, d=0.07, seg=10),
        P('sphere', 'fra_gota', coll, pal4('0012'), loc=(0.06, -0.03, 0.42), scale=(0.035, 0.035, 0.06), r=1),
        P('torus', 'fra_cinta', coll, pal4('defo'), loc=(0, 0, 0.3), R=0.06, r=0.022)])

    return ns['render_icons'](items)
