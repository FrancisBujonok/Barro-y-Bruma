"""Sonidos de las notas del bestiario (claude/habilidades.md, 2026-12-31).
   sfx_soplo_1..2     "Soplar la vela": toma aire, sopla corto con los labios juntos, y la mecha se ahoga
Uso: python notas.py  (salen en out/Efectos/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, done
from mundo import R

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Efectos')


def soplo(v):
    """A short breath in through the nose, a puff between the lips, and the wick that chokes with a tiny crackle."""
    rng = R(32000 + v)
    x = buf(1.1)
    n = int(0.16 * SR)
    sniff = bp(rng.standard_normal(n), 1400, 4200) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    add(x, sniff * 0.07, 0.02)
    n = int(rng.uniform(0.26, 0.31) * SR)
    t = np.linspace(0, 1, n)
    puff = bp(rng.standard_normal(n), 260, 1500) + 0.35 * bp(rng.standard_normal(n), 1500, 5200)
    env = np.minimum(1.0, t / 0.09) * np.exp(-3.2 * np.clip(t - 0.35, 0, 1)) * (1 - t) ** 0.4
    flutter = 1.0 - 0.35 * np.interp(t, np.linspace(0, 1, 9), rng.random(9))        # the lips do not hold it even
    add(x, puff * env * flutter * 0.5, 0.21)
    low = lp(rng.standard_normal(n), 190) * env                                     # air that beats on the glass
    add(x, low * 0.9, 0.225)
    for k in range(5):                                                              # the wick
        m = int(0.012 * SR)
        tick = hp(rng.standard_normal(m), 2500) * np.exp(-np.linspace(0, 7, m))
        add(x, tick * rng.uniform(0.05, 0.13), 0.42 + 0.05 * k + rng.uniform(0, 0.04))
    m = int(0.35 * SR)
    smoke = hp(rng.standard_normal(m), 3800) * np.exp(-np.linspace(0, 5, m)) * 0.022
    add(x, smoke, 0.45)
    return done(x, -9, tail=0.12)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for v in range(1, 3):
        write_ogg(f'{OUT}/sfx_soplo_{v}.ogg', soplo(v))
    print('ok')
