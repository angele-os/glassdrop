"""Cartes de lumière définitives : une par lampe, capot retiré (son ombre est calculée en direct par la page). Assemblées en une seule image grise.
usage (dans ce dossier, après dessus.py) : python3 lumiere.py px_par_mm échantillons dossier. Le kit : 2.5 px/mm. Essai rapide : 1 px/mm et 8 échantillons.
BPY : chemin du Python où « import bpy » fonctionne, s'il est différent."""
import json, os, subprocess, sys
import tempfile
_prive = tempfile.TemporaryDirectory(); TMP = _prive.name   # dossier privé, effacé à la fin
E, N, D = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.makedirs(D, exist_ok=True); L = json.load(open('lampes.json')); px = [round(400 * E), round(270 * E)]
def lancer(nom, lampes, monde, capot, ecran, expo=2):
    json.dump(dict(mode='carte', lampes=lampes, monde=monde, px=px, n=N, expo=expo, sol=.02, vues=[dict(ortho=400, cam=[0, 0, 900], dir=[0, 0, -1], haut=[0, 1, 0], cacher='capot', capot=capot, ecran=ecran, force=1.0, sortie=f'{D}/{nom}.png')]), open(f'{TMP}/c_{nom}.json', 'w'))
    subprocess.run([os.environ.get('BPY', sys.executable), 'scene.py', f'{TMP}/c_{nom}.json'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); print(nom, flush=True)
quoi = sys.argv[4].split(',') if len(sys.argv) > 4 else ['l0', 'l1', 'l2', 'l3', 'amb', 'ecr']
for q in quoi:
    if q[0] == 'l': lancer(q, [dict(L[int(q[1])], L=1.0)], 0, 'sans', None)
    if q == 'amb': lancer(q, [], 1.0, 'sans', None, 0)
    if q == 'ecr': lancer(q, [], 0, 110, [1, 1, 1])
