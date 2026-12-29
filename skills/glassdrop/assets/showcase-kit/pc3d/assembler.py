"""Remplit pc3d_source.js avec le modèle, et range les cartes de lumière en une image.
usage : python3 assembler.py - ../js/pc3d.js                                              (la forme a changé, pas la lumière)
        python3 assembler.py dossier_cartes ../js/pc3d.js ../captures/pc-lumiere.webp   (après lumiere.py)"""
import json, sys
import modele as M
D, S = sys.argv[1:3]; js = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False)
s = open('pc3d_source.js', encoding='utf-8').read()
for k, v in (('MODELE', M.BLOCS), ('TOUCHES', [t if t[4] else t[:4] for t in M.TOUCHES]), ('TRAITS', M.TRAITS), ('PROFIL', [[round(a, 3), round(b + M.HAUT_PLAT, 3)] for a, b in M.PROFIL_TOUCHE]), ('LAMPES', json.load(open('lampes.json')))): assert f'/*{k}*/null' in s; s = s.replace(f'/*{k}*/null', js(v))
open(S, 'w', encoding='utf-8', newline='\n').write(s)
if D == '-': sys.exit()
import cv2, numpy as np
C = sys.argv[3]
# valeur enregistrée = racine de E (éclairement pour une luminance de 1), ramenée à 1 : les ombres gardent leurs nuances
r = [cv2.imread(f'{D}/{n}.png', cv2.IMREAD_UNCHANGED).astype(np.float32)[..., 1] / 65535 / 4 * np.pi / .8 for n in ('l0', 'l1', 'l2', 'l3', 'ecr')]; r.append(r[0] * 0)
im = np.vstack([np.hstack(r[:3]), np.hstack(r[3:])]); print('max', im.max()); v = np.sqrt(np.clip(im, 0, 1)); cv2.imwrite(C, np.clip(v * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92] if C.endswith('webp') else [])
