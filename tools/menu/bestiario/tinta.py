"""Barro y Bruma - tinta y color plano para las laminas del cuaderno (claude/habilidades.md).

Una lamina se dibuja como un grabado viejo: contorno de pluma de un pixel (mas gordo del lado de la sombra), rayado
corto donde no da la luz y una aguada plana corrida un pixel, como las estampas pintadas a mano. Nada de brillos,
degradados ni relieves. Todo son curvas (Catmull-Rom) en pixeles de la hoja, de 205 x 212.

Cada trazo pertenece a una zona: 0 es el paisaje, de 1 en adelante las notas de la rama. El juego dibuja en sepia lo
que todavia no se aprendio y en tinta y color lo aprendido (PixelHudLaminas.cs), por eso se guardan dos imagenes:
  <rama>.png        la lamina toda pintada
  <rama>_zonas.png  R = zona, G = 1 contorno, 2 rayado, 3 aguada, 4 aire bajo tierra
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

W, H = 205, 212
S = 6          # sobremuestreo de las mascaras

PAL = dict(k0='141210', k1='2a2420', k2='3d332b', k3='594a3c', k4='7a6650', k5='9c8a70', g6='3f3e3b', g7='6e6c66',
           g8='9a968c', g9='c4bfb2', s0='2f3436', s1='4f5a5c', s2='7d8584', r0='3e1a18', r1='6b2a24', r2='8f4a36',
           p0='b08a6a', p1='d2ac88', bo='e6e2d4', v0='2c2738', v1='5b5170', m0='4e4b34', m1='6f6a45')
NOM = list(PAL)


def rgb(n):
    h = PAL[n]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------------------------------------- curvas

def curva(pts, cerrada=False, n=14):
    """Catmull-Rom por los puntos. Un punto con un tercer valor es una esquina (la curva se corta ahi)."""
    P = [(p[0], p[1]) for p in pts]
    esq = [len(p) > 2 for p in pts]
    N = len(P)
    out = []
    tramos = N if cerrada else N - 1
    for i in range(tramos):
        a, b = i, (i + 1) % N
        p1, p2 = P[a], P[b]
        p0 = P[(a - 1) % N] if (cerrada or a > 0) else p1
        p3 = P[(b + 1) % N] if (cerrada or b < N - 1) else p2
        if esq[a]:
            p0 = p1
        if esq[b]:
            p3 = p2
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    if not cerrada:
        out.append(P[-1])
    return out


def rama(pts, anchos, n=12, punta=False):
    """El contorno de algo largo (una pata, un asta, una raiz): linea del medio y ancho en cada punto."""
    c = curva(pts, False, n)
    m = len(c)
    ws = np.interp(np.linspace(0, len(anchos) - 1, m), range(len(anchos)), anchos)
    izq, der = [], []
    for i, (x, y) in enumerate(c):
        a = c[max(0, i - 1)]
        b = c[min(m - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = ws[i] / 2
        izq.append((x + nx * w, y + ny * w))
        der.append((x - nx * w, y - ny * w))
    return izq + der[::-1]


def elipse(cx, cy, rx, ry, giro=0, n=40):
    g = math.radians(giro)
    r = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        r.append((cx + x * math.cos(g) - y * math.sin(g), cy + x * math.sin(g) + y * math.cos(g)))
    return r


def camino(poli, cerrada):
    """Los pixeles de una curva, sin escalones dobles (linea de pluma limpia)."""
    px = []
    q = list(poli) + ([poli[0]] if cerrada else [])
    for (x0, y0), (x1, y1) in zip(q, q[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) * 4))
        for k in range(n + 1):
            t = k / n
            p = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t)))
            if not px or px[-1] != p:
                px.append(p)
    i = 1
    while i < len(px) - 1:
        a, b, c = px[i - 1], px[i], px[i + 1]
        if (a[0] == b[0] or a[1] == b[1]) and (c[0] == b[0] or c[1] == b[1]) and a[0] != c[0] and a[1] != c[1]:
            px.pop(i)
        else:
            i += 1
    return px


# ---------------------------------------------------------------------------------------------- lamina

class Lamina:
    def __init__(self, semilla=1):
        self.tinta = np.zeros((H, W), np.uint8)       # 0 nada, 1 contorno, 2 rayado
        self.agua = np.full((H, W), -1, np.int16)     # indice de color de la aguada
        self.zona = np.zeros((H, W), np.uint8)
        self.linea = np.full((H, W), -1, np.int16)    # color propio de un trazo (rojo de rubrica), -1 el comun
        self.rnd = random.Random(semilla)
        self.z = 0

    # -- mascaras
    def mascara(self, poli):
        im = Image.new('L', (W * S, H * S), 0)
        ImageDraw.Draw(im).polygon([(x * S, y * S) for x, y in poli], fill=255)
        a = np.asarray(im, np.float32).reshape(H, S, W, S).mean((1, 3)) / 255
        return a > 0.5

    @staticmethod
    def corre(m, dx, dy):
        r = np.zeros_like(m)
        ys, xs = np.nonzero(m)
        ys, xs = ys + dy, xs + dx
        ok = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H)
        r[ys[ok], xs[ok]] = True
        return r

    def pon(self, x, y, clase, color=None, solo=None):
        if 0 <= x < W and 0 <= y < H and (solo is None or solo[y, x]):
            if clase == 2 and self.tinta[y, x] == 1:
                return
            self.tinta[y, x] = clase
            self.zona[y, x] = self.z
            self.linea[y, x] = NOM.index(color) if color else -1

    # -- piezas
    def forma(self, poli, agua=None, linea=1, gordo=True, tapa=True, color=None, corrida=(1, 0), sombra=0, ang=60,
              paso=3, contorno=True):
        """Una pieza cerrada: tapa lo de atras, lleva su aguada y su contorno. sombra: ancho del rayado."""
        m = self.mascara(poli)
        if tapa:
            self.tinta[m] = 0
            self.agua[m] = -1
            self.zona[m] = self.z
        if agua:
            mm = self.corre(m, *corrida)
            if tapa:                                   # la aguada se sale un pixel de un lado y deja papel del otro
                fuera = mm & ~m & (self.tinta == 0) & (self.agua < 0)
                mm = (mm & m) | fuera
            self.agua[mm] = NOM.index(agua)
            self.zona[mm] = self.z
        if sombra:
            self.rayado(m, sombra, ang, paso)
        if contorno:
            self.trazo(poli, True, linea, gordo, color)
        return m

    def trazo(self, poli, cerrada=False, clase=1, gordo=False, color=None, solo=None, corta=0.0):
        """Una linea de pluma. gordo: dobla el trazo del lado de la sombra. corta: levanta la pluma a veces."""
        px = camino(poli, cerrada)
        n = len(px)
        area = 0
        if cerrada:
            for (x0, y0), (x1, y1) in zip(poli, poli[1:] + poli[:1]):
                area += x0 * y1 - x1 * y0
        salto = 0
        for i, (x, y) in enumerate(px):
            if corta:
                if salto > 0:
                    salto -= 1
                    continue
                if self.rnd.random() < corta:
                    salto = self.rnd.randint(1, 3)
            self.pon(x, y, clase, color, solo)
            if gordo and cerrada and n > 6:
                a, b = px[(i - 3) % n], px[(i + 3) % n]
                dx, dy = b[0] - a[0], b[1] - a[1]
                nx, ny = (dy, -dx) if area > 0 else (-dy, dx)
                L = math.hypot(nx, ny) or 1
                if (nx * 0.45 + ny * 0.9) / L > 0.72:
                    self.pon(x, y - 1 if ny / L > 0.5 else y, clase, color, solo)

    def miembro(self, pts, anchos, agua=None, sombra=0, ang=60, paso=3, corrida=(1, 0), n=12, clase=1, remate=True):
        """Pata, asta o raiz que sale de otra pieza: sin linea en el arranque, para que se vea unida."""
        poli = rama(pts, anchos, n)
        m = self.forma(poli, agua, sombra=sombra, ang=ang, paso=paso, corrida=corrida, contorno=False)
        k = len(poli) // 2
        a, b = poli[:k], poli[k:]
        self.trazo(a, False, clase)
        self.trazo(b, False, clase)
        if remate:
            self.trazo([a[-1], b[0]], False, clase)
        # el lado de la sombra, un poco mas gordo
        bajo = max((a, b), key=lambda q: sum(p[1] + p[0] * 0.4 for p in q) / len(q))
        for i, (x, y) in enumerate(camino(bajo, False)):
            if (i // 7) % 3 != 2:
                self.pon(x, y - 1, clase, solo=m)
        return m

    def rayado(self, m, ancho, ang=60, paso=3, largo=None):
        """Rayado corto del lado de la sombra (abajo y a la derecha) de una mascara."""
        banda = m & ~self.corre(m, -int(round(ancho * 0.7)), -ancho)
        self.rayas(banda, ang, paso)

    def rayas(self, m, ang=60, paso=3, falta=0.12):
        g = math.radians(ang)
        ux, uy = math.cos(g), -math.sin(g)
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            return
        d = xs * uy - ys * ux
        for k in range(int(math.floor(d.min() / paso)), int(math.ceil(d.max() / paso)) + 1):
            c = k * paso + self.rnd.uniform(-0.3, 0.3)
            x0, y0 = c * uy, -c * ux
            L = W + H
            for (x, y) in camino([(x0 - ux * L, y0 - uy * L), (x0 + ux * L, y0 + uy * L)], False):
                if 0 <= x < W and 0 <= y < H and m[y, x] and self.rnd.random() > falta:
                    self.pon(x, y, 2)

    def pelos(self, m, ang, cuantos, largo=(3, 5), clase=2, curva_=0.0):
        """Trazos cortos sueltos (pelo, corteza). ang: grados, o una funcion (x, y) -> grados."""
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            return
        puestos = []
        for _ in range(cuantos * 12):
            if len(puestos) >= cuantos:
                break
            i = self.rnd.randrange(len(xs))
            x, y = xs[i], ys[i]
            if any(abs(x - a) + abs(y - b) < 5 for a, b in puestos):
                continue
            puestos.append((x, y))
            g = math.radians(ang(x, y) if callable(ang) else ang)
            L = self.rnd.randint(*largo)
            self.trazo([(x + .5, y + .5), (x + .5 + L * math.cos(g), y + .5 - L * math.sin(g))], False, clase, solo=m)

    def hueco(self, m):
        """Aire bajo tierra: papel si se conoce, penumbra si todavia no se llego (clase 4)."""
        self.tinta[m] = 4
        self.agua[m] = -1
        self.zona[m] = self.z

    def dibujo(self, filas, x, y, mapa, centro=True):
        """Un objeto chico, a mano: '#' contorno, '-' rayado, letras = aguadas segun mapa, '.' nada, ' ' papel."""
        f = [l for l in filas.strip('\n').split('\n')]
        if centro:
            x, y = x - max(len(l) for l in f) // 2, y - len(f) // 2
        for j, l in enumerate(f):
            for i, c in enumerate(l):
                px, py = x + i, y + j
                if c == '.' or not (0 <= px < W and 0 <= py < H):
                    continue
                self.zona[py, px] = self.z
                self.linea[py, px] = -1
                self.agua[py, px] = -1
                self.tinta[py, px] = 1 if c == '#' else 2 if c == '-' else 4 if self.tinta[py, px] == 4 else 0
                if c in mapa:
                    self.agua[py, px] = NOM.index(mapa[c])

    # -- salida
    def pintada(self, papel=None, aprendidas=None, disponibles=()):
        """La lamina como la muestra el juego. aprendidas None = todo pintado."""
        im = np.zeros((H, W, 4), np.uint8)
        if papel is not None:
            im[..., :3] = papel
            im[..., 3] = 255
        for y in range(H):
            for x in range(W):
                z, t, a = self.zona[y, x], self.tinta[y, x], self.agua[y, x]
                sabe = aprendidas is None or z in aprendidas
                puede = z in disponibles
                c = None
                if t == 1:
                    c = ('k0' if sabe else 'k2' if (puede or z == 0) else 'k4')
                    if sabe and self.linea[y, x] >= 0:
                        c = NOM[self.linea[y, x]]
                elif t == 2:
                    c = 'k3' if sabe else 'k4' if (puede or z == 0) else 'p0'
                    if sabe and a >= 0:
                        c = {'r2': 'r1', 'k5': 'k3', 'm1': 'm0', 's2': 's1', 'bo': 'k5', 'p0': 'k4', 'k4': 'k2', 'r1': 'r0',
                             'g9': 'g7', 's1': 's0', 'v1': 'v0', 'k3': 'k1', 'k2': 'k0', 'g8': 'g6'}.get(NOM[a], 'k2')
                elif t == 4 and not sabe and a < 0:
                    c = 'p0' if puede else 'k5'
                elif t == 4 and not sabe:
                    c = 'p0' if puede else 'k5'
                elif a >= 0 and sabe:
                    c = NOM[a]
                if c:
                    im[y, x] = rgb(c) + (255,)
        return Image.fromarray(im)

    def guardar(self, base):
        self.pintada().save(base + '.png')
        z = np.zeros((H, W, 4), np.uint8)
        cl = np.where(self.tinta > 0, self.tinta, np.where(self.agua >= 0, 3, 0))      # 4: aire de la madriguera
        z[..., 0] = self.zona
        z[..., 1] = cl
        z[..., 3] = np.where(cl > 0, 255, 0)
        Image.fromarray(z).save(base + '_zonas.png')


def hoja():
    """El papel del cuaderno (HudBook.Paper), para mirar la lamina fuera del juego."""
    a = np.zeros((H, W, 3), np.uint8)
    a[:] = rgb('p1')
    r = random.Random(3)
    for _ in range(W * H // 97):
        a[r.randrange(H), r.randrange(W)] = rgb('p0')
        a[r.randrange(H), r.randrange(W)] = rgb('k5')
    return a


def ver(lams, ruta, esc=4):
    im = Image.new('RGB', (W * len(lams) + 6 * (len(lams) - 1), H), rgb('k1'))
    for i, l in enumerate(lams):
        im.paste(l.convert('RGB'), (i * (W + 6), 0))
    im.resize((im.width * esc, im.height * esc), 0).save(ruta)
