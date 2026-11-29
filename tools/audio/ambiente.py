"""Ambientes por capas de Barro y Bruma. Cada loop es estéreo y cierra sin costura."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Ambiente')


# ---------------------------------------------------------------- utilidades de colocación
class Bus:
    """Buffer estéreo circular de L segundos donde se colocan eventos con paneo y distancia."""
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.l = np.zeros(self.n)
        self.r = np.zeros(self.n)

    def put(self, ev, t, pan=0.0, gain=1.0, dist=0.0):
        """pan -1..1, dist 0..1 (más lejos = más grave y más bajo)."""
        if dist > 0:
            ev = lp(ev, 9000 * (1 - dist) + 900 * dist)
            gain *= 1 - 0.75 * dist
        p = int(t * SR) % self.n
        gl = np.cos((pan + 1) * np.pi / 4) * gain
        gr = np.sin((pan + 1) * np.pi / 4) * gain
        idx = (p + np.arange(len(ev))) % self.n
        np.add.at(self.l, idx, ev * gl)
        np.add.at(self.r, idx, ev * gr)

    def bed(self, l, r=None):
        self.l += l[:self.n]
        self.r += (l if r is None else r)[:self.n]

    def out(self):
        return stereo(self.l, self.r)


def circ_rev(m, room, damp, wet, sd):
    """Reverb que da la vuelta: el final del loop alimenta el principio."""
    n = len(m)
    out = []
    for ch in range(2):
        x = np.concatenate([m[:, ch], m[:, ch]])
        out.append(simple_reverb(x, room, damp, wet, sd + ch)[n:])
    return stereo(out[0], out[1])


def clp(x, f, order=2):
    """Pasabajos circular (sin salto en el cierre del loop)."""
    n = len(x)
    return lp(np.concatenate([x, x]), f, order)[n:]


def looped_bed(fn, dur, xf=3.0):
    """Genera un lecho continuo (función de duración) y lo cierra con fundido cruzado."""
    return loopify(fn(dur + xf), xf)


def wind_bed(dur, lo, hi, q, rate, gustiness, s):
    seed(s)
    base = brown(dur) * 0.6 + pink(dur) * 0.4
    gust = 0.6 * smooth_noise(dur, rate) + 0.4 * smooth_noise(dur, rate * 2.6)
    fc = lo + (hi - lo) * gust ** 1.5
    body = svf_bandpass(base, fc, q)
    return body * ((1 - gustiness) + gustiness * gust ** 1.3), gust


def sweep(f0, f1, dur, harm=(1.0,), curve=1.0, env=None):
    n = int(dur * SR)
    k = np.linspace(0, 1, n) ** curve
    f = f0 + (f1 - f0) * k
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(a * np.sin((i + 1) * ph) for i, a in enumerate(harm))
    if env is None:
        env = np.sin(np.pi * np.linspace(0, 1, n)) ** 0.7
    return y * env


# ---------------------------------------------------------------- viento
def viento(dur, fuerte, s):
    xf = 3.0
    T = dur + xf
    if fuerte:
        body, gust = wind_bed(T, 260, 1000, 1.4, 0.35, 0.65, s)
        wh = svf_bandpass(white(T), 900 + 900 * smooth_noise(T, 0.3), 14)
        body += lp(wh, 2500, 4) * np.clip(gust - 0.55, 0, 1) * 1.6
    else:
        body, gust = wind_bed(T, 140, 420, 1.1, 0.2, 0.45, s)
    body2, _ = wind_bed(T, 150 if not fuerte else 280, 450 if not fuerte else 1050, 1.3, 0.3, 0.5, s + 1)
    l = loopify(body + 0.3 * body2, xf)
    r = loopify(np.roll(body, int(0.02 * SR)) * 0.85 + 0.45 * body2, xf)
    return norm_rms(stereo(l, r), -22 if fuerte else -26)


# ---------------------------------------------------------------- pájaros
def bird_trill(rng):
    """Trino: repetición rápida de chirridos ascendentes."""
    f = rng.uniform(3200, 5200)
    out = []
    for i in range(rng.integers(5, 12)):
        d = rng.uniform(0.03, 0.05)
        out.append(sweep(f * 0.85, f * 1.12, d, (1, 0.2), 0.7))
        out.append(np.zeros(int(rng.uniform(0.015, 0.03) * SR)))
        f *= rng.uniform(0.97, 1.02)
    return np.concatenate(out)


def bird_whistle(rng):
    """Silbido de dos o tres notas descendentes."""
    f = rng.uniform(2400, 3400)
    out = []
    for i in range(rng.integers(2, 4)):
        d = rng.uniform(0.12, 0.25)
        n = int(d * SR)
        vib = 1 + 0.01 * np.sin(2 * np.pi * 28 * np.arange(n) / SR)
        y = osc_additive(f * vib, d, [1, 0.08], phase_jitter=False)
        y *= np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5
        out += [y, np.zeros(int(0.06 * SR))]
        f *= rng.uniform(0.78, 0.9)
    return np.concatenate(out)


def bird_warble(rng):
    """Gorjeo: frecuencia que salta rápido."""
    d = rng.uniform(0.6, 1.2)
    n = int(d * SR)
    steps = rng.uniform(2600, 5000, size=int(d * 18) + 2)
    f = np.repeat(steps, n // len(steps) + 1)[:n]
    f = lp(f, 60)
    y = osc_additive(f, d, [1, 0.15, 0.05], phase_jitter=False)
    am = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(10, 16) * np.arange(n) / SR)
    return y * am * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.4


def bosque_dia(dur, s):
    rng = np.random.default_rng(s)
    seed(s)
    bus = Bus(dur)
    # lecho: hojas que se mueven y algo de viento suave
    def leaves(T):
        g = smooth_noise(T, 0.3)
        return bp(pink(T), 1800, 7000) * (0.25 + 0.75 * g) * 0.25 + wind_bed(T, 140, 380, 1.1, 0.2, 0.4, s)[0] * 0.6
    bus.bed(looped_bed(leaves, dur), looped_bed(leaves, dur))
    # tres "especies" que cantan desde lugares fijos, alguna a lo lejos
    species = [(bird_trill, rng.uniform(-0.8, 0.8), 0.1), (bird_whistle, rng.uniform(-0.8, 0.8), 0.35),
               (bird_warble, rng.uniform(-0.8, 0.8), 0.2), (bird_trill, rng.uniform(-0.9, 0.9), 0.7)]
    for fn, pan, dist in species:
        t = rng.uniform(0, 5)
        while t < dur:
            bus.put(fn(rng) * 0.22, t, pan + rng.uniform(-0.1, 0.1), rng.uniform(0.6, 1.0), dist)
            t += rng.uniform(3.5, 9.0)
    m = bus.out()
    m = circ_rev(m, 0.5, 5000, 0.18, 1)
    return norm_rms(m, -26)


# ---------------------------------------------------------------- noche
def cricket(rng, dur):
    """Un grillo durante dur segundos: chirridos de 3-4 pulsos a ~4,5 kHz."""
    n = int(dur * SR)
    f = rng.uniform(4000, 4900)
    t = np.arange(n) / SR
    carrier = np.sin(2 * np.pi * f * t) + 0.15 * np.sin(2 * np.pi * 2 * f * t)
    env = np.zeros(n)
    period = rng.uniform(0.38, 0.7)
    pulses = rng.integers(3, 5)
    pulse_rate = rng.uniform(26, 38)
    p = rng.uniform(0, period)
    pl = int(SR / pulse_rate)
    shape = np.sin(np.pi * np.linspace(0, 1, int(pl * 0.6))) ** 2
    while p < dur:
        for k in range(pulses):
            i = int((p + k / pulse_rate) * SR)
            if i + len(shape) < n:
                env[i:i + len(shape)] += shape
        p += period * rng.uniform(0.97, 1.03)
    # algún silencio de vez en cuando
    gate = (smooth_noise(dur, 0.12, rng) > 0.2).astype(float)
    gate = lp(gate, 2)
    return carrier * env * gate


def owl(rng):
    out = []
    for d in (0.35, 0.18, 0.5):
        n = int(d * SR)
        f = 380 * np.linspace(1.0, 0.94, n)
        y = osc_additive(f, d, [1, 0.25, 0.08], phase_jitter=False)
        y *= np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8
        out += [y, np.zeros(int(0.12 * SR))]
    return lp(np.concatenate(out), 1500)


def noche(dur, s):
    rng = np.random.default_rng(s)
    seed(s)
    bus = Bus(dur)
    bus.bed(looped_bed(lambda T: wind_bed(T, 120, 320, 1.0, 0.15, 0.4, s)[0] * 0.5, dur),
            looped_bed(lambda T: wind_bed(T, 120, 320, 1.0, 0.15, 0.4, s + 9)[0] * 0.5, dur))
    for i in range(7):
        c = cricket(rng, dur) * 0.05
        bus.put(c, 0, rng.uniform(-0.9, 0.9), rng.uniform(0.4, 1.0), rng.uniform(0.0, 0.7))
    bus.put(owl(rng) * 0.35, rng.uniform(dur * 0.3, dur * 0.7), rng.uniform(-0.7, 0.7), 1.0, 0.55)
    m = bus.out()
    m = circ_rev(m, 0.7, 4000, 0.25, 3)
    return norm_rms(m, -27)


# ---------------------------------------------------------------- pantano
def frog_croak(rng, deep=False):
    """Croar: ráfagas de pulsos glotales filtradas por formantes."""
    out = []
    f0 = rng.uniform(90, 140) if deep else rng.uniform(160, 320)
    for k in range(rng.integers(1, 4)):
        d = rng.uniform(0.12, 0.22) if not deep else rng.uniform(0.35, 0.6)
        n = int(d * SR)
        f = f0 * (1 + 0.15 * np.linspace(0, 1, n))
        y = osc_additive(f, d, pulse_harm(40 if not deep else 60, 0.08), phase_jitter=False)
        am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rng.uniform(18, 30) * np.arange(n) / SR))
        if not deep:
            y *= lp(am, 300)
        y = peak(y, 450 if deep else 900, 4) + peak(y, 1100 if deep else 2000, 5) * 0.6
        y *= np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5
        out += [y, np.zeros(int(rng.uniform(0.05, 0.12) * SR))]
    return np.concatenate(out)


def bubble(rng):
    d = rng.uniform(0.04, 0.12)
    f = rng.uniform(250, 900)
    n = int(d * SR)
    y = sweep(f, f * rng.uniform(1.6, 2.6), d, (1,), 2.0, np.exp(-np.linspace(0, 6, n)))
    return y


def fly(rng):
    d = rng.uniform(1.5, 3.5)
    n = int(d * SR)
    t = np.arange(n) / SR
    f = rng.uniform(170, 260) * (1 + 0.04 * np.sin(2 * np.pi * rng.uniform(0.5, 2) * t) + np.linspace(0.04, -0.04, n))
    y = osc_additive(f, d, saw_harm(25, 1.2))
    y = bp(y, 300, 3000)
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return y * env


def wet_bed(T, s):
    seed(s)
    b = lp(brown(T), 300) * 0.5
    g = smooth_noise(T, 0.2)
    hiss = bp(pink(T), 1500, 5000) * (0.2 + 0.4 * g) * 0.08
    return b + hiss


def pantano_dia(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    bus.bed(looped_bed(lambda T: wet_bed(T, s), dur), looped_bed(lambda T: wet_bed(T, s + 3), dur))
    # zumbido de insectos de fondo
    def hum(T):
        seed(s + 5)
        h = bp(white(T), 500, 1400) * (0.4 + 0.6 * smooth_noise(T, 0.5)) * 0.06
        return h
    bus.bed(looped_bed(hum, dur) * 0.6, looped_bed(hum, dur) * 0.6)
    t = 0
    while t < dur:
        bus.put(fly(rng) * 0.12, t, rng.uniform(-1, 1), 1.0, rng.uniform(0, 0.4))
        t += rng.uniform(4, 9)
    t = 1
    while t < dur:
        bus.put(frog_croak(rng) * 0.2, t, rng.uniform(-0.9, 0.9), rng.uniform(0.5, 1), rng.uniform(0.2, 0.8))
        t += rng.uniform(3, 8)
    t = 0
    while t < dur:
        bus.put(bubble(rng) * 0.15, t, rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1), rng.uniform(0, 0.5))
        t += rng.uniform(0.4, 2.5)
    return norm_rms(bus.out(), -26)


def pantano_noche(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    bus.bed(looped_bed(lambda T: wet_bed(T, s), dur), looped_bed(lambda T: wet_bed(T, s + 3), dur))
    # coro de ranas: muchas, en grupos que se contagian
    for frog in range(14):
        pan = rng.uniform(-1, 1)
        dist = rng.uniform(0.0, 0.85)
        rate = rng.uniform(1.2, 3.5)
        t = rng.uniform(0, 3)
        while t < dur:
            if np.sin(2 * np.pi * t / 17 + frog) > -0.4:     # oleadas del coro
                bus.put(frog_croak(rng) * 0.16, t, pan, rng.uniform(0.6, 1.0), dist)
            t += rate * rng.uniform(0.8, 1.25)
    # sapos grandes, graves y lentos
    for k in range(3):
        t = rng.uniform(0, 8)
        pan = rng.uniform(-0.8, 0.8)
        while t < dur:
            bus.put(frog_croak(rng, True) * 0.3, t, pan, 1.0, rng.uniform(0.1, 0.5))
            t += rng.uniform(5, 10)
    for i in range(3):
        bus.put(cricket(rng, dur) * 0.025, 0, rng.uniform(-0.9, 0.9), 1.0, rng.uniform(0.3, 0.8))
    t = 0
    while t < dur:
        bus.put(bubble(rng) * 0.12, t, rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1), rng.uniform(0, 0.5))
        t += rng.uniform(0.6, 3)
    m = bus.out()
    m = circ_rev(m, 0.6, 3500, 0.22, 5)
    return norm_rms(m, -25)


# ---------------------------------------------------------------- bosque muerto
def creak(rng):
    d = rng.uniform(0.5, 1.4)
    n = int(d * SR)
    t = np.arange(n) / SR
    rate = rng.uniform(60, 140) * (1 + 0.5 * np.sin(2 * np.pi * rng.uniform(0.3, 1.0) * t + rng.uniform(0, 6)))
    rate *= 1 + 0.15 * rng.standard_normal(n).cumsum() / np.sqrt(n) * 0.2
    ph = np.cumsum(rate) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float) * rng.uniform(0.6, 1.0, n)
    y = peak(pulses, rng.uniform(280, 380), 12) + peak(pulses, rng.uniform(650, 900), 14) * 0.7 + peak(pulses, rng.uniform(1400, 1900), 16) * 0.4
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.6


def crow(rng):
    out = []
    for k in range(rng.integers(2, 4)):
        d = rng.uniform(0.22, 0.34)
        n = int(d * SR)
        f = rng.uniform(560, 720) * np.linspace(1.05, 0.88, n)
        y = osc_additive(f, d, saw_harm(18, 0.8))
        y = soft_clip(y * 2.5, 2)
        y = peak(y, 1200, 3) + peak(y, 2300, 4) * 0.6 + hp(white(d), 2000) * 0.15
        y *= env_ad(n, 0.02, d, 2.5)
        out += [y, np.zeros(int(rng.uniform(0.12, 0.25) * SR))]
    return np.concatenate(out)


def bosque_muerto(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    bus.bed(looped_bed(lambda T: wind_bed(T, 90, 300, 1.2, 0.18, 0.6, s)[0], dur),
            looped_bed(lambda T: wind_bed(T, 90, 300, 1.2, 0.18, 0.6, s + 4)[0], dur))
    t = 2
    while t < dur:
        bus.put(creak(rng) * 0.05, t, rng.uniform(-0.9, 0.9), rng.uniform(0.5, 1.0), rng.uniform(0.1, 0.6))
        t += rng.uniform(4, 9)
    for k in range(2):
        bus.put(crow(rng) * 0.12, rng.uniform(0, dur), rng.uniform(-0.9, 0.9), 1.0, rng.uniform(0.3, 0.7))
    m = bus.out()
    m = circ_rev(m, 0.8, 3000, 0.3, 7)
    return norm_rms(m, -25)


# ---------------------------------------------------------------- río
def rio(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    def flow(T):
        seed(s)
        g = smooth_noise(T, 0.4)
        return lp(brown(T), 400) * 0.6 + bp(pink(T), 500, 3000) * (0.5 + 0.3 * g) * 0.5 + bp(white(T), 3000, 9000) * 0.03
    bus.bed(looped_bed(flow, dur), looped_bed(flow, dur))
    # burbujeo denso: el "murmullo" del agua corriendo
    k = int(dur * 70)
    for i in range(k):
        d = rng.uniform(0.01, 0.05)
        f = rng.uniform(350, 1600)
        n = int(d * SR)
        ev = sweep(f, f * rng.uniform(1.2, 1.9), d, (1,), 1.5, np.exp(-np.linspace(0, 5, n)))
        bus.put(ev * rng.uniform(0.02, 0.09), rng.uniform(0, dur), rng.uniform(-0.9, 0.9))
    m = bus.out()
    m = np.stack([clp(m[:, 0], 4500), clp(m[:, 1], 4500)], 1)
    return norm_rms(m, -22)


# ---------------------------------------------------------------- lluvia y tormenta
def rain(dur, s, heavy):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    def hiss(T, s2):
        seed(s2)
        g = smooth_noise(T, 0.15)
        h = hp(pink(T), 700) * (0.8 + 0.2 * g) * 0.25
        low = lp(brown(T), 250) * (0.25 if heavy else 0.12)
        return h + low
    bus.bed(looped_bed(lambda T: hiss(T, s), dur), looped_bed(lambda T: hiss(T, s + 1), dur))
    k = int(dur * (900 if heavy else 450))
    for i in range(k):
        n = rng.integers(40, 260)
        ev = rng.standard_normal(n) * np.exp(-np.linspace(0, 8, n))
        ev = bp(ev, rng.uniform(1500, 4000), 11000)
        bus.put(ev * rng.uniform(0.01, 0.06), rng.uniform(0, dur), rng.uniform(-1, 1))
    m = bus.out()
    if heavy:
        w, _ = wind_bed(dur + 3, 200, 900, 1.3, 0.3, 0.7, s + 7)
        w = loopify(w, 3.0)
        m += stereo(w, np.roll(w, int(0.03 * SR))) * 0.5
    m = np.stack([clp(m[:, 0], 6500) * 0.7 + clp(m[:, 0], 2500) * 0.5, clp(m[:, 1], 6500) * 0.7 + clp(m[:, 1], 2500) * 0.5], 1)
    return norm_rms(m, -20 if heavy else -22)


def thunder(s, close):
    rng = np.random.default_rng(s)
    seed(s)
    dur = rng.uniform(6.5, 9.0)
    n = int(dur * SR)
    t = np.arange(n) / SR
    rumble = lp(brown(dur), 160 if not close else 260, 4)
    # rodadas: varias crestas irregulares
    env = np.zeros(n)
    p = 0.0 if close else rng.uniform(0.1, 0.4)
    while p < dur * 0.7:
        a = rng.uniform(0.4, 1.0) * np.exp(-p / (dur * 0.5))
        w = rng.uniform(0.4, 1.4)
        env += a * np.exp(-((t - p - w * 0.3) / (w * 0.5)) ** 2)
        p += rng.uniform(0.3, 1.2)
    env = env / env.max() * np.clip(1 - t / dur, 0, 1) ** 0.5
    x = rumble * env
    if close:
        cn = int(0.6 * SR)
        crack = hp(white(0.6), 600) * np.exp(-np.linspace(0, 9, cn)) * 1.4
        crack += lp(white(0.6), 1200) * np.exp(-np.linspace(0, 5, cn)) * 0.8
        x[:cn] += crack
    x = fade(x, 0.002, 0.8)
    l = simple_reverb(x, 1.0, 2500, 0.4, s)
    r = simple_reverb(np.roll(x, int(0.015 * SR)), 1.0, 2500, 0.4, s + 1)
    return normalize(stereo(l, r), -1.5)


# ---------------------------------------------------------------- cueva e interior
def drip(rng):
    d = rng.uniform(0.05, 0.1)
    n = int(d * SR)
    f = rng.uniform(1300, 2800)
    ev = sweep(f * 1.4, f * 0.7, d, (1, 0.1), 0.5, np.exp(-np.linspace(0, 7, n)))
    plop = sweep(f * 0.35, f * 0.6, 0.03, (1,), 1.0, np.exp(-np.linspace(0, 6, int(0.03 * SR))))
    return np.concatenate([plop * 0.4, ev])


def cueva(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    def drone(T):
        seed(s)
        tt = t_axis(T)
        d = lp(brown(T), 90, 4) * 0.8
        d += 0.12 * np.sin(2 * np.pi * 55 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
        d += 0.07 * np.sin(2 * np.pi * 82.6 * tt + 1.3)
        air = bp(pink(T), 300, 1200) * 0.08 * smooth_noise(T, 0.1)
        return d + air
    bus.bed(looped_bed(drone, dur), looped_bed(drone, dur))
    dry = Bus(dur)
    t = 0.5
    while t < dur:
        dry.put(drip(rng) * rng.uniform(0.1, 0.3), t, rng.uniform(-0.9, 0.9), 1.0, rng.uniform(0, 0.6))
        t += rng.uniform(0.7, 3.5)
    wet = dry.out()
    wl = simple_reverb(np.concatenate([wet[:, 0], wet[:, 0]]), 1.0, 4000, 0.55, 11)[dry.n:]
    wr = simple_reverb(np.concatenate([wet[:, 1], wet[:, 1]]), 1.0, 4000, 0.55, 12)[dry.n:]
    m = bus.out() + stereo(wl, wr)
    return norm_rms(m, -26)


def drip_shot(s):
    rng = np.random.default_rng(s)
    x = np.concatenate([drip(rng), np.zeros(int(1.6 * SR))])
    x = simple_reverb(x, 1.0, 4500, 0.5, s)
    return normalize(fade(x, 0.001, 0.3), -3)


def interior(dur, s):
    rng = np.random.default_rng(s)
    bus = Bus(dur)
    def tone(T):
        seed(s)
        return lp(brown(T), 160, 3) * 0.6 + wind_bed(T, 100, 250, 1.0, 0.15, 0.5, s + 2)[0] * 0.25
    bus.bed(looped_bed(tone, dur), looped_bed(tone, dur))
    for k in range(3):
        bus.put(creak(rng) * 0.02, rng.uniform(0, dur), rng.uniform(-0.6, 0.6), 1.0, 0.3)
    return norm_rms(bus.out(), -30)


# ---------------------------------------------------------------- todo
def finish(x, bits=13):
    """Toque retro: cuantizado suave."""
    return bitcrush(x, bits)


if __name__ == '__main__':
    jobs = {
        'amb_viento_suave': lambda: viento(40, False, 21),
        'amb_viento_fuerte': lambda: viento(40, True, 22),
        'amb_bosque_dia': lambda: bosque_dia(45, 31),
        'amb_noche': lambda: noche(40, 41),
        'amb_pantano_dia': lambda: pantano_dia(40, 51),
        'amb_pantano_noche': lambda: pantano_noche(40, 52),
        'amb_bosque_muerto': lambda: bosque_muerto(45, 61),
        'amb_rio': lambda: rio(30, 71),
        'amb_lluvia': lambda: rain(30, 81, False),
        'amb_tormenta': lambda: rain(30, 82, True),
        'amb_cueva': lambda: cueva(40, 91),
        'amb_interior': lambda: interior(30, 95),
    }
    only = sys.argv[1:]
    for name, fn in jobs.items():
        if only and name not in only:
            continue
        write_ogg(f'{OUT}/{name}.ogg', finish(fn()), 4)
        print(name)
    if not only or 'shots' in only:
        for i, (s, close) in enumerate([(101, True), (102, False), (103, False)]):
            write_ogg(f'{OUT}/sfx_trueno_{i + 1}.ogg', thunder(s, close), 4)
        for i in range(4):
            x = drip_shot(200 + i)
            write_ogg(f'{OUT}/sfx_gota_{i + 1}.ogg', (x[:, 0] if x.ndim > 1 else x), 4)
        print('shots')
