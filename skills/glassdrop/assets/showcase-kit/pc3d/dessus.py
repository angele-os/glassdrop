"""Vue de dessus du plateau, dessinée à plat : gravures des touches (canal rouge), traits du plateau (canal vert). 400 x 270 mm centrés sur (0, 0).
usage (dans ce dossier) : python3 dessus.py [points par mm]   -> dessus.png"""
import sys
import tempfile
_prive = tempfile.TemporaryDirectory(); TMP = _prive.name   # dossier privé, effacé à la fin
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from modele import TOUCHES, TRAITS
E = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0; W, H = round(400 * E), round(270 * E); F = f'{TMP}/inter.ttf'; t_ = TTFont('../fonts/inter.woff2'); t_.flavor = None; t_.save(F)
g, t, k = (Image.new('L', (W, H)) for _ in range(3)); dg, dt, dk = map(ImageDraw.Draw, (g, t, k)); P = lambda x, y: ((x + 200) * E, (135 - y) * E)
def police(c, gras=500):
    f = ImageFont.truetype(F, round(c * E)); f.set_variation_by_axes([gras if a['name'] in (b'Weight', 'Weight') else a['default'] for a in f.get_variation_axes()]); return f
gr, pt = police(5.6), police(3.1)
for x, y, w, h, s, petite in TOUCHES:
    dk.rounded_rectangle([*P(x - w / 2, y + h / 2), *P(x + w / 2, y - h / 2)], 1.7 * E, fill=255)
    if s: a = P(x - w / 2 + 2.2, y + h / 2 - (1.5 if petite else 1.9)); dg.text(a, s, font=pt if petite else gr, fill=255, anchor='lt')
for x, y, w, h, r, c in TRAITS:
    a, b = P(x - w / 2, y + h / 2), P(x + w / 2, y - h / 2); dt.rounded_rectangle([*a, *b], r * E, outline=255, width=max(1, round(.38 * E)), corners=(False, c != 'g', c != 'g' if c == 'd' else c == '', c != 'd') if c else None)
Image.merge('RGB', (g, t, k)).save('dessus.png'); print(W, H)
