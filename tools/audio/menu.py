"""Menú de inicio de Barro y Bruma (capítulo 1): zanfona en re eólico, en loop, y el frenado de la rueda.
   mus_menu_cap1        loop de unos 2 minutos: bordones, trompeta que late con la manivela y la melodía
   mus_menu_cap1_freno  la manivela se suelta: la rueda se frena, el tono cae y se apaga (al elegir Nueva partida)
Uso: python menu.py  (salen en out/Musica/)"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from musica import Mix, pluck, adsr, finish

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Musica')

BEAT = 0.6                  # negra; compás de 3/4 = 1,8 s
BAR = 3 * BEAT

# ------------------------------------------------------------------------------------------- partitura
# (midi, tiempos); 0 = silencio. Re eólico: re mi fa sol la sib do.
A1 = [(62, 1), (65, 1), (67, 1), (69, 2), (67, 1), (65, 1), (64, 1), (62, 1), (64, 3),
      (65, 1), (67, 1), (69, 1), (72, 1), (70, 1), (69, 1), (67, 1), (65, 1), (64, 1), (62, 3)]
A2 = [(62, 1), (65, 1), (67, 1), (69, 1), (70, 1), (67, 1), (65, 1), (64, 1), (62, 1), (64, 2), (60, 1),
      (65, 1), (67, 1), (69, 1), (72, 1), (70, 1), (69, 1), (67, 1), (64, 1), (60, 1), (62, 3)]
B1 = [(69, 2), (72, 1), (74, 2), (72, 1), (70, 1), (69, 1), (67, 1), (69, 3),
      (65, 2), (67, 1), (69, 1), (67, 1), (65, 1), (64, 2), (60, 1), (62, 3)]
B2 = [(74, 2), (72, 1), (74, 1), (76, 1), (77, 1), (76, 1), (74, 1), (72, 1), (74, 3),
      (70, 2), (69, 1), (67, 1), (65, 1), (64, 1), (65, 1), (64, 1), (60, 1), (62, 3)]

# forma: (sección, compases); None = solo bordón (y arpa en el puente)
FORM = [('intro', 4), (A1, 8), (A2, 8), (B1, 8), (A1, 8), ('puente', 8), (B2, 8), (A2, 8), ('cola', 4)]


def melody_track(form):
    """Lista de notas (t, dur, midi) y tramos con trompeta (t0, t1)."""
    notes, buzz, harp = [], [], []
    t = 0.0
    for sec, bars in form:
        L = bars * BAR
        if isinstance(sec, list):
            tt = t
            for m, b in sec:
                if m:
                    notes.append((tt, b * BEAT, m))
                tt += b * BEAT
            buzz.append((t, t + L))
        elif sec == 'puente':
            harp.append((t, t + L))
        t += L
    return notes, buzz, harp, t


# ------------------------------------------------------------------------------------------- instrumentos
def wood_body(x):
    """Caja de la zanfona: formantes de madera."""
    return peak(x, 520, 3) * 1.4 + peak(x, 1450, 4) + peak(x, 2600, 5) * 0.55 + x * 0.15


def wheel_noise(n, rng, amt=1.0):
    """Roce de la rueda con resina: un soplo áspero que acompaña a las cuerdas."""
    return bp(rng.standard_normal(n), 900, 4200, 2) * 0.035 * amt


def drones(dur, rng, wheel=None):
    """Bordones re2, la2, re3. wheel: velocidad de la rueda por muestra (1 = normal) para el frenado."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.0025 * np.sin(2 * np.pi * 4.7 * t) + 0.0015 * (smooth_noise(dur, 0.4, rng) - 0.5)
    w = np.ones(n) if wheel is None else wheel
    pitch = vib * (0.94 + 0.06 * w)                     # al frenarse la rueda el tono cae un poco
    d1 = osc_additive(note(38) * pitch, dur, saw_harm(40, 1.05))
    d2 = osc_additive(note(45) * pitch * 1.0006, dur, saw_harm(30, 1.1))
    d3 = osc_additive(note(50) * pitch * 0.9996, dur, saw_harm(24, 1.2))
    y = wood_body(d1 + 0.75 * d2 + 0.45 * d3)
    y = y * 0.5 + wheel_noise(n, rng) * w
    return y


def chien(dur, segments, rng):
    """Trompeta (chien): el puente suelto que zumba con cada golpe de muñeca en la manivela.
    Golpes en 1 y 3 del compás, el primero más fuerte, con un poco de vaivén."""
    n = int(dur * SR)
    gate = np.zeros(n)
    for t0, t1 in segments:
        t = t0
        k = 0
        while t < t1 - 0.05:
            for beat, amp in ((0, 1.0), (2, 0.6)):
                tb = t + beat * BEAT + (0.025 if beat else 0) + rng.uniform(-0.01, 0.01)
                p = int(tb * SR)
                L = int(0.22 * SR)
                if p + L > n:
                    continue
                e = np.exp(-np.arange(L) / (0.07 * SR)) * amp * rng.uniform(0.85, 1.0)
                gate[p:p + L] = np.maximum(gate[p:p + L], e)
            t += BAR
            k += 1
    gate = lp(gate, 60)
    buzz = osc_additive(note(50), dur, pulse_harm(60, 0.1))
    buzz = bp(buzz, 450, 3000, 3) + hp(rng.standard_normal(n), 2500) * 0.05
    return buzz * gate * 0.4


def chanterelle(notes, dur, rng):
    """Cuerdas de melodía, tocadas con las teclas: sierra brillante en la caja, con golpe de tecla."""
    n = int(dur * SR)
    f = np.zeros(n)
    g = np.zeros(n)
    last = note(62)
    for t0, d, m in notes:
        p, e = int(t0 * SR), min(n, int((t0 + d) * SR))
        f[p:e] = note(m)
        L = e - p
        env = np.ones(L)
        a = int(0.012 * SR)
        r = min(L // 3, int(0.06 * SR))
        env[:a] = np.linspace(0.3, 1, a)                 # la tecla corta la cuerda que ya sonaba
        env[-r:] = np.linspace(1, 0.55, r)
        g[p:e] = env
    # entre notas la cuerda sigue en la última altura (legato de zanfona)
    for i in range(n):
        if f[i] == 0:
            f[i] = last
        else:
            last = f[i]
    f = lp(f, 140)                                       # deslizamiento cortito entre teclas
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.4 * t)
    y = osc_additive(f * vib, dur, saw_harm(26, 1.0)) + 0.6 * osc_additive(f * vib * 1.0015, dur, saw_harm(26, 1.0))
    y = wood_body(y)
    # golpecitos de las teclas
    clicks = np.zeros(n)
    for t0, d, m in notes:
        p = int(t0 * SR)
        L = int(0.01 * SR)
        if p + L < n:
            clicks[p:p + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (0.002 * SR))
    y = y * lp(g, 80) * 0.5 + bp(clicks, 1500, 5000, 2) * 0.06
    return lp(y, 6000, 3)


# ------------------------------------------------------------------------------------------- piezas
def menu_loop(seed_=401):
    rng = np.random.default_rng(seed_)
    seed(seed_)
    notes, buzz, harp_segs, total = melody_track(FORM)
    X = 4.0                                              # cruce del bordón al cerrar el loop
    mix = Mix(total)
    # bordones (continuos, cerrados con cruce)
    dr = drones(total + X, rng)
    dr = loopify(dr, X)
    mix.put(dr * 0.55, 0.0, -0.1)
    mix.put(dr * 0.5, 0.013, 0.15)                      # un poco de ancho
    # trompeta y melodía, en el mismo buffer circular
    ch = chien(total, buzz, rng)
    mix.put(ch, 0.0, 0.05)
    mel = chanterelle(notes, total, rng)
    mix.put(mel * 0.9, 0.0, 0.1)
    # puente: arpa grave y suelta sobre el bordón (sin trompeta), como si el zanfonero descansara la muñeca
    arp = [50, 57, 62, 65, 69, 65, 62, 57]
    for t0, t1 in harp_segs:
        t = t0
        k = 0
        while t < t1 - 0.5:
            m = arp[k % len(arp)] + (-12 if k % 8 == 0 else 0)
            mix.put(pluck(m, 3.5, rng, 0.45), t + rng.uniform(-0.02, 0.02), rng.uniform(-0.4, 0.4), 0.55)
            t += BEAT * (2 if k % 4 == 3 else 1)
            k += 1
    # el bordón respira más bajo en el puente y en la intro
    out = mix.out(0.8, 3200, 0.3, 11)
    return finish(out, -3), total


def menu_stop(seed_=402, dur=5.0):
    """La manivela se suelta: la rueda se frena en unos 3 s; el tono cae, la trompeta da los últimos golpes
    más espaciados y queda la caja resonando."""
    rng = np.random.default_rng(seed_)
    seed(seed_)
    n = int(dur * SR)
    t = np.arange(n) / SR
    stop_t = 3.0
    wheel = np.clip(1 - (t / stop_t) ** 1.6, 0, 1)        # velocidad de la rueda
    y = drones(dur, rng, wheel) * wheel ** 0.7
    # el fondo del bordón cae más (la cuerda pierde el arco)
    y = y * (0.6 + 0.4 * wheel)
    # últimos golpes de trompeta, cada vez más lejos uno de otro
    buzz = osc_additive(note(50) * (0.94 + 0.06 * wheel), dur, pulse_harm(60, 0.1))
    buzz = bp(buzz, 450, 3000, 3)
    gate = np.zeros(n)
    tb, gap, amp = 0.0, BEAT, 1.0
    while tb < stop_t and amp > 0.1:
        p = int(tb * SR)
        L = int(0.25 * SR)
        if p + L < n:
            gate[p:p + L] = np.maximum(gate[p:p + L], np.exp(-np.arange(L) / (0.07 * SR)) * amp)
        tb += gap
        gap *= 1.35
        amp *= 0.72
    y = y + buzz * lp(gate, 60) * 0.4
    # la caja sigue sonando un instante (resonancia de madera)
    ring = wood_body(osc_additive(note(38), dur, saw_harm(10, 1.6))) * np.exp(-np.clip(t - 2.4, 0, None) * 1.6) * np.clip((t - 1.6) / 0.8, 0, 1) * 0.12
    y = y + lp(ring, 1200)
    y *= np.clip((dur - t) / 0.4, 0, 1)
    l = simple_reverb(y, 0.8, 3200, 0.3, 21)
    r = simple_reverb(y, 0.8, 3200, 0.3, 22)
    m = stereo(l, r)
    m = bitcrush(m / np.max(np.abs(m)), 13)
    return normalize(m, -4)


if __name__ == '__main__':
    loop, total = menu_loop()
    write_ogg(f'{OUT}/mus_menu_cap1.ogg', loop)
    write_ogg(f'{OUT}/mus_menu_cap1_freno.ogg', menu_stop())
    print('loop %.1f s' % total)
