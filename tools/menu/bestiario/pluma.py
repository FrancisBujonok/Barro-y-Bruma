"""Barro y Bruma - la mano del iluminador (claude/habilidades.md).

Dibuja como se hacian los bestiarios de los siglos XII y XIII, en el mismo orden:
  1. el dibujo a pluma, en tinta parda;            (Hoja.boc: lo que se ve de una nota sin aprender)
  2. el fondo y el marco;
  3. el color, primero el tono medio y despues el oscuro, a pinceladas;
  4. los hilos blancos, y al final el perfil en negro.   (Hoja.pin: la nota aprendida)
La pluma es de punta ancha y se sostiene inclinada: el trazo engorda o afina segun para donde va. Nada se rellena
parejo ni termina justo en la linea.

Todo son curvas en pixeles de la hoja (205 x 212), dibujadas ocho veces mas grandes y achicadas a la paleta.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

W, H, S = 205, 212, 8
PAL = dict(k0='141210', k1='2a2420', k2='3d332b', k3='594a3c', k4='7a6650', k5='9c8a70', g6='3f3e3b', g7='6e6c66',
           g8='9a968c', g9='c4bfb2', s0='2f3436', s1='4f5a5c', s2='7d8584', r0='3e1a18', r1='6b2a24', r2='8f4a36',
           p0='b08a6a', p1='d2ac88', bo='e6e2d4', v0='2c2738', v1='5b5170', m0='4e4b34', m1='6f6a45')
NOM = list(PAL)


def rgb(n):
    if not isinstance(n, str):
        return tuple(n)
    h = PAL[n]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mez(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _lab(c):
    c = np.asarray(c, np.float64) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    x = c @ m.T / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


_PL = _lab(np.array([rgb(n) for n in NOM]))


def a_paleta(img):
    """(h, w, 3) -> indices de la paleta, por cercania en Lab."""
    L = _lab(img)
    d = ((L[:, :, None, :] - _PL[None, None]) ** 2 * np.array([1.0, 1.25, 1.25])).sum(-1)
    return d.argmin(-1)


# ------------------------------------------------------------------------------------------------ curvas

def curva(pts, cerrada=False, n=16):
    """Catmull-Rom (centripeta aproximada). Un tercer valor en el punto lo hace esquina."""
    P = [(p[0], p[1]) for p in pts]
    esq = [len(p) > 2 for p in pts]
    N = len(P)
    if N == 2 and not cerrada:
        return [(P[0][0] + (P[1][0] - P[0][0]) * k / n, P[0][1] + (P[1][1] - P[0][1]) * k / n) for k in range(n + 1)]
    out = []
    for i in range(N if cerrada else N - 1):
        a, b = i, (i + 1) % N
        p1, p2 = P[a], P[b]
        p0 = P[(a - 1) % N] if (cerrada or a > 0) else p1
        p3 = P[(b + 1) % N] if (cerrada or b < N - 1) else p2
        if esq[a]:
            p0 = p1
        if esq[b]:
            p3 = p2
        d1 = math.dist(p1, p2) or 1
        t1 = [(p2[c] - p0[c]) / ((math.dist(p0, p1) + d1) or 1) * d1 for c in (0, 1)]
        t2 = [(p3[c] - p1[c]) / ((math.dist(p2, p3) + d1) or 1) * d1 for c in (0, 1)]
        for k in range(n):
            t = k / n
            h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
            out.append(tuple(h00 * p1[c] + h10 * t1[c] + h01 * p2[c] + h11 * t2[c] for c in (0, 1)))
    if not cerrada:
        out.append(P[-1])
    return out


def pareja(p, paso):
    """Los puntos de una linea, a distancia pareja."""
    p = np.asarray(p, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    if d[-1] < 1e-6:
        return p[:1]
    s = np.linspace(0, d[-1], max(2, int(d[-1] / paso) + 1))
    return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)


def normales(p):
    t = np.gradient(p, axis=0) if len(p) > 1 else np.zeros_like(p)
    l = np.hypot(t[:, 0], t[:, 1])[:, None] + 1e-9
    t = t / l
    return np.stack([-t[:, 1], t[:, 0]], 1)


def miembro(pts, anchos, n=14):
    """Contorno de algo largo, por su linea del medio y su ancho en cada punto."""
    c = pareja(curva(pts, False, n), 0.6)
    w = np.interp(np.linspace(0, len(anchos) - 1, len(c)), range(len(anchos)), anchos) / 2
    N = normales(c)
    a, b = c + N * w[:, None], c - N * w[:, None]
    return [tuple(q) for q in a] + [tuple(q) for q in b[::-1]]


def elipse(cx, cy, rx, ry, giro=0, n=36):
    g = math.radians(giro)
    return [(cx + rx * math.cos(a) * math.cos(g) - ry * math.sin(a) * math.sin(g),
             cy + rx * math.cos(a) * math.sin(g) + ry * math.sin(a) * math.cos(g))
            for a in (2 * math.pi * k / n for k in range(n))]


class Hoja:
    def __init__(self, semilla=1):
        self.r = random.Random(semilla)
        self.nr = np.random.default_rng(semilla)
        self.pin = np.zeros((H * S, W * S, 4), np.float32)      # pintada: color por alfa, alfa
        self.boc = np.zeros((H * S, W * S, 4), np.float32)      # boceto
        self.zona = np.zeros((H * S, W * S), np.uint8)
        self.z = 0
        self.solo = None                                         # si no es None, no se pinta afuera
        self.T = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)                  # x' = a x + b y + c, y' = d x + e y + f
        self.grano = self._ruido(3.2) * .7 + self._ruido(14) * .3  # manchas del pigmento
        self.fibra = self._ruido(1.6, 5)                         # vetas de pincel

    def _ruido(self, esc, esc_x=None):
        esc_x = esc_x or esc
        g = self.nr.standard_normal((int(H / esc) + 4, int(W / esc_x) + 4))
        z = nd.zoom(g, (H * S / (g.shape[0] - 3), W * S / (g.shape[1] - 3)), order=1)[:H * S, :W * S]
        return (z / (z.std() + 1e-6)).astype(np.float32)

    # -- lugar de una figura: se dibuja en sus coordenadas y se apoya en la hoja
    class _Pos:
        def __init__(self, h, t): self.h, self.t = h, t
        def __enter__(self): self.v, self.h.T = self.h.T, self.t
        def __exit__(self, *a): self.h.T = self.v

    def en(self, x, y, esc=1.0, giro=0.0, ox=0.0, oy=0.0, espejo=False):
        """(ox, oy) de la figura cae en (x, y) de la hoja."""
        g = math.radians(giro)
        sx = -esc if espejo else esc
        a, b, d, e = sx * math.cos(g), -esc * math.sin(g), sx * math.sin(g), esc * math.cos(g)
        A, B, C, D, E, F = self.T
        t = (a, b, x - a * ox - b * oy, d, e, y - d * ox - e * oy)
        return Hoja._Pos(self, (A * t[0] + B * t[3], A * t[1] + B * t[4], A * t[2] + B * t[5] + C,
                                D * t[0] + E * t[3], D * t[1] + E * t[4], D * t[2] + E * t[5] + F))

    def P(self, pts):
        a, b, c, d, e, f = self.T
        return [(a * p[0] + b * p[1] + c, d * p[0] + e * p[1] + f) + tuple(p[2:]) for p in pts]

    # -- mascaras
    def _caja(self, xs, ys, m=3):
        x0, x1 = max(0, int(min(xs) * S) - m), min(W * S, int(max(xs) * S) + m + 1)
        y0, y1 = max(0, int(min(ys) * S) - m), min(H * S, int(max(ys) * S) + m + 1)
        return x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)

    def _masc(self, polis):
        """polis en pixeles de hoja -> (recorte, mascara)"""
        xs = [p[0] for q in polis for p in q]; ys = [p[1] for q in polis for p in q]
        x0, y0, x1, y1 = self._caja(xs, ys)
        im = Image.new('1', (x1 - x0, y1 - y0))
        d = ImageDraw.Draw(im)
        for q in polis:
            if len(q) > 2:
                d.polygon([(x * S - x0, y * S - y0) for x, y in q], fill=1)
        return (slice(y0, y1), slice(x0, x1)), np.asarray(im)

    def adentro_de(self, pts):
        """with L.adentro_de(poligono): nada se sale de ahi."""
        h = self
        class R:
            def __enter__(s):
                s.v = h.solo; r, m = h._masc([[p[:2] for p in h.P(pts)]]); q = np.zeros((H * S, W * S), bool); q[r] = m
                h.solo = q if s.v is None else q & s.v
            def __exit__(s, *a): h.solo = s.v
        return R()

    def _zona(self, rec, m):
        self.zona[rec][m if self.solo is None else m & self.solo[rec]] = self.z

    def _tapa(self, capa, rec, m, col, alfa=1.0):
        c = capa[rec]
        if self.solo is not None:
            m = m & self.solo[rec]
        a = (m * alfa).astype(np.float32)[..., None] if np.isscalar(alfa) else (m * alfa)[..., None].astype(np.float32)
        col = np.asarray(col, np.float32)
        c[..., :3] = c[..., :3] * (1 - a) + col * a
        c[..., 3:] = c[..., 3:] * (1 - a) + a

    # -- pinceles
    def mancha(self, pts, color, claro=None, oscuro=None, suelto=0.5, corre=(0.35, 0.25), papel=True, cerrada=True, recta=False, veta=1.0):
        """La aguada de una pieza. Tapa lo de atras; no llega pareja al borde y el pigmento queda manchado."""
        q = self.P(pts)
        base = curva(q, cerrada) if not recta else [p[:2] for p in q]
        rec, m = self._masc([base])
        self._zona(rec, m)
        if papel:                                       # en la hoja sin pintar la figura queda en pergamino
            self._tapa(self.boc, rec, m, rgb('p1'))
        if color is None:
            if papel:
                self._tapa(self.pin, rec, m, rgb('p1'))
            return rec, m
        if papel:
            self._tapa(self.pin, rec, m, rgb('p1'))
        p = pareja(base + [base[0]], 1.2)
        n = normales(p)
        k = np.convolve(self.nr.standard_normal(len(p) + 8), np.ones(5) / 5, 'same')[4:4 + len(p)] * suelto
        p2 = p + n * k[:, None] + np.array(corre)
        rec2, m2 = self._masc([[tuple(x) for x in p2]])
        b = np.array(rgb(color), np.float32)
        g, f = self.grano[rec2], self.fibra[rec2]
        t = np.zeros(m2.shape + (3,), np.float32) + b
        cl = np.array(rgb(claro) if isinstance(claro, str) else (claro or mez(color, 'p1', .35)), np.float32)
        os_ = np.array(rgb(oscuro) if isinstance(oscuro, str) else (oscuro or mez(color, 'k1', .3)), np.float32)
        u = np.clip((g + f * .5 - .7) / .5, 0, 1)[..., None] * .9 * veta
        v = np.clip((-g - f * .4 - .9) / .5, 0, 1)[..., None] * .8 * veta
        t = t * (1 - u) + cl * u
        t = t * (1 - v) + os_ * v
        self._tapa(self.pin, rec2, m2, t)
        return rec, m

    def _cinta(self, p, w):
        """Un trazo de ancho variable: p (n, 2) y w (n) en pixeles de hoja."""
        x0, y0, x1, y1 = self._caja(p[:, 0], p[:, 1], int(w.max() * S) + 4)
        im = Image.new('1', (x1 - x0, y1 - y0))
        d = ImageDraw.Draw(im)
        n = normales(p) * (w / 2)[:, None]
        a, b = (p + n) * S - (x0, y0), (p - n) * S - (x0, y0)
        for i in range(len(p) - 1):
            d.polygon([tuple(a[i]), tuple(a[i + 1]), tuple(b[i + 1]), tuple(b[i])], fill=1)
        c = p * S - (x0, y0)
        for (x, y), r in zip(c[::2], (w * S / 2)[::2]):
            if r > 1:
                d.ellipse([x - r, y - r, x + r, y + r], fill=1)
        return (slice(y0, y1), slice(x0, x1)), np.asarray(im)

    def pluma(self, pts, w=0.95, color='k1', cerrada=False, puntas=0.35, tiembla=0.16, capa='las dos', boceto='k3', nib=40,
              alfa=1.0, recta=False, solo=None, zona=True):
        """Un trazo de pluma. w en pixeles de hoja, no de la figura."""
        q = self.P(pts)
        c = curva(q, cerrada) if not recta else [p[:2] for p in q]
        if cerrada:
            c = c + [c[0]]
        p = pareja(c, 0.45)
        n = len(p)
        if n < 2:
            return
        N = normales(p)
        ang = np.degrees(np.arctan2(N[:, 0], -N[:, 1]))
        an = 0.62 + 0.62 * np.abs(np.sin(np.radians(ang + nib)))       # la punta ancha, inclinada
        pul = np.convolve(self.nr.standard_normal(n + 40), np.ones(21) / 21, 'same')[20:20 + n] * 2.2
        tem = np.convolve(self.nr.standard_normal(n + 40), np.ones(13) / 13, 'same')[20:20 + n] * 3.2 * tiembla
        ww = w * an * (1 + 0.16 * pul)
        if not cerrada and puntas < 1:
            k = min(n // 2, max(2, int(3.2 / 0.45)))
            r = np.ones(n)
            r[:k] = np.linspace(puntas, 1, k); r[-k:] = np.linspace(1, puntas, k)
            ww = ww * r
        p = p + N * tem[:, None]
        rec, m = self._cinta(p, np.clip(ww, .12, None))
        if solo is not None:
            m = m & solo[rec]
        if zona:
            self._zona(rec, m)
        if capa in ('las dos', 'pin'):
            self._tapa(self.pin, rec, m, rgb(color) if isinstance(color, str) else color, alfa)
        if capa in ('las dos', 'boc'):
            self._tapa(self.boc, rec, m, rgb(boceto), .9)

    def blanco(self, pts, w=0.6, alfa=.95, color='bo', **k):
        """Los hilos de blanco de plomo: solo en lo pintado."""
        self.pluma(pts, w, color, capa='pin', alfa=alfa, tiembla=.1, **k)

    def adentro(self, pts, d, desde=0.0, hasta=1.0, cerrada=True):
        """Una linea paralela al contorno, d pixeles hacia adentro (en coordenadas de la figura)."""
        p = pareja(curva(pts, cerrada) + ([tuple(pts[0][:2])] if cerrada else []), 0.8)
        x, y = p[:, 0], p[:, 1]
        area = (x[:-1] * y[1:] - x[1:] * y[:-1]).sum()
        n = normales(p) * (1 if area > 0 else -1)
        e = math.hypot(self.T[0], self.T[3])
        q = p + n * d / e
        a, b = int(len(q) * desde), int(len(q) * hasta)
        r = np.concatenate([q[a:], q[:b]]) if b <= a else q[a:b]
        return [tuple(v) for v in r[::3]]

    def pelos(self, m, dirf, n, largo, w=.45, color='k1', capa='pin', curvo=.25, alfa=.85, lejos=1.6, boceto='k4'):
        """Pinceladas cortas dentro de una mascara (rec, m). dirf: grados o funcion (x, y) en la hoja; largo en px."""
        rec, mm = m
        ys, xs = np.nonzero(mm)
        if len(xs) == 0:
            return
        T, self.T = self.T, (1., 0., 0., 0., 1., 0.)
        solo = np.zeros((H * S, W * S), bool); solo[rec] = mm
        hechos = []
        for _ in range(n * 6):
            if len(hechos) >= n:
                break
            i = self.r.randrange(len(xs))
            x, y = (xs[i] + rec[1].start) / S, (ys[i] + rec[0].start) / S
            if any((x - a) ** 2 + (y - b) ** 2 < lejos ** 2 for a, b in hechos):
                continue
            hechos.append((x, y))
            g = math.radians((dirf(x, y) if callable(dirf) else dirf) + self.r.uniform(-9, 9))
            L = self.r.uniform(*largo)
            dx, dy = math.cos(g) * L, -math.sin(g) * L
            cv = self.r.uniform(-curvo, curvo) * L
            self.pluma([(x, y), (x + dx * .5 - dy / L * cv, y + dy * .5 + dx / L * cv), (x + dx, y + dy)], w, color, puntas=.2,
                       tiembla=0, capa=capa, alfa=alfa, solo=solo, boceto=boceto, zona=False)
        self.T = T

    def sombra(self, pts, m, ancho=4.0, color='k1', paso=1.1, largo=(2.5, 4.5), ang=35, lado=(0.3, 1.0), w=.42, alfa=.75):
        """El tono oscuro: rayitas que nacen del borde de la sombra y entran en la figura, como con pincel seco."""
        q = curva(self.P(pts), True)
        p = pareja(q + [q[0]], paso)
        x, y = p[:, 0], p[:, 1]
        area = (x[:-1] * y[1:] - x[1:] * y[:-1]).sum()
        n = normales(p) * (1 if area > 0 else -1)
        rec, mm = m
        solo = np.zeros((H * S, W * S), bool); solo[rec] = mm
        l = math.hypot(*lado)
        T, self.T = self.T, (1., 0., 0., 0., 1., 0.)
        for (px, py), (nx, ny) in zip(p, n):
            k = -(nx * lado[0] + ny * lado[1]) / l
            if k < .25 or self.r.random() < .12:
                continue
            L = self.r.uniform(*largo) * (.5 + .7 * k)
            g = math.atan2(ny, nx) + math.radians(ang + self.r.uniform(-12, 12))
            x1, y1 = px + math.cos(g) * L, py + math.sin(g) * L
            self.pluma([(px, py), ((px + x1) / 2 + .3, (py + y1) / 2), (x1, y1)], w, color, puntas=.25, tiembla=0, capa='pin', alfa=alfa,
                       solo=solo, zona=False)
        self.T = T

    # -- salida
    def _baja(self, capa, nitidez=.55):
        a = capa.reshape(H, S, W, S, 4).mean((1, 3))
        al = a[..., 3]
        papel = np.array(rgb('p1'), np.float32)
        c = a[..., :3] + papel * (1 - al[..., None])
        c = np.clip(c + nitidez * (c - nd.gaussian_filter(c, (.9, .9, 0))), 0, 255)
        i = a_paleta(c)
        nada = al < .10
        return i, nada | ((i == NOM.index('p1')) & (al < .55))

    def zonas(self):
        z = self.zona.reshape(H, S, W, S).transpose(0, 2, 1, 3).reshape(H, W, S * S)
        out = np.zeros((H, W), np.uint8)
        for y in range(H):
            for x in range(W):
                b = np.bincount(z[y, x])
                if len(b) > 1:
                    b = b * 1.0; b[0] *= .6
                out[y, x] = b.argmax()
        return out

    def imagenes(self):
        r = []
        for capa in (self.pin, self.boc):
            i, nada = self._baja(capa)
            a = np.zeros((H, W, 4), np.uint8)
            a[..., :3] = np.array([rgb(n) for n in NOM], np.uint8)[i]
            a[..., 3] = np.where(nada, 0, 255)
            r.append(a)
        return r[0], r[1], self.zonas()


LEJOS = dict(k0='k3', k1='k3', k2='k4', k3='k4', k4='k5', k5='p0', g6='k4', g7='k5', g8='p0')


def como_se_ve(pin, boc, zon, sabe=None, puede=()):
    """La lamina sobre el papel, como la muestra el juego."""
    rr = random.Random(3)
    a = np.zeros((H, W, 3), np.uint8); a[:] = rgb('p1')
    for _ in range(W * H // 97):
        a[rr.randrange(H), rr.randrange(W)] = rgb('p0'); a[rr.randrange(H), rr.randrange(W)] = rgb('k5')
    inv = {rgb(k): rgb(v) for k, v in LEJOS.items()}
    for y in range(H):
        for x in range(W):
            z = zon[y, x]
            if z == 0 or sabe is None or z in sabe:
                if pin[y, x, 3]: a[y, x] = pin[y, x, :3]
            elif boc[y, x, 3]:
                c = tuple(int(v) for v in boc[y, x, :3])
                a[y, x] = c if z in puede else inv.get(c, c)
    return Image.fromarray(a)


def muestra(hoja, ruta, esc=4):
    """Tres copias al lado: todo aprendido, nada aprendido y la mitad."""
    p, b, z = hoja.imagenes()
    v = [como_se_ve(p, b, z), como_se_ve(p, b, z, (), (1,)), como_se_ve(p, b, z, (1, 2, 4, 6, 8), (3, 5, 7))]
    im = Image.new('RGB', (W * 3 + 12, H), rgb('k1'))
    for k, i in enumerate(v):
        im.paste(i, (k * (W + 6), 0))
    im.resize((im.width * esc, im.height * esc), 0).save(ruta)
