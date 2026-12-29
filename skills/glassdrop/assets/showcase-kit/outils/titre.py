"""Trace le grand titre en vectoriel, et trouve la lettre qui portera la goutte (il lui faut un creux : o, a, e, d, b, g, D, O, R...).
Un titre sans creux bien rond (« Milly », « Rive ») reçoit un point final, et c'est lui la goutte.
usage : python3 outils/titre.py "Studio Boréal" [lettre] [graisse 400-700]      dépendances : fonttools, brotli, numpy ; uharfbuzz (crénage) et skia-pathops (creux des lettres A, e, P) en plus
Écrit titre.json. « . » comme lettre force le point final. Sans lettre donnée, prend le plus beau creux : un « o » du dernier mot si possible."""
import json, os, re, sys
import tempfile
_prive = tempfile.TemporaryDirectory(); TMP = _prive.name   # dossier privé, effacé à la fin
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NOM = sys.argv[1]; VEUT = sys.argv[2] if len(sys.argv) > 2 else None; P = float(sys.argv[3]) if len(sys.argv) > 3 else 660; SERRE = -36
f = TTFont(f'{K}/fonts/inter.woff2'); axes = {a.axisTag: a for a in f['fvar'].axes}; reglage = {'wght': P}
if 'opsz' in axes: reglage['opsz'] = axes['opsz'].maxValue
g = instancer.instantiateVariableFont(f, reglage); g.flavor = None; g.save(f'{TMP}/titre.ttf'); k = 1000 / g['head'].unitsPerEm; gs = g.getGlyphSet(); ordre = g.getGlyphOrder(); cmap = g.getBestCmap()
manque = [c for c in NOM if c != ' ' and ord(c) not in cmap]
if manque: sys.exit(f'Caractères absents de fonts/inter.woff2 : {manque}. Refaire la police avec ces caractères (pyftsubset).')
try:
    import uharfbuzz as hb
    police = hb.Font(hb.Face(open(f'{TMP}/titre.ttf', 'rb').read()))
    def placer(m):
        b = hb.Buffer(); b.add_str(m); b.guess_segment_properties(); hb.shape(police, b, {'kern': True, 'calt': False, 'liga': False}); return [(ordre[i.codepoint], p.x_offset * k, p.x_advance * k) for i, p in zip(b.glyph_infos, b.glyph_positions)]
except ImportError:
    print('uharfbuzz absent : pas de crénage'); placer = lambda m: [(cmap[ord(c)], 0, g['hmtx'][cmap[ord(c)]][0] * k) for c in m]
try:
    import pathops   # dans Inter, un « e » ou un « A » est fait de morceaux qui se chevauchent : on les fusionne pour trouver le vrai creux
except ImportError: pathops = None; print('skia-pathops absent : les creux de A, e, é, P ne seront pas vus')
def dessiner(gl, x):
    pen = SVGPathPen(gs, ntos=ntos); t = (k, 0, 0, -k, x, 0)
    if pathops: p = pathops.Path(); gs[gl].draw(TransformPen(p.getPen(glyphSet=gs), t)); p.simplify(fix_winding=True); p.draw(pen)
    else: gs[gl].draw(TransformPen(pen, t))
    return pen.getCommands()
ntos = lambda v: format(round(v, 1), 'g')
def points(d, n=16):   # tracé M/L/H/V/Q/C/Z -> liste de contours échantillonnés
    r, cur, lettre, nb = [], None, None, []
    for t in re.findall(r'[MLHVQCZ]|-?[\d.]+(?:e-?\d+)?', d):
        if t in 'MLHVQCZ':
            lettre = t; nb = []
            continue
        nb.append(float(t)); besoin = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'Q': 4, 'C': 6}[lettre]
        if len(nb) < besoin: continue
        if lettre == 'M': r.append([tuple(nb)]); cur = tuple(nb); lettre = 'L'
        else:
            if lettre in 'LHV':   # les droites aussi sont échantillonnées : la distance au bord se mesure partout
                but = {'H': (nb[0], cur[1]), 'V': (cur[0], nb[0])}.get(lettre) or tuple(nb); fin = [(cur[0] + (but[0] - cur[0]) * s, cur[1] + (but[1] - cur[1]) * s) for s in np.linspace(0, 1, n + 1)[1:]]
            else:
                c = np.array([cur] + [nb[i:i + 2] for i in range(0, besoin, 2)]); fin = []
                for s in np.linspace(0, 1, n + 1)[1:]:
                    q = c.copy()
                    while len(q) > 1: q = q[:-1] * (1 - s) + q[1:] * s
                    fin.append(tuple(q[0]))
            r[-1] += fin; cur = fin[-1]
        nb = []
    return [np.vstack([np.array(c), np.array(c[-1]) + (np.array(c[0]) - np.array(c[-1])) * np.linspace(0, 1, n + 1)[1:-1, None]]) for c in r]
def dedans(x, y, c):   # test pair-impair, vectorisé
    a, b = c, np.roll(c, -1, 0); r = np.zeros(x.shape, bool)
    for (x1, y1), (x2, y2) in zip(a, b):
        if y1 != y2: r ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return r
def creux(d):
    """plus grand creux de la lettre, et la plus grande ellipse (aux proportions du creux) qui y tient : c'est elle qu'on traverse"""
    subs = ['M' + s for s in d.split('M') if s]
    if len(subs) < 2: return None
    cs = [points(s)[0] for s in subs]; bt = [(c.min(0), c.max(0)) for c in cs]; plein = max(range(len(cs)), key=lambda i: np.prod(bt[i][1] - bt[i][0]))
    sens = lambda c: np.sign(np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]))   # un vrai creux tourne dans l'autre sens
    trous = [i for i in range(len(cs)) if i != plein and sens(cs[i]) != sens(cs[plein]) and all(bt[i][0] > bt[plein][0]) and all(bt[i][1] < bt[plein][1])]
    if not trous: return None
    i = max(trous, key=lambda i: np.prod(bt[i][1] - bt[i][0])); c = cs[i]; (x0, y0), (x1, y1) = bt[i]; asp = (y1 - y0) / (x1 - x0)
    X, Y = np.meshgrid(np.linspace(x0, x1, 41), np.linspace(y0, y1, 41)); ok = dedans(X, Y, c); D = np.sqrt(((X[..., None] - c[:, 0]) ** 2 + ((Y[..., None] - c[:, 1]) / asp) ** 2).min(-1)) * ok
    j = np.unravel_index(D.argmax(), D.shape); rx = float(D[j]); cx, cy = float(X[j]), float(Y[j])
    if rx > .44 * (x1 - x0): cx, cy, rx = float(x0 + x1) / 2, float(y0 + y1) / 2, float(x1 - x0) / 2   # creux rond : l'ellipse le remplit
    q = float(np.hypot((c[:, 0] - (x0 + x1) / 2) / ((x1 - x0) / 2), (c[:, 1] - (y0 + y1) / 2) / ((y1 - y0) / 2)).max())   # k : de combien agrandir l'image du verre pour qu'elle remplisse aussi les coins
    return dict(d=subs[i], cx=cx, cy=cy, rx=rx, ry=rx * asp, x=float(x0), y=float(y0), l=float(x1 - x0), h=float(y1 - y0), k=1 if q < 1.09 else round(q * 1.03, 3))
mots, trouves = [], []
for m, mot in enumerate(NOM.split()):
    x = 0; ls = []
    for i, (gl, dx, av) in enumerate(placer(mot)):
        d = dessiner(gl, x + dx); pts = np.vstack(points(d)); ls.append(dict(c=mot[i] if i < len(mot) else '', d=d, x0=float(pts[:, 0].min()), x1=float(pts[:, 0].max()), y0=float(pts[:, 1].min()), y1=float(pts[:, 1].max())))
        c = creux(d)
        if c: trouves.append((m, i, ls[-1]['c'], c))
        x += av + SERRE
    mots.append(ls)
if VEUT: trouves = [t for t in trouves if t[2] == VEUT]
if not VEUT: trouves = [t for t in trouves if t[3]['k'] == 1]   # sans choix imposé, seulement un creux bien rond : dans un « e » ou un « A », une goutte n'a pas l'air d'une goutte
if not trouves:   # rien de rond (ou « . » demandé) : la goutte devient le point final du titre
    if VEUT not in (None, '.'): sys.exit(f'Pas de creux dans « {VEUT} ». Sans lettre précisée, le choix est automatique.')
    x = max(l['x1'] for l in mots[-1]) + 34; R, q = 104, 92; X, Y = x + R, -R + 12
    rond = lambda r: f'M{ntos(X - r)} {ntos(Y)}' + ''.join(f'C{ntos(X + a * r)} {ntos(Y + b * r)} {ntos(X + c * r)} {ntos(Y + d * r)} {ntos(X + e * r)} {ntos(Y + f * r)}' for a, b, c, d, e, f in ((-1, -.552, -.552, -1, 0, -1), (.552, -1, 1, -.552, 1, 0), (1, .552, .552, 1, 0, 1), (-.552, 1, -1, .552, -1, 0))) + 'Z'
    mots[-1].append(dict(c='.', d=rond(R) + rond(q), x0=x, x1=x + 2 * R, y0=Y - R, y1=Y + R)); trouves = [(len(mots) - 1, len(mots[-1]) - 1, '.', dict(d=rond(q), cx=X, cy=Y, rx=q, ry=q, x=X - q, y=Y - q, l=2 * q, h=2 * q, k=1))]
rang = 'oO0cQDöôóodbpqgeaéèêPRBA'; m, i, c, cr = max(trouves, key=lambda t: (-(rang.index(t[2]) if t[2] in rang else 99), t[0], -t[1]))
sys.path.insert(0, K); from outils import surete as sur
sur.ecrire(K, 'titre.json', json.dumps(dict(nom=NOM, mots=mots, espace=g['hmtx']['space'][0] * k + SERRE, creux=dict(cr, mot=m, i=i)), indent=0), remplacer=True)
print(f'« {NOM} » : goutte dans le « {c} » ({i + 1}e lettre du mot {m + 1}), creux {cr["l"]:.0f} x {cr["h"]:.0f}, ellipse {2 * cr["rx"]:.0f} x {2 * cr["ry"]:.0f}. Autres creux : {sorted({t[2] for t in trouves} - {c})}')
