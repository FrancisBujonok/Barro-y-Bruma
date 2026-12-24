"""Sonidos del comercio de Barro y Bruma (claude/capitulo-1-logica.md, etapa 3): monedas que cambian de mano, el
trueque de hierbas (un atado de tallos secos que se apoya y un frasco que se toca) y la pluma que tacha un renglon
de la pagina de precios.
Uso: python comercio.py  ->  out/Interfaz/ui_monedas_1..3.ogg, ui_trueque_1..2.ogg, ui_pluma_1..2.ogg
Despues: copiar a Assets/Audio/Interfaz y, en Unity, BrumaPx > Audio > Crear o actualizar mixer y biblioteca."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'Interfaz')


def R(s):
    rng = np.random.default_rng(s)
    seed(int(rng.integers(1, 1 << 30)))
    return rng


def place(buf, x, at):
    i = int(at * SR)
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n]


def ping(rng, f0, d, level=1.0):
    """Una moneda de plata gastada que toca otra: parciales inarmonicos de disco, ataque seco, cola corta."""
    t = t_axis(d)
    ratios = [1.0, 2.31, 3.86, 5.12, 6.97]
    x = np.zeros_like(t)
    for k, r in enumerate(ratios):
        f = f0 * r * rng.uniform(0.985, 1.015)
        dec = rng.uniform(9, 14) * (1 + 0.6 * k)
        x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-dec * t) * (0.9 ** k)
    click = bp(white(d), 3000, 9000) * np.exp(-t * 220) * 0.6
    return (x * 0.6 + click) * level


def coins(rng):
    """Tres o cuatro monedas que caen en la palma y la mano se cierra (cuero)."""
    d = 0.75
    buf = np.zeros(int(d * SR))
    at = 0.0
    for i in range(rng.integers(3, 5)):
        at += rng.uniform(0.045, 0.11)
        place(buf, ping(rng, rng.uniform(2600, 3600), 0.28, rng.uniform(0.5, 1.0)), at)
        if rng.random() < 0.6:          # rebota contra la de abajo
            place(buf, ping(rng, rng.uniform(3200, 4200), 0.12, 0.35), at + rng.uniform(0.018, 0.03))
    # la mano que se cierra sobre ellas: un roce grave de cuero
    t = t_axis(0.16)
    rub = lp(bp(pink(0.16), 180, 1600), 1800) * np.sin(np.pi * t / 0.16) ** 2 * 0.5
    place(buf, rub, at + 0.09)
    y = simple_reverb(hp(buf, 300), room=0.25, damp=6000, wet=0.12)
    return fade(norm_rms(y, -21, -2), 0.002, 0.08)


def herbs(rng):
    """El trueque: un atado de hierbas secas que se apoya en la mesa y un tarro de barro que se arrastra."""
    d = 0.9
    buf = np.zeros(int(d * SR))
    # crujido de tallos secos: granos de ruido filtrado, muy juntos
    for i in range(70):
        at = rng.uniform(0.0, 0.32) ** 1.4 * 1.2
        w = bp(white(rng.uniform(0.003, 0.012)), rng.uniform(1800, 4200), rng.uniform(5000, 9000))
        n = len(w)
        g = w * np.exp(-np.arange(n) / (n * 0.3))
        place(buf, g * rng.uniform(0.2, 0.7), at)
    # golpe suave del atado contra la madera
    t = t_axis(0.12)
    place(buf, lp(white(0.12), 600) * np.exp(-t * 45) * 0.8 + np.sin(2 * np.pi * 140 * t) * np.exp(-t * 30) * 0.5, 0.05)
    # el tarro: arrastre corto y un toque hueco de barro
    t = t_axis(0.22)
    place(buf, bp(brown(0.22), 200, 900) * np.sin(np.pi * t / 0.22) * 0.35, 0.42)
    t = t_axis(0.25)
    clay = (np.sin(2 * np.pi * 420 * t) + 0.5 * np.sin(2 * np.pi * 1130 * t)) * np.exp(-t * 26)
    place(buf, clay * 0.45 + bp(white(0.25), 900, 3000) * np.exp(-t * 90) * 0.3, 0.62)
    y = simple_reverb(hp(buf, 120), room=0.3, damp=5000, wet=0.14)
    return fade(norm_rms(y, -22, -2), 0.002, 0.1)


def quill(rng):
    """La pluma que tacha: dos trazos rapidos y raspados sobre papel grueso."""
    d = 0.42
    buf = np.zeros(int(d * SR))
    at = 0.0
    for k in range(2):
        L = rng.uniform(0.11, 0.16)
        t = t_axis(L)
        env = np.sin(np.pi * t / L) ** 0.7
        # la punta que salta sobre la fibra: ruido modulado a 60-90 Hz
        grain = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * rng.uniform(60, 90) * t))
        s = bp(white(L), 2200, 7500) * env * grain
        s = peak(s, rng.uniform(3800, 5200), 2.0) * 0.8 + s * 0.4
        place(buf, s, at)
        at += L + rng.uniform(0.03, 0.06)
    return fade(norm_rms(hp(buf, 900), -26, -4), 0.002, 0.04)


if __name__ == '__main__':
    for i in range(3):
        write_ogg(os.path.join(OUT, 'ui_monedas_%d.ogg' % (i + 1)), coins(R(700 + i)))
    for i in range(2):
        write_ogg(os.path.join(OUT, 'ui_trueque_%d.ogg' % (i + 1)), herbs(R(720 + i)))
    for i in range(2):
        write_ogg(os.path.join(OUT, 'ui_pluma_%d.ogg' % (i + 1)), quill(R(740 + i)))
    print('listo:', sorted(os.listdir(OUT)))
