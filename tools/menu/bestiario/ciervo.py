"""Del ciervo (Monte). El ciervo busca a la serpiente; las astas le crecen como un arbol de roleos y en cada vuelta vive un animal.
Zonas: 1 el ciervo, 2 la liebre contra el viento, 3 el erizo que carga fruta, 4 el buho quieto, 5 la urraca que ata el trapo,
6 la garza que vadea, 7 el nido, 8 el caracol con la casa a cuestas, 9 la paloma que bebe, 10 la serpiente."""
from taller import *

PELO = mez('p0', 'r2', .25)
HUESO = mez('g9', 'k5', .45)


def ciervo(L):
    osc = mez('r2', 'k4', .4)
    def pata(p, a, atras=False):
        q = miembro(p, a); m = L.mancha(q, mez(PELO, 'k4', .35) if atras else PELO, oscuro=osc, claro='p1')
        L.pluma(q, .95, 'k0', cerrada=True)
        if not atras: L.blanco([(p[1][0] - 3, p[1][1]), (p[2][0] - 3, p[2][1])], .45)
        x, y = p[-1]
        h = [(x - 9, y - 6), (x + 6, y - 7), (x + 9, y + 6, 1), (x - 15, y + 7, 1)]; L.mancha(h, 'k1'); L.pluma(h, .7, 'k0', cerrada=True); L.blanco([(x - 3, y - 3), (x - 6, y + 5)], .35)
    pata([(558, 470), (524, 506), (504, 526), (518, 552), (508, 572)], [32, 19, 11, 9, 9], True)
    pata([(744, 470), (754, 516), (738, 546), (742, 584)], [40, 19, 10, 9], True)
    cola = [(816, 424), (834, 428), (856, 456), (866, 484, 1), (842, 470), (820, 450)]; L.mancha(cola, PELO, claro='bo'); L.pluma(cola, .9, 'k0', cerrada=True); L.pluma([(824, 434), (846, 462)], .5, 'k0')
    cuerpo = [(494, 366), (498, 400), (510, 438), (532, 474), (566, 498), (624, 500), (690, 482), (742, 476), (790, 490), (816, 468), (825, 438), (810, 408), (776, 394), (716, 398),
              (650, 404), (602, 398), (572, 382), (552, 354), (540, 326), (510, 328)]
    m = L.mancha(cuerpo, PELO, oscuro=osc, claro='p1')
    L.mancha([(494, 372), (499, 402), (512, 442), (534, 476), (566, 499), (624, 501), (690, 484), (640, 482), (580, 474), (546, 446), (522, 408), (512, 372)], 'bo', papel=False, claro='bo', oscuro='p1')
    L.sombra(cuerpo, m, color='r1', largo=(2, 4), alfa=.55); L.pelos(m, lambda x, y: 350 if x > 100 else 300, 46, (1.4, 2.8), color='r1', w=.45, alfa=.7)
    L.pluma(cuerpo, 1.15, 'k0', cerrada=True); L.blanco(L.adentro(cuerpo, 1.2, .52, .74), .5)
    L.pluma([(556, 420), (546, 446), (552, 474), (560, 492)], .7, 'k0'); L.pluma([(598, 426), (604, 456), (592, 486)], .6, 'k0')
    # el anca, con su rosca
    pata([(778, 452), (786, 500), (806, 534), (792, 560), (796, 584)], [76, 34, 14, 10, 9])
    L.mancha(elipse(780, 452, 36, 40), PELO, papel=False, claro='p1', oscuro=osc); L.pluma([(752, 498), (742, 466), (752, 430), (776, 414)], .8, 'k0')
    L.blanco(elipse(782, 448, 17, 19), .45, cerrada=True); L.blanco([(780, 452), (777, 443), (786, 441), (788, 450)], .45)
    pata([(576, 456), (570, 508), (562, 542), (569, 584)], [42, 20, 11, 9])
    L.blanco(elipse(576, 444, 13, 16), .45, cerrada=True)
    o = [(516, 338), (536, 318), (564, 312, 1), (554, 332), (530, 348)]; L.mancha(o, PELO); L.mancha([(526, 336), (540, 324), (556, 318), (546, 330)], 'r1', papel=False); L.pluma(o, .85, 'k0', cerrada=True)
    cab = [(510, 308), (488, 304), (468, 314), (452, 336), (432, 360), (420, 374), (423, 386), (438, 389), (460, 380), (486, 374), (512, 360), (526, 334)]
    m = L.mancha(cab, PELO, oscuro=osc, claro='p1'); L.mancha([(420, 374), (423, 386), (438, 389), (460, 380), (450, 370), (434, 364)], 'bo', papel=False); L.sombra(cab, m, color='r1', largo=(1.5, 3), alfa=.6)
    L.pluma(cab, 1.1, 'k0', cerrada=True); L.pluma([(423, 380), (436, 378), (448, 372)], .65, 'k0'); L.mancha(elipse(424, 368, 5, 4), 'k0', papel=False)
    e = [(460, 336), (471, 327), (485, 333), (473, 341)]; L.mancha(e, 'bo', papel=False); L.pluma(e, .75, 'k0', cerrada=True); L.mancha(elipse(471, 334, 4, 4.5), 'k0', papel=False)
    for k in range(5): L.pluma([(490 + k * 7, 307), (486 + k * 7, 316), (490 + k * 7, 323)], .6, 'k0')


def roleo(L, pts, w0, w1, color=HUESO, sombra='k4'):
    n = len(pts); q = miembro(pts, [w0 + (w1 - w0) * k / (n - 1) for k in range(n)], 18)
    m = L.mancha(q, color, claro='bo', oscuro='k5'); L.sombra(q, m, color=sombra, largo=(.8, 1.4), paso=1.6, alfa=.6)
    L.pluma(q, .9, 'k0', cerrada=True)
    c = pareja(curva(pts, False, 18), 1); N = normales(c)
    for s in (1,):
        d = c + N * s * np.linspace(w0, w1, len(c))[:, None] * .12
        L.blanco([tuple(v) for v in d[2:-3:5]], .4)


def liebre(L):
    for p, a in (([(62, -18), (78, -8), (98, -10), (108, -4)], [20, 9, 7, 6]), ([(-2, -20), (-22, -10), (-40, -12)], [11, 7, 5])):
        q = miembro(p, a); L.mancha(q, mez('k5', 'k3', .3)); L.pluma(q, .75, 'k0', cerrada=True)
    c = [(-14, -30), (0, -40), (24, -42), (52, -38), (74, -26), (76, -12), (58, -6), (30, -14), (6, -12), (-10, -18)]
    t = [(74, -22), (84, -32), (90, -24), (80, -16)]; L.mancha(t, 'bo'); L.pluma(t, .7, 'k0', cerrada=True)
    m = L.mancha(c, 'k5', claro='bo', oscuro='k4'); L.sombra(c, m, color='k2', largo=(1, 2.2)); L.pelos(m, 355, 18, (1, 2), color='k2', w=.4); L.pluma(c, .95, 'k0', cerrada=True)
    for p, a in (([(58, -14), (70, 0), (94, 2), (106, 8)], [22, 10, 7, 6]), ([(6, -18), (-16, -2), (-36, -2)], [12, 7, 5])):
        q = miembro(p, a); L.mancha(q, 'k5', claro='bo'); L.pluma(q, .75, 'k0', cerrada=True)
    for q in ([(-14, -44), (6, -60), (34, -66), (22, -54), (-4, -40)], [(-18, -42), (0, -50), (26, -52), (14, -44), (-8, -36)]):
        L.mancha(q, 'k5', claro='bo'); L.pluma(q, .75, 'k0', cerrada=True); L.mancha([(q[1][0], q[1][1] + 3), (q[2][0] - 6, q[2][1] + 3), (q[3][0] - 4, q[3][1])], 'r2', papel=False)
    h = [(-6, -44), (-20, -48), (-34, -40), (-42, -30), (-34, -24), (-18, -24), (-6, -30)]; L.mancha(h, 'k5', claro='bo'); L.pluma(h, .9, 'k0', cerrada=True)
    L.mancha(elipse(-24, -38, 3.6, 3.6), 'k0', papel=False); L.pluma([(-41, -29), (-34, -28)], .5, 'k0')


def erizo(L):
    for x in (-20, -6, 14, 26): L.pluma([(x, -4), (x - 2, 6), (x - 7, 7)], .9, 'k0')
    h = [(-24, -20), (-38, -14), (-52, -4, 1), (-36, 2), (-20, 2)]; L.mancha(h, 'p0', claro='bo'); L.pluma(h, .85, 'k0', cerrada=True); L.mancha(elipse(-51, -5, 3, 3), 'k0', papel=False); L.mancha(elipse(-36, -9, 2.4, 2.4), 'k0', papel=False)
    c = [(-28, -2), (-28, -24), (-10, -38), (16, -38), (36, -24), (40, -4), (20, 4), (-10, 4)]
    m = L.mancha(c, 'k3', claro='k4', oscuro='k1'); L.pluma(c, .7, 'k0', cerrada=True)
    for k in range(17):
        a = math.radians(200 + k * 9.2); x, y = 6 + 34 * math.cos(a), -6 + 33 * math.sin(a)
        L.pluma([(x, y), (x + 9 * math.cos(a) + 3, y + 9 * math.sin(a))], .6, 'k0', puntas=.2)
    L.pelos(m, lambda x, y: 65, 26, (1.3, 2.2), color='g9', w=.42, lejos=1.3)
    for x, y in ((-12, -44), (8, -50), (27, -40)):
        e = elipse(x, y, 7.5, 7, 0, 14); L.mancha(e, 'r2', claro=mez('r2', 'p1', .4)); L.pluma(e, .75, 'k0', cerrada=True); L.pluma([(x, y - 7), (x + 3, y - 12)], .6, 'k0'); L.blanco([(x - 3, y - 2), (x - 2, y - 3)], .5)


def buho(L):
    c = [(0, -58), (18, -52), (26, -34), (24, -10), (12, 4), (-12, 4), (-24, -10), (-26, -34), (-18, -52)]
    m = L.mancha(c, 'k5', claro='bo', oscuro='k4')
    for f in range(4):
        for k in range(-2, 3):
            x, y = k * 7 + (3.5 if f % 2 else 0), -26 + f * 7
            if abs(x) < 15: L.pluma([(x - 3, y), (x, y + 4), (x + 3, y)], .45, 'k2')
    for s in (-1, 1):
        w = [(s * 22, -42), (s * 30, -24), (s * 27, 0), (s * 18, 8, 1), (s * 15, -14), (s * 16, -34)]; L.mancha(w, 'k3', claro='k4'); L.pluma(w, .85, 'k0', cerrada=True)
        for k in range(3): L.blanco([(s * (20 + k * 2), -30 + k * 7), (s * (25), -24 + k * 8)], .4, color='k5')
        o = [(s * 8, -56), (s * 16, -72, 1), (s * 21, -52)]; L.mancha(o, 'k3'); L.pluma(o, .8, 'k0', cerrada=True)
    L.pluma(c, .95, 'k0', cerrada=True)
    for s in (-1, 1):
        e = elipse(s * 10, -42, 10, 10); L.mancha(e, 'bo', papel=False, claro='bo'); L.pluma(e, .75, 'k0', cerrada=True)
        L.mancha(elipse(s * 10, -42, 4.6, 4.6), 'k0', papel=False)
    b = [(-3, -38), (3, -38), (0, -27, 1)]; L.mancha(b, 'r2', papel=False); L.pluma(b, .6, 'k0', cerrada=True)
    for s in (-1, 1):
        for k in (-3, 0, 3): L.pluma([(s * 8 + k, 3), (s * 8 + k * 1.4, 9)], .7, 'k0')


def urraca(L):
    t = [(-14, -14), (-40, 6), (-66, 24), (-60, 30, 1), (-32, 14), (-8, -4)]; L.mancha(t, 'k0', claro='s0'); L.pluma(t, .8, 'k0', cerrada=True); L.blanco([(-18, -8), (-50, 17)], .4, color='s2')
    c = [(-16, -12), (-10, -28), (4, -42), (16, -56), (26, -54), (30, -44), (28, -28), (18, -12), (2, -4)]
    L.mancha(c, 'bo', claro='bo', oscuro='g9'); L.pluma(c, .9, 'k0', cerrada=True)
    h = [(8, -46), (14, -60), (28, -62), (36, -52), (30, -42), (22, -38), (10, -40)]; L.mancha(h, 'k0', claro='s0'); L.pluma(h, .8, 'k0', cerrada=True)
    a = [(0, -38), (10, -30), (6, -16), (-14, -6), (-26, -2, 1), (-14, -22)]; L.mancha(a, 'k0', claro='s0'); L.pluma(a, .8, 'k0', cerrada=True); L.blanco([(2, -30), (-6, -18), (-16, -8)], .45, color='s2')
    p = [(34, -54), (50, -48, 1), (33, -47)]; L.mancha(p, 'k3'); L.pluma(p, .7, 'k0', cerrada=True)
    L.mancha(elipse(26, -53, 3, 3), 'bo', papel=False); L.mancha(elipse(26.5, -53, 1.4, 1.4), 'k0', papel=False)
    for x in (4, 12): L.pluma([(x, -6), (x + 1, 2), (x + 6, 3)], .75, 'k0')
    # el trapo rojo
    r = miembro([(48, -48), (54, -34), (48, -20), (56, -6), (50, 6)], [5, 9, 8, 9, 3]); L.mancha(r, 'r2', claro=mez('r2', 'p1', .4)); L.pluma(r, .75, 'k0', cerrada=True); L.pluma([(53, -36), (49, -22), (54, -10)], .45, 'k0')


def garza(L):
    for x, d in ((-4, -3), (6, 4)): L.pluma([(x, -44), (x + d * .4, -22), (x, -2)], 1.1, 'r2'); L.pluma([(x + 1.6, -44), (x + d * .4 + 1.6, -22), (x + 1.6, -2)], .5, 'k0')
    c = [(-20, -62), (-6, -72), (12, -70), (24, -58), (40, -44, 1), (18, -42), (-4, -42), (-18, -50)]
    m = L.mancha(c, 's2', claro='bo', oscuro='s1'); L.pelos(m, 340, 12, (1.5, 2.5), color='s0', w=.45); L.pluma(c, .95, 'k0', cerrada=True)
    n = miembro([(-14, -58), (-28, -72), (-16, -88), (-24, -104), (-32, -106)], [15, 11, 8, 8, 10]); L.mancha(n, 'bo', claro='bo'); L.pluma(n, .85, 'k0', cerrada=True)
    p = [(-34, -110), (-62, -98, 1), (-34, -101)]; L.mancha(p, 'k5'); L.pluma(p, .7, 'k0', cerrada=True)
    L.pluma([(-28, -110), (-12, -116), (-2, -110)], .7, 'k0'); L.mancha(elipse(-31, -107, 2, 2), 'k0', papel=False)
    f = [(-60, -102), (-54, -92), (-56, -78), (-50, -70, 1), (-64, -70, 1), (-61, -80), (-66, -92)]; L.mancha(f, 's1', claro='s2'); L.pluma(f, .7, 'k0', cerrada=True)


def olas(L, x0, x1, y, filas=2):
    for k in range(filas):
        x = x0 + k * 2.5
        while x < x1:
            L.pluma([(x, y + k * 3), (x + 2, y - 2 + k * 3), (x + 4.5, y - 1.4 + k * 3), (x + 4, y + .4 + k * 3), (x + 6, y + k * 3)], .7, 's2' if k % 2 else 'bo', capa='las dos', boceto='k4'); x += 6


def nido(L):
    for s, x in ((-1, -20), (0, 0), (1, 20)):
        c = [(x - 8, -20), (x - 7, -36), (x, -43), (x + 8, -36), (x + 8, -20)]; L.mancha(c, 'bo' if s else 'p1', claro='bo', oscuro='p0'); L.pluma(c, .8, 'k0', cerrada=True)
        for p in ([(x - 5, -40), (x - 9, -56, 1), (x + 1, -43)], [(x + 1, -42), (x + 10, -53, 1), (x + 7, -38)]): L.mancha(p, 'r2'); L.pluma(p, .7, 'k0', cerrada=True)
        L.mancha(elipse(x - 1, -33, 2, 2), 'k0', papel=False)
    c = [(-40, -22), (-34, -4), (-16, 8), (16, 8), (34, -4), (40, -22), (20, -16), (0, -14), (-20, -16)]
    m = L.mancha(c, 'k4', claro='p0', oscuro='k2')
    for k in range(4):
        L.pluma([(-36 + k * 3, -16 + k * 6), (-12, -8 + k * 5), (12, -8 + k * 5), (36 - k * 3, -16 + k * 6)], .55, 'k0')
    for k in range(9): L.pluma([(-34 + k * 8, -16 + abs(k - 4) * -1.0), (-29 + k * 8, -6), (-31 + k * 8, 4)], .5, 'k1' if k % 2 else 'bo', capa='pin')
    L.pluma(c, .95, 'k0', cerrada=True)
    for x, y, g in ((-40, -20, 160), (40, -18, 30), (-34, -2, 200), (34, 0, -20)):
        a = math.radians(g); L.pluma([(x, y), (x + 9 * math.cos(a), y - 9 * math.sin(a))], .7, 'k0')


def caracol(L):
    b = [(-46, -14), (-50, -30), (-42, -36), (-34, -24), (-20, -12), (16, -10), (44, -2, 1), (30, 4), (-20, 5), (-38, 2)]
    m = L.mancha(b, 'p0', claro='bo', oscuro='k5'); L.pluma(b, .95, 'k0', cerrada=True)
    for q in ([(-48, -32), (-56, -48)], [(-43, -35), (-44, -52)]): L.pluma(q, .75, 'k0'); L.mancha(elipse(q[1][0], q[1][1], 2.6, 2.6), 'k0', papel=False)
    s = elipse(4, -30, 30, 27, -8); m = L.mancha(s, 's1', claro='s2', oscuro='s0'); L.sombra(s, m, color='k0', largo=(1.5, 2.6)); L.pluma(s, 1.05, 'k0', cerrada=True)
    e = [(4 + (26 - k * 1.35) * math.cos(k * .52 + 1.2), -30 + (23 - k * 1.2) * math.sin(k * .52 + 1.2)) for k in range(18)]
    L.pluma(e, .85, 'k0'); L.blanco([(4 + (22 - k * 1.3) * math.cos(k * .52 + 1.2), -30 + (19 - k * 1.1) * math.sin(k * .52 + 1.2)) for k in range(14)], .5)
    # la casa: una puerta y su humo
    L.mancha([(14, -10), (14, -22), (20, -27), (26, -22), (25, -12)], 'k0', papel=False); t = [(12, -54), (12, -66), (21, -66), (21, -51)]; L.mancha(t, 'r2', recta=True); L.pluma(t, .7, 'k0', cerrada=True, recta=True)
    L.blanco([(17, -68), (22, -74), (16, -79), (22, -86)], .55, color='g9')


def paloma(L):
    # el caliz
    c = [(-44, -30), (-42, -14), (-32, -6), (-20, -14), (-18, -30)]; L.mancha(c, 'k5', claro='bo', oscuro='k4'); L.pluma(c, .85, 'k0', cerrada=True)
    p = [(-34, -8), (-33, 2), (-42, 8, 1), (-20, 8, 1), (-29, 2), (-28, -8)]; L.mancha(p, 'k5', claro='bo'); L.pluma(p, .8, 'k0', cerrada=True)
    a = elipse(-31, -30, 13, 3.6); L.mancha(a, 'v1', papel=False, claro='v1'); L.pluma(a, .7, 'k0', cerrada=True)
    t = [(30, -18), (56, -4), (60, 6, 1), (44, 4), (22, -6)]; L.mancha(t, 'bo', oscuro='g9'); L.pluma(t, .8, 'k0', cerrada=True)
    b = [(-22, -46), (-12, -52), (0, -46), (16, -38), (34, -22), (30, -6), (12, 2), (-4, -8), (-10, -26), (-16, -34)]
    m = L.mancha(b, 'bo', claro='bo', oscuro='g9'); L.sombra(b, m, color='s1', largo=(1, 2)); L.pluma(b, .95, 'k0', cerrada=True)
    w = [(4, -34), (22, -30), (44, -14), (50, -6, 1), (24, -8), (8, -18)]; L.mancha(w, 's2', claro='bo', oscuro='s1'); L.pluma(w, .8, 'k0', cerrada=True); L.pluma([(14, -22), (38, -12)], .5, 'k0'); L.pluma([(12, -17), (30, -10)], .5, 'k0')
    pi = [(-21, -46), (-29, -33, 1), (-17, -40)]; L.mancha(pi, 'r2'); L.pluma(pi, .7, 'k0', cerrada=True); L.mancha(elipse(-14, -45, 2, 2), 'k0', papel=False)
    for x in (8, 16): L.pluma([(x, 0), (x, 8), (x - 4, 9)], .8, 'r2')


def serpiente(L):
    p = [(4, 62), (18, 50), (10, 38), (-12, 32), (-22, 16), (-8, 2), (14, -4), (22, -20), (8, -34), (-12, -40), (-18, -56), (-4, -68), (10, -66)]
    q = miembro(p, [1, 6, 9, 11, 12, 13, 13, 13, 12, 11, 10, 11, 12], 18)
    m = L.mancha(q, 'm1', claro=mez('m1', 'bo', .5), oscuro='m0'); L.sombra(q, m, color='k0', largo=(1, 2), paso=1.3)
    c = pareja(curva(p, False, 18), 6.5); N = normales(c)
    for (x, y), (nx, ny) in list(zip(c, N))[2:-2]: L.blanco([(x - nx * 3.6, y - ny * 3.6), (x + ny * 1.6, y - nx * 1.6), (x + nx * 3.6, y + ny * 3.6)], .42)
    L.pluma(q, 1, 'k0', cerrada=True)
    h = [(2, -76), (14, -76), (28, -68), (36, -60, 1), (22, -58), (8, -57), (0, -64)]; L.mancha(h, 'm1', claro=mez('m1', 'bo', .5)); L.pluma(h, .95, 'k0', cerrada=True); L.mancha(elipse(14, -69, 2.6, 2.6), 'bo', papel=False); L.mancha(elipse(14.6, -69, 1.2, 1.2), 'k0', papel=False)
    L.pluma([(33, -60), (20, -63)], .5, 'k0')
    for d in (-4, 3): L.pluma([(34, -61), (43, -60), (49, -60 + d)], .7, 'r2', boceto='k4')
    for d in (0, 5): L.pluma([(3 + d, -75), (-2 + d, -84), (3 + d, -86)], .7, 'k0')


def dibujar():
    L = Hoja(33)
    i = marco(L, 6, 6, 198, 206, 8.5, 'm0', 'k5', 'hojas')
    fondo(L, i, 'r1', claro=mez('r1', 'r2', .6), oscuro='r0', motivo='rombos', tinta='r2', veta=.5)
    # el suelo
    s = [(14.5, 197, 1), (14.5, 186), (26, 181), (40, 186), (56, 182), (78, 187), (100, 182), (122, 187), (146, 182), (166, 186), (190, 180), (190, 197, 1)]
    L.mancha(s, mez('m1', 'p0', .35), claro='p1', oscuro='m0', veta=.6); L.pluma(s[1:-1], 1.05, 'k0')
    for x in range(20, 186, 11):
        y = 189 + L.r.uniform(-1.5, 2); L.pluma([(x, y + 3), (x + 3, y - 2), (x + 8, y - 2.5), (x + 11, y + 1)], .6, 'k1', capa='pin'); L.pluma([(x + 3, y + 3.4), (x + 6, y + .6), (x + 9, y + 1)], .45, 'k2', capa='pin')
    regla(L, (14, 197), (190, 197), .9)
    mata(L, 30, 184, .62); mata(L, 182, 183, .7, 'm1', 'bo')

    # --- las astas, que se pintan con el ciervo; los animales las van habitando
    L.z = 1
    roleo(L, [(72, 119), (69, 107), (56, 99), (40, 94), (29, 82), (27, 68)], 5.2, 4)
    roleo(L, [(77, 119), (83, 108), (100, 101), (128, 99), (154, 95), (172, 82), (175, 68)], 5.2, 4)
    roleo(L, [(27, 70), (30, 52), (44, 41), (62, 43), (74, 56), (73, 72), (62, 82), (48, 81), (40, 74)], 4, 2)
    roleo(L, [(175, 70), (173, 52), (160, 41), (142, 42), (129, 54), (129, 71), (139, 82), (153, 82), (162, 75)], 4, 2)
    roleo(L, [(35, 48), (27, 43), (20, 45)], 3, 1.6)
    roleo(L, [(62, 43), (68, 37), (77, 38)], 3, 1.6)
    roleo(L, [(168, 47), (176, 42), (184, 44)], 3, 1.6)
    roleo(L, [(142, 42), (134, 36), (124, 38)], 3, 1.6)
    for x, y, g, t, c in ((45, 96, 30, 9, 'm1'), (31, 86, -170, 8, 'r2'), (27, 62, 200, 8, 'm1'), (74, 64, -10, 8, 'm1'), (66, 80, 60, 8, 's1'), (40, 74, -60, 6, 'm1'),
                          (112, 100, -30, 9, 'm1'), (146, 97, -40, 8, 's1'), (170, 86, 20, 8, 'm1'), (175, 60, -20, 8, 'm1'), (129, 64, 190, 8, 'm1'), (138, 81, 120, 8, 's1'), (162, 75, -120, 6, 'm1'),
                          (20, 45, 150, 6, 'm1'), (77, 38, 10, 6, 'm1'), (184, 44, 20, 5, 'm1'), (124, 38, 170, 6, 'm1')):
        hoja_vid(L, x, y, g, t, c, 'bo')

    # --- quien vive en cada vuelta
    L.z = 2
    with L.en(31, 118, .27): liebre(L)
    for k in range(3): L.blanco([(15 + k * 2, 100 + k * 4), (24, 99 + k * 4), (28 + k * 4, 101 + k * 3)], .4, color='p0') if k < 1 else None
    L.z = 3
    with L.en(31, 39, .31): erizo(L)
    L.z = 4
    with L.en(51, 77, .39): buho(L)
    L.z = 5
    with L.en(70, 35.5, .3): urraca(L)
    L.z = 6
    with L.en(168, 132, .32): garza(L)
    olas(L, 154, 184, 131)
    L.z = 7
    with L.en(151, 74, .42): nido(L)
    L.z = 8
    with L.en(169, 40.5, .3): caracol(L)
    L.z = 9
    with L.en(133, 34.5, .3): paloma(L)
    L.z = 10
    with L.en(100, 69, .5): serpiente(L)
    L.z = 1
    with L.en(122, 191, .272, 0, 660, 592): ciervo(L)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: pintada, sin aprender y a medias, x4
    import sys
    muestra(dibujar(), sys.argv[1])
