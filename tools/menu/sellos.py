"""Barro y Bruma - baja los sellos de Blender (tools/blender/sellos_build.py) a una sola hoja de 8 sellos de 32 px en la
paleta. Uso (desde BrumaPx): python tools/menu/sellos.py  ->  Assets/Resources/Hud/sellos_32.png"""
import os, sys
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'blender'))
import pixelize
sys.path.insert(0, AQUI)
from simbolos import ORDEN

if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join('art_src', 'hud_mockups', 'render')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join('Assets', 'Resources', 'Hud', 'sellos_32.png')
    im = Image.new('RGBA', (32 * 8, 32), (0, 0, 0, 0))
    for n, k in enumerate(ORDEN[:8]):
        im.paste(pixelize.pixelize(os.path.join(src, 'sello_%s.png' % k)), (n * 32, 0))
    im.save(out)
    print(out)
