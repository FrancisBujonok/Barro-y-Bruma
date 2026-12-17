# Barro y Bruma - title of the start menu: "Barro y Bruma" in gothic letters (UnifrakturCook Bold, SIL OFL,
# art_src/menu/fuentes/) cut as relief in old forged iron: dark metal, worn bright edges, rust running down from
# the bottoms, moss caught on the top faces. Rendered orthographic, transparent, at 4x the final size; then
# tools/menu/titulo_post.py takes it to the palette, adds the outline, the shadow and the Bruma under the letters.
# Use (in Blender, no kit needed): exec(open(THIS).read()); build_title(); render_title(OUT_PNG)
import bpy, math, os
from mathutils import Vector

FONT = r'C:/Users/franc/Documents/PixelGame/BrumaPx/art_src/menu/fuentes/UnifrakturCook-Bold.ttf'
TEXT = 'Barro y Bruma'


def _lin(h):
    def c(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (c(int(h[0:2], 16)), c(int(h[2:4], 16)), c(int(h[4:6], 16)), 1.0)


def _ramp(nt, fac, cols, interp='CONSTANT'):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    while len(els) < len(cols):
        els.new(0.5)
    for i, h in enumerate(cols):
        els[i].position = i / max(1, len(cols) - 1) if interp != 'CONSTANT' else i / len(cols)
        els[i].color = _lin(h)
    nt.links.new(fac, r.inputs['Fac'])
    return r


def iron_material():
    m = bpy.data.materials.new('TituloHierro')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])

    # the metal itself: hammered, uneven
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 14.0
    n1.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    iron = _ramp(nt, n1.outputs['Fac'], ['1f1c1a', '2f3436', '3f3e3b', '4f5a5c'], 'LINEAR')

    # worn edges: pointiness lights them up
    edge = nt.nodes.new('ShaderNodeMapRange')
    edge.inputs['From Min'].default_value = 0.52
    edge.inputs['From Max'].default_value = 0.6
    nt.links.new(geo.outputs['Pointiness'], edge.inputs['Value'])
    mix_edge = nt.nodes.new('ShaderNodeMix')
    mix_edge.data_type = 'RGBA'
    nt.links.new(edge.outputs[0], mix_edge.inputs['Factor'])
    nt.links.new(iron.outputs['Color'], mix_edge.inputs['A'])
    mix_edge.inputs['B'].default_value = _lin('9a968c')

    # rust: streaks running down, more towards the bottom of the letters (the text's height is its local Y)
    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 9.0
    n2.inputs['Detail'].default_value = 4.0
    mapz = nt.nodes.new('ShaderNodeMapping')
    mapz.inputs['Scale'].default_value = (7.0, 0.7, 7.0)          # stretched along Y: streaks
    nt.links.new(tc.outputs['Object'], mapz.inputs['Vector'])
    nt.links.new(mapz.outputs[0], n2.inputs['Vector'])
    low = nt.nodes.new('ShaderNodeMapRange')
    low.inputs['From Min'].default_value = 0.05
    low.inputs['From Max'].default_value = -0.4
    nt.links.new(sep.outputs['Y'], low.inputs['Value'])
    rmask = nt.nodes.new('ShaderNodeMath')
    rmask.operation = 'MULTIPLY'
    nt.links.new(n2.outputs['Fac'], rmask.inputs[0])
    nt.links.new(low.outputs[0], rmask.inputs[1])
    rstep = nt.nodes.new('ShaderNodeMapRange')
    rstep.inputs['From Min'].default_value = 0.4
    rstep.inputs['From Max'].default_value = 0.5
    nt.links.new(rmask.outputs[0], rstep.inputs['Value'])
    rust = _ramp(nt, n2.outputs['Fac'], ['3e1a18', '6b2a24', '8f4a36'], 'LINEAR')
    mix_rust = nt.nodes.new('ShaderNodeMix')
    mix_rust.data_type = 'RGBA'
    nt.links.new(rstep.outputs[0], mix_rust.inputs['Factor'])
    nt.links.new(mix_edge.outputs['Result'], mix_rust.inputs['A'])
    nt.links.new(rust.outputs['Color'], mix_rust.inputs['B'])

    # moss on what faces up
    up = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], up.inputs[0])
    n3 = nt.nodes.new('ShaderNodeTexNoise')
    n3.inputs['Scale'].default_value = 22.0
    nt.links.new(tc.outputs['Object'], n3.inputs['Vector'])
    mm = nt.nodes.new('ShaderNodeMath')
    mm.operation = 'MULTIPLY'
    nt.links.new(up.outputs['Z'], mm.inputs[0])
    nt.links.new(n3.outputs['Fac'], mm.inputs[1])
    mstep = nt.nodes.new('ShaderNodeMapRange')
    mstep.inputs['From Min'].default_value = 0.32
    mstep.inputs['From Max'].default_value = 0.4
    nt.links.new(mm.outputs[0], mstep.inputs['Value'])
    moss = _ramp(nt, n3.outputs['Fac'], ['1f2a1f', '2b3a2a', '3b4a33'], 'LINEAR')
    mix_moss = nt.nodes.new('ShaderNodeMix')
    mix_moss.data_type = 'RGBA'
    nt.links.new(mstep.outputs[0], mix_moss.inputs['Factor'])
    nt.links.new(mix_rust.outputs['Result'], mix_moss.inputs['A'])
    nt.links.new(moss.outputs['Color'], mix_moss.inputs['B'])

    nt.links.new(mix_moss.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = 0.55
    bsdf.inputs['Roughness'].default_value = 0.6
    return m


def build_title():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for d in list(coll):
            coll.remove(d)
    cu = bpy.data.curves.new('Titulo', 'FONT')
    cu.body = TEXT
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = 1.0
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = 0.05
    cu.bevel_depth = 0.016
    cu.bevel_resolution = 2
    cu.resolution_u = 8
    ob = bpy.data.objects.new('Titulo', cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0)       # stands up, its face to -Y (the camera)
    bpy.context.view_layer.update()
    # to a mesh, so pointiness works
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new('TituloMalla', me)
    bpy.context.scene.collection.objects.link(mo)
    mo.matrix_world = ob.matrix_world
    bpy.data.objects.remove(ob, do_unlink=True)
    # subdivide a little so the edges get pointiness and the noise has vertices to sit on
    mod = mo.modifiers.new('sub', 'SUBSURF')
    mod.levels = 1
    mod.render_levels = 1
    mod.subdivision_type = 'SIMPLE'
    me.materials.append(iron_material())
    for p in me.polygons:
        p.use_smooth = False

    # light: cold moonlight from the upper left, a weak warm light from below right (the lantern in the picture)
    def light(name, rot, energy, color, angle):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = energy
        ld.color = color
        ld.angle = angle
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.rotation_euler = rot
    light('Luna', (math.radians(55), math.radians(-35), math.radians(-25)), 5.5, (0.72, 0.78, 0.9), 0.1)
    light('Farol', (math.radians(110), math.radians(40), math.radians(20)), 1.2, (1.0, 0.65, 0.38), 0.3)

    # orthographic camera framing the text
    dims = mo.dimensions
    cam = bpy.data.objects.new('TituloCam', bpy.data.cameras.new('TituloCam'))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = dims.x * 1.04
    cam.location = (0, -10, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.filter_size = 0.0
    w = 960
    sc.render.resolution_x = w
    # dimensions are in the mesh's own axes: its height is local Y (the text was stood up by the rotation)
    sc.render.resolution_y = int(round(w * (dims.y * 1.3) / (dims.x * 1.04) / 4)) * 4
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    wd = sc.world or bpy.data.worlds.new('World')
    sc.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = _lin('2f3436')
    bg.inputs['Strength'].default_value = 0.6
    return (sc.render.resolution_x, sc.render.resolution_y, tuple(round(v, 3) for v in dims))


def render_title(out_png):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.filepath = out_png
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return out_png
