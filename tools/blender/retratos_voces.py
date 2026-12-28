# Barro y Bruma - los recuadros de dialogo de quien no se ve (claude/perdibles-cap1.md, 2026-12-28):
#   pozo    mirando hacia abajo por el pozo seco: anillos de piedra que se oscurecen, la soga y el balde al fondo
#   puerta  la puerta tapiada de la casa del telar: tablas, y unos dedos manchados de tinte violeta entre ellas
# Materiales de 4 tonos de la paleta de hud_iconos_build.py. Se corre en Blender con heroe_referencia.blend abierto
# (NO guardarlo):
#   ns = {}; exec(open(r"...\tools\blender\retratos_voces.py", encoding="utf-8").read(), ns); ns['build']()
# Deja los renders 4x (256) en art_src/hud_mockups/render/voz_<nombre>.png; despues se bajan con
#   python tools/blender/pixelize.py <render> Assets/Resources/Retratos/<nombre>_neutral.png
# (el HUD usa la cara neutral cuando no hay otra).
import bpy, math, os, random
from mathutils import Vector

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
OUT = ROOT + r"\art_src\hud_mockups\render"


def _scene(ns, name):
    old = bpy.data.scenes.get(name)
    src = bpy.data.scenes['BrumaSprite']
    if old:
        if bpy.context.window.scene == old:
            bpy.context.window.scene = src
        bpy.data.scenes.remove(old)
    sc = bpy.data.scenes.new(name)
    bpy.context.window.scene = sc
    sc.render.engine = src.render.engine
    sc.view_settings.view_transform = src.view_settings.view_transform
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 256
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    coll = bpy.data.collections.new(name)
    sc.collection.children.link(coll)
    return sc, coll


def _sun(sc, name, direction, energy=3.0):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.angle = 0.0
    o = bpy.data.objects.new(name, ld)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat('-Z', 'Y')
    sc.collection.objects.link(o)


def _cam(sc, name, loc, look, **kw):
    cd = bpy.data.cameras.new(name)
    for k, v in kw.items():
        setattr(cd, k, v)
    o = bpy.data.objects.new(name, cd)
    o.location = loc
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(look) - Vector(loc)).normalized().to_track_quat('-Z', 'Y')
    sc.collection.objects.link(o)
    sc.camera = o


def well(ns):
    sc, coll = _scene(ns, 'VozPozo')
    P, pal4 = ns['_prim'], ns['pal4']
    rnd = random.Random(7)
    codes = ['6789', '6677', 'aa66', '0aab', '00aa', '000a', '0000', '0000']
    other = ['6778', 'a667', '0a66', '0aaa', '000a', '0000', '0000', '0000']      # one stone in three, a tone darker
    for k, code in enumerate(codes):
        z = -0.46 * k
        n = 11
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            r = 1.0 + rnd.uniform(-0.03, 0.05)
            P('cube', 'pz_%d_%d' % (k, i), coll, pal4(other[k] if rnd.random() < 0.36 else code),
              loc=(r * math.cos(a), r * math.sin(a), z), rot=(0, 0, a), scale=(0.34, 0.49 + rnd.uniform(-0.03, 0.02), 0.41))
    # the ground around it, and the earth behind the joints of the stones
    P('torus', 'pz_barro', coll, pal4('1122'), loc=(0, 0, -0.1), scale=(1, 1, 0.1), R=1.95, r=0.85, seg=28)
    for k in range(1, 8):
        P('torus', 'pz_tierra%d' % k, coll, pal4('0000'), loc=(0, 0, -0.46 * k), R=1.42, r=0.36, seg=24)
    # the bottom: there is only dark
    P('cyl', 'pz_fondo', coll, pal4('0000'), loc=(0, 0, -3.7), r1=1.3, d=0.1, seg=20)
    P('cyl', 'pz_soga', coll, pal4('4455'), loc=(0.1, 0.12, -0.6), rot=(0.05, -0.02, 0), r1=0.03, d=3.0, seg=6)
    P('cyl', 'pz_balde', coll, pal4('2334'), loc=(0.12, 0.05, -2.25), r1=0.26, r2=0.33, d=0.3, seg=14)
    P('cyl', 'pz_balde_boca', coll, pal4('0011'), loc=(0.12, 0.05, -2.09), r1=0.29, d=0.02, seg=14)
    P('torus', 'pz_aro', coll, pal4('7788'), loc=(0.12, 0.05, -2.1), R=0.31, r=0.03)
    _sun(sc, 'PozoLuna', (0.45, 0.35, -1.0))
    _cam(sc, 'PozoCam', (0.0, -0.5, 1.75), (0.02, 0.06, -1.6), lens=30)
    sc.render.filepath = os.path.join(OUT, 'voz_pozo.png')
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def door(ns):
    sc, coll = _scene(ns, 'VozPuerta')
    P, pal4 = ns['_prim'], ns['pal4']
    rnd = random.Random(3)
    # the leaf: upright planks with a gap in the middle, black behind it
    P('cube', 'pt_negro', coll, pal4('0000'), loc=(0, 0.2, 0), scale=(3, 0.02, 3))
    x = -1.25
    for i in range(6):
        w = (0.42, 0.4, 0.38, 0.3, 0.42, 0.44)[i]
        if i == 3:
            x += 0.13                       # the crack she speaks through
        P('cube', 'pt_hoja%d' % i, coll, pal4('1123' if i % 2 else '1234'), loc=(x + w / 2, rnd.uniform(0, 0.03), 0),
          scale=(w - 0.03, 0.08, 3))
        x += w
    # two boards nailed across
    for k, (z, tilt) in enumerate(((0.48, 0.13), (-0.52, -0.17))):
        P('cube', 'pt_tabla%d' % k, coll, pal4('2345'), loc=(0, -0.12, z), rot=(0, tilt, 0), scale=(3.2, 0.09, 0.34))
        for s in (-0.82, 0.78):
            P('sphere', 'pt_clavo%d%d' % (k, s > 0), coll, pal4('0678'), loc=(s, -0.19, z - s * math.tan(tilt)), scale=(0.055, 0.03, 0.055), r=1)
    # four fingers out of the crack, hooked over the lower board: skin down to the knuckle, the tips dyed violet
    for i in range(4):
        fx = -0.16 + 0.125 * i
        top = -0.31 + 0.02 * (1.5 - abs(i - 1.5)) - 0.021 * i + 0.03
        P('cyl', 'pt_dedo%d' % i, coll, pal4('24gh'), loc=(fx, -0.13, top), rot=(math.radians(82), 0, 0), r1=0.052, d=0.16, seg=10)
        P('sphere', 'pt_nudillo%d' % i, coll, pal4('24gh'), loc=(fx, -0.205, top), scale=(0.056, 0.056, 0.056), r=1, smooth=True)
        P('cyl', 'pt_falange%d' % i, coll, pal4('24gh'), loc=(fx, -0.215, top - 0.08), r1=0.05, d=0.15, seg=10)
        P('cyl', 'pt_tinte%d' % i, coll, pal4('jjkk'), loc=(fx, -0.217, top - 0.18), r1=0.051, d=0.1, seg=10)
        P('sphere', 'pt_yema%d' % i, coll, pal4('jjkk'), loc=(fx, -0.217, top - 0.23), scale=(0.05, 0.05, 0.05), r=1, smooth=True)
    _sun(sc, 'PuertaLuna', (0.55, 1.0, -0.75))
    _cam(sc, 'PuertaCam', (0.05, -6, 0.0), (0.05, 0, -0.04), type='ORTHO', ortho_scale=1.9)
    sc.render.filepath = os.path.join(OUT, 'voz_puerta.png')
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def build():
    ns = {}
    exec(open(ROOT + r"\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
    return [well(ns), door(ns)]
