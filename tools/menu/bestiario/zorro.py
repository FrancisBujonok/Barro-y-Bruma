"""Del zorro (Sombra). El modelo es el de siempre: se hace el muerto con las aves encima, y debajo la madriguera con las crias.
Zonas: 1 el zorro, 2 la cola que barre, 3 la pata quieta, 4 el que se va por la otra salida, 5 el que se hace el muerto,
6 el que sopla la vela, 7 el que mira de reojo, 8 el que oye en la tierra, 9 el que espera dormido, 10 el gallo dormido."""
from taller import *

ROJO, SOMB = 'r2', 'r1'
CARNE = mez('r2', 'p0', .5)


def patita(L, p, anchos, w=.8, dedos=True, color=ROJO):
    q = miembro(p, anchos)
    m = L.mancha(q, color, oscuro=SOMB)
    L.pluma(q, w, 'k0', cerrada=True)
    if dedos:
        (x0, y0), (x, y) = p[-2], p[-1]
        d = math.dist((x0, y0), (x, y)); ux, uy = (x - x0) / d, (y - y0) / d
        a = anchos[-1]
        for k in (-.18, .18):
            L.pluma([(x + ux * a * .1 - uy * a * k, y + uy * a * .1 + ux * a * k), (x - ux * a * .55 - uy * a * k, y - uy * a * .55 + ux * a * k)], .45, 'k0')
    return m


def muerto(L):
    cola = miembro([(486, 392), (466, 402), (452, 428), (444, 460), (428, 498)], [7, 14, 22, 21, 2])
    m = L.mancha(cola, ROJO, oscuro=SOMB); L.sombra(cola, m, color='r0', largo=(2, 3.5))
    punta = miembro([(446, 456), (441, 476), (428, 499)], [21, 17, 2])
    L.mancha(punta, 'bo', claro='bo', oscuro='g9', papel=False)
    L.pluma(cola, 1, 'k0', cerrada=True); L.pluma([(454, 452), (447, 460), (441, 455), (435, 462)], .5, 'k0')
    L.blanco([(470, 403), (458, 424), (453, 444)], .5)
    # las patas de atras, juntas
    for p in ([(505, 350), (480, 374), (448, 392), (422, 409), (411, 420)], [(522, 338), (488, 362), (452, 380), (420, 398), (404, 407)]):
        patita(L, p, [16, 11, 8, 9, 7]); L.blanco([(p[1][0], p[1][1] - 3), (p[2][0], p[2][1] - 2)], .45)
    cuerpo = [(480, 392), (476, 370), (494, 343), (519, 322), (542, 315), (558, 324), (559, 340), (549, 350, 1), (564, 355), (584, 353), (604, 343), (622, 328),
              (640, 317), (664, 315), (687, 325), (707, 346), (722, 368), (732, 392), (724, 422), (706, 416), (692, 402), (668, 392), (640, 391), (600, 397), (556, 402), (514, 401)]
    m = L.mancha(cuerpo, ROJO, oscuro=SOMB, claro=CARNE)
    L.sombra(cuerpo, m, color='r0', largo=(3, 6)); L.pelos(m, lambda x, y: 250, 60, (1.2, 2.6), color=SOMB, alfa=.7)
    L.mancha([(548, 352), (566, 356), (586, 354), (606, 344), (640, 320), (648, 326), (612, 352), (586, 364), (562, 366)], CARNE, papel=False, claro='bo')
    L.pluma(cuerpo, 1.15, 'k0', cerrada=True)
    L.blanco(L.adentro(cuerpo, 1.2, .13, .33), .5)
    L.mancha(elipse(658, 345, 19, 18), CARNE, papel=False, oscuro=ROJO); L.blanco(elipse(658, 345, 19, 18), .45, cerrada=True); L.blanco([(655, 348), (653, 340), (661, 338), (663, 346)], .45)
    for p in ([(642, 322), (624, 308), (638, 296), (662, 290), (670, 294)], [(682, 325), (692, 312), (676, 303), (652, 307), (646, 312)]):
        patita(L, p, [12, 9, 7, 8, 6]); L.blanco([p[1], p[2], p[3]], .45)
    # la cabeza cuelga, con un ojo bien abierto
    for o in ([(756, 388), (774, 374), (774, 356), (760, 342, 1), (750, 364), (748, 388)], [(726, 390), (728, 368), (748, 338, 1), (750, 366), (746, 392)]):
        L.mancha(o, ROJO, oscuro=SOMB); L.mancha([(o[0][0] * .6 + o[2][0] * .4, o[0][1] * .6 + o[2][1] * .4), o[2][:2], (o[3][0] * .8 + o[4][0] * .2, o[3][1] * .8 + o[4][1] * .2), o[4]], 'bo', papel=False)
        L.pluma(o, .95, 'k0', cerrada=True)
    len_ = [(762, 448), (768, 456), (766, 466), (758, 466), (756, 456), (752, 446)]
    L.mancha(len_, 'r1'); L.pluma(len_, .65, 'k0', cerrada=True)
    cab = [(714, 396), (727, 381), (744, 384), (757, 404), (769, 425), (783, 444), (780, 453), (768, 452), (752, 445), (738, 441), (723, 432), (712, 416)]
    m = L.mancha(cab, ROJO, oscuro=SOMB, claro=CARNE); L.sombra(cab, m, color='r0', lado=(-.7, .5), largo=(2, 4))
    L.mancha([(736, 441), (752, 446), (768, 453), (780, 453), (772, 441), (757, 432), (742, 430)], 'bo', papel=False)
    L.pluma(cab, 1.1, 'k0', cerrada=True); L.pluma([(777, 449), (762, 441), (747, 436), (740, 430)], .65, 'k0')
    L.mancha(elipse(781, 446, 4, 4), 'k0', papel=False)
    L.blanco([(729, 388), (742, 390), (753, 406)], .5)
    o = elipse(747, 414, 7.5, 6, 50); L.mancha(o, 'bo', papel=False); L.pluma(o, .75, 'k0', cerrada=True); L.mancha(elipse(749, 412, 3, 3), 'k0', papel=False)


def cria(L, ojo='abierto', boca=False, color=ROJO):
    """Cabeza de cria de perfil, hacia la derecha: el cuello queda en (600, 455)."""
    e2 = [(626, 420), (630, 408), (641, 400, 1), (641, 418)]
    L.mancha(e2, color); L.pluma(e2, .75, 'k0', cerrada=True)
    cab = [(590, 468), (592, 446), (602, 430), (614, 421), (630, 417), (646, 416), (658, 412), (663, 417), (656, 425), (645, 432, 1), (652, 434), (643, 442), (634, 448), (632, 470)] if boca else \
          [(590, 468), (592, 446), (602, 430), (614, 421), (630, 417), (646, 416), (659, 412), (664, 418), (657, 426), (645, 435), (636, 445), (632, 470)]
    m = L.mancha(cab, color, oscuro=SOMB, claro=CARNE); L.sombra(cab, m, color='r0' if color == ROJO else 'k3', largo=(1.5, 3), lado=(.2, 1))
    L.mancha([(632, 470), (636, 445), (645, 435), (657, 426), (648, 424), (634, 432), (624, 446), (618, 470)], 'bo', papel=False)
    L.pluma(cab, .95, 'k0', cerrada=False)
    if not boca: L.pluma([(661, 421), (650, 427), (641, 430)], .55, 'k0')
    L.mancha(elipse(662, 415, 3, 3), 'k0', papel=False)
    e1 = [(606, 434), (603, 416), (613, 398, 1), (621, 412), (621, 428)]
    L.mancha(e1, color); L.mancha([(609, 430), (608, 418), (613, 406), (617, 416), (617, 427)], 'bo', papel=False); L.pluma(e1, .85, 'k0', cerrada=True)
    if ojo == 'abierto':
        o = elipse(636, 424, 5, 3.6, -15); L.mancha(o, 'bo', papel=False); L.pluma(o, .6, 'k0', cerrada=True); L.mancha(elipse(638, 424, 2.2, 2.4), 'k0', papel=False)
    else:
        L.pluma([(630, 423), (636, 426), (642, 423)], .7, 'k0')


def frente(L, ojos='reojo'):
    """Una cara de zorro de frente; el centro, entre los ojos."""
    for s in (-1, 1):
        o = [(s * 6, -14), (s * 10, -28), (s * 22, -36, 1), (s * 24, -20), (s * 19, -8)]
        L.mancha(o, ROJO); L.mancha([(s * 11, -16), (s * 13, -26), (s * 20, -31), (s * 20, -20)], 'bo', papel=False); L.pluma(o, .9, 'k0', cerrada=True)
    if ojos == 'muerto':
        l = [(-3, 22), (-4, 34), (1, 40), (6, 34), (4, 22)]; L.mancha(l, 'r1'); L.pluma(l, .75, 'k0', cerrada=True)
    c = [(0, -18), (12, -16), (22, -6), (26, 6), (16, 10), (8, 20), (0, 26), (-8, 20), (-16, 10), (-26, 6), (-22, -6), (-12, -16)]
    m = L.mancha(c, ROJO, oscuro=SOMB, claro=CARNE); L.sombra(c, m, color='r0', largo=(1.5, 3))
    for s in (-1, 1): L.mancha([(s * 25, 6), (s * 14, 0), (s * 5, 8), (s * 2, 24), (s * 9, 19), (s * 16, 10)], 'bo', papel=False)
    L.pluma(c, .95, 'k0', cerrada=True)
    for s in (-1, 1):
        if ojos == 'muerto':
            L.pluma([(s * 6, -6), (s * 14, 1)], .8, 'k0'); L.pluma([(s * 14, -6), (s * 6, 1)], .8, 'k0'); continue
        o = elipse(s * 10, -3, 7, 5); L.mancha(o, 'bo', papel=False); L.pluma(o, .75, 'k0', cerrada=True); L.mancha(elipse(s * 10 + 3.6, -2.6, 2.8, 3.6), 'k0', papel=False)
        L.pluma([(s * 4, -10), (s * 11, -12), (s * 17, -9)], .6, 'k0')
    L.mancha(elipse(0, 20, 4, 3), 'k0', papel=False); L.blanco([(0, -12), (0, 8)], .45)


def boca_cueva(L, x, y, a, b, giro=0):
    """La boca de una camara: oscura por dentro. Devuelve la mascara para que lo de adentro no se salga por abajo."""
    e = [(px + L.r.uniform(-.8, .8), py + L.r.uniform(-.7, .7)) for px, py in elipse(x, y, a, b, giro, 11)]
    m = L.mancha(e, 'k1', claro='k2', oscuro='k0', suelto=.2, corre=(0, 0))
    return e, m


def ribete(L, x, y, a, b):
    """Las vueltas de tierra alrededor de una boca."""
    L.pluma(elipse(x, y, a, b, 0, 22), 1.1, 'k0', cerrada=True)
    for k, col, w in ((1.7, 'bo', .7), (3.4, 's2', .9), (5.2, 's1', .8), (7.0, 's2', .7)):
        t = L.r.uniform(0, 6)
        for _ in range(2):
            n = L.r.uniform(1.3, 2.4)
            arc = [(x + (a + k) * math.cos(t + n * j / 6), y + (b + k) * math.sin(t + n * j / 6)) for j in range(7)]
            L.pluma(arc, w, col, capa='pin'); t += n + L.r.uniform(.5, 1.2)
        arc = [(x + (a + k) * math.cos(t + 1.4 * j / 5), y + (b + k) * math.sin(t + 1.4 * j / 5)) for j in range(6)]


CAM = {2: (37, 117, 16, 14), 6: (81, 115, 17, 14.5), 7: (126, 116, 16.5, 14.5), 8: (168, 126, 15.5, 14), 3: (36, 168, 16.5, 15),
       5: (81, 165, 17, 15), 9: (126, 166, 17, 14.5), 4: (165, 175, 15, 14)}
PASOS = [(1, 2), (1, 6), (2, 3), (2, 5), (6, 5), (6, 7), (7, 8), (5, 9), (3, 4), (9, 4), (8, 9), (8, 10)]


def cuervo(L, alas=False, cuerpo='bo', ala='s2', pluma='s0'):
    """Un ave mirando a la derecha; las patas en (0, 0)."""
    if alas:
        for q in ([(-6, -18), (-22, -30), (-40, -34, 1), (-30, -22), (-12, -10)], [(2, -20), (-4, -38), (-14, -52, 1), (8, -40), (12, -20)]):
            L.mancha(q, ala, claro=mez(ala, 'bo', .4)); L.pluma(q, .8, 'k0', cerrada=True)
            L.blanco([(q[0][0] * .6 + q[2][0] * .4, q[0][1] * .6 + q[2][1] * .4), (q[0][0] * .2 + q[2][0] * .8, q[0][1] * .2 + q[2][1] * .8)], .45, color=pluma)
    c = [(-34, -4, 1), (-20, -12), (-8, -22), (4, -30), (10, -40), (20, -42), (25, -36), (38, -31, 1), (25, -31), (20, -24), (14, -12), (2, -5), (-14, -4), (-26, 0, 1)]
    m = L.mancha(c, cuerpo, claro='bo', oscuro=mez(cuerpo, 'k2', .3)); L.pluma(c, .85, 'k0', cerrada=True)
    if not alas:
        w = [(4, -28), (12, -20), (2, -10), (-14, -5), (-30, -3, 1), (-12, -17)]; L.mancha(w, ala, papel=False); L.pluma(w, .7, 'k0', cerrada=True); L.blanco([(4, -22), (-8, -13), (-18, -7)], .45, color=pluma)
    for x, y in ((8, -14), (12, -20), (4, -9)): L.pluma([(x - 2, y), (x, y + 1.6), (x + 2, y)], .4, 'k1', capa='pin')
    L.mancha([(24, -37), (38, -31, 1), (25, -31)], 'k5', papel=False)
    L.mancha(elipse(18, -37, 1.8, 1.8, 0, 8), 'k0', papel=False)
    for s in (0, 6): L.pluma([(s - 1, -6), (s, -1), (s + 4, 1)], .6, 'k0'); L.pluma([(s, -1), (s - 3, 1)], .5, 'k0')


def gallo(L):
    """El gallo dormido en su percha: la cabeza metida bajo el ala. Patas en (0, 0)."""
    L.pluma([(-26, 1), (0, 0), (27, 2)], 1.6, 'k3'); L.pluma([(-26, 2.5), (27, 3.5)], .6, 'k0')
    for k, (a, b, c) in enumerate((((-14, -24), (-34, -46), (-44, -22)), ((-12, -26), (-28, -56), (-46, -38)), ((-10, -26), (-18, -58), (-36, -56)))):
        q = miembro([a, b, c], [9, 9, 3]); L.mancha(q, ('s1', 'm0', 's0')[k]); L.pluma(q, .75, 'k0', cerrada=True); L.blanco([a, b], .4, color='s2')
    c = [(-16, -20), (-14, -8), (0, -4), (14, -9), (22, -22), (22, -38), (13, -46), (4, -36), (-6, -28)]
    m = L.mancha(c, 'bo', claro='bo', oscuro='g9'); L.pelos(m, 230, 22, (1.4, 2.4), color='r2', w=.5); L.pluma(c, .95, 'k0', cerrada=True)
    cr = [(6, -46), (5, -54), (9, -51), (11, -58), (15, -51), (19, -56), (20, -47), (15, -43)]
    L.mancha(cr, 'r2'); L.pluma(cr, .7, 'k0', cerrada=True)
    h = [(4, -40), (10, -48), (20, -47), (25, -40), (22, -32), (12, -32)]
    L.mancha(h, 'bo'); L.pluma(h, .8, 'k0', cerrada=True); L.pluma([(14, -41), (18, -39), (22, -41)], .7, 'k0')
    p = [(25, -39), (32, -35, 1), (24, -34)]; L.mancha(p, 'k5'); L.pluma(p, .6, 'k0', cerrada=True)
    b = [(21, -33), (25, -26), (20, -24), (18, -31)]; L.mancha(b, 'r2'); L.pluma(b, .55, 'k0', cerrada=True)
    a = [(-10, -24), (4, -30), (14, -22), (8, -12), (-8, -12), (-20, -18, 1)]; L.mancha(a, 'r2', claro=CARNE); L.pluma(a, .8, 'k0', cerrada=True)
    for y in (-24, -20, -16): L.pluma([(8, y), (-2, y + 1), (-10, y + 3)], .45, 'k0')
    for s in (-3, 6): L.pluma([(s, -5), (s, 0)], .8, 'k0'); L.pluma([(s - 3, 1), (s + 3, 1)], .8, 'k0')


def dibujar():
    L = Hoja(21)
    i = marco(L, 6, 6, 198, 206, 8.5, 'r2', 's1', 'zarcillo')
    fondo(L, i, 's0', claro='s1', oscuro=mez('s0', 'k0', .4), motivo='cruces', tinta='g9')
    # el cerro: bultos de tierra alrededor de cada boca
    cerro = [(14.5, 196.5, 1), (14.5, 108), (22, 97), (38, 94), (53, 98), (61, 95), (80, 91), (99, 95), (106, 98), (125, 93), (143, 97), (150, 105), (167, 102), (183, 106), (190, 116), (190, 196.5, 1)]
    m = L.mancha(cerro, mez('g9', 'm1', .28), claro='bo', oscuro=mez('g8', 'm1', .4), suelto=.3, veta=.45)
    L.pluma(cerro[1:-1], 1.1, 'k0')
    for z, (x, y, a, b) in CAM.items():
        ribete(L, x, y, a, b)
    for _ in range(90):                                   # vueltas sueltas entre los bultos
        x, y = L.r.uniform(18, 184), L.r.uniform(103, 194)
        if min(math.hypot((x - c[0]) / c[2], (y - c[1]) / c[3]) for c in CAM.values()) > 1.45:
            s = L.r.choice((-1, 1)); L.pluma([(x, y), (x + 3 * s, y - 2), (x + 6.5 * s, y - .5)], .6, L.r.choice(('s2', 's1', 'k3')), capa='pin')
    regla(L, (14, 197), (190, 197), .9)
    # las pisadas que van de una boca a otra
    def centro(z):
        return {1: (44, 88), 10: (174, 70)}.get(z) or CAM[z][:2]
    for a, b in PASOS:
        (xa, ya), (xb, yb) = centro(a), centro(b)
        d = math.dist((xa, ya), (xb, yb)); ux, uy = (xb - xa) / d, (yb - ya) / d
        t = 19.5 if a != 1 else 6
        k = 0
        while t < d - (18.5 if b != 10 else 6):
            s = 1.5 if k % 2 else -1.5
            x, y = xa + ux * t - uy * s, ya + uy * t + ux * s
            if y > 88:
                L.pluma([(x, y), (x + ux * 1.6, y + uy * 1.6)], 1.7, 'k1', puntas=.8, boceto='k3', nib=0)
            t += 4.6; k += 1

    # las camaras y quien vive en cada una
    def camara(z, f):
        x, y, a, b = CAM[z]
        L.z = z
        e, m = boca_cueva(L, x, y, a, b)
        f(x, y, a, b)
        L.pluma(e, 1.15, 'k0', cerrada=True)

    def recorta(z, dib):
        """Lo que se dibuja en una camara no se sale por debajo de la boca."""
        x, y, a, b = CAM[z]
        ad = np.zeros((H * S, W * S), bool); r, mm = L._masc([elipse(x, y, a - .3, b - .3)]); ad[r] = mm
        yy = np.arange(H * S)[:, None] / S
        ad |= (yy < y - 1) & np.ones((1, W * S), bool)
        p0, b0, z0 = L.pin.copy(), L.boc.copy(), L.zona.copy()
        dib()
        L.pin[~ad], L.boc[~ad], L.zona[~ad] = p0[~ad], b0[~ad], z0[~ad]

    # 2: la cola que barre las pisadas
    def f2(x, y, a, b):
        def d():
            q = miembro([(20, -6), (2, 6), (-14, 2), (-26, -12), (-22, -30)], [12, 22, 28, 24, 3])
            with L.en(x + 2, y + 2, .5):
                m = L.mancha(q, ROJO, oscuro=SOMB, claro=CARNE); L.pelos(m, lambda x, y: 150, 26, (1.5, 3), color='r0')
                pu = miembro([(-20, -4), (-26, -14), (-22, -31)], [26, 22, 3]); L.mancha(pu, 'bo', papel=False, claro='bo'); L.pluma(q, .95, 'k0', cerrada=True)
                L.pluma([(-6, 12), (-12, 2), (-9, -4), (-16, -12)], .5, 'k0')
        recorta(2, d)
        for k in range(3): L.blanco([(x + 3 + k * 3, y - 9 + k * 2), (x + 8 + k * 2, y - 4 + k * 3), (x + 8 + k * 1.5, y + 3 + k * 2)], .45)
    camara(2, f2)

    # 3: en puntas de pie
    def f3(x, y, a, b):
        def d():
            with L.en(x - 3, y - 2, .48, 0, 624, 436): cria(L)
        recorta(3, d)
    camara(3, f3)
    x, y, a, b = CAM[3]
    with L.en(x + 7, y + 10, .56):
        patita(L, [(-18, 4), (-6, -10), (8, -18), (20, -14), (24, -4)], [14, 11, 9, 10, 9], .9); L.blanco([(-7, -13), (6, -21), (17, -17)], .5)

    # 5: panza arriba, como el padre
    def f5(x, y, a, b):
        with L.en(x, y + 2, .5, 180):
            frente(L, 'muerto')
        for s_ in (-1, 1):
            with L.en(x + s_ * 10.5, y + 3, .5, espejo=s_ > 0): patita(L, [(4, 10), (0, -4), (4, -16), (10, -14)], [10, 8, 7, 7], .85)
    camara(5, f5)

    # 6: sopla la vela
    def f6(x, y, a, b):
        def d():
            with L.en(x - 6, y + .5, .44, 0, 624, 436): cria(L)
            v = [(x + 9.2, y + 12), (x + 9, y - 1), (x + 12.4, y - 1), (x + 12.4, y + 12)]
            L.mancha(v, 'bo', recta=True); L.pluma(v, .7, 'k0', cerrada=True, recta=True)
            pl = [(x + 5.5, y + 8.5), (x + 16, y + 8.5), (x + 13.5, y + 11.5), (x + 8, y + 11.5)]; L.mancha(pl, 'k5'); L.pluma(pl, .7, 'k0', cerrada=True)
        recorta(6, d)
        L.pluma([(x + 10.7, y - 1), (x + 10.9, y - 3)], .7, 'k0')
        L.blanco([(x + 11, y - 3.6), (x + 13.5, y - 6), (x + 11, y - 9), (x + 14, y - 12.5)], .6, color='g9')
        for k in (-1.6, 0): L.blanco([(x + 4.5, y - 5 + k), (x + 7.5, y - 4.6 + k)], .4)
    camara(6, f6)

    # 7: mira de reojo
    def f7(x, y, a, b):
        def d():
            with L.en(x, y + 1, .52): frente(L)
        recorta(7, d)
    camara(7, f7)

    # 8: la oreja en la tierra: echado, con el hocico en el piso y una oreja enorme
    def f8(x, y, a, b):
        def d():
            with L.en(x + 2, y + 5, .5):
                c = [(26, 14), (24, -4), (12, -14), (-4, -14), (-14, -4), (-28, 4), (-33, 9), (-28, 14), (-10, 15)]
                m = L.mancha(c, ROJO, oscuro=SOMB, claro=CARNE); L.sombra(c, m, color='r0', largo=(1.5, 3)); L.mancha([(-33, 9), (-28, 14), (-10, 15), (4, 14), (-6, 6), (-20, 6)], 'bo', papel=False); L.pluma(c, .95, 'k0', cerrada=True)
                L.mancha(elipse(-32, 8, 3.4, 3), 'k0', papel=False); L.pluma([(-15, 0), (-10, 3), (-4, 1)], .8, 'k0')
                o = [(0, -10), (-6, -26), (-2, -42, 1), (12, -32), (16, -14), (10, -4)]; L.mancha(o, ROJO); L.mancha([(3, -12), (0, -25), (1, -35), (9, -28), (11, -14)], 'bo', papel=False); L.pluma(o, 1, 'k0', cerrada=True)
        recorta(8, d)
        for k in range(3): L.blanco([(x - 5 - k * 2.6, y - 11 + k), (x - 7.4 - k * 2.6, y - 7 + k * .8), (x - 6 - k * 2.6, y - 3 + k * .6)], .55, color='g9')
    camara(8, f8)

    # 9: duerme hecho un ovillo
    def f9(x, y, a, b):
        with L.en(x, y + 1, .47):
            c = [(-28, 4), (-24, -14), (-8, -23), (12, -21), (26, -8), (26, 8), (12, 19), (-10, 21), (-24, 14)]
            m = L.mancha(c, ROJO, oscuro=SOMB, claro=CARNE); L.sombra(c, m, color='r0', largo=(2, 4)); L.pluma(c, 1, 'k0', cerrada=True)
            L.blanco([(-19, -9), (-6, -17), (10, -16)], .5)
            t = miembro([(22, 0), (20, 14), (2, 18), (-14, 12), (-19, 3)], [8, 13, 15, 13, 3]); m = L.mancha(t, ROJO, oscuro=SOMB); L.pelos(m, 170, 10, (1.2, 2.2), color='r0')
            p = miembro([(-6, 16), (-14, 12), (-19, 3)], [15, 13, 3]); L.mancha(p, 'bo', papel=False); L.pluma(t, .85, 'k0', cerrada=True)
            h = [(-14, 0), (-10, -8), (0, -10), (10, -5), (8, 4), (-4, 8), (-15, 8)]; L.mancha(h, ROJO, claro=CARNE); L.pluma(h, .85, 'k0', cerrada=True)
            o = [(2, -8), (6, -18, 1), (11, -6)]; L.mancha(o, ROJO); L.pluma(o, .8, 'k0', cerrada=True); L.pluma([(-7, 0), (-3, 2), (1, 0)], .7, 'k0'); L.mancha(elipse(-14, 5, 2.6, 2.6), 'k0', papel=False)
    camara(9, f9)

    # 4: se va por la otra salida, cruzando el marco
    L.z = 4
    x, y, a, b = CAM[4]
    e, m = boca_cueva(L, x, y, a, b); L.pluma(e, 1.15, 'k0', cerrada=True)
    with L.en(x + 12, y - 4, .47, 0, 600, 440):
        q = miembro([(560, 462), (580, 450), (604, 446), (626, 440)], [20, 27, 27, 24]); m = L.mancha(q, ROJO, oscuro=SOMB, claro=CARNE); L.sombra(q, m, color='r0', largo=(2, 3.5)); L.pluma(q, .95, 'k0', cerrada=True)
        patita(L, [(612, 452), (626, 466), (640, 470), (650, 474)], [13, 9, 8, 7])
    with L.en(x + 21, y - 6, .44, 4, 624, 440): cria(L)
    with L.en(x + 12, y - 4, .47, 0, 600, 440): patita(L, [(602, 454), (610, 474), (624, 482), (634, 486)], [13, 9, 8, 7])
    t = miembro([(x - 1, y + 7), (x - 7, y + 5), (x - 12, y + 1)], [5, 8, 2]); L.mancha(t, ROJO); L.pluma(t, .8, 'k0', cerrada=True)

    # --- arriba
    L.z = 1
    with L.en(99, 80, .345, 0, 600, 402, espejo=True): muerto(L)
    L.z = 0
    with L.en(103, 64, .4): cuervo(L, False, 'k1', 's1', 's2')
    with L.en(56, 41, .44): cuervo(L, True, 'bo', 's2', 's0')
    with L.en(120, 40, .42, 8, espejo=True): cuervo(L, True, 'p1', 'r2', 'bo')
    with L.en(31, 88, .4): cuervo(L, False, 's2', 'bo', 's1')
    L.z = 10
    with L.en(168, 72, .58): gallo(L)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: pintada, sin aprender y a medias, x4
    import sys
    muestra(dibujar(), sys.argv[1])
