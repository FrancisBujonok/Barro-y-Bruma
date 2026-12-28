# Barro y Bruma - iconos de las prendas que faltaban (pendiente de claude/hud-mockups.md, 2026-12-28): mangas y
# polainas de cuero, mangas y grebas de malla. Mismo metodo que hud_iconos_build.py (camara a 30 grados y 45 de giro,
# materiales de 4 tonos de la paleta). Se corre en Blender con cualquier archivo abierto; no guarda nada:
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_prendas.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/icon_<id>_<16|20>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Hud/icon_<id>_<px>.png
import bpy, math
from mathutils import Matrix, Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"


def build():
    ns = {}
    exec(open(ROOT + r"\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
    win = bpy.context.window_manager.windows[0]
    antes = win.scene
    sc = bpy.data.scenes.new('IconosPrendas')
    win.scene = sc
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = e
            break
        except TypeError:
            pass
    sc.view_settings.view_transform = 'Standard'
    sc.render.filter_size = 0.0
    ld = bpy.data.lights.new('PrendasLuz', 'SUN')
    ld.energy, ld.angle = 3.4, 0.02
    luz = bpy.data.objects.new('PrendasLuz', ld)
    luz.rotation_euler = Vector((-0.12, 1.1, -0.85)).to_track_quat('-Z', 'Y').to_euler()     # arriba a la izquierda de la imagen
    sc.collection.objects.link(luz)
    coll = bpy.data.collections.new('IconItems')
    sc.collection.children.link(coll)
    P, G, pal4 = ns['_prim'], ns['_group'], ns['pal4']
    cuero, correa = pal4('134g'), pal4('0123')
    laton = pal4('45hi')
    lado = Vector((1, 1, 0)).normalized()            # la derecha de la imagen, con la camara a 45 grados
    items = {}

    def tubo(name, base, r1, r2, d, mat, lean=0.0, aplasta=0.86):
        """Un caño de cuero parado: boca oscura arriba y un poco inclinado hacia afuera."""
        parts = [P('cyl', name, coll, mat, r1=r1, r2=r2, d=d, seg=18, smooth=False),
                 P('cyl', name + '_boca', coll, pal4('0001'), loc=(0, 0, d / 2 + 0.004), r1=r2 * 0.82, d=0.01, seg=18),
                 P('torus', name + '_ribete', coll, mat, loc=(0, 0, d / 2), R=r2, r=0.03)]
        T = Matrix.Translation(base) @ Matrix.Rotation(lean, 4, Vector((1, -1, 0)).normalized())
        return parts, T

    def poner(parts, T):
        bpy.context.view_layer.update()
        for o in parts:
            o.matrix_world = T @ o.matrix_world
        return parts

    def correas(name, zs, rs, hebilla=laton):
        out = []
        for k, (z, r) in enumerate(zip(zs, rs)):
            out.append(P('cyl', '%s_correa%d' % (name, k), coll, correa, loc=(0, 0, z), r1=r + 0.02, d=0.085, seg=18))
            out.append(P('cube', '%s_hebilla%d' % (name, k), coll, hebilla, loc=(0.0, -r - 0.03, z), scale=(0.1, 0.05, 0.11)))
        return out

    # Mangas: dos brazales cortos, mas anchos en el codo, con dos correas cada uno
    todo = []
    for s in (-1, 1):
        parts, T = tubo('manga%d' % s, lado * (0.26 * s) + Vector((0, 0, 0.07 * s)), 0.15, 0.225, 0.8, cuero, lean=0.13 * s)
        parts += correas('manga%d' % s, (-0.2, 0.14), (0.172, 0.203))
        todo += poner(parts, T)
    items['mangas_cuero'] = G('mangas_cuero', coll, todo)

    # Polainas: dos cañas largas que se abren abajo sobre el empeine, con tres correas
    todo = []
    for s in (-1, 1):
        parts, T = tubo('polaina%d' % s, lado * (0.25 * s) + Vector((0, 0, -0.03 * s)), 0.17, 0.215, 0.95, cuero, lean=0.05 * s)
        parts.append(P('cyl', 'polaina%d_empeine' % s, coll, cuero, loc=(0, 0, -0.5), r1=0.25, r2=0.17, d=0.14, seg=18))
        parts += correas('polaina%d' % s, (-0.26, 0.02, 0.3), (0.185, 0.198, 0.21))
        todo += poner(parts, T)
    items['polainas_cuero'] = G('polainas_cuero', coll, todo)

    # De malla: las mismas piezas en hierro, con las hileras de anillas marcadas y sin correas
    malla, fila = pal4('1678'), pal4('0016')

    def anillas(name, z0, z1, r0, r1, paso=0.115):
        n = int((z1 - z0) / paso) + 1
        return [P('cyl', '%s_fila%d' % (name, k), coll, fila, loc=(0, 0, z0 + k * paso),
                  r1=r0 + (r1 - r0) * k / max(1, n - 1) + 0.012, d=0.034, seg=18) for k in range(n)]

    todo = []
    for s in (-1, 1):
        parts, T = tubo('mangam%d' % s, lado * (0.26 * s) + Vector((0, 0, 0.07 * s)), 0.15, 0.225, 0.8, malla, lean=0.13 * s)
        parts += anillas('mangam%d' % s, -0.31, 0.33, 0.158, 0.218)
        todo += poner(parts, T)
    items['mangas_malla'] = G('mangas_malla', coll, todo)

    todo = []
    for s in (-1, 1):
        parts, T = tubo('greba%d' % s, lado * (0.25 * s) + Vector((0, 0, -0.03 * s)), 0.17, 0.215, 0.95, malla, lean=0.05 * s)
        parts.append(P('cyl', 'greba%d_empeine' % s, coll, malla, loc=(0, 0, -0.5), r1=0.25, r2=0.17, d=0.14, seg=18))
        parts += anillas('greba%d' % s, -0.36, 0.4, 0.175, 0.212)
        todo += poner(parts, T)
    items['grebas_malla'] = G('grebas_malla', coll, todo)

    done = ns['render_icons'](items)
    win.scene = antes
    for o in list(coll.objects) + [luz]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(coll)
    bpy.data.scenes.remove(sc)
    bpy.data.lights.remove(ld)
    return done
