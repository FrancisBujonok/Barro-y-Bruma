"""Música del Rey Sapo (la excepción al silencio tipo Souls). Mi frigio, 84 negras por minuto, 4/4.
   mus_jefe_sapo         base en loop (32 compases, ~91 s): tambores de marco, bordón, un bajo que "croa"
                         (mi-fa, el semitono del frigio), coro grave y una campana cada 8 compases
   mus_jefe_sapo_furia   capa que se suma en la segunda mitad de la vida del sapo: tambores más densos,
                         huesos que sacuden, trémolo de viola arriba y el coro abierto en "a". Mismo largo:
                         suena en sincronía con la base
   mus_jefe_sapo_fin     al morir: un golpe, el coro que se abre a mi mayor y se apaga (~10 s)
Uso: python jefe.py  (salen en out/Musica/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from musica import Mix, pad, choir, bell, drone, viol, adsr, finish

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Musica')
BPM = 84
BEAT = 60.0 / BPM
BAR = 4 * BEAT
BARS = 32
TOTAL = BARS * BAR

# progresión por compás (frigio): mi - fa - mi - re, dos veces; después do - re - mi - fa (sube la tensión)
CHORDS = ([[40, 47, 52], [41, 48, 53], [40, 47, 52], [38, 45, 50]] * 2 +
          [[36, 43, 48], [38, 45, 50], [40, 47, 52], [41, 48, 53]] * 2)    # 16 cambios de 2 compases


# ------------------------------------------------------------------------------------------- percusión
def drum(rng, big=1.0, pitch=55.0, dur=1.0):
    """Tambor de marco grave: un seno que cae de tono y el parche."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = pitch * (1 + 0.8 * np.exp(-t * 25))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (4.5 / big))
    skin = lp(rng.standard_normal(n), 1800) * np.exp(-t * 40) * 0.5
    slap = bp(rng.standard_normal(n), 900, 4000) * np.exp(-t * 90) * 0.25
    return soft_clip((body + skin + slap) * big, 1.4) * 0.8


def rattle(rng, dur=0.12):
    """Huesos y caparazones que se sacuden."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    clicks = np.zeros(n)
    for _ in range(rng.integers(5, 10)):
        p = int(rng.uniform(0, dur * 0.7) * SR)
        L = int(0.006 * SR)
        if p + L < n:
            clicks[p:p + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (0.0015 * SR))
    return bp(clicks, 1200, 6000) * np.exp(-t * 12) * 0.5


def croak_bass(m, dur, rng):
    """El bajo que croa: sierra grave por una resonancia que baja de golpe (como la garganta del sapo)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = note(m)
    y = osc_additive(f * (1 + 0.01 * np.exp(-t * 30)), dur, saw_harm(40, 0.9))
    fc = 260 + 900 * np.exp(-t * 14)
    out = np.zeros(n)
    # resonance sweep in blocks (svf with a moving cutoff)
    blk = 256
    for i in range(0, n, blk):
        seg = y[max(0, i - 512):i + blk]
        out[i:i + blk] = svf_bandpass(seg, float(fc[min(i, n - 1)]), 6.0)[-len(y[i:i + blk]):]
    out = out * 1.6 + lp(y, 180) * 0.6
    return soft_clip(out * adsr(n, 0.005, 0.1, 0.7, 0.08), 1.6) * 0.6


# ------------------------------------------------------------------------------------------- piezas
def base(seed_=601):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    mix = Mix(TOTAL)
    # bordón continuo en mi y si (circular por el Mix: se pone a partir de 0 y da la vuelta)
    dr = drone([28, 35, 40], TOTAL, rng, 0.3)
    mix.put(dr * 0.5, 0.0, 0.0)
    # tambores: bum . . bum-bum . bum . (en corcheas), con acento en el 1
    pattern = [(0, 1.0), (3, 0.6), (4, 0.75), (6, 0.55)]          # posiciones en corcheas
    for b in range(BARS):
        for pos, amp in pattern:
            t = b * BAR + pos * BEAT / 2
            mix.put(drum(rng, amp, 52 if pos == 0 else 60), t, rng.uniform(-0.1, 0.1), 0.9)
    # bajo que croa: mi mi fa mi | en corcheas con silencios, sigue la progresión
    for c in range(len(CHORDS)):
        root = CHORDS[c][0] - 12 + 12        # a la octava del bajo (mi1-fa1...)
        root = CHORDS[c][0]
        for bb in range(2):
            t0 = (c * 2 + bb) * BAR
            seq = [(0, 0), (1, 0), (3, 1), (4, 0), (6, 0), (7, 1)]
            for pos, up in seq:
                m = root + (1 if up and root % 12 == 4 else (2 if up else 0))   # el semitono mi-fa
                mix.put(croak_bass(m - 12, BEAT * 0.45, rng), t0 + pos * BEAT / 2, -0.15, 0.55)
    # coro grave en "u" / "o", cada acorde dos compases
    for c, ch in enumerate(CHORDS):
        mix.put(choir([m + 12 for m in ch], 2 * BAR + 1.5, rng, 'u' if c % 2 else 'o', attack=1.2, release=1.4),
                c * 2 * BAR, rng.uniform(-0.3, 0.3), 0.45)
    # campana grave cada 8 compases
    for b in range(0, BARS, 8):
        mix.put(bell(40, 7.0, rng, 0.5), b * BAR, 0.25, 0.5)
    out = mix.out(0.85, 3000, 0.25, 31)
    return finish(out, -3)


def furia(seed_=602):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    mix = Mix(TOTAL)
    # tambores agudos en semicorcheas sueltas y golpes dobles al final de cada compás
    for b in range(BARS):
        for s in range(16):
            if rng.random() < (0.55 if s % 4 else 0.85):
                t = b * BAR + s * BEAT / 4
                mix.put(drum(rng, 0.35 + 0.25 * (s % 4 == 0), 95, 0.35), t, rng.uniform(-0.5, 0.5), 0.5)
            if s % 2 == 1 and rng.random() < 0.6:
                mix.put(rattle(rng), b * BAR + s * BEAT / 4, rng.uniform(-0.7, 0.7), 0.6)
        mix.put(drum(rng, 1.1, 48, 1.2), b * BAR + 3.5 * BEAT, 0, 0.8)
    # trémolo de viola arriba: la nota de arriba del acorde, cortada en semicorcheas
    for c, ch in enumerate(CHORDS):
        top = ch[2] + 12
        seq = [(top, BEAT / 4)] * 32
        v = viol(seq, rng, vib=0.0)
        mix.put(v * 0.5, c * 2 * BAR, 0.35, 0.6)
        v2 = viol([(top + 7 if top % 12 != 5 else top + 6, BEAT / 4)] * 32, rng, vib=0.0)
        mix.put(v2 * 0.5, c * 2 * BAR, -0.35, 0.45)
    # coro abierto en "a" una octava arriba
    for c, ch in enumerate(CHORDS):
        mix.put(choir([m + 24 for m in ch], 2 * BAR + 1.0, rng, 'a', attack=0.6, release=1.0), c * 2 * BAR, 0.0, 0.4)
    out = mix.out(0.8, 3500, 0.22, 41)
    return finish(out, -4)


def fin(seed_=603, dur=11.0):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    n = int(dur * SR)
    y = np.zeros(n)

    def add(ev, t, g=1.0):
        p = int(t * SR)
        e = min(n, p + len(ev))
        y[p:e] += ev[:e - p] * g

    add(drum(rng, 1.4, 44, 3.0), 0.0, 1.0)
    add(drum(rng, 0.9, 60, 1.5), 0.0, 0.5)
    # el coro abre: mi menor sostenido... y se resuelve a mi mayor (la tercera sube)
    add(choir([52, 59, 64], 3.0, rng, 'o', attack=0.15, release=1.5), 0.05, 0.6)
    add(choir([52, 59, 64, 68], 8.0, rng, 'a', attack=1.2, release=5.0), 2.4, 0.7)
    add(bell(40, 9.0, rng, 0.5), 2.4, 0.6)
    add(drone([28, 35], 9.0, rng, 0.2) * adsr(int(9.0 * SR), 1.5, 0.5, 1.0, 5.0), 2.0, 0.5)
    y *= np.clip((dur - np.arange(n) / SR) / 1.0, 0, 1)
    l = simple_reverb(y, 0.92, 3000, 0.35, 51)
    r = simple_reverb(y, 0.92, 3000, 0.35, 52)
    m = stereo(l, r)
    m = bitcrush(m / np.max(np.abs(m)), 13)
    return normalize(m, -3)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    write_ogg(f'{OUT}/mus_jefe_sapo.ogg', base())
    write_ogg(f'{OUT}/mus_jefe_sapo_furia.ogg', furia())
    write_ogg(f'{OUT}/mus_jefe_sapo_fin.ogg', fin())
    print('loop %.1f s' % TOTAL)
