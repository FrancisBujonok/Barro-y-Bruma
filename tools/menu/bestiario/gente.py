"""Los hombres y los perros de las laminas: monteros de tunica corta, como en los libros de caza."""
from taller import *

PIEL = mez('bo', 'p1', .55)


def cabeza(L, x, y, giro=0, espejo=False, pelo='k3', gorro=None, grita=False, esc=1.0):
    with L.en(x, y, esc, giro, espejo=espejo):
        c = [(-6, 9), (-8, -2), (-3, -11), (5, -12), (9, -7), (9, -3), (13, 2, 1), (9, 4), (9.5, 8), (6, 12), (0, 13)]
        L.mancha(c, PIEL, claro='bo', oscuro='p0'); L.pluma(c, .75, 'k0', cerrada=True)
        L.mancha(elipse(6, -1, 1.5, 1.8), 'k0', papel=False); L.pluma([(3, -5), (6, -6), (9, -5)], .45, 'k0')
        if grita: L.mancha(elipse(7, 7, 2.2, 2.8), 'r0', papel=False)
        else: L.pluma([(9, 6), (6, 6.4)], .5, 'r1', boceto='k4')
        if gorro:
            g = [(10, -8), (4, -17), (-6, -17), (-13, -7), (-13, 6), (-9, 14, 1), (-5, 4), (-4, -4), (2, -8)]
            m = L.mancha(g, gorro); L.pluma(g, .8, 'k0', cerrada=True); L.blanco([(-1, -14), (-9, -9), (-10, 3)], .4)
        else:
            g = [(9, -9), (4, -16), (-6, -15), (-12, -6), (-12, 6), (-7, 11), (-4, 3), (-3, -5), (4, -8)]
            L.mancha(g, pelo, claro=mez(pelo, 'p1', .3)); L.pluma(g, .75, 'k0', cerrada=True); L.pluma([(-1, -12), (-8, -5), (-9, 5)], .4, 'k0')


def pierna(L, p, color, w=9):
    q = miembro(p, [w * 1.2, w * .95, w * .65]); L.mancha(q, color, claro=mez(color, 'p1', .3)); L.pluma(q, .75, 'k0', cerrada=True)
    (x0, y0), (x, y) = p[-2], p[-1]
    d = math.dist((x0, y0), (x, y)); ux, uy = (x - x0) / d, (y - y0) / d
    return ux, uy, x, y


def zapato(L, x, y, gx, gy, color='k1'):
    """(gx, gy): hacia donde mira la punta."""
    l = math.hypot(gx, gy); gx, gy = gx / l, gy / l; nx, ny = -gy, gx
    s = [(x - gx * 3 - nx * 3, y - gy * 3 - ny * 3), (x + gx * 5 - nx * 2.5, y + gy * 5 - ny * 2.5), (x + gx * 14, y + gy * 14, 1), (x + gx * 4 + nx * 3, y + gy * 4 + ny * 3), (x - gx * 4 + nx * 3, y - gy * 4 + ny * 3)]
    L.mancha(s, color); L.pluma(s, .7, 'k0', cerrada=True)


def brazo(L, p, color, mano=True, w=9):
    q = miembro(p, [w, w * .9, w * .75]); L.mancha(q, color, claro=mez(color, 'p1', .3), oscuro=mez(color, 'k0', .4)); L.pluma(q, .75, 'k0', cerrada=True)
    if mano:
        x, y = p[-1]; h = elipse(x, y, 4, 4, 0, 12); L.mancha(h, PIEL); L.pluma(h, .7, 'k0', cerrada=True)


def hombre(L, tunica, calzas, b1, b2, p1, p2, z1=(1, 0), z2=(1, 0), cab=(2, -88, 0), gorro=None, pelo='k3', grita=False, medio=None, cinto='k1'):
    """Pies en (0, 0), unas 100 unidades de alto, mirando a la derecha. b: brazos (hombro, codo, mano); p: piernas; el 2 es el de atras."""
    osc = mez(tunica, 'k0', .4)
    if b2: brazo(L, b2, osc)
    for p, z, c in ((p2, z2, mez(calzas, 'k0', .3)), (p1, z1, calzas)):
        pierna(L, p, c); zapato(L, p[-1][0], p[-1][1], *z)
    t = [(-6, -76), (4, -78), (12, -72), (13, -58), (9, -48), (14, -34), (19, -22, 1), (8, -25), (-2, -21), (-10, -25), (-18, -20, 1), (-13, -36), (-10, -50), (-14, -64)]
    m = L.mancha(t, tunica, claro=mez(tunica, 'p1', .35), oscuro=osc); L.sombra(t, m, color=osc, largo=(1.2, 2.2))
    for a, b in (((-6, -46), (-10, -28)), ((1, -46), (0, -25)), ((6, -46), (11, -28))): L.pluma([a, ((a[0] + b[0]) / 2 - 1, (a[1] + b[1]) / 2), b], .5, 'k0', capa='las dos', boceto='k4')
    L.pluma(t, .9, 'k0', cerrada=True); L.blanco([(-9, -68), (-10, -58), (-6, -51)], .45); L.pluma([(-11, -49), (0, -46.5), (10, -48.5)], 1.1, cinto)
    if medio: medio()
    cabeza(L, *cab[:2], cab[2], gorro=gorro, pelo=pelo, grita=grita)
    if b1: brazo(L, b1, tunica)


def asta(L, a, b, color='k4', w=3.2, regaton=True):
    q = miembro([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], [w, w, w]); L.mancha(q, color, claro='p0'); L.pluma(q, .65, 'k0', cerrada=True)


def lebrel(L, color='bo', patas='corre', collar=None, lengua=False, orejas=True):
    """Un perro de caza mirando a la derecha: grupa en (0, -38), hocico en (100, -52)."""
    osc = mez(color, 'k2', .45)
    P = dict(corre=(([(8, -30), (-10, -22), (-22, -8), (-32, -4)], [(16, -28), (2, -14), (-14, 0), (-22, 2)]), ([(62, -26), (78, -18), (94, -16), (104, -10)], [(58, -24), (72, -10), (88, -4), (98, 2)])),
             parado=(([(10, -28), (2, -16), (8, -6), (6, 0)], [(20, -28), (14, -14), (20, -5), (18, 1)]), ([(60, -24), (62, -10), (62, 0)], [(54, -24), (52, -10), (50, 1)])))[patas]
    for k, (tras, dela) in enumerate(((P[0][0], P[1][0]), (P[0][1], P[1][1]))):
        for p, a in ((tras, [17, 9, 5, 5]), (dela, [12, 7, 5, 5])):
            if k == 0:
                q = miembro(p, a); L.mancha(q, osc); L.pluma(q, .7, 'k0', cerrada=True)
    cola = miembro([(2, -38), (-14, -46), (-24, -58), (-18, -68)], [6, 5, 4, 1.5]); L.mancha(cola, color); L.pluma(cola, .7, 'k0', cerrada=True)
    c = [(-2, -30), (2, -40), (20, -45), (42, -43), (58, -50), (68, -64), (80, -67), (90, -60), (102, -54), (102, -49), (90, -46), (80, -43), (72, -30), (62, -19), (48, -20), (32, -29), (18, -24), (6, -22)]
    m = L.mancha(c, color, claro='bo', oscuro=osc); L.sombra(c, m, color=mez(color, 'k0', .6), largo=(1.2, 2.4)); L.pluma(c, .95, 'k0', cerrada=True)
    for p, a in ((P[0][1], [20, 10, 6, 6]), (P[1][1], [14, 8, 6, 6])):
        q = miembro(p, a); L.mancha(q, color, claro='bo', oscuro=osc); L.pluma(q, .8, 'k0', cerrada=True)
    for x in (38, 43, 48): L.pluma([(x, -38), (x - 2, -32), (x, -26)], .45, 'k0', boceto='k4')
    if orejas:
        o = [(72, -64), (66, -56), (68, -44), (75, -48), (78, -60)]; L.mancha(o, osc); L.pluma(o, .8, 'k0', cerrada=True)
    L.mancha(elipse(86, -57, 2.2, 2.2), 'k0', papel=False); L.mancha(elipse(102, -52, 2.4, 2.4), 'k0', papel=False); L.pluma([(101, -49), (90, -50)], .5, 'k0')
    if lengua:
        l = [(94, -48), (99, -40), (95, -33), (90, -38), (90, -47)]; L.mancha(l, 'r2'); L.pluma(l, .65, 'k0', cerrada=True)
    if collar:
        q = miembro([(58, -50), (66, -42), (74, -36)], [6, 6, 6]); L.mancha(q, collar); L.pluma(q, .75, 'k0', cerrada=True)
        for x, y in ((56, -55), (62, -52), (70, -47), (78, -42), (58, -43), (66, -36), (72, -31)):
            dx, dy = x - 66, y - 43; l = math.hypot(dx, dy) or 1
            s = [(x - 2, y + 1.6), (x + dx / l * 6, y + dy / l * 6, 1), (x + 2, y - 1.6)]; L.mancha(s, 'g9'); L.pluma(s, .55, 'k0', cerrada=True)
