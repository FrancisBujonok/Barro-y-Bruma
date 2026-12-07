"""Infectados v2 con voz2.creature: mismos nombres de archivo que la versión 1."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from voz2 import creature
from enemigos import env, gurgle, body_fall, fin, add, OUT

KINDS = ['voz', 'alerta', 'ataque', 'dano', 'muerte']


def infectado2(kind, v):
    rng = np.random.default_rng(20000 + v + 97 * KINDS.index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    f = rng.uniform(80, 120)
    if kind == 'voz':          # quejido lento: entra con aire, se quiebra en fry y se apaga
        d = rng.uniform(1.4, 2.1)
        x = creature(d, [(0, f * 0.9), (0.3, f * 1.1), (0.7, f), (1, f * 0.75)], ['hh', 'u', 'o', 'u', 'hh'], rng,
                     fry=0.55, breath=0.4, grit=1.2, saliva=0.1, attack=0.3, release=0.7)
        x[:int(d * SR)] += gurgle(d, rng, (3, 7), level=0.08)
    elif kind == 'alerta':     # inhala de golpe y ruge, la garganta rota
        d = 1.1
        inh = creature(0.28, [(0, 300), (1, 380)], ['hh', 'hh'], rng, fry=0.0, breath=1.0, grit=1.0, saliva=0.0, room=0.05)
        inh = bp(inh, 900, 5000) * np.linspace(0.2, 1, len(inh)) * 0.5
        roar = creature(d, [(0, f * 1.6), (0.25, f * 2.1), (0.6, f * 1.8), (1, f * 1.2)], ['a', 'ah', 'a', 'o'], rng,
                        jitter=0.05, shimmer=0.25, fry=0.25, breath=0.45, tight=0.45, grit=2.2, sub=0.6, saliva=0.15,
                        attack=0.03, release=0.45, chest=0.8)
        x = np.zeros(len(inh) + len(roar))
        x[:len(inh)] += inh
        x[len(inh) - int(0.03 * SR):len(inh) - int(0.03 * SR) + len(roar)] += roar
    elif kind == 'ataque':     # esfuerzo corto, gruñido entre dientes
        d = 0.5
        x = creature(d, [(0, f * 1.7), (1, f * 1.2)], ['ah', 'a', 'hh'], rng, jitter=0.04, fry=0.2, breath=0.6,
                     tight=0.5, grit=2.0, sub=0.4, attack=0.015, release=0.25, chest=0.7)
    elif kind == 'dano':       # le sacan el aire: un quejido corto y cortado
        d = 0.42
        x = creature(d, [(0, f * 2.2), (0.4, f * 1.8), (1, f * 1.1)], ['e', 'a', 'hh'], rng, jitter=0.05, fry=0.3,
                     breath=0.5, tight=0.5, grit=1.8, attack=0.004, release=0.28)
    else:                      # muerte: estertor que se hunde en fry y burbujas, el cuerpo cae
        d = 2.0
        x = creature(d, [(0, f * 1.5), (0.35, f * 1.1), (1, f * 0.5)], ['a', 'o', 'u', 'hh'], rng, jitter=0.05,
                     fry=0.8, fry_f0=38, breath=0.45, grit=1.6, saliva=0.18, attack=0.02, release=1.3, rcurve=2, chest=0.8)
        g = gurgle(d, rng, (5, 12), level=0.18) * np.linspace(0.2, 1, int(d * SR))
        x[:len(g)] += g
        x = np.concatenate([x, np.zeros(int(0.5 * SR))])
        add(x, body_fall(rng, 1.0, False) * 0.8, 0.95)
    return fin(x, -2, 0.08, v)


if __name__ == '__main__':
    OUT2 = os.path.join(os.path.dirname(OUT), 'Enemigos_v2')
    os.makedirs(OUT2, exist_ok=True)
    VARS = {'voz': 3, 'alerta': 2, 'ataque': 2, 'dano': 3, 'muerte': 2}
    for k, nv in VARS.items():
        for v in range(1, nv + 1):
            write_ogg(f'{OUT2}/en_infectado_{k}_{v}.ogg', infectado2(k, v))
    print('ok')
