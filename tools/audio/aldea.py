"""Vida de Cenizal: sonidos sueltos que suenan con posición alrededor de la plaza (VillageAudio).
Es una aldea con la peste encima: poca gente, puertas tapiadas. Así que pocos sonidos y lejos unos de otros.
   sfx_gallina_1..4   cacareos sueltos (bok... bok-bok)
   sfx_gallo          el gallo al amanecer
   sfx_yunque_1..3    el herrero que sigue trabajando: tandas de martillazos sobre el yunque
   sfx_pozo           la roldana que chirría, la cadena y el balde que golpea el agua abajo
   sfx_perro_1..2     un perro sano que ladra lejos, con eco
   sfx_postigo_1..2   un postigo suelto que el viento golpea
Uso: python aldea.py  (salen en out/Mundo/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, thump, modal, metal_ring, done
from mundo import creak, wood_hit
from voz2 import creature

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Mundo')


def R(s):
    rng = np.random.default_rng(s)
    seed(int(rng.integers(1, 1 << 30)))
    return rng


def cluck(rng, f0=None, d=None):
    """One cluck: a short, nasal, rough pitch blip through a beak-sized tract."""
    f0 = f0 or rng.uniform(380, 520)
    d = d or rng.uniform(0.06, 0.11)
    x = creature(d, [(0, f0 * 1.15), (0.4, f0 * 1.3), (1, f0 * 0.9)], ['e', 'a'], rng, jitter=0.04, shimmer=0.2,
                 fry=0.0, breath=0.35, tight=0.4, drift=0.05, nasal=0.5, grit=2.2, saliva=0.0, room=0.0,
                 attack=0.004, release=0.03, chest=0.0)
    return hp(x, 500)


def gallina(v):
    rng = R(800 + v)
    x = buf(2.2)
    t = rng.uniform(0.02, 0.1)
    pattern = rng.choice([3, 4, 5, 6])
    for k in range(pattern):
        last = k == pattern - 1 and rng.random() < 0.6
        c = cluck(rng, rng.uniform(450, 560) if last else None, rng.uniform(0.18, 0.3) if last else None)
        add(x, c * (1.0 if last else rng.uniform(0.5, 0.85)), t)
        t += rng.uniform(0.11, 0.28) + (0.2 if k == 1 else 0)
    return done(simple_reverb(x, 0.3, 5000, 0.08, v), -4, tail=0.05)


def gallo():
    """Ki-ki-ri-kiii: four segments, the last held and sliding down."""
    rng = R(810)
    x = buf(2.6)
    segs = [(0.0, 0.12, 620, 700), (0.17, 0.12, 700, 760), (0.33, 0.16, 760, 820), (0.55, 1.1, 900, 650)]
    for t0, d, a, b in segs:
        y = creature(d, [(0, a), (0.3, (a + b) / 2 * 1.05), (1, b)], ['e', 'a', 'o'] if d > 0.5 else ['e', 'a'], rng,
                     jitter=0.02, shimmer=0.15, fry=0.0, breath=0.3, tight=0.35, nasal=0.4, grit=2.4, saliva=0.0,
                     room=0.0, attack=0.01, release=min(0.4, d * 0.4), chest=0.0)
        add(x, hp(y, 450), t0)
    x = simple_reverb(x, 0.6, 4000, 0.25, 9)
    return done(lp(x, 4500), -4, tail=0.2)


def yunque(v):
    """A run of hammer blows on an anvil, heard across the square: ring, a dull hit, a pause, a lighter tap."""
    rng = R(820 + v)
    x = buf(4.0)
    t = 0.05
    n = rng.integers(4, 8)
    for k in range(n):
        heavy = k % 3 != 2
        f = rng.uniform(1650, 1800) if heavy else rng.uniform(2100, 2300)
        ring = metal_ring(f, 1.2, rng, ring=0.5 if heavy else 0.3, bright=0.8)
        hit = thump(220, 90, 0.08, 20) * 0.6
        add(x, ring * (1.0 if heavy else 0.45), t)
        add(x, hit * (1 if heavy else 0.3), t)
        t += rng.uniform(0.42, 0.55) if heavy else rng.uniform(0.2, 0.28)
    x = lp(x, 4200)
    x = simple_reverb(x, 0.55, 4000, 0.3, v)     # bounces off the houses
    return done(x, -4, tail=0.3)


def pozo():
    """The windlass squeaks, the chain runs, the bucket hits the water far down."""
    rng = R(830)
    x = buf(4.5)
    add(x, creak(rng, 1.6, 55, 30, res=(500, 1100, 2400), level=1.0), 0.0)
    add(x, creak(rng, 1.0, 40, 60, res=(500, 1100, 2400), level=0.7), 1.7)
    # chain: dense small clinks
    ch = buf(1.4)
    t = 0.0
    while t < 1.3:
        add(ch, metal_ring(rng.uniform(1500, 2300), 0.08, rng, ring=0.04, bright=0.3) * rng.uniform(0.2, 0.6), t)
        t += rng.uniform(0.015, 0.05)
    add(x, lp(ch, 3500, 4) * 0.35, 1.2)
    # the splash, deep in the well: low, boomy, with a pipe-like echo
    n5 = int(0.5 * SR)
    sp = lp(rng.standard_normal(n5), 900) * np.exp(-np.linspace(0, 8, n5))
    sp[:int(0.4 * SR)] += thump(120, 60, 0.4, 10) * 0.6
    sp = simple_reverb(np.concatenate([sp, np.zeros(int(1.2 * SR))]), 0.8, 1500, 0.55, 3)
    add(x, sp * 0.6, 2.7)
    return done(x, -4, tail=0.3)


def perro(v):
    """A healthy dog barking far off: two or three barks, with the echo of the hills."""
    rng = R(840 + v)
    x = buf(3.2)
    t = 0.05
    for k in range(rng.integers(2, 4)):
        d = rng.uniform(0.12, 0.2)
        f0 = rng.uniform(300, 380)
        y = creature(d, [(0, f0 * 0.9), (0.25, f0 * 1.3), (1, f0 * 0.8)], ['o', 'a', 'u'], rng, jitter=0.03,
                     shimmer=0.15, fry=0.0, breath=0.4, tight=0.45, grit=2.5, saliva=0.0, room=0.0,
                     attack=0.005, release=d * 0.5, chest=0.6)
        add(x, y, t)
        t += rng.uniform(0.35, 0.6)
    x = lp(x, 2500)                              # far away
    x = simple_reverb(x, 0.8, 2000, 0.45, v)
    return done(x, -6, tail=0.5)


def postigo(v):
    """A loose shutter the wind slams: a creak and a wooden clap (sometimes a second, softer)."""
    rng = R(850 + v)
    x = buf(2.2)
    add(x, creak(rng, 0.5, 30, 18, level=0.6), 0.0)
    add(x, wood_hit(rng, 170, 0.9, 0.5), 0.5)
    if rng.random() < 0.7:
        add(x, wood_hit(rng, 190, 0.4, 0.4) * 0.5, 0.5 + rng.uniform(0.25, 0.4))
    return done(simple_reverb(x, 0.45, 4000, 0.2, v), -4, tail=0.2)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for v in range(1, 5):
        write_ogg(f'{OUT}/sfx_gallina_{v}.ogg', gallina(v))
    write_ogg(f'{OUT}/sfx_gallo.ogg', gallo())
    for v in range(1, 4):
        write_ogg(f'{OUT}/sfx_yunque_{v}.ogg', yunque(v))
    write_ogg(f'{OUT}/sfx_pozo.ogg', pozo())
    for v in range(1, 3):
        write_ogg(f'{OUT}/sfx_perro_{v}.ogg', perro(v))
        write_ogg(f'{OUT}/sfx_postigo_{v}.ogg', postigo(v))
    print('ok')
