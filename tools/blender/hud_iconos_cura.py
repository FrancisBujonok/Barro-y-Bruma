# Barro y Bruma - iconos de la cura del medico (capitulo 1, 2026-12-24): frasco vacio, agua del Lago Hondo, raiz de
# la turbera, musgo de la fosa y la cura. Mismo metodo que hud_iconos_build.py (camara ortografica a 30 grados y 45 de
# giro, materiales de 4 tonos de la paleta). Se corre en Blender con heroe_referencia.blend abierto (NO guardarlo):
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_cura.py", encoding="utf-8").read(), ns); ns['build']()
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

    # El frasco que da el medico: de vidrio claro (grises calidos, se lee vacio), corcho y una etiqueta en blanco.
    # Con agua del lago, el vidrio se oscurece hasta el hombro con el agua fria del lago y un brillo arriba
    def vial(name, water):
        glass = pal4('789i')
        parts = [
            P('cyl', name + '_vidrio', coll, glass, loc=(0, 0, 0.19), r1=0.16, r2=0.15, d=0.38, seg=14),
            P('sphere', name + '_hombro', coll, glass, loc=(0, 0, 0.38), scale=(0.15, 0.15, 0.06), r=1),
            P('cyl', name + '_cuello', coll, glass, loc=(0, 0, 0.45), r1=0.065, d=0.12, seg=10),
            P('cyl', name + '_corcho', coll, pal4('3459'), loc=(0, 0, 0.54), r1=0.075, r2=0.065, d=0.09, seg=10),
            P('cube', name + '_etiqueta', coll, pal4('59hi'), loc=(0.11, -0.11, 0.17), rot=(0, 0, math.radians(45)), scale=(0.1, 0.012, 0.075)),
        ]
        if water:
            parts.append(P('cyl', name + '_agua', coll, pal4('jabc'), loc=(0, 0, 0.165), r1=0.163, r2=0.153, d=0.31, seg=14))
            parts.append(P('cyl', name + '_brillo', coll, pal4('bcii'), loc=(0, 0, 0.322), r1=0.152, d=0.012, seg=14))
        return parts

    items['frasco_vacio'] = G('frasco_vacio', coll, vial('fv', False))
    # Agua del Lago Hondo: el mismo frasco lleno de agua oscura y fria
    items['agua_lago'] = G('agua_lago', coll, vial('ag', True))

    # Raiz de la turbera: una raiz gruesa y nudosa que cuelga en diagonal de un terron de turba negra (arriba a la
    # izquierda) y se afina hacia la punta (abajo a la derecha), con raicillas a los costados. Marrones medios para que
    # se lea sobre el fondo oscuro del HUD. La camara mira desde (+x, -y): la derecha de la pantalla es (+x, +y)
    rootm = pal4('345g')

    def seg(name, a, b, r1, r2, mat, n=8):
        d = [b[i] - a[i] for i in range(3)]
        l = math.sqrt(sum(v * v for v in d))
        th = math.acos(d[2] / l)
        ph = math.atan2(d[1], d[0])
        mid = tuple((a[i] + b[i]) / 2 for i in range(3))
        return P('cyl', name, coll, mat, loc=mid, rot=(0, th, ph), r1=r1, r2=r2, d=l, seg=n)

    top, knee, tip = (-0.17, -0.17, 0.5), (0.0, 0.0, 0.26), (0.19, 0.19, 0.02)
    parts = [
        seg('rai_tronco1', top, knee, 0.09, 0.065, rootm, 10),
        seg('rai_tronco2', knee, tip, 0.065, 0.02, rootm, 10),
        P('sphere', 'rai_nudo', coll, rootm, loc=knee, scale=(0.075, 0.075, 0.075), r=1),
        P('sphere', 'rai_turba', coll, pal4('0123'), loc=(-0.2, -0.2, 0.55), scale=(0.15, 0.15, 0.11), r=1),
        P('sphere', 'rai_turba2', coll, pal4('0123'), loc=(-0.12, -0.26, 0.5), scale=(0.08, 0.08, 0.07), r=1),
        seg('rai_raicilla1', (-0.08, -0.08, 0.38), (0.0, -0.18, 0.18), 0.04, 0.015, rootm, 6),
        seg('rai_raicilla2', (-0.05, -0.05, 0.33), (-0.18, 0.08, 0.16), 0.038, 0.015, rootm, 6),
        seg('rai_raicilla3', (0.06, 0.06, 0.18), (0.22, -0.02, 0.1), 0.035, 0.012, rootm, 6),
        seg('rai_raicilla4', (0.1, 0.1, 0.13), (0.04, 0.26, 0.04), 0.032, 0.012, rootm, 6),
    ]
    items['raiz_turbera'] = G('raiz_turbera', coll, parts)

    # Musgo de la fosa: un trozo de hueso largo con una mata de musgo verde oscuro que crece encima
    items['musgo_fosa'] = G('musgo_fosa', coll, [
        P('cyl', 'mus_hueso', coll, pal4('589i'), loc=(0, 0, 0.08), rot=(0, math.pi / 2, 0.6), r1=0.06, d=0.5, seg=10),
        P('sphere', 'mus_cabeza1', coll, pal4('589i'), loc=(0.21, 0.14, 0.08), scale=(0.085, 0.085, 0.075), r=1),
        P('sphere', 'mus_cabeza2', coll, pal4('589i'), loc=(-0.21, -0.14, 0.08), scale=(0.085, 0.085, 0.075), r=1),
        P('sphere', 'mus_mata', coll, pal4('1mn5'), loc=(0.0, 0.0, 0.16), scale=(0.24, 0.21, 0.13), r=1, smooth=True),
        P('sphere', 'mus_mata2', coll, pal4('1mn5'), loc=(-0.13, -0.07, 0.13), scale=(0.13, 0.12, 0.09), r=1, smooth=True),
        P('sphere', 'mus_brote', coll, pal4('mn59'), loc=(0.05, -0.02, 0.28), scale=(0.07, 0.07, 0.05), r=1),
    ])

    # La cura del medico: frasco esbelto con un caldo ambar rojizo, lacre negro y una etiqueta escrita a mano
    items['cura_medico'] = G('cura_medico', coll, [
        P('sphere', 'cur_cuerpo', coll, pal4('abc9'), loc=(0, 0, 0.18), scale=(0.15, 0.15, 0.2), r=1, smooth=True),
        P('sphere', 'cur_liquido', coll, pal4('defh'), loc=(0, 0, 0.15), scale=(0.152, 0.152, 0.16), r=1, smooth=True),
        P('cyl', 'cur_cuello', coll, pal4('abc9'), loc=(0, 0, 0.43), r1=0.05, d=0.2, seg=10),
        P('cyl', 'cur_lacre', coll, pal4('0012'), loc=(0, 0, 0.55), r1=0.075, d=0.06, seg=10),
        P('cube', 'cur_etiqueta', coll, pal4('59hi'), loc=(0.1, -0.1, 0.2), rot=(0, 0, math.radians(45)), scale=(0.11, 0.012, 0.1)),
        P('cube', 'cur_letra', coll, pal4('0011'), loc=(0.106, -0.106, 0.22), rot=(0, 0, math.radians(45)), scale=(0.07, 0.006, 0.012)),
        P('torus', 'cur_cordel', coll, pal4('2349'), loc=(0, 0, 0.4), R=0.06, r=0.02),
    ])

    return ns['render_icons'](items)
