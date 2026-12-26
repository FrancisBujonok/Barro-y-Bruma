# Barro y Bruma - iconos de los trasfondos (2026-12-25): las seis armas nuevas, el cuchillo del cirujano, las ganzuas
# y el rosario. Mismo metodo que hud_iconos_build.py. Las armas salen de los modelos del heroe
# (hero_weapons_build.py), engrosadas para que el mango no se pierda a 16 px y puestas en diagonal de cara a la camara.
# Se corre en Blender con heroe_referencia.blend abierto (no hace falta guardarlo):
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_armas.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/icon_<nombre>_<16|20>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Hud/icon_<nombre>_<px>.png
import bpy, math
from mathutils import Matrix, Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"

# tonos de cada material a tamano de icono (de sombra a luz), y cuanto se engrosa cada arma (ancho, fondo)
TONOS = {'W_Acero': 'b89i', 'W_Filo': '89ii', 'W_Hierro': 'abc8', 'W_Madera': '1234', 'W_MaderaClara': '2345',
         'W_Cuero': '0123', 'W_Trapo': '789i'}
GRUESO = {'cuchillo': (1.75, 1.7), 'hoz': (1.0, 1.9), 'garrote': (1.7, 1.7), 'hachuela': (1.35, 1.6),
          'pala': (1.35, 1.6)}
TUBO = {'hoz': 1.7, 'hachuela': 1.35, 'pala': 1.5}      # los mangos, aparte


def build():
    ns = {}
    exec(open(ROOT + r"\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
    ns['cleanup']()
    src = bpy.context.window.scene
    src_name = src.name
    sc = bpy.data.scenes.new('Iconos')
    bpy.context.window.scene = sc
    try:
        sc.render.engine = src.render.engine
        sc.view_settings.view_transform = src.view_settings.view_transform
        sun = bpy.data.objects.get('Sol')
        if sun:
            sc.collection.objects.link(sun)
        coll = bpy.data.collections.new('IconItems')
        sc.collection.children.link(coll)
        P, G, pal4 = ns['_prim'], ns['_group'], ns['pal4']
        rot = Matrix.Rotation(math.radians(45), 3, 'Z') @ Matrix.Rotation(math.radians(60), 3, 'X')
        right, up, out = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, 1))
        items = {}

        def facing(ang, tilt=0.0):
            """Marco de un arma: la punta (-Z) hacia el angulo dado de la pantalla, el filo (+X) a su derecha."""
            a = math.radians(ang)
            tip = right * math.cos(a) + up * math.sin(a)
            side = right * math.sin(a) - up * math.cos(a)
            M = Matrix((side, (-tip).cross(side), -tip)).transposed()
            return M @ Matrix.Rotation(math.radians(tilt), 3, 'Z')

        def weapon(id_, key=None, ang=45, tilt=14, tones=None, flip=False):
            parts = []
            M = facing(ang, tilt)
            gx, gy = GRUESO[id_]
            for o in [o for o in bpy.data.objects if o.name.startswith(id_ + '_') and o.parent and o.parent.name == 'W_' + id_]:
                if o.name.endswith('_Estela'):
                    continue
                me = o.data.copy()
                mat = o.data.materials[0].name
                tube = mat in ('W_Madera', 'W_MaderaClara', 'W_Cuero', 'W_Trapo') and id_ in TUBO
                for v in me.vertices:
                    if tube:
                        v.co.x *= TUBO[id_]
                        v.co.y *= TUBO[id_]
                    else:
                        v.co.x *= gx
                        v.co.y *= gy
                    if flip:
                        v.co.x = -v.co.x
                if flip:
                    me.flip_normals()
                me.transform(M.to_4x4())
                me.materials.clear()
                me.materials.append(pal4((tones or TONOS)[mat]))
                c = bpy.data.objects.new('ic_' + (key or id_) + o.name, me)
                coll.objects.link(c)
                parts.append(c)
            items[key or id_] = G(key or id_, coll, parts)

        weapon('cuchillo')
        # el del cirujano: el mismo, de mango claro de hueso
        weapon('cuchillo', 'cuchillo_cirujano', tones=dict(TONOS, W_Cuero='589i', W_Hierro='defo'))
        weapon('hoz', ang=60, flip=True)
        weapon('garrote')
        weapon('hachuela', ang=55)
        weapon('pala')

        def at(x, y, z=0.0):
            return right * x + up * y + out * z

        # Cayado: a esta escala el del heroe es un palito; aca, el gancho grande y el palo corto
        d2, n2 = Vector((0.42, 0.9075)), Vector((0.9075, -0.42))
        a0, a1 = Vector((-0.24, -0.52)), Vector((-0.24, -0.52)) + d2 * 0.72
        line = [a0.lerp(a1, k / 14.0) for k in range(15)]
        line += [a1 + n2 * 0.15 - n2 * 0.15 * math.cos(math.radians(t)) + d2 * 0.17 * math.sin(math.radians(t)) for t in range(12, 214, 12)]
        parts = []
        for k, q in enumerate(line):
            o = P('sphere', 'cay_p', coll, pal4('789i' if k in (12, 13) else '0123' if k in (5, 6, 7) else '345g'), r=0.058, seg=10, rings=8)
            o.location = at(q.x, q.y)
            parts.append(o)
        items['cayado'] = G('cayado', coll, parts)

        # Ganzuas: un aro de hierro con tres varillas en abanico, cada una con la punta doblada distinta
        parts = []
        ring = P('torus', 'gan_aro', coll, pal4('0678'), R=0.15, r=0.035, seg=20)
        ring.matrix_world = Matrix.Translation(at(-0.17, 0.17)) @ rot.to_4x4()
        parts.append(ring)
        for k, ang in enumerate((-20, -45, -70)):
            a = math.radians(ang)
            d = Vector((math.cos(a), math.sin(a)))
            p0, p1 = Vector((-0.17, 0.17)) + d * 0.13, Vector((-0.17, 0.17)) + d * (0.60 if k != 1 else 0.72)
            n = Vector((-d.y, d.x)) * (1 if k == 0 else -1)
            for (a0, b0, r) in ((p0, p1, 0.030), (p1 - d * 0.01, p1 + n * 0.10, 0.030)):
                A, B = at(*a0), at(*b0)
                v = B - A
                o = P('cyl', 'gan_v', coll, pal4('bc9i'), r1=r, d=v.length, seg=8)
                o.matrix_world = Matrix.Translation((A + B) / 2) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                parts.append(o)
        items['ganzuas'] = G('ganzuas', coll, parts)

        # Rosario: cuentas de hueso en lazo y una cruz de madera colgando
        parts = []
        for k in range(14):
            a = 2 * math.pi * (k + 0.5) / 14 - math.pi / 2
            x, y = 0.25 * math.cos(a), 0.24 + 0.22 * math.sin(a)
            o = P('sphere', 'ros_c', coll, pal4('789i' if k % 2 else '589i'), r=0.060, seg=10, rings=8)
            o.location = at(x, y)
            parts.append(o)
        for (x, y, w, h) in ((0, -0.30, 0.13, 0.56), (0, -0.22, 0.42, 0.13)):
            o = P('cube', 'ros_cruz', coll, pal4('345g'))
            o.matrix_world = Matrix.Translation(at(x, y, 0.12)) @ rot.to_4x4() @ Matrix.Diagonal((w, h, 0.06, 1))
            parts.append(o)
        items['rosario'] = G('rosario', coll, parts)
        return ns['render_icons'](items)
    finally:
        bpy.context.window.scene = bpy.data.scenes[src_name]
        ns['cleanup']()
