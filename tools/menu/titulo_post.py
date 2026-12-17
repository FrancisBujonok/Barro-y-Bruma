"""Título del menú: render de Blender (tools/blender/titulo_build.py, 4x, fondo transparente) -> titulo.png.
1. Bajada 4x: un bloque es letra si al menos 7 de sus 16 píxeles lo son.
2. Tonos: el brillo de cada bloque elige un escalón de la rampa de su material (hierro, óxido o musgo, todos de la
   paleta), así el relieve se lee en vez de quedar un gris plano.
3. Bruma: jirones violetas tramados que salen de debajo de las letras (solo detrás, nunca encima).
4. Contorno oscuro de un píxel y sombra abajo a la derecha, como el título anterior.
Uso: python titulo_post.py <render 4x.png> <salida titulo.png>"""
import sys
from collections import Counter
import numpy as np
from PIL import Image

PAL_HEX = ['141210', '2a2420', '3d332b', '594a3c', '7a6650', '9c8a70', '3f3e3b', '6e6c66', '9a968c', 'c4bfb2',
           '2f3436', '4f5a5c', '7d8584', '3e1a18', '6b2a24', '8f4a36', 'b08a6a', 'd2ac88', 'e6e2d4',
           '4e4b34', '6f6a45', 'b24a36', '1f2a1f', '2b3a2a', '3b4a33', '4f5c40', '1f1c1a']
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in PAL_HEX], float)
INK = (0x14, 0x12, 0x10)
VIOLET = [(0x2c, 0x27, 0x38), (0x5b, 0x51, 0x70)]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0 + 1 / 32
F = 4
IRON = [(0x1f, 0x1c, 0x1a), (0x2f, 0x34, 0x36), (0x4f, 0x5a, 0x5c), (0x7d, 0x85, 0x84), (0x9a, 0x96, 0x8c)]
RUST = [(0x3e, 0x1a, 0x18), (0x6b, 0x2a, 0x24), (0x8f, 0x4a, 0x36)]
MOSS = [(0x1f, 0x2a, 0x1f), (0x2b, 0x3a, 0x2a), (0x3b, 0x4a, 0x33)]


def snap(rgb):
    w = np.array([2.0, 4.0, 3.0])
    d = (((rgb[..., None, :] - PAL[None, None]) ** 2) * w).sum(-1)
    return PAL[d.argmin(-1)]


def main(src, dst):
    im = np.array(Image.open(src).convert('RGBA'), float)
    rgb, a = im[..., :3], im[..., 3] / 255.0
    H, W = a.shape[0] // F, a.shape[1] // F
    # each 4x4 block: is it letter, its mean colour (opaque pixels only)
    mask = np.zeros((H, W), bool)
    mean = np.zeros((H, W, 3))
    for y in range(H):
        for x in range(W):
            blk_a = a[y * F:(y + 1) * F, x * F:(x + 1) * F]
            if (blk_a > 0.5).sum() < 7:
                continue
            mask[y, x] = True
            mean[y, x] = rgb[y * F:(y + 1) * F, x * F:(x + 1) * F][blk_a > 0.5].mean(0)
    # tones, not nearest colours: the light of the render becomes steps of each material's ramp, so the
    # relief reads (bright bevels up-left, dark faces down-right) instead of one flat grey
    lum = mean @ np.array([0.3, 0.59, 0.11])
    lo, hi = np.percentile(lum[mask], 4), np.percentile(lum[mask], 97)
    t = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            if not mask[y, x]:
                continue
            r, g, b = mean[y, x]
            if r > g + 10 and r > b + 10:
                ramp = RUST
            elif g > r + 4 and g > b + 2:
                ramp = MOSS
            else:
                ramp = IRON
            i = min(len(ramp) - 1, int(t[y, x] * len(ramp)))
            out[y, x] = ramp[i] + (255,)

    # room around for the outline, the shadow and the Bruma
    pad_x, pad_top, pad_bot = 6, 3, 9
    big = np.zeros((H + pad_top + pad_bot, W + 2 * pad_x, 4), np.uint8)
    big[pad_top:pad_top + H, pad_x:pad_x + W] = out
    letter = big[..., 3] > 0
    HH, WW = letter.shape

    # Bruma: a band under the letters, thick under each one and torn by noise, fading downwards
    rnd = np.random.default_rng(7)
    noise = rnd.random((HH // 2 + 2, WW // 3 + 2))
    noise = np.kron(noise, np.ones((2, 3)))[:HH, :WW]
    cols_bottom = np.full(WW, -1)
    for x in range(WW):
        ys = np.nonzero(letter[:, x])[0]
        if len(ys):
            cols_bottom[x] = ys.max()
    # spread the bottoms sideways so the mist runs between the letters too
    spread = cols_bottom.copy()
    for x in range(WW):
        lo, hi = max(0, x - 5), min(WW, x + 6)
        spread[x] = cols_bottom[lo:hi].max()
    yy, xx = np.mgrid[0:HH, 0:WW]
    thr = BAYER[yy % 4, xx % 4]
    mist = np.zeros((HH, WW), np.uint8)              # 0 none, 1 dark violet, 2 light violet
    for x in range(WW):
        b = spread[x]
        if b < 0:
            continue
        for y in range(max(0, b - 5), HH):
            d = y - b                                 # -5 .. under the letter
            k = (1.0 - abs(d + 1) / 7.0) * (0.55 + 0.6 * noise[y, x])
            if k > thr[y, x]:
                mist[y, x] = 2 if (k > 0.85 and d >= -1 and d <= 1) else 1

    # outline (4 neighbours and the shadow corner)
    solid = letter.copy()
    ring = np.zeros_like(solid)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
        sh = np.zeros_like(solid)
        sh[max(0, dy):HH + min(0, dy), max(0, dx):WW + min(0, dx)] = solid[max(0, -dy):HH - max(0, dy), max(0, -dx):WW - max(0, dx)]
        ring |= sh
    ring &= ~solid
    # drop shadow one more pixel down-right
    shadow = np.zeros_like(solid)
    shadow[2:, 2:] = solid[:-2, :-2]
    shadow &= ~solid & ~ring

    res = np.zeros((HH, WW, 4), np.uint8)
    res[mist == 1] = VIOLET[0] + (255,)
    res[mist == 2] = VIOLET[1] + (255,)
    res[shadow] = INK + (255,)
    res[ring] = INK + (255,)
    res[solid] = big[solid]
    img = Image.fromarray(res, 'RGBA')
    img = img.crop(img.getbbox())
    img.save(dst)
    print(img.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
