"""Barro y Bruma - arma todo lo del bestiario del cuaderno (claude/habilidades.md).
Uso (desde BrumaPx): python tools/menu/bestiario/laminas.py [carpeta]       (hace falta numpy, scipy y Pillow)
Sale en Assets/Resources/Hud/Bestiario, 205 x 212 cada una:
  <rama>.png         la lamina pintada
  <rama>_boceto.png  el dibujo a pluma sobre el pergamino, lo que se ve de una nota sin aprender
  <rama>_zonas.png   R = a que nota pertenece cada pixel (0 el fondo y el marco, siempre pintados)
y capitulares.png y manecilla.png."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pluma import *
import jabali, zorro, ciervo, mandragora, capitulares

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('Assets', 'Resources', 'Hud', 'Bestiario')
    os.makedirs(out, exist_ok=True)
    pal = {rgb(n) for n in NOM}
    for m in (jabali, zorro, ciervo, mandragora):
        p, b, z = m.dibujar().imagenes()
        q = np.zeros((H, W, 4), np.uint8); q[..., 0] = z; q[..., 3] = 255
        for a, n in ((p, ''), (b, '_boceto'), (q, '_zonas')):
            Image.fromarray(a).save(os.path.join(out, m.__name__ + n + '.png'))
        fuera = sum(tuple(int(v) for v in c[:3]) not in pal for a in (p, b) for c in a.reshape(-1, 4) if c[3])
        print(m.__name__, 'zonas', sorted(set(z.ravel().tolist())), 'pixeles fuera de la paleta', fuera)
    capitulares.capitulares().save(os.path.join(out, 'capitulares.png'))
    capitulares.manecilla().save(os.path.join(out, 'manecilla.png'))
