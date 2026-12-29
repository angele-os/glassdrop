"""Un ordinateur portable, coté en millimètres : une seule description, lue par Blender (cartes de lumière, vérifications) et par pc3d.js (la page).
x à droite, y vers le fond, z vers le haut. Charnière : y = 120, z = 18. Un bloc = un contour à coins arrondis, extrudé suivant un profil
[(retrait, hauteur), ...] du bas vers le haut. Groupe 0 : socle ; groupe 1 : capot (repère à la charnière, y vers le haut du capot, z vers l'extérieur)."""
import json, math
BLANC, NOIR, TOUCHE, CADRE, DALLE, SOMBRE, GOMME = range(7)
LX, LY, HAUT_PLAT, CH = 384, 250, 17.5, (0, 120, 18)
DALLE_W, DALLE_H, DALLE_Y = 344.6, 194.4, 33.6
def arc(r, z, n, r2=None):   # quart de rond : du flanc vers le dessus
    r2 = r2 or r; return [(r * (1 - math.cos(math.pi / 2 * i / n)), z + r2 * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
def arc_bas(r, z, n, r2=None):
    r2 = r2 or r; return [(r * (1 - math.cos(math.pi / 2 * (n - i) / n)), z + r2 * (1 - math.sin(math.pi / 2 * (n - i) / n))) for i in range(n + 1)]
BLOCS = []
def bloc(m, g, w, d, r, profil, x=0., y=0., n=8): BLOCS.append(dict(m=m, g=g, w=w, d=d, r=r, p=[[round(a, 3), round(b, 3)] for a, b in profil], x=round(x, 3), y=round(y, 3), n=n))
# ---- socle : coque sombre qui remonte autour du plateau blanc, comme sur beaucoup de portables
bloc(SOMBRE, 0, 384, 252.6, 17, arc_bas(9, 1.2, 4, 6) + arc(1.4, 14.6, 3), 0, -2, 10)
bloc(BLANC, 0, 380.6, 249.2, 15.6, [(0, 15.4)] + arc(1.3, 16.2, 3), 0, -2, 10)
for s in (-1, 1): bloc(NOIR, 0, 37, 9, 3.2, [(0, 15)] + arc(2.6, 18.6, 3), s * 131, 117.6, 4)
bloc(SOMBRE, 0, 222, 5.5, 2.4, [(0, 15)] + arc(2.2, 18.2, 3), 0, 121, 4)
# ---- capot : coque blanche aux bords très ronds, cadre noir, dalle, caméra, patins
bloc(CADRE, 1, LX - 2.6, LY - 2.6, 17.2, arc_bas(1.0, 0, 3) + [(0, 2.4)], 0, LY / 2, 10)
bloc(BLANC, 1, LX, LY, 18.5, [(.9, 1.7)] + [(0.0, 2.6)] + arc(13, 2.6, 8, 5.2)[1:], 0, LY / 2, 12)
bloc(DALLE, 1, DALLE_W, DALLE_H, .5, [(0, .30), (0, -.12)][::-1], 0, DALLE_Y + DALLE_H / 2, 1)
for x_, y_, w_ in ((-92, LY - 6.2, 13), (92, LY - 6.2, 13), (-92, 9, 11), (92, 9, 11)): bloc(GOMME, 1, w_, 2.6, 1.25, arc_bas(.5, -.8, 2) + [(0, .2)], x_, y_, 3)
bloc(DALLE, 1, 5.2, 5.2, 2.55, arc_bas(.3, -.2, 2) + [(0, .2)], 0, LY - 12, 5)
# ---- clavier AZERTY : [x du centre, y du centre, largeur, hauteur, gravure, petite]
TOUCHES = []; U, G, X0, Y0 = 18.6, 3.0, -167.0, 84.0
def touche(x, y, w, h, t='', petite=0): TOUCHES.append([round(X0 + x + w / 2, 2), round(Y0 - y - h / 2, 2), round(w - G, 2), round(h - G, 2), t, petite])
hF = 12.0; r = [hF + i * U for i in range(6)]; bord = 15 * U
for i, t in enumerate(['esc'] + [f'f{k}' for k in range(1, 13)] + ['suppr']): touche(i * bord / 14, 0, bord / 14, hF, t, 1)
for i, t in enumerate(['²', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', ')', '=']): touche(i * U, r[0], U, U, t)
touche(13 * U, r[0], 2 * U, U, '←'); touche(0, r[1], 1.5 * U, U, 'tab', 1)
for i, t in enumerate('AZERTYUIOP^$'): touche((1.5 + i) * U, r[1], U, U, t)
touche(13.5 * U, r[1], 1.5 * U, U, '↵'); touche(13.75 * U, r[2] - G, 1.25 * U, U + G); touche(0, r[2], 1.75 * U, U, 'maj', 1)
for i, t in enumerate('QSDFGHJKLMù*'): touche((1.75 + i) * U, r[2], U, U, t)
touche(0, r[3], 1.25 * U, U, '↑'); touche(1.25 * U, r[3], U, U, '<')
for i, t in enumerate('WXCVBN,;:!'): touche((2.25 + i) * U, r[3], U, U, t)
touche(12.25 * U, r[3], 2.75 * U, U, '↑'); x = 0
for w, t in ((1.25, 'ctrl'), (1, 'fn'), (1, ''), (1.25, 'alt')): touche(x * U, r[4], w * U, U, t, 1); x += w
touche(x * U, r[4], 5.5 * U, U); x += 5.5
for w, t in ((1.0, 'alt gr'), (1.0, 'ctrl')): touche(x * U, r[4], w * U, U, t, 1); x += w
touche(x * U, r[4], U, U, '‹'); touche((x + 1) * U, r[4], U, U / 2); touche((x + 1) * U, r[4] + U / 2, U, U / 2); touche((x + 2) * U, r[4], U, U, '›')
px = bord + 6; u = (334 - px) / 4
for i in range(4): touche(px + i * u, 0, u, hF)
for i, t in enumerate(['', '/', '*', '-']): touche(px + i * u, r[0], u, U, t)
for j, l in enumerate(('789', '456', '123')):
    for i, t in enumerate(l): touche(px + i * u, r[1 + j], u, U, t)
touche(px + 3 * u, r[1], u, 2 * U, '+'); touche(px + 3 * u, r[3], u, 2 * U, '↵'); touche(px, r[4], 2 * u, U, '0'); touche(px + 2 * u, r[4], u, U, '.')
PROFIL_TOUCHE = [(.1, -.4), (0, 1.0)] + arc(.62, 1.05, 2)[1:]
# ---- dessins à plat sur le plateau : [x, y, largeur, hauteur, rayon] (contours fins) ; les deux boutons du pavé tactile, le bouton marche
TRAITS = [[-52.8, -92.5, 53, 17.5, 3.4, 'g'], [.6, -92.5, 53, 17.5, 3.4, 'd'], [-158, 98.5, 21, 6.6, 2.0, '']]
if __name__ == '__main__': print(len(BLOCS), 'blocs', len(TOUCHES), 'touches', len(json.dumps([BLOCS, TOUCHES], separators=(',', ':'), ensure_ascii=False)), 'octets')
