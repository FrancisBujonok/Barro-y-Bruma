"""Barro y Bruma - arma todo lo del bestiario del cuaderno (claude/habilidades.md).
Uso (desde BrumaPx): python tools/menu/bestiario/laminas.py [carpeta]
Sale en Assets/Resources/Hud/Bestiario: <rama>.png y <rama>_zonas.png (205 x 212), capitulares.png y manecilla.png."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tinta import NOM, rgb
import numpy as np
from PIL import Image
import jabali, zorro, ciervo, mandragora, capitulares

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('Assets', 'Resources', 'Hud', 'Bestiario')
    os.makedirs(out, exist_ok=True)
    pal = {rgb(n) for n in NOM}
    for m in (jabali, zorro, ciervo, mandragora):
        L = m.dibujar()
        L.guardar(os.path.join(out, m.__name__))
        a = np.asarray(Image.open(os.path.join(out, m.__name__ + '.png')))
        fuera = sum(tuple(p[:3]) not in pal for p in a.reshape(-1, 4) if p[3])
        print(m.__name__, 'zonas', sorted(set(L.zona[L.tinta + (L.agua >= 0) > 0].tolist())), 'fuera de paleta', fuera)
    capitulares.capitulares().save(os.path.join(out, 'capitulares.png'))
    capitulares.manecilla().save(os.path.join(out, 'manecilla.png'))
