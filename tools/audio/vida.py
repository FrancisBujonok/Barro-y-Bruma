"""Sonidos del mundo vivo de Barro y Bruma (claude/ambiente-vivo.md): el graznido del cuervo, su aleteo al
levantar vuelo, el chapoteo de un pie en un charco y la salpicadura húmeda de un golpe que sangra.
Uso: python vida.py  ->  out/Mundo/sfx_cuervo_*.ogg, sfx_aleteo_*.ogg y out/Efectos/sfx_chapoteo_*.ogg, sfx_salpicadura_*.ogg
Después: copiar a Assets/Audio/Efectos/Mundo y Assets/Audio/Efectos, y en Unity BrumaPx > Audio > Crear o actualizar
mixer y biblioteca."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, ndecay, thump, grains, done

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_M = os.path.join(HERE, 'out', 'Mundo')
OUT_E = os.path.join(HERE, 'out', 'Efectos')


def R(s):
    rng = np.random.default_rng(s)
    seed(int(rng.integers(1, 1 << 30)))
    return rng


# ------------------------------------------------------------------------------- cuervo
def kraa(rng, d, f0):
    """Un graznido: voz nasal y áspera (armónicos con aspereza a ~70 Hz), formantes de pico abierto."""
    n = int(d * SR)
    t = np.arange(n) / SR
    u = t / d
    # la altura sube un poco al abrir el pico y cae al final
    f = f0 * (1.0 + 0.10 * np.sin(np.pi * np.clip(u * 1.4, 0, 1)) - 0.16 * np.clip(u - 0.6, 0, 1) / 0.4)
    f *= 1.0 + 0.02 * np.sin(2 * np.pi * rng.uniform(5, 8) * t)
    # la aspereza: la fuente se abre y cierra a un ritmo irregular (subarmónicos)
    rate = rng.uniform(62, 80)
    jit = np.cumsum(rng.standard_normal(n)) / SR * 40
    rasp = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * rate * t + jit)) * 0.8
    src = osc_additive(f, d, saw_harm(28, 0.85)) * rasp
    src += bp(white(d), 900, 4200) * 0.35 * rasp
    v = peak(src, rng.uniform(1150, 1400), 2.5) * 1.2 + peak(src, rng.uniform(2300, 2800), 3.0) * 0.8 + peak(src, 650, 2.0) * 0.4
    v = lp(hp(v, 380), 5200, 4)                                              # el cuervo no tiene brillo arriba de 5 kHz
    e = np.clip(u / 0.06, 0, 1) * np.clip((1 - u) / 0.25, 0, 1) ** 1.3
    return v * e


def cuervo(v):
    """Uno, dos o tres graznidos ('kraa... kraa'), cada variante distinta."""
    rng = R(7100 + v * 31)
    count = [2, 1, 3, 2][v % 4]
    gap = rng.uniform(0.3, 0.42)
    d = 0.12 + count * (0.34 + gap) + 0.3
    x = buf(d)
    t = 0.02
    f0 = rng.uniform(520, 640)
    for k in range(count):
        dk = rng.uniform(0.26, 0.38) * (0.85 if k == count - 1 and count > 1 else 1.0)
        add(x, kraa(rng, dk, f0 * (1.0 - 0.04 * k)) * (1.0 - 0.12 * k), t)
        t += dk + gap * rng.uniform(0.85, 1.15)
    x = simple_reverb(x[:int((t + 0.25) * SR)], room=0.5, damp=5000, wet=0.18, seed_=v + 3)
    return done(x, -3)


def aleteo(v):
    """Levanta vuelo: cuatro a seis golpes de ala, cada vez más seguidos, con el silbido del plumaje."""
    rng = R(7300 + v * 17)
    flaps = int(rng.integers(4, 7))
    x = buf(1.1)
    t = 0.0
    gap = rng.uniform(0.15, 0.19)
    for k in range(flaps):
        dk = 0.11
        n = int(dk * SR)
        lo = rng.uniform(250, 400)
        whoosh = bp(white(dk), lo, rng.uniform(1800, 2800)) * env_ad(n, 0.035, dk, 5) * (1.0 - 0.1 * k)
        add(x, whoosh, t)
        add(x, thump(rng.uniform(90, 130), 60, 0.06, 9) * 0.5 * (1.0 - 0.12 * k), t + 0.03)
        add(x, grains(0.08, 5, 0.02, rng, 2500, 8000, 30, 90) * 0.25, t + 0.02)       # plumas que rozan
        t += gap * (0.92 ** k)
    return done(x[:int((t + 0.15) * SR)], -4)


# ------------------------------------------------------------------------------- agua y sangre
def chapoteo(v):
    """Un pie que pisa un charco: el golpe del agua, la lámina que salta y gotas que vuelven a caer."""
    rng = R(7500 + v * 23)
    d = 0.5
    n = int(d * SR)
    x = bp(white(d), 700, 6500) * env_ad(n, 0.004, d, 16) * 1.0               # la lámina de agua
    x += lp(white(d), 500) * env_ad(n, 0.003, d, 22) * 1.2                    # el golpe sordo del pie
    pf = rng.uniform(230, 320)
    add(x, thump(pf, pf * 2.4, 0.07, 7) * 0.45, 0.01)                         # el 'plop'
    fc = np.linspace(rng.uniform(900, 1300), rng.uniform(2600, 3400), int(0.12 * SR))
    add(x, svf_bandpass(white(0.12), fc, 6) * np.exp(-np.linspace(0, 6, len(fc))) * 0.5, 0.02)
    for _ in range(int(rng.integers(6, 11))):                                  # gotas
        f = rng.uniform(900, 2400)
        g = thump(f, f * rng.uniform(1.6, 2.2), rng.uniform(0.015, 0.04), 7) * rng.uniform(0.12, 0.3)
        add(x, g, rng.uniform(0.06, 0.38))
    return done(x, -3)


def salpicadura(v):
    """La salpicadura húmeda de un golpe que hace sangrar: un chasquido mojado y unas gotas que caen al suelo."""
    rng = R(7700 + v * 29)
    d = 0.32
    n = int(d * SR)
    x = lp(white(d), 3200) * env_ad(n, 0.002, d, 28) * 1.1
    fc = np.linspace(rng.uniform(380, 500), rng.uniform(1100, 1500), n)
    x += svf_bandpass(white(d), fc, 5) * np.exp(-np.linspace(0, 9, n)) * 0.8
    x += thump(rng.uniform(140, 180), 80, d, 18) * 0.5
    for _ in range(int(rng.integers(4, 8))):                                   # gotas en la tierra
        t0 = rng.uniform(0.08, 0.26)
        add(x, ndecay(0.012, 8, rng, 1500, 5000) * rng.uniform(0.15, 0.35), t0)
    return done(lp(x, 6000), -4)


if __name__ == '__main__':
    os.makedirs(OUT_M, exist_ok=True)
    os.makedirs(OUT_E, exist_ok=True)
    for v in range(4):
        write_ogg(f'{OUT_M}/sfx_cuervo_{v + 1}.ogg', cuervo(v), 5)
        write_ogg(f'{OUT_E}/sfx_chapoteo_{v + 1}.ogg', chapoteo(v), 5)
    for v in range(2):
        write_ogg(f'{OUT_M}/sfx_aleteo_{v + 1}.ogg', aleteo(v), 5)
    for v in range(3):
        write_ogg(f'{OUT_E}/sfx_salpicadura_{v + 1}.ogg', salpicadura(v), 5)
    print('ok')
