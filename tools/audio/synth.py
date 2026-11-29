"""Biblioteca de síntesis de Barro y Bruma (numpy + scipy, salida .ogg con ffmpeg)."""
import os
import subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
RNG = np.random.default_rng(1234)


def seed(s):
    global RNG
    RNG = np.random.default_rng(s)


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


# ---------- ruido ----------
def white(dur):
    return RNG.standard_normal(int(dur * SR))


def pink(dur):
    n = int(dur * SR)
    w = RNG.standard_normal(n)
    # filtro de Paul Kellet (aproximación de 1/f)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w) * 8


def brown(dur):
    w = RNG.standard_normal(int(dur * SR))
    x = signal.lfilter([1], [1, -0.995], w)
    return x / (np.std(x) + 1e-9)


def smooth_noise(dur, rate_hz, rng=None):
    """Ruido lento suave (0..1) para LFO aleatorio, con todo el rango usado."""
    r = rng or RNG
    n = int(dur * SR)
    k = max(4, int(dur * rate_hz) + 3)
    pts = r.random(k)
    pts = (pts - pts.min()) / (pts.max() - pts.min() + 1e-9)
    return _cubic(pts, n)


def _cubic(pts, n):
    from scipy.interpolate import CubicSpline
    xs = np.linspace(0, n, len(pts))
    y = CubicSpline(xs, pts)(np.arange(n))
    return np.clip(y, 0, 1)


# ---------- filtros ----------
def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def peak(x, f, q):
    b, a = signal.iirpeak(f, q, fs=SR)
    return signal.lfilter(b, a, x)


def svf_bandpass(x, fc, q):
    """Pasabanda de estado variable con frecuencia variable por muestra (fc array)."""
    fc = np.broadcast_to(fc, x.shape)
    y = np.zeros_like(x)
    low = band = 0.0
    damp = 1.0 / q
    f = 2 * np.sin(np.pi * np.clip(fc, 20, SR / 6) / SR)
    for i in range(len(x)):
        high = x[i] - low - damp * band
        band += f[i] * high
        low += f[i] * band
        y[i] = band
    return y


def svf_lowpass(x, fc, q=0.707):
    fc = np.broadcast_to(fc, x.shape)
    y = np.zeros_like(x)
    low = band = 0.0
    damp = 1.0 / q
    f = 2 * np.sin(np.pi * np.clip(fc, 20, SR / 6) / SR)
    for i in range(len(x)):
        high = x[i] - low - damp * band
        band += f[i] * high
        low += f[i] * band
        y[i] = low
    return y


# ---------- envolventes ----------
def env_ad(n, attack, decay, curve=4.0):
    a = int(attack * SR)
    d = n - a
    e = np.ones(n)
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    e[a:] = np.exp(-curve * np.linspace(0, 1, d)) if d > 0 else 1
    return e


def fade(x, fin=0.005, fout=0.01):
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


# ---------- osciladores ----------
def osc_additive(freq, dur, harmonics, phase_jitter=True, vib=None):
    """freq: escalar o array por muestra. harmonics: lista de amplitudes."""
    n = int(dur * SR)
    f = np.broadcast_to(np.asarray(freq, float), (n,)).copy()
    if vib is not None:
        f = f * vib
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros(n)
    for k, amp in enumerate(harmonics, 1):
        if amp == 0:
            continue
        if np.max(f) * k > SR / 2 - 500:
            break
        off = RNG.random() * 2 * np.pi if phase_jitter else 0
        y += amp * np.sin(k * ph + off)
    return y


def saw_harm(nh, rolloff=1.0):
    return [1.0 / (k ** rolloff) for k in range(1, nh + 1)]


def pulse_harm(nh, duty=0.25):
    return [abs(np.sin(np.pi * k * duty)) / k for k in range(1, nh + 1)]


def note(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------- dinámica y efectos ----------
def bitcrush(x, bits=12, hold=1):
    q = 2 ** (bits - 1)
    y = np.round(x * q) / q
    if hold > 1:
        y = np.repeat(y[::hold], hold)[:len(x)]
    return y


def soft_clip(x, drive=1.5):
    return np.tanh(x * drive) / np.tanh(drive)


def simple_reverb(x, room=0.6, damp=4000, wet=0.3, seed_=7):
    """Reverb barata por convolución con ruido decreciente."""
    r = np.random.default_rng(seed_)
    dur = 0.4 + room * 2.2
    n = int(dur * SR)
    ir = r.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir = lp(ir, damp)
    ir[:int(0.012 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    w = signal.fftconvolve(x, ir)[:len(x)]
    return x * (1 - wet) + w * wet * 1.2


def loopify(x, xfade):
    """x dura L+xfade; devuelve L muestras que encajan sin salto (potencia constante)."""
    X = int(xfade * SR)
    L = len(x) - X
    out = x[:L].copy()
    t = np.linspace(0, np.pi / 2, X)
    out[:X] = x[:X] * np.sin(t) + x[L:L + X] * np.cos(t)
    return out


def normalize(x, peak_db=-1.0):
    p = np.max(np.abs(x)) + 1e-12
    return x / p * 10 ** (peak_db / 20)


def norm_rms(x, rms_db=-20.0, peak_db=-1.0):
    r = np.sqrt(np.mean(x ** 2)) + 1e-12
    y = x / r * 10 ** (rms_db / 20)
    p = np.max(np.abs(y))
    lim = 10 ** (peak_db / 20)
    if p > lim:
        y = y / p * lim
    return y


def stereo(l, r=None):
    if r is None:
        r = l
    return np.stack([l, r], axis=1)


def write_ogg(path, x, quality=5):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path[:-4] + '.tmp.wav'
    data = np.clip(x, -1, 1)
    wavfile.write(tmp, SR, (data * 32767).astype(np.int16))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp,
                    '-c:a', 'libvorbis', '-q:a', str(quality), path], check=True)
    os.remove(tmp)
    return path
