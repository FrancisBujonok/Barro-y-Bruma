# Barro y Bruma - iconos del inventario y figura del cuerpo para los mockups de HUD (ronda 3).
# Se corre dentro de Blender con heroe_referencia.blend abierto (NO guardar ese archivo despues).
#   ns = {}; exec(open(r"...\tools\blender\hud_iconos_build.py", encoding="utf-8").read(), ns)
#   ns['build_all']()
# Crea la escena "Iconos" con los objetos de consumo modelados por codigo y copias de las prendas y armas del heroe,
# renderiza cada uno con camara ortografica a 30 grados y 45 de giro (como el juego) y lo baja por votacion de
# bloques 4x4 a la paleta de 24, con contorno. Salida: art_src/hud_mockups/px/icon_<nombre>_<px>.png
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
OUT_R = os.path.join(ROOT, r"art_src\hud_mockups\render")
OUT_P = os.path.join(ROOT, r"art_src\hud_mockups\px")

P = {'0': '141210', '1': '2a2420', '2': '3d332b', '3': '594a3c', '4': '7a6650', '5': '9c8a70', '6': '3f3e3b',
     '7': '6e6c66', '8': '9a968c', '9': 'c4bfb2', 'a': '2f3436', 'b': '4f5a5c', 'c': '7d8584', 'd': '3e1a18',
     'e': '6b2a24', 'f': '8f4a36', 'g': 'b08a6a', 'h': 'd2ac88', 'i': 'e6e2d4', 'j': '2c2738', 'k': '5b5170',
     'm': '4e4b34', 'n': '6f6a45', 'o': 'b24a36'}


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def pal4(code):
    """Material plano de 4 tonos: code = 4 letras de la paleta, de sombra a luz (ej. '1349')."""
    name = 'HI_' + code
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    d = nt.nodes.new('ShaderNodeBsdfDiffuse')
    s = nt.nodes.new('ShaderNodeShaderToRGB')
    r = nt.nodes.new('ShaderNodeValToRGB')
    e = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    cr = r.color_ramp
    cr.interpolation = 'CONSTANT'
    stops = [0.0, 0.12, 0.35, 0.7]
    while len(cr.elements) < 4:
        cr.elements.new(0.5)
    for el, pos, ch in zip(cr.elements, stops, code):
        el.position = pos
        el.color = _lin(P[ch])
    nt.links.new(d.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


# ---------------------------------------------------------------------------------------------- modelado

def _obj(name, mesh, mat, coll):
    o = bpy.data.objects.new(name, mesh)
    coll.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def _prim(kind, name, coll, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    bm = bmesh.new()
    if kind == 'cyl':
        bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('seg', 16), radius1=kw.get('r1', 1),
                              radius2=kw.get('r2', kw.get('r1', 1)), depth=kw.get('d', 1))
    elif kind == 'sphere':
        bmesh.ops.create_uvsphere(bm, u_segments=kw.get('seg', 16), v_segments=kw.get('rings', 10), radius=kw.get('r', 1))
    elif kind == 'cube':
        bmesh.ops.create_cube(bm, size=1)
    elif kind == 'torus':
        R, r, n, k = kw.get('R', 1), kw.get('r', 0.2), kw.get('seg', 20), kw.get('rseg', 8)
        verts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring = []
            for j in range(k):
                b = 2 * math.pi * j / k
                ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
            verts.append(ring)
        for i in range(n):
            for j in range(k):
                bm.faces.new((verts[i][j], verts[(i + 1) % n][j], verts[(i + 1) % n][(j + 1) % k], verts[i][(j + 1) % k]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = _obj(name, me, mat, coll)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    for p in o.data.polygons:
        p.use_smooth = kw.get('smooth', False)
    return o


def _group(name, coll, parts):
    e = bpy.data.objects.new(name, None)
    coll.objects.link(e)
    for p in parts:
        p.parent = e
    return e


def build_items(coll):
    items = {}
    # Venda: rollo de lino con la punta suelta
    roll = _prim('cyl', 'venda_rollo', coll, pal4('789i'), rot=(0, math.pi / 2, 0), r1=0.32, d=0.42, seg=18)
    core = _prim('cyl', 'venda_centro', coll, pal4('2378'), loc=(0.212, 0, 0), rot=(0, math.pi / 2, 0), r1=0.08, d=0.01, seg=10)
    tail = _prim('cube', 'venda_punta', coll, pal4('789i'), loc=(0.05, -0.42, -0.29), rot=(0.12, 0, 0.18), scale=(0.36, 0.5, 0.025))
    items['venda'] = _group('venda', coll, [roll, core, tail])
    # Unguento: tarro de barro panzon con tapa de lino atada
    pot = _prim('sphere', 'ung_olla', coll, pal4('2345'), scale=(0.3, 0.3, 0.26), r=1, smooth=True)
    neck = _prim('cyl', 'ung_cuello', coll, pal4('2345'), loc=(0, 0, 0.24), r1=0.17, d=0.12, seg=14)
    cloth = _prim('sphere', 'ung_tela', coll, pal4('789i'), loc=(0, 0, 0.31), scale=(0.21, 0.21, 0.07), r=1)
    cord = _prim('torus', 'ung_cordel', coll, pal4('defo'), loc=(0, 0, 0.27), R=0.175, r=0.025)
    items['unguento'] = _group('unguento', coll, [pot, neck, cloth, cord])
    # Tonico: frasco de vidrio alto con liquido musgo y corcho
    glass = _prim('cyl', 'ton_vidrio', coll, pal4('a7c9'), loc=(0, 0, 0), r1=0.2, r2=0.2, d=0.5, seg=14)
    liq = _prim('cyl', 'ton_liquido', coll, pal4('1mn5'), loc=(0, 0, -0.06), r1=0.205, d=0.36, seg=14)
    neck = _prim('cyl', 'ton_cuello', coll, pal4('a7c9'), loc=(0, 0, 0.33), r1=0.08, d=0.18, seg=10)
    cork = _prim('cyl', 'ton_corcho', coll, pal4('3459'), loc=(0, 0, 0.45), r1=0.09, r2=0.07, d=0.1, seg=10)
    items['tonico'] = _group('tonico', coll, [glass, liq, neck, cork])
    # Tintura: botellita oscura de cuello largo con sello de lacre
    body = _prim('sphere', 'tin_cuerpo', coll, pal4('0deo'), scale=(0.22, 0.22, 0.26), r=1, smooth=True)
    tneck = _prim('cyl', 'tin_cuello', coll, pal4('0def'), loc=(0, 0, 0.32), r1=0.065, d=0.26, seg=10)
    seal = _prim('cyl', 'tin_sello', coll, pal4('defo'), loc=(0, 0, 0.47), r1=0.1, d=0.07, seg=10)
    items['tintura'] = _group('tintura', coll, [body, tneck, seal])
    # Hierba seca: atado de tallos con cordel
    parts = []
    for i in range(9):
        a = i * 2.4
        rr = 0.06 * (i % 3)
        st = _prim('cyl', f'hier_tallo{i}', coll, pal4('1mn5' if i % 3 else '24n5'),
                   loc=(rr * math.cos(a), rr * math.sin(a), 0.05 * (i % 2)), rot=(0.18 * math.cos(a), 0.18 * math.sin(a), 0),
                   r1=0.035, r2=0.012, d=0.8, seg=6)
        parts.append(st)
        lf = _prim('sphere', f'hier_hoja{i}', coll, pal4('mn55'), loc=(rr * math.cos(a) * 2.2, rr * math.sin(a) * 2.2, 0.32 + 0.04 * (i % 3)),
                   scale=(0.07, 0.07, 0.13), r=1)
        parts.append(lf)
    parts.append(_prim('torus', 'hier_cordel', coll, pal4('2349'), loc=(0, 0, -0.12), R=0.11, r=0.03))
    items['hierbas'] = _group('hierbas', coll, parts)
    # Escudo de madera redondo con bocel de hierro
    board = _prim('cyl', 'esc_tabla', coll, pal4('2345'), rot=(math.pi / 2, 0, 0), r1=0.48, d=0.06, seg=24)
    rim = _prim('torus', 'esc_borde', coll, pal4('0678'), rot=(math.pi / 2, 0, 0), R=0.47, r=0.035, seg=28)
    boss = _prim('sphere', 'esc_bocel', coll, pal4('0789'), loc=(0, -0.04, 0), scale=(0.13, 0.09, 0.13), r=1, smooth=True)
    stripe = _prim('cube', 'esc_franja', coll, pal4('defo'), loc=(0, -0.032, 0), scale=(0.9, 0.01, 0.12))
    items['escudo'] = _group('escudo', coll, [board, rim, boss, stripe])
    items['escudo'].rotation_euler = (math.radians(-22), 0, math.radians(45))
    # Hacha de guerra
    haft = _prim('cyl', 'hac_mango', coll, pal4('1234'), r1=0.035, d=1.0, seg=8)
    head = _prim('cube', 'hac_hoja', coll, pal4('0789'), loc=(0.14, 0, 0.36), scale=(0.26, 0.04, 0.22))
    edge = _prim('cube', 'hac_filo', coll, pal4('79ii'), loc=(0.28, 0, 0.36), scale=(0.03, 0.045, 0.3))
    items['hacha'] = _group('hacha', coll, [haft, head, edge])
    # Nota: papel doblado con lacre
    paper = _prim('cube', 'nota_papel', coll, pal4('589i'), scale=(0.6, 0.42, 0.02), rot=(0, 0, 0.2))
    wax = _prim('cyl', 'nota_lacre', coll, pal4('defo'), loc=(0.05, 0.02, 0.02), r1=0.07, d=0.02, seg=10)
    items['nota'] = _group('nota', coll, [paper, wax])
    # Llave de hierro
    bow = _prim('torus', 'llave_ojo', coll, pal4('0678'), rot=(0, 0, 0), R=0.13, r=0.035)
    shaft = _prim('cyl', 'llave_cana', coll, pal4('0678'), loc=(0.35, 0, 0), rot=(0, math.pi / 2, 0), r1=0.03, d=0.5, seg=8)
    bit = _prim('cube', 'llave_diente', coll, pal4('0678'), loc=(0.55, -0.07, 0), scale=(0.08, 0.12, 0.04))
    items['llave'] = _group('llave', coll, [bow, shaft, bit])
    return items


HERO_ITEMS = {
    'espada': ['Blade', 'Grip', 'Guard', 'Pommel'],
    'capucha': ['Hood', 'Scarf'],
    'jubon': ['Tunic', 'Belt', 'Buckle'],
}


def copy_hero(coll):
    out = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for key, names in HERO_ITEMS.items():
        parts = []
        for n in names:
            src = bpy.data.objects.get(n)
            if not src:
                continue
            ev = src.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            me.transform(src.matrix_world)
            o = bpy.data.objects.new('ic_' + n, me)
            coll.objects.link(o)
            parts.append(o)
        if not parts:
            continue
        g = _group(key, coll, parts)
        out[key] = g
    return out


# ---------------------------------------------------------------------------------------------- render

def _bbox(root):
    pts = []
    for o in [root] + list(root.children_recursive):
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx, pts


def render_icons(items, sizes=(16, 20), f=4, tilt=30, yaw=45, ns=None):
    sc = bpy.context.scene
    os.makedirs(OUT_R, exist_ok=True)
    os.makedirs(OUT_P, exist_ok=True)
    cd = bpy.data.cameras.get('IconCamData') or bpy.data.cameras.new('IconCamData')
    cd.type = 'ORTHO'
    cam = bpy.data.objects.get('IconCam') or bpy.data.objects.new('IconCam', cd)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.film_transparent = True
    rot = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(90 - tilt), 3, 'X')
    fwd = rot @ Vector((0, 0, -1))
    right = rot @ Vector((1, 0, 0))
    up = rot @ Vector((0, 1, 0))
    done = []
    bpy.context.view_layer.update()
    for key, root in items.items():
        for k2, r2 in items.items():
            for o in [r2] + list(r2.children_recursive):
                o.hide_render = (k2 != key)
        mn, mx, pts = _bbox(root)
        c = (mn + mx) / 2
        w = max(abs((p - c).dot(right)) for p in pts) * 2
        h = max(abs((p - c).dot(up)) for p in pts) * 2
        cd.ortho_scale = max(w, h) * 1.12
        cam.matrix_world = Matrix.Translation(c - fwd * 20) @ rot.to_4x4()
        cd.clip_end = 60
        for s in sizes:
            sc.render.resolution_x = sc.render.resolution_y = s * f
            path = os.path.join(OUT_R, f"icon_{key}_{s}.png")
            sc.render.filepath = path
            sc.render.image_settings.file_format = 'PNG'
            sc.render.image_settings.color_mode = 'RGBA'
            bpy.ops.render.render(write_still=True)
            if ns is not None:
                a = ns['px_load'](path)
                img, _ = ns['pixelize'](a, f)
                ns['px_save'](img, os.path.join(OUT_P, f"icon_{key}_{s}.png"))
            done.append(path)
    return done


def cleanup():
    for cname in ('IconItems', 'IconHeroTmp'):
        c = bpy.data.collections.get(cname)
        if c:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
    sc = bpy.data.scenes.get('Iconos')
    if sc:
        if bpy.context.window.scene == sc:
            bpy.context.window.scene = bpy.data.scenes['BrumaSprite']
        bpy.data.scenes.remove(sc)


def build_all(ns=None):
    cleanup()
    src_scene = bpy.data.scenes['BrumaSprite']
    bpy.context.window.scene = src_scene
    copies = {}
    hero = copy_hero_from(src_scene)
    sc = bpy.data.scenes.get('Iconos') or bpy.data.scenes.new('Iconos')
    bpy.context.window.scene = sc
    sc.render.engine = src_scene.render.engine
    sc.view_settings.view_transform = src_scene.view_settings.view_transform
    sun = bpy.data.objects.get('Sol')
    if sun and sun.name not in sc.collection.objects:
        sc.collection.objects.link(sun)
    coll = bpy.data.collections.get('IconItems') or bpy.data.collections.new('IconItems')
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    items = build_items(coll)
    for k, g in hero.items():
        for o in [g] + list(g.children_recursive):
            for c in o.users_collection:
                c.objects.unlink(o)
            coll.objects.link(o)
        mn, mx, _ = _bbox(g)
        # centrar en el origen sin mover la orientacion
        off = -(mn + mx) / 2
        for ch in g.children:
            ch.matrix_world = Matrix.Translation(off) @ ch.matrix_world
        items[k] = g
    if 'jubon' in items and 'malla' not in items:
        parts = []
        for ch in items['jubon'].children:
            o = ch.copy(); o.data = ch.data.copy(); coll.objects.link(o)
            o.data.materials.clear(); o.data.materials.append(pal4('0678'))
            parts.append(o)
        m = _group('malla', coll, parts)
        items['malla'] = m
    return render_icons(items, ns=ns)


def copy_hero_from(scene):
    tmp = bpy.data.collections.get('IconHeroTmp') or bpy.data.collections.new('IconHeroTmp')
    if tmp.name not in scene.collection.children:
        scene.collection.children.link(tmp)
    for n in sum(HERO_ITEMS.values(), []):
        o = bpy.data.objects.get(n)
        if o:
            o.hide_viewport = False
    bpy.context.view_layer.update()
    return copy_hero(tmp)
