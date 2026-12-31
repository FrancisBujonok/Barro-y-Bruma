"""Lo que comparten las cuatro laminas: el marco, los fondos, la tierra y las plantas, segun los modelos de los siglos XII y XIII."""
from pluma import *


def regla(L, a, b, w=.9, color='k0'):
    """Una linea trazada con regla y pluma: derecha, pero de mano."""
    L.pluma([a, ((a[0] + b[0]) / 2 + L.r.uniform(-.4, .4), (a[1] + b[1]) / 2 + L.r.uniform(-.4, .4)), b], w, color, puntas=.8, tiembla=.12, boceto='k3')


def marco(L, x0, y0, x1, y1, ancho=8.5, fuera='r2', dentro='s1', motivo='zarcillo'):
    """Dos bandas de color con su adorno en blanco, entre rayas de tinta que se pasan en las esquinas."""
    q = [(x0, y0 + .8), (x1 - .4, y0), (x1 + .5, y1 - .5), (x0 + .6, y1 + .4)]
    i = [(x0 + ancho, y0 + ancho + .5), (x1 - ancho, y0 + ancho), (x1 - ancho + .4, y1 - ancho), (x0 + ancho + .3, y1 - ancho + .3)]
    m = [((a[0] * .45 + b[0] * .55), (a[1] * .45 + b[1] * .55)) for a, b in zip(q, i)]
    for A, B, col in ((q, m, fuera), (m, i, dentro)):
        for k in range(4):
            L.mancha([A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]], col, recta=True, suelto=.25, corre=(0, 0), claro=mez(col, 'p1', .28))
    # adorno
    for k in range(4):
        a = tuple((q[k][c] + m[k][c]) / 2 for c in (0, 1)); b = tuple((q[(k + 1) % 4][c] + m[(k + 1) % 4][c]) / 2 for c in (0, 1))
        c1 = tuple((i[k][c] + m[k][c]) / 2 for c in (0, 1)); d1 = tuple((i[(k + 1) % 4][c] + m[(k + 1) % 4][c]) / 2 for c in (0, 1))
        LL = math.dist(a, b); ux, uy = (b[0] - a[0]) / LL, (b[1] - a[1]) / LL; nx, ny = -uy, ux
        if motivo == 'zarcillo':
            n = int(LL / 9.5)
            for j in range(n):
                t0 = (j + .25 + L.r.uniform(-.1, .1)) * LL / n; s = 1 if j % 2 else -1
                f = lambda t, h: (a[0] + ux * (t0 + t) + nx * h * s, a[1] + uy * (t0 + t) + ny * h * s)
                L.blanco([f(0, -1.2), f(2.2, 1.0), f(4.6, .9), f(5.6, -.6), f(4.4, -.9)], .5)
            n = int(LL / 5)
            for j in range(n):
                t = (j + .5) * LL / n
                L.blanco([(c1[0] + ux * t, c1[1] + uy * t), (c1[0] + ux * t + .5, c1[1] + uy * t + .3)], .75, puntas=1)
        elif motivo == 'dientes':
            n = int(LL / 5.2)
            z = []
            for j in range(n * 2 + 1):
                t = j * LL / (n * 2); h = 1.4 if j % 2 else -1.4
                z.append((a[0] + ux * t + nx * h, a[1] + uy * t + ny * h))
            L.blanco(z, .5, recta=True)
            L.blanco([c1, ((c1[0] + d1[0]) / 2, (c1[1] + d1[1]) / 2), d1], .45)
        elif motivo == 'perlas':
            n = int(LL / 6.4)
            for j in range(n):
                t = (j + .5) * LL / n
                L.blanco(elipse(a[0] + ux * t, a[1] + uy * t, 1.5, 1.5, 0, 10), .5, cerrada=True)
            n = int(LL / 11)
            for j in range(n):
                t = (j + .3) * LL / n; f = lambda t2, h: (c1[0] + ux * (t + t2) + nx * h, c1[1] + uy * (t + t2) + ny * h)
                L.blanco([f(0, 1), f(3, -1), f(6, .8)], .45)
        elif motivo == 'hojas':
            n = int(LL / 8)
            for j in range(n):
                t = (j + .2) * LL / n; f = lambda t2, h: (a[0] + ux * (t + t2) + nx * h, a[1] + uy * (t + t2) + ny * h)
                L.blanco([f(0, 1.4), f(2.5, -1.3), f(5.5, -1)], .55); L.blanco([f(2.5, -1), f(4, 1.2)], .4)
                g = lambda t2, h: (c1[0] + ux * (t + t2) + nx * h, c1[1] + uy * (t + t2) + ny * h)
                L.blanco([g(3, 0), g(3.6, .2)], .8, puntas=1)
    for P, w in ((q, 1.05), (m, .55), (i, .95)):
        for k in range(4):
            a, b = P[k], P[(k + 1) % 4]
            e = 1.6 if P is q else .6
            l = math.dist(a, b); ux, uy = (b[0] - a[0]) / l, (b[1] - a[1]) / l
            regla(L, (a[0] - ux * e, a[1] - uy * e), (b[0] + ux * e, b[1] + uy * e), w)
    return i


def fondo(L, i, color, claro=None, oscuro=None, motivo='cruces', tinta='bo', veta=.45):
    """El campo de color de adentro del marco, con su diapreado."""
    L.mancha(i, color, claro, oscuro, recta=True, suelto=.3, corre=(0, 0), veta=veta)
    x0, y0, x1, y1 = i[0][0], i[0][1], i[2][0], i[2][1]
    if motivo == 'cruces':
        fila = 0
        y = y0 + 7
        while y < y1 - 3:
            x = x0 + (6 if fila % 2 else 14)
            while x < x1 - 4:
                a, b = x + L.r.uniform(-.8, .8), y + L.r.uniform(-.8, .8)
                if (fila + int(x)) % 2:
                    L.blanco([(a - 1.6, b), (a + 1.6, b + .2)], .45, alfa=.7, color=tinta); L.blanco([(a, b - 1.6), (a + .1, b + 1.6)], .45, alfa=.7, color=tinta)
                else:
                    for dx, dy in ((-.9, .6), (.9, .7), (0, -.9)):
                        L.blanco([(a + dx, b + dy), (a + dx + .3, b + dy)], .7, puntas=1, alfa=.7, color=tinta)
                x += 16
            y += 9.5; fila += 1
    elif motivo == 'rombos':
        for s in (1, -1):
            k = -((y1 - y0) if s > 0 else 0)
            while k < (x1 - x0) + ((y1 - y0) if s < 0 else 0):
                pts = [(x0 + k + s * t, y0 + t) for t in np.linspace(0, y1 - y0, 40)]
                pts = [p for p in pts if x0 + .5 < p[0] < x1 - .5]
                if len(pts) > 1:
                    L.pluma([pts[0], pts[-1]], .32, tinta, capa='pin', alfa=.55, tiembla=.08)
                k += 13
    elif motivo == 'oro':
        for _ in range(170):
            x, y = L.r.uniform(x0 + 2, x1 - 6), L.r.uniform(y0 + 2, y1 - 3)
            L.pluma([(x, y), (x + L.r.uniform(2, 7), y + L.r.uniform(-.6, .6))], .4, tinta, capa='pin', alfa=.5, tiembla=.05)


def escamas(L, x0, y0, x1, y1, color, tinta='k3', claro=None, tam=15, sobre=None):
    """La tierra como olas: escamas con dos o tres arcos adentro, de arriba hacia abajo."""
    y = y0; fila = 0
    while y < y1 + tam * .5:
        x = x0 - tam * (.5 if fila % 2 else 1)
        while x < x1 + tam:
            j = tam * L.r.uniform(.9, 1.15); a, b = x + L.r.uniform(-1, 1), y + L.r.uniform(-1.2, 1.2)
            q = [(a, b + j * .95, 1), (a - .5, b + j * .3), (a + j * .32, b), (a + j * .85, b + j * .18), (a + j * 1.08, b + j * .75), (a + j * 1.05, b + j * 1.1, 1)]
            if sobre is None or sobre(a + j / 2, b + j / 2):
                L.mancha(q, color, claro, suelto=.3)
                L.pluma(q, .75, tinta, boceto='k4')
                for k in (.28, .5, .72):
                    L.pluma([(a + j * (.12 + k * .5), b + j * .95), (a + j * (.1 + k * .55), b + j * (.2 + k * .55)), (a + j * (.45 + k * .4), b + j * (.12 + k * .5))], .5, tinta, boceto='k5')
            x += tam * .98
        y += tam * .55; fila += 1


def hoja_vid(L, x, y, giro, t=9, color='m1', envez='bo'):
    """La hoja carnosa que remata los tallos: tres lobulos y el labio doblado en blanco."""
    with L.en(x, y, t / 20, giro):
        q = [(0, 0, 1), (3, -8), (11, -12), (16, -7), (22, -8), (26, -1), (21, 4), (14, 4), (9, 7), (2, 5)]
        L.mancha(q, color); L.mancha([(9, 7), (14, 4), (21, 4), (26, -1), (20, 0), (12, 0), (6, 2)], envez, papel=False)
        L.pluma(q, .75, 'k0', cerrada=True); L.pluma([(1, 0), (9, -4), (18, -3)], .45, 'k0')


def brote(L, pts, w=1.4, color='m1', **k):
    """Un tallo con su borde de tinta y su hilo blanco."""
    q = miembro(pts, k.get('anchos', [w * 1.3, w, w * .7]))
    L.mancha(q, color); L.pluma(q, .7, 'k0', cerrada=True)


def mata(L, x, y, esc=1, color='m1', flor='r2'):
    """Una mata suelta, de las que llenan el campo."""
    with L.en(x, y, esc):
        for g, l in ((-28, 15), (0, 19), (26, 14)):
            a = math.radians(g - 90); p = (math.cos(a) * l, math.sin(a) * l)
            L.pluma([(0, 0), (p[0] * .4, p[1] * .6), p], .7, 'k1')
            f = elipse(p[0], p[1], 2.6, 3.2, g, 14); L.mancha(f, flor if g == 0 else color); L.pluma(f, .6, 'k0', cerrada=True)
        for s in (-1, 1):
            q = [(0, 0, 1), (s * 5, -5), (s * 10, -4, 1), (s * 6, 0)]; L.mancha(q, color); L.pluma(q, .6, 'k0', cerrada=True)
