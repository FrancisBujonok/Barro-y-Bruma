"""Voz de criatura, segunda versión: menos "sintetizador", más garganta.
Lo que cambia respecto de enemigos.voice():
- La fuente es un tren de pulsos glotales de verdad (forma asimétrica tipo LF), período por período, con
  jitter y shimmer ciclo a ciclo, y tramos de voz quebrada (fry): pulsos lentos e irregulares, como un quejido.
- El aire sale en ráfagas al ritmo de los pulsos (aspiración pulsada), no como ruido parejo.
- Cinco formantes con anchos de banda reales que derivan solos, más una antiresonancia nasal.
- Saliva y crujidos sueltos, una pizca de saturación de garganta y una sala chica y cercana.
"""
import numpy as np
from synth import SR, lp, hp, bp, svf_bandpass, smooth_noise, soft_clip, simple_reverb

# formantes (F1..F5, Hz) y anchos de banda de vocales "abiertas" de garganta
FV = {
    'u': (300, 750, 2300, 3300, 4100),
    'o': (450, 850, 2450, 3300, 4100),
    'a': (720, 1150, 2500, 3400, 4200),
    'e': (500, 1650, 2450, 3400, 4200),
    'ah': (560, 950, 2350, 3250, 4000),
    'hh': (650, 1250, 2500, 3400, 4300),     # aire, casi sin voz
}
BW = (90, 120, 160, 220, 280)


def _curve(points, n):
    ts = np.array([p[0] for p in points])
    vs = np.array([p[1] for p in points], float)
    return np.interp(np.linspace(0, 1, n), ts, vs)


def glottal_pulse(L, open_q=0.6, skew=0.75):
    """One glottal flow derivative period (Rosenberg-ish, asymmetric), length L samples."""
    t = np.arange(L) / L
    to = open_q
    tp = to * skew
    g = np.where(t < tp, 0.5 * (1 - np.cos(np.pi * t / tp)),
                 np.where(t < to, np.cos(np.pi * (t - tp) / (2 * (to - tp))), 0.0))
    return np.diff(np.concatenate([[0.0], g]))


def source(d, f0pts, rng, jitter=0.02, shimmer=0.12, fry=0.0, fry_f0=48.0, breath=0.3, tight=0.6):
    """Glottal pulse train with per-cycle jitter/shimmer; fry: 0..1 how much of the time it breaks into creak."""
    n = int(d * SR)
    f0 = _curve(f0pts, n)
    fry_curve = np.clip(smooth_noise(d, 1.6, rng) * 1.6 - (1.0 - fry) * 1.2, 0, 1) if fry > 0 else np.zeros(n)
    y = np.zeros(n)
    asp_gate = np.zeros(n)
    i = 0
    amp_prev = 1.0
    while i < n - 2:
        fr = fry_curve[i]
        f = f0[i] * (1 - fr) + fry_f0 * fr * rng.uniform(0.7, 1.4)
        f *= 1 + rng.normal(0, jitter + 0.08 * fr)
        L = int(SR / max(30.0, f))
        if i + L >= n:
            break
        amp = amp_prev * 0.5 + 0.5 * (1 + rng.normal(0, shimmer + 0.25 * fr))
        amp_prev = amp
        oq = tight + rng.uniform(-0.05, 0.05) - 0.15 * fr
        p = glottal_pulse(L, np.clip(oq, 0.3, 0.85), 0.72)
        y[i:i + L] += p * amp * L / 100.0
        # aspiration burst on the closing phase of each cycle
        c = int(L * np.clip(oq, 0.3, 0.85))
        e = min(n, i + L)
        asp_gate[i + c - min(c, L // 4):e] = np.maximum(asp_gate[i + c - min(c, L // 4):e], amp)
        i += L
    asp = bp(rng.standard_normal(n), 400, 4500) * lp(asp_gate, 400)
    steady = bp(rng.standard_normal(n), 250, 3500) * 0.3
    y = y / (np.max(np.abs(y)) + 1e-9)
    return y + (asp * 0.6 + steady) * breath


def tract(src, d, vowels, rng, drift=0.04, nasal=0.3, q_scale=1.0):
    """Five drifting formants (parallel), a nasal notch, vowel path through time."""
    n = len(src)
    vk = np.linspace(0, len(vowels) - 1, n)
    out = np.zeros(n)
    gains = (1.0, 0.7, 0.35, 0.22, 0.12)
    for k in range(5):
        fv = np.array([FV[v][k] for v in vowels], float)
        fc = np.interp(vk, np.arange(len(vowels)), fv) * (1 + drift * (smooth_noise(d, 2.5, rng) - 0.5) + drift * 0.4 * (smooth_noise(d, 9.0, rng) - 0.5))
        q = fc / BW[k] * q_scale
        out += svf_bandpass(src, fc, float(np.median(q))) * gains[k]
    if nasal > 0:
        notch = svf_bandpass(out, 1100.0, 3.0)
        out = out - notch * nasal
    return out


def wet(d, rng, rate=6.0, level=0.15):
    """Saliva clicks and small crackles."""
    n = int(d * SR)
    x = np.zeros(n)
    t = 0.0
    while t < d:
        p = int(t * SR)
        L = int(rng.uniform(0.002, 0.008) * SR)
        if p + L < n:
            x[p:p + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1)
        t += rng.exponential(1.0 / rate)
    return hp(bp(x, 1500, 7000), 900) * level


def creature(d, f0pts, vowels, rng, jitter=0.025, shimmer=0.15, fry=0.4, fry_f0=45.0, breath=0.35,
             tight=0.6, drift=0.09, nasal=0.25, grit=1.4, saliva=0.12, room=0.12, sub=0.0,
             attack=0.02, release=0.2, rcurve=1.0, chest=0.5):
    src = source(d, f0pts, rng, jitter, shimmer, fry, fry_f0, breath, tight)
    if sub > 0:      # period doubling: a second, lower throat
        n = len(src)
        ph = np.cumsum(_curve(f0pts, n) * 0.5) / SR
        src = src * (1 + sub * np.sign(np.sin(2 * np.pi * ph)) * 0.5)
    y = tract(src, d, vowels, rng, drift, nasal)
    y = y / (np.max(np.abs(y)) + 1e-9)
    # chest: the body of the voice, low down
    from synth import peak
    y = y + peak(y, 180, 2.0) * chest
    y = y / (np.max(np.abs(y)) + 1e-9)
    y = soft_clip(y * grit, 1.3)
    y += wet(d, rng, 7, saliva)
    # the envelope goes on the dry sound, before the room, so the tail is only reverb
    n = len(y)
    e = np.ones(n)
    A, R = int(attack * SR), min(n, int(release * SR))
    if A:
        e[:A] = np.linspace(0, 1, A)
    if R:
        e[-R:] *= np.linspace(1, 0, R) ** rcurve
    y = lp(y * e, 5200, 2)
    # close mic in a small space: a touch of early reflections
    if room > 0:
        y = simple_reverb(np.concatenate([y, np.zeros(int(0.25 * SR))]), 0.25, 5000, room, int(rng.integers(1, 999)))[:len(y) + int(0.2 * SR)]
    return y
