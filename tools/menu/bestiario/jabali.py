"""Del jabali (Acero). La caceria, vista como en los libros de monteria: el jabali en el medio y todos alrededor.
Zonas: 1 el jabali, 2 el perro de la carlanca, 3 el montero caido, 4 el de la maza, 5 el que salio volando, 6 la lanza que se partio
contra el cuero, 7 el perro ensartado, 8 el del cuerno, 9 el perro sin aliento, 10 el que sostiene la lanza."""
from gente import *

CERDA = mez('k4', 'k3', .35)


def jabali(L):
    def pata(p, a, atras=False):
        q = miembro(p, a); m = L.mancha(q, 'k3' if atras else CERDA, claro='k5', oscuro='k2'); L.pluma(q, .95, 'k0', cerrada=True)
        x, y = p[-1]; h = [(x - 12, y - 10), (x + 10, y - 10), (x + 26, y + 10, 1), (x + 6, y + 6), (x - 14, y + 11, 1)]
        L.mancha(h, 'k1'); L.pluma(h, .75, 'k0', cerrada=True); L.blanco([(x + 2, y - 5), (x + 6, y + 5)], .35)
        if not atras: L.blanco([(p[1][0] - 8, p[1][1]), (p[2][0] - 7, p[2][1])], .4)
    pata([(350, 420), (330, 470), (352, 520), (346, 584)], [90, 42, 26, 24], True)
    pata([(640, 420), (690, 460), (736, 470), (752, 510)], [80, 42, 26, 24], True)
    L.pluma([(252, 352), (214, 372), (176, 350), (166, 322), (188, 316), (194, 340), (168, 372), (146, 398)], 1.5, 'k0'); L.pluma([(252, 352), (214, 372), (176, 350), (166, 322), (188, 316), (194, 340), (168, 372), (146, 398)], .6, 'k4', capa='pin')
    # la cresta, pluma por pluma
    lomo = [(256, 330), (284, 286), (328, 254), (400, 232), (480, 218), (570, 214), (650, 232), (710, 262), (752, 292)]
    c = pareja(curva(lomo), 5.0); N = normales(c)
    cr = [tuple(v) for v in c] + [tuple(v) for v in (c + N * -1 * (18 + 30 * np.sin(np.linspace(.35, 2.8, len(c))))[:, None])[::-1]]
    L.mancha(cr, 'k1', claro='k3', suelto=.2)
    for k, ((x, y), (nx, ny)) in enumerate(zip(c, N)):
        h = 26 + 34 * math.sin(.35 + 2.45 * k / len(c)) + L.r.uniform(-6, 6)
        L.pluma([(x, y), (x - nx * h * .6 - 5, y - ny * h * .6), (x - nx * h - 16, y - ny * h)], .75, 'k0', puntas=.15, tiembla=.05)
    cuerpo = [(250, 372), (254, 326), (286, 284), (330, 254), (400, 234), (480, 220), (570, 216), (650, 234), (712, 266), (752, 300), (764, 360), (740, 408), (700, 424), (640, 440), (560, 446), (470, 440), (390, 420), (330, 424), (276, 414)]
    m = L.mancha(cuerpo, CERDA, claro='k5', oscuro='k2'); L.sombra(cuerpo, m, color='k1', largo=(2.5, 5))
    L.pelos(m, lambda x, y: 170 + (x - 95) * .25, 130, (1.6, 3.2), color='k1', w=.45, lejos=1.7); L.pelos(m, lambda x, y: 170 + (x - 95) * .25, 30, (1.4, 2.6), color='p1', w=.4, lejos=3)
    L.pluma(cuerpo, 1.2, 'k0', cerrada=True)
    L.blanco(elipse(640, 330, 50, 54), .45, cerrada=True); L.blanco([(632, 334), (628, 316), (648, 310), (654, 330), (638, 344)], .45); L.pluma([(590, 300), (572, 350), (596, 410)], .75, 'k0')
    L.pluma([(372, 414), (356, 360), (380, 312)], .75, 'k0')
    # el corazon, abierto a la vista
    pata([(290, 372), (268, 456), (292, 520), (280, 592)], [104, 50, 28, 26])
    pata([(610, 410), (640, 478), (690, 512), (694, 566)], [84, 44, 28, 26])
    k = [(470, 372, 1), (440, 338), (430, 306), (448, 290), (468, 304), (472, 312, 1), (480, 298), (502, 290), (514, 310), (500, 344)]
    L.mancha(k, 'r2', claro=mez('r2', 'p1', .4), oscuro='r1'); L.pluma(k, .95, 'k0', cerrada=True); L.blanco([(442, 318), (444, 304), (456, 300)], .55)
    # la cabeza baja, los colmillos
    for o in ([(748, 268), (738, 220), (770, 196, 1), (790, 236), (786, 272)], [(790, 262), (806, 214), (832, 204, 1), (830, 246), (814, 280)]):
        L.mancha(o, CERDA, oscuro='k2'); L.pluma(o, .95, 'k0', cerrada=True); L.mancha([(o[1][0] + 8, o[1][1] + 6), (o[2][0], o[2][1] + 14), (o[3][0] - 8, o[3][1])], 'r1', papel=False)
    cab = [(728, 300), (760, 264), (800, 264), (836, 296), (872, 340), (918, 384), (934, 400), (926, 424), (904, 428), (860, 424), (810, 428), (764, 424), (736, 390)]
    m = L.mancha(cab, CERDA, claro='k5', oscuro='k2'); L.sombra(cab, m, color='k1', largo=(1.5, 3)); L.pelos(m, 150, 24, (1.2, 2.4), color='k1', w=.42)
    L.pluma(cab, 1.15, 'k0', cerrada=True); L.pluma([(920, 420), (880, 402), (836, 398)], .75, 'k0')
    j = [(914, 380), (938, 390), (940, 418), (922, 430), (908, 410)]; L.mancha(j, 'r2'); L.pluma(j, .85, 'k0', cerrada=True); L.mancha(elipse(926, 402, 5, 7), 'k0', papel=False)
    for t in ([(884, 416), (902, 392), (900, 352), (882, 326, 1), (880, 356), (866, 392), (862, 412)], [(848, 416), (858, 392), (852, 364, 1), (842, 386), (832, 408)]):
        L.mancha(t, 'bo', claro='bo'); L.pluma(t, .9, 'k0', cerrada=True)
    e = elipse(820, 336, 15, 11, 30); L.mancha(e, 'bo', papel=False); L.pluma(e, .75, 'k0', cerrada=True); L.mancha(elipse(824, 338, 6, 6), 'r1', papel=False); L.pluma([(798, 320), (816, 312), (840, 324)], .95, 'k0')


def dibujar():
    L = Hoja(57)
    i = marco(L, 6, 6, 198, 206, 8.5, 'r2', 'k5', 'dientes')
    fondo(L, i, 'm0', claro=mez('m0', 'm1', .5), oscuro=mez('m0', 'k1', .4), motivo='rombos', tinta='m1', veta=.5)
    fondo_y = [(14.5, 197, 1), (14.5, 172), (30, 165), (48, 170), (70, 163), (94, 168), (118, 162), (142, 168), (164, 163), (190, 169), (190, 197, 1)]
    L.mancha(fondo_y, 'k4', claro='k5', oscuro='k3', veta=.6); L.pluma(fondo_y[1:-1], 1, 'k0')
    for _ in range(34):
        x, y = L.r.uniform(17, 182), L.r.uniform(174, 194); L.pluma([(x, y), (x + 2.4, y - 2.4), (x + 5.6, y - 1.2)], .6, 'k2', capa='pin')
    regla(L, (14, 197), (190, 197), .9)
    # --- 4: el de la maza
    L.z = 4
    with L.en(38, 82, .56):
        hombre(L, 's1', 'r1', [(8, -70), (22, -86), (16, -104)], [(-8, -70), (8, -60), (22, -56)], [(4, -28), (14, -16), (10, -2)], [(-6, -28), (-14, -14), (-20, -2)], cab=(4, -89, 6), gorro=None, pelo='k4')
        asta(L, (6, -108), (38, -112), 'k4', 4)
        m = elipse(46, -113, 9, 8, 0, 12); L.mancha(m, 'g8', claro='bo', oscuro='g6'); L.pluma(m, .9, 'k0', cerrada=True)
        for k in range(8):
            a = k * math.pi / 4 + .2; s = [(46 + 8 * math.cos(a - .3), -113 + 7 * math.sin(a - .3)), (46 + 15 * math.cos(a), -113 + 14 * math.sin(a), 1), (46 + 8 * math.cos(a + .3), -113 + 7 * math.sin(a + .3))]
            L.mancha(s, 'g8'); L.pluma(s, .6, 'k0', cerrada=True)
        brazo(L, [(8, -70), (22, -86), (16, -106)], 's1')
    # --- 5: el que salio volando
    L.z = 5
    with L.en(117, 41, .54, 128, 0, -52):
        hombre(L, 'r2', 'k3', [(8, -70), (26, -78), (38, -92)], [(-8, -70), (-26, -80), (-34, -96)], [(4, -28), (20, -20), (28, -6)], [(-6, -28), (-10, -10), (-26, -2)], z1=(1, .2), z2=(-.6, 1), cab=(0, -89, -14), gorro='s2', grita=True)
    for p in ([(88, 64), (92, 57), (93, 50)], [(82, 58), (86, 52), (87, 46)]): L.blanco(p, .55, color='k5')
    # --- 8: el del cuerno
    L.z = 8
    with L.en(174, 82, .56, 0, espejo=True):
        hombre(L, 's2', 'k3', None, [(-8, -70), (6, -62), (16, -74)], [(4, -28), (8, -14), (6, -2)], [(-6, -28), (-10, -14), (-12, -2)], cab=(2, -89, -8), gorro='r2')
        c = miembro([(13, -84), (24, -82), (36, -90), (42, -104)], [2.5, 5, 9, 14]); L.mancha(c, 'bo', claro='bo', oscuro='k5'); L.pluma(c, .85, 'k0', cerrada=True); b = elipse(43, -106, 7.5, 3.4, -20); L.mancha(b, 'k1'); L.pluma(b, .8, 'k0', cerrada=True)
        for q in ([(24, -86), (25, -78)], [(33, -92), (37, -83)]): L.pluma(q, 1, 'r1')
        brazo(L, [(8, -70), (24, -68), (26, -80)], 's2')
    # --- 1
    L.z = 1
    with L.en(95, 122, .158, -9, 560, 400): jabali(L)
    # --- 2: el perro de la carlanca, prendido de la grupa
    L.z = 2
    with L.en(17, 154, .43, -20, 0, 0): lebrel(L, 'bo', 'corre', collar='r2')
    # --- 6: la lanza partida contra el cuero
    L.z = 6
    with L.en(0, 0):
        asta(L, (52, 164), (69, 142), 'k4', 2.4)
        asta(L, (71, 137), (78, 127), 'k4', 2.4)
        for p in ([(69, 143), (72, 141.4)], [(68, 141), (70, 138)], [(70.5, 139), (68, 137)], [(72, 139.5), (74.4, 139)]): L.pluma(p, .75, 'k0')
        h = [(75.6, 128.4), (77.5, 121.5), (83.5, 117.5, 1), (82.6, 124.5), (79.6, 130.6)]; L.mancha(h, 'g9', claro='bo'); L.pluma(h, .85, 'k0', cerrada=True); L.pluma([(78, 129), (82, 120)], .4, 'k0')
        for g in (200, 160, 110, 60): a = math.radians(g); L.pluma([(82 + 4 * math.cos(a), 117 - 3 * math.sin(a)), (82 + 7.5 * math.cos(a), 117 - 6 * math.sin(a))], .6, 'k1')
    # --- 3: el caido
    L.z = 3
    with L.en(62, 192, .52, -84, 0, 0):
        hombre(L, 'r1', 's1', [(8, -70), (26, -62), (36, -50)], [(-8, -70), (14, -84), (30, -86)], [(4, -28), (24, -26), (22, -6)], [(-6, -28), (-4, -12), (-6, 0)], z1=(1, .3), z2=(1, -.3), cab=(0, -89, 10), pelo='p0', grita=True)
    # --- 7: el perro ensartado, panza arriba
    L.z = 7
    with L.en(106, 179, .4, 186, 50, -34): lebrel(L, 'p0', 'parado', lengua=True)
    for p in ([(101, 173), (102, 178), (100.6, 182)], [(104, 173), (105, 180)], [(107, 174), (107.6, 177)]): L.pluma(p, .9, 'r1', boceto='k4')
    # --- 9: el perro sin aliento
    L.z = 9
    with L.en(147, 195, .43, 0, 0, 0): lebrel(L, 'g9', 'parado', lengua=True)
    for k in range(2): L.blanco([(193 + k * 2.6, 172 - k * 1.5), (195 + k * 2.8, 169 - k), (194 + k * 3, 166 - k)], .6, color='k3')
    # --- 10: la lanza y el que la sostiene
    L.z = 10
    asta(L, (199, 139), (119, 121.4), 'p0', 3)
    asta(L, (138.8, 120), (136.6, 131.4), 'g8', 2.6)
    for k, h in ((0, 5), (2, 8), (4, 4)): L.pluma([(116 + k, 122), (116.4 + k, 122 + h)], .9, 'r2', boceto='k4')
    with L.en(178, 171, .66, 0, espejo=True):
        hombre(L, 'r2', 's1', None, [(-6, -68), (6, -56), (20, -52)], [(6, -28), (22, -18), (24, -2)], [(-6, -28), (-16, -14), (-26, -2)], cab=(6, -88, 4), gorro='s1', cinto='k1')
    asta(L, (203, 139.8), (164, 131.3), 'p0', 3)
    with L.en(178, 171, .66, 0, espejo=True):
        brazo(L, [(6, -68), (-4, -54), (-14, -52)], 'r2'); h = elipse(20, -54, 4, 4, 0, 12); L.mancha(h, PIEL); L.pluma(h, .7, 'k0', cerrada=True)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: pintada, sin aprender y a medias, x4
    import sys
    muestra(dibujar(), sys.argv[1])
