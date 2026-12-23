# Barro y Bruma - the hero's animation clips as lists of poses (see hero_pose.py for the format).
# Needs hero_pose.py loaded first (uses sheath_grip and the scabbard axis).
import math
from mathutils import Vector


def M(*dicts):
    """Merge poses: later bone rotations add to earlier ones; other keys replace."""
    out = {'b': {}}
    for d in dicts:
        for k, v in d.items():
            if k == 'b':
                for bn, r in v.items():
                    o = out['b'].get(bn, (0, 0, 0))
                    out['b'][bn] = (o[0] + r[0], o[1] + r[1], o[2] + r[2])
            elif k == 'rig':
                rr = dict(out.get('rig', {}))
                rr.update(v)
                out['rig'] = rr
            else:
                out[k] = v
    return out


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def nrm(v):
    l = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / l for x in v)


# ---- stances ---------------------------------------------------------------------------------------

KNEES = {'b': {'kn.R': (-8, 0, 0), 'an.R': (14, 0, 0), 'to.R': (-6, 0, 0),
               'kn.L': (-8, 0, 0), 'an.L': (14, 0, 0), 'to.L': (-6, 0, 0)}, 'pl': (0, 0, -0.02)}
GUARD_LEGS = {'b': {'kn.R': (-20, 4, 0), 'an.R': (22, 0, 0), 'to.R': (-2, 0, 0),
                    'kn.L': (12, -6, 0), 'an.L': (10, 0, 0), 'to.L': (-14, 0, 0)}, 'pl': (0, 0, -0.04)}
LEFT_RELAXED = {'b': {'el.L': (-6, -6, 0), 'wr.L': (-14, 0, 0)}}
RIGHT_RELAXED = {'b': {'el.R': (-6, 6, 0), 'wr.R': (-14, 0, 0)}}
READY_SWORD = {'ikR': (-0.27, -0.16, 1.02), 'sw': ((-0.22, -0.62, -0.75), (-0.9, 0.3, 0))}

SCAB_MOUTH = Vector((0.185, -0.06, 0.985))
SCAB_AXIS = Vector((0.10, 0.36, -0.93)).normalized()


def breathe(i, n):
    s = math.sin(2 * math.pi * i / n)
    return {'b': {'chest': (1.5 * s, 0, 0), 'neck': (-1.5 * s, 0, 0), 'sh.R': (0, 0, 0), 'sh.L': (0, 0, 0)},
            'pl': (0, 0, -0.02 - 0.008 * (1 + s) / 2)}


def idle(armed=True, n=4):
    out = []
    for i in range(n):
        p = M(KNEES, LEFT_RELAXED, breathe(i, n))
        if armed:
            p = M(p, READY_SWORD, {'b': {'chest': (0, 0, 4)}})
        else:
            p = M(p, RIGHT_RELAXED, {'sword': 'sheath'})
        out.append(p)
    return out


def gait(i, n, stride, knee, bob, lean, arm, armed, run=False):
    ph = 2 * math.pi * i / n
    s, c = math.sin(ph), math.cos(ph)
    # right leg forward when s > 0
    lift_r = max(0.0, -math.sin(ph + 0.6))   # knee lift while swinging forward
    lift_l = max(0.0, math.sin(ph + 0.6))
    b = {
        'kn.R': (-stride * s - knee * lift_r * 0.5, 0, 0), 'an.R': (knee * lift_r + 6, 0, 0),
        'kn.L': (stride * s - knee * lift_l * 0.5, 0, 0), 'an.L': (knee * lift_l + 6, 0, 0),
        'to.R': (-8 * lift_r, 0, 0), 'to.L': (-8 * lift_l, 0, 0),
        'waist': (lean, 0, 4 * s), 'chest': (lean * 0.5, 0, -6 * s), 'neck': (-lean * 1.2, 0, 2 * s),
        'el.L': (-arm * s - (10 if run else 0), -5, 0), 'wr.L': (-(arm * 0.5) * max(0, -s) - (40 if run else 12), 0, 0),
    }
    p = {'b': b, 'pl': (0, 0, -0.025 - bob * abs(c))}
    if armed:
        if run:
            hand = (-0.28, 0.06 + 0.06 * s, 0.95 + 0.02 * c)
            p = M(p, {'ikR': hand, 'sw': ((-0.25, 0.72, -0.65), (-0.95, -0.2, 0))})
        else:
            hand = (-0.27, -0.14 + 0.04 * s, 1.0 + 0.01 * c)
            p = M(p, {'ikR': hand, 'sw': ((-0.22, -0.66, -0.72), (-0.9, 0.3, 0))})
    else:
        p = M(p, {'b': {'el.R': (arm * s - (10 if run else 0), 5, 0),
                         'wr.R': (-(arm * 0.5) * max(0, s) - (40 if run else 12), 0, 0)},
                  'sword': 'sheath'})
    return p


def walk(armed=True, n=8):
    return [M(gait(i, n, 24, 34, 0.018, 3, 18, armed), {'cloak': (6 + 3 * math.sin(4 * math.pi * i / n), 0, 0)})
            for i in range(n)]


def sprint(armed=True, n=6):
    return [M(gait(i, n, 44, 70, 0.04, 16, 42, armed, run=True),
              {'rig': {'up': 0.02}, 'cloak': (30 + 6 * math.sin(2 * math.pi * i / n), 0, 4 * math.sin(2 * math.pi * i / n))})
            for i in range(n)]


def roll(armed=True):
    """A Souls-like roll with weight (2026-12-08): he loads on his legs, dives with the body stretched, lands on
    the shoulder, turns tucked, lands squashed, brakes with a skid and stands. The cloak and scarf lag behind the
    turn and overshoot when he stops. 10 frames; HeroSpriteDriver gives each its own share of the dodge time
    (ROLL_TIMING), so the dive and the turn are quick and the landing and getting up are held."""
    tuck = {'b': {'kn.R': (-95, 0, 0), 'an.R': (120, 0, 0), 'kn.L': (-85, 0, 0), 'an.L': (115, 0, 0),
                  'waist': (35, 0, 0), 'chest': (25, 0, 0), 'neck': (20, 0, 0),
                  'el.L': (-60, -10, 0), 'wr.L': (-70, 0, 0)}}
    load = {'b': {'kn.R': (-60, 0, 0), 'an.R': (85, 0, 0), 'kn.L': (-38, 0, 0), 'an.L': (76, 0, 0), 'to.L': (-10, 0, 0),
                  'waist': (16, 0, 0), 'chest': (6, 0, 0), 'neck': (-8, 0, 0),
                  'el.L': (-45, -8, 0), 'wr.L': (-30, 0, 0)}, 'pl': (0, 0.02, -0.22)}
    dive = {'b': {'kn.R': (26, 0, 0), 'an.R': (12, 0, 0), 'to.R': (22, 0, 0),        # back leg still pushing
                  'kn.L': (-72, 0, 0), 'an.L': (88, 0, 0),
                  'waist': (18, 0, 0), 'chest': (8, 0, 0), 'neck': (-28, 0, 0),
                  'el.L': (-105, -12, 0), 'wr.L': (-8, 0, 0)}, 'pl': (0, -0.04, -0.10)}
    land = {'b': {'kn.R': (-82, 0, 0), 'an.R': (104, 0, 0), 'kn.L': (-58, 0, 0), 'an.L': (96, 0, 0), 'to.L': (-12, 0, 0),
                  'waist': (32, 0, 0), 'chest': (14, 0, 0), 'neck': (-8, 0, 0),
                  'el.L': (-25, -48, 0), 'wr.L': (-20, 0, 0)}, 'pl': (0, 0.0, -0.30)}
    skid = {'b': {'kn.R': (-48, 0, 0), 'an.R': (62, 0, 0), 'kn.L': (-22, -4, 0), 'an.L': (42, 0, 0), 'to.L': (-14, 0, 0),
                  'waist': (16, 0, 0), 'chest': (6, 0, 0), 'neck': (-6, 0, 0),
                  'el.L': (-30, -34, 0), 'wr.L': (-36, 0, 0)}, 'pl': (0, 0.03, -0.16)}
    rise = M(KNEES, {'b': {'waist': (8, 0, 0), 'kn.R': (-14, 0, 0), 'an.R': (22, 0, 0), 'el.L': (-14, -14, 0)},
                     'pl': (0, 0, -0.07)})
    if armed:
        tuck = M(tuck, {'ikR': (-0.24, -0.30, 0.80), 'sw': ((-0.25, 0.95, -0.15), (0, 0, 1))})
        load = M(load, {'ikR': (-0.28, -0.24, 0.82), 'sw': ((-0.15, 0.30, -0.94), (-1, 0, 0))})
        dive = M(dive, {'ikR': (-0.22, -0.40, 0.92), 'sw': ((-0.20, 0.92, -0.30), (0, 0, 1))})   # blade kept back
        land = M(land, {'ikR': (-0.30, -0.22, 0.78), 'sw': ((-0.30, 0.60, -0.74), (-1, 0, 0))})
        skid = M(skid, {'ikR': (-0.30, -0.18, 0.86), 'sw': ((-0.25, 0.10, -0.96), (-1, 0, 0))})
        rise = M(rise, READY_SWORD)
        settle = M(KNEES, LEFT_RELAXED, READY_SWORD, {'b': {'chest': (0, 0, 4)}})
    else:
        sh = {'sword': 'sheath'}
        tuck = M(tuck, {'b': {'el.R': (-60, 10, 0), 'wr.R': (-70, 0, 0)}}, sh)
        load = M(load, {'b': {'el.R': (-50, 8, 0), 'wr.R': (-30, 0, 0)}}, sh)
        dive = M(dive, {'b': {'el.R': (-100, 12, 0), 'wr.R': (-8, 0, 0)}}, sh)
        land = M(land, {'b': {'el.R': (-25, 46, 0), 'wr.R': (-20, 0, 0)}}, sh)
        skid = M(skid, {'b': {'el.R': (-24, 30, 0), 'wr.R': (-30, 0, 0)}}, sh)
        rise = M(rise, {'b': {'el.R': (-12, 12, 0), 'wr.R': (-18, 0, 0)}}, sh)
        settle = M(KNEES, LEFT_RELAXED, RIGHT_RELAXED, sh)
    half = {'b': {'kn.R': (35, 0, 0), 'an.R': (-30, 0, 0), 'kn.L': (25, 0, 0), 'an.L': (-25, 0, 0),
                  'waist': (-6, 0, 0), 'el.L': (20, -10, 0)}}     # legs opening to land
    piv = (0, -0.12, 0.66)
    return [
        M(load, {'rig': {'pitch': 3, 'fwd': -0.02, 'sq': 0.06}, 'cloak': (6, 0, 0)}),
        M(dive, {'rig': {'pitch': 30, 'fwd': 0.08, 'up': 0.06, 'sq': -0.07}, 'cloak': (30, 0, 2)}),
        M(tuck, {'pl': (0, 0, -0.30), 'rig': {'pitch': 108, 'piv': piv, 'up': -0.12}, 'cloak': (62, 0, 4)}),
        M(tuck, {'pl': (0, 0, -0.35), 'rig': {'pitch': 178, 'piv': piv, 'up': -0.21}, 'cloak': (78, 0, 2)}),
        M(tuck, {'pl': (0, 0, -0.35), 'rig': {'pitch': 252, 'piv': piv, 'up': -0.21}, 'cloak': (48, 0, -2)}),
        M(tuck, half, {'pl': (0, 0, -0.30), 'rig': {'pitch': 322, 'piv': piv, 'up': -0.14}, 'cloak': (14, 0, -4)}),
        M(land, {'rig': {'pitch': 4, 'sq': 0.14}, 'cloak': (-38, 0, -2)}),
        M(skid, {'rig': {'pitch': -6, 'fwd': 0.03, 'sq': 0.04}, 'cloak': (-22, 0, 0)}),
        M(rise, {'rig': {'pitch': 2}, 'cloak': (10, 0, 0)}),
        M(settle, {'cloak': (3, 0, 0)}),
    ]


def hurt(armed=True):
    base = M(KNEES, LEFT_RELAXED, READY_SWORD if armed else M(RIGHT_RELAXED, {'sword': 'sheath'}))
    hit = {'b': {'waist': (-14, 0, -6), 'chest': (-12, 0, -4), 'neck': (-18, 0, 0), 'head': (-10, 6, 0),
                 'el.L': (-30, -35, 0), 'wr.L': (-30, 0, 0),
                 'kn.R': (10, 0, 0), 'an.R': (10, 0, 0), 'kn.L': (-22, 0, 0), 'an.L': (30, 0, 0)},
           'pl': (0, 0.06, -0.03)}
    if armed:
        hit_sw = {'ikR': (-0.33, 0.02, 1.12), 'sw': ((-0.5, -0.3, -0.8), (-0.8, 0.5, 0))}
    else:
        hit_sw = {'b': {'el.R': (-30, 35, 0), 'wr.R': (-30, 0, 0)}}
    f1 = M(base, hit, hit_sw)
    f2 = M(base, {'b': {k: (v[0] * 0.75, v[1] * 0.75, v[2] * 0.75) for k, v in hit['b'].items()}, 'pl': (0, 0.07, -0.05)},
           hit_sw, {'b': {'waist': (8, 0, 0), 'neck': (6, 0, 0)}})
    f3 = M(base, {'b': {'waist': (6, 0, 0), 'chest': (4, 0, 0), 'kn.L': (-10, 0, 0), 'an.L': (14, 0, 0)},
                  'pl': (0, 0.03, -0.04)})
    return [f1, f2, f3]


def death():
    piv = (0, -0.38, 0.06)
    st = []
    st.append(M(KNEES, {'b': {'waist': (-16, 0, -8), 'chest': (-10, 0, 0), 'neck': (-20, 0, 0),
                              'el.L': (-25, -30, 0), 'el.R': (-20, 25, 0)}, 'pl': (0, 0.05, -0.03)},
                {'ikR': (-0.36, 0.0, 1.05), 'sw': ((-0.6, -0.2, -0.75), (-0.8, 0.5, 0))}))
    st.append(M({'b': {'kn.R': (-40, 0, 0), 'an.R': (75, 0, 0), 'kn.L': (-35, 0, 0), 'an.L': (70, 0, 0),
                       'waist': (10, 0, 0), 'neck': (15, 0, 0), 'el.L': (-5, -10, 0), 'el.R': (-5, 10, 0)},
                 'pl': (0, 0, -0.16)}, {'ikR': (-0.33, -0.1, 0.78), 'sw': ((-0.3, -0.5, -0.8), (-0.9, 0.3, 0))}))
    knees = {'b': {'kn.R': (-85, 0, 0), 'an.R': (175, 0, 0), 'to.R': (-30, 0, 0),
                   'kn.L': (-80, 0, 0), 'an.L': (170, 0, 0), 'to.L': (-30, 0, 0),
                   'waist': (25, 0, 0), 'chest': (10, 0, 0), 'neck': (20, 0, 0),
                   'el.L': (5, -12, 0), 'el.R': (5, 12, 0)}, 'pl': (0, 0, -0.42)}
    st.append(M(knees, {'ikR': (-0.33, -0.25, 0.42), 'sw': ((-0.4, -0.6, -0.65), (-0.9, 0.3, 0))}))
    st.append(M(knees, {'b': {'waist': (10, 0, 0)}, 'rig': {'pitch': 35, 'piv': (0, -0.2, 0.06), 'fwd': -0.2}, 'cloak': (-35, 0, 0)},
                {'b': {'el.R': (-40, 20, 0), 'el.L': (-40, -20, 0)}}))
    st.append(M(knees, {'b': {'kn.R': (40, 0, 0), 'kn.L': (40, 0, 0), 'an.R': (-80, 0, 0), 'an.L': (-80, 0, 0),
                              'el.R': (-80, 30, 0), 'el.L': (-80, -30, 0)},
                        'rig': {'pitch': 70, 'piv': piv, 'fwd': -0.4}, 'cloak': (-45, 0, 0)}))
    st.append(M({'b': {'kn.R': (0, 4, 0), 'an.R': (5, 0, 0), 'kn.L': (-6, -6, 0), 'an.L': (20, 0, 0),
                       'el.R': (-150, 40, 0), 'wr.R': (-20, 0, 0), 'el.L': (-120, -50, 0), 'wr.L': (-10, 0, 0),
                       'neck': (-20, 0, 15), 'head': (-10, 0, 20)},
                 'rig': {'pitch': 90, 'piv': piv, 'up': -0.04, 'fwd': -0.85}, 'cloak': (-10, 0, 0)}))
    return st


def sheathe():
    """Ready -> sheathed (draw is this list reversed)."""
    hand_over = tuple(SCAB_MOUTH - SCAB_AXIS * 0.46)
    look = {'b': {'neck': (12, 0, 14), 'chest': (4, 0, 10)}}
    st = []
    st.append(M(KNEES, LEFT_RELAXED, READY_SWORD))
    st.append(M(KNEES, look, {'b': {'el.L': (-10, -12, 0)}},
                {'ikR': (0.02, -0.26, 1.15), 'sw': (tuple(SCAB_AXIS * 0.7 + Vector((0, -0.4, 0.2))), (0, 0, 1))}))
    st.append(M(KNEES, look, {'b': {'el.L': (-12, -14, 0)}},
                {'ikR': hand_over, 'sw': (tuple(SCAB_AXIS), (1, 0, 0))}))
    st.append(M(KNEES, look, {'b': {'el.L': (-12, -14, 0)}}, {'sword': 0.55, 'ikR': 'grip'}))
    st.append(M(KNEES, look, {'b': {'el.L': (-8, -10, 0)}}, {'sword': 'sheath', 'ikR': 'grip'}))
    st.append(M(KNEES, LEFT_RELAXED, RIGHT_RELAXED, {'sword': 'sheath'}))
    return st


# ---- attacks ---------------------------------------------------------------------------------------
# Blade directions in armature space: -Y is in front of him, -X his right, +X his left.

def swing(stance, keys):
    """keys: list of (hand_target, blade_dir, edge_dir, extra_pose)."""
    out = []
    for hand, blade, edge, extra in keys:
        p = M(stance, {'ikR': hand, 'sw': (nrm(blade), edge)}, extra)
        out.append(p)
    return out


def light1():
    # wide slash from his right to his left at chest height
    st = M(GUARD_LEGS, LEFT_RELAXED)
    return swing(st, [
        ((-0.30, -0.08, 1.12), (-0.85, 0.35, 0.2), (0, 0, 1), {'b': {'waist': (2, 0, -14), 'chest': (0, 0, -16), 'el.L': (-20, -10, 0)}}),
        ((-0.36, 0.06, 1.18), (-0.75, 0.6, 0.15), (0, 0, 1), {'b': {'waist': (0, 0, -22), 'chest': (0, 0, -24), 'el.L': (-30, -15, 0)}}),
        ((-0.10, -0.42, 1.14), (-0.15, -1.0, 0.0), (0, 0, 1), {'b': {'waist': (8, 0, 6), 'chest': (6, 0, 8), 'el.L': (-15, -25, 0)}, 'pl': (0, -0.04, -0.05)}),
        ((0.20, -0.30, 1.08), (0.95, -0.25, -0.15), (0, 0, 1), {'b': {'waist': (10, 0, 22), 'chest': (6, 0, 24), 'el.L': (10, -40, 0)}, 'pl': (0, -0.05, -0.05)}),
        ((0.12, -0.22, 1.02), (0.7, -0.45, -0.55), (0, 0, 1), {'b': {'waist': (6, 0, 16), 'chest': (4, 0, 14), 'el.L': (0, -25, 0)}, 'pl': (0, -0.04, -0.05)}),
    ])


def light2():
    # rising backhand from his low left to his high right
    st = M(GUARD_LEGS, LEFT_RELAXED)
    return swing(st, [
        ((0.14, -0.20, 0.98), (0.7, -0.3, -0.6), (0, 0, 1), {'b': {'waist': (8, 0, 18), 'chest': (6, 0, 20)}, 'pl': (0, -0.04, -0.05)}),
        ((0.18, -0.08, 0.90), (0.75, 0.25, -0.6), (0, 0, -1), {'b': {'waist': (14, 0, 26), 'chest': (8, 0, 28), 'el.L': (10, -30, 0)}, 'pl': (0, -0.03, -0.07)}),
        ((-0.06, -0.42, 1.10), (-0.1, -0.9, 0.42), (0, 0, -1), {'b': {'waist': (4, 0, 0), 'chest': (0, 0, -4), 'el.L': (-10, -30, 0)}, 'pl': (0, -0.05, -0.04)}),
        ((-0.32, -0.20, 1.40), (-0.65, -0.2, 0.75), (0, 0, -1), {'b': {'waist': (-6, 0, -22), 'chest': (-8, 0, -24), 'el.L': (-30, -15, 0)}, 'pl': (0, -0.04, -0.02)}),
        ((-0.30, -0.16, 1.22), (-0.5, -0.5, 0.2), (0, 0, -1), {'b': {'waist': (0, 0, -14), 'chest': (0, 0, -14), 'el.L': (-20, -10, 0)}, 'pl': (0, -0.03, -0.03)}),
    ])


def light3():
    # pull back and lunge into a thrust
    lunge_legs = {'b': {'kn.R': (-50, 0, 0), 'an.R': (55, 0, 0), 'to.R': (0, 0, 0),
                        'kn.L': (30, -4, 0), 'an.L': (6, 0, 0), 'to.L': (-25, 0, 0)}, 'pl': (0, -0.10, -0.10)}
    st = M(LEFT_RELAXED)
    return [
        M(GUARD_LEGS, st, {'ikR': (-0.30, 0.10, 1.10), 'sw': (nrm((-0.05, -1.0, 0.05)), (1, 0, 0)),
                           'b': {'waist': (-4, 0, -16), 'chest': (-2, 0, -14), 'el.L': (-35, -20, 0), 'wr.L': (-40, 0, 0)}}),
        M(GUARD_LEGS, st, {'ikR': (-0.32, 0.18, 1.14), 'sw': (nrm((-0.05, -1.0, 0.08)), (1, 0, 0)),
                           'b': {'waist': (-6, 0, -22), 'chest': (-4, 0, -20), 'el.L': (-50, -25, 0), 'wr.L': (-50, 0, 0)}, 'pl': (0, 0.03, -0.07)}),
        M(lunge_legs, st, {'ikR': (-0.16, -0.40, 1.16), 'sw': (nrm((0.0, -1.0, 0.0)), (1, 0, 0)),
                           'b': {'waist': (14, 0, 8), 'chest': (8, 0, 10), 'el.L': (6, -62, 0), 'wr.L': (-6, 0, 0)}}),
        M(lunge_legs, st, {'ikR': (-0.08, -0.58, 1.18), 'sw': (nrm((0.0, -1.0, 0.0)), (1, 0, 0)),
                           'b': {'waist': (18, 0, 14), 'chest': (10, 0, 14), 'el.L': (14, -76, 0), 'wr.L': (-4, 0, 0)},
                           'pl': (0, -0.13, -0.12), 'cloak': (14, 0, 0)}),
        M(lunge_legs, st, {'ikR': (-0.12, -0.50, 1.14), 'sw': (nrm((0.0, -1.0, -0.1)), (1, 0, 0)),
                           'b': {'waist': (16, 0, 12), 'chest': (8, 0, 12), 'el.L': (10, -66, 0), 'wr.L': (-8, 0, 0)},
                           'pl': (0, -0.12, -0.12), 'cloak': (10, 0, 0)}),
        M(GUARD_LEGS, st, READY_SWORD, {'b': {'waist': (6, 0, 2)}, 'pl': (0, -0.05, -0.05)}),
    ]


def heavy1():
    # two hands: raise overhead, chop down in front
    st = {'gripL': True}
    return [
        M(GUARD_LEGS, st, {'ikR': (-0.18, -0.22, 1.20), 'sw': (nrm((-0.2, -0.6, 0.75)), (-1, 0, 0)), 'b': {'waist': (-4, 0, -6)}}),
        M(GUARD_LEGS, st, {'ikR': (-0.10, -0.05, 1.62), 'sw': (nrm((0.0, 0.55, 0.85)), (-1, 0, 0)), 'b': {'waist': (-10, 0, -6), 'chest': (-8, 0, 0), 'neck': (6, 0, 0)}, 'pl': (0, 0.02, -0.02)}),
        M(GUARD_LEGS, st, {'ikR': (-0.08, -0.02, 1.68), 'sw': (nrm((0.0, 0.85, 0.5)), (-1, 0, 0)), 'b': {'waist': (-14, 0, -8), 'chest': (-10, 0, 0), 'neck': (8, 0, 0)}, 'pl': (0, 0.03, -0.02)}),
        M(GUARD_LEGS, st, {'ikR': (-0.08, -0.45, 1.42), 'sw': (nrm((0.0, -0.75, 0.66)), (-1, 0, 0)), 'b': {'waist': (10, 0, 0), 'chest': (6, 0, 0)}, 'pl': (0, -0.05, -0.07)}),
        M(GUARD_LEGS, st, {'ikR': (-0.08, -0.50, 0.95), 'sw': (nrm((0.0, -0.6, -0.8)), (-1, 0, 0)), 'b': {'waist': (28, 0, 0), 'chest': (14, 0, 0), 'neck': (-14, 0, 0)}, 'pl': (0, -0.08, -0.13)}),
        M(GUARD_LEGS, st, {'ikR': (-0.12, -0.36, 1.00), 'sw': (nrm((-0.1, -0.7, -0.7)), (-1, 0, 0)), 'b': {'waist': (16, 0, 0), 'chest': (8, 0, 0)}, 'pl': (0, -0.05, -0.08)}),
    ]


def heavy2():
    # two hands: wind up over his left shoulder, sweep wide to his right
    st = {'gripL': True}
    return [
        M(GUARD_LEGS, st, {'ikR': (0.10, -0.25, 1.25), 'sw': (nrm((0.5, -0.3, 0.8)), (0, -1, 0)), 'b': {'waist': (0, 0, 16), 'chest': (0, 0, 18)}}),
        M(GUARD_LEGS, st, {'ikR': (0.22, -0.02, 1.40), 'sw': (nrm((0.6, 0.6, 0.5)), (0, -1, 0)), 'b': {'waist': (-4, 0, 30), 'chest': (-4, 0, 32), 'neck': (0, 0, -20)}, 'pl': (0, 0.02, -0.05)}),
        M(GUARD_LEGS, st, {'ikR': (0.10, -0.45, 1.18), 'sw': (nrm((0.75, -0.65, 0.05)), (0, 0, 1)), 'b': {'waist': (6, 0, 14), 'chest': (4, 0, 14)}, 'pl': (0, -0.04, -0.08)}),
        M(GUARD_LEGS, st, {'ikR': (-0.12, -0.50, 1.12), 'sw': (nrm((-0.2, -1.0, -0.05)), (0, 0, 1)), 'b': {'waist': (8, 0, -6), 'chest': (6, 0, -8)}, 'pl': (0, -0.06, -0.09)}),
        M(GUARD_LEGS, st, {'ikR': (-0.40, -0.25, 1.08), 'sw': (nrm((-0.95, 0.15, -0.2)), (0, 0, 1)), 'b': {'waist': (8, 0, -30), 'chest': (4, 0, -32), 'neck': (0, 0, 18)}, 'pl': (0, -0.05, -0.09)}),
        M(GUARD_LEGS, st, {'ikR': (-0.34, -0.18, 1.02), 'sw': (nrm((-0.7, -0.3, -0.6)), (0, 0, 1)), 'b': {'waist': (4, 0, -20), 'chest': (2, 0, -20)}, 'pl': (0, -0.04, -0.07)}),
    ]


def heavy3():
    # leap, sword high, slam it into the ground and stay low
    st = {'gripL': True}
    crouch = {'b': {'kn.R': (-50, 0, 0), 'an.R': (80, 0, 0), 'kn.L': (-30, 0, 0), 'an.L': (70, 0, 0)}, 'pl': (0, 0, -0.18)}
    air = {'b': {'kn.R': (-70, 0, 0), 'an.R': (90, 0, 0), 'kn.L': (-20, 0, 0), 'an.L': (60, 0, 0), 'to.L': (20, 0, 0)}}
    slam = {'b': {'kn.R': (-75, 0, 0), 'an.R': (85, 0, 0), 'kn.L': (40, 0, 0), 'an.L': (60, 0, 0), 'to.L': (-30, 0, 0)}, 'pl': (0, -0.10, -0.30)}
    return [
        M(crouch, st, {'ikR': (-0.12, -0.30, 1.02), 'sw': (nrm((-0.2, -0.3, 0.9)), (-1, 0, 0)), 'b': {'waist': (16, 0, 0)}}),
        M(air, st, {'ikR': (-0.08, -0.08, 1.66), 'sw': (nrm((0, 0.4, 0.92)), (-1, 0, 0)), 'b': {'waist': (-12, 0, 0), 'chest': (-8, 0, 0)}, 'rig': {'up': 0.22}}),
        M(air, st, {'ikR': (-0.08, 0.02, 1.70), 'sw': (nrm((0, 0.9, 0.42)), (-1, 0, 0)), 'b': {'waist': (-16, 0, 0), 'chest': (-12, 0, 0), 'neck': (10, 0, 0)}, 'rig': {'up': 0.32}}),
        M(air, st, {'ikR': (-0.08, -0.45, 1.45), 'sw': (nrm((0, -0.6, 0.8)), (-1, 0, 0)), 'b': {'waist': (10, 0, 0), 'chest': (6, 0, 0)}, 'rig': {'up': 0.18}}),
        M(slam, st, {'ikR': (-0.06, -0.55, 0.62), 'sw': (nrm((0, -0.35, -0.94)), (-1, 0, 0)), 'b': {'waist': (40, 0, 0), 'chest': (16, 0, 0), 'neck': (-24, 0, 0)}}),
        M(slam, st, {'ikR': (-0.06, -0.55, 0.60), 'sw': (nrm((0, -0.3, -0.95)), (-1, 0, 0)), 'b': {'waist': (42, 0, 0), 'chest': (16, 0, 0), 'neck': (-26, 0, 0)}, 'pl': (0, -0.10, -0.32)}),
        M(crouch, st, {'ikR': (-0.10, -0.48, 0.75), 'sw': (nrm((-0.05, -0.45, -0.9)), (-1, 0, 0)), 'b': {'waist': (30, 0, 0), 'chest': (10, 0, 0)}}),
        M(GUARD_LEGS, LEFT_RELAXED, READY_SWORD, {'b': {'waist': (8, 0, 0)}}),
    ]


# ---- guard, block, parry -------------------------------------------------------------------------

GUARD_ARMS = {'gripL': True, 'ikR': (-0.10, -0.32, 1.22), 'sw': (nrm((0.35, -0.35, 0.87)), (0, -1, 0))}
GUARD_BODY = {'b': {'waist': (6, 0, -6), 'chest': (2, 0, -6), 'neck': (-4, 0, 6)}}


def guard():
    half = {'gripL': True, 'ikR': (-0.18, -0.26, 1.10), 'sw': (nrm((0.05, -0.6, 0.6)), (0, -1, 0))}
    return [M(KNEES, LEFT_RELAXED, READY_SWORD),
            M(GUARD_LEGS, half, {'b': {'waist': (4, 0, -3)}}),
            M(GUARD_LEGS, GUARD_ARMS, GUARD_BODY)]


def guard_walk(n=8):
    out = []
    for i in range(n):
        p = gait(i, n, 16, 26, 0.012, 6, 0, True)
        p['b'].pop('el.L', None)
        p['b'].pop('wr.L', None)
        p.pop('ikR', None)
        p.pop('sw', None)
        out.append(M(p, GUARD_ARMS, GUARD_BODY, {'cloak': (4, 0, 0)}))
    return out


def block():
    hit = {'gripL': True, 'ikR': (-0.08, -0.20, 1.27), 'sw': (nrm((0.45, -0.05, 0.9)), (0, -1, 0)),
           'b': {'waist': (-8, 0, -10), 'chest': (-6, 0, -6), 'neck': (-10, 0, 0),
                 'kn.L': (8, 0, 0), 'an.L': (6, 0, 0)}, 'pl': (0, 0.06, -0.05)}
    mid = {'gripL': True, 'ikR': (-0.09, -0.27, 1.24), 'sw': (nrm((0.4, -0.25, 0.88)), (0, -1, 0)),
           'b': {'waist': (0, 0, -8), 'neck': (-4, 0, 3)}, 'pl': (0, 0.03, -0.04)}
    return [M(GUARD_LEGS, hit), M(GUARD_LEGS, mid), M(GUARD_LEGS, GUARD_ARMS, GUARD_BODY)]


def parry():
    st = M(GUARD_LEGS)
    return [
        M(st, GUARD_ARMS, GUARD_BODY),
        M(st, {'ikR': (0.04, -0.30, 1.25), 'sw': (nrm((0.85, -0.3, 0.45)), (0, -1, 0)),
               'b': {'waist': (2, 0, 14), 'chest': (0, 0, 12), 'el.L': (-30, -20, 0)}}),
        M(st, {'ikR': (-0.30, -0.36, 1.18), 'sw': (nrm((-0.85, -0.45, 0.25)), (0, 0, 1)),
               'b': {'waist': (8, 0, -22), 'chest': (4, 0, -20), 'el.L': (10, -40, 0)}, 'pl': (0, -0.04, -0.05)}),
        M(st, {'ikR': (-0.34, -0.24, 1.08), 'sw': (nrm((-0.75, -0.25, -0.35)), (0, 0, 1)),
               'b': {'waist': (6, 0, -18), 'chest': (2, 0, -16), 'el.L': (0, -30, 0)}, 'pl': (0, -0.03, -0.05)}),
        M(st, {'gripL': True, 'ikR': (-0.14, -0.30, 1.16), 'sw': (nrm((0.1, -0.45, 0.85)), (0, -1, 0)),
               'b': {'waist': (4, 0, -6)}}),
    ]


CLIPS = None


def bpy_has_shield():
    import bpy
    return 'Shield' in bpy.data.objects and 'ShieldBackHold' in bpy.data.objects


def bpy_has_axe():
    import bpy
    return 'Axe' in bpy.data.objects and 'AxeBackHold' in bpy.data.objects

# Frames that sweep the blade (they get a smear) and the phase ranges used by the game:
# startup = frames before the hit, active = the frames with the smear, recovery = the rest.
SMEAR = {'light1': [2, 3], 'light2': [2, 3], 'light3': [3], 'heavy1': [3, 4], 'heavy2': [2, 3, 4], 'heavy3': [4],
         'parry': [2]}


def mark(clips):
    for k, idx in SMEAR.items():
        if k not in clips:
            continue
        for i in idx:
            clips[k][i]['smear'] = True
    return clips


def build():
    global CLIPS
    sh = sheathe()
    CLIPS = {
        'idle': idle(True), 'walk': walk(True), 'sprint': sprint(True), 'roll': roll(True), 'hurt': hurt(True),
        'death': death(),
        'idle_s': idle(False), 'walk_s': walk(False), 'sprint_s': sprint(False), 'roll_s': roll(False),
        'hurt_s': hurt(False),
        'sheathe': sh,
        'light1': light1(), 'light2': light2(), 'light3': light3(),
        'heavy1': heavy1(), 'heavy2': heavy2(), 'heavy3': heavy3(),
        'guard': guard(), 'guard_walk': guard_walk(), 'block': block(), 'parry': parry(),
    }
    if bpy_has_axe():
        CLIPS.update(build_axe_clips())
    if bpy_has_shield():
        CLIPS.update(build_shield_clips())
    mark(CLIPS)
    # the rolls: the cloak and the scarf tail are cloth (hero_cloak_sim.py), not one piece swung about the neck
    for name in ROLL_CLOTH:
        for i, s in enumerate(CLIPS.get(name, [])):
            s.pop('cloak', None)
            s['cloaksim'] = (name, i)
    return CLIPS


ROLL_CLOTH = ['roll', 'roll_s', 'roll_h']


# ==== war axe (session 5, 2026-12-13) ================================================================
# Two hands, heavy and slow. Its own poses; the clips with the axe hung on his back are the sword's sheathed
# clips (idle_s, walk_s, sprint_s, roll_s, hurt_s): the body does the same, only the layer changes.
# Names end in _h (hacha). The right hand holds the haft 0.38 m under the head; the left goes to the butt.
# In 'sw' the first vector is where the HEAD points, the second where its EDGE faces.

AXE_H = {'wpn': 'axe', 'axe': 'hand', 'sword': 'sheath'}
AXE_2H = dict(AXE_H, gripL=True)


def ax(hand, head, edge, *extra, two=True):
    return M(AXE_2H if two else AXE_H, {'ikR': hand, 'sw': (nrm(head), edge)}, *extra)


AXE_READY = {'ikR': (-0.20, -0.25, 0.92), 'sw': (nrm((-0.30, -0.35, -0.88)), (-1, 0, 0))}    # low, head by the right shin,
                                                                                               # the flat of the blade to the front
AXE_BODY = {'b': {'waist': (4, 0, -6), 'chest': (2, 0, -4), 'neck': (-2, 0, 6)}}
# Standing and walking (session 8): the head held out to his right at knee height, the haft across the body,
# so from the front the head stands clear of the leg and the cloak instead of hiding by the shin. The other
# clips still start and end on AXE_READY (it shifts the head about 30 cm).
# 2026-12-23: the head goes further out to his side and up to hip height (was out and forward at knee height):
# in the lower-right view (1) it hid behind the cloak by his foot; now it stands clear of the silhouette in
# views 0, 1 and 7 too.
AXE_IDLE_HAND = (-0.30, -0.14, 1.00)
AXE_IDLE_HEAD = (-0.95, 0.05, -0.30)
AXE_IDLE_EDGE = (-0.3, 0, 0.95)         # out and up, the flat of the blade to the front


def idle_h(n=4):
    pose = {'ikR': AXE_IDLE_HAND, 'sw': (nrm(AXE_IDLE_HEAD), AXE_IDLE_EDGE)}
    return [M(KNEES, AXE_2H, pose, AXE_BODY, breathe(i, n)) for i in range(n)]


def _legs_only(p):
    for k in ('el.L', 'wr.L', 'el.R', 'wr.R'):
        p['b'].pop(k, None)
    for k in ('ikR', 'sw'):
        p.pop(k, None)
    return p


def walk_h(n=8):
    out = []
    for i in range(n):
        s = math.sin(2 * math.pi * i / n)
        c = math.cos(2 * math.pi * i / n)
        p = _legs_only(gait(i, n, 22, 30, 0.022, 5, 0, True))
        hx, hy, hz = AXE_IDLE_HAND
        hand = (hx, hy + 0.02 * s, hz + 0.015 * abs(c))        # the head swings a little with the step
        head = (AXE_IDLE_HEAD[0] + 0.05 * s, AXE_IDLE_HEAD[1], AXE_IDLE_HEAD[2])
        out.append(M(p, AXE_2H, {'ikR': hand, 'sw': (nrm(head), AXE_IDLE_EDGE)},
                     AXE_BODY, {'cloak': (6 + 3 * math.sin(4 * math.pi * i / n), 0, 0)}))
    return out


def sprint_h(n=6):
    """He runs with the axe in his right hand, trailing low behind him; the left arm pumps."""
    out = []
    for i in range(n):
        s = math.sin(2 * math.pi * i / n)
        p = gait(i, n, 40, 64, 0.04, 18, 40, True, run=True)
        p.pop('ikR', None)
        p.pop('sw', None)
        hand = (-0.30, 0.08 + 0.05 * s, 0.90)
        out.append(M(p, AXE_H, {'ikR': hand, 'sw': (nrm((-0.18, 0.70, -0.68)), (0, 0, -1))},
                     {'rig': {'up': 0.02}, 'cloak': (28 + 6 * s, 0, 4 * s)}))
    return out


def roll_h():
    """The sword's roll with the axe held tight against the body in both hands."""
    keys = [((-0.20, -0.25, 0.80), (-0.10, 0.50, -0.85)),     # load
            ((-0.18, -0.36, 0.95), (-0.10, 0.90, -0.30)),     # dive
            ((-0.15, -0.28, 0.82), (-0.10, 0.95, -0.20)),     # tucked x 3
            ((-0.15, -0.28, 0.82), (-0.10, 0.95, -0.20)),
            ((-0.15, -0.28, 0.82), (-0.10, 0.95, -0.20)),
            ((-0.15, -0.28, 0.84), (-0.10, 0.90, -0.35)),     # legs opening
            ((-0.22, -0.24, 0.80), (-0.20, 0.55, -0.80)),     # landing
            ((-0.24, -0.22, 0.86), (-0.25, 0.05, -0.97)),     # skid
            None, None]                                       # rise, settle: back to the ready hold
    out = []
    for fr, k in zip(roll(True), keys):
        if k is None:
            out.append(M(fr, AXE_2H, AXE_READY))
        else:
            out.append(M(fr, AXE_2H, {'ikR': k[0], 'sw': (nrm(k[1]), (-1, 0, 0))}))
    return out


def hurt_h():
    fr = hurt(True)
    return [M(fr[0], AXE_2H, {'ikR': (-0.22, -0.05, 1.08), 'sw': (nrm((-0.45, -0.35, -0.82)), (0, -1, 0))}),
            M(fr[1], AXE_2H, {'ikR': (-0.21, -0.12, 1.00), 'sw': (nrm((-0.38, -0.35, -0.86)), (0, -1, 0))}),
            M(fr[2], AXE_2H, AXE_READY)]


def death_h():
    """The sword's fall; the axe stays in his right hand and ends lying on the ground ahead of him."""
    fr = death()
    keys = [((-0.24, -0.05, 1.05), (-0.45, -0.30, -0.84), True),
            ((-0.24, -0.22, 0.78), (-0.25, -0.55, -0.80), True),
            ((-0.22, -0.30, 0.45), (-0.20, -0.75, -0.62), True),
            # he is tipped forward by the rig's pitch (35, 70, 90 degrees), so these are in the tipped body's
            # axes: they put the axe forward and down to the ground, then lying flat ahead of him
            (None, (-0.15, -0.988, -0.016), False),
            (None, (-0.15, -0.56, 0.81), False),
            (None, (-0.15, -0.08, 0.98), False)]
    out = []
    for f, (hand, head, two) in zip(fr, keys):
        g = dict(f)
        g.pop('ikR', None)
        add = {'sw': (nrm(head), (-1, 0, 0))}
        if hand:
            add['ikR'] = hand
        out.append(M(g, AXE_2H if two else AXE_H, add))
    return out


def sheathe_h():
    """Ready -> hung on his back (draw is this list reversed): he lifts it, brings it over his right shoulder,
    lays it on his back and lets go."""
    look = {'b': {'neck': (-6, 0, -10), 'chest': (-4, 0, -6)}}
    return [
        M(KNEES, AXE_2H, AXE_READY, AXE_BODY),
        ax((-0.16, -0.32, 1.28), (-0.20, -0.15, 0.97), (-1, 0, 0), KNEES),
        ax((-0.24, -0.10, 1.58), (-0.25, 0.65, 0.72), (-1, 0, 0), KNEES, look,
           {'b': {'el.L': (-30, -20, 0), 'wr.L': (-20, 0, 0)}}, two=False),
        M(KNEES, AXE_H, look, {'ikR': 'axeback', 'sw': 'axeback', 'b': {'el.L': (-14, -12, 0)}}),
        M(KNEES, look, {'wpn': 'axe', 'axe': 'back', 'sword': 'sheath', 'ikR': 'axeback', 'b': {'el.L': (-8, -10, 0)}}),
        M(KNEES, LEFT_RELAXED, RIGHT_RELAXED, {'wpn': 'axe', 'axe': 'back', 'sword': 'sheath'}),
    ]


def light1_h():
    # diagonal chop from above his right shoulder down to his left hip
    st = M(GUARD_LEGS)
    return [
        ax((-0.20, 0.02, 1.46), (-0.30, 0.50, 0.81), (0, -1, 0), st, {'b': {'waist': (-2, 0, -14), 'chest': (-2, 0, -16)}}),
        ax((-0.22, 0.08, 1.54), (-0.25, 0.75, 0.61), (0, -1, 0), st, {'b': {'waist': (-6, 0, -20), 'chest': (-4, 0, -22), 'neck': (0, 0, 12)}}),
        ax((-0.12, -0.45, 1.28), (-0.30, -0.90, 0.30), (0, 0, -1), st, {'b': {'waist': (8, 0, 0), 'chest': (4, 0, 2)}, 'pl': (0, -0.04, -0.05)}),
        ax((0.08, -0.42, 0.86), (0.45, -0.55, -0.70), (0, 0, -1), st, {'b': {'waist': (22, 0, 16), 'chest': (10, 0, 18), 'neck': (-10, 0, -10)}, 'pl': (0, -0.07, -0.10)}),
        ax((0.04, -0.32, 0.88), (0.30, -0.50, -0.81), (0, 0, -1), st, {'b': {'waist': (16, 0, 12), 'chest': (8, 0, 12)}, 'pl': (0, -0.05, -0.08)}),
    ]


def light2_h():
    # rising backhand from his low left to his high right
    st = M(GUARD_LEGS)
    return [
        ax((0.06, -0.32, 0.88), (0.45, -0.45, -0.77), (0, 0, 1), st, {'b': {'waist': (14, 0, 12), 'chest': (6, 0, 14)}, 'pl': (0, -0.04, -0.07)}),
        ax((0.14, -0.10, 0.84), (0.60, 0.50, -0.62), (0, 0, 1), st, {'b': {'waist': (14, 0, 26), 'chest': (8, 0, 28), 'neck': (0, 0, -16)}, 'pl': (0, -0.03, -0.08)}),
        ax((-0.06, -0.46, 1.06), (-0.20, -0.92, 0.33), (0, 0, 1), st, {'b': {'waist': (4, 0, 2), 'chest': (0, 0, 0)}, 'pl': (0, -0.05, -0.05)}),
        ax((-0.30, -0.22, 1.46), (-0.60, -0.25, 0.76), (0, 0, 1), st, {'b': {'waist': (-8, 0, -22), 'chest': (-8, 0, -24), 'neck': (0, 0, 12)}, 'pl': (0, -0.04, -0.02)}),
        ax((-0.27, -0.17, 1.32), (-0.50, -0.30, 0.81), (0, 0, 1), st, {'b': {'waist': (-4, 0, -16), 'chest': (-4, 0, -16)}, 'pl': (0, -0.03, -0.03)}),
    ]


def light3_h():
    # a step and a flat sweep at the waist, from his right to his left (third blow: hits harder)
    lunge = {'b': {'kn.R': (-46, 0, 0), 'an.R': (52, 0, 0), 'kn.L': (26, -4, 0), 'an.L': (8, 0, 0), 'to.L': (-22, 0, 0)},
             'pl': (0, -0.09, -0.10)}
    return [
        ax((-0.30, -0.05, 1.06), (-0.85, 0.45, 0.10), (0, -1, 0), GUARD_LEGS, {'b': {'waist': (2, 0, -26), 'chest': (0, 0, -26)}}),
        ax((-0.30, 0.10, 1.08), (-0.60, 0.80, 0.05), (0, -1, 0), GUARD_LEGS, {'b': {'waist': (0, 0, -34), 'chest': (-2, 0, -34), 'neck': (0, 0, 20)}, 'pl': (0, 0.03, -0.06)}),
        ax((-0.16, -0.46, 1.06), (-0.40, -0.92, 0.0), (1, 0, 0), lunge, {'b': {'waist': (10, 0, -4), 'chest': (6, 0, -4)}}),
        ax((0.18, -0.42, 1.04), (0.90, -0.42, 0.0), (0, 1, 0), lunge, {'b': {'waist': (14, 0, 18), 'chest': (8, 0, 18), 'neck': (0, 0, -12)}, 'cloak': (8, 0, 0)}),
        ax((0.24, -0.12, 1.02), (0.72, 0.68, -0.10), (0, 1, 0), lunge, {'b': {'waist': (12, 0, 22), 'chest': (6, 0, 22), 'neck': (0, 0, -14)}, 'cloak': (6, 0, 0)}),
        M(GUARD_LEGS, AXE_2H, AXE_READY, AXE_BODY, {'pl': (0, -0.05, -0.05)}),
    ]


def heavy1_h():
    # high over the head and down into the ground in front of him; the head stays buried a moment
    st = M(GUARD_LEGS)
    low = {'b': {'kn.R': (-40, 0, 0), 'an.R': (56, 0, 0), 'kn.L': (8, 0, 0), 'an.L': (24, 0, 0)}, 'pl': (0, -0.08, -0.16)}
    return [
        ax((-0.14, -0.26, 1.24), (-0.10, -0.40, 0.91), (0, -1, 0), st, {'b': {'waist': (-2, 0, -4)}}),
        ax((-0.08, 0.00, 1.70), (0.00, 0.60, 0.80), (0, -1, 0), st, {'b': {'waist': (-10, 0, -4), 'chest': (-8, 0, 0), 'neck': (8, 0, 0)}, 'pl': (0, 0.02, -0.02)}),
        ax((-0.06, 0.06, 1.74), (0.00, 0.95, 0.30), (0, -1, 0), st, {'b': {'waist': (-16, 0, -4), 'chest': (-12, 0, 0), 'neck': (10, 0, 0)}, 'pl': (0, 0.04, -0.02)}),
        ax((-0.06, -0.42, 1.52), (0.00, -0.70, 0.71), (0, -1, 0), st, {'b': {'waist': (10, 0, 0), 'chest': (6, 0, 0)}, 'pl': (0, -0.05, -0.08)}),
        ax((-0.06, -0.50, 0.80), (0.00, -0.45, -0.89), (0, -1, 0), low, {'b': {'waist': (32, 0, 0), 'chest': (14, 0, 0), 'neck': (-16, 0, 0)}}),
        ax((-0.06, -0.48, 0.76), (0.00, -0.40, -0.92), (0, -1, 0), low, {'b': {'waist': (34, 0, 0), 'chest': (14, 0, 0), 'neck': (-18, 0, 0)}, 'pl': (0, -0.08, -0.18)}),
    ]


def heavy2_h():
    # wind up over his left shoulder and sweep wide to his right, following through until his back turns
    st = M(GUARD_LEGS)
    return [
        ax((0.12, -0.20, 1.30), (0.50, 0.30, 0.81), (0, -1, 0), st, {'b': {'waist': (0, 0, 18), 'chest': (0, 0, 20)}}),
        ax((0.20, 0.00, 1.46), (0.55, 0.75, 0.37), (0, -1, 0), st, {'b': {'waist': (-4, 0, 34), 'chest': (-4, 0, 36), 'neck': (0, 0, -22)}, 'pl': (0, 0.02, -0.05)}),
        ax((0.12, -0.46, 1.14), (0.60, -0.80, 0.0), (-1, 0, 0), st, {'b': {'waist': (6, 0, 16), 'chest': (4, 0, 16)}, 'pl': (0, -0.04, -0.08)}),
        ax((-0.15, -0.50, 1.10), (-0.45, -0.90, 0.0), (-1, 0, 0), st, {'b': {'waist': (8, 0, -8), 'chest': (6, 0, -10)}, 'pl': (0, -0.06, -0.09)}),
        ax((-0.40, -0.20, 1.08), (-0.95, 0.25, -0.10), (0, 1, 0), st, {'b': {'waist': (8, 0, -32), 'chest': (4, 0, -34), 'neck': (0, 0, 20)}, 'pl': (0, -0.05, -0.09), 'cloak': (8, 0, 10)}),
        ax((-0.32, 0.00, 1.02), (-0.60, 0.70, -0.30), (0, 1, 0), st, {'b': {'waist': (6, 0, -40), 'chest': (2, 0, -40), 'neck': (0, 0, 24)}, 'pl': (0, -0.04, -0.08), 'cloak': (6, 0, 12)}),
    ]


def heavy3_h():
    # a whirl: he winds to his right and spins a full turn with the axe out, ending with the head on the ground
    st = M(GUARD_LEGS)
    out_arms = ((0.04, -0.46, 1.04), (0.30, -0.95, -0.05), (1, 0, 0))
    spin_body = {'b': {'waist': (6, 0, 10), 'chest': (4, 0, 10), 'neck': (0, 0, -8)}, 'pl': (0, -0.03, -0.08)}
    frames = [ax((-0.28, 0.02, 1.02), (-0.80, 0.55, 0.0), (0, -1, 0), st,
                 {'b': {'waist': (4, 0, -26), 'chest': (2, 0, -28), 'neck': (0, 0, 18)}, 'pl': (0, 0.02, -0.10)})]
    # session 9: the cloak is no longer one stiff piece. It swings much less as a whole and bends instead
    # ('cloakwrap', hero_pose.set_cloak_wrap): the hem lags the turn, opens like a skirt, rises and ripples,
    # and once he stops it overshoots the other way and settles.
    spin = ((60, (4, 0, -2), (-60, 0.14, 0.10, 0.04, 4, 70)),
            (150, (7, 0, -3), (-100, 0.22, 0.18, 0.05, 4, 140)),
            (240, (8, 0, -4), (-110, 0.22, 0.18, 0.05, 4, 210)),
            (330, (7, 0, -3), (-100, 0.22, 0.18, 0.05, 4, 280)))
    for yaw, cl, wrap in spin:
        frames.append(ax(*out_arms, st, spin_body, {'rig': {'yaw': yaw}, 'cloak': cl, 'cloakwrap': wrap}))
    frames.append(ax((0.06, -0.44, 0.96), (0.40, -0.85, -0.35), (1, 0, 0), st, spin_body,
                     {'rig': {'yaw': 385}, 'cloak': (6, 0, -2), 'cloakwrap': (40, 0.10, 0.06, 0.03, 4, 350)}))
    frames.append(ax((0.02, -0.42, 0.80), (0.25, -0.50, -0.83), (0, 0, -1), GUARD_LEGS,
                     {'b': {'waist': (24, 0, 6), 'chest': (10, 0, 6)}, 'pl': (0, -0.06, -0.14), 'rig': {'yaw': 368},
                      'cloak': (6, 0, -2), 'cloakwrap': (15, 0.03, 0.0, 0.015, 4, 40)}))
    frames.append(M(GUARD_LEGS, AXE_2H, AXE_READY, AXE_BODY, {'rig': {'yaw': 360}}))
    return frames


# guard: the haft across his chest in both hands, head to his right, edge up
AXE_GUARD = {'ikR': (-0.22, -0.30, 1.22), 'sw': (nrm((-0.97, -0.05, 0.22)), (0, 0, 1))}
AXE_GUARD_BODY = {'b': {'waist': (6, 0, -4), 'chest': (2, 0, -4), 'neck': (-4, 0, 4)}}


def guard_h():
    half = {'ikR': (-0.21, -0.28, 1.06), 'sw': (nrm((-0.80, -0.20, -0.56)), (0, 0, 1))}
    return [M(KNEES, AXE_2H, AXE_READY, AXE_BODY),
            M(GUARD_LEGS, AXE_2H, half, {'b': {'waist': (4, 0, -3)}}),
            M(GUARD_LEGS, AXE_2H, AXE_GUARD, AXE_GUARD_BODY)]


def guard_walk_h(n=8):
    out = []
    for i in range(n):
        p = _legs_only(gait(i, n, 16, 26, 0.012, 6, 0, True))
        out.append(M(p, AXE_2H, AXE_GUARD, AXE_GUARD_BODY, {'cloak': (4, 0, 0)}))
    return out


def block_h():
    hit = {'ikR': (-0.20, -0.16, 1.30), 'sw': (nrm((-0.95, 0.10, 0.30)), (0, 0, 1)),
           'b': {'waist': (-8, 0, -8), 'chest': (-6, 0, -4), 'neck': (-10, 0, 0), 'kn.L': (8, 0, 0), 'an.L': (6, 0, 0)},
           'pl': (0, 0.06, -0.05)}
    mid = {'ikR': (-0.21, -0.24, 1.26), 'sw': (nrm((-0.96, 0.0, 0.26)), (0, 0, 1)),
           'b': {'waist': (0, 0, -6), 'neck': (-4, 0, 3)}, 'pl': (0, 0.03, -0.04)}
    return [M(GUARD_LEGS, AXE_2H, hit), M(GUARD_LEGS, AXE_2H, mid), M(GUARD_LEGS, AXE_2H, AXE_GUARD, AXE_GUARD_BODY)]


def parry_h():
    # shoves the haft up into the blow, then hooks the weapon down and away with the head
    st = M(GUARD_LEGS)
    return [
        M(st, AXE_2H, AXE_GUARD, AXE_GUARD_BODY),
        ax((-0.20, -0.44, 1.36), (-0.95, -0.05, 0.30), (0, 0, 1), st, {'b': {'waist': (-4, 0, -6), 'chest': (-4, 0, -4)}, 'pl': (0, -0.03, -0.03)}),
        ax((-0.04, -0.46, 1.14), (-0.20, -0.85, -0.49), (1, 0, 0), st, {'b': {'waist': (10, 0, 8), 'chest': (6, 0, 10)}, 'pl': (0, -0.05, -0.06)}),
        ax((0.10, -0.36, 1.00), (0.50, -0.60, -0.62), (1, 0, 0), st, {'b': {'waist': (12, 0, 18), 'chest': (6, 0, 18)}, 'pl': (0, -0.05, -0.07)}),
        M(st, AXE_2H, AXE_GUARD, AXE_GUARD_BODY),
    ]


SMEAR_H = {'light1_h': [2, 3], 'light2_h': [2, 3], 'light3_h': [2, 3, 4], 'heavy1_h': [3, 4],
           'heavy2_h': [2, 3, 4], 'heavy3_h': [2, 3, 4], 'parry_h': [2]}
SMEAR.update(SMEAR_H)
AXE_CLIPS = ['idle_h', 'walk_h', 'sprint_h', 'roll_h', 'hurt_h', 'death_h', 'sheathe_h',
             'light1_h', 'light2_h', 'light3_h', 'heavy1_h', 'heavy2_h', 'heavy3_h',
             'guard_h', 'guard_walk_h', 'block_h', 'parry_h']


def build_axe_clips():
    return {'idle_h': idle_h(), 'walk_h': walk_h(), 'sprint_h': sprint_h(), 'roll_h': roll_h(), 'hurt_h': hurt_h(),
            'death_h': death_h(), 'sheathe_h': sheathe_h(),
            'light1_h': light1_h(), 'light2_h': light2_h(), 'light3_h': light3_h(),
            'heavy1_h': heavy1_h(), 'heavy2_h': heavy2_h(), 'heavy3_h': heavy3_h(),
            'guard_h': guard_h(), 'guard_walk_h': guard_walk_h(), 'block_h': block_h(), 'parry_h': parry_h()}


# ==== sword and shield (session 6, 2026-12-13) =======================================================
# The shield is held by a grip behind the boss in the left fist: ikL puts the left wrist, shL turns the face
# (normal, up). Names end in _e (escudo). Own clips: guard, guard walk, block and parry with the shield; the
# heavy blows one-handed with the shield forward; idle, walk and the light blows with the shield held in front;
# sheathing that ends with the shield on his back. Sprint, roll, hurt and death are the sword's own with the
# shield in his fist; the sheathed clips (idle_s, ...) are the sword's with the shield on his back.

SH_READY = {'shield': 'hand', 'ikL': (0.15, -0.30, 1.04), 'shL': (nrm((0.35, -0.94, 0.0)), (0, 0, 1))}
SH_GUARD = {'shield': 'hand', 'ikL': (0.09, -0.30, 1.22), 'shL': (nrm((0.10, -1.0, 0.05)), (0, 0, 1))}
SWORD_OVER = {'ikR': (-0.24, -0.14, 1.30), 'sw': (nrm((0.12, -0.85, 0.50)), (0, 0, -1))}   # over the shield's rim


def with_shield(frames, sh=SH_READY):
    """The sword's frames with the left arm holding the shield: the left arm's own pose and the two-handed
    grip go; the right arm does the same blow one-handed."""
    out = []
    for p in frames:
        q = {k: v for k, v in p.items() if k not in ('gripL', 'ikL', 'shL')}
        q['b'] = {k: v for k, v in p.get('b', {}).items() if k not in ('el.L', 'wr.L', 'ha.L')}
        out.append(M(q, sh))
    return out


def guard_e():
    half = {'shield': 'hand', 'ikL': (0.12, -0.30, 1.13), 'shL': (nrm((0.22, -0.97, 0.0)), (0, 0, 1))}
    return [M(KNEES, SH_READY, READY_SWORD),
            M(GUARD_LEGS, half, {'ikR': (-0.26, -0.15, 1.16), 'sw': (nrm((0.0, -0.8, 0.3)), (0, 0, -1))},
              {'b': {'waist': (4, 0, -3)}}),
            M(GUARD_LEGS, SH_GUARD, SWORD_OVER, GUARD_BODY)]


def guard_walk_e(n=8):
    out = []
    for i in range(n):
        p = _legs_only(gait(i, n, 16, 26, 0.012, 6, 0, True))
        out.append(M(p, SH_GUARD, SWORD_OVER, GUARD_BODY, {'cloak': (4, 0, 0)}))
    return out


def block_e():
    # the blow lands on the shield: it is driven back against him, he leans back and recovers
    hit = {'shield': 'hand', 'ikL': (0.07, -0.20, 1.27), 'shL': (nrm((0.10, -0.97, 0.20)), (0, 0, 1)),
           'ikR': (-0.24, -0.08, 1.30), 'sw': (nrm((0.10, -0.80, 0.58)), (0, 0, -1)),
           'b': {'waist': (-8, 0, -6), 'chest': (-6, 0, -4), 'neck': (-10, 0, 0), 'kn.L': (8, 0, 0), 'an.L': (6, 0, 0)},
           'pl': (0, 0.07, -0.05)}
    mid = {'shield': 'hand', 'ikL': (0.08, -0.26, 1.24), 'shL': (nrm((0.10, -0.99, 0.10)), (0, 0, 1)),
           'b': {'waist': (0, 0, -4), 'neck': (-4, 0, 3)}, 'pl': (0, 0.03, -0.04)}
    return [M(GUARD_LEGS, hit), M(GUARD_LEGS, SWORD_OVER, mid), M(GUARD_LEGS, SH_GUARD, SWORD_OVER, GUARD_BODY)]


def parry_e():
    # he draws the shield in, then slams it out to his left: the blow is knocked aside; the sword stays ready
    st = M(GUARD_LEGS)
    return [
        M(st, SH_GUARD, SWORD_OVER, GUARD_BODY),
        M(st, {'shield': 'hand', 'ikL': (0.11, -0.20, 1.20), 'shL': (nrm((0.45, -0.89, 0.0)), (0, 0, 1))}, SWORD_OVER,
          {'b': {'waist': (0, 0, -10), 'chest': (0, 0, -8)}}),
        M(st, {'shield': 'hand', 'ikL': (0.26, -0.44, 1.20), 'shL': (nrm((0.78, -0.62, 0.0)), (0, 0, 1))},
          {'ikR': (-0.26, -0.20, 1.20), 'sw': (nrm((0.05, -0.85, 0.40)), (0, 0, -1))},
          {'b': {'waist': (6, 0, 14), 'chest': (4, 0, 14)}, 'pl': (0, -0.05, -0.06)}),
        M(st, {'shield': 'hand', 'ikL': (0.28, -0.34, 1.14), 'shL': (nrm((0.92, -0.38, 0.0)), (0, 0, 1))},
          {'ikR': (-0.24, -0.26, 1.16), 'sw': (nrm((0.0, -0.9, 0.3)), (0, 0, -1))},
          {'b': {'waist': (6, 0, 18), 'chest': (4, 0, 16)}, 'pl': (0, -0.05, -0.06)}),
        M(st, SH_GUARD, SWORD_OVER, GUARD_BODY),
    ]


def sheathe_e():
    """Ready -> sword sheathed and shield on his back (draw is this list reversed): the sword goes in as
    usual while the shield stays up, then the left hand swings the shield over his shoulder onto his back."""
    sw = with_shield(sheathe()[:5])
    look = {'b': {'neck': (6, 0, -10), 'chest': (2, 0, -6)}}
    lift = M(KNEES, look, RIGHT_RELAXED, {'sword': 'sheath', 'shield': 'hand', 'ikL': (0.24, -0.02, 1.40),
                                          'shL': (nrm((0.85, 0.30, 0.42)), (0, 0.6, -0.8))})
    hang = M(KNEES, look, RIGHT_RELAXED, {'sword': 'sheath', 'shield': 'back', 'ikL': (0.22, 0.10, 1.34)})
    rest = M(KNEES, LEFT_RELAXED, RIGHT_RELAXED, {'sword': 'sheath', 'shield': 'back'})
    return sw + [lift, hang, rest]


SMEAR_E = {'parry_e': [2]}        # frames with the shield's trail
SHIELD_CLIPS = ['idle_e', 'walk_e', 'light1_e', 'light2_e', 'light3_e', 'heavy1_e', 'heavy2_e', 'heavy3_e',
                'guard_e', 'guard_walk_e', 'block_e', 'parry_e', 'sheathe_e']


def build_shield_clips():
    c = {'idle_e': with_shield(idle(True)), 'walk_e': with_shield(walk(True)),
         'light1_e': with_shield(light1()), 'light2_e': with_shield(light2()), 'light3_e': with_shield(light3()),
         'heavy1_e': with_shield(heavy1()), 'heavy2_e': with_shield(heavy2()), 'heavy3_e': with_shield(heavy3()),
         'guard_e': guard_e(), 'guard_walk_e': guard_walk_e(), 'block_e': block_e(), 'parry_e': parry_e(),
         'sheathe_e': sheathe_e()}
    for k in ('light1', 'light2', 'light3', 'heavy1', 'heavy2', 'heavy3'):
        SMEAR[k + '_e'] = list(SMEAR[k])        # the same blows: the trail on the same frames
    for k, idx in SMEAR_E.items():
        for i in idx:
            c[k][i]['smearE'] = True
    return c
