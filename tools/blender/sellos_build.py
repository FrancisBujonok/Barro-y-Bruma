# Barro y Bruma - los sellos de los trasfondos (claude/simbolos-y-eleccion.md): una medalla de plomo por oficio, como
# las insignias que se cosian a la capa, con la herramienta del oficio en laton. Se ven en la pagina de "Nueva partida".
# El mismo motivo, dibujado a 11 px, es el simbolo de los dialogos (tools/menu/simbolos.py).
# Se corre en Blender con cualquier archivo abierto (arma su propia escena y la borra al terminar; no guarda nada):
#   ns = {}; exec(open(r"...\tools\blender\sellos_build.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x en art_src/hud_mockups/render/sello_<id>.png; despues, fuera de Blender y desde BrumaPx:
#   python tools/menu/sellos.py        -> Assets/Resources/Hud/sellos_32.png
import bpy, bmesh, math, os
from mathutils import Matrix, Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
OUT = os.path.join(ROOT, r"art_src\hud_mockups\render")
LADO, F = 32, 4
ORDEN = ['sepulturero', 'ratero', 'herborista', 'barbero', 'desertor', 'penitente', 'buhonero', 'cazador']


def build(solo=None):
    kit = {}
    exec(open(os.path.join(ROOT, r"tools\blender\hud_iconos_build.py"), encoding="utf-8").read(), kit)
    P, pal4 = kit['_prim'], kit['pal4']
    win = bpy.context.window_manager.windows[0]
    antes = win.scene
    sc = bpy.data.scenes.new('Sellos')
    win.scene = sc
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = e
            break
        except TypeError:
            pass
    sc.view_settings.view_transform = 'Standard'
    sc.render.filter_size = 0.0          # sin suavizado: cada pixel del render es un tono de la paleta
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = LADO * F
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    cd = bpy.data.cameras.new('SelloCam')
    cd.type = 'ORTHO'
    cd.ortho_scale = 2.13            # el sello (radio 1) ocupa 30 de los 32 px
    cam = bpy.data.objects.new('SelloCam', cd)
    cam.location = (0, 0, 10)
    sc.collection.objects.link(cam)
    sc.camera = cam
    ld = bpy.data.lights.new('SelloLuz', 'SUN')
    ld.energy = 3.2
    ld.angle = 0.02
    luz = bpy.data.objects.new('SelloLuz', ld)
    luz.rotation_euler = Vector((0.75, -0.95, -0.9)).to_track_quat('-Z', 'Y').to_euler()     # de arriba a la izquierda
    sc.collection.objects.link(luz)

    plomo, fondo = pal4('6789'), pal4('0011')
    laton, oscuro = pal4('34gh'), pal4('0123')
    claro = pal4('45hi')

    def poly(name, coll, pts, z=0.1, h=0.16, mat=None, bev=0.05, T=None):
        bm = bmesh.new()
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
        f = bm.faces.new(vs)
        if f.normal.z < 0:
            f.normal_flip()
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, h), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.data.materials.append(mat or laton)
        o.location = (0, 0, z)
        if T is not None:
            o.matrix_world = T @ Matrix.Translation((0, 0, z))
        if bev:
            m = o.modifiers.new('b', 'BEVEL')
            m.width, m.segments, m.limit_method = bev, 2, 'ANGLE'
        return o

    def bar(name, coll, a, b, w, mat=None, z=0.1, h=0.15, w2=None, bev=0.05):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        w2 = w if w2 is None else w2
        return poly(name, coll, [tuple(a + n * w / 2), tuple(a - n * w / 2), tuple(b - n * w2 / 2), tuple(b + n * w2 / 2)], z, h, mat, bev)

    def ring(name, coll, c, R, r, mat=None, z=0.16, sx=1, sy=1):
        return P('torus', name, coll, mat or laton, loc=(c[0], c[1], z), scale=(sx, sy, 1), R=R, r=r, seg=24, rseg=8, smooth=True)

    def blob(name, coll, c, rx, ry, rz=0.16, mat=None, z=0.1, a=0):
        return P('sphere', name, coll, mat or laton, loc=(c[0], c[1], z), rot=(0, 0, a), scale=(rx, ry, rz), r=1, smooth=True, seg=18, rings=12)

    # ------------------------------------------------------------------------------------------ los motivos
    def sepulturero(c):
        bar('mango', c, (0, 0.44), (0, -0.05), 0.12)
        bar('puño', c, (-0.2, 0.52), (0.2, 0.52), 0.13)
        poly('hoja', c, [(-0.27, 0.02), (0.27, 0.02), (0.27, -0.3), (0.16, -0.5), (0, -0.62), (-0.16, -0.5), (-0.27, -0.3)], bev=0.1)
        bar('nervio', c, (0, 0.0), (0, -0.3), 0.09, z=0.24, h=0.05, mat=claro)

    def ratero(c):
        ring('ojo', c, (0, 0.36), 0.2, 0.075)
        bar('tija', c, (0, 0.18), (0, -0.62), 0.13)
        bar('diente1', c, (0.03, -0.54), (0.33, -0.54), 0.13)
        bar('diente2', c, (0.03, -0.27), (0.25, -0.27), 0.12)
        bar('collar', c, (-0.12, 0.1), (0.12, 0.1), 0.09, z=0.14)

    def herborista(c):
        bar('tallo', c, (0, -0.64), (0, 0.3), 0.085)
        for k, (y, l) in enumerate(((-0.28, 0.24), (0.06, 0.21))):
            for s in (-1, 1):
                a = math.radians(38)
                blob('hoja%d%d' % (k, s), c, (s * (0.05 + l * math.cos(a)), y + l * math.sin(a)), l, 0.1, a=s * a if s > 0 else math.pi - a)
        blob('punta', c, (0, 0.42), 0.12, 0.22)

    def barbero(c):
        for s in (-1, 1):
            poly('hoja%d' % s, c, [(s * 0.05, -0.12), (s * -0.07, -0.02), (s * 0.4, 0.62), (s * 0.42, 0.46)] if s > 0 else
                 [(-0.05, -0.12), (0.07, -0.02), (-0.4, 0.62), (-0.42, 0.46)], z=0.1 if s > 0 else 0.16, h=0.1, bev=0.02)
            bar('brazo%d' % s, c, (s * 0.02, -0.04), (s * -0.24, -0.3), 0.1, z=0.1 if s > 0 else 0.16, h=0.1, bev=0.02)
            ring('anillo%d' % s, c, (s * -0.33, -0.42), 0.145, 0.055)
        blob('clavo', c, (0, -0.05), 0.07, 0.07, 0.1, mat=claro, z=0.26)

    def desertor(c):
        # escudo de punta con su borde, partido por un tajo en zigzag; la mitad derecha cayo un poco
        zig = [(0.1, 0.56), (-0.03, 0.34), (0.12, 0.14), (-0.06, -0.08), (0.08, -0.28), (-0.04, -0.62)]
        izq = [(-0.5, 0.56), (-0.5, 0.02), (-0.42, -0.24), (-0.27, -0.45)]
        der = [(0.5, 0.56), (0.5, 0.02), (0.42, -0.24), (0.27, -0.45)]
        campo = pal4('1234')
        for s, borde in ((-1, izq), (1, der)):
            T = Matrix.Translation((s * 0.035, 0.0 if s < 0 else -0.09, 0))
            poly('borde%d' % s, c, borde + [(x + s * 0.03, y) for x, y in reversed(zig)], bev=0.05, T=T)
            dentro = [(x * 0.72, y * 0.74 + 0.01) for x, y in borde]
            poly('campo%d' % s, c, dentro + [(x + s * 0.12, y * 0.74) for x, y in reversed(zig[:-1])], z=0.25, h=0.03, mat=campo, bev=0, T=T)

    def penitente(c):
        bar('palo', c, (0, 0.6), (0, -0.62), 0.17)
        bar('brazo', c, (-0.36, 0.2), (0.36, 0.2), 0.16)
        n = 14                                       # las cuentas del rosario cuelgan de los brazos de la cruz
        for k in range(n + 1):
            a = math.pi * k / n
            x, y = -0.44 * math.cos(a), 0.12 - 0.5 * math.sin(a)
            if abs(x) > 0.13:
                blob('cuenta%d' % k, c, (x, y), 0.05, 0.05, 0.07, z=0.14)

    def buhonero(c):
        bar('pie', c, (0, 0.55), (0, -0.5), 0.1)
        bar('base', c, (-0.26, -0.55), (0.26, -0.55), 0.13)
        bar('cruz', c, (-0.46, 0.4), (0.46, 0.4), 0.09)
        blob('perilla', c, (0, 0.54), 0.09, 0.09, mat=claro)
        for s in (-1, 1):
            bar('hilo1%d' % s, c, (s * 0.44, 0.38), (s * 0.27, -0.02), 0.045, h=0.08, bev=0)
            bar('hilo2%d' % s, c, (s * 0.44, 0.38), (s * 0.6, -0.02), 0.045, h=0.08, bev=0)
            poly('plato%d' % s, c, [(s * 0.435 + 0.2 * math.cos(t), -0.02 + 0.17 * math.sin(t)) for t in
                                    [math.pi + math.pi * i / 10 for i in range(11)]], bev=0.03)

    def cazador(c):
        poly('palma', c, [(0, 0.03), (0.2, -0.06), (0.33, -0.3), (0.29, -0.46), (0.14, -0.48), (0, -0.42), (-0.14, -0.48),
                          (-0.29, -0.46), (-0.33, -0.3), (-0.2, -0.06)], bev=0.13, h=0.2)
        for x, y, a in ((-0.42, 0.02, 24), (-0.17, 0.32, 8), (0.17, 0.32, -8), (0.42, 0.02, -24)):
            blob('dedo', c, (x, y), 0.105, 0.17, a=math.radians(a), z=0.12)

    motivos = dict(sepulturero=sepulturero, ratero=ratero, herborista=herborista, barbero=barbero, desertor=desertor,
                   penitente=penitente, buhonero=buhonero, cazador=cazador)
    hechos = []
    for n, key in enumerate(ORDEN):
        if solo and key not in solo:
            continue
        coll = bpy.data.collections.new('Sello_' + key)
        sc.collection.children.link(coll)
        # la medalla: disco hundido, aro de plomo gastado a martillo y el ojal por donde se cose
        P('cyl', 'disco', coll, fondo, loc=(0, 0, 0), r1=0.93, d=0.12, seg=40)
        aro = P('torus', 'aro', coll, plomo, loc=(0, 0, 0.1), R=0.88, r=0.115, seg=48, rseg=10, smooth=True)
        for v in aro.data.vertices:                  # golpes: el aro no es un circulo perfecto
            a = math.atan2(v.co.y, v.co.x)
            v.co *= 1 + 0.012 * math.sin(3 * a + n) + 0.012 * math.sin(7 * a + 2.1 * n)
        motivos[key](coll)
        bpy.context.view_layer.update()
        path = os.path.join(OUT, 'sello_%s.png' % key)
        os.makedirs(OUT, exist_ok=True)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True, scene=sc.name)
        hechos.append(path)
        for o in list(coll.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(coll)
    win.scene = antes
    bpy.data.scenes.remove(sc)
    for o in (cam, luz):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.cameras.remove(cd)
    bpy.data.lights.remove(ld)
    return hechos
