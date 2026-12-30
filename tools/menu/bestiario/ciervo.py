"""El ciervo (Monte): las astas son el arbol de la rama y crecen hacia arriba. De cada punta cuelga una nota.
Zonas: 1 entrada (el cuerpo), 2-5 asta de Percepcion, 6-9 asta de Vigor, 10 la serpiente."""
from tinta import *


def espejo(pts):
    return [(204 - p[0],) + tuple(p[1:]) for p in pts]


PAJARO = """
.......#####.......
......#sssss##.....
.....#ss#wsskk##...
.....#sssssk##.....
..####ssssss#......
##sssssssssss#.....
#sss####sssbb#.....
.###ssss##sbb#.....
..#sssssssbbb#.....
...##sssbbbb#......
.....#######.......
.......#..#........
......##.##........
"""
HONGO = """
......#......
...###r###...
..#rrrrwwr#..
.#rwwrrrwwr#.
#rrwwrrrrrrr#
#rrrrrwwrr-r#
.###########.
....#w-w#....
....#ww-#....
....#w-w#....
...#ww-w#....
...######....
"""
CINTA = """
......####....
.....#rrrr#...
.....#r##r#...
..####rrrr###.
.#rrr######rr#
#rrrr#.#rrr##.
#r-r#..#r-r#..
#rr#...#rrr#..
#r-r#...#r-r#.
.#rrr#..#rr-r#
..#r-#...#rrr#
..#rr#...#r-#.
...##.....#r#.
...........#..
"""
HOJA = """
......#....
.....#m#...
....#mm#...
...#mm#mm#.
..#mmm#mm#.
.#mmm#mmmm#
.#mm#mm#mm#
.#mm#m#mmm#
.#m##m#mm#.
..#m#mmm#..
...##m##...
.....#.....
...........
#.#...#.#..
.#.#.#.#.#.
"""
PEZ = """
....#....
...#s#...
..#sss#..
.#ssw#s#.
.#ss##s#.
#ssssss##
#s#s#s#s#
#ss#s#ss#
#s#s#s#s#
#ss#s#ss#
.#s#s#s#.
.#ss#ss#.
..#sss#..
...#s#...
..#sss#..
.#ss#ss#.
#ss#.#ss#
###...###
"""
NIDO = """
.....###..###......
....#www##www#.....
...#wwww##wwww#....
.###www#ww#www###..
#kk#############kk#
.#k#kk#kk#kk#kk#k#.
#.#kk#kk#kk#kk#k#.#
..#k#kk#kk#kk#kk#..
.#.##kk#kk#kk###.#.
#....########....#.
"""
SACO = """
.....#.....
....###....
...#k#k#...
....###....
...#rrr#...
..##kkk##..
.#kkkkkkk#.
#kkkkk#kkk#
#kkkkkk-kk#
#kkk#kkk-k#
#kkkk##k-k#
#kkkkkk--k#
.#kkkk--k#.
..#######..
"""
FRASCO = """
.....#.....
....###....
...#kkk#...
...#####...
....#.#....
...#...#...
..#..v..#..
.#.v...v.#.
#vv.vvv.vv#
#vvvvvvvvv#
#vwvvvvv-v#
#vwvvvv--v#
.#vvvv--v#.
..#######..
"""


def dibujar():
    L = Lamina(5)
    mm = dict(s='s2', w='bo', m='m1', r='r2', b='bo', k='k5', v='v1')
    # --- el suelo
    L.z = 0
    L.trazo(curva([(8, 207), (30, 205), (60, 208), (100, 207), (150, 209), (198, 206)]), False, 1, corta=0.06)
    for x, y, h in ((20, 205, 9), (24, 205, 6), (16, 206, 5), (192, 206, 8), (196, 206, 5)):
        L.trazo(curva([(x, y), (x + (1 if x % 2 else -2), y - h)]), False, 1)

    # --- el cuerpo, echado, con la cabeza de frente
    L.z = 1
    L.forma(curva([(181, 181), (189, 180), (193, 187), (188, 191), (182, 188)], True, 8), 'bo')
    cuerpo = curva([(93, 142), (90, 152), (83, 164), (77, 176), (78, 190), (88, 201), (112, 205), (150, 206), (176, 205),
                    (186, 197), (186, 184), (177, 173), (160, 168), (140, 167), (124, 162), (114, 152), (111, 142)], True)
    m = L.forma(cuerpo, 'r2', sombra=6, ang=50, paso=3)
    # el pecho claro
    pecho = curva([(94, 144), (92, 154), (85, 166), (80, 178), (83, 190), (91, 184), (97, 170), (102, 156), (103, 146)], True)
    mp = L.mascara(pecho) & m
    L.agua[mp] = NOM.index('bo')
    L.pelos(mp, 255, 12, (3, 5), 1)
    L.pelos(m & ~mp, lambda x, y: 205 if x < 150 else 240, 26, (3, 4), 1)
    L.trazo(curva([(108, 176), (103, 186), (106, 196)]), False, 1)                      # la paleta
    # la pata de adelante, estirada; la otra, doblada
    L.miembro([(92, 191), (72, 194), (50, 202), (36, 205)], [13, 9, 5, 4], 'r2', sombra=2)
    L.forma([(38, 202), (29, 205), (28, 208), (39, 208)], 'k2')
    # el anca y la pata de atras
    L.trazo(curva([(143, 202), (142, 190), (150, 180), (164, 177)]), False, 1)
    L.miembro([(158, 201), (142, 203), (126, 206)], [9, 6, 4], 'r2')
    L.forma([(128, 203), (119, 205), (118, 209), (128, 209)], 'k2')
    # orejas
    for e in (lambda q: q, espejo):
        L.forma(curva(e([(95, 119), (86, 113), (74, 113), (79, 120), (92, 125)]), True, 8), 'r2')
        L.trazo(curva(e([(90, 119), (80, 116)])), False, 2)

    # --- las astas (la de la izquierda es la 2-5, la otra la 6-9)
    for e, z in ((lambda q: q, 2), (espejo, 6)):
        # de atras hacia adelante: punta d, punta c, rama b, tronco a
        L.z = z + 3
        L.miembro(e([(52, 72), (58, 55), (72, 42), (78, 27), (75, 16)]), [6, 5, 5, 3, 1], 'k5', sombra=2, remate=False)
        L.miembro(e([(66, 48), (58, 41), (47, 33)]), [4, 3, 1], 'k5', remate=False)
        L.z = z + 2
        L.miembro(e([(53, 74), (38, 62), (28, 47), (27, 30)]), [6, 5, 4, 1], 'k5', sombra=2, remate=False)
        L.miembro(e([(35, 58), (22, 54), (13, 45)]), [4, 3, 1], 'k5', remate=False)
        L.z = z + 1
        L.miembro(e([(66, 87), (46, 89), (29, 84), (17, 71)]), [5, 5, 4, 1], 'k5', sombra=2, remate=False)
        L.z = z
        L.miembro(e([(97, 113), (91, 101), (78, 93), (64, 85), (52, 72)]), [7, 7, 6, 6, 6], 'k5', sombra=3, remate=False)
        L.pelos(L.mascara(rama(e([(97, 113), (91, 101), (78, 93), (64, 85), (52, 72)]), [7, 7, 6, 6, 6])), 145 if z == 2 else 35, 7, (3, 5))

    # --- la cabeza, encima
    L.z = 1
    cab = curva([(102, 109), (95, 110), (91, 117), (93, 126), (96, 136), (98, 144), (102, 146), (107, 144), (109, 136), (112, 126),
                 (114, 117), (110, 110)], True, 8)
    mc = L.forma(cab, 'r2')
    hocico = L.mascara(curva([(97, 136), (98, 144), (102, 147), (107, 144), (108, 136)], True, 8)) & mc
    L.agua[hocico] = NOM.index('bo')
    L.trazo(curva([(98, 122), (100, 130), (99, 136)]), False, 2)
    L.trazo(curva([(107, 122), (105, 130), (106, 136)]), False, 2)
    L.pelos(L.mascara(elipse(102.5, 114, 5, 4)), 90, 4, (2, 3), 1)
    ojo = """
.###.
#w#w#
.###.
"""
    L.dibujo(ojo, 96, 120, mm)
    L.dibujo(ojo, 109, 120, mm)
    L.dibujo("""
.#####.
#######
..###..
...#...
.##.##.
""", 102, 141, {})

    # --- lo que cuelga
    def hilo(x, y0, y1):
        for y in range(y0, y1):
            if (y - y0) % 4 != 3:
                L.pon(x, y, 1)
    L.z = 2; hilo(57, 86, 92); L.dibujo(HOJA, 57, 99, mm)
    L.z = 3; hilo(27, 85, 94); L.dibujo(HONGO, 27, 100, mm)
    L.z = 4; L.dibujo(PAJARO, 27, 24, mm)
    L.z = 5; L.dibujo(CINTA, 74, 22, mm)
    L.z = 6; hilo(147, 86, 91); L.dibujo(PEZ, 147, 100, mm)
    L.z = 7; L.dibujo(NIDO, 174, 79, mm)
    L.z = 8; hilo(191, 47, 53); L.dibujo(SACO, 191, 60, mm)
    L.z = 9; hilo(156, 35, 38); L.dibujo(FRASCO, 156, 45, mm)

    # --- la serpiente, entre las astas
    L.z = 10
    c = [(101, 84), (109, 80), (107, 74), (98, 71), (95, 64), (103, 60), (109, 54), (105, 47), (98, 43), (99, 35)]
    ms = L.forma(rama(c, [1, 3, 5, 5, 6, 6, 6, 6, 5, 5], 10), 'm1', sombra=2, ang=30, paso=2)
    L.dibujo("""
..####...
.#mmmm##.
#mm#mmmm#
#mmmm####
.#mm#....
..##.....
""", 101, 33, mm)
    L.dibujo("""
..r.r
rrrr.
..r.r
""", 108, 34, {'r': 'r1'})
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: para mirarla sola, x4
    import sys
    L = dibujar()
    ver([L.pintada(hoja()), L.pintada(hoja(), (1, 2, 6, 7), (3, 4, 8))], sys.argv[1])
