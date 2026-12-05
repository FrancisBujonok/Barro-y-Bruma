"""Voces de diálogo de Barro y Bruma: el "bip" de 8/16 bits que acompaña al texto (no son palabras).
Cada voz es un golpe corto; el juego le cambia la altura en cada letra para que suene a habla.
   ui_voz_grave   pulso ancho, grave y firme (guardia, leñador)
   ui_voz_ronca   grave con aire y un temblor (el cochero, herido)
   ui_voz_media   pulso al 25 %, voz común (superviviente y el resto)
   ui_voz_aguda   pulso fino y agudo con un vibrato de vieja (la curandera)
   ui_voz_sorda   triángulo apagado y nasal, como detrás de una máscara (el médico de la peste)
Uso: python voces.py  (salen en out/Interfaz/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Interfaz')


def pulse(f, n, duty):
    """Naive pulse with a tiny bit of anti-click: these are chip voices, the steps are wanted."""
    ph = np.cumsum(f / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0)


def tri(f, n):
    ph = np.cumsum(f / SR) % 1.0
    return 4 * np.abs(ph - 0.5) - 1


def blip(f0, dur=0.055, duty=0.25, wave='pulse', glide=-0.06, vib=0.0, breath=0.0, lp_hz=6000, seed_=1):
    """One syllable: a short pitched hit with a quick drop in pitch, square-ish envelope (chip style)."""
    rng = np.random.default_rng(seed_)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + glide * t / dur)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 9.0 * t))
    y = pulse(f, n, duty) if wave == 'pulse' else tri(f, n)
    if breath:
        y = y * (1 - breath) + bp(rng.standard_normal(n), 800, 3500, 2) * breath * 2.5
    env = np.ones(n)
    a, r = int(0.003 * SR), int(0.018 * SR)
    env[:a] = np.linspace(0, 1, a)
    env[-r:] = np.linspace(1, 0, r)
    env *= np.linspace(1.0, 0.75, n)                     # a little decay inside the syllable
    y = lp(y * env, lp_hz)
    y = bitcrush(y / (np.max(np.abs(y)) + 1e-9), 8, hold=2)    # 8 bits, a touch of sample hold
    y[-int(0.006 * SR):] *= np.linspace(1, 0, int(0.006 * SR))
    return normalize(y, -6)


VOICES = {
    'ui_voz_grave': dict(f0=150, duty=0.5, lp_hz=2600, glide=-0.05),
    'ui_voz_ronca': dict(f0=140, duty=0.4, lp_hz=2400, glide=-0.08, vib=0.02, breath=0.35),
    'ui_voz_media': dict(f0=250, duty=0.25, lp_hz=5000, glide=-0.06),
    'ui_voz_aguda': dict(f0=420, duty=0.125, lp_hz=6500, glide=-0.04, vib=0.035, dur=0.05),
    'ui_voz_sorda': dict(f0=210, wave='tri', lp_hz=1300, glide=-0.03, breath=0.15),
}


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k, (name, p) in enumerate(VOICES.items()):
        write_ogg(f'{OUT}/{name}.ogg', blip(seed_=50 + k, **p))
    # a strip to listen to: each voice "says" a line (pitch per letter, like the game does)
    line = 'No deberias estar aqui, forastero'
    steps = [0, 3, 5, 7, 10]
    strip = []
    for name, p in VOICES.items():
        b = blip(**p)
        seq = np.zeros(int(2.2 * SR))
        pos = 0
        count = 0
        for ch in line:
            pos += int(SR / 38)
            if ch == ' ' or ch == ',':
                continue
            count += 1
            if count % 2:
                continue
            semis = steps[ord(ch.lower()) % 5] - 3
            rate = 2 ** (semis / 12)
            idx = np.arange(0, len(b) - 1, rate)
            s = np.interp(idx, np.arange(len(b)), b)
            e = min(len(seq), pos + len(s))
            seq[pos:e] += s[:e - pos] * 0.8
        strip.append(seq)
        strip.append(np.zeros(int(0.4 * SR)))
    write_ogg(f'{OUT}/muestra_voces.ogg', normalize(np.concatenate(strip), -3))
    print('ok')
