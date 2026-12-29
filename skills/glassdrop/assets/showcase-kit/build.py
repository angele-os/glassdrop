#!/usr/bin/env python3
"""Construit le site prêt à publier.   usage : python3 build.py [dossier de sortie, par défaut ./public] [--reduit] [--executer-contenu]
contenu.py (le sujet) + page.html, css/, js/ (le design) -> public/ : textes remplis, titre dessiné, cartes et fiches fabriquées, dictionnaire des
langues, empreintes (cache et intégrité SRI). racine/ : fichiers copiés tels quels à la racine (_headers, CNAME, .htaccess...).
Le site est construit dans un dossier neuf, à côté, puis controle.py passe. Il prend la place de public/ seulement si tout est bon : une fuite ou un code
à risque = code de sortie 1, un contrôle qui n'a pas pu être fait = code 3 (voir --reduit dans controle.py) ; le résultat est alors dans public-refuse/, à ne pas publier.
Rien n'est effacé qui n'ait été mis là par ce kit. contenu.py est lu, pas exécuté ; --executer-contenu l'exécute, avec tous tes droits : seulement un fichier écrit par toi.
Dépendances : Python 3.9+ et Pillow."""
import atexit, base64, datetime, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
from outils import surete as sur
def halte(m): sys.exit(f'✗ {m}')
def ou_halte(f, *a, **k):
    try: return f(*a, **k)
    except sur.Refus as e: halte(e)
C = ou_halte(sur.charger, 'contenu', '--executer-contenu' in sys.argv); UI = ou_halte(sur.charger, 'interface').UI; ou_halte(sur.schema, C)
from outils.teinte import goutte, nuancer, nuancer_css
SORTIE = ou_halte(sur.destination, next((a for a in sys.argv[1:] if not a.startswith('--')), f'{K}/public'))
def lu(f): return ou_halte(sur.texte, K, f)
SITE = {'langues': ['fr'], 'schema': 'Organization', 'courriel': None, 'nombre': None, 'echeance': None, 'scene_pc': False, 'verre': None, 'effets': ['goutte', 'lumiere', 'bords'], **C.SITE}
LANGUES, DOMAINE, PC, VERRE = SITE['langues'], SITE['domaine'].rstrip('/') + '/', SITE['scene_pc'], SITE['verre']; n_ = lambda h: nuancer(h, VERRE)
EFFETS = SITE['effets'] or []
if not isinstance(EFFETS, (list, tuple)) or not set(EFFETS) <= {'goutte', 'lumiere', 'bords'}: halte("SITE['effets'] : une liste parmi 'goutte', 'lumiere', 'bords' (vide : aucun)")
CARTES, COLONNES, ETAPES, LIENS, MENTIONS = (getattr(C, n, None) or [] for n in ('CARTES', 'COLONNES', 'ETAPES', 'LIENS', 'MENTIONS'))
NB = '\u00a0'
if not 1 <= len(LANGUES) <= 3: halte("SITE['langues'] : une à trois langues")
for l in LANGUES:
    if l not in UI: halte(f"interface.py n'a pas de bloc « {l} » : copier un bloc existant et le traduire")
if not CARTES: halte('contenu.py : il faut au moins une carte')

# ---------- Textes ----------
def typo_fr(s):   # espaces insécables à la française
    s = s.replace('« ', '«' + NB).replace(' »', NB + '»')
    s = re.sub(r' ([:;?!])(?=\s|$|<)', NB + r'\1', s)
    s = re.sub(r'(\dᵉ) ', r'\1' + NB, s)
    return re.sub(r'\b(\d{1,4}|\{n\}) (janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|jours?|semaines?|ans?|mois|€|%|kg|g|cm|km|min|h)(?!\w)', r'\1' + NB + r'\2', s)
def langues(v, ou=''):
    v = (v,) * len(LANGUES) if isinstance(v, str) else tuple(v)
    if len(v) != len(LANGUES): halte(f'{ou} : {len(v)} texte(s) pour {len(LANGUES)} langue(s) : {v}')
    return tuple(typo_fr(x) if l == 'fr' else x for x, l in zip(v, LANGUES))
T = {k: tuple(typo_fr(UI[l][k]) if l == 'fr' else UI[l][k] for l in LANGUES) for k in UI[LANGUES[0]]}
T.update({k: langues(v, k) for k, v in C.T.items() if v is not None})
def ajouter(cle, v): T[cle] = langues(v, cle); return cle
utilisees = set()
def t0(k):
    if k not in T: halte(f'texte manquant dans contenu.py : {k}')
    utilisees.add(k); return T[k][0]
def texte(s): return html.escape(s, quote=False).replace(NB, '&nbsp;')
def attr(s): return html.escape(s, quote=True).replace(NB, '&nbsp;')

CSP = ("default-src 'none'; script-src 'self'; script-src-attr 'none'; style-src 'self'; style-src-attr 'none'; img-src 'self'; font-src 'self'; "
       "connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; require-trusted-types-for 'script'; trusted-types 'none'; upgrade-insecure-requests")
CSP_404 = "default-src 'none'; style-src 'self'; style-src-attr 'none'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; upgrade-insecure-requests"

# ---------- Icônes 24 x 24, au trait ----------
TRACES = {
    'bas': '<path d="M12 5v13M6.5 12.5 12 18l5.5-5.5"/>', 'droite': '<path d="M5 12h13M12.5 6.5 18 12l-5.5 5.5"/>', 'sortie': '<path d="M7.5 16.5 16.5 7.5M9 7.5h7.5V15"/>',
    'code': '<path d="m8.5 7.5-4.5 4.5 4.5 4.5M15.5 7.5 20 12l-4.5 4.5"/>', 'copie': '<rect x="9" y="9" width="11" height="11" rx="2.5"/><path d="M15 5.5A1.5 1.5 0 0 0 13.5 4H6a2 2 0 0 0-2 2v7.5A1.5 1.5 0 0 0 5.5 15"/>',
    'plus': '<path d="M12 6v12M6 12h12"/>', 'croix': '<path d="m7 7 10 10M17 7 7 17"/>', 'gauche': '<path d="m14 6.5-5.5 5.5 5.5 5.5"/>', 'suivant': '<path d="M10 6.5 15.5 12 10 17.5"/>', 'coche': '<path d="m6 12.5 4 4 8-9"/>'}
def svg(nom, classe='ic'):
    return f'<svg class="{classe}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{TRACES[nom]}</svg>'

# ---------- Boutons ----------
fichiers = set(); STYLES = ('plein', 'gris', 'blanc', 'clair')
def bouton(genre, icone, cible, mots, cle, fait=None):
    """Pilule. Si une action se termine (fichier, copie), elle se referme en cercle, dessine un anneau puis une coche, et se rouvre."""
    ajouter(cle, mots); aria = ''
    if genre not in STYLES or icone not in TRACES: halte(f'bouton « {T[cle][0]} » : genre parmi {STYLES}, icône parmi {tuple(TRACES)}')
    if cible == 'copier':
        if not SITE['courriel']: halte("bouton « copier » sans SITE['courriel']")
        debut, fin = 'button type="button" id="copier"', 'button'
    elif re.match(r'#|/(?![/\\])', cible): debut, fin = f'a href="{attr(cible)}"', 'a'
    elif re.fullmatch(r'(?:[a-z0-9-]+/)*[a-z0-9-]+\.html(?:#[a-z0-9-]+)?', cible): debut, fin = f'a href="{attr(cible)}"', 'a'   # une autre page du même site
    elif cible.startswith('https://'):
        ajouter(cle + 'Aria', tuple(UI[l]['nouvelOnglet'].replace('{texte}', m) for l, m in zip(LANGUES, T[cle]))); aria = f' data-i18n-aria="{cle}Aria"'
        debut, fin = f'a href="{attr(cible)}" target="_blank" rel="noopener noreferrer"', 'a'
    elif re.fullmatch(r'\w[\w.-]*', cible) and os.path.isfile(f'{K}/fichiers/{cible}'): ou_halte(sur.lire, K, f'fichiers/{cible}'); fichiers.add(cible); debut, fin = f'a href="{attr(cible)}" download', 'a'
    else: halte(f'bouton « {T[cle][0]} » : cible refusée « {cible} » : https://, #section, /page, page.html, ou le nom simple d’un fichier du dossier fichiers/')
    if fait: ajouter(cle + 'Fait', fait)
    suite = ('<svg class="btn-anneau" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><circle cx="24" cy="24" r="14" pathLength="100"/></svg>'
             f'<span class="btn-fait" aria-hidden="true">{svg("coche")}<span data-i18n="{cle}Fait"></span></span>') if fait else ''
    return (f'<{debut}{aria} class="btn btn-{genre}" data-icone="{icone}"' + (f' data-fait="{cle}Fait"' if fait else '') + '><span class="btn-fond"></span>'
            f'<span class="btn-mot"><span data-i18n="{cle}"></span><span class="btn-ic">{svg(icone)}</span></span>{suite}</{fin}>')
def boutons(place):
    liste = getattr(C, 'BOUTONS', {}).get(place) or ([('plein', 'droite', '/', T['perduRetour'])] if place == 'perdu' else [])
    return ''.join(bouton(b[0], b[1], b[2], b[3], f'bt{place.capitalize()}{i}', b[4] if len(b) > 4 else None) for i, b in enumerate(liste))

# ---------- Le titre, en tracé vectoriel (titre.json vient de outils/titre.py), et la goutte de verre dans le creux d'une lettre ----------
regles = []   # proportions propres à ce sujet, ajoutées à la fin de la feuille de style
def nom():
    if not os.path.isfile(f'{K}/titre.json') or (n := json.loads(lu('titre.json')))['nom'] != SITE['nom']:
        if subprocess.run([sys.executable, f'{K}/outils/titre.py', SITE['nom']], timeout=300).returncode: halte("le titre n'a pas pu être tracé")
        n = json.loads(lu('titre.json'))
    if any(not re.fullmatch(r'[MLHVQCZ0-9 .,e-]*', d) for d in [n['creux']['d'], *(l['d'] for m in n['mots'] for l in m)]): halte('titre.json est abîmé : python3 outils/titre.py "Nom"')
    mots, c = n['mots'], n['creux']; r = lambda v: format(round(v, 1), 'g')
    lettres = [(m, i, l) for m, mot in enumerate(mots) for i, l in enumerate(mot)]; gauche = [mot[0]['x0'] for mot in mots]; large = [max(l['x1'] for l in mot) - g for mot, g in zip(mots, gauche)]
    haut = min(l['y0'] for _, _, l in lettres) - 14; fond = max(l['y1'] for l in mots[-1]) + 12
    defs = ''.join(f'<path id="l-{m}-{i}" d="{l["d"]}"/>' for m, i, l in lettres) + f'<path id="l-creux" data-lettre="l-{c["mot"]}-{c["i"]}" data-centre="{r(c["cx"])} {r(c["cy"])}" d="{c["d"]}"/>'
    # la goutte : rendu de verre (img/goutte.webp) découpé à la forme du creux ; le dégradé dessous sert le temps du chargement
    bx, by, bl, bh = c['x'] + c['l'] / 2, c['y'] + c['h'] / 2, c['l'] * c['k'], c['h'] * c['k']
    defs += (f'<radialGradient id="g-fond" cx=".56" cy=".8" r=".95"><stop offset="0" stop-color="{n_("#DADBDD")}"/><stop offset=".45" stop-color="{n_("#7C7D80")}"/><stop offset="1" stop-color="{n_("#1B1B1D")}"/></radialGradient>'
             '<radialGradient id="g-eclat"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".4"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>'
             '<clipPath id="c-creux"><use href="#l-creux"/></clipPath>'
             f'<g id="l-verre" clip-path="url(#c-creux)"><use href="#l-creux" fill="url(#g-fond)"/><image href="assets/img/goutte.webp" x="{r(bx - bl / 2)}" y="{r(by - bh / 2)}" width="{r(bl)}" height="{r(bh)}" preserveAspectRatio="none"/></g>')
    def dessin(classe, pos, w, h):
        u = ''.join(f'<use href="#l-{m}-{i}" class="lettre" transform="translate({r(pos[m][0])} {r(pos[m][1])})"/>' for m, i, l in lettres)
        dx, dy = pos[c['mot']]; cx, cy = c['cx'] + dx, c['cy'] + dy; t = f'transform="translate({r(dx)} {r(dy)})"'
        g = (f'<g class="goutte"><use href="#l-creux" {t} fill="{n_("#1B1B1D")}" stroke="{n_("#1B1B1D")}" stroke-width="2.5"/><use href="#l-verre" {t}/>'
             f'<ellipse class="eclat" cx="{r(cx)}" cy="{r(cy + c["ry"] * .215)}" rx="{r(c["rx"] * .62)}" ry="{r(c["ry"] * .5)}" fill="url(#g-eclat)"/></g>')
        regles.append(f'.{classe} {{ width: min(100%, {52 * w / h:.1f}svh); }}')   # un nom court reste sous la moitié de la hauteur de l'écran
        return (f'<svg class="nom {classe}" viewBox="0 {r(haut)} {r(w)} {r(h)}" data-cx="{r(cx)}" data-cy="{r(cy - haut)}" data-rx="{r(c["rx"])}" data-ry="{r(c["ry"])}" aria-hidden="true" focusable="false">{u}{g}</svg>')
    x, ligne = 0, []
    for g, l in zip(gauche, large): ligne.append((x - g, 0)); x += l + n['espace'] + 20
    fin = x - n['espace'] - 20; bas = max(l['y1'] for _, _, l in lettres) + 12
    # sur deux lignes ou plus : assez d'écart pour qu'aucun jambage ne touche la ligne suivante
    larg = max(large); cotes = [(larg - l) / 2 - g for l, g in zip(large, gauche)]; pas = 860
    for m in range(len(mots) - 1):
        for a in mots[m]:
            for b in mots[m + 1]:
                if a['x0'] + cotes[m] < b['x1'] + cotes[m + 1] + 12 and b['x0'] + cotes[m + 1] < a['x1'] + cotes[m] + 12: pas = max(pas, a['y1'] - b['y0'] + 34)
    dl = dessin('nom-ligne', ligne, fin, bas - haut); dp = dessin('nom-pile', [(d, m * pas) for m, d in enumerate(cotes)], larg, (len(mots) - 1) * pas + fond - haut)
    return f'<svg class="nom-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>{defs}</defs></svg>{dl}{dp}'

# ---------- Cartes : une affiche dans le carrousel, une fiche qui se déploie ----------
TONS = set(re.findall(r'\.ton-(\w+)', lu('css/style.css'))); GENRES = {'fenetre': 1, 'objet': 1, 'duo': 2, 'lance': 2, 'photo': 1, 'papier': 0}; captures = set()
def taille(f):
    return ou_halte(lambda: sur.image(sur.lire(K, f'captures/{f}', {'.webp', '.png'}), f)).size
def papier(p, c):
    """Document confidentiel : ce qui ne se montre pas est noirci."""
    titre, lignes = p['papier']; h = f'<p class="papier-titre" data-i18n="{ajouter(c + "P", titre)}"></p>'
    for i, l in enumerate(lignes):
        if l == '-': h += '<hr>'; continue
        h += '<p>' + (f'<span data-i18n="{ajouter(f"{c}P{i}", l[0])}"></span>' if l[0] else '') + ''.join(f'<i class="noir n{b}"></i>' for b in l[1:]) + '</p>'
    return f'<div class="papier" aria-hidden="true">{h}</div>'
def visuel(p, c):
    if p['genre'] == 'papier': return papier(p, c)
    h = ''
    for i, (f, alt) in enumerate(p['images']):
        w, ht = taille(f); captures.add(f); h += f'<img class="vue vue-{i + 1}" src="assets/captures/{f}" width="{w}" height="{ht}" loading="lazy" decoding="async" draggable="false" data-i18n-alt="{ajouter(f"{c}I{i}", alt)}">'
        if p['genre'] == 'objet': regles.append(f'.c-{p["id"]} {{ --r: {w / ht:.3f};' + (f' --sur: {p["sur"]};' if 'sur' in p else '') + ' }')
    if 'cadre' in p: regles.append(f'.c-{p["id"]} {{ --cadre: {p["cadre"]}; }}')
    return h
def details(p, c):
    def groupe(g, n):
        titre, items = g; h = f'<h3 class="fiche-groupe" data-i18n="{ajouter(f"{c}G{n}", titre)}"></h3>' if titre else ''
        return h + '<dl class="faits">' + ''.join(f'<div><dt data-i18n="{ajouter(f"{c}D{n}t{i}", t)}"></dt><dd data-i18n="{ajouter(f"{c}D{n}x{i}", x)}"></dd></div>' for i, (t, x) in enumerate(items)) + '</dl>'
    d = p.get('details') or []; k = d.index('+') if '+' in d else len(d); h = ''.join(groupe(g, n) for n, g in enumerate(d[:k]))
    if k < len(d): h += f'<details class="suite"><summary>{svg("plus")}<span data-i18n="fichePlus"></span></summary>' + ''.join(groupe(g, n + 20) for n, g in enumerate(d[k + 1:])) + '</details>'
    if p.get('note'): h += f'<p class="fiche-note" data-i18n="{ajouter(c + "Note", p["note"])}"></p>'
    return h
def cartes():
    h = []
    for n, p in enumerate(CARTES):
        c, qui = f'k{n}', f'carte « {p["id"]} »'
        if not re.fullmatch(r'[a-z][a-z0-9-]*', p['id']) or p['id'] in RESERVES: halte(f"{qui} : l'identifiant s'écrit en minuscules sans accent, et n'est pas un nom de section")
        if p['ton'] not in TONS: halte(f'{qui} : ton inconnu, choisir parmi {", ".join(sorted(TONS))}')
        if len(p.get('images') or []) != GENRES.get(p['genre'], -1): halte(f'{qui} : genre « {p["genre"]} », il faut {GENRES.get(p["genre"], "un genre connu,")} image(s)')
        if p['genre'] == 'photo' and p['ton'] not in ('nuit', 'graphite'): halte(f'{qui} : une photo plein cadre porte un titre blanc, il lui faut un ton sombre (nuit ou graphite)')
        for k, champ in zip('NTAC', ('nature', 'titre', 'accroche', 'texte')): ajouter(c + k, p[champ])
        ajouter(c + 'O', tuple(T['carOuvrir'][i].replace('{titre}', T[c + 'T'][i]) for i in range(len(LANGUES))))
        actions = ''.join(bouton('plein' if fort else 'gris', 'sortie' if fort else 'code', u, mots, f'{c}B{i}') for i, (u, mots, fort) in enumerate(p.get('boutons') or []))
        h.append(f'''      <li class="carte ton-{p['ton']} genre-{p['genre']} c-{p['id']}{' cadre-large' if p.get('large') else ''}" id="{p['id']}"><article class="carte-int">
        <div class="carte-texte"><p class="carte-nature" data-i18n="{c}N"></p><h3 class="carte-titre" data-i18n="{c}T"></h3></div>
        <p class="carte-accroche" data-i18n="{c}A"></p>
        <div class="carte-visuel"><div class="carte-objet">{visuel(p, c)}</div></div>
        <button type="button" class="carte-plus" data-i18n-aria="{c}O" aria-haspopup="dialog"><span class="rond">{svg('plus')}</span></button>
        <div class="carte-detail"><p class="fiche-chapeau" data-i18n="{c}C"></p>{f'<div class="actions">{actions}</div>' if actions else ''}{details(p, c)}</div>
      </article></li>''')
    return '\n'.join(h)

# ---------- Les autres sections ----------
RESERVES = {'accueil', 'moment', 'passage', 'selection', 'reperes', 'parcours', 'contact', 'main', 'fiche', 'mentions', 'piste', 'page', 'pc', 'scene', 'barre', 'liens', 'copier', 'courriel'}
VISIBLE = dict(MOMENT='phrase' in T, PC=PC, REPERES=bool(COLONNES), PARCOURS=bool(ETAPES), MENTIONS=bool(MENTIONS))
MENU = [(i, k) for i, k, oui in (('moment', 'navMoment', VISIBLE['MOMENT']), ('selection', 'navSelection', True), ('reperes', 'navReperes', COLONNES), ('parcours', 'navParcours', ETAPES), ('contact', 'navContact', True)) if oui]
def colonnes():
    return '\n'.join(f'      <div class="colonne"><h3 data-i18n="{ajouter(f"co{n}t", titre)}"></h3><ul role="list">' + ''.join(f'<li data-i18n="{ajouter(f"co{n}x{i}", x)}"></li>' for i, x in enumerate(liste)) + '</ul></div>' for n, (titre, liste) in enumerate(COLONNES))
def etapes():
    return '\n'.join(f'      <li><p class="etape-date" data-i18n="{ajouter(f"et{n}d", d)}"></p><h3 data-i18n="{ajouter(f"et{n}t", t)}"></h3><p class="etape-lieu" data-i18n="{ajouter(f"et{n}l", l)}"></p></li>' for n, (d, t, l) in enumerate(ETAPES))
def adresse(): u, d = SITE['courriel']; return texte(u + UI[LANGUES[0]]['arobase'] + d)
def courriel(): return f'    <p class="courriel"><a id="courriel" data-u="{attr(SITE["courriel"][0])}" data-d="{attr(SITE["courriel"][1])}">{adresse()}</a></p>' if SITE['courriel'] else '    <p class="courriel"></p>'
def liens():
    for _, u in LIENS:
        if not re.match(r'(?:https://|mailto:|tel:|/(?![/\\])|#)', u): halte(f'LIENS : adresse refusée « {u} » (https, mailto, tel, / ou # seulement)')
    h = [f'        <li><a href="{attr(u)}" target="_blank" rel="noopener noreferrer" data-i18n="{ajouter(f"li{n}", t)}"></a></li>' for n, (t, u) in enumerate(LIENS)]
    if MENTIONS: h.append('        <li><button type="button" id="mentionsOuvrir" aria-haspopup="dialog" data-i18n="mentionsTitre"></button></li>')
    return '\n'.join(h)
def mentions():
    return '\n'.join(f'      <p data-i18n="{ajouter(f"me{n}", t)}"></p>' for n, t in enumerate(MENTIONS)) + (f'\n      <p><strong data-i18n="navContact"></strong> <span id="courrielMentions">{adresse()}</span></p>' if SITE['courriel'] else '')
def choix_langue():
    if len(LANGUES) == 1: return ''
    return '      <div class="langues" role="group" data-i18n-aria="langAria">' + ''.join(f'<button type="button" data-lang="{l}" aria-pressed="{"false" if i else "true"}" lang="{l}">{l.upper()}</button>' for i, l in enumerate(LANGUES)) + '</div>'
def ecran():   # couleur moyenne de l'écran de démarrage, en lumière linéaire : elle éclaire le clavier en 3D
    im = ou_halte(lambda: sur.image(sur.lire(K, 'captures/pc-demarrage.webp'), 'pc-demarrage.webp')).convert('RGB').resize((64, 36), Image.BOX); px = [im.getpixel((x, y)) for x in range(64) for y in range(36)]; lin = lambda v: (v / 255 / 12.92 if v < 11 else ((v / 255 + .055) / 1.055) ** 2.4)
    return ' '.join(f'{sum(lin(q[i]) for q in px) / len(px):.3f}' for i in range(3))
def moment():
    if '{n}' not in T['phrase'][0]: return ''
    if SITE['echeance']: return f' data-echeance="{datetime.date.fromisoformat(SITE["echeance"])}"'
    if SITE['nombre'] is None: halte("la phrase du moment contient {n} : donner SITE['nombre'] ou SITE['echeance']")
    return f' data-nombre="{int(SITE["nombre"])}"'
if VISIBLE['MOMENT'] and SITE['echeance'] and not {'phraseApres', 'phraseFixe'} <= set(T): halte("avec SITE['echeance'], ajouter dans T : phraseApres (une fois la date passée) et phraseFixe (sans nombre, lue quand les scripts sont coupés)")

SCRIPTS = ['main.js', 'scene.js', 'carrousel.js', 'boutons.js'] + (['verre.js'] if EFFETS else []) + (['pc3d.js', 'pc.js'] if PC else [])
if PC: captures |= {'pc-lumiere.webp', 'pc-demarrage.webp', 'pc-socle.webp', 'pc-capot.webp', 'pc-interieur.webp'}   # les deux premières servent à la 3D, les autres à la version sans 3D
FABRIQUES = dict(NOM=nom, CARTES=cartes, POINTS=lambda: ''.join('<button type="button" class="point" tabindex="-1"><i></i></button>' for _ in CARTES), COLONNES=colonnes, ETAPES=etapes, COURRIEL=courriel, LIENS=liens, MENTIONS=mentions, LANGUES=choix_langue,
    NAV_LISTE=lambda: '\n'.join(f'          <li><a href="#{i}" data-i18n="{k}"></a></li>' for i, k in MENU), NAV_LIENS=lambda: '\n'.join(f'      <a href="#{i}" data-i18n="{k}"></a>' for i, k in MENU),
    TRANCHE=lambda: ''.join('<i class="tranche"></i>' for _ in range(12)), ECRAN=ecran, MOMENT_DATA=moment, SITE=lambda: texte(SITE['nom']), DOMAINE=lambda: attr(DOMAINE), LANG=lambda: LANGUES[0], FONDS=lambda: n_('#121213') + ' ' + n_('#3E3F41'), EFFETS=lambda: ' '.join(EFFETS), CSP=lambda: CSP, CSP404=lambda: CSP_404,
    SCHEMA=lambda: json.dumps({'@context': 'https://schema.org', '@type': SITE['schema'], 'name': SITE['nom'], 'url': DOMAINE, 'description': T['pageDescription'][0]}, ensure_ascii=False, indent=2).replace('<', '\\u003c'),
    SCRIPTS=lambda: '\n'.join(f'<script src="assets/js/{f}" defer></script>' for f in ['i18n.js'] + SCRIPTS))
def remplir(p):
    for k, oui in VISIBLE.items(): p = re.sub(r'(?m)^\{\{SI:%s\}\}\n([\s\S]*?)^\{\{FIN:%s\}\}\n' % (k, k), (lambda m: m.group(1)) if oui else '', p)
    p = re.sub(r'\{\{BOUTONS:(\w+)\}\}', lambda m: boutons(m.group(1)), p)
    p = re.sub(r'\{\{([A-Z_0-9]+)\}\}', lambda m: FABRIQUES[m.group(1)]() if m.group(1) in FABRIQUES else m.group(0), p)
    p = re.sub(r'\{\{IC:(\w+)\}\}', lambda m: svg(m.group(1)), p)
    p = re.sub(r'\{\{T:(\w+)\}\}', lambda m: texte(t0(m.group(1))), p); p = re.sub(r'\{\{A:(\w+)\}\}', lambda m: attr(t0(m.group(1))), p)
    p = re.sub(r'(<[^>]*\bdata-i18n="(\w+)"[^>]*>)(?=</)', lambda m: m.group(1) + texte(t0(m.group(2))), p)
    p = re.sub(r'\bdata-i18n-aria="(\w+)"', lambda m: m.group(0) + f' aria-label="{attr(t0(m.group(1)))}"', p)
    p = re.sub(r'\bdata-i18n-alt="(\w+)"', lambda m: m.group(0) + f' alt="{attr(t0(m.group(1)))}"', p)
    if VISIBLE['MOMENT'] and '{n}' in T['phrase'][0]: a = texte(T['phrase'][0]); p = p.replace(f'>{a}</h2>', '>' + (texte(T['phraseFixe'][0]) if SITE['echeance'] else a.replace('{n}', str(SITE['nombre']))) + '</h2>')   # ce que lit un visiteur sans script
    if len(CARTES) == 1: p = p.replace('<div class="commandes">', '<div class="commandes" hidden>')
    return re.sub(r'(?<=\d)\.0\b(?=[" ])', '', re.sub(r'\n{2,}', '\n', p))

# ---------- Écriture ----------
page, p404 = (remplir(lu(f)) for f in ('page.html', '404.html'))
try: construits = json.loads(sur.texte(K, 'construits.json'))   # ce que ce kit a déjà construit : {dossier: {fichier: empreinte}}
except (sur.Refus, ValueError): construits = {}
if not isinstance(construits, dict): construits = {}
def territoire(f):   # les seules places où ce kit écrit dans un site
    return f in {'index.html', '404.html', 'favicon.svg', 'robots.txt', 'sitemap.xml', *A_LA_RACINE} or bool(re.fullmatch(r'assets/(?:css|js|img|fonts|captures)/[\w.-]+', f)) or f in fichiers
A_LA_RACINE = ('_headers', '_redirects', 'CNAME', '.htaccess', '.nojekyll')
if os.path.isdir(SORTIE) and os.listdir(SORTIE) and (r := ou_halte(sur.etrangers, SORTIE, construits.get(SORTIE), territoire)):   # le dire avant de travailler
    halte(f"{SORTIE} contient autre chose que ce que ce kit y a mis : {', '.join(map(sur.montrer, r[:6]))}{' ...' if len(r) > 6 else ''}. Rien n'a été touché. Choisir un autre dossier ; un fichier à garder à la racine du site va dans racine/ ou fichiers/")
os.makedirs(os.path.dirname(SORTIE), exist_ok=True); O = tempfile.mkdtemp(dir=os.path.dirname(SORTIE), prefix='.construction-'); atexit.register(shutil.rmtree, O, True)   # un dossier neuf, à nous : le seul qu'on efface d'un bloc
for d in ('css', 'js', 'img', 'fonts', 'captures'): os.makedirs(f'{O}/assets/{d}')
def copier(src, dst, types_admis=None): ou_halte(lambda: sur.ecrire(O, dst, sur.lire(K, src, types_admis)))
def copier_dossier(src, dst, types_admis):
    fs, ds, pb = sur.lister(ou_halte(sur.chemin, K, src))
    if pb or ds: halte(f"{src}/ : {', '.join([f'{sur.montrer(f)} ({p})' for f, p in pb] + [sur.montrer(d) + '/' for d in ds])} n'a rien à faire ici")
    for f in fs: copier(f'{src}/{f}', f'{dst}/{f}', types_admis)
copier_dossier('fonts', 'assets/fonts', {'.woff2', '.txt'})
for f in sorted(captures): taille(f); copier(f'captures/{f}', f'assets/captures/{f}')
goutte(K, VERRE)
copier_dossier('img', 'assets/img', {'.webp', '.png', '.svg'})
for f in fichiers: copier(f'fichiers/{f}', f)
for f in os.listdir(f'{K}/racine') if os.path.isdir(f'{K}/racine') else []:
    if f not in A_LA_RACINE: halte(f'racine/{sur.montrer(f)} : seulement _headers, _redirects, CNAME, .htaccess ou .nojekyll')
    copier(f'racine/{f}', f)
for f in ('favicon.svg', 'img/apercu.png', 'img/apple-touch-icon.png'):
    if not os.path.isfile(f'{K}/{f}'): halte(f'{f} manque : python3 outils/images.py icones')
faites = json.loads(lu('images.json')) if os.path.isfile(f'{K}/images.json') else {}; metier = C.T['metier'] if isinstance(C.T['metier'], str) else C.T['metier'][0]
if faites.get('icones') != [SITE['nom'], VERRE, C.SITE['domaine'], metier]: halte('favicon et image de partage ne sont plus à jour : python3 outils/images.py icones')
if PC and faites.get('ecran') != [SITE['nom'], VERRE]: halte("l'écran de démarrage montre un autre emblème : python3 outils/images.py ecran   (ou : ... ecran mon_image.png)")
copier('favicon.svg', 'favicon.svg'); copier('css/404.css', 'assets/css/404.css')
open(f'{O}/assets/css/style.css', 'w', encoding='utf-8', newline='\n').write(nuancer_css(lu('css/style.css'), VERRE).rstrip() + '\n\n/* ---------- Proportions de ce site, calculées par build.py ---------- */\n' + '\n'.join(regles) + '\n')
for f in ['boot.js'] + SCRIPTS: copier(f'js/{f}', f'assets/js/{f}')
js = ''.join(lu(f'js/{f}') for f in SCRIPTS)
cles_js = set(re.findall(r"'([a-z][A-Za-z0-9]+)'", js)) | set(re.findall(r'data-fait="(\w+)"', page))
garde = [k for k in T if k in utilisees or k in cles_js]
open(f'{O}/assets/js/i18n.js', 'w', encoding='utf-8', newline='\n').write('/* Textes du site, par langue, affichés tels quels (textContent), jamais interprétés comme du HTML. */\n'
    "'use strict';\nwindow.I18N = Object.freeze({\n" + ',\n'.join(f'  {l}: {{\n' + ',\n'.join(f'    {k}: {json.dumps(T[k][i], ensure_ascii=False)}' for k in garde) + '\n  }' for i, l in enumerate(LANGUES)) + '\n});\n')

def empreinte(chemin, algo): return hashlib.new(algo, open(f'{O}/{chemin}', 'rb').read())
def version(u): return f'{u}?v={empreinte(u, "sha1").hexdigest()[:10]}'
def signer(p):
    def f(m):
        c = m.group(2).lstrip('/'); sri = base64.b64encode(empreinte(c, 'sha384').digest()).decode()
        return f'{m.group(1)}"{m.group(2)}?v={empreinte(c, "sha1").hexdigest()[:10]}" integrity="sha384-{sri}"'
    p = re.sub(r'(<script src=)"([^"]+\.js)"', f, p); p = re.sub(r'(<link rel="stylesheet" href=)"([^"]+\.css)"', f, p)
    p = p.replace(f'content="{DOMAINE}assets/img/apercu.png"', f'content="{DOMAINE}{version("assets/img/apercu.png")}"')   # nouvelle image de partage, nouvelle adresse : pas d'ancienne miniature en cache
    return re.sub(r'((?:src|data-cartes|<image href)=)"(assets/(?:captures|img)/[^"?]+)"', lambda m: m.group(1) + '"' + ' '.join(map(version, m.group(2).split())) + '"', p)
for f, p in (('index.html', page), ('404.html', p404)): open(f'{O}/{f}', 'w', encoding='utf-8', newline='\n').write(signer(p))
open(f'{O}/robots.txt', 'w', encoding='utf-8', newline='\n').write(f'User-agent: *\nAllow: /\n\nSitemap: {DOMAINE}sitemap.xml\n')
open(f'{O}/sitemap.xml', 'w', encoding='utf-8', newline='\n').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url>\n    <loc>{DOMAINE}</loc>\n    <lastmod>{datetime.date.today()}</lastmod>\n  </url>\n</urlset>\n')
if shutil.which('node'):
    for f in os.listdir(f'{O}/assets/js'): subprocess.run(['node', '--check', f'{O}/assets/js/{f}'], check=True, timeout=60)
reste = re.findall(r'\{\{[^}]*\}\}', page + p404)
if reste: halte(f'gabarit non rempli : {reste}')
poids = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(O) for f in fs)
inutiles = [k for k in C.T if k in T and k not in garde and k != 'phraseFixe']
print(f'{SORTIE} : {len(garde)} textes, {len(LANGUES)} langue(s), {len(CARTES)} carte(s), {poids / 1e6:.2f} Mo' + (f' | textes inutilisés : {inutiles}' if inutiles else ''))
restes = set(re.findall(r'Studio Boréal|exemple\.fr|contenu de démonstration', page)) if SITE['nom'] != 'Studio Boréal' else ()
if restes: print('⚠ textes de démonstration encore présents :', ', '.join(sorted(restes)))
# ---------- Contrôle, puis mise en place ----------
code = subprocess.run([sys.executable, f'{K}/controle.py', O] + [a for a in sys.argv[1:] if a == '--reduit'], timeout=1800).returncode
if code: SORTIE += '-refuse'
faits = sur.empreintes(O)
ou_halte(sur.mettre_en_place, O, ou_halte(sur.destination, SORTIE), construits.get(SORTIE), territoire)
construits[SORTIE] = faits; ou_halte(sur.ecrire, K, 'construits.json', json.dumps(construits, ensure_ascii=False, indent=0), remplacer=True)
if code: print(f"✗ Site NON mis en place. À regarder dans {SORTIE}, à ne pas publier.")
sys.exit(code)
