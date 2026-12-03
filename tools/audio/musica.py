"""Música de ambiente de Barro y Bruma: cuatro piezas tranquilas, modales y en loop (estilo 16 bits / dungeon synth)."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Musica')


# ------------------------------------------------------------------------------- mesa de mezcla circular
class Mix:
    """Buffer estéreo circular: lo que pasa del final vuelve al principio (el loop no tiene costura)."""
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.l = np.zeros(self.n)
        self.r = np.zeros(self.n)

    def put(self, ev, t, pan=0.0, gain=1.0):
        p = int(t * SR) % self.n
        idx = (p + np.arange(len(ev))) % self.n
        np.add.at(self.l, idx, ev * gain * np.cos((pan + 1) * np.pi / 4))
        np.add.at(self.r, idx, ev * gain * np.sin((pan + 1) * np.pi / 4))

    def out(self, room=0.9, damp=3500, wet=0.35, seed_=1):
        m = []
        for ch, s in ((self.l, seed_), (self.r, seed_ + 1)):
            x = np.concatenate([ch, ch])
            m.append(simple_reverb(x, room, damp, wet, s)[self.n:])
        return stereo(m[0], m[1])


def midi_hz(m):
    return note(m)


def adsr(n, a, d, s, r):
    e = np.full(n, s, float)
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    A = min(A, n)
    e[:A] = np.linspace(0, 1, A)
    D = min(D, n - A)
    if D > 0:
        e[A:A + D] = np.linspace(1, s, D)
    R = min(R, n)
    if R > 0:
        e[-R:] *= np.linspace(1, 0, R)
    return e


# ------------------------------------------------------------------------------- instrumentos
def pad(midis, dur, rng, bright=0.4, detune=0.004, attack=2.5, release=3.0, nh=18):
    """Colchón: sierras desafinadas, filtradas oscuras, con respiración lenta."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for m in midis:
        f = midi_hz(m)
        for d in (-detune, detune):
            y += osc_additive(f * (1 + d) * (1 + 0.0015 * np.sin(2 * np.pi * rng.uniform(0.1, 0.3) * t)), dur,
                              saw_harm(nh, 1.6 - bright))
    y = lp(y, 900 + 2200 * bright)
    return y * adsr(n, attack, 0.5, 1.0, release) / (len(midis) * 2)


def pluck(m, dur, rng, bright=0.6, body=1.0):
    """Arpa o laúd: armónicos que se apagan antes cuanto más agudos, y un golpecito de uña."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_hz(m)
    y = np.zeros(n)
    for k in range(1, 16):
        if f * k > 9000:
            break
        a = (1.0 / k ** (1.4 - 0.5 * bright)) * (1 if k % 2 else 0.7 * body)
        y += a * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t + rng.uniform(0, 6)) * np.exp(-t * (1.2 + 0.9 * k))
    y += lp(rng.standard_normal(n), 3000) * np.exp(-t * 60) * 0.15
    return y * np.minimum(1, t / 0.003) * 0.5


def flute(m_seq, rng, breath=0.25, vib=0.006, bright=0.15, recorder=False):
    """Flauta: seno con un poco de segundo armónico, aire filtrado y vibrato que entra tarde. m_seq: [(midi, dur)]."""
    parts = []
    for m, d in m_seq:
        n = int(d * SR)
        t = np.arange(n) / SR
        if m is None:
            parts.append(np.zeros(n))
            continue
        f = midi_hz(m)
        v = 1 + vib * np.sin(2 * np.pi * 5.0 * t) * np.clip((t - 0.35) / 0.4, 0, 1)
        ph = 2 * np.pi * np.cumsum(f * v) / SR
        h2 = 0.35 if recorder else bright
        y = np.sin(ph) + h2 * np.sin(2 * ph) + (0.12 if recorder else 0.04) * np.sin(3 * ph)
        air = bp(rng.standard_normal(n), f * 0.8, min(f * 3.5, 9000)) * breath
        e = adsr(n, 0.12 if not recorder else 0.05, 0.2, 0.85, min(0.35, d * 0.4))
        chiff = bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t * 40) * (0.25 if recorder else 0.12)
        parts.append((y + air) * e * 0.4 + chiff)
    return np.concatenate(parts)


def bell(m, dur, rng, bright=0.6):
    """Campana: parciales inarmónicos que se apagan lento."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = midi_hz(m)
    ratios = [0.5, 1.0, 1.19, 1.56, 2.0, 2.51, 3.01]
    amps = [0.6, 1.0, 0.5 * bright, 0.4, 0.35 * bright, 0.2 * bright, 0.12 * bright]
    decs = [4.0, 3.0, 2.2, 1.6, 1.2, 0.8, 0.5]
    y = sum(a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t / d) for r, a, d in zip(ratios, amps, decs))
    y += np.sin(2 * np.pi * f * 1.005 * t) * np.exp(-t / 3.0) * 0.4      # pulsación
    return y * np.minimum(1, t / 0.002) * 0.3


def choir(midis, dur, rng, vowel='a', attack=3.0, release=3.5):
    """Coro sin palabras: varias voces desafinadas con vibrato propio, filtradas por formantes fijos."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    F = {'a': (700, 1150, 2600), 'o': (450, 800, 2500), 'u': (330, 750, 2300)}[vowel]
    src = np.zeros(n)
    for m in midis:
        for k in range(3):
            f = midi_hz(m) * (1 + rng.uniform(-0.006, 0.006))
            v = 1 + 0.005 * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * t + rng.uniform(0, 6))
            src += osc_additive(f * v, dur, saw_harm(30, 1.0))
    src += rng.standard_normal(n) * 0.15
    y = peak(src, F[0], 5) + peak(src, F[1], 6) * 0.6 + peak(src, F[2], 8) * 0.25
    y = lp(y, 4000)
    return y * adsr(n, attack, 0.5, 1.0, release) / (len(midis) * 3)


def drone(midis, dur, rng, bright=0.25):
    """Bordón: sierra muy oscura que respira (el pedal de la zanfona, pero quieto)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for m in midis:
        y += osc_additive(midi_hz(m) * (1 + 0.002 * np.sin(2 * np.pi * 0.07 * t)), dur, saw_harm(14, 1.5))
    y = lp(y, 300 + 900 * bright)
    return y * (0.75 + 0.25 * np.sin(2 * np.pi * t / 23.0)) / len(midis)


def finish(m, peak_db=-3):
    m = np.stack([lp(np.concatenate([m[:, c], m[:, c]]), 9000)[len(m):] for c in range(2)], 1)   # pasabajos circular
    m = bitcrush(m / np.max(np.abs(m)), 13)
    return normalize(m, peak_db)


# =============================================================================== 1. Senda del bosque (re dórico)
def bosque(seed_=301):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    chord_d = 8.0
    # Dm(add9) - C - Am7 - G/B ... modal, sin dominante
    prog = [[50, 57, 62, 64], [48, 55, 60, 64], [45, 52, 60, 67], [43, 55, 59, 62],
            [50, 57, 62, 65], [48, 55, 60, 67], [46, 53, 58, 65], [45, 52, 57, 64]]
    dur = chord_d * len(prog)
    mx = Mix(dur)
    for i, ch in enumerate(prog):
        mx.put(pad(ch, chord_d + 4, rng, 0.35), i * chord_d, rng.uniform(-0.2, 0.2), 0.55)
        mx.put(drone([ch[0] - 12], chord_d + 3, rng, 0.2), i * chord_d, 0, 0.35)
    # arpa: arpegios lentos y escasos, notas del modo sobre el acorde
    beat = 60 / 56
    scale = [50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74]
    for i, ch in enumerate(prog):
        t0 = i * chord_d
        pattern = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[3] + 12 + (2 if i % 2 else 0)]
        for j, m in enumerate(pattern):
            if rng.random() < 0.22:        # se saltea alguna: respira
                continue
            mx.put(pluck(m, 3.0, rng, 0.5), t0 + j * beat * 1.5 + rng.uniform(-0.02, 0.02), rng.uniform(-0.5, 0.5), 0.5)
    # flauta: una frase en la segunda mitad, nada más
    phrase = [(69, 2.0), (67, 1.0), (65, 1.0), (64, 2.5), (None, 0.5), (62, 1.5), (64, 1.0), (65, 3.0), (None, 1.0),
              (67, 1.5), (69, 1.0), (72, 2.0), (71, 1.0), (69, 4.0)]
    mx.put(flute(phrase, rng, 0.2), 4 * chord_d + 1.0, 0.25, 0.45)
    return finish(mx.out(0.85, 4000, 0.38, 11))


# =============================================================================== 2. Marisma (mi frigio)
def marisma(seed_=302):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    dur = 72.0
    mx = Mix(dur)
    # bordón grave continuo (dos mitades que se cruzan para que no se note el corte)
    mx.put(drone([28, 35], dur + 6, rng, 0.18), 0, 0, 0.6)
    # nubes de colchón que aparecen y se van: Em(b9) suspendido, F/E, etc.
    clouds = [(0, [52, 59, 64, 66]), (18, [53, 57, 64]), (36, [52, 55, 59, 62]), (54, [53, 60, 64, 65])]
    for t0, ch in clouds:
        mx.put(pad(ch, 16, rng, 0.25, attack=5, release=6), t0, rng.uniform(-0.3, 0.3), 0.45)
    # flauta con aire, frases cortas separadas por silencios largos (el 2° grado bemol da lo frigio)
    phr1 = [(64, 2.5), (65, 1.5), (64, 3.5), (None, 1.0), (62, 1.5), (60, 1.0), (59, 4.0)]
    phr2 = [(67, 2.0), (65, 1.0), (64, 1.5), (65, 3.0), (64, 4.5)]
    mx.put(flute(phr1, rng, 0.4, vib=0.008), 6, -0.3, 0.42)
    mx.put(flute(phr2, rng, 0.4, vib=0.008), 42, 0.3, 0.38)
    # campana lejana
    for t0 in (24, 60):
        b = bell(40, 6.0, rng, 0.5)
        mx.put(lp(b, 2500), t0, rng.uniform(-0.6, 0.6), 0.35)
    # gotas tonales sueltas (arpa muy baja, como agua)
    for k in range(10):
        m = rng.choice([64, 67, 71, 72, 76])
        mx.put(pluck(m, 2.5, rng, 0.3) * 0.6, rng.uniform(0, dur), rng.uniform(-0.8, 0.8), 0.25)
    return finish(mx.out(1.0, 3000, 0.45, 21))


# =============================================================================== 3. Brasas de Cenizal (sol mixolidio)
def cenizal(seed_=303):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    beat = 60 / 66
    bar = beat * 3          # en tres, como un vals lento de taberna vacía
    # G - F - C - G   /   G - F - Em - D(sus4)
    prog = [[43, 50, 55, 59], [41, 48, 53, 57], [48, 52, 55, 60], [43, 50, 55, 59],
            [43, 50, 55, 59], [41, 48, 53, 57], [40, 47, 52, 55], [38, 45, 50, 55]]
    bars_per = 4
    dur = bar * bars_per * len(prog)
    mx = Mix(dur)
    for i, ch in enumerate(prog):
        t0 = i * bar * bars_per
        mx.put(pad(ch[1:], bar * bars_per + 3, rng, 0.3, attack=1.5, release=2.5), t0, 0, 0.35)
        # laúd: bajo en el 1, acorde punteado en 2 y 3
        for b in range(bars_per):
            tb = t0 + b * bar
            mx.put(pluck(ch[0], 2.5, rng, 0.45, body=1.2), tb, -0.15, 0.55)
            mx.put(pluck(ch[2], 1.5, rng, 0.55), tb + beat, -0.2, 0.32)
            mx.put(pluck(ch[3], 1.5, rng, 0.55), tb + beat + 0.04, -0.25, 0.28)
            mx.put(pluck(ch[1] + 12, 1.5, rng, 0.55), tb + 2 * beat, -0.2, 0.3)
    # flauta dulce: melodía simple en sol mixolidio (fa natural)
    q = beat
    mel_a = [(67, 2 * q), (69, q), (71, 2 * q), (72, q), (74, 3 * q), (72, 2 * q), (71, q), (69, 3 * q),
             (65, 2 * q), (67, q), (69, 2 * q), (67, q), (65, 3 * q), (64, 3 * q), (62, 6 * q)]
    mel_b = [(71, 2 * q), (72, q), (74, 3 * q), (77, 2 * q), (76, q), (74, 3 * q), (72, 2 * q), (71, q), (69, 3 * q),
             (67, 2 * q), (65, q), (64, 3 * q), (62, 2 * q), (64, q), (67, 6 * q)]
    mx.put(flute(mel_a, rng, 0.12, vib=0.004, recorder=True), 2 * bar * bars_per, 0.25, 0.4)
    mx.put(flute(mel_b, rng, 0.12, vib=0.004, recorder=True), 6 * bar * bars_per - bar * 2, 0.25, 0.38)
    return finish(mx.out(0.6, 4500, 0.25, 31))


# =============================================================================== 4. Capilla en ruinas (la eólico)
def capilla(seed_=304):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    chord_d = 9.0
    # Am - F - C - G - Am - Dm - Em - Am   (voces en posición cerrada, coro grave)
    prog = [([45, 52, 57, 60], 'a'), ([41, 53, 57, 60], 'o'), ([48, 55, 60, 64], 'a'), ([43, 55, 59, 62], 'o'),
            ([45, 57, 60, 64], 'a'), ([38, 53, 57, 62], 'u'), ([40, 52, 55, 59], 'o'), ([45, 52, 57, 60], 'u')]
    dur = chord_d * len(prog)
    mx = Mix(dur)
    for i, (ch, v) in enumerate(prog):
        mx.put(choir(ch, chord_d + 4, rng, v), i * chord_d, rng.uniform(-0.15, 0.15), 0.6)
        mx.put(drone([ch[0] - 12], chord_d + 3, rng, 0.15), i * chord_d, 0, 0.3)
    # campana de iglesia, grave y lejana, cada dos acordes
    for i in range(0, len(prog), 2):
        mx.put(lp(bell(45, 7.0, rng, 0.7), 3000), i * chord_d + 0.3, 0.4, 0.4)
    # una voz sola, alta, que canta tres notas largas (sin palabras)
    for t0, m in ((3 * chord_d + 2, 76), (3 * chord_d + 6, 74), (6 * chord_d + 1, 72)):
        mx.put(choir([m], 5.0, rng, 'u', attack=1.2, release=2.5) * 0.7, t0, -0.3, 0.35)
    return finish(mx.out(1.0, 3200, 0.5, 41))


def viol(m_seq, rng, vib=0.006):
    """Viola arrastrada: sierra con ataque lento, vibrato tardío y cuerpo de madera. m_seq: [(midi, dur)]."""
    parts = []
    for m, d in m_seq:
        n = int(d * SR)
        t = np.arange(n) / SR
        if m is None:
            parts.append(np.zeros(n))
            continue
        f = midi_hz(m)
        v = 1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.5) / 0.6, 0, 1)
        y = osc_additive(f * v, d, saw_harm(24, 1.1))
        y += lp(rng.standard_normal(n), 3000) * 0.04                       # el arco raspa
        y = peak(y, 300, 3) + peak(y, 1000, 4) * 0.8 + peak(y, 2600, 5) * 0.4 + y * 0.1
        parts.append(lp(y, 4500) * adsr(n, min(0.6, d * 0.3), 0.3, 0.9, min(0.8, d * 0.35)) * 0.35)
    return np.concatenate(parts)


# =============================================================================== 3b. Cenizal en ceniza (re eólico, lamento)
def cenizal2(seed_=313):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    chord_d = 9.0
    # quintas abiertas y acordes sin tercera clara: D5 - Bb - Gm(add9) - A(sus4) - D5 - F - C - D5
    prog = [[38, 45, 50, 57], [34, 46, 53, 58], [43, 50, 55, 57], [33, 45, 50, 52],
            [38, 45, 50, 57], [41, 48, 53, 57], [36, 48, 52, 55], [38, 45, 50, 57]]
    dur = chord_d * len(prog)
    mx = Mix(dur)
    for i, ch in enumerate(prog):
        mx.put(pad(ch[1:], chord_d + 4, rng, 0.2, attack=3.5, release=4), i * chord_d, rng.uniform(-0.2, 0.2), 0.45)
        mx.put(drone([ch[0]], chord_d + 3, rng, 0.15), i * chord_d, 0, 0.4)
    # toque de difuntos: campana grave, lejana, cada dos acordes
    for i in range(0, len(prog), 2):
        mx.put(lp(bell(38, 7.0, rng, 0.45), 1800), i * chord_d + 0.5, -0.5, 0.35)
    # viola: lamento que baja, y más tarde intenta subir y vuelve
    lament = [(69, 3.0), (67, 1.5), (65, 1.5), (64, 3.0), (62, 4.5), (None, 1.5), (65, 2.0), (64, 1.0), (62, 1.0), (61, 4.5)]
    rise = [(62, 2.0), (64, 1.0), (65, 2.0), (67, 1.5), (69, 3.0), (70, 2.0), (69, 5.0)]
    mx.put(viol(lament, rng), 1 * chord_d + 1.0, 0.2, 0.5)
    mx.put(viol(rise, rng), 5 * chord_d + 0.5, 0.2, 0.45)
    # laúd suelto: alguna nota que cae sola
    for k in range(9):
        m = int(rng.choice([50, 53, 57, 60, 62, 65]))
        mx.put(pluck(m, 3.0, rng, 0.35, body=1.1), rng.uniform(0, dur), rng.uniform(-0.6, 0.0), 0.3)
    return finish(mx.out(0.9, 3200, 0.42, 51))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]
    for name, fn in (('mus_bosque', bosque), ('mus_marisma', marisma), ('mus_cenizal', cenizal2), ('mus_capilla', capilla)):
        if only and name not in only:
            continue
        x = fn()
        write_ogg(f'{OUT}/{name}.ogg', x, 6)
        print(name, round(len(x) / SR, 1), 's')
