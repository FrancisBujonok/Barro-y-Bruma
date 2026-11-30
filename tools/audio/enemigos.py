"""Sonidos de enemigos de Barro y Bruma: voces de criaturas (fuente glotal + formantes), armas y el Rey Sapo."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, ndecay, thump, modal, metal_ring, rattle, swish, done, paso

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Enemigos')

# vocales aproximadas (F1, F2, F3) para mover la boca
V = {'u': (320, 800, 2300), 'o': (450, 850, 2500), 'a': (720, 1150, 2500), 'e': (500, 1700, 2500), 'ah_low': (550, 950, 2300)}


def curve(points, n):
    """points: [(t 0..1, valor)] -> curva por muestra."""
    ts = np.array([p[0] for p in points])
    vs = np.array([p[1] for p in points], float)
    return np.interp(np.linspace(0, 1, n), ts, vs)


def voice(d, f0pts, vowels, rng, rough=0.4, breath=0.2, jitter=0.03, harm=40, q=6.0, sub=0.0):
    """Voz sin palabras: f0 que se mueve, ronquera (subarmónico), aire, y formantes que van de una vocal a otra."""
    n = int(d * SR)
    f0 = curve(f0pts, n)
    j = smooth_noise(d, 18, rng) - 0.5
    f0 = f0 * (1 + jitter * 2 * j)
    ph = np.cumsum(f0) / SR
    src = np.zeros(n)
    for k in range(1, harm + 1):
        if np.max(f0) * k > 7000:
            break
        src += np.sin(2 * np.pi * k * ph + rng.uniform(0, 6)) / k ** 0.9
    if rough > 0:  # período doble y temblor: voz rota
        src *= 1 + rough * np.sin(np.pi * ph) * (0.5 + 0.5 * smooth_noise(d, 6, rng))
    if sub > 0:
        src += sub * np.sin(np.pi * ph) * 1.5
    src += rng.standard_normal(n) * breath
    out = np.zeros(n)
    vk = np.linspace(0, len(vowels) - 1, n)
    for fi, gain in zip(range(3), (1.0, 0.6, 0.25)):
        fv = np.array([V[v][fi] if isinstance(v, str) else v[fi] for v in vowels], float)
        fc = np.interp(vk, np.arange(len(vowels)), fv)
        out += svf_bandpass(src, fc, q) * gain
    return lp(out, 4500, 4)


def env(n, a, r, curve_=1.0):
    e = np.ones(n)
    A, R = int(a * SR), int(r * SR)
    if A:
        e[:A] = np.linspace(0, 1, A)
    if R:
        e[-R:] *= np.linspace(1, 0, R) ** curve_
    return e


def gurgle(d, rng, rate=(8, 20), lo=200, hi=1200, level=0.5):
    """Burbujeo húmedo en la garganta."""
    x = buf(d)
    t = 0.0
    while t < d:
        f = rng.uniform(lo, hi)
        g = rng.uniform(0.02, 0.06)
        n = int(g * SR)
        ev = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * rng.uniform(1.3, 2.2), n)) / SR) * np.exp(-np.linspace(0, 5, n))
        add(x, ev * rng.uniform(0.3, 1) * level, t)
        t += 1 / rng.uniform(*rate)
    return x


def body_fall(rng, heavy=1.0, gear=True):
    d = 1.2
    x = buf(d)
    add(x, thump(100 / heavy, 40, 0.4, 8) * 1.2 + lp(white(0.4), 900) * env_ad(int(0.4 * SR), 0.002, 0.4, 10), 0.0)
    add(x, thump(80 / heavy, 32, 0.6, 6) * 1.5 + lp(white(0.6), 700) * env_ad(int(0.6 * SR), 0.003, 0.6, 8), rng.uniform(0.25, 0.4))
    if gear:
        x += rattle(d, 10, 0.25, 0.7, rng, 0.12)
    return x


def fin(x, peak=-2, rev=0.0, sd=1, tail=0.08):
    if rev > 0:
        x = simple_reverb(np.concatenate([x, np.zeros(int(0.6 * SR))]), 0.5, 4000, rev, sd)
    return done(x, peak, tail=tail)


# =============================================================================== Infectado
def infectado(kind, v):
    rng = np.random.default_rng(10000 + v + 97 * ['voz', 'alerta', 'ataque', 'dano', 'muerte'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    f = rng.uniform(85, 125)
    if kind == 'voz':          # quejido lento, respirado
        d = rng.uniform(1.2, 1.8)
        x = voice(d, [(0, f), (0.5, f * 1.1), (1, f * 0.85)], ['u', 'o', 'u'], rng, rough=0.6, breath=0.35, q=5)
        x *= env(len(x), 0.25, 0.6)
        x += gurgle(d, rng, (4, 9), level=0.15)
    elif kind == 'alerta':     # se le corta el aire y ruge
        d = 0.9
        x = voice(d, [(0, f * 1.4), (0.3, f * 1.9), (1, f * 1.2)], ['o', 'a', 'ah_low'], rng, rough=0.8, breath=0.45, q=4)
        x = soft_clip(x / (np.max(np.abs(x)) + 1e-9) * 2.0, 1.5) * env(len(x), 0.04, 0.4)
    elif kind == 'ataque':     # esfuerzo corto al lanzarse
        d = 0.45
        x = voice(d, [(0, f * 1.5), (1, f * 1.1)], ['a', 'ah_low'], rng, rough=0.7, breath=0.5, q=4)
        x *= env(len(x), 0.02, 0.25)
    elif kind == 'dano':
        d = 0.4
        x = voice(d, [(0, f * 2.0), (1, f * 1.2)], ['e', 'a', 'u'], rng, rough=0.6, breath=0.4, q=4)
        x *= env(len(x), 0.005, 0.3)
    else:                      # muerte: estertor que baja y se apaga en burbujas
        d = 1.8
        x = voice(d, [(0, f * 1.4), (0.4, f), (1, f * 0.55)], ['a', 'o', 'u'], rng, rough=0.9, breath=0.4, q=4)
        x *= env(len(x), 0.02, 1.2, 2)
        x += gurgle(d, rng, (6, 14), level=0.2) * np.linspace(0.3, 1, int(d * SR))
        x = np.concatenate([x, np.zeros(int(0.5 * SR))])
        add(x, body_fall(rng, 1.0, False) * 0.8, 0.9)
    return fin(x, -2, 0.12, v)


def garra(v):
    """Zarpazo de criatura: aire y algo de carne."""
    rng = np.random.default_rng(11000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    x = swish(0.26, 400, rng.uniform(1600, 2000), 600, 2.0, rng)
    return fin(x, -4, tail=0.04)


# =============================================================================== Hinchado
def hinchado(kind, v):
    rng = np.random.default_rng(12000 + v + 97 * ['voz', 'alerta', 'ataque', 'dano', 'muerte'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    f = rng.uniform(55, 75)
    if kind == 'voz':          # eructo y gorgoteo
        d = rng.uniform(1.3, 2.0)
        x = voice(d, [(0, f), (0.6, f * 1.15), (1, f * 0.9)], ['o', 'u', 'o'], rng, rough=0.7, breath=0.25, q=5, sub=0.4)
        x *= env(len(x), 0.2, 0.6)
        x += gurgle(d, rng, (10, 22), 150, 700, 0.4)
    elif kind == 'alerta':
        d = 1.1
        x = voice(d, [(0, f * 1.3), (0.4, f * 1.7), (1, f)], ['o', 'a', 'o'], rng, rough=0.9, breath=0.3, q=4, sub=0.5)
        x = soft_clip(x / (np.max(np.abs(x)) + 1e-9) * 1.8, 1.4) * env(len(x), 0.05, 0.5)
        x += gurgle(1.1, rng, (12, 25), 150, 700, 0.3)
    elif kind == 'ataque':     # toma aire, se infla
        d = 0.8
        n = int(d * SR)
        x = svf_bandpass(white(d), curve([(0, 300), (1, 900)], n), 3) * np.linspace(0.1, 1, n) * 0.5
        x += gurgle(d, rng, (15, 30), 200, 900, 0.35) * np.linspace(0.3, 1, n)
    elif kind == 'dano':
        d = 0.55
        x = voice(d, [(0, f * 1.8), (1, f * 1.1)], ['a', 'o'], rng, rough=0.8, breath=0.3, q=4, sub=0.3)
        x *= env(len(x), 0.005, 0.35)
        x += gurgle(d, rng, (15, 30), 200, 900, 0.3)
    else:                      # revienta: chapoteo, gas que sale
        d = 2.5
        x = buf(d)
        add(x, thump(90, 30, 0.6, 5) * 1.8, 0)
        burst = lp(white(0.5), 2500) * env_ad(int(0.5 * SR), 0.002, 0.5, 6) * 1.5
        add(x, burst, 0)
        n = int(1.8 * SR)
        hiss = svf_bandpass(white(1.8), curve([(0, 2500), (1, 900)], n), 2) * np.exp(-np.linspace(0, 3, n)) * 0.5
        add(x, hiss, 0.05)
        add(x, gurgle(1.6, rng, (20, 40), 200, 1200, 0.5) * np.exp(-np.linspace(0, 3, int(1.6 * SR))), 0.1)
        for _ in range(12):  # salpicaduras que caen
            add(x, ndecay(0.05, 7, rng, 600, 4000) * rng.uniform(0.2, 0.6), rng.uniform(0.2, 1.0))
    return fin(x, -2, 0.12, v + 20)


def golpazo(v):
    """Golpe pesado del Hinchado: aire grave y el brazo que cae."""
    rng = np.random.default_rng(12500 + v)
    seed(int(rng.integers(1, 1 << 30)))
    x = swish(0.45, 150, 700, 200, 1.6, rng)
    x = np.concatenate([x, np.zeros(int(0.3 * SR))])
    return fin(x, -4, tail=0.05)


# =============================================================================== Tomado
def tomado(kind, v):
    rng = np.random.default_rng(13000 + v + 97 * ['voz', 'alerta', 'ataque', 'dano', 'muerte'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    f = rng.uniform(65, 85)

    def twin(d, pts, vows, rough, breath):
        a = voice(d, pts, vows, rng, rough=rough, breath=breath, q=5, sub=0.6)
        b = voice(d, [(t, p * 1.49) for t, p in pts], vows, rng, rough=rough, breath=breath * 0.5, q=6)   # quinta desafinada: no es una sola garganta
        t = t_axis(d)
        ring = np.sin(2 * np.pi * 31 * t)                                                               # modulación en anillo: algo ajeno
        return a + 0.5 * b + 0.3 * a * ring

    if kind == 'voz':          # respiración larga con zumbido de Bruma
        d = rng.uniform(1.6, 2.4)
        x = twin(d, [(0, f), (1, f * 0.9)], ['u', 'o', 'u'], 0.5, 0.5) * env(int(d * SR), 0.5, 0.8)
        x += svf_bandpass(white(d), 600 + 400 * smooth_noise(d, 1, rng), 3) * 0.1
    elif kind == 'alerta':
        d = 1.4
        x = twin(d, [(0, f * 1.2), (0.3, f * 1.8), (1, f * 0.9)], ['o', 'a', 'ah_low'], 0.9, 0.5)
        x = soft_clip(x / (np.max(np.abs(x)) + 1e-9) * 2.2, 1.6) * env(int(d * SR), 0.06, 0.6)
    elif kind == 'ataque':
        d = 0.6
        x = twin(d, [(0, f * 1.6), (1, f * 1.2)], ['a', 'ah_low'], 0.8, 0.6) * env(int(d * SR), 0.03, 0.3)
    elif kind == 'dano':
        d = 0.5
        x = twin(d, [(0, f * 2.0), (1, f * 1.3)], ['e', 'a'], 0.7, 0.5) * env(int(d * SR), 0.005, 0.3)
    else:                      # la Bruma lo suelta: el zumbido sube y se deshace
        d = 3.0
        n = int(d * SR)
        x = twin(d, [(0, f * 1.3), (0.5, f * 0.9), (1, f * 0.5)], ['a', 'o', 'u'], 0.9, 0.5) * env(n, 0.03, 2.0, 2)
        x += svf_bandpass(white(d), curve([(0, 400), (1, 2500)], n), 3) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.25
        add(x, body_fall(rng, 1.1, False) * 0.7, 0.8)
    return fin(x, -2, 0.2, v + 40)


# =============================================================================== Sabueso
def sabueso(kind, v):
    rng = np.random.default_rng(14000 + v + 97 * ['voz', 'alerta', 'ataque', 'dano', 'muerte'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    if kind == 'voz':          # gruñido sordo
        d = rng.uniform(1.0, 1.6)
        n = int(d * SR)
        f = rng.uniform(75, 95)
        x = voice(d, [(0, f), (1, f * 1.05)], ['u', 'o', 'u'], rng, rough=0.3, breath=0.3, q=6)
        x *= 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * rng.uniform(22, 30) * np.arange(n) / SR))   # el temblor del gruñido
        x = lp(x, 1800) * env(n, 0.15, 0.4)
    elif kind == 'alerta':     # ladrido ronco, dos veces
        x = buf(0.8)
        for t0 in (0.0, rng.uniform(0.28, 0.35)):
            f = rng.uniform(380, 460)
            b = voice(0.16, [(0, f * 1.3), (1, f * 0.8)], ['a', 'o'], rng, rough=0.6, breath=0.6, q=4)
            add(x, soft_clip(b / (np.max(np.abs(b)) + 1e-9) * 2.5, 2) * env(len(b), 0.005, 0.1), t0)
    elif kind == 'ataque':     # gruñido que sube
        d = 0.35
        n = int(d * SR)
        f = rng.uniform(110, 140)
        x = voice(d, [(0, f), (1, f * 1.6)], ['o', 'a'], rng, rough=0.5, breath=0.5, q=4)
        x *= (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 28 * np.arange(n) / SR))) * env(n, 0.02, 0.1)
    elif kind == 'dano':       # gañido
        d = 0.3
        f = rng.uniform(600, 750)
        x = voice(d, [(0, f * 1.3), (1, f * 0.7)], ['e', 'a'], rng, rough=0.2, breath=0.3, q=5) * env(int(d * SR), 0.005, 0.2)
    else:                      # gemido que se apaga
        d = 1.4
        f = rng.uniform(420, 520)
        x = voice(d, [(0, f), (0.5, f * 0.8), (1, f * 0.5)], ['e', 'o', 'u'], rng, rough=0.4, breath=0.4, q=5) * env(int(d * SR), 0.01, 1.0, 2)
        x = np.concatenate([x, np.zeros(int(0.3 * SR))])
        add(x, thump(130, 60, 0.3, 9) * 0.8, 0.1)
    return fin(x, -3, 0.08, v + 60)


def mordida(v, big=False):
    """Dientes que se cierran."""
    rng = np.random.default_rng(14500 + v + (100 if big else 0))
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.5 if big else 0.25
    x = buf(d)
    add(x, ndecay(0.012, 7, rng, 2500, 9000) * 1.0, 0.0)                     # click de dientes
    add(x, ndecay(0.01, 7, rng, 2000, 8000) * 0.7, 0.012)
    add(x, thump(220 if not big else 120, 70 if not big else 35, d, 10 if not big else 7) * (0.9 if not big else 1.6), 0.0)   # quijada
    if big:
        add(x, lp(white(0.4), 1500) * env_ad(int(0.4 * SR), 0.002, 0.4, 7) * 1.2, 0.0)
        add(x, gurgle(0.4, rng, (25, 45), 200, 1000, 0.4), 0.02)
    return fin(x, -2, tail=0.05)


# =============================================================================== humanos (Saqueador, Ballestero): sin voces
def hacha(v):
    rng = np.random.default_rng(15000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    x = swish(0.34, 250, rng.uniform(1200, 1500), 400, 2.0, rng)
    x += swish(0.34, 120, 450, 150, 1.4, rng) * 0.6
    return fin(x, -3, tail=0.05)


def desenvainar_bandido(v):
    rng = np.random.default_rng(15100 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.55
    k = np.linspace(0, 1, int(0.28 * SR))
    scrape = svf_bandpass(white(0.28), 1500 + 2500 * k, 8) * np.sin(np.pi * k) ** 0.6
    x = buf(d)
    add(x, scrape, 0)
    add(x, metal_ring(1700 + 200 * v, 0.25, rng, 0.12, 0.6) * 0.25, 0.27)
    add(x, rattle(d, 5, 0.0, 0.3, rng, 0.08), 0)
    return fin(x, -4, tail=0.08)


def humano_dano(v):
    rng = np.random.default_rng(15200 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.45
    n = int(d * SR)
    x = thump(rng.uniform(100, 130), 45, d, 10) * 1.4 + lp(white(d), 1100) * env_ad(n, 0.001, d, 14) + rattle(d, 7, 0, 0.2, rng, 0.12)
    return fin(soft_clip(x, 1.3), -3, tail=0.06)


def humano_muerte(v):
    rng = np.random.default_rng(15300 + v)
    seed(int(rng.integers(1, 1 << 30)))
    x = body_fall(rng, 1.0, True)
    add(x, metal_ring(rng.uniform(900, 1200), 0.6, rng, 0.25, 0.7) * 0.25, rng.uniform(0.45, 0.6))   # el arma cae
    return fin(x, -3, tail=0.1)


def ballesta(kind, v):
    rng = np.random.default_rng(15400 + v + 50 * ['tensar', 'disparo'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    if kind == 'tensar':       # manivela: trinquete que clica, cuerda que se estira
        d = 0.85
        x = buf(d)
        t = 0.05
        while t < 0.75:
            add(x, ndecay(0.008, 7, rng, 2000, 7000) * 0.6 + 0, t)
            add(x, modal([rng.uniform(1800, 2200)], [0.2], [0.01], 0.03, rng), t)
            t += rng.uniform(0.07, 0.09)
        n = int(0.7 * SR)
        add(x, svf_bandpass(white(0.7), curve([(0, 200), (1, 600)], n), 10) * np.linspace(0, 0.3, n), 0.05)
        add(x, ndecay(0.02, 7, rng, 1500, 6000) * 1.0 + 0, 0.8)                      # traba: clac
    else:                      # disparo: tañido de cuerda y virote que silba
        d = 0.7
        n = int(d * SR)
        t = np.arange(n) / SR
        f = rng.uniform(140, 170)
        twang = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9)) * np.exp(-t / 0.12)
        x = twang * 0.8
        add(x, ndecay(0.015, 7, rng, 1000, 6000) * 1.2, 0)
        k = np.linspace(0, 1, int(0.5 * SR))
        whiz = svf_bandpass(white(0.5), 2500 + 1500 * np.sin(np.pi * k), 12) * np.sin(np.pi * k) ** 2 * 0.5
        add(x, whiz, 0.03)
    return fin(x, -3, tail=0.05)


# =============================================================================== Emboscador de la niebla
def emboscador(kind, v):
    rng = np.random.default_rng(16000 + v + 97 * ['voz', 'alerta', 'ataque', 'dano', 'muerte'].index(kind))
    seed(int(rng.integers(1, 1 << 30)))

    def whisper(d, vows, level=1.0):
        n = int(d * SR)
        src = white(d) * 0.6
        out = np.zeros(n)
        vk = np.linspace(0, len(vows) - 1, n)
        for fi, g in zip(range(3), (1.0, 0.8, 0.4)):
            fc = np.interp(vk, np.arange(len(vows)), [V[x][fi] for x in vows])
            out += svf_bandpass(src, fc * 1.1, 8) * g
        return out * level

    if kind == 'voz':          # susurro en la niebla
        d = rng.uniform(1.2, 1.8)
        x = whisper(d, ['u', 'a', 'e', 'u']) * env(int(d * SR), 0.3, 0.6)
    elif kind == 'alerta':     # salta: aire que se junta de golpe (como al revés)
        d = 0.9
        n = int(d * SR)
        x = svf_bandpass(white(d), curve([(0, 300), (0.85, 3000), (1, 1500)], n), 3) * (np.linspace(0, 1, n) ** 3) * env(n, 0, 0.08)
        x += whisper(d, ['u', 'a']) * np.linspace(0, 1, n) ** 2 * 0.6
    elif kind == 'ataque':
        d = 0.3
        x = whisper(d, ['a', 'e'], 1.0) * env(int(d * SR), 0.02, 0.15)
    elif kind == 'dano':       # siseo
        d = 0.4
        x = bp(white(d), 2500, 7000) * env(int(d * SR), 0.005, 0.3) * 0.6 + whisper(d, ['e', 'a']) * 0.5
    else:                      # se deshace en la niebla
        d = 2.2
        n = int(d * SR)
        x = whisper(d, ['a', 'o', 'u']) * env(n, 0.02, 1.8, 2)
        x += svf_bandpass(white(d), curve([(0, 2000), (1, 300)], n), 2) * np.exp(-np.linspace(0, 3, n)) * 0.3
        add(x, thump(110, 45, 0.4, 8) * 0.7, 0.4)
    return fin(x, -3, 0.3, v + 80)


def tajo(v):
    rng = np.random.default_rng(16500 + v)
    seed(int(rng.integers(1, 1 << 30)))
    x = swish(0.18, 700, rng.uniform(3000, 3600), 1200, 3.0, rng, 0.05)
    return fin(x, -4, tail=0.04)


# =============================================================================== Rey Sapo
def sapo(kind, v):
    names = ['voz', 'despertar', 'ataque', 'dano', 'muerte', 'ronquido']
    rng = np.random.default_rng(17000 + v + 97 * names.index(kind))
    seed(int(rng.integers(1, 1 << 30)))
    f = rng.uniform(38, 48)

    def croak(d, pts, vows, rough=0.6, sacs=1.0):
        n = int(d * SR)
        x = voice(d, pts, vows, rng, rough=rough, breath=0.15, q=7, harm=80, sub=0.5)
        # el saco de la garganta: resonancia grave que tiembla
        sac = svf_bandpass(x, 220 + 40 * np.sin(2 * np.pi * 3 * np.arange(n) / SR), 10) * 1.5 * sacs
        am = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * rng.uniform(14, 20) * np.arange(n) / SR))   # pulsos del croar
        return (x + sac) * lp(am, 120)

    if kind == 'voz':          # croar largo y grave
        d = rng.uniform(1.2, 1.7)
        x = croak(d, [(0, f), (0.3, f * 1.1), (1, f * 0.9)], [(300, 700, 2000), (380, 800, 2100), (300, 650, 1900)]) * env(int(d * SR), 0.08, 0.4)
        x += gurgle(d, rng, (5, 10), 120, 500, 0.15)
    elif kind == 'despertar':  # rugido: se infla y croa con todo
        d = 3.0
        n = int(d * SR)
        infl = lp(svf_bandpass(white(1.0), curve([(0, 150), (1, 500)], int(1.0 * SR)), 3), 1500, 4) * np.linspace(0, 0.6, int(1.0 * SR))
        x = buf(d)
        add(x, infl + gurgle(1.0, rng, (15, 30), 120, 600, 0.4), 0)
        r = croak(2.0, [(0, f * 1.3), (0.2, f * 1.8), (1, f * 1.0)], [(400, 800, 2000), (600, 1000, 2200), (350, 700, 1900)], rough=0.9, sacs=1.4)
        r = soft_clip(r / (np.max(np.abs(r)) + 1e-9) * 2.5, 1.8) * env(len(r), 0.05, 0.8)
        add(x, r, 0.9)
        add(x, lp(brown(2.0), 120) * env(int(2.0 * SR), 0.1, 1.0) * 0.5, 0.9)
    elif kind == 'ataque':     # traga aire antes de la mordida (la preparación dura 1,1 s)
        d = 1.0
        n = int(d * SR)
        x = svf_bandpass(white(d), curve([(0, 200), (1, 700)], n), 3) * np.linspace(0.1, 0.8, n) * 0.6
        x += gurgle(d, rng, (20, 40), 150, 800, 0.4) * np.linspace(0.3, 1, n)
        x += croak(d, [(0, f * 1.2), (1, f * 1.6)], [(300, 650, 1900), (500, 900, 2100)], 0.7, 0.6) * np.linspace(0, 0.6, n)
    elif kind == 'dano':
        d = 0.7
        x = croak(d, [(0, f * 1.8), (1, f * 1.1)], [(500, 950, 2200), (330, 700, 1900)], 0.8) * env(int(d * SR), 0.01, 0.4)
        x += gurgle(d, rng, (20, 35), 150, 900, 0.3)
    elif kind == 'muerte':     # croar que se hunde, el cuerpo se desploma, bilis que burbujea
        d = 5.0
        x = buf(d)
        c = croak(2.6, [(0, f * 1.5), (0.4, f * 1.0), (1, f * 0.5)], [(500, 950, 2200), (380, 750, 2000), (280, 600, 1800)], 0.9, 1.3)
        add(x, c * env(len(c), 0.02, 2.0, 2), 0)
        add(x, thump(60, 22, 1.2, 4) * 2.0, 1.6)
        add(x, lp(white(1.0), 600) * env_ad(int(1.0 * SR), 0.003, 1.0, 5) * 1.5, 1.6)
        splash = bp(white(0.8), 400, 3500) * env_ad(int(0.8 * SR), 0.005, 0.8, 6)
        add(x, splash, 1.62)
        add(x, gurgle(2.5, rng, (12, 30), 120, 900, 0.35) * np.exp(-np.linspace(0, 2.5, int(2.5 * SR))), 2.0)
        add(x, metal_ring(620, 1.2, rng, 0.4, 0.6) * 0.15, 2.3)                  # la corona rueda
        add(x, metal_ring(700, 0.8, rng, 0.3, 0.5) * 0.08, 2.65)
    else:                      # ronquido de día: inhala croando, exhala gorgoteando (loop)
        d = 6.0
        n = int(d * SR)
        x = buf(d)
        ins = croak(2.2, [(0, f * 0.8), (1, f * 0.95)], [(280, 600, 1800), (330, 700, 1900)], 0.8, 0.8) * np.sin(np.pi * np.linspace(0, 1, int(2.2 * SR))) * 0.7
        add(x, ins, 0.3)
        exh = svf_bandpass(white(2.4), 300, 3) * np.sin(np.pi * np.linspace(0, 1, int(2.4 * SR))) ** 1.5 * 0.35
        add(x, exh + gurgle(2.4, rng, (8, 16), 120, 500, 0.25), 3.0)
        x = fade(x, 0.05, 0.05)
        return done(x, -4, tail=0.05)
    return fin(x, -1.5, 0.25, v + 100)


def paso_sapo(v):
    rng = np.random.default_rng(17500 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.6
    n = int(d * SR)
    x = thump(rng.uniform(55, 70), 25, d, 6) * 2.0
    x += lp(white(d), 700) * env_ad(n, 0.004, d, 9) * 1.2
    x += svf_bandpass(white(d), curve([(0, 300), (1, 900)], n), 4) * np.exp(-np.linspace(0, 6, n)) * 0.5   # barro
    return fin(x, -2, tail=0.08)


def aura(dur=12.0, s=19000):
    """Zumbido de Bruma alrededor del Tomado y el Rey Sapo (loop con posición)."""
    rng = np.random.default_rng(s)
    seed(s)
    xf = 2.0
    T = dur + xf
    t = t_axis(T)
    hum = osc_additive(55 * (1 + 0.004 * np.sin(2 * np.pi * 0.2 * t)), T, saw_harm(12, 1.4)) + osc_additive(77.8, T, saw_harm(10, 1.5)) * 0.6
    hum = lp(hum, 600) * (0.7 + 0.3 * smooth_noise(T, 0.4, rng))
    air = lp(svf_bandpass(white(T), 500 + 500 * smooth_noise(T, 0.3, rng), 4), 1500, 4) * 0.25
    x = loopify(hum * 0.4 + air, xf)
    return normalize(x, -4)


def paso_patas(v):
    """Pisada blanda del Sabueso."""
    rng = np.random.default_rng(18000 + v)
    seed(int(rng.integers(1, 1 << 30)))
    d = 0.14
    n = int(d * SR)
    x = thump(rng.uniform(160, 200), 80, d, 14) * 0.8 + bp(white(d), 1500, 6000) * env_ad(n, 0.002, d, 18) * 0.3
    return fin(x, -6, tail=0.03)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    W = lambda name, x: write_ogg(f'{OUT}/{name}.ogg', x, 5)
    plan = {'voz': 3, 'alerta': 2, 'ataque': 2, 'dano': 3, 'muerte': 2}
    for kind, n in plan.items():
        for v in range(n):
            W(f'en_infectado_{kind}_{v + 1}', infectado(kind, v))
            W(f'en_hinchado_{kind}_{v + 1}', hinchado(kind, v))
            W(f'en_tomado_{kind}_{v + 1}', tomado(kind, v))
            W(f'en_sabueso_{kind}_{v + 1}', sabueso(kind, v))
            W(f'en_emboscador_{kind}_{v + 1}', emboscador(kind, v))
    for v in range(3):
        W(f'en_garra_{v + 1}', garra(v))
        W(f'en_mordida_{v + 1}', mordida(v))
        W(f'en_hacha_{v + 1}', hacha(v))
        W(f'en_tajo_{v + 1}', tajo(v))
        W(f'en_humano_dano_{v + 1}', humano_dano(v))
    for v in range(2):
        W(f'en_golpazo_{v + 1}', golpazo(v))
        W(f'en_desenvainar_{v + 1}', desenvainar_bandido(v))
        W(f'en_humano_muerte_{v + 1}', humano_muerte(v))
        W(f'en_ballesta_tensar_{v + 1}', ballesta('tensar', v))
        W(f'en_ballesta_disparo_{v + 1}', ballesta('disparo', v))
        W(f'en_sapo_mordida_{v + 1}', mordida(v, True))
    for kind, n in {'voz': 3, 'despertar': 1, 'ataque': 2, 'dano': 3, 'muerte': 1}.items():
        for v in range(n):
            W(f'en_sapo_{kind}_{v + 1}', sapo(kind, v))
    W('en_sapo_ronquido', sapo('ronquido', 0))
    for v in range(4):
        W(f'en_sapo_paso_{v + 1}', paso_sapo(v))
        W(f'en_patas_{v + 1}', paso_patas(v))
    W('en_aura_bruma', aura())
    print('ok')
