"""El jabali (Acero): lo tienen cercado y la rama va del corazon hacia afuera, por las lanzas.
Zonas: 1 entrada (la bestia y su corazon), 2-3 y 4-5 lanzas de Fuerza (atadura y banderola), 6-7 y 8-9 lanzas de Vigor,
10 la lanza por la que sube y la mano que la sostiene."""
from tinta import *

MAZA = """
..........##...
.........#gg#..
.....##.#gggg#.
....#gg##ggggg#
....#ggggggg##.
.....##ggggg#..
......#ggggg#..
.....#w##gg#...
....#ww#.##....
...#ww#........
..#ww#.........
.#ww#..........
.###...........
"""
HERRADURA = """
...#######...
..#wwwwwww#..
.#w-w###w-w#.
.#ww#...#ww#.
#w-#.....#-w#
#ww#.....#ww#
#w-#.....#-w#
.#ww#...#ww#.
.#w-#...#-w#.
.#www#.#www#.
..####.####..
"""
COLMILLOS = """
.#.........#.
#w#.......#w#
#ww#.....#ww#
#ww#.....#ww#
.#ww#...#ww#.
..#www#www#..
...##www##...
....#www#....
..##ww#ww##..
.#rrr#.#rrr#.
.#rr#...#rr#.
..##.....##..
"""
FUELLE = """
....#.........
...#w####.....
..#w#www#w#...
.#w#w#w#w#w##.
.#w#w#w#w#wgg#
.#w#w#w#w#w##.
..#w#www#w#...
...#w####.....
....#.........
....#.........
"""
COLLAR = """
..#...#...#..
.#g#.#g#.#g#.
#############
#kk-#kkk#-kk#
#k-k#k-k#k-k#
#############
.#g#.#g#.#g#.
..#...#...#..
"""
PESA = """
....#....
...#.#...
...#.#...
..#####..
.#ggggg#.
#ggwgggg#
#gwgggg-#
#gggggg-#
#ggggg--#
.#ggg--#.
..#####..
"""
PIEL = """
.##..#..##.
#bb##b##bb#
#bbbb-bbb-#
.#b-bbbb-#.
..#bbb-bb#.
..#b-bbbb#.
.#bbbb-bb#.
#bb-bbbb-b#
#b##b-b##b#
.#..#b#..#.
.....#.....
"""
CUERNO = """
.##..........
#w-#......##.
#ww-#...##bw#
.#ww-###bbw#.
.#wwwwwwww#..
..#wwwwww#...
...##ww##....
.....##......
"""


def lanza(L, de, a, agua='k5'):
    L.miembro([de, ((de[0] + a[0]) / 2, (de[1] + a[1]) / 2), a], [3.2, 3.2, 3.2], agua, remate=True, corrida=(0, 0))


def banderola(L, x, y, largo, alto, lado, agua, dib, mm, asta):
    """Un pendon partido en dos puntas. (x, y): donde lo ata la lanza arriba; lado 1 vuela a la derecha.
    asta: cuanto se corre la lanza entre el borde de arriba y el de abajo."""
    s = lado
    p = [(x, y, 1), (x + s * largo * .33, y - 2), (x + s * largo * .66, y + 2), (x + s * largo, y, 1),
         (x + s * (largo - 8), y + alto / 2 + 1, 1), (x + s * (largo + 1), y + alto + 1, 1),
         (x + s * largo * .66, y + alto + 3), (x + s * largo * .33, y + alto - 1), (x + asta, y + alto + 1, 1)]
    L.forma(curva(p, True, 8), agua, sombra=3, ang=80, paso=2)
    L.dibujo(dib, int(x + s * largo * .46 + asta * .25), int(y + alto / 2 + 1), mm)


def dibujar():
    L = Lamina(7)
    mm = dict(g='g8', w='bo', r='r1', k='k5', b='p0')
    L.z = 0
    L.trazo(curva([(48, 178), (60, 176), (90, 179), (130, 177), (166, 179)]), False, 1, corta=0.07)
    for x, y, h in ((40, 177, 8), (44, 177, 5), (92, 178, 5), (96, 178, 8), (158, 178, 7), (162, 178, 4)):
        L.trazo(curva([(x, y), (x + (1 if x % 4 else -2), y - h)]), False, 1)

    # --- la bestia
    L.z = 1
    # patas del otro lado
    L.miembro([(66, 142), (66, 156), (74, 167), (72, 174)], [13, 8, 5, 5], 'k3', sombra=2)
    L.miembro([(118, 140), (130, 150), (142, 152), (146, 160)], [13, 8, 5, 5], 'k3', sombra=2)
    # cola
    L.trazo(curva([(44, 116), (36, 110), (30, 115), (34, 122), (40, 118)]), False, 1)
    L.trazo(curva([(44, 117), (36, 111), (31, 116), (34, 121)]), False, 1)
    # cresta de cerdas
    lomo = curva([(45, 118), (52, 104), (68, 97), (86, 93), (104, 88), (118, 93), (128, 101)], False, 16)
    r = L.rnd
    cresta = []
    for i in range(0, len(lomo) - 5, 5):
        x, y = lomo[i]
        h = 5 + 7 * min(1, i / 60) * (1 if i < 84 else 0.6)
        cresta += [(x, y + 3), (x - 3 - r.random() * 2, y - h - r.random() * 2)]
    cresta += [lomo[-1], (118, 110), (60, 116)]
    L.forma(cresta, 'k1', gordo=False)
    cuerpo = curva([(43, 122), (47, 108), (60, 100), (80, 96), (102, 91), (118, 95), (130, 105), (144, 114), (153, 118, 1), (157, 125, 1),
                    (152, 130), (144, 131), (136, 137), (126, 142), (114, 149), (94, 150), (74, 146), (58, 147), (46, 137)], True)
    m = L.forma(cuerpo, 'k4', sombra=7, ang=55, paso=3)
    L.pelos(m, lambda x, y: 195 + (x - 40) * 0.12 + (y - 120) * 0.8, 46, (3, 6), 1)
    # patas de este lado
    L.miembro([(56, 134), (48, 150), (54, 164), (50, 174)], [20, 10, 6, 5], 'k4', sombra=3)
    L.miembro([(108, 140), (110, 156), (104, 166), (106, 174)], [17, 9, 6, 5], 'k4', sombra=3)
    for x, y in ((50, 175), (106, 175), (72, 175), (147, 161)):
        L.forma([(x - 3, y - 3), (x + 2, y - 3), (x + 6, y + 2), (x - 3, y + 2)], 'k1')
    # hocico, boca, ojo, oreja, colmillos
    L.forma(curva([(151, 117), (157, 118), (159, 125), (155, 130), (151, 127)], True, 8), 'r2')
    L.pon(155, 122, 1); L.pon(155, 125, 1)
    L.trazo(curva([(151, 128), (142, 126), (134, 129)]), False, 1)
    L.forma(curva([(143, 130, 1), (146, 124), (145, 115), (141, 109, 1), (150, 114), (151, 124), (148, 131, 1)], True, 8), 'bo')
    L.forma(curva([(136, 131, 1), (138, 126), (137, 121), (135, 118, 1), (142, 122), (141, 131, 1)], True, 8), 'bo')
    L.dibujo("""
.####.
#wwr##
.#ww#.
..##..
""", 132, 112, mm)
    L.forma(curva([(114, 101, 1), (108, 92), (106, 80, 1), (118, 86), (124, 98, 1)], True, 8), 'k4', sombra=2)
    L.trazo(curva([(112, 94), (110, 86)]), False, 2)
    # el corazon
    L.dibujo("""
..##...##..
.#rr#.#rr#.
#rwrrrrrrr#
#rrrrrrr-r#
#rrrrrrr-r#
.#rrrrr-r#.
..#rrr-r#..
...#rrr#...
....#r#....
.....#.....
""", 90, 121, mm)

    # --- las cuatro lanzas, clavadas
    L.z = 2; lanza(L, (21, 10), (79, 107))
    L.z = 4; lanza(L, (183, 10), (107, 106))
    L.z = 6; lanza(L, (21, 206), (70, 136))
    L.z = 8; lanza(L, (183, 206), (118, 134))
    L.z = 1
    for x, y in ((79, 107), (106, 106), (70, 136), (117, 134)):
        L.trazo([(x - 3, y), (x + 3, y - 1)], False, 1)
        for k, h in ((-1, 3), (0, 6), (2, 9), (3, 4)):
            for j in range(h):
                L.pon(x + k, y + 1 + j, 1, 'r1')

    L.z = 3; banderola(L, 26, 16, 42, 20, 1, 'r2', MAZA, mm, 12)
    L.z = 5; banderola(L, 178, 16, 42, 20, -1, 's2', HERRADURA, mm, -15)
    L.z = 7; banderola(L, 38, 182, 42, 20, 1, 'm1', COLMILLOS, mm, -13)
    L.z = 9; banderola(L, 166, 182, 42, 20, -1, 'k3', FUELLE, mm, 13)

    def cuelga(x, y0, y1, dib, alto):
        for y in range(y0, y1):
            if (y - y0) % 4 != 3:
                L.pon(x, y, 1)
        L.dibujo(dib, x, y1 + alto // 2, mm)
    L.z = 2; L.dibujo(COLLAR, 56, 67, mm)
    L.z = 4; cuelga(145, 61, 67, PESA, 11)
    L.z = 6; L.trazo(curva([(40, 176), (34, 173), (26, 171)]), False, 1); L.dibujo(PIEL, 22, 176, mm)
    L.z = 8; L.trazo(curva([(157, 175), (161, 173), (165, 175)]), False, 1); L.dibujo(CUERNO, 170, 178, mm)

    # --- la lanza grande y la mano
    L.z = 10
    L.miembro([(203, 160), (164, 149), (126, 137)], [4.2, 4.2, 4.2], 'k5', corrida=(0, 0))
    for j in range(9):
        L.pon(125 + j % 2, 139 + j, 1, 'r1')
    L.forma(curva([(204, 146, 1), (190, 144), (183, 147, 1), (182, 164, 1), (192, 168), (204, 171, 1)], True, 8), 'r1', sombra=4, ang=80, paso=2)
    L.trazo(curva([(188, 146), (187, 165)]), False, 1)
    L.forma(curva([(184, 148), (176, 145), (169, 146), (167, 151), (170, 158), (178, 161), (184, 160)], True, 8), 'bo')
    for k in range(3):
        L.trazo(curva([(168 + k * 4, 151 - (k == 0)), (171 + k * 4, 153), (171 + k * 4, 158 + k)]), False, 1)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: para mirarla sola, x4
    import sys
    L = dibujar()
    ver([L.pintada(hoja()), L.pintada(hoja(), (1, 2, 6, 7), (3, 4, 8))], sys.argv[1])
