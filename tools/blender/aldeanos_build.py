# Barro y Bruma - the worried villagers of Cenizal (art_src/aldeanos/aldeanos.blend, a copy of infectado.blend),
# 2026-12-25. Cenizal is the outer quarter of the city, and the city to the north-east has shut its gates: the
# people left outside wait by the well and keep looking that way (claude/edificios.md, "Aldeanos de Cenizal").
# They are the three bodies of the infected without the Bruma: healthy skin, dark eyes, no violet blotches, and a
# few colours of their own so they are not mistaken for the enemies:
#   1 Herrero   - the old smith: grey fringe, leather apron (the infected smith had a dark fringe)
#   2 Aldeana   - olive headscarf instead of the red one, skirt and linen apron
#   3 Campesino - the farmhand: straw hair, rope belt, barefoot
# Clips (8 views): idle (6, hands clasped in front, wringing them, small glances), walk (8, plain gait) and
# preocupado (8, an ambient one: looks back over the right shoulder towards the city, a hand to the mouth, back).
#
# Rebuild (Blender, with aldeanos.blend open):
#   g = {}; exec(open(TOOLS + 'aldeanos_build.py', encoding='utf-8').read(), g); g['render']()
# Runs in the background (state in bpy.app.driver_namespace['RETEX']); writes Assets/Characters/Herrero, Aldeana
# and Campesino. Then in Unity: BrumaPx/Characters/Rebuild Blender Sets. Portraits: g['portraits']().
import bpy, math

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
TOOLS = ROOT + "\\tools\\blender\\"

# the infected build (show_variant, the pieces) lives in the same namespace when enemigos_retex runs this file
if 'show_variant' not in globals():
    exec(open(TOOLS + 'infectado_build.py', encoding='utf-8').read(), globals())

SKIN = ['3d332b', '7a6650', '9c8a70', 'd2ac88']          # the living skin of the coachman and the hero
EYES = ['141210', '141210', '2a2420', '3d332b']
VARIANT_IDS = {1: 'Herrero', 2: 'Aldeana', 3: 'Campesino'}

# a healthy body: upright, arms hanging, a plain walk (the old smith stoops a little)
BASE_STYLE = {'hunch': 4, 'arms': 'hang', 'twitch': 0.0, 'sway': 1.5, 'attack': 'grab',
              'gait': {'stride': 17, 'knee': 24, 'bob': 0.012, 'limp': 0.0, 'sway': 2, 'lean': 3, 'swing': 12}}
STYLES = {1: dict(BASE_STYLE, hunch=10, gait=dict(BASE_STYLE['gait'], stride=14, lean=5)),
          2: dict(BASE_STYLE),
          3: dict(BASE_STYLE, hunch=6)}
STYLE = BASE_STYLE


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def extras(ns):
    """Called by enemigos_retex.run before the texture pass (idempotent): the living colours, no Bruma."""
    def rekey(name, keys):
        m = bpy.data.materials[name]
        m['base_keys'] = list(keys)          # the texture pass builds its ramps from these
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB' and not n.get('tex_pass'):
                for e, h in zip(n.color_ramp.elements, keys):
                    e.color = _lin(h)
    rekey('I_Piel', SKIN)
    rekey('I_Ojo', EYES)
    rekey('I_PeloOsc', ['141210', '3f3e3b', '6e6c66', '9a968c'])      # the old smith's fringe has gone grey
    rekey('I_Panuelo', ['141210', '4e4b34', '6f6a45', '9c8a70'])      # olive scarf (the infected one is red)
    # the violet blotches of the infected go: show_variant hides variant -1
    for n in ('I_BrumaCuello', 'I_BrumaBrazo.L', 'I_BrumaBrazo.R'):
        o = bpy.data.objects.get(n)
        if o is not None:
            o['variant'] = -1
            o.hide_render = o.hide_viewport = True


# ---- clips ------------------------------------------------------------------------------------------
# Built in the pose namespace g (enemigo_pose.py: body, st, walk, ARMS_REST...). Rig space: the figure faces -y,
# its left is +x, z is up; rotations are in rig space (x bends forward, z turns).
CLASP_R, CLASP_L = (-0.045, -0.2, 1.05), (0.045, -0.19, 1.04)


def villager_clips(g):
    body, st = g['body'], g['st']

    def clasp(dr=(0, 0, 0), dl=(0, 0, 0), **kw):
        b = body(**kw)
        return b, tuple(CLASP_R[i] + dr[i] for i in range(3)), tuple(CLASP_L[i] + dl[i] for i in range(3))

    def fr(b, ikR, ikL, pl=(0, 0, 0), hands=None):
        s = st(b, pl=pl, ikR=ikR, ikL=ikL)
        if hands:
            b.update(hands)
        return s

    idle = []
    # breathe, wring the hands (one rubs over the other), glance left and right now and then
    for i, (br, hz, w) in enumerate(((-1, 0, 0), (1, 0, 1), (-1, 8, 0), (1, 8, -1), (-1, -6, 0), (1, 0, 1))):
        b, r, l = clasp((0.0, -0.005 * w, 0.012 * w), (0.0, 0.005 * w, -0.012 * w), breathe=br, headz=hz,
                        roll=1.2 * (1 if i < 3 else -1))
        idle.append(fr(b, r, l, pl=(0, 0, 0.003 * br), hands={'ha.R': (0, 0, 12 * w), 'ha.L': (0, 0, -12 * w)}))

    walk = g['walk']()

    # preocupado: a look back over the right shoulder, the right hand to the mouth, a sigh, back to the clasp
    pre = []
    b, r, l = clasp()
    pre.append(fr(b, r, l))
    b, r, l = clasp(headz=-26, roll=-2)
    b['upchest'] = (b['upchest'][0], b['upchest'][1], -8)
    pre.append(fr(b, r, l))
    b, r, l = clasp(headz=-44, roll=-3, headx=-4)
    b['upchest'] = (b['upchest'][0], b['upchest'][1], -14)
    b['chest'] = (b['chest'][0], b['chest'][1], -6)
    pre.append(fr(b, r, l))
    pre.append(fr(dict(b), r, l))                       # held: staring at the city
    b, _, l = clasp(headz=-18, headx=8, roll=-1)
    pre.append(fr(b, (-0.035, -0.17, 1.4), l, hands={'ha.R': (-60, 0, 0)}))     # the hand comes up to the mouth
    b, _, l = clasp(headz=-6, headx=12)
    pre.append(fr(b, (-0.03, -0.155, 1.44), l, hands={'ha.R': (-75, 0, 0)}))
    b, _, l = clasp(headz=-2, headx=10, breathe=1)
    pre.append(fr(b, (-0.035, -0.16, 1.42), l, hands={'ha.R': (-70, 0, 0)}))
    b, r, l = clasp(headx=4, breathe=-1)
    pre.append(fr(b, r, l))

    clips = {'idle': idle, 'walk': walk, 'preocupado': pre}
    for name, frames in clips.items():
        for i, s in enumerate(frames):
            s['phase'] = i / len(frames)
            s['clip'] = name
    return clips


def tweak(g, v=None):
    """enemigos_retex calls this after loading the poses of a variant: the villagers' own clips."""
    g['CLIPS'] = villager_clips(g)


def render(only=None):
    g = {}
    exec(open(TOOLS + 'enemigos_retex.py', encoding='utf-8').read(), g)
    variants = [(v, 'render%d' % v, VARIANT_IDS[v]) for v in (only or (1, 2, 3))]
    return g['run']('aldeanos', 'aldeanos_build.py', variants, infected=False, before=extras)


# ---- dialogue portraits -----------------------------------------------------------------------------
# The portrait head of retrato_cabeza.py over each villager (retratos_npc.py does the same for the story NPCs),
# three moods at 64 x 64 in the palette, copied to Assets/Resources/Retratos/<id>_<mood>.png. The .blend is not
# saved afterwards (it is reopened): the portrait pieces only live while this runs.
HEAD = dict(head_c=(0.0, -0.01, 1.6), head_r=(0.094, 0.104, 0.114), skin='I_Piel',
            iris=('141210', '2a2420', '3d332b', '594a3c'), hide=['I_Cabeza', 'Eye.L', 'Eye.R'], trim=['Body'])
PORTRAITS = {
    # the old smith: grey brows, deep folds, a heavy nose
    1: dict(HEAD, key='herrero', brows=('3f3e3b', '6e6c66', '9a968c', 'c4bfb2'), brow_w=1.7, cut=[],
            face=dict(jaw=0.36, brow=0.15, socket=0.15, cheek=0.06, nose_len=0.42, nose_proj=0.34, nose_w=0.17,
                      folds=1.1, forehead=0.8, crows=0.9, mouth_w=0.24, lip=0.45, brow_z=0.26, eye_r=0.15),
            moods=dict(neutral=dict(lid=0.68, brow_in=0.35, smile=-0.25, gaze=(0.35, 0.0)),
                       amable=dict(lid=0.62, low_lid=0.4, brow_in=0.3, smile=0.35, gaze=(0.35, 0.0)),
                       tenso=dict(lid=0.8, brow_in=1.0, brow_knit=0.7, smile=-0.6, open=0.2, gaze=(0.5, 0.1)))),
    # the woman by the well: olive scarf over her hair, worried brows even at rest
    2: dict(HEAD, key='aldeana', brows=('141210', '2a2420', '3d332b', '594a3c'), brow_w=1.3,
            cut=[('I2_Panuelo', dict(top=0.3, side=0.56, depth=0.15))], cam=dict(span=0.3, offset=(0.0, 0.0, -0.005)),
            face=dict(flat=0.4, jaw=0.34, chin=0.22, brow=0.1, socket=0.12, cheek=0.12, nose_len=0.34, nose_proj=0.26,
                      nose_w=0.12, folds=0.5, forehead=0.3, crows=0.4, mouth_w=0.22, lip=0.8, brow_z=0.24, eye_r=0.16),
            moods=dict(neutral=dict(lid=0.76, brow_in=0.55, brow_out=-0.1, smile=-0.2, gaze=(0.35, 0.0)),
                       amable=dict(lid=0.64, low_lid=0.45, brow_in=0.4, smile=0.45, gaze=(0.35, 0.0)),
                       tenso=dict(lid=0.92, brow_in=1.0, brow_out=-0.2, brow_knit=0.5, smile=-0.6, open=0.3,
                                  gaze=(0.55, 0.2)))),
    # the farmhand: straw hair, sunburnt, younger
    3: dict(HEAD, key='campesino', brows=('141210', '3d332b', '594a3c', '7a6650'), brow_w=1.5,
            cut=[('I3_Pelo', dict(top=0.42, side=0.62, depth=0.2))],
            face=dict(jaw=0.32, brow=0.1, socket=0.1, cheek=0.07, nose_len=0.36, nose_proj=0.26, nose_w=0.14,
                      folds=0.2, forehead=0.2, crows=0.2, mouth_w=0.24, lip=0.7, brow_z=0.24, eye_r=0.16),
            moods=dict(neutral=dict(lid=0.78, brow_in=0.45, smile=-0.2, gaze=(0.35, 0.0)),
                       amable=dict(lid=0.64, low_lid=0.4, brow_in=0.25, smile=0.5, gaze=(0.35, 0.0)),
                       tenso=dict(lid=0.9, brow_in=1.0, brow_knit=0.6, smile=-0.5, open=0.3, gaze=(0.5, 0.2)))),
}


def scarf_frame(ns):
    """The aldeana's portrait: the scarf comes down both sides of the face and is knotted under the chin (the sprite
    scarf only covers the crown; at 64 px it read as a helmet)."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    for s in (-1, 1):
        for k, (w, lift) in enumerate(((0.97, 0.03), (1.04, 0.0), (1.1, -0.06))):
            pts = [ns['surface'](s * min(0.99, x * w), z, lift) for x, z in
                   ((0.93, 0.42), (0.97, 0.12), (0.93, -0.22), (0.78, -0.55), (0.52, -0.82), (0.2, -0.97), (0.0, -1.0))]
            ns['_tube'](bm, pts, 0.017 + 0.004 * k, 6)
    c = ns['surface'](0.0, -0.98, 0.12)
    ns['_ellipsoid'](bm, c + Vector((0.0, 0.0, -0.025)), (0.03, 0.022, 0.024), 8, 6)
    ns['_obj']('R_PanueloCara', bm, 'I_Panuelo')


def portraits(only=(1, 2, 3)):
    import json, os, shutil, traceback
    eb = {}
    exec(open(TOOLS + 'enemigo_base.py', encoding='utf-8').read(), eb)
    bns = eb['setup']('aldeanos', fresh=False)
    exec(open(TOOLS + 'aldeanos_build.py', encoding='utf-8').read(), bns)
    tx = {}
    exec(open(TOOLS + 'enemigo_tex.py', encoding='utf-8').read(), tx)
    tx['restore']()                         # plain ramps: the mottling of the sprites is blotchy on a face
    rn = {}
    exec(open(TOOLS + 'retratos_npc.py', encoding='utf-8').read(), rn)
    log = []
    for v in only:
        cfg = dict(PORTRAITS[v])
        key = cfg['key']
        try:
            bpy.context.scene['enemy_style'] = json.dumps(STYLES[v])
            bns['show_variant'](v)
            ns = {}
            exec(open(TOOLS + 'enemigo_pose.py', encoding='utf-8').read(), ns)
            exec(open(TOOLS + 'hero_render.py', encoding='utf-8').read(), ns)
            exec(open(TOOLS + 'retrato_cabeza.py', encoding='utf-8').read(), ns)
            ns['CLIPS'] = villager_clips(ns)
            bpy.app.driver_namespace['PORT_NS'] = ns          # render_portrait reads it from there
            ns['portrait_setup'](cfg['head_c'], cfg['head_r'], cfg['face'], skin=cfg['skin'], hair=cfg['skin'],
                                 hide=cfg['hide'], iris=cfg['iris'], brow_w=cfg['brow_w'])
            ns['pal_mat']('R_Ceja', list(cfg['brows']))
            ns['_P']['hair'] = 'R_Ceja'
            for name, kw in cfg['cut']:
                ns['portrait_cutout']([name], **kw)
            ns['portrait_trim'](cfg['trim'])
            if v == 2:
                scarf_frame(ns)
            rn['NPCS'][key] = cfg
            out = rn['render_npc'](key, ns)
            log.append('%s ok %s' % (key, [os.path.basename(p) for p in out]))
            # the next villager starts from a clean file
            bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath)
            bns = eb['setup']('aldeanos', fresh=False)
            exec(open(TOOLS + 'aldeanos_build.py', encoding='utf-8').read(), bns)
            tx['restore']()
        except Exception:
            log.append('%s FAILED\n%s' % (key, traceback.format_exc()))
    bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath)
    return log
