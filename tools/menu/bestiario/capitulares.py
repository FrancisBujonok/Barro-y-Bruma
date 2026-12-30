"""Las cuatro letras capitales con que empieza cada texto (S, C, H, T) y la mano que senala, como en los margenes de los
manuscritos. Salen capitulares.png (4 de 27 x 27) y manecilla.png (17 x 11, senala a la derecha)."""
from tinta import *

LADO = 27
LETRAS = [('r2', [[(20, 8), (15, 5), (9, 7), (9, 12), (14, 14), (18, 17), (17, 21), (12, 22), (6, 19)]], [[1, 3, 5, 6, 6, 6, 5, 3, 1]]),
          ('k3', [[(20, 9), (15, 5), (9, 8), (7, 14), (9, 20), (15, 23), (21, 19)]], [[1, 3, 6, 7, 6, 3, 1]]),
          ('m1', [[(8, 3), (8.5, 13), (8, 24)], [(9, 14), (14, 10.5), (18.5, 14), (18, 20), (14, 24.5)]], [[6, 4, 6], [2, 4, 6, 4, 1]]),
          ('s1', [[(4, 9), (9, 5), (15, 7), (23, 4)], [(15, 7), (10, 11), (9, 17), (13, 22), (20, 20)]], [[1, 4, 4, 1], [2, 5, 7, 4, 1]])]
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
    L = Lamina(4)
    for k, (campo, trazos, anchos) in enumerate(LETRAS):
        ox = k * (LADO + 3) + 1
        L.forma([(ox, 1), (ox + LADO - 1.01, 1), (ox + LADO - 1.01, LADO - .01), (ox, LADO - .01)], campo, gordo=False, corrida=(0, 0))
        # zarcillos en el campo
        for q in ([(3, 22), (4, 25), (9, 25)], [(24, 13), (22, 24), (17, 25)], [(3, 12), (3, 4), (7, 3)], [(23, 3), (25, 7), (23, 11)]):
            L.trazo(curva([(ox + x, y) for x, y in q]), False, 2)
        for t, w in zip(trazos, anchos):
            L.forma(rama([(ox + x, y) for x, y in t], w, 10), 'bo', gordo=False, corrida=(0, 0))
        for t, w in zip(trazos, anchos):           # sin linea donde se cruzan dos trazos
            m = L.mascara(rama([(ox + x, y) for x, y in t], [max(0.1, v - 2.2) for v in w], 10))
            L.tinta[m] = 0; L.agua[m] = NOM.index('bo')
    im = L.pintada()
    out = Image.new('RGBA', (LADO * 4, LADO), (0, 0, 0, 0))
    for k in range(4):
        out.paste(im.crop((k * (LADO + 3) + 1, 1, k * (LADO + 3) + 1 + LADO, 1 + LADO)), (k * LADO, 0))
    return out


def manecilla():
    f = MANO.strip('\n').split('\n')
    out = Image.new('RGBA', (len(f[0]), len(f)), (0, 0, 0, 0))
    col = {'#': rgb('k0'), 'w': rgb('bo'), 'r': rgb('r1')}
    for y, l in enumerate(f):
        for x, c in enumerate(l):
            if c in col:
                out.putpixel((x, y), col[c] + (255,))
    return out


if __name__ == '__main__':          # python <este archivo> muestra.png: para mirarla sola, x4
    import sys
    a, b = capitulares(), manecilla()
    im = Image.new('RGB', (140, 30), rgb('p1')); im.paste(a, (2, 2), a); im.paste(b, (116, 8), b)
    im.resize((1120, 240), 0).save(sys.argv[1])
