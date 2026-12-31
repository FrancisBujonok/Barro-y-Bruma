"""Las letras capitales con que empieza cada texto (S, C, H, T), pintadas como las laminas, y la mano que senala en los margenes.
Salen capitulares.png (4 de 27 x 27) y manecilla.png (17 x 11, senala a la derecha)."""
from taller import *

LADO = 27
CAMPOS = [('m0', 'r2'), ('s0', 'r2'), ('r1', 'm1'), ('s1', 'r2')]
LETRAS = [([[(20.5, 8.5), (16, 5.4), (10, 6.4), (8.4, 10.6), (13, 13.6), (18, 16.4), (17.6, 21), (12, 22.4), (6, 19.4)]], [[1.2, 3, 5, 6, 6.4, 6, 5, 3, 1.2]]),
          ([[(21, 9), (16, 5.2), (10, 7), (7.6, 13.6), (10, 20.4), (16, 22.6), (21.5, 18.6)]], [[1.2, 3, 6, 7.4, 6, 3, 1.2]]),
          ([[(8.6, 3.4), (8.2, 13), (8.6, 23.6)], [(8.6, 14), (14, 10.4), (19, 13.6), (18.8, 19.4), (14.6, 24.4)]], [[6.4, 4.4, 6.4], [2, 4.4, 6.6, 4.4, 1]]),
          ([[(13.6, 7), (13.2, 14.6), (13.6, 23)], [(4.6, 12.4), (5, 7.4), (9.4, 6), (13.6, 6.4), (17.8, 6), (22, 7.4), (22.4, 12.4)], [(8.4, 23.4), (13.6, 22.4), (18.8, 23.4)]],
           [[6.6, 5, 6.6], [1, 3.4, 4.2, 4.6, 4.2, 3.4, 1], [1, 3, 1]])]
MANO = """
...######........
##.#wwww#........
rr##wwww######...
rr##wwwwwwwwww##.
rr##www#######ww#
rr##wwwwww####...
rr##www###.......
rr##wwwww#.......
rr##www##........
##.#www#.........
....###..........
"""


def capitulares():
    L = Hoja(6)
    for k, ((t, w), (campo, orla)) in enumerate(zip(LETRAS, CAMPOS)):
        with L.en(20 + k * 40, 40):
            q = [(.4, .4), (LADO - .4, .4), (LADO - .4, LADO - .4), (.4, LADO - .4)]; i = [(2.6, 2.6), (LADO - 2.6, 2.6), (LADO - 2.6, LADO - 2.6), (2.6, LADO - 2.6)]
            L.mancha(q, orla, recta=True, suelto=0, corre=(0, 0)); L.mancha(i, campo, recta=True, suelto=0, corre=(0, 0), veta=.4)
            for z in ([(3.6, 23), (5, 18), (3.8, 12), (5.4, 6)], [(23.4, 22), (22, 16), (23.6, 10), (21.6, 4.4)], [(12, 24), (16, 23.6), (20, 24)], [(12.6, 12), (14, 14.6), (12.6, 17)]): L.blanco(z, .45, color='g9', alfa=.8)
            for a in (q, i):
                for j in range(4): regla(L, a[j], a[(j + 1) % 4], .9 if a is q else .6)
            for p, a in zip(t, w): m = miembro(p, a); L.pluma(m, 1.7, 'k0', cerrada=True)
            for p, a in zip(t, w): m = miembro(p, a); L.mancha(m, 'bo', claro='bo', oscuro='p1', papel=False, suelto=.1, corre=(0, 0))
            for p, a in zip(t, w): L.pluma([p[len(p) // 2 - 1], p[len(p) // 2], p[len(p) // 2 + 1 if len(p) > 2 else -1]], .5, 'k5')
    im = Image.fromarray(L.imagenes()[0])
    out = Image.new('RGBA', (LADO * 4, LADO), (0, 0, 0, 0))
    for k in range(4): out.paste(im.crop((20 + k * 40, 40, 20 + k * 40 + LADO, 40 + LADO)), (k * LADO, 0))
    return out


def manecilla():
    f = MANO.strip('\n').split('\n')
    out = Image.new('RGBA', (len(f[0]), len(f)), (0, 0, 0, 0))
    col = {'#': rgb('k0'), 'w': rgb('bo'), 'r': rgb('r1')}
    for y, l in enumerate(f):
        for x, c in enumerate(l):
            if c in col: out.putpixel((x, y), col[c] + (255,))
    return out
