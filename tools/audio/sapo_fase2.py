"""Sonidos de la segunda fase del Rey Sapo (2026-12-17).
   en_sapo_agacharse_1..2   se hunde en el barro antes del salto: el cuerpo cruje y traga aire
   en_sapo_aterrizaje_1..2  cae de golpe: golpe grave, salpicón de barro y bilis que burbujea
   en_sapo_lengua_1..2      latigazo de la lengua: chasquido húmedo que sale disparado
   en_sapo_agarre_1..2      la lengua se pega: succión pegajosa y tirón
Uso: python sapo_fase2.py  (salen en out/Enemigos/, junto a los demás del sapo)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, ndecay, thump
from enemigos import curve, env, gurgle, fin, OUT


def agacharse(v):
    rng = np.random.default_rng(17800 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.7
    n = int(d * SR)
    x = buf(d)
    # inspira: aire que sube por la garganta
    air = svf_bandpass(white(d), curve([(0, 180), (1, 520)], n), 3) * np.linspace(0.05, 0.7, n) * 0.6
    add(x, air, 0)
    # barro que cede bajo las patas
    mud = svf_bandpass(white(0.45), curve([(0, 700), (1, 250)], int(0.45 * SR)), 4) * env_ad(int(0.45 * SR), 0.01, 0.45, 5)
    add(x, mud * 0.9, 0.05)
    add(x, thump(rng.uniform(70, 85), 40, 0.35, 8) * 0.9, 0.08)
    add(x, gurgle(0.6, rng, (18, 35), 150, 700, 0.35), 0.1)
    return fin(x, -3, 0.15, 200 + v)


def aterrizaje(v):
    rng = np.random.default_rng(17900 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 1.8
    x = buf(d)
    add(x, thump(rng.uniform(42, 50), 20, 1.2, 4) * 2.4, 0)                                 # el cuerpo contra el suelo
    add(x, lp(white(0.9), 500) * env_ad(int(0.9 * SR), 0.002, 0.9, 6) * 1.6, 0)              # temblor
    splash = bp(white(0.9), 350, 4200) * env_ad(int(0.9 * SR), 0.003, 0.9, 7)
    add(x, splash * 1.3, 0.005)                                                               # salpicón
    for k in range(6):                                                                         # gotas que vuelven
        t = rng.uniform(0.2, 0.8)
        add(x, ndecay(0.03, 40, rng, 900, 3500) * rng.uniform(0.15, 0.4), t)
    add(x, gurgle(1.2, rng, (10, 22), 120, 700, 0.3) * np.exp(-np.linspace(0, 2.5, int(1.2 * SR))), 0.3)
    return fin(x, -1.5, 0.2, 210 + v)


def lengua(v):
    rng = np.random.default_rng(18000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.5
    n = int(d * SR)
    x = buf(d)
    # zumbido del latigazo: ruido que barre de grave a agudo muy rápido
    w = int(0.16 * SR)
    whip = svf_bandpass(white(0.16), curve([(0, 400), (1, 3200)], w), 5) * np.linspace(0.2, 1, w) ** 2
    add(x, whip * 0.9, 0)
    # chasquido húmedo al final del recorrido
    add(x, ndecay(0.02, 9, rng, 1500, 7000) * 1.2, 0.15)
    add(x, bp(white(0.25), 600, 2500) * env_ad(int(0.25 * SR), 0.002, 0.25, 9) * 0.6, 0.15)
    add(x, gurgle(0.3, rng, (30, 50), 300, 1200, 0.25), 0.16)
    return fin(x, -2, 0.1, 220 + v)


def agarre(v):
    rng = np.random.default_rng(18100 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 1.0
    n = int(d * SR)
    x = buf(d)
    # se pega: un golpe blando y la succión
    add(x, thump(rng.uniform(140, 170), 60, 0.2, 12) * 0.8, 0)
    suck = svf_bandpass(white(0.6), curve([(0, 1400), (1, 300)], int(0.6 * SR)), 6) * env(int(0.6 * SR), 0.02, 0.3)
    add(x, suck * 0.7, 0.03)
    # tirón: la lengua se estira y cruje
    m = int(0.7 * SR)
    stretch = svf_bandpass(white(0.7), curve([(0, 250), (1, 520)], m), 8) * env(m, 0.05, 0.3) * 0.5
    add(x, stretch, 0.25)
    add(x, gurgle(0.8, rng, (25, 45), 200, 900, 0.3), 0.1)
    return fin(x, -2.5, 0.12, 230 + v)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    W = lambda name, x: write_ogg(f'{OUT}/{name}.ogg', x, 5)
    for v in range(2):
        W(f'en_sapo_agacharse_{v + 1}', agacharse(v))
        W(f'en_sapo_aterrizaje_{v + 1}', aterrizaje(v))
        W(f'en_sapo_lengua_{v + 1}', lengua(v))
        W(f'en_sapo_agarre_{v + 1}', agarre(v))
    print('ok')
