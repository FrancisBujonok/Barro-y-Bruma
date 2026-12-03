"""Sonidos del mundo y de la interfaz de Barro y Bruma: puertas, muebles, fuego, caldero, molino, descanso, morral, cuaderno."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *
from efectos import buf, add, ndecay, thump, modal, metal_ring, rattle, swish, done

OUT_M = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Mundo')
OUT_I = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'Interfaz')


def R(s):
    rng = np.random.default_rng(s)
    seed(int(rng.integers(1, 1 << 30)))
    return rng


# ------------------------------------------------------------------------------- piezas
def creak(rng, d, rate0, rate1, res=(320, 720, 1500), level=1.0):
    """Crujido de madera: fricción a saltos (pulsos con período que se mueve) por resonancias de tabla."""
    n = int(d * SR)
    t = np.linspace(0, 1, n)
    rate = rate0 + (rate1 - rate0) * t
    rate = rate * (1 + 0.25 * (smooth_noise(d, 8, rng) - 0.5))
    ph = np.cumsum(rate) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float) * rng.uniform(0.5, 1.0, n)
    y = sum(peak(pulses, f * rng.uniform(0.95, 1.05), 14 + 3 * i) * (1.0 / (1 + i * 0.6)) for i, f in enumerate(res))
    return y * np.sin(np.pi * t) ** 0.5 * level


def wood_hit(rng, f0=130, heavy=1.0, d=0.5):
    x = modal([f0 * rng.uniform(0.95, 1.05), f0 * 2.1, f0 * 4.3, f0 * 7.2], [1, 0.6, 0.35, 0.15],
              [0.09 * heavy, 0.06, 0.035, 0.02], d, rng)
    x += thump(f0 * 0.8, f0 * 0.35, d, 9 / heavy) * 0.8
    x += np.concatenate([ndecay(0.02, 8, rng, 800, 6000) * 0.6, np.zeros(int(d * SR) - int(0.02 * SR))])
    return x


def latch(rng, f=2300, level=0.4):
    return modal([f, f * 1.7], [1, 0.4], [0.015, 0.01], 0.05, rng) * level + np.concatenate(
        [ndecay(0.006, 7, rng, 2000, 8000) * level, np.zeros(int(0.05 * SR) - int(0.006 * SR))])


def rummage(rng, d, lo=1200, hi=7000, density=25, clink=0.0):
    """Revolver: roces de tela y cosas que se mueven, con algún tintineo."""
    x = bp(white(d), lo, hi) * (0.3 + 0.7 * smooth_noise(d, 6, rng) ** 2) * 0.25
    t = 0.0
    while t < d:
        add(x, ndecay(rng.uniform(0.01, 0.04), 7, rng, lo * 0.6, hi) * rng.uniform(0.1, 0.4), t)
        if clink > 0 and rng.random() < clink:
            add(x, metal_ring(rng.uniform(2200, 4200), 0.15, rng, 0.05, 0.6) * 0.15, t)
        t += rng.exponential(1.0 / density)
    return x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 0.4


def glass(rng, f, level=0.2):
    return modal([f, f * 2.32, f * 4.25], [1, 0.5, 0.25], [0.18, 0.1, 0.05], 0.3, rng, 0.01) * level


# =============================================================================== puertas y muebles
def puerta_abrir(v):
    rng = R(20000 + v)
    d = 0.9
    x = buf(d)
    add(x, latch(rng, 2300, 0.15), 0)
    c = creak(rng, 0.75, rng.uniform(40, 60), rng.uniform(90, 140), (280, 650, 1400))
    add(x, soft_clip(c / (np.max(np.abs(c)) + 1e-9) * 4.0, 1.0) * 0.6, 0.08)    # comprimido: el crujido se oye entero
    return norm_rms(bitcrush(fade(x, 0.001, 0.05) / np.max(np.abs(x)), 12), -20, -4)


def puerta_cerrar(v):
    rng = R(20100 + v)
    d = 0.7
    x = buf(d)
    add(x, creak(rng, 0.3, rng.uniform(100, 130), 60, (300, 700, 1500)) * 0.35, 0)
    add(x, wood_hit(rng, rng.uniform(110, 140), 1.2, 0.4) * 0.9, 0.28)
    add(x, latch(rng, 2000, 0.5), 0.3)
    return done(x, -3, tail=0.05)


def puerta_golpe(v):
    rng = R(20200 + v)
    d = 0.7
    x = wood_hit(rng, rng.uniform(95, 120), 1.6, d) * 1.4
    x += rattle(d, 7, 0.01, 0.25, rng, 0.12)                # candado y flejes que bailan
    return done(soft_clip(x, 1.3), -2, tail=0.08)


def puerta_rompe():
    rng = R(20300)
    d = 1.8
    x = buf(d)
    add(x, wood_hit(rng, 90, 2.0, 0.7) * 1.6, 0)
    for _ in range(40):                                      # astillas
        add(x, ndecay(rng.uniform(0.005, 0.02), 7, rng, 1500, 8000) * rng.uniform(0.1, 0.5), abs(rng.normal(0.05, 0.08)))
    for k in range(5):                                       # tablas que caen
        add(x, wood_hit(rng, rng.uniform(140, 260), 0.8, 0.3) * rng.uniform(0.3, 0.6), rng.uniform(0.25, 1.1))
    add(x, rattle(d, 6, 0.05, 0.5, rng, 0.15), 0)
    return done(soft_clip(x, 1.4), -1.5, tail=0.2)


def trampilla():
    rng = R(20400)
    d = 1.3
    x = buf(d)
    add(x, creak(rng, 0.6, 35, 70, (220, 520, 1200)) * 0.6, 0)
    add(x, wood_hit(rng, 100, 1.5, 0.6) * 1.0, 0.62)
    add(x, lp(white(0.4), 1500) * env_ad(int(0.4 * SR), 0.01, 0.4, 8) * 0.2, 0.65)   # polvo
    return done(x, -3, tail=0.1)


def armario():
    """El armario de la sala oculta se corre: arrastre pesado con trabas y crujidos (1,4 s)."""
    rng = R(20500)
    d = 1.9
    n = int(1.45 * SR)
    t = np.linspace(0, 1, n)
    stick = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(18 + 10 * smooth_noise(1.45, 3, rng)) / SR))
    scrape = bp(white(1.45), 150, 1600) * lp(stick, 60) * np.sin(np.pi * t) ** 0.4 * 0.9
    scrape += lp(brown(1.45), 200) * np.sin(np.pi * t) * 0.6
    x = buf(d)
    add(x, scrape, 0.05)
    add(x, creak(rng, 0.5, 30, 50, (200, 480, 1100)) * 0.5, 0.0)
    add(x, creak(rng, 0.4, 50, 25, (240, 560, 1300)) * 0.4, 0.8)
    add(x, wood_hit(rng, 80, 2.0, 0.5) * 0.9, 1.45)
    return done(x, -2, tail=0.15)


def registrar(kind, v):
    rng = R(20600 + v + 31 * ['cofre', 'armario', 'madera', 'estante', 'mimbre', 'tela'].index(kind))
    d = 1.3
    x = buf(d)
    if kind == 'cofre':                                      # tapa que cruje y golpea atrás, y revolver
        add(x, latch(rng, 1800, 0.5), 0)
        add(x, creak(rng, 0.45, 60, 120, (350, 800, 1700)) * 0.35, 0.05)
        add(x, wood_hit(rng, 160, 0.8, 0.3) * 0.5, 0.48)
        add(x, rummage(rng, 0.7, clink=0.15), 0.55)
    elif kind == 'armario':                                  # dos puertitas y ropa
        add(x, creak(rng, 0.35, 90, 150, (400, 900, 1900)) * 0.3, 0)
        add(x, creak(rng, 0.3, 110, 160, (420, 950, 2000)) * 0.25, 0.2)
        add(x, rummage(rng, 0.8, 900, 5000, 18), 0.45)
    elif kind == 'madera':                                   # barril o cajón: tapa de madera y adentro
        add(x, wood_hit(rng, rng.uniform(150, 200), 0.7, 0.3) * 0.6, 0)
        add(x, wood_hit(rng, rng.uniform(200, 260), 0.6, 0.25) * 0.4, 0.18)
        add(x, rummage(rng, 0.8, 900, 6000, 22, 0.05), 0.35)
    elif kind == 'estante':                                  # frascos y vasijas que tintinean
        t = 0.0
        for k in range(int(rng.integers(5, 8))):
            add(x, glass(rng, rng.uniform(1400, 2600), rng.uniform(0.15, 0.3)), t)
            t += rng.uniform(0.08, 0.2)
        add(x, rummage(rng, 0.6, 1500, 7000, 15) * 0.6, 0.2)
    elif kind == 'mimbre':                                   # canasto: crujido seco de mimbre
        cr = buf(0.9)
        for _ in range(60):
            add(cr, ndecay(rng.uniform(0.003, 0.01), 7, rng, 2000, 9000) * rng.uniform(0.1, 0.4), rng.uniform(0, 0.85))
        add(x, cr, 0.05)
        add(x, rummage(rng, 0.7, 1200, 6000, 15) * 0.5, 0.3)
    else:                                                    # tela: morral, alforjas, cadáver, ofrendas
        add(x, rummage(rng, 1.1, 600, 5000, 30, 0.08), 0.0)
    return done(x, -4, tail=0.08)


def recoger(v):
    rng = R(20700 + v)
    d = 0.6
    x = rummage(rng, 0.4, 800, 6000, 25, 0.0)
    x = np.concatenate([x, np.zeros(int(0.2 * SR))])
    add(x, glass(rng, 2100, 0.2), 0.25)
    return done(x, -5, tail=0.05)


def descanso():
    """Descansar junto al fuego: el fuego toma aire, un acorde suave y tibio."""
    rng = R(20800)
    d = 3.2
    t = t_axis(d)
    x = np.zeros(len(t))
    whoosh = svf_bandpass(white(1.2), 200 + 900 * np.sin(np.pi * np.linspace(0, 1, int(1.2 * SR))), 2)
    add(x, lp(whoosh, 2500) * np.sin(np.pi * np.linspace(0, 1, int(1.2 * SR))) ** 1.5 * 0.5, 0)
    for i, m in enumerate([50, 57, 62, 66]):                 # re mayor abierto: el único descanso tibio
        f = note(m)
        tone = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
        x += tone * np.exp(-np.maximum(t - 0.4 - i * 0.12, 0) / 1.1) * np.clip((t - 0.4 - i * 0.12) / 0.05, 0, 1) * 0.12
    x = simple_reverb(x, 0.9, 4000, 0.4, 9)
    return done(x, -6, tail=0.5)


# =============================================================================== loops con posición
def fuego(dur=12.0):
    rng = R(21000)
    bus_l = np.zeros(int(dur * SR))
    xf = 2.0
    T = dur + xf
    roar = lp(brown(T), 220) * (0.6 + 0.4 * smooth_noise(T, 1.5, rng)) * 0.6
    hiss = bp(white(T), 1500, 5000) * (0.3 + 0.7 * smooth_noise(T, 2.5, rng)) * 0.06
    bed = loopify(roar + hiss, xf)
    n = len(bus_l)
    # chasquidos: muchos chicos, algunos grandes (la leña que estalla)
    for _ in range(int(dur * 14)):
        big = rng.random() < 0.08
        L = int(rng.uniform(0.002, 0.012 if not big else 0.03) * SR)
        ev = rng.standard_normal(L) * np.exp(-np.linspace(0, 7, L)) * (rng.uniform(0.6, 1.2) if big else rng.uniform(0.1, 0.45))
        ev = hp(ev, 900 if not big else 500)
        p = int(rng.uniform(0, dur) * SR)
        idx = (p + np.arange(L)) % n
        np.add.at(bus_l, idx, ev)
    x = bed + bus_l
    return normalize(bitcrush(x / np.max(np.abs(x)), 13), -4)


def caldero(dur=10.0):
    rng = R(21100)
    n = int(dur * SR)
    out = np.zeros(n)
    xf = 2.0
    simmer = loopify(lp(brown(dur + xf), 300) * 0.25 + bp(white(dur + xf), 400, 1800) * 0.04, xf)
    out += simmer
    for _ in range(int(dur * 9)):
        d = rng.uniform(0.03, 0.12)
        f = rng.uniform(140, 520)
        L = int(d * SR)
        ev = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * rng.uniform(1.6, 2.8), L)) / SR) * np.exp(-np.linspace(0, 5, L))
        ev *= rng.uniform(0.2, 0.7)
        p = int(rng.uniform(0, dur) * SR)
        idx = (p + np.arange(L)) % n
        np.add.at(out, idx, ev)
    for _ in range(int(dur * 0.8)):                          # burbuja grande que revienta: blop
        L = int(0.15 * SR)
        f = rng.uniform(90, 140)
        ev = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 2.2, L)) / SR) * np.exp(-np.linspace(0, 4, L)) * 0.9
        ev += np.concatenate([np.zeros(L - int(0.02 * SR)), ndecay(0.02, 7, rng, 1000, 5000) * 0.4])
        p = int(rng.uniform(0, dur) * SR)
        idx = (p + np.arange(L)) % n
        np.add.at(out, idx, ev)
    return normalize(bitcrush(out / np.max(np.abs(out)), 13), -4)


def molino():
    """Rueda hidráulica: 14 grados por segundo, 12 paletas -> una paleta cada 2,14 s. Loop de media vuelta (6 paletas)."""
    rng = R(21200)
    paddle = 360.0 / 12 / 14.0
    dur = paddle * 6
    n = int(dur * SR)
    xf = 2.0
    T = dur + xf
    flow = lp(brown(T), 500) * 0.4 + bp(white(T), 600, 3500) * (0.5 + 0.5 * smooth_noise(T, 1, rng)) * 0.12
    out = loopify(flow, xf)
    n = len(out)
    for k in range(6):
        t0 = k * paddle
        # la paleta entra al agua: chapoteo
        L = int(0.5 * SR)
        sp = bp(rng.standard_normal(L), 400, 4000) * env_ad(L, 0.01, 0.5, 6) * 0.7
        sp += lp(rng.standard_normal(L), 400) * env_ad(L, 0.01, 0.5, 8) * 0.6
        idx = (int(t0 * SR) + np.arange(L)) % n
        np.add.at(out, idx, sp)
        # el agua que cae de la paleta que sube
        for _ in range(8):
            Ld = int(rng.uniform(0.02, 0.05) * SR)
            f = rng.uniform(700, 1600)
            dr = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.7, Ld)) / SR) * np.exp(-np.linspace(0, 6, Ld)) * rng.uniform(0.05, 0.15)
            idx = (int((t0 + rng.uniform(0.6, 1.9)) * SR) + np.arange(Ld)) % n
            np.add.at(out, idx, dr)
    # el eje que gime y los engranajes de madera que golpean
    for k in range(3):
        c = creak(rng, 1.4, 20, 30, (160, 380, 900)) * 0.35
        idx = (int((k * dur / 3 + 0.4) * SR) + np.arange(len(c))) % n
        np.add.at(out, idx, c)
    for k in range(12):
        h = wood_hit(rng, rng.uniform(170, 210), 0.5, 0.15) * 0.12
        idx = (int((k * dur / 12) * SR) + np.arange(len(h))) % n
        np.add.at(out, idx, h)
    return normalize(bitcrush(out / np.max(np.abs(out)), 13), -4)


# =============================================================================== interfaz
def ui(kind, v=0):
    rng = R(22000 + v + 53 * UI_KINDS.index(kind))
    if kind == 'morral_abrir':                               # solapa de cuero y hebilla
        x = buf(0.5)
        add(x, rummage(rng, 0.3, 500, 4000, 30) * 1.2, 0)
        add(x, metal_ring(2600, 0.15, rng, 0.06, 0.6) * 0.25, 0.22)
        add(x, thump(180, 90, 0.12, 12) * 0.4, 0.05)
    elif kind == 'morral_cerrar':
        x = buf(0.45)
        add(x, rummage(rng, 0.22, 500, 4000, 30) * 1.0, 0)
        add(x, thump(150, 80, 0.15, 10) * 0.6, 0.2)
        add(x, metal_ring(2300, 0.12, rng, 0.05, 0.5) * 0.2, 0.22)
    elif kind == 'libro_abrir':                              # cuaderno, cuerpo y ropa: tapa y hojas
        x = buf(0.6)
        add(x, thump(140, 70, 0.2, 9) * 0.7, 0)
        add(x, lp(white(0.15), 1500) * env_ad(int(0.15 * SR), 0.002, 0.15, 10) * 0.4, 0)
        add(x, swish(0.35, 1500, 4500, 2000, 1.5, rng) * 0.5, 0.08)
    elif kind == 'libro_cerrar':
        x = buf(0.45)
        add(x, swish(0.2, 2500, 4000, 1500, 1.5, rng) * 0.4, 0)
        add(x, thump(130, 60, 0.25, 8) * 0.9 + 0, 0.15)
        add(x, lp(white(0.1), 1200) * env_ad(int(0.1 * SR), 0.002, 0.1, 9) * 0.5, 0.15)
    elif kind == 'pagina':
        x = swish(0.3, 1200, rng.uniform(4000, 5500), 1800, 1.4, rng) * 0.8
        x = np.concatenate([x, np.zeros(int(0.1 * SR))])
        add(x, ndecay(0.01, 7, rng, 2000, 7000) * 0.3, 0.25)
    elif kind == 'cursor':                                   # tic de madera, muy corto
        x = modal([rng.uniform(1700, 1900), 3900], [1, 0.3], [0.012, 0.006], 0.05, rng) * 0.6
        add(x, ndecay(0.003, 7, rng, 2000, 8000) * 0.3, 0)
    elif kind == 'confirmar':
        x = buf(0.2)
        add(x, modal([900, 2100, 3700], [1, 0.4, 0.15], [0.03, 0.015, 0.008], 0.2, rng) * 0.7, 0)
        add(x, thump(200, 110, 0.1, 12) * 0.5, 0)
    elif kind == 'botin':                                    # algo encontrado: vidrio y monedas
        x = buf(0.9)
        add(x, rummage(rng, 0.25, 800, 5000, 25) * 0.7, 0)
        for k, f in enumerate([1975, 2637, 2349]):
            add(x, glass(rng, f, 0.25), 0.15 + k * 0.09)
    elif kind == 'nada':                                     # vacío: un golpe hueco
        x = buf(0.5)
        add(x, wood_hit(rng, 160, 0.9, 0.4) * 0.5, 0)
        add(x, rummage(rng, 0.2, 600, 3000, 15) * 0.3, 0.1)
    elif kind == 'no_cabe':                                  # dos golpes sordos que bajan
        x = buf(0.5)
        add(x, thump(170, 120, 0.15, 10) * 0.7, 0)
        add(x, thump(130, 90, 0.2, 9) * 0.7, 0.16)
    elif kind == 'texto':                                    # el texto que se escribe: un pulso suave
        f = rng.uniform(420, 560)
        x = osc_additive(f, 0.04, pulse_harm(8, 0.3)) * env_ad(int(0.04 * SR), 0.002, 0.04, 5) * 0.4
        x = lp(x, 2500)
    elif kind == 'dialogo_abrir':                            # pergamino que se despliega
        x = buf(0.6)
        add(x, swish(0.45, 800, 3000, 1200, 1.2, rng) * 0.5, 0)
        add(x, rummage(rng, 0.4, 1500, 6000, 20) * 0.5, 0.05)
    elif kind == 'dialogo_avanzar':
        x = modal([1200, 2700], [1, 0.3], [0.02, 0.01], 0.08, rng) * 0.5
    elif kind == 'equipar':                                  # hebillas y malla
        x = buf(0.7)
        add(x, rummage(rng, 0.35, 700, 4500, 25) * 0.8, 0)
        add(x, rattle(0.6, 9, 0.05, 0.4, rng, 0.2), 0)
    elif kind == 'uso_venda':                                # tela que se rasga y se enrolla
        x = buf(1.2)
        n = int(0.35 * SR)
        rip = bp(rng.standard_normal(n), 1500, 7000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 60 * np.arange(n) / SR))) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.6
        add(x, rip, 0)
        add(x, rummage(rng, 0.7, 800, 5000, 20) * 0.7, 0.4)
    elif kind == 'uso_unguento':                             # tapa de frasco y crema
        x = buf(0.9)
        add(x, creak(rng, 0.2, 250, 300, (900, 1900, 3500)) * 0.25, 0)
        add(x, glass(rng, 1600, 0.2), 0.22)
        n = int(0.4 * SR)
        add(x, svf_bandpass(rng.standard_normal(n), 400 + 400 * np.sin(np.pi * np.linspace(0, 1, n)), 4) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.3, 0.4)
    elif kind == 'uso_beber':                                # corcho y tragos
        x = buf(1.3)
        add(x, thump(500, 900, 0.04, 6) * 0.5, 0)            # el corcho: pop
        for k in range(3):
            L = int(0.18 * SR)
            f = rng.uniform(180, 260)
            g = np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.8, L)) / SR) * np.exp(-np.linspace(0, 4, L)) * 0.5
            add(x, lp(g, 1500), 0.3 + k * 0.28)
        add(x, glass(rng, 1300, 0.1), 1.1)
    elif kind == 'uso_hierba':                               # hojas secas que se estrujan
        x = buf(0.8)
        for _ in range(70):
            add(x, ndecay(rng.uniform(0.003, 0.012), 7, rng, 1500, 8000) * rng.uniform(0.1, 0.4), rng.uniform(0, 0.6))
    else:
        raise ValueError(kind)
    return done(x, -6 if kind in ('cursor', 'texto') else -4, tail=0.03)


UI_KINDS = ['morral_abrir', 'morral_cerrar', 'libro_abrir', 'libro_cerrar', 'pagina', 'cursor', 'confirmar', 'botin', 'nada',
            'no_cabe', 'texto', 'dialogo_abrir', 'dialogo_avanzar', 'equipar', 'uso_venda', 'uso_unguento', 'uso_beber', 'uso_hierba']


if __name__ == '__main__':
    os.makedirs(OUT_M, exist_ok=True)
    os.makedirs(OUT_I, exist_ok=True)
    M = lambda name, x: write_ogg(f'{OUT_M}/{name}.ogg', x, 5)
    I = lambda name, x: write_ogg(f'{OUT_I}/{name}.ogg', x, 5)
    for v in range(2):
        M(f'sfx_puerta_abrir_{v + 1}', puerta_abrir(v))
        M(f'sfx_puerta_cerrar_{v + 1}', puerta_cerrar(v))
        M(f'sfx_recoger_{v + 1}', recoger(v))
    for v in range(3):
        M(f'sfx_puerta_golpe_{v + 1}', puerta_golpe(v))
    M('sfx_puerta_rompe', puerta_rompe())
    M('sfx_trampilla', trampilla())
    M('sfx_armario', armario())
    for kind in ['cofre', 'armario', 'madera', 'estante', 'mimbre', 'tela']:
        for v in range(2):
            M(f'sfx_registrar_{kind}_{v + 1}', registrar(kind, v))
    M('sfx_descanso', descanso())
    M('loop_fuego', fuego())
    M('loop_caldero', caldero())
    M('loop_molino', molino())
    for k in UI_KINDS:
        n = 3 if k in ('cursor', 'texto', 'pagina') else 1
        for v in range(n):
            I(f'ui_{k}_{v + 1}' if n > 1 else f'ui_{k}', ui(k, v))
    print('ok')
