"""El zorro (Sombra): arriba se hace el muerto; la rama es su madriguera, con camaras y mas de una salida.
Zonas: 1 entrada (el zorro y la boca), 2 cola que barre, 3 pata de noche, 4 segunda salida, 5 hacerse el muerto,
6 soplar la vela, 7 de que lado mira, 8 oreja en tierra, 9 paciencia, 10 el gallinero. 0: paisaje, siempre pintado."""
from tinta import *

ESCOBA = """
................#
..............###
.....#####...#r#.
...##rrrrr###rr#.
..#rrrrrrrrrrr#..
.#wwrr-rr-rrr#...
#wwwwrr-rr-r#....
#wwwwwrrrrr#.....
.#wwwrr-r##......
..##www##........
....###..........
"""
PATA = """
....##.##....
...#kk#kk#...
...#kk#kk#...
.##.##.##.##.
#kk#.....#kk#
#kk#.###.#kk#
.##.#kkk#.##.
...#kkkkk#...
..#kkkkkkk#..
..#kkkkkkk#..
...##kkk##...
.....###.....
"""
CALAVERA = """
....########....
..##wwwwwwww##..
.#wwwwwwwwwwww#.
.#wwwwwwwwwwww#.
#ww###wwww###ww#
#ww####ww####ww#
#ww###wwww###ww#
.#wwwww##wwwww#.
.##www#ww#www##.
...#wwwwwwww#...
...#w#w##w#w#...
...#w#w##w#w#...
....########....
"""
VELA = """
......--.....
.....-..-....
.......-.....
......-......
......#......
......#......
....#####....
....#www#....
....#wwk#....
....#www#....
....#wwk#....
.##.#wwk#.##.
#kk#######kk#
.##kkkkkkk##.
...#######...
"""
OJO = """
......#####......
...###wwwww###...
..#www#####www#..
.#www#aaaaa#www#.
#wwww#a###a#wwww#
#wwww#a###a#wwww#
.#www#aaaaa#www#.
..#www#####www#..
...###wwwww###...
......#####......
"""
OREJA = """
...........#...
#........#..#..
##........#..#.
#r##...#...#.#.
#rwr##..#..#..#
.#rwwr#.#..#..#
.#rwwwr##..#..#
..#rwwwr#..#..#
..#rwwwr#.#..#.
...#rwrrr#...#.
...#######..#..
"""
CARACOL = """
......#####.......
....##kkkkk##.....
...#kk#####kk#....
#.#kk#kkkkk#kk#...
.##kk#k###k#kk#...
.#w#k#k#kk#kkk#...
#ww#kk#k##kkkk#...
#www#kkkkkkkk#ww..
.#wwww#######wwww#
..###############.
"""
HUELLAS = """
.........#.#.....
........#...#....
.#.#......##.....
#...#.....##.#.#.
..##........#...#
..##.#.#......##.
....#...#.....##.
......##.........
......##.........
"""

GY = 62      # la linea del suelo


def hondo(y):
    return GY + (y - 78) * (206 - GY) / 128.0


CAM = {   # zona: centro y radios de cada camara
    1: (34, 100, 12, 9), 2: (28, 137, 15, 11), 3: (36, 177, 15, 12), 4: (166, 185, 15, 11), 5: (91, 153, 17, 13),
    6: (83, 109, 15, 12), 7: (128, 107, 15, 11), 8: (174, 126, 14, 11), 9: (137, 150, 15, 10)}
TUN = [   # (zona a la que pertenece, puntos)
    (2, [(32, 100), (24, 118), (28, 137)]), (6, [(34, 100), (58, 98), (83, 109)]), (3, [(28, 137), (24, 158), (36, 177)]),
    (5, [(28, 137), (58, 148), (91, 153)]), (5, [(83, 109), (92, 130), (91, 153)]), (7, [(83, 109), (106, 100), (128, 107)]),
    (8, [(128, 107), (152, 112), (174, 126)]), (9, [(91, 153), (114, 158), (137, 150)]), (4, [(36, 177), (80, 194), (124, 190), (166, 185)]),
    (4, [(137, 150), (146, 168), (166, 185)]), (9, [(174, 126), (158, 142), (137, 150)]), (10, [(174, 126), (186, 104), (178, 84), (176, 70)])]


for _z in CAM:
    CAM[_z] = (CAM[_z][0], hondo(CAM[_z][1]), CAM[_z][2] + 1, CAM[_z][3] + 1)
TUN = [(z, [(x, hondo(y) if y > 72 else GY - 4) for x, y in p]) for z, p in TUN]


def arriba_del_suelo(M, mm):
    """El zorro, los cuervos y el gallinero: se dibujan aparte y se apoyan en la linea del suelo."""
    L = Lamina(3)
    base = 78
    # --- el zorro, panza arriba, haciendose el muerto
    L.z = 1
    L.miembro([(122, 71), (134, 73), (146, 72), (158, 66)], [5, 11, 12, 2], 'r2', sombra=3, corrida=(0, 0))
    punta = L.mascara(rama([(122, 71), (134, 73), (146, 72), (158, 66)], [5, 11, 12, 2])) & (np.indices((H, W))[1] > 147)
    L.agua[punta] = NOM.index('bo')
    for p, w in (([(114, 64), (119, 53), (116, 45), (110, 42)], [8, 5, 5, 4]), ([(84, 62), (82, 51), (87, 43), (93, 41)], [7, 5, 5, 4])):
        L.miembro(p, w, 'k2')
    cuerpo = curva([(66, 66), (74, 60), (88, 59), (104, 59), (117, 61), (125, 68), (122, 75), (106, 77), (86, 77), (70, 76)], True)
    m = L.forma(cuerpo, 'r2', sombra=4, ang=55, paso=3)
    panza = L.mascara(curva([(72, 61), (90, 58), (112, 59), (112, 64), (92, 65), (76, 66)], True, 8)) & m
    L.agua[panza] = NOM.index('bo')
    L.pelos(m & ~panza, 190, 12, (3, 5), 1)
    for p, w in (([(105, 63), (108, 52), (103, 44), (97, 43)], [8, 5, 5, 4]), ([(75, 64), (71, 53), (74, 45), (79, 42)], [7, 5, 5, 4])):
        L.miembro(p, w, 'r2')
        x, y = p[-1]
        q = L.mascara(rama(p, w)) & (np.indices((H, W))[0] < y + 3)
        L.agua[q] = NOM.index('k2')
    # la cabeza, de costado, con la lengua afuera y un ojo abierto
    L.forma(curva([(70, 60, 1), (67, 50, 1), (61, 58)], True, 8), 'k2')
    cab = curva([(74, 66), (69, 60), (62, 58), (56, 62), (47, 66), (40, 69), (42, 72), (52, 73), (54, 76), (66, 77), (73, 74)], True)
    mc = L.forma(cab, 'r2', sombra=0)
    q = L.mascara(curva([(40, 70), (52, 70), (62, 71), (70, 77), (54, 78), (42, 74)], True, 6)) & mc
    L.agua[q] = NOM.index('bo')
    L.forma(curva([(66, 61, 1), (60, 50, 1), (57, 61, 1)], True, 8), 'r2')
    L.dibujo(".##\n###\n.#.", 41, 69, mm)
    L.trazo(curva([(43, 72), (50, 72), (56, 71)]), False, 1)
    L.forma(curva([(45, 73), (41, 75), (38, 80), (42, 81), (47, 77), (50, 73)], True, 8), 'r1', gordo=False)
    L.dibujo(".##.\n#ww#\n.##.", 57, 66, mm)

    # --- los cuervos que bajan a comer
    L.z = 0
    L.dibujo("""
..........##....
.........#ss##..
........#sw#s##k
...##..##sss##..
.##ss##ssss#....
#ssss#ssss#.....
.###sssss#......
#sss####........
.##..#.#........
.....#.#........
....##.##.......
""".replace('s', 'S'), 97, 52, dict(S='s0', w='bo', k='k5'))
    L.dibujo("""
..##.............
.#SS##...........
..#SSS##.........
...#SSSS#....##..
....#SSSS#.##SS#.
.##..#SSSS#SSw##.
#SS###SSSSSSS##kk
.#SSSSSSSSS##....
..###SSSS##......
.....#SS#........
....#SS#.........
.....##..........
""", 22, 40, dict(S='s0', w='bo', k='k5'))

    # --- el gallinero
    L.z = 10
    L.forma([(164, 76), (164, 50), (192, 50), (192, 76)], 'k4', sombra=4, ang=90, paso=3)
    L.forma([(159, 53), (178, 32), (197, 53)], 'r1', sombra=4, ang=0, paso=3)
    for k in range(3):
        L.trazo([(170 - k * 3.5 + 1, 41 + k * 4), (186 + k * 3.5 - 1, 41 + k * 4)], False, 2)
    L.forma([(172, 77), (172, 62), (175, 58), (181, 58), (184, 62), (184, 77)], 'k0', gordo=False)
    L.dibujo("""
...##....
..#rr#...
..#ww#...
.k#w#w#..
...#www#.
..#wwww#.
..#wwww#.
.#www-w#.
.#wwwww#.
..#####..
""", 178, 70, mm)

    d = GY - base
    hay = (L.tinta > 0) | (L.agua >= 0) | (L.zona > 0)
    ys, xs = np.nonzero(hay)
    for y, x in zip(ys, xs):
        if 0 <= y + d < H and not (y + d > GY + 1 and L.zona[y, x] != 1):
            for q in ('tinta', 'agua', 'zona', 'linea'):
                getattr(M, q)[y + d, x] = getattr(L, q)[y, x]


def dibujar():
    L = Lamina(11)
    mm = dict(r='r2', w='bo', k='k5', b='p0', a='r1', s='s2', m='m1', g='g8')
    # --- la tierra, en corte
    L.z = 0
    r = L.rnd
    arriba = curva([(4, GY + 2), (30, GY - 1), (60, GY), (100, GY + 1), (140, GY - 1), (170, GY), (201, GY + 2)], False, 10)
    abajo = [(201 + r.uniform(-1, 1), y) for y in range(GY + 8, 196, 8)] + [(x, 206 + r.uniform(-3, 2)) for x in range(196, 4, -7)] + \
            [(4 + r.uniform(-1, 1), y) for y in range(200, GY + 6, -8)]
    tierra = L.forma(arriba + abajo, 'k3', gordo=False, contorno=False, corrida=(0, 0))
    # capas de tierra: lineas de buril, onduladas
    for y in range(GY + 5, 210, 4):
        pts = [(x, y + 1.6 * math.sin(x * 0.045 + y * 0.09) + r.uniform(-.4, .4)) for x in range(0, 208, 8)]
        L.trazo(curva(pts), False, 2, solo=tierra, corta=0.05)
    # piedras y huesos en la tierra
    for x, y, a, b in ((60, 122, 6, 4), (112, 131, 5, 4), (57, 168, 7, 5), (112, 176, 6, 4), (190, 158, 6, 5), (152, 92, 6, 3), (12, 112, 4, 3),
                       (10, 190, 4, 5), (72, 180, 4, 3), (192, 98, 4, 5), (70, 90, 5, 3), (140, 172, 4, 3), (118, 91, 4, 3)):
        L.forma(elipse(x, hondo(y), a, b, r.uniform(-20, 20), 14), 'k4', sombra=1)
    L.trazo(arriba, False, 1)
    for i in range(0, len(arriba), 1):
        L.pon(int(arriba[i][0]), int(arriba[i][1]) + 1, 1)

    # --- la madriguera
    hueco = {}
    for z, pts in TUN:
        L.z = z
        hueco[id(pts)] = L.mascara(rama(pts, [9, 9, 9], 14))
        L.miembro(pts, [9, 8.5, 9], remate=False, corrida=(0, 0))
    for z, (x, y, a, b) in CAM.items():
        L.z = z
        rr = random.Random(z * 7)
        e = [(px + rr.uniform(-1.6, 1.6), py + rr.uniform(-1.2, 1.2)) for px, py in elipse(x, y, a, b, 0, 10)]
        L.forma(curva(e, True, 6), None)
    # abrir las bocas de los tuneles dentro de las camaras y entre si
    aire = np.zeros((H, W), bool)
    for z, pts in TUN:
        aire |= L.mascara(rama(pts, [6.2, 6, 6.2], 14))
    for z, (x, y, a, b) in CAM.items():
        aire |= L.mascara(elipse(x, y, a - 2.2, b - 2.2))
    pisos = {}
    for z, pts in TUN:
        pisos.setdefault(z, np.zeros((H, W), bool))
        pisos[z] |= L.mascara(rama(pts, [6.2, 6, 6.2], 14))
    for z in sorted(pisos):
        L.z = z; L.hueco(pisos[z])
    for z, (x, y, a, b) in CAM.items():
        L.z = z; L.hueco(L.mascara(elipse(x, y, a - 2.2, b - 2.2)))

    # la segunda salida: sale de la hoja
    L.z = 4
    sal = [(166, hondo(185)), (186, hondo(188)), (207, hondo(184))]
    L.miembro(sal, [9, 8, 10], remate=False)
    L.hueco(L.mascara(rama(sal, [6, 6, 7], 14)))

    x, y, a, b = CAM[4]
    L.hueco(L.mascara(elipse(x, y, a - 2.2, b - 2.2)))
    # que no quede papel suelto entre el aire y la linea
    todo = {4: L.mascara(rama(sal, [9, 8, 10], 14))}
    for z, pts in TUN:
        todo[z] = todo.get(z, np.zeros((H, W), bool)) | L.mascara(rama(pts, [9, 8.5, 9], 14))
    for z, (x, y, a, b) in CAM.items():
        todo[z] = todo.get(z, np.zeros((H, W), bool)) | L.mascara(elipse(x, y, a + 1.5, b + 1.5))
    for z in sorted(todo):
        L.z = z; L.hueco(todo[z] & (L.tinta == 0) & (L.agua < 0) & (L.zona > 0))

    # --- la boca, y el pasto
    L.z = 1
    boca = curva([(26, GY - 2), (30, GY + 7), (28, GY + 19), (41, GY + 19), (44, GY + 7), (47, GY - 2)], False, 8)
    m = L.mascara(boca + [(47, GY - 4), (26, GY - 4)])
    L.trazo(boca, False, 1)
    L.hueco(m & ~L.corre(~m, 1, 0) & ~L.corre(~m, -1, 0))
    L.hueco(L.mascara(curva([(29, GY + 14), (31, GY + 26), (40, GY + 26), (41, GY + 14)], True, 8)))
    L.tinta[GY - 4:GY + 1, 27:46] = 0
    L.z = 0
    for x in (8, 11, 15, 52, 118, 122, 126, 148, 151, 199):
        h = 5 + (x * 7) % 5
        L.trazo(curva([(x, GY - 1), (x + (1 if x % 2 else -2), GY - 1 - h)]), False, 1)

    arriba_del_suelo(L, mm)
    # --- lo que hay en cada camara
    for z, d in ((2, ESCOBA), (3, PATA), (4, HUELLAS), (5, CALAVERA), (6, VELA), (7, OJO), (8, OREJA), (9, CARACOL)):
        L.z = z
        x, y, a, b = CAM[z]
        L.dibujo(d, x, int(y), mm)
    return L


if __name__ == '__main__':          # python <este archivo> muestra.png: para mirarla sola, x4
    import sys
    L = dibujar()
    ver([L.pintada(hoja()), L.pintada(hoja(), (0, 1, 2, 6), (3, 5, 7))], sys.argv[1])
