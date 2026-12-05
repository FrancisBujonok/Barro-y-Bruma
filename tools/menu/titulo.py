"""Título del menú: "Barro y Bruma" con Bitstream Charter Bold en 1 bit, sombreado en dos tonos de la paleta,
contorno oscuro y sombra. Es un provisorio: un título dibujado a mano lo reemplaza sin tocar código
(Art/Menu/Cap1/titulo.png).
Uso: python titulo.py salida.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/X11/Type1/c0632bt_.pfb'      # Bitstream Charter Bold (licencia libre de Bitstream/X)
INK = (0x14, 0x12, 0x10, 255)
LIGHT = (0xc4, 0xbf, 0xb2, 255)
MID = (0x9a, 0x96, 0x8c, 255)
DARK = (0x6e, 0x6c, 0x66, 255)
RUST = (0x8f, 0x4a, 0x36, 255)


def title(text='Barro y Bruma', size=30):
    ft = ImageFont.truetype(FONT, size)
    l, t, r, b = ft.getbbox(text)
    w, h = r - l + 8, b - t + 8
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = '1'
    d.text((4 - l, 4 - t), text, font=ft, fill=255)
    mp = m.load()
    # filas ocupadas por la letra para repartir los tonos de arriba (luz) a abajo (sombra)
    rows = [y for y in range(h) if any(mp[x, y] for x in range(w))]
    top, bot = rows[0], rows[-1]
    out = Image.new('RGBA', (w + 2, h + 2), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        for x in range(w):
            if not mp[x, y]:
                continue
            f = (y - top) / max(1, bot - top)
            # luz arriba, cuerpo, una franja más oscura abajo; el borde superior de cada trazo se ilumina
            c = LIGHT if f < 0.42 else (MID if f < 0.78 else DARK)
            if y > 0 and not mp[x, y - 1] and f > 0.3:
                c = LIGHT
            op[x + 1, y + 1] = c
    # contorno de un píxel y sombra abajo a la derecha
    solid = [(x, y) for y in range(h + 2) for x in range(w + 2) if op[x, y][3]]
    S = set(solid)
    for (x, y) in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            q = (x + dx, y + dy)
            if q not in S and 0 <= q[0] < w + 2 and 0 <= q[1] < h + 2:
                op[q] = INK
    return out.crop(out.getbbox())


if __name__ == '__main__':
    im = title()
    im.save(sys.argv[1] if len(sys.argv) > 1 else 'titulo.png')
    print(im.size)
