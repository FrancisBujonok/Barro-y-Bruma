"""De la mandragora (Botica). La raiz con forma de hombre, sacada de la tierra a medias; el perro atado al pie corre a su plato y la arranca.
Zonas: 1 la cabeza y las hojas, 2 la luna de cortar y su hombro, 3 el tarro en el vientre, 4 el hombro vendado, 5 la mano del cuchillo,
6 la mano del hierro al rojo, 7 la pierna del gotero, 8 la pierna que suda, 9 la mandragora chica con el trapo, 10 el perro."""
from gente import *

RAIZ = mez('p0', 'k5', .3)
OSC = mez('r2', 'k4', .5)


def raiz(L, p, a, puntas=True, color=None, pelos=True):
    """Un pedazo de raiz: contorno desparejo, arrugas que la cruzan y barbas finas."""
    c = pareja(curva(p, False, 14), .8); n = len(c)
    w = np.interp(np.linspace(0, len(a) - 1, n), range(len(a)), a) / 2
    r = np.convolve(L.nr.standard_normal(n + 12), np.ones(7) / 7, 'same')[6:6 + n]
    r2 = np.convolve(L.nr.standard_normal(n + 12), np.ones(7) / 7, 'same')[6:6 + n]
    N = normales(c)
    q = [tuple(v) for v in c + N * (w * (1 + r * .22))[:, None]] + [tuple(v) for v in (c - N * (w * (1 + r2 * .22))[:, None])[::-1]]
    q = q[::4]
    m = L.mancha(q, color or RAIZ, claro='p1', oscuro=OSC); L.sombra(q, m, color='r1', largo=(1, 2.2), alfa=.6)
    L.pluma(q, .95, 'k0', cerrada=True)
    k = 5; s = 1
    while k < n - 4:
        if w[k] > 1.4:
            x, y = c[k]; nx, ny = N[k] * s; tx, ty = N[k][1], -N[k][0]; u = w[k]
            L.pluma([(x + nx * u, y + ny * u), (x + nx * u * .3 + tx * .9, y + ny * u * .3 + ty * .9), (x - nx * u * .35 + tx * .5, y - ny * u * .35 + ty * .5)], .55, 'k1', boceto='k4')
        k += int(L.r.uniform(4, 7)); s = -s
    if pelos:
        for _ in range(int(n / 11)):
            k = L.r.randrange(4, n - 2); s = L.r.choice((-1, 1)); x, y = c[k]; nx, ny = N[k] * s
            l = L.r.uniform(2.5, 5.5); L.pluma([(x + nx * w[k], y + ny * w[k]), (x + nx * (w[k] + l * .5) + .6, y + ny * (w[k] + l * .5)), (x + nx * (w[k] + l), y + ny * (w[k] + l) + 1.2)], .5, 'k1', puntas=.2, boceto='k4')
    return m


def dedos(L, x, y, giro, n=4, l=9):
    for k in range(n):
        g = math.radians(giro + (k - (n - 1) / 2) * 27 + L.r.uniform(-5, 5)); t = l * L.r.uniform(.75, 1.15); s = L.r.uniform(-.25, .25)
        p = [(x, y), (x + math.cos(g) * t * .5, y + math.sin(g) * t * .5), (x + math.cos(g + s) * t, y + math.sin(g + s) * t)]
        q = miembro(p, [2.8, 2, .5]); L.mancha(q, RAIZ, claro='p1'); L.pluma(q, .7, 'k0', cerrada=True)


def cara(L, x, y, e=1.0, trapo=False):
    with L.en(x, y, e):
        c = [(0, -17), (10, -15), (15, -7), (14, 4), (9, 14), (0, 19), (-9, 14), (-14, 4), (-15, -7), (-10, -15)]
        m = L.mancha(c, RAIZ, claro='bo', oscuro=OSC); L.sombra(c, m, color='r1', largo=(1, 2), alfa=.6); L.pluma(c, 1.05, 'k0', cerrada=True)
        for s in (-1, 1):
            o = [(s * 2.5, -3), (s * 6, -6), (s * 11, -3), (s * 7, -.5)]; L.mancha(o, 'bo', papel=False, claro='bo'); L.pluma(o, .7, 'k0', cerrada=True); L.mancha(elipse(s * 6.6, -3.2, 1.7, 2), 'k0', papel=False)
            L.pluma([(s * 2, -8), (s * 7, -10), (s * 12, -7)], .65, 'k0')
        if trapo:
            t = [(-13, 1), (-6, 2.5), (0, 1), (6, 2.5), (13, 1), (9, 14), (0, 21), (-9, 14)]; L.mancha(t, 'bo', claro='bo', oscuro='g9'); L.pluma(t, .8, 'k0', cerrada=True); L.pluma([(-6, 6), (0, 9), (6, 6)], .5, 'k0'); L.pluma([(-4, 11), (0, 13), (4, 11)], .5, 'k0')
            L.mancha(elipse(1, 7, 4, 3.4), 'v1', papel=False, claro='v1')
        else:
            L.pluma([(1.5, -3), (-1.5, 4), (2.5, 5)], .65, 'k0')
            b = elipse(0, 10.5, 4.6, 3.6); L.mancha(b, 'r0', papel=False); L.pluma(b, .75, 'k0', cerrada=True)
            L.pluma([(-9, 4), (-6, 8)], .45, 'k1', boceto='k4'); L.pluma([(9, 4), (6, 8)], .45, 'k1', boceto='k4'); L.pluma([(-6, -13), (0, -12), (6, -13)], .45, 'k1', boceto='k4')


def hoja(L, x, y, g, l, w, color='m1'):
    a = math.radians(g - 90); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    cae = .0035 * abs(g) * l
    P = lambda t, h: (x + ux * l * t + nx * h, y + uy * l * t + ny * h + cae * t * t)
    iz = [P(t, -w * f * (1 + .16 * (k % 2))) for k, (t, f) in enumerate(((.16, .42), (.3, .78), (.45, .96), (.6, .98), (.76, .72), (.9, .36)))]
    de = [P(t, w * f * (1 + .16 * (k % 2))) for k, (t, f) in enumerate(((.16, .42), (.3, .78), (.45, .96), (.6, .98), (.76, .72), (.9, .36)))]
    q = [P(0, 0) + (1,)] + iz + [P(1.02, 0) + (1,)] + de[::-1]
    m = L.mancha(q, color, claro=mez('m1', 'bo', .3), oscuro='m0'); L.sombra(q, m, color='k1', largo=(1, 2.2), alfa=.6)
    L.pluma(q, .95, 'k0', cerrada=True); L.pluma([P(.04, 0), P(.5, .5), P(.94, 0)], .8, 'k0'); L.blanco([P(.1, -1), P(.5, -.5), P(.85, -.8)], .45)
    for t in (.24, .4, .56, .7):
        for s in (-1, 1): L.pluma([P(t, 0), P(t + .07, s * w * .4), P(t + .13, s * w * .75)], .5, 'k0', boceto='k4')


def perro(L):
    with L.en(0, 0): lebrel(L, 'k3', 'corre', collar=None, lengua=True)


def dibujar():
    L = Hoja(84)
    i = marco(L, 6, 6, 198, 206, 8.5, 'r2', 'm0', 'perlas')
    fondo(L, i, 's1', claro='s2', oscuro='s0', motivo='cruces', tinta='g9', veta=.4)
    # hojas de atras y tierra
    with L.adentro_de(i):
        escamas(L, 12, 152, 190, 194, 'k4', tinta='k1', claro='k5', tam=15)

    # --- 2: la luna, y el hombro
    L.z = 2
    with L.en(35, 36, .56):
        g = [(8, -24), (-10, -20), (-22, -4), (-18, 14), (-2, 24), (14, 22), (2, 14), (-4, 6), (-8, 3, 1), (-3, -2), (-5, -8), (0, -17)]
        L.mancha(g, 'bo', claro='bo', oscuro='g9'); L.pluma(g, 1, 'k0', cerrada=True); L.pluma([(-10, -5), (-6, -7), (-3, -6)], .6, 'k0'); L.mancha(elipse(-7, -4, 1.7, 1.7), 'k0', papel=False); L.pluma([(-7, 9), (-4, 9)], .55, 'r1')
        for a in range(5): t = math.radians(120 + a * 30); L.pluma([(-2 + 26 * math.cos(t), 26 * math.sin(t)), (-2 + 32 * math.cos(t), 32 * math.sin(t))], .6, 'bo', boceto='k4')
    # --- las piernas y los pies
    L.z = 7
    raiz(L, [(94, 132), (85, 148), (83, 164), (74, 178), (56, 186), (42, 183), (34, 188)], [17, 14, 10, 7.5, 5, 3, 1])
    raiz(L, [(76, 176), (70, 188), (60, 194)], [4.5, 3, .8], pelos=False)
    raiz(L, [(82, 154), (68, 152), (58, 146)], [5, 3.4, 1.4], pelos=False)
    L.z = 8
    raiz(L, [(106, 132), (115, 148), (115, 166), (124, 180), (140, 186), (152, 182)], [17, 14, 10, 7.5, 4.5, 1])
    raiz(L, [(119, 174), (112, 186), (100, 191)], [4.5, 3, .8], pelos=False)
    # --- los brazos
    L.z = 2; raiz(L, [(88, 92), (72, 97), (58, 111)], [14, 11, 8.5])
    L.z = 4; raiz(L, [(112, 92), (128, 97), (144, 112)], [14, 11, 8.5])
    L.z = 5; raiz(L, [(59, 109), (47, 111), (39, 102), (36, 90)], [8.5, 8, 6.5, 5.5])
    L.z = 6; raiz(L, [(143, 110), (155, 111), (163, 102), (167, 90)], [8.5, 8, 6.5, 5.5])
    # --- el tronco
    L.z = 3
    t = [(93, 80), (85, 87), (87, 99), (87.5, 110), (83, 126), (86, 138), (100, 144), (113, 139), (118, 127), (113.5, 111), (113, 99), (115.5, 87), (107, 80)]
    m = L.mancha(t, RAIZ, claro='p1', oscuro=OSC); L.sombra(t, m, color='r1', largo=(1.6, 3.2), alfa=.6)
    L.pluma([(86.5, 97), (87.5, 108), (85, 118), (83, 128), (86, 137)], 1, 'k0'); L.pluma([(113.2, 97), (113.4, 108), (116, 118), (118, 128), (113.5, 138)], 1, 'k0')
    for q in ([(88, 99), (94, 101), (99, 99)], [(103, 98), (108, 100), (113, 98)], [(86, 108), (91, 109.5)], [(110, 106), (114, 105)], [(94, 141), (100, 143), (106, 141)], [(99, 101), (100, 108)]): L.pluma(q, .55, 'k1', boceto='k4')
    for a, b, d in ((84, 120, -1), (116, 122, 1), (85, 134, -1), (116, 134, 1)): L.pluma([(a, b), (a + d * 3, b + .5), (a + d * 5.5, b + 2.5)], .5, 'k1', boceto='k4')
    # el tarro
    with L.en(100, 122, .5):
        c = [(-13, -14), (-17, -4), (-15, 12), (-8, 19), (8, 19), (15, 12), (17, -4), (13, -14)]
        L.mancha(c, 'bo', claro='bo', oscuro='g9'); L.pluma(c, .95, 'k0', cerrada=True); b = [(-15.5, -2), (15.5, -2), (15, 8), (-15, 8)]; L.mancha(b, 's1', recta=True, papel=False); L.pluma([(-16, -2), (16, -2)], .5, 'k0'); L.pluma([(-15.5, 8), (15.5, 8)], .5, 'k0')
        for x in (-9, 0, 9): L.blanco([(x - 3, 5), (x, 1), (x + 3, 5)], .5)
        a = elipse(0, -15, 14, 4.5); L.mancha(a, 'r2'); L.pluma(a, .85, 'k0', cerrada=True); q = miembro([(5, -15), (13, -30), (19, -41)], [3, 3, 3]); L.mancha(q, 'k5'); L.pluma(q, .7, 'k0', cerrada=True)
    # --- la venda
    L.z = 4
    for k in range(4):
        cx, cy = 122 + k * 5.2, 94.4 + k * 3.7
        q = [(cx - 2.2, cy - 6.4), (cx + 2.6, cy - 5), (cx - .2, cy + 7), (cx - 4.6, cy + 5.6)]; L.mancha(q, 'bo', claro='bo', oscuro='g9', suelto=.2); L.pluma(q, .75, 'k0', cerrada=True)
    q = miembro([(139, 112), (143, 121), (138, 130), (144, 138)], [5, 5, 5, 5]); L.mancha(q, 'bo', claro='bo', oscuro='g9'); L.pluma(q, .75, 'k0', cerrada=True)
    # --- la cabeza y las hojas
    L.z = 1
    for g, l, w, c in ((-74, 40, 7, 'm0'), (74, 40, 7, 'm0'), (-50, 44, 8, 'm1'), (50, 44, 8, 'm1'), (-25, 42, 8.5, 'm1'), (26, 42, 8.5, 'm1'), (0, 41, 8.5, 'm1')): hoja(L, 100, 59, g, l, w, c)
    for x, y in ((92, 50), (109, 50), (100.5, 45)):
        e = elipse(x, y, 4.2, 4.2, 0, 14); L.pluma([(x, y + 3), (100, 59)], .8, 'k0'); L.mancha(e, 'r2', claro=mez('r2', 'p1', .5)); L.pluma(e, .85, 'k0', cerrada=True); L.blanco([(x - 1.6, y - .8), (x - .6, y - 1.8)], .6)
    cara(L, 100, 71, 1.0)
    # --- 5: el cuchillo
    L.z = 5
    q = [(34.4, 88), (33.6, 74), (34.2, 66), (37.6, 59, 1), (39.6, 68), (38.8, 88)]; L.mancha(q, 'g9', claro='bo', oscuro='g8'); L.pluma(q, .9, 'k0', cerrada=True); L.blanco([(35.6, 84), (35.2, 68)], .5)
    for y in (66, 72): L.pluma([(38.8, y), (40.6, y + 2), (40, y + 4.4)], .8, 'v1', boceto='k4')
    dedos(L, 36, 92, -90, 4, 9)
    # --- 6: el hierro
    L.z = 6
    asta(L, (166.6, 96), (168.6, 64), 'g8', 2.4)
    q = [(161, 62), (163, 54), (161.5, 47), (166, 50), (168, 40, 1), (171, 49), (176, 45), (174.6, 54), (176, 61), (169, 66)]; L.mancha(q, 'r2', claro=mez('r2', 'p1', .5), oscuro='r1'); L.pluma(q, .9, 'k0', cerrada=True)
    q = [(165, 61), (166.6, 54), (168.6, 49), (171, 55), (172, 61), (168.6, 64)]; L.mancha(q, 'bo', claro='bo', papel=False)
    dedos(L, 167, 92, -90, 4, 9)
    # --- 7: el gotero
    L.z = 7
    L.pluma([(58, 146), (57, 150), (58, 153)], .8, 'k0')
    q = [(55.8, 153), (55.8, 156), (51.5, 161), (52.4, 167), (58, 170), (63.6, 167), (64.4, 161), (60.2, 156), (60.2, 153)]; L.mancha(q, 's2', claro='bo', oscuro='s1'); L.pluma(q, .9, 'k0', cerrada=True); L.blanco([(54.4, 162), (55.6, 158.6)], .6)
    for y in (173.5, 179): g = [(58, y - 2.4, 1), (59.8, y + .8), (58, y + 2.4), (56.2, y + .8)]; L.mancha(g, 's1', claro='bo'); L.pluma(g, .7, 'k0', cerrada=True)
    # --- 8: el sudor
    L.z = 8
    for x, y in ((127, 140), (133, 149), (126, 156), (134, 163), (127, 169)):
        g = [(x, y - 4.6, 1), (x + 2.7, y + .8), (x, y + 3.2), (x - 2.7, y + .8)]; L.mancha(g, 'bo', claro='bo', oscuro='s2'); L.pluma(g, .7, 'k0', cerrada=True)
    # --- 9: la mandragora chica
    L.z = 9
    raiz(L, [(29, 172), (28, 184), (22, 194)], [13, 9, 2]); raiz(L, [(31, 180), (36, 190), (42, 195)], [6, 4, 1], pelos=False)
    for g, l in ((-62, 17), (62, 17), (-30, 19), (30, 19), (0, 20)): hoja(L, 29, 157, g, l, 4.4)
    cara(L, 29, 164, .68, trapo=True)
    # --- 10: el perro, la cuerda y el plato
    L.z = 10
    L.pluma([(113, 168), (118, 170), (121, 168)], 1.5, 'k0'); L.pluma([(119, 168), (136, 161), (159, 170)], 1.9, 'k0', nib=0); L.pluma([(119, 168), (136, 161), (159, 170)], .95, 'bo', nib=0, boceto='p1')
    with L.en(134, 196, .42, -4): lebrel(L, 'bo', 'corre', collar=None, lengua=True)
    q = miembro([(158, 172), (161, 175), (164, 178)], [2.6, 2.6, 2.6]); L.mancha(q, 'r2'); L.pluma(q, .7, 'k0', cerrada=True)
    q = [(181, 184, 1), (202, 183, 1), (199, 190), (192, 193), (185, 190.6)]; L.mancha(q, 'k5', claro='p0'); L.pluma(q, .95, 'k0', cerrada=True)
    q = [(183, 183.6), (186, 179.4), (191, 181), (195, 178.6), (200, 183)]; L.mancha(q, 'r1', claro='r2'); L.pluma(q, .8, 'k0', cerrada=True)
    L.z = 0
    regla(L, (14, 197.6), (190, 197.6), .9)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: pintada, sin aprender y a medias, x4
    import sys
    muestra(dibujar(), sys.argv[1])
