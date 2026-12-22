# Barro y Bruma - re-render the enemies of the open .blend with the texture pass (enemigo_tex.py), every variant,
# and rewrite their Unity sheets. Runs in the background (bpy.app.timers); state in driver_namespace['RETEX'].
#   g = {}; exec(open(this).read(), g)
#   g['run']('infectado', 'infectado_build.py', [(1, 'render1', 'Infectado1'), (2, 'render2', 'Infectado2'),
#            (3, 'render3', 'Infectado3')], infected=True)
#   variant 0 = an enemy without variants (show_variant is not called).
import bpy, os, json, inspect, traceback

ROOT = r"C:\Users\franc\Documents\PixelGame\BrumaPx"
TOOLS = ROOT + "\\tools\\blender\\"


def _exec(path, ns):
    exec(open(TOOLS + path, encoding='utf-8').read(), ns)
    return ns


def run(name, build_file, variants, infected, clips=None, mud_h=None, before=None):
    eb = _exec('enemigo_base.py', {})
    ns = eb['setup'](name, fresh=False)
    _exec(build_file, ns)
    tx = _exec('enemigo_tex.py', {})
    if before:
        before(ns)                      # build-file extras that must exist before the pass (the hound's face)
    done = tx['upgrade'](infected=infected, mud_h=mud_h)
    st = {'queue': list(variants), 'g': None, 'jobs': [], 'k': 0, 'done': False, 'err': None, 'log': [str(done)],
          'current': None}
    bpy.app.driver_namespace['RETEX'] = st

    def prep(v, sub):
        if 'STYLES' in ns and v in ns['STYLES']:
            bpy.context.scene['enemy_style'] = json.dumps(ns['STYLES'][v])
        g = eb['load_pose'](name, sub)
        tw = ns.get('tweak')
        if tw:
            if len(inspect.signature(tw).parameters) >= 2:
                tw(g, v)
            else:
                tw(g)
        if v and 'show_variant' in ns:
            ns['show_variant'](v)
        return g

    def tick():
        try:
            if st['g'] is None:
                if not st['queue']:
                    st['done'] = True
                    bpy.ops.wm.save_mainfile()
                    return None
                v, sub, uid = st['queue'].pop(0)
                st['current'] = (v, sub, uid)
                g = prep(v, sub)
                names = clips or list(g['CLIPS'].keys())
                st['g'] = g
                st['jobs'] = [(n, d, i) for n in names for d in range(8) for i in range(len(g['CLIPS'][n]))]
                st['k'] = 0
                return 0.05
            g = st['g']
            if st['k'] < len(st['jobs']):
                n, d, i = st['jobs'][st['k']]
                g['apply'](g['CLIPS'][n][i], d)
                g['render_frame'](os.path.join(g['RENDER'], "%s_d%d_f%d.png" % (n, d, i + 1)))
                st['k'] += 1
                return 0.01
            v, sub, uid = st['current']
            meta = g['SHEETS']['sheets'](g, ROOT + "\\Assets\\Characters\\" + uid, clips)
            st['log'].append('%s: %s' % (uid, [(c['name'], c['w'], c['h']) for c in meta['clips']]))
            st['g'] = None
            return 0.05
        except Exception:
            st['err'] = traceback.format_exc()
            return None

    bpy.app.timers.register(tick, first_interval=0.2)
    return done
