# Barro y Bruma - dialogue portraits of the NPCs. Opens each NPC .blend, builds the portrait head of
# retrato_cabeza.py over the sprite body, renders the three moods (neutral, amable, tenso) at 64 x 64 in the
# palette and copies them to Assets/Resources/Retratos/<id>_<mood>.png. The .blend files are NOT saved: the
# portrait objects only live while this runs, so the sprite sheets are never touched.
#
# Run in Blender (long: one timer step per NPC, progress in art_src/retratos/log.txt):
#   g = {}; exec(open(TB + 'retratos_npc.py', encoding='utf-8').read(), g); g['run'](['curandera', 'guardia'])
#   g['run']()          # all of them
import bpy, builtins, copy, os, shutil, traceback
from mathutils import Vector

ROOT = r"C:/Users/franc/Documents/PixelGame/BrumaPx"
TB = ROOT + "/tools/blender/"
SRC = ROOT + "/art_src/retratos/"
OUT = ROOT + "/Assets/Resources/Retratos/"
MOODS = ('neutral', 'amable', 'tenso')
LIGHT = dict(energy=4.5, azim=-25.0, elev=45.0, fill=1.0)

NPCS = {
    # old healer of the hut in the marsh: grey hair parted in the middle, hooked nose, deep folds
    'curandera': dict(
        blend='art_src/curandera/curandera.blend', pose='curandera_pose.py',
        extra={'CB': {'HOOK': Vector((0.13, 0, 1.44))}},
        head_c=(0.0, -0.012, 1.595), head_r=(0.088, 0.098, 0.108), skin='C_Piel',
        brows=('2a2420', '3f3e3b', '6e6c66', '9a968c'), iris=('2a2420', '3f3e3b', '6e6c66', '6e6c66'), brow_w=1.4,
        hide=['C_Cabeza', 'Eye.L', 'Eye.R'], cut=[('C_Pelo', dict(top=0.45, side=0.66, depth=0.15))], trim=['Body'],
        face=dict(jaw=0.42, chin=0.2, nose_len=0.42, nose_proj=0.30, nose_w=0.12, nose_droop=0.06, nose_hook=0.08,
                  cheek=0.11, socket=0.10, folds=1.2, forehead=0.7, crows=1.0, mouth_w=0.24, lip=0.6, brow=0.10,
                  brow_z=0.27, eye_r=0.17),
        moods=dict(neutral=dict(lid=0.74, smile=-0.15, gaze=(0.35, 0.0)),
                   amable=dict(lid=0.62, low_lid=0.5, smile=0.75, brow_in=0.25, gaze=(0.35, 0.0)),
                   tenso=dict(lid=0.88, lid_tilt=0.3, brow_in=1.0, brow_out=-0.3, brow_knit=0.7, smile=-0.7,
                              open=0.25, gaze=(0.6, 0.25)))),
    # the woodcutter chained in the cellar: matted hair, heavy beard, sunken eyes
    'lenador': dict(
        blend='art_src/lenador/lenador.blend', pose='lenador_pose.py', no_chains=True,
        head_c=(0.0, -0.01, 1.60), head_r=(0.098, 0.108, 0.118), skin='L_Piel',
        brows=('141210', '2a2420', '594a3c', '7a6650'), iris=('141210', '2a2420', '3d332b', '594a3c'), brow_w=1.7,
        # the beard grows from the sprite's round head: a rounder portrait face (flat 0.15) keeps it on the jaw, and
        # the hanks over the cheekbones go so the eyes and the mouth under the moustache read
        hide=['L_Cabeza', 'Eye.L', 'Eye.R'],
        cut=[('L_Pelo', dict(top=0.42, side=0.62, depth=0.2)),
             ('L_Barba', dict(windows=[dict(top=0.5, bottom=-0.3, side=0.7, depth=0.3),       # cheekbones
                                       dict(top=-0.2, bottom=-0.7, side=0.34, depth=0.45)]))],  # the mouth under the moustache
        trim=['Body'],
        cam=dict(span=0.30, offset=(0.0, 0.0, 0.02)), bhead=(-28.0, 0.0, 0.0),     # his idle hangs the head on the chest
        face=dict(flat=0.15, jaw=0.30, brow=0.16, socket=0.16, cheek=0.08, nose_len=0.42, nose_proj=0.38, nose_w=0.17,
                  folds=0.8, forehead=0.6, crows=0.7, mouth_w=0.26, lip=0.8, brow_z=0.26, eye_r=0.15),
        moods=dict(neutral=dict(lid=0.62, brow_in=0.35, smile=-0.3, gaze=(0.3, -0.1)),
                   amable=dict(lid=0.8, low_lid=0.3, brow_in=0.6, brow_out=0.1, smile=0.3, gaze=(0.35, 0.0)),
                   tenso=dict(lid=0.6, lid_tilt=0.35, brow_in=1.0, brow_knit=0.9, smile=-0.8, open=0.3,
                              teeth=True, gaze=(0.2, -0.2)))),
    # gate guard: kettle hat, red cloth mask over nose and mouth, so the eyes and brows carry everything
    'guardia': dict(
        blend='art_src/guardia/guardia.blend', pose='guardia_pose.py',
        head_c=(0.0, -0.01, 1.6), head_r=(0.096, 0.106, 0.116), skin='G_Piel',
        brows=('141210', '2a2420', '3d332b', '594a3c'), iris=('141210', '2a2420', '3d332b', '594a3c'), brow_w=1.8,
        hide=['G_Cabeza', 'Eye.L', 'Eye.R'], cut=[], trim=['Body'],
        # seen a little from below with the chin up, so the eyes show under the brim of the kettle hat
        cam=dict(pitch=100.0, span=0.36, offset=(0.0, 0.0, 0.03)), bhead=(-12.0, 0.0, 0.0),
        face=dict(jaw=0.28, brow=0.14, socket=0.12, cheek=0.06, nose_len=0.36, nose_proj=0.10, nose_w=0.13,
                  folds=0.0, forehead=0.0, crows=0.4, mouth_w=0.22, lip=0.0, brow_z=0.25, eye_r=0.18, lash=2.0),
        moods=dict(neutral=dict(lid=0.64, brow_in=-0.15, brow_knit=0.4, gaze=(0.35, 0.0)),
                   amable=dict(lid=0.66, low_lid=0.55, brow_in=0.35, gaze=(0.35, 0.0)),
                   tenso=dict(lid=0.5, lid_tilt=-0.35, brow_in=-0.8, brow_out=0.25, brow_knit=0.9,
                              gaze=(0.55, 0.05)))),
    # young survivor of the tower: red hair, bandage round the head
    'superviviente': dict(
        blend='art_src/superviviente/superviviente.blend', pose='superviviente_pose.py',
        head_c=(0.0, -0.008, 1.6), head_r=(0.094, 0.104, 0.114), skin='S_Piel',
        brows=('141210', '3e1a18', '6b2a24', '8f4a36'), iris=('141210', '2a2420', '4e4b34', '6f6a45'), brow_w=1.4,
        hide=['S_Cabeza', 'Eye.L', 'Eye.R'], cut=[('S_Pelo', dict(top=0.42, side=0.62, depth=0.2))], trim=['Body'],
        cam=dict(span=0.28, offset=(0.0, 0.0, 0.02)), bhead=(-16.0, 0.0, 0.0),     # the idle hangs the head low
        face=dict(jaw=0.30, brow=0.08, socket=0.08, cheek=0.07, nose_len=0.32, nose_proj=0.22, nose_w=0.12,
                  folds=0.0, forehead=0.0, crows=0.0, mouth_w=0.24, lip=0.9, brow_z=0.23, eye_r=0.17),
        moods=dict(neutral=dict(lid=0.74, brow_in=0.2, smile=-0.15, gaze=(0.35, 0.0)),
                   amable=dict(lid=0.62, low_lid=0.45, smile=0.65, brow_in=0.3, gaze=(0.35, 0.0)),
                   tenso=dict(lid=0.92, brow_in=1.0, brow_out=-0.1, brow_knit=0.4, smile=-0.5, open=0.3,
                              gaze=(0.5, 0.2)))),
    # the coachman of the overturned coach: top hat, long ashen face, cut on the forehead
    'cochero': dict(
        blend='art_src/cochero/cochero.blend', pose='cochero_pose.py',
        head_c=(0.0, -0.01, 1.6), head_r=(0.086, 0.1, 0.122), skin='C_Piel',
        brows=('141210', '2a2420', '3f3e3b', '6e6c66'), iris=('141210', '2a2420', '3f3e3b', '6e6c66'), brow_w=1.4,
        hide=['C_Cabeza', 'Eye.L', 'Eye.R'], cut=[('C_Pelo', dict(top=0.42, side=0.62, depth=0.2))], trim=['Body'],
        face=dict(jaw=0.25, flat=0.5, brow=0.12, socket=0.14, cheek=0.04, nose_len=0.40, nose_proj=0.30,
                  nose_w=0.11, folds=0.9, forehead=0.5, crows=0.5, mouth_w=0.22, lip=0.5, brow_z=0.25, eye_r=0.16,
                  wound=1.0),
        hide_extra=['C_Corte'],
        moods=dict(neutral=dict(lid=0.76, smile=0.1, gaze=(0.35, 0.0)),
                   amable=dict(lid=0.68, low_lid=0.4, smile=0.55, brow_in=0.2, gaze=(0.3, 0.0)),
                   tenso=dict(lid=0.66, lid_tilt=0.35, brow_in=0.9, brow_out=-0.2, smile=-0.45, open=0.2,
                              gaze=(0.3, -0.25)))),
    # the plague doctor: the beak mask is the face, so the moods are the tilt of the head
    'medico': dict(
        blend='art_src/medico_peste/medico_peste.blend', pose='medico_pose.py', mask=True,
        cam=dict(span=0.42, yaw=-30.0, pitch=95.0, offset=(0.0, -0.1, 0.06)),
        # the glass eyes catch the light in the portrait (in the sprites they stay dark at 28 px per metre)
        mats={'M_Lente': ('141210', '2f3436', '7d8584', 'c4bfb2')},
        moods=dict(neutral=dict(clip=('idle', 0)),
                   amable=dict(clip=('idle', 0), bhead=(0.0, 14.0, 0.0)),       # head tilted: curious, attentive
                   tenso=dict(clip=('idle', 0), bhead=(14.0, 0.0, 0.0)))),      # head lowered, the brim over the lenses
}


def _log(msg):
    os.makedirs(SRC, exist_ok=True)
    with open(SRC + 'log.txt', 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


def _load_ns(cfg):
    for k, v in cfg.get('extra', {}).items():
        bpy.app.driver_namespace[k] = v
    ns = {}
    exec(open(TB + cfg['pose'], encoding='utf-8').read(), ns)
    exec(open(TB + 'hero_render.py', encoding='utf-8').read(), ns)
    exec(open(TB + 'retrato_cabeza.py', encoding='utf-8').read(), ns)
    if cfg.get('no_chains'):
        ns['build_chains'] = lambda *a, **k: None
        ns['set_bruma'] = lambda *a, **k: None          # the Bruma skin material is made by the build, not kept
    bpy.app.driver_namespace['PORT_NS'] = ns
    return ns


def _pose(ns, clip=('idle', 0), bhead=None):
    st = copy.deepcopy(ns['CLIPS'][clip[0]][clip[1]])
    if bhead:
        b = st.setdefault('b', {})
        h = b.get('head', (0.0, 0.0, 0.0))
        b['head'] = tuple(h[i] + bhead[i] for i in range(3))
    ns['apply'](st, 0)


def build_npc(key):
    """Builds the portrait head of one NPC in the open .blend; returns the namespace."""
    cfg = NPCS[key]
    ns = _load_ns(cfg)
    for mname, hexes in cfg.get('mats', {}).items():
        r = [x for x in bpy.data.materials[mname].node_tree.nodes if x.type == 'VALTORGB'][0].color_ramp
        for e, h in zip(r.elements, hexes):
            e.color = tuple(((int(h[i:i + 2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)) + (1.0,)
    if cfg.get('mask'):
        ns['_P'].clear()
        ns['_P'].update(hide=[])
        return ns
    ns['portrait_setup'](cfg['head_c'], cfg['head_r'], cfg['face'], skin=cfg['skin'], hair=cfg['skin'],
                         hide=cfg['hide'], iris=cfg['iris'], brow_w=cfg['brow_w'])
    ns['_P']['hide'].extend(cfg.get('hide_extra', []))
    ns['pal_mat']('R_Ceja', list(cfg['brows']))
    ns['_P']['hair'] = 'R_Ceja'
    for name, kw in cfg.get('cut', []):
        ns['portrait_cutout']([name], **kw)
    if cfg.get('trim'):
        ns['portrait_trim'](cfg['trim'])
    return ns


def render_npc(key, ns, moods=MOODS, prefix=''):
    cfg = NPCS[key]
    os.makedirs(SRC, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    light = dict(LIGHT, **cfg.get('light', {}))
    done = []
    for m in moods:
        e = dict(cfg['moods'][m])
        clip = e.pop('clip', ('idle', 0))
        bhead = e.pop('bhead', cfg.get('bhead'))
        _pose(ns, clip, bhead)
        if not cfg.get('mask'):
            ns['build_expression'](e)
        png = SRC + '%s%s_%s.png' % (prefix, key, m)
        ns['render_portrait'](png, cfg.get('cam', {}), light)
        if not prefix:
            shutil.copyfile(png, OUT + '%s_%s.png' % (key, m))
        done.append(png)
    return done


def run(keys=None):
    builtins.BRUMA_RETRATOS = list(keys or NPCS.keys())
    builtins.BRUMA_RETRATOS_STEP = 'open'
    _log('--- run %s' % builtins.BRUMA_RETRATOS)

    def tick():
        q = builtins.BRUMA_RETRATOS
        if not q:
            _log('done')
            return None
        key = q[0]
        try:
            if builtins.BRUMA_RETRATOS_STEP == 'open':
                bpy.ops.wm.open_mainfile(filepath=ROOT + '/' + NPCS[key]['blend'])
                builtins.BRUMA_RETRATOS_STEP = 'render'
                return 0.5
            ns = build_npc(key)
            out = render_npc(key, ns)
            _log('%s ok %s' % (key, ', '.join(os.path.basename(p) for p in out)))
        except Exception:
            _log('%s FAILED\n%s' % (key, traceback.format_exc()))
        q.pop(0)
        builtins.BRUMA_RETRATOS_STEP = 'open'
        return 0.3

    bpy.app.timers.register(tick, first_interval=0.2, persistent=True)
