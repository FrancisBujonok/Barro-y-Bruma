"""Sonidos de las cosas perdibles del capítulo 1 (claude/perdibles-cap1.md, 2026-12-28). El juego no tiene voces: la
tos es un ruido de garganta sin palabras, como los quejidos de los infectados.
   sfx_golpes_1..3    alguien golpea la puerta tapiada desde adentro: tres o cuatro golpes con el puño, apagados
   sfx_tos_1..3       el campesino que tose y se tapa la boca
   sfx_balde_1..3     un balde que golpea contra la piedra en el fondo del pozo seco, con el eco del tubo
   sfx_soga           se tira de la soga del pozo: la roldana, el balde que sube rozando y se apoya en el brocal
Uso: python perdibles.py  (salen en out/Mundo/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, thump, modal, metal_ring, done
from mundo import creak, wood_hit, R
from voz2 import creature

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Mundo')


def golpes(v):
    """Fists on the inside of a boarded door: low, woody, the boards buzz a little. The last one gives up."""
    rng = R(31000 + v)
    x = buf(2.6)
    t = 0.03
    n = 3 + v % 2
    for k in range(n):
        g = 1.0 - 0.18 * k
        add(x, wood_hit(rng, rng.uniform(88, 104), 1.3, 0.45) * g, t)
        add(x, wood_hit(rng, rng.uniform(210, 260), 0.4, 0.2) * 0.18 * g, t + 0.012)       # the boards nailed across
        t += rng.uniform(0.3, 0.38) + (0.12 if k == n - 2 else 0.0)
    x = lp(x, 1500)                                     # heard through the leaf
    x = simple_reverb(x, 0.3, 1800, 0.08, v)
    return done(x, -3, tail=0.3)


def tos(v):
    """Two or three coughs of a man who tries not to: a burst of breath, a short rough throat, muffled by the sleeve."""
    rng = R(31100 + v)
    x = buf(2.0)
    t = 0.03
    n = 2 + (v % 2)
    for k in range(n):
        d = rng.uniform(0.15, 0.21)
        f0 = rng.uniform(130, 155) * (1.0 - 0.05 * k)
        L = int(0.07 * SR)
        burst = bp(rng.standard_normal(L), 500, 3800) * np.exp(-np.linspace(0, 6, L)) * 0.55
        body = creature(d, [(0, f0 * 1.25), (0.3, f0), (1, f0 * 0.72)], ['a', 'o'], rng, jitter=0.09, shimmer=0.4,
                        fry=0.35, breath=0.9, tight=0.35, nasal=0.15, grit=3.0, saliva=0.12, room=0.0,
                        attack=0.004, release=d * 0.6, chest=0.7)
        add(x, burst, t)
        add(x, body * (1.0 - 0.14 * k), t + 0.012)
        t += d + rng.uniform(0.1, 0.17) + (0.16 if k == 0 else 0.0)
    x = lp(x, 3000)
    return done(simple_reverb(x, 0.25, 3000, 0.08, v), -4, tail=0.15)


def tube_echo(x, delay, fb, tone, times=7):
    """The echo of a stone well: quick repeats, each one duller."""
    n = int(delay * SR)
    y = np.concatenate([x, np.zeros(n * times)])
    e = x.copy()
    for k in range(1, times + 1):
        e = lp(e, tone * (0.82 ** k)) * fb
        y[n * k:n * k + len(e)] += e
    return y


def balde(v):
    """A wooden bucket with iron hoops knocked against the stone at the bottom of a dry well: two or three knocks."""
    rng = R(31200 + v)
    x = buf(1.6)
    t = 0.02
    for k in range(2 + v % 2):
        add(x, wood_hit(rng, rng.uniform(230, 270), 0.8, 0.3) * (0.9 - 0.15 * k), t)
        add(x, metal_ring(rng.uniform(900, 1150), 0.35, rng, ring=0.16, bright=0.35) * 0.22, t + 0.004)
        t += rng.uniform(0.4, 0.55)
    x = tube_echo(lp(x, 1900), 0.11, 0.42, 1500)       # the knocks stay apart; the tail is the well
    x = simple_reverb(x, 0.8, 1000, 0.14, v)
    return done(x, -4, tail=0.6)


def soga():
    """Pulling the rope: the pulley squeaks in three heaves, the bucket scrapes up the wall and is set on the rim."""
    rng = R(31300)
    x = buf(4.2)
    for k in range(3):
        t = 0.05 + k * 0.95
        c = creak(rng, 0.62, 42, 75, res=(480, 1050, 2300))
        add(x, soft_clip(c / (np.max(np.abs(c)) + 1e-9) * 3.5, 1.0) * 0.55, t)     # compressed: the squeak is heard whole
        n = int(0.55 * SR)
        rope = bp(rng.standard_normal(n), 700, 3200) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.7 * 0.12
        add(x, rope, t + 0.03)
        scrape = lp(rng.standard_normal(n), 420) * np.sin(np.pi * np.linspace(0, 1, n)) * (0.25 - 0.05 * k)
        add(x, simple_reverb(scrape, 0.6, 900, 0.4, k), t + 0.1)
    add(x, wood_hit(rng, 210, 1.0, 0.4) * 0.45, 3.0)
    add(x, metal_ring(1300, 0.4, rng, ring=0.2, bright=0.5) * 0.25, 3.0)
    return done(simple_reverb(x, 0.35, 3500, 0.12, 4), -4, tail=0.3)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for v in range(1, 4):
        write_ogg(f'{OUT}/sfx_golpes_{v}.ogg', golpes(v))
        write_ogg(f'{OUT}/sfx_tos_{v}.ogg', tos(v))
        write_ogg(f'{OUT}/sfx_balde_{v}.ogg', balde(v))
    write_ogg(f'{OUT}/sfx_soga.ogg', soga())
    print('ok')
