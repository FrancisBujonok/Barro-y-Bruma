"""Render de Blender (960 x 540) -> fondo del menú en 480 x 270, en la paleta del juego.
1. Niebla: mezcla hacia el color de la bruma según la distancia (depth.png), con tramado Bayer 4x4 por niveles.
2. Bajada 2x por votación (el color más frecuente de cada bloque 2x2).
3. Ajuste a la paleta y limpieza de píxeles sueltos.
Uso: python menu_post.py <carpeta con color_N.png y depth.png> <carpeta de salida>"""
import os
import sys
from collections import Counter
import numpy as np
from PIL import Image

PAL_HEX = ['141210', '2a2420', '3d332b', '594a3c', '7a6650', '9c8a70', '3f3e3b', '6e6c66', '9a968c', 'c4bfb2',
           '2f3436', '4f5a5c', '7d8584', '3e1a18', '6b2a24', '8f4a36', 'b08a6a', 'd2ac88', 'e6e2d4', '2c2738',
           '5b5170', '4e4b34', '6f6a45', 'b24a36', '1f2a1f', '2b3a2a', '3b4a33', '4f5c40', '1f1c1a']
# the two violets are the Bruma's own colours: kept out of the scenery
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in PAL_HEX if h not in ('2c2738', '5b5170')], float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0 + 1 / 32
FOG = np.array([0x4f, 0x5a, 0x5c], float)       # la bruma de noche: pizarra
FOG_FAR = np.array([0x6e, 0x6c, 0x66], float)


def snap(img):
    """Nearest palette colour (perceptual weights)."""
    w = np.array([2.0, 4.0, 3.0])
    d = (((img[..., None, :] - PAL[None, None]) ** 2) * w).sum(-1)
    return PAL[d.argmin(-1)]


def vote(img, f=2):
    H, W = img.shape[0] // f, img.shape[1] // f
    out = np.zeros((H, W, 3))
    for y in range(H):
        for x in range(W):
            blk = [tuple(c) for c in img[y * f:(y + 1) * f, x * f:(x + 1) * f].reshape(-1, 3)]
            out[y, x] = Counter(blk).most_common(1)[0][0]
    return out


def clean(img):
    out = img.copy()
    H, W, _ = img.shape
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            c = tuple(img[y, x])
            n = [tuple(img[y, x + 1]), tuple(img[y, x - 1]), tuple(img[y + 1, x]), tuple(img[y - 1, x])]
            cn = Counter(v for v in n if v != c)
            if cn and cn.most_common(1)[0][1] >= 3:
                out[y, x] = cn.most_common(1)[0][0]
    return out


def fog_amount(dist):
    """dist in metres -> 0..1 of fog."""
    near, far = 16.0, 95.0
    t = np.clip((dist - near) / (far - near), 0, 1)
    return np.clip(t ** 1.1 * 0.8, 0, 0.8)


def process(color_png, depth_png):
    col = np.array(Image.open(color_png).convert('RGB'), float)
    dep = np.array(Image.open(depth_png))
    if dep.ndim == 3:
        dep = dep[..., 0]
    dist = dep.astype(float) / (65535.0 if dep.dtype == np.uint16 else 255.0) * 100.0
    # lift the darks a little (the night render sits below the palette's darkest steps), then the palette
    col = 255.0 * np.clip(col / 255.0, 0, 1) ** 0.88
    base = snap(col)
    H, W = dist.shape
    k = fog_amount(dist)
    yy, xx = np.mgrid[0:H, 0:W]
    thr = BAYER[(yy // 2) % 4, (xx // 2) % 4]       # dither on the 480 grid (2x2 blocks)
    far = np.clip((dist - 40) / 50, 0, 1)[..., None]
    fogc = FOG * (1 - far) + FOG_FAR * far
    # three steps: the colour, half fog, full fog
    half = snap(base * 0.5 + fogc * 0.5)
    full = snap(fogc)
    out = base.copy()
    m1 = (k * 2 > thr)
    out[m1] = half[m1]
    m2 = ((k - 0.5) * 2 > thr)
    out[m2] = full[m2]
    small = vote(out, 2)
    small = clean(snap(small))
    return Image.fromarray(small.astype(np.uint8), 'RGB')


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    i = 0
    while os.path.exists(os.path.join(src, 'color_%d.png' % i)):
        im = process(os.path.join(src, 'color_%d.png' % i), os.path.join(src, 'depth.png'))
        im.save(os.path.join(dst, 'frame_%02d.png' % i))
        print('frame', i, im.size)
        i += 1
