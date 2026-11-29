"""Efectos del héroe de Barro y Bruma: pasos por superficie, espada, impactos, bloqueo, rodar, daño, muerte."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Efectos')


def buf(d):
    return np.zeros(int(d * SR))


def add(x, ev, t):
    p = int(t * SR)
    e = min(len(x), p + len(ev))
    if e > p:
        x[p:e] += ev[:e - p]
    return x


def ndecay(d, rate, rng, lo=None, hi=None):
    n = int(d * SR)
    y = rng.standard_normal(n) * np.exp(-np.linspace(0, rate, n))
    if lo and hi:
        y = bp(y, lo, hi)
    elif lo:
        y = hp(y, lo)
    elif hi:
        y = lp(y, hi)
    return y


def thump(f0, f1, d, rate=7.0):
    n = int(d * SR)
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-np.linspace(0, rate, n))


def modal(freqs, amps, decays, d, rng, jitter=0.02):
    """Suma de modos que decaen (madera, metal)."""
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, a, k in zip(freqs, amps, decays):
        f *= 1 + rng.uniform(-jitter, jitter)
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / k)
    return y


def grains(d, count, spread, rng, lo, hi, gmin=60, gmax=300):
    x = buf(d)
    for _ in range(count):
        p = int(abs(rng.normal(0, spread)) * SR) + int(0.002 * SR)
        L = int(rng.integers(gmin, gmax))
        if p + L >= len(x):
            continue
        x[p:p + L] += rng.standard_normal(L) * np.exp(-np.linspace(0, 6, L)) * rng.uniform(0.3, 1)
    return bp(x, lo, hi)


def done(x, peak=-3, bits=12, tail=0.02):
    x = fade(x, 0.001, tail)
    x = x / (np.max(np.abs(x)) + 1e-9)
    return normalize(bitcrush(x, bits), peak)


# ---------------------------------------------------------------- pasos
def paso(surface, v):
    rng = np.random.default_rng(1000 + ['pasto', 'tierra', 'barro', 'piedra', 'madera', 'agua'].index(surface) * 100 + v * 17)
    seed(int(rng.integers(1, 1 << 30)))
    if surface == 'pasto':
        d = 0.3
        x = grains(d, int(rng.integers(14, 24)), 0.05, rng, 1800 + 300 * v, 7000) * 1.0
        x += lp(white(d), 180) * env_ad(int(d * SR), 0.003, d, 18) * 2.5
        x += bp(white(d), 2500, 8000) * env_ad(int(d * SR), 0.02, d, 9) * 0.25
    elif surface == 'tierra':
        d = 0.25
        x = thump(rng.uniform(150, 190), 70, d, 14) * 1.2
        x += lp(white(d), 400) * env_ad(int(d * SR), 0.002, d, 20) * 1.5
        x += grains(d, int(rng.integers(6, 12)), 0.03, rng, 900, 4500, 40, 160) * 0.8
    elif surface == 'barro':
        d = 0.42
        n = int(d * SR)
        body = lp(white(d), 600) * env_ad(n, 0.004, d, 10) * 1.6
        fc = np.linspace(rng.uniform(250, 350), rng.uniform(800, 1100), n)
        squelch = svf_bandpass(white(d), fc, 5) * np.exp(-np.linspace(0, 5, n)) * 0.9
        pop = buf(d)
        pf = rng.uniform(300, 500)
        add(pop, thump(pf, pf * 2.2, 0.05, 6) * 0.5, rng.uniform(0.12, 0.2))   # el pie sale del barro
        x = lp(body + squelch + pop, 2500, 4) + thump(110, 55, d, 12) * 0.8
    elif surface == 'piedra':
        d = 0.22
        x = buf(d)
        add(x, ndecay(0.03, 9, rng, 2000, 9000) * 1.2, 0)            # talón
        add(x, ndecay(0.025, 9, rng, 2500, 9000) * 0.7, rng.uniform(0.03, 0.05))   # punta
        x += modal([rng.uniform(600, 800), rng.uniform(1300, 1700), 2900], [0.25, 0.15, 0.08], [0.03, 0.02, 0.012], d, rng)
        x += thump(130, 70, d, 20) * 0.6
        x += grains(d, 4, 0.04, rng, 3000, 9000, 30, 100) * 0.3              # arenilla
    elif surface == 'madera':
        d = 0.3
        x = modal([rng.uniform(150, 190), rng.uniform(380, 460), rng.uniform(850, 1050), 2200],
                  [0.9, 0.55, 0.3, 0.1], [0.07, 0.05, 0.03, 0.015], d, rng)
        add(x, ndecay(0.02, 8, rng, 1500, 7000) * 0.5, 0)
        x += thump(120, 60, d, 15) * 0.6
        if v % 2 == 1:                                                       # crujido de tabla
            n = int(0.12 * SR)
            ph = np.cumsum(rng.uniform(80, 140) * np.ones(n)) / SR
            pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
            cr = peak(pulses, rng.uniform(500, 700), 15) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.15
            add(x, cr, 0.06)
    elif surface == 'agua':
        d = 0.45
        n = int(d * SR)
        x = bp(white(d), 500, 5000) * env_ad(n, 0.01, d, 7) * 0.9
        x += lp(white(d), 400) * env_ad(n, 0.005, d, 12) * 0.8
        for _ in range(int(rng.integers(5, 9))):                            # gotas que vuelven a caer
            f = rng.uniform(700, 1800)
            g = thump(f, f * 1.8, rng.uniform(0.02, 0.05), 6) * rng.uniform(0.1, 0.3)
            add(x, g, rng.uniform(0.05, 0.3))
    return done(x, -3)


# ---------------------------------------------------------------- espada
def swish(d, f0, f1, f2, q, rng, metal=0.0):
    n = int(d * SR)
    k = np.linspace(0, 1, n)
    fc = np.where(k < 0.55, f0 + (f1 - f0) * (k / 0.55), f1 + (f2 - f1) * ((k - 0.55) / 0.45))
    env = np.sin(np.pi * np.clip(k, 0, 1)) ** 2.2
    env = np.roll(env, -int(n * 0.08))
    y = svf_bandpass(white(d), fc, q) * env
    if metal > 0:
        y += modal([rng.uniform(3800, 4400), rng.uniform(6100, 6800)], [1, 0.6], [0.12, 0.08], d, rng) * env * metal
    return y


def espada(heavy, v):
    rng = np.random.default_rng(2000 + v + (50 if heavy else 0))
    seed(int(rng.integers(1, 1 << 30)))
    if heavy:
        x = swish(0.48, 250, rng.uniform(1100, 1400), 400, 2.2, rng, 0.03)
        x += swish(0.48, 120, 500, 160, 1.5, rng) * 0.8                    # el peso del arma
    else:
        x = swish(rng.uniform(0.2, 0.26), 500, rng.uniform(2200, 2900), 900, 2.8, rng, 0.04)
    return done(x, -3 if heavy else -4, tail=0.05)


# ---------------------------------------------------------------- impactos
def golpe(strong, v):
    rng = np.random.default_rng(3000 + v + (40 if strong else 0))
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.5 if strong else 0.32
    n = int(d * SR)
    x = thump(rng.uniform(110, 140), 45, d, 9 if strong else 12) * (1.6 if strong else 1.2)
    x += lp(white(d), 1800) * env_ad(n, 0.001, d, 18) * 1.4                 # el golpe seco
    fc = np.linspace(rng.uniform(1400, 1800), 400, n)
    x += svf_bandpass(white(d), fc, 4) * np.exp(-np.linspace(0, 9, n)) * 0.8   # carne
    add(x, ndecay(0.015, 8, rng, 3000, 10000) * 0.6, 0)                            # filo
    if strong:
        cr = buf(d)
        for _ in range(int(rng.integers(5, 9))):                            # crujido de hueso
            add(cr, ndecay(0.006, 6, rng, 1500, 6000) * rng.uniform(0.3, 0.8), rng.uniform(0.01, 0.08))
        x += cr
    return done(soft_clip(x, 1.4), -2)


# ---------------------------------------------------------------- metal
def metal_ring(f, d, rng, ring=0.4, bright=1.0):
    ratios = [1, 2.76, 5.40, 8.93, 13.3]
    amps = [1, 0.7 * bright, 0.45 * bright, 0.25 * bright, 0.12 * bright]
    decs = [ring, ring * 0.7, ring * 0.45, ring * 0.3, ring * 0.2]
    y = modal([f * r for r in ratios], amps, decs, d, rng, 0.01)
    # pulsación: dos modos casi iguales
    y += modal([f * 1.006], [0.5], [ring], d, rng, 0)
    return y


def bloqueo(v):
    rng = np.random.default_rng(4000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.8
    x = metal_ring(rng.uniform(700, 950), d, rng, 0.35, 0.9) * 0.6
    add(x, ndecay(0.04, 8, rng, 1500, 9000) * 1.2, 0)
    x += thump(160, 80, d, 16) * 0.9                                        # el empujón en los brazos
    return done(soft_clip(x, 1.3), -2, tail=0.1)


def parada(v):
    rng = np.random.default_rng(4100 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 1.3
    x = metal_ring(rng.uniform(1300, 1600), d, rng, 0.7, 1.2) * 0.7
    add(x, ndecay(0.03, 9, rng, 2500, 10000) * 1.0, 0)
    scr = swish(0.25, 3000, 6000, 3500, 6, rng) * 0.5                       # filo contra filo
    add(x, scr, 0.0)
    return done(simple_reverb(x, 0.4, 7000, 0.15, 3), -2, tail=0.2)


def guardia_rota():
    rng = np.random.default_rng(4200)
    seed(4200)
    d = 1.0
    x = metal_ring(650, d, rng, 0.25, 0.8) * 0.6
    add(x, ndecay(0.06, 7, rng, 800, 8000) * 1.3, 0)
    x += thump(120, 40, d, 7) * 1.4
    rat = buf(d)
    for _ in range(10):                                                     # el equipo sacudido
        add(rat, metal_ring(rng.uniform(2500, 4000), 0.08, rng, 0.03, 0.5) * rng.uniform(0.05, 0.15), rng.uniform(0.08, 0.45))
    return done(soft_clip(x + rat, 1.5), -2, tail=0.15)


# ---------------------------------------------------------------- cuerpo
def rattle(d, count, t0, t1, rng, level=0.1):
    """Tintineo de hebillas y anillas."""
    r = buf(d)
    for _ in range(count):
        add(r, metal_ring(rng.uniform(2800, 5000), 0.06, rng, 0.02, 0.4) * rng.uniform(0.3, 1.0) * level, rng.uniform(t0, t1))
    return r


def rodar(v):
    rng = np.random.default_rng(5000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.6
    n = int(d * SR)
    x = swish(0.4, 700, 2200, 900, 1.6, rng) * 0.7                         # capa y ropa
    x = np.concatenate([x, np.zeros(n - len(x))])
    add(x, thump(140, 60, 0.25, 10) * 1.0 + lp(white(0.25), 700) * env_ad(int(0.25 * SR), 0.003, 0.25, 14) * 0.9, rng.uniform(0.12, 0.16))
    add(x, thump(110, 55, 0.2, 12) * 0.6, rng.uniform(0.3, 0.36))           # se levanta
    x += rattle(d, 6, 0.1, 0.4, rng, 0.08)
    return done(x, -3, tail=0.06)


def dano(v):
    rng = np.random.default_rng(6000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.5
    n = int(d * SR)
    x = thump(rng.uniform(90, 120), 40, d, 9) * 1.6
    x += lp(white(d), 1200) * env_ad(n, 0.001, d, 14) * 1.2
    x += bp(white(d), 1500, 5000) * env_ad(n, 0.01, d, 10) * 0.3            # roce de la ropa
    x += rattle(d, 8, 0.0, 0.25, rng, 0.12)
    return done(soft_clip(x, 1.3), -2, tail=0.08)


def muerte():
    rng = np.random.default_rng(7000)
    seed(7000)
    d = 4.0
    n = int(d * SR)
    t = np.arange(n) / SR
    x = buf(d)
    add(x, thump(100, 45, 0.4, 8) * 1.2 + lp(white(0.4), 900) * env_ad(int(0.4 * SR), 0.002, 0.4, 10), 0.0)    # rodillas
    add(x, thump(80, 35, 0.6, 6) * 1.6 + lp(white(0.6), 700) * env_ad(int(0.6 * SR), 0.003, 0.6, 8), 0.38)     # el cuerpo
    x += rattle(d, 12, 0.35, 0.8, rng, 0.12)
    # la Bruma: zumbido grave desafinado que crece y se apaga
    drone = osc_additive(55, d, saw_harm(20, 1.2)) + osc_additive(58.3, d, saw_harm(20, 1.2)) + 0.5 * osc_additive(82.4 * 0.97, d, saw_harm(12, 1.3))
    drone = lp(drone, 500, 2)
    denv = np.clip((t - 0.3) / 0.8, 0, 1) * np.clip((d - t) / 2.5, 0, 1) ** 1.5
    x += drone * denv * 0.25
    air = svf_bandpass(white(d), 300 + 600 * np.clip((t - 0.3) / 2.5, 0, 1), 3) * denv * 0.3
    x += lp(air, 1400, 4)
    return done(simple_reverb(x, 0.8, 3000, 0.3, 9), -2, tail=0.5)


def desenvainar():
    rng = np.random.default_rng(8000)
    seed(8000)
    d = 0.6
    n = int(d * SR)
    k = np.linspace(0, 1, int(0.35 * SR))
    scrape = svf_bandpass(white(0.35), 2000 + 3500 * k, 9) * np.sin(np.pi * k) ** 0.6
    scrape += svf_bandpass(white(0.35), 3500 + 4000 * k, 14) * np.sin(np.pi * k) * 0.5
    x = buf(d)
    add(x, scrape, 0)
    add(x, metal_ring(2400, 0.3, rng, 0.18, 0.7) * 0.25, 0.33)              # el filo sale y canta
    return done(x, -4, tail=0.1)


def envainar():
    rng = np.random.default_rng(8100)
    seed(8100)
    d = 0.5
    k = np.linspace(0, 1, int(0.3 * SR))
    scrape = svf_bandpass(white(0.3), 5000 - 3000 * k, 9) * np.sin(np.pi * k) ** 0.6
    x = buf(d)
    add(x, scrape, 0)
    add(x, thump(260, 120, 0.08, 10) * 0.6, 0.3)                          # clac de la guarnición
    add(x, ndecay(0.02, 8, rng, 1500, 6000) * 0.5, 0.3)
    return done(x, -5, tail=0.08)


def cansado():
    """Sin aguante: dos latidos sordos."""
    d = 0.7
    x = buf(d)
    for t0, a in ((0.0, 1.0), (0.17, 0.7)):
        add(x, thump(65, 40, 0.15, 9) * a, t0)
    return done(lp(x, 300), -6)


def reaparecer():
    rng = np.random.default_rng(9000)
    seed(9000)
    d = 2.5
    t = t_axis(d)
    x = np.zeros(len(t))
    for i, m in enumerate([62, 69, 74]):                                    # re, la, re: quinta abierta
        x += np.sin(2 * np.pi * note(m) * t) * np.exp(-t / 0.9) * np.clip((t - i * 0.12) / 0.02, 0, 1) * 0.3
    x += svf_bandpass(white(d), 3000, 4) * np.exp(-t / 0.6) * 0.05
    return done(simple_reverb(x, 0.9, 6000, 0.4, 4), -6, tail=0.4)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for s in ['pasto', 'tierra', 'barro', 'piedra', 'madera', 'agua']:
        for v in range(4):
            write_ogg(f'{OUT}/paso_{s}_{v + 1}.ogg', paso(s, v), 5)
    for v in range(4):
        write_ogg(f'{OUT}/sfx_espada_ligera_{v + 1}.ogg', espada(False, v), 5)
        write_ogg(f'{OUT}/sfx_golpe_carne_{v + 1}.ogg', golpe(False, v), 5)
    for v in range(2):
        write_ogg(f'{OUT}/sfx_espada_pesada_{v + 1}.ogg', espada(True, v), 5)
        write_ogg(f'{OUT}/sfx_golpe_fuerte_{v + 1}.ogg', golpe(True, v), 5)
        write_ogg(f'{OUT}/sfx_parada_{v + 1}.ogg', parada(v), 5)
    for v in range(3):
        write_ogg(f'{OUT}/sfx_bloqueo_{v + 1}.ogg', bloqueo(v), 5)
        write_ogg(f'{OUT}/sfx_rodar_{v + 1}.ogg', rodar(v), 5)
        write_ogg(f'{OUT}/sfx_dano_{v + 1}.ogg', dano(v), 5)
    write_ogg(f'{OUT}/sfx_guardia_rota.ogg', guardia_rota(), 5)
    write_ogg(f'{OUT}/sfx_muerte.ogg', muerte(), 5)
    write_ogg(f'{OUT}/sfx_desenvainar.ogg', desenvainar(), 5)
    write_ogg(f'{OUT}/sfx_envainar.ogg', envainar(), 5)
    write_ogg(f'{OUT}/sfx_cansado.ogg', cansado(), 5)
    write_ogg(f'{OUT}/sfx_reaparecer.ogg', reaparecer(), 5)
    print('ok')
