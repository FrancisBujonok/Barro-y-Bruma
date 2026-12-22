"""Sonido nuevo del ballestero con recarga (2026-12-22).
   en_ballesta_apuntar_1..2   levanta la ballesta al hombro: madera que roza y el clic metálico de la nuez
                              (aviso corto de que va a disparar; el trinquete en_ballesta_tensar pasa a la recarga)
Uso: python ballesta_recarga.py  (salen en out/Enemigos/, junto a los demás)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, ndecay, modal
from enemigos import curve, fin, OUT


def apuntar(v):
    rng = np.random.default_rng(15600 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.45
    x = buf(d)
    # roce de la culata contra el cuero del hombro
    n = int(0.22 * SR)
    rub = svf_bandpass(white(0.22), curve([(0, 900), (1, 500)], n), 3) * env_ad(n, 0.04, 0.22, 3)
    add(x, rub * 0.45, 0)
    # golpecito de madera al apoyarla
    add(x, modal([rng.uniform(420, 480), rng.uniform(900, 1000)], [0.6, 0.3], [0.05, 0.03], 0.1, rng) * 0.7, 0.16)
    # clic metálico de la nuez: el aviso
    add(x, ndecay(0.006, 9, rng, 2500, 8000) * 0.8, 0.24)
    add(x, modal([rng.uniform(2300, 2600)], [0.25], [0.015], 0.04, rng), 0.24)
    return fin(x, -4, 0.08, 240 + v)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for v in range(2):
        write_ogg(f'{OUT}/en_ballesta_apuntar_{v + 1}.ogg', apuntar(v), 5)
    print('ok')
