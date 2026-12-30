"""La mandragora (Botica): la raiz con forma de hombre. La rama baja de las hojas a los pies; al pie, el perro atado que
la arranca y paga por los demas.
Zonas: 1 entrada (hojas y cabeza), 2 hombro izquierdo, 3 vientre, 4 hombro derecho, 5 mano con el cuchillo, 6 mano con el
hierro, 7 pierna izquierda, 8 pierna derecha, 9 pie, 10 el perro."""
from tinta import *

BROTE = """
...##....##..
..#mm#..#mm#.
..#mmm##mmm#.
...#mm##mm#..
....##mm##...
......##.....
.##...##.....
#mm##.##.....
#mmmm###.....
.####m##.....
......##.....
"""
CUCHILLO = """
.....#.....
....#g#....
....#gw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
...#ggw#...
.#########.
...#kk#....
...#kk#....
...#kk#....
...#kk#....
...####....
"""
HIERRO = """
......#........
.....#r#...#...
..#..#rr#.#r#..
.#r##rrr##rr#..
.#rrrrwrrrr#...
#rrrwwwwrrrr#..
#rrwwwwwwrr#...
.#rrwwwwrr#....
..###ggg###....
....#ggg#......
.....#g#.......
.....#g#.......
.....#g#.......
.....#g#.......
.....#g#.......
.....###.......
"""
TARRO = """
...#######...
..#kkkkkkk#..
...#######...
..#wwwwwww#..
.#wwwwwwwww#.
#wwwwwwwww-w#
#wrrrrrrrrrr#
#rrrrrrrr-rr#
#rrrrrrrr-rr#
.#rrrrrr-rr#.
..#########..
"""
GOTERO = """
....#....
...###...
..#ddd#..
...###...
...#.#...
..#...#..
.#sssss#.
#sssssss#
#ss-ss-s#
.#sssss#.
..##s##..
...#s#...
....#....
.........
....#....
...#s#...
...#s#...
....#....
.........
....#....
...#s#...
...#s#...
....#....
"""
VAHO = """
...##....##....##
..#.....#.....#..
.#.....#.....#...
.#.....#.....#...
..##....##....##.
....#.....#.....#
....#.....#.....#
...#.....#.....#.
.##....##....##..
#.....#.....#....
"""
TRAPO = """
..####....###..
.#ww-w#..#www#.
#w-wwww##w-w#..
#www-wwwwww#...
.#w-www-ww#....
.##wwwww-w##...
#vv#wvvww#vv#..
#vvv#vvv#vvvv#.
.#v-v###vv-vv#.
..#vv#.#vvv-v#.
...##...#v#v#..
.........#.#...
"""


def anillos(L, pts, anchos, cada=9, m=None):
    """Las arrugas de una raiz: arcos cortos que la cruzan a medias, de un lado y del otro."""
    c = curva(pts, False, 12)
    ws = np.interp(np.linspace(0, len(anchos) - 1, len(c)), range(len(anchos)), anchos)
    acum, lado = 0, 1
    for i in range(1, len(c) - 1):
        acum += math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1])
        if acum < cada or ws[i] < 4:
            continue
        acum = L.rnd.uniform(-2, 2)
        dx, dy = c[i + 1][0] - c[i - 1][0], c[i + 1][1] - c[i - 1][1]
        l = math.hypot(dx, dy) or 1
        ux, uy = dx / l, dy / l
        nx, ny = -uy * lado, ux * lado
        w = ws[i] / 2
        q = [(c[i][0] + nx * w * f + ux * g, c[i][1] + ny * w * f + uy * g) for f, g in ((1, 0), (.5, 1.6), (-.1, 1.4))]
        L.trazo(curva(q, False, 6), False, 1, solo=m)
        lado = -lado


def raicillas(L, x, y, ang, n, largo, color='k5'):
    for k in range(n):
        g = math.radians(ang + (k - (n - 1) / 2) * 26)
        l = largo * (0.75 + 0.5 * L.rnd.random())
        c = [(x, y), (x + math.cos(g) * l * .5 + L.rnd.uniform(-2, 2), y + math.sin(g) * l * .5), (x + math.cos(g) * l, y + math.sin(g) * l + L.rnd.uniform(-2, 3))]
        L.miembro(c, [3.4, 2.4, 0.8], color, remate=False, corrida=(0, 0), n=8)


def dibujar():
    L = Lamina(9)
    mm = dict(m='m1', g='g8', w='bo', k='k5', r='r2', s='s2', v='v1', b='p0', d='k4')
    RAIZ = 'p0'
    # --- hojas, de atras hacia adelante
    L.z = 1
    hojas = [(-78, 44), (78, 44), (-52, 52), (52, 52), (-28, 50), (28, 50), (0, 46)]
    for g, l in hojas:
        a = math.radians(g - 90)
        bx, by = 102, 62
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        caida = 0.0 if abs(g) < 40 else 9 if abs(g) > 70 else 3
        def P(t, w):
            return (bx + ux * l * t + nx * w, by + uy * l * t + ny * w + caida * t * t)
        h = [P(0, 0) + (1,), P(.25, -4), P(.5, -7.5), P(.8, -6), P(1, 0) + (1,), P(.8, 6), P(.5, 7.5), P(.25, 4)]
        L.forma(curva(h, True, 8), 'm1', sombra=2, ang=40, paso=3)
        nervio = curva([P(.05, 0), P(.5, .6), P(.92, 0)])
        L.trazo(nervio, False, 1)
        for t in (.3, .45, .6, .75):
            for s in (-1, 1):
                L.trazo([P(t, 0), P(t + .1, s * 4.5)], False, 2)
    # frutos
    for x, y in ((94, 50), (111, 51), (102, 44)):
        L.forma(elipse(x, y, 4.5, 4.5, 0, 16), 'r2')
        L.pon(int(x) - 2, int(y) - 2, 2)
        L.trazo([(x, y + 4), (102, 62)], False, 1)

    # --- brazos y piernas: de atras hacia adelante
    def miembro(z, pts, anchos, somb=3):
        L.z = z
        m = L.miembro(pts, anchos, RAIZ, sombra=somb, corrida=(0, 0), remate=False)
        anillos(L, pts, anchos, 8, m)

    def pelillo(z, x, y, dx, dy):
        L.z = z
        L.trazo(curva([(x, y), (x + dx * .5, y + dy * .5 + (2 if dx > 0 else -1)), (x + dx, y + dy)]), False, 1)

    # antebrazos en alto (5 y 6), con la mano hecha raices
    L.z = 5
    raicillas(L, 29, 101, 250, 4, 13, RAIZ)
    miembro(5, [(58, 115), (44, 119), (34, 112), (29, 99)], [9, 8, 7, 5])
    pelillo(5, 44, 122, -5, 8); pelillo(5, 36, 116, -9, 3)
    L.z = 6
    raicillas(L, 176, 101, 290, 4, 13, RAIZ)
    miembro(6, [(146, 115), (160, 119), (170, 112), (176, 99)], [9, 8, 7, 5])
    pelillo(6, 160, 122, 5, 8); pelillo(6, 168, 116, 9, 3)
    # piernas: 7 y su pie 9, y la 8
    miembro(9, [(80, 170), (74, 183), (58, 193), (38, 197), (22, 191), (16, 196)], [9, 8, 6, 5, 3, 1])
    miembro(9, [(62, 191), (52, 202), (40, 207)], [5, 3, 1], 0)
    miembro(8, [(111, 144), (123, 158), (121, 176), (130, 191), (146, 199), (156, 196)], [20, 13, 10, 7, 4, 1], 4)
    miembro(8, [(124, 182), (116, 196), (106, 203), (98, 202)], [6, 4, 2, 1], 0)
    miembro(7, [(86, 164), (68, 163), (57, 154), (50, 156)], [5, 4, 2, 1], 0)
    miembro(7, [(95, 144), (84, 157), (80, 172)], [20, 13, 9], 4)
    miembro(2, [(93, 101), (76, 104), (57, 115)], [18, 12, 9], 4)
    miembro(4, [(111, 101), (128, 104), (147, 115)], [18, 12, 9], 4)
    for q in ((2, 66, 113, -3, 9), (4, 140, 114, 2, 9), (8, 128, 158, 10, 2), (8, 127, 168, 7, 4), (7, 76, 172, -8, 3)):
        pelillo(*q)
    # el tronco (3): una raiz gorda y torcida
    L.z = 3
    tronco = curva([(92, 88), (84, 97), (86, 110), (82, 122), (81, 138), (88, 150), (102, 155), (115, 150), (123, 139), (121, 124),
                    (117, 112), (120, 98), (112, 88)], True)
    m = L.forma(tronco, RAIZ, sombra=7, ang=20, paso=3, corrida=(0, 0), contorno=False)
    L.trazo(curva([(86, 108), (84, 116), (81, 128), (82, 141)]), False, 1)
    for d in (0, -1):
        L.trazo(curva([(118 + d, 109), (119 + d, 118), (122 + d, 130), (122 + d, 141)]), False, 1)
    L.trazo(curva([(96, 152), (102, 154), (108, 152)]), False, 1)
    for y, a, b, c in ((104, 90, 104, 2), (109, 104, 117, 2), (115, 87, 100, 3), (118, 110, 119, 1), (146, 86, 97, 3), (147, 108, 119, 2),
                       (100, 108, 116, 1)):
        L.trazo(curva([(a, y), ((a + b) / 2, y + c), (b, y + 1)]), False, 1)
    for q in ((3, 83, 126, -9, 4), (3, 82, 135, -7, 6), (3, 122, 128, 9, 3), (3, 122, 137, 7, 6), (3, 85, 113, -6, -1)):
        pelillo(*q)
    # --- la cabeza (1)
    L.z = 1
    cab = curva([(102, 58), (92, 60), (86, 68), (86, 79), (92, 89), (98, 96), (102, 98), (107, 96), (113, 89), (118, 79), (118, 68), (112, 60)], True)
    mc = L.forma(cab, RAIZ, sombra=4, ang=20, paso=3, corrida=(0, 0))
    L.dibujo("""
..###..
.#www#.
#ww##w#
#ww##w#
.#www#.
..###..
""", 95, 73, mm)
    L.dibujo("""
..###..
.#www#.
#w##ww#
#w##ww#
.#www#.
..###..
""", 109, 73, mm)
    L.trazo(curva([(90, 68), (95, 66), (99, 68)]), False, 1)
    L.trazo(curva([(105, 68), (109, 66), (114, 68)]), False, 1)
    L.trazo(curva([(102, 74), (100, 79), (103, 80)]), False, 1)
    L.dibujo("""
..#####..
.#wwwww#.
#r#####r#
#rrrrrrr#
#rrrrrrr#
.#rrrrr#.
..#####..
""".replace('r', 'd'), 102, 88, dict(w='bo', d='r0'))
    for q in ((1, 88, 84, -6, 3), (1, 117, 83, 6, 3), (1, 99, 96, -3, 5)):
        pelillo(*q)

    # --- lo que lleva cada parte
    L.z = 2; L.dibujo(BROTE, 70, 93, mm)
    L.z = 3; L.dibujo(TARRO, 102, 132, mm)
    L.z = 4                                              # la venda, dando vueltas al hombro
    for k in range(4):
        cx, cy = 125 + k * 5, 102 + k * 2.4
        L.forma([(cx - 1, cy - 8), (cx + 4, cy - 6), (cx + 1, cy + 8), (cx - 4, cy + 7)], 'bo', corrida=(0, 0))
    L.forma(curva([(139, 114), (143, 121), (140, 129), (145, 132), (148, 122), (144, 113)], True, 6), 'bo', corrida=(0, 0), sombra=2)
    L.z = 5; L.dibujo(CUCHILLO, 29, 91, mm)
    for x0, y0, x1, y1 in ((25, 98, 33, 95), (25, 101, 33, 99)):
        L.miembro([(x0, y0), (29, (y0 + y1) / 2 - 1), (x1, y1)], [3, 3, 3], RAIZ, corrida=(0, 0))
    L.z = 6; L.dibujo(HIERRO, 177, 90, mm)
    for x0, y0, x1, y1 in ((172, 95, 180, 98), (172, 99, 180, 101)):
        L.miembro([(x0, y0), (176, (y0 + y1) / 2 - 1), (x1, y1)], [3, 3, 3], RAIZ, corrida=(0, 0))
    L.z = 7; L.dibujo(GOTERO, 55, 168, mm)
    L.z = 8; L.dibujo(VAHO, 146, 153, mm)
    L.z = 9; L.dibujo(TRAPO, 71, 185, mm)

    # --- el perro y la cuerda
    L.z = 10
    L.trazo(curva([(133, 189), (143, 203), (157, 201), (166, 187)]), False, 1)
    L.trazo(curva([(130, 187), (128, 193), (133, 197), (137, 192)]), False, 1)
    L.miembro([(196, 186), (201, 180), (200, 172)], [4, 3, 1], 'k3', remate=False)
    L.miembro([(176, 192), (172, 198), (171, 206)], [7, 4, 3], 'k2')
    L.miembro([(193, 192), (196, 199), (192, 206)], [8, 4, 3], 'k2')
    per = curva([(170, 180), (180, 183), (192, 182), (198, 188), (196, 196), (186, 195), (178, 197), (170, 194), (167, 187)], True)
    L.forma(per, 'k3', sombra=3)
    L.miembro([(173, 192), (168, 199), (166, 207)], [7, 4, 4], 'k3')
    L.miembro([(191, 191), (190, 199), (187, 207)], [8, 4, 4], 'k3')
    L.forma(curva([(178, 184), (180, 174), (176, 168), (168, 167), (160, 171), (152, 174), (152, 178), (160, 180), (167, 182), (170, 188)], True), 'k3')
    L.forma(curva([(172, 168, 1), (180, 170), (183, 180, 1), (176, 179)], True, 6), 'k1')
    L.dibujo("##\n##", 153, 175, mm)
    L.dibujo(".#.\n#w#\n.#.", 166, 172, mm)
    L.trazo(curva([(155, 178), (161, 177), (164, 178)]), False, 1)
    L.trazo(curva([(166, 187), (172, 189), (179, 184)]), False, 1, color='r2')
    L.trazo(curva([(166, 186), (172, 188), (179, 183)]), False, 1, color='r2')
    L.z = 0
    L.trazo(curva([(152, 209), (170, 208), (203, 209)]), False, 1, corta=0.08)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: para mirarla sola, x4
    import sys
    L = dibujar()
    ver([L.pintada(hoja()), L.pintada(hoja(), (0, 1, 2, 3, 5), (4, 7, 8))], sys.argv[1])
