# Barro y Bruma - iconos de la recompensa del Rey Sapo (capitulo 1, etapa 5, 2026-12-24): su glandula, su cuero y el
# elixir de bilis que hace la curandera. Mismo metodo que hud_iconos_build.py (camara ortografica a 30 grados y 45 de
# giro, materiales de 4 tonos de la paleta). Se corre en Blender con heroe_referencia.blend abierto (NO guardarlo):
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_sapo.py", encoding="utf-8").read(), ns); ns['build']()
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

    # Glandula: una bolsa de carne aplastada y despareja, en dos lobulos, con el conducto cortado arriba (palido, como
    # una arteria), una tela de grasa por encima, venas violetas de Bruma gruesas y una vejiga de bilis verde al costado
    flesh, flesh2 = pal4('0def'), pal4('1def')
    vein = pal4('0jkk')
    parts = [
        P('sphere', 'gla_lobulo', coll, flesh, loc=(0.02, 0.0, 0.15), rot=(0, 0, 0.5), scale=(0.31, 0.22, 0.15), r=1, smooth=True),
        P('sphere', 'gla_lobulo2', coll, flesh2, loc=(-0.2, 0.12, 0.12), scale=(0.17, 0.15, 0.12), r=1, smooth=True),
        P('sphere', 'gla_grasa', coll, pal4('3gh9'), loc=(-0.06, -0.05, 0.27), rot=(0, 0, 0.4), scale=(0.11, 0.07, 0.03), r=1),
        P('cyl', 'gla_conducto', coll, pal4('efgh'), loc=(0.12, 0.04, 0.31), rot=(0.35, 0.45, 0), r1=0.055, r2=0.07, d=0.2, seg=10),
        P('cyl', 'gla_corte', coll, pal4('deoo'), loc=(0.16, 0.0, 0.41), rot=(0.35, 0.45, 0), r1=0.06, d=0.02, seg=10),
        P('sphere', 'gla_bilis', coll, pal4('1mn5'), loc=(-0.05, 0.22, 0.13), scale=(0.1, 0.09, 0.08), r=1, smooth=True),
        P('sphere', 'gla_gota', coll, pal4('1mn5'), loc=(0.2, -0.05, 0.36), scale=(0.035, 0.035, 0.05), r=1),
    ]
    for i, (a, l) in enumerate([(0.2, 0.3), (1.5, 0.26), (2.7, 0.22), (4.0, 0.28), (5.2, 0.2)]):
        parts.append(P('cyl', 'gla_vena%d' % i, coll, vein, loc=(math.cos(a) * 0.13, math.sin(a) * 0.09, 0.24),
                       rot=(math.pi / 2 - 0.5, 0, a + math.pi / 2), r1=0.03, d=l, seg=6))
    items['glandula_sapo'] = G('glandula_sapo', coll, parts)

    # Cuero: un rollo grueso y corto de piel verdosa y verrugosa, atado con dos tientos oscuros; en la punta se ve la
    # espiral del rollo con el lado de la carne, mas claro
    skin, wart = pal4('0amn'), pal4('mn59')
    ax = 0.6
    def along(t, up=0.0, side=0.0):
        return (t * math.cos(ax) - side * math.sin(ax), t * math.sin(ax) + side * math.cos(ax), 0.2 + up)
    parts = [
        P('cyl', 'cue_rollo', coll, skin, loc=along(0), rot=(0, math.pi / 2, ax), r1=0.2, d=0.5, seg=18),
        P('cyl', 'cue_carne', coll, pal4('3gh9'), loc=along(-0.251), rot=(0, math.pi / 2, ax), r1=0.185, d=0.02, seg=18),
        P('torus', 'cue_espiral1', coll, skin, loc=along(-0.262), rot=(0, math.pi / 2, ax), R=0.12, r=0.022),
        P('torus', 'cue_espiral2', coll, skin, loc=along(-0.262), rot=(0, math.pi / 2, ax), R=0.055, r=0.02),
        P('cube', 'cue_punta', coll, skin, loc=along(-0.05, 0.1, 0.16), rot=(0.9, 0, ax), scale=(0.34, 0.12, 0.025)),
    ]
    for i, (t, ang) in enumerate([(-0.17, 0.5), (-0.02, 1.4), (0.12, 0.8), (-0.1, 2.3), (0.06, 2.0), (0.18, 1.7), (-0.2, 1.5)]):
        parts.append(P('sphere', 'cue_verruga%d' % i, coll, wart,
                       loc=along(t, math.sin(ang) * 0.2, -math.cos(ang) * 0.2), scale=(0.045, 0.045, 0.04), r=1))
    for t in (-0.13, 0.13):
        parts.append(P('torus', 'cue_tiento%d' % (t > 0), coll, pal4('0123'), loc=along(t), rot=(0, math.pi / 2, ax), R=0.2, r=0.024))
    items['cuero_sapo'] = G('cuero_sapo', coll, parts)

    # Elixir de bilis: botella alta y panzona de vidrio oscuro, bilis verde amarillenta, corcho con lacre verde y
    # una tira de piel de sapo atada al cuello (para no confundirla con el brebaje redondo del medico)
    items['elixir_bilis'] = G('elixir_bilis', coll, [
        P('cyl', 'eli_vidrio', coll, pal4('a7c9'), loc=(0, 0, 0.17), r1=0.17, r2=0.15, d=0.34, seg=16),
        P('cyl', 'eli_liquido', coll, pal4('mn5h'), loc=(0, 0, 0.14), r1=0.175, r2=0.16, d=0.26, seg=16),
        P('sphere', 'eli_hombro', coll, pal4('a7c9'), loc=(0, 0, 0.34), scale=(0.15, 0.15, 0.08), r=1, smooth=True),
        P('cyl', 'eli_cuello', coll, pal4('a7c9'), loc=(0, 0, 0.45), r1=0.055, d=0.16, seg=10),
        P('cyl', 'eli_corcho', coll, pal4('3459'), loc=(0, 0, 0.55), r1=0.07, r2=0.06, d=0.07, seg=10),
        P('cyl', 'eli_lacre', coll, pal4('1mn5'), loc=(0, 0, 0.6), r1=0.08, d=0.04, seg=10),
        P('torus', 'eli_tira', coll, pal4('0amn'), loc=(0, 0, 0.42), R=0.065, r=0.024),
        P('cube', 'eli_tira_cola', coll, pal4('0amn'), loc=(0.09, -0.07, 0.36), rot=(0.4, 0.2, 0.7), scale=(0.03, 0.02, 0.12)),
    ])

    return ns['render_icons'](items)

