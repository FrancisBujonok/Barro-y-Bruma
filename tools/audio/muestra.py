"""Muestra de estilo: viento de llanura, pasos en pasto y zumbido de zanfona."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'muestra')


def viento(dur=20.0, xf=3.0, s=11):
    seed(s)
    T = dur + xf
    base = brown(T) * 0.6 + pink(T) * 0.4
    gust = 0.6 * smooth_noise(T, 0.35) + 0.4 * smooth_noise(T, 0.9)   # ráfagas lentas y rachas
    fc = 260 + 700 * gust ** 1.6
    body = svf_bandpass(base, fc, 1.4)
    amp = 0.35 + 0.65 * gust ** 1.3
    body *= amp
    # silbido: banda estrecha que aparece en ráfagas fuertes
    wh = svf_bandpass(white(T), 900 + 900 * smooth_noise(T, 0.3), 14)
    body += lp(wh, 2500, 4) * np.clip(gust - 0.55, 0, 1) * 1.6
    l = body
    r = np.roll(body, int(0.021 * SR)) * 0.9 + svf_bandpass(pink(T), fc * 1.1, 1.4) * amp * 0.35
    l, r = loopify(l, xf), loopify(r, xf)
    m = stereo(l, r)
    return norm_rms(m, -21)


def paso_pasto(var, s):
    seed(s)
    d = 0.32
    n = int(d * SR)
    # crujido: granos cortos de ruido agudo
    crunch = np.zeros(n)
    t0 = int(0.004 * SR)
    for _ in range(RNG.integers(14, 24)):
        p = t0 + int(abs(RNG.normal(0, 0.05)) * SR)
        if p >= n - 400:
            continue
        L = RNG.integers(80, 400)
        g = RNG.standard_normal(L) * np.exp(-np.linspace(0, 6, L)) * RNG.uniform(0.3, 1.0)
        crunch[p:p + L] += g
    crunch = bp(crunch, 1800 + 400 * var, 7000)
    # cuerpo grave del pie
    thump = lp(RNG.standard_normal(n), 180) * env_ad(n, 0.003, d, 18) * 3.0
    # roce de hojas
    swish = bp(RNG.standard_normal(n), 2500, 8000) * env_ad(n, 0.02, d, 9) * 0.25
    x = crunch + thump + swish
    x = fade(x, 0.001, 0.05)
    x = bitcrush(x / (np.max(np.abs(x)) + 1e-9), 12)
    return normalize(x, -3)


def zumbido(dur=16.0, s=5):
    seed(s)
    n = int(dur * SR)
    t = t_axis(dur)
    vib = 1 + 0.003 * np.sin(2 * np.pi * 5.1 * t) + 0.002 * (smooth_noise(dur, 0.5) - 0.5)
    # bordones de zanfona: re2 y la2 (D aeolio), timbre de sierra nasal
    d1 = osc_additive(note(38), dur, saw_harm(40, 1.05), vib=vib)
    d2 = osc_additive(note(45), dur, saw_harm(30, 1.1), vib=vib * 1.0007)
    d3 = osc_additive(note(50), dur, saw_harm(24, 1.2), vib=vib * 0.9995) * 0.5
    drone = d1 + 0.8 * d2 + d3
    # formantes de caja de madera
    drone = peak(drone, 520, 3) * 1.5 + peak(drone, 1450, 4) + peak(drone, 2600, 5) * 0.6 + drone * 0.15
    # trompeta (chien): zumbido que late con el giro de la manivela
    crank = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 2.0 * t)) * (np.sin(2 * np.pi * 2.0 * t) ** 2) ** 0.15
    buzz = osc_additive(note(50), dur, pulse_harm(50, 0.12), vib=vib)
    buzz = bp(buzz, 500, 2800, 3) * crank * 0.3
    # melodía de chantre (gaita) en re aeolio, frase lenta
    mel = [(62, 1.5), (65, 1.0), (64, 0.5), (62, 1.0), (60, 1.0), (62, 2.0),
           (57, 1.0), (60, 1.0), (62, 1.0), (65, 0.5), (64, 0.5), (62, 3.0)]
    fseq = np.zeros(n)
    gate = np.zeros(n)
    pos = int(1.5 * SR)
    for m, b in mel:
        L = int(b * 0.55 * SR)
        e = min(n, pos + L)
        fseq[pos:e] = note(m)
        g = np.ones(e - pos)
        a = min(len(g), int(0.03 * SR))
        g[:a] = np.linspace(0, 1, a)
        g[-a:] = np.linspace(1, 0.6, a)
        gate[pos:e] = g
        pos = e
    fseq[fseq == 0] = note(62)
    gate = lp(gate, 30)
    chanter = osc_additive(fseq, dur, pulse_harm(14, 0.3), vib=1 + 0.004 * np.sin(2 * np.pi * 5.6 * t))
    chanter = lp(peak(chanter, 1200, 3) + chanter * 0.3, 4500, 4)
    chanter *= gate * 0.55
    mix = drone * 0.5 + buzz + chanter
    swell = np.clip(t / 2.5, 0, 1) * np.clip((dur - t) / 2.5, 0, 1)
    mix *= swell
    mix = lp(mix, 6500)
    mix = bitcrush(mix / np.max(np.abs(mix)), 12)
    l = simple_reverb(mix, 0.75, 3500, 0.35, 1)
    r = simple_reverb(mix, 0.75, 3500, 0.35, 2)
    return norm_rms(stereo(l, r), -18)


if __name__ == '__main__':
    write_ogg(f'{OUT}/muestra_viento_llanura.ogg', viento())
    # 4 variantes de pasos, y una tira de caminata para escucharlas en secuencia
    steps = [paso_pasto(i, 100 + i) for i in range(4)]
    for i, s in enumerate(steps):
        write_ogg(f'{OUT}/muestra_paso_pasto_{i + 1}.ogg', s)
    seq = np.zeros(int(6 * SR))
    rng = np.random.default_rng(3)
    p = int(0.2 * SR)
    k = 0
    while p + len(steps[0]) < len(seq):
        s = steps[rng.integers(0, 4)] * rng.uniform(0.75, 1.0)
        seq[p:p + len(s)] += s
        p += int((0.42 + rng.uniform(-0.02, 0.02)) * SR)
        k += 1
    write_ogg(f'{OUT}/muestra_caminata_pasto.ogg', normalize(seq, -3))
    write_ogg(f'{OUT}/muestra_zanfona_zumbido.ogg', zumbido())
    print('ok')
