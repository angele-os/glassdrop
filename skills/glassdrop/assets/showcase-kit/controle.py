#!/usr/bin/env python3
"""Contrôle avant publication, comme une passerelle anti-fuite : textes, code, images (métadonnées et texte lu dans l'image), PDF, liste des fichiers.
usage : python3 controle.py <dossier du site> [--reduit]
Code de sortie : 0 tout a été contrôlé et rien n'est à corriger ; 1 quelque chose ne doit pas partir en ligne ; 3 INCOMPLET, un contrôle n'a pas pu être fait
(outil absent, pas de liste de mots). --reduit accepte un contrôle incomplet : regarder alors soi-même chaque image et chaque PDF, mot par mot.
Ce qui est trouvé n'est JAMAIS affiché, même en partie : ni adresse, ni nom, ni clé. On dit quoi, dans quel fichier, à quelle ligne, et comment corriger.
interdits.txt (à côté de ce script, jamais publié, jamais dans un dépôt public) : un mot ou une expression régulière par ligne. Y mettre les noms de clients,
les prénoms, les adresses, les noms de machines : tout ce qui ne doit apparaître nulle part. autorises.txt : les exceptions assumées, une par ligne.
Un fichier trop gros, malformé, ou qui prend trop de temps est une alerte : ce qui ne peut pas être lu ne part pas en ligne."""
import base64, hashlib, os, re, shutil, sys, tempfile
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
from outils import surete as sur
_prive = tempfile.TemporaryDirectory(); TMP = _prive.name   # dossier privé, effacé à la fin
REDUIT = '--reduit' in sys.argv; R = os.path.abspath(next((a for a in sys.argv[1:] if not a.startswith('--')), f'{K}/public')); ALERTES = []; MANQUES = {}; vus = 0; sur.minuterie(1500)
def lignes(n):
    try: return [(i, l.strip()) for i, l in enumerate(sur.texte(K, n).splitlines(), 1) if l.strip() and not l.startswith('#')] if os.path.lexists(f'{K}/{n}') else []
    except sur.Refus as e: sys.exit(f'✗ {e}')
def motif(i, m):
    try: return re.compile(m, re.I)
    except re.error: sys.exit(f"✗ interdits.txt, ligne {i} : cette expression n'est pas valide (parenthèse, crochet ou astérisque mal placé ?)")
INTERDITS = [motif(i, m) for i, m in lignes('interdits.txt')]
MOTIFS = [(f'terme interdit n° {i} de ta liste', 'le retirer', m) for i, m in enumerate(INTERDITS, 1)] + [
    ('téléphone', 'le retirer', re.compile(r'(?<![\d.])(?:\+33 ?|0)[1-9](?:[ .-]?\d{2}){4}(?![\d.])')),
    ('adresse e-mail en clair', "passer par SITE['courriel']", re.compile(r'[\w.+-]{1,80}@(?!context|type)[\w-]{1,80}\.[a-z]{2,}', re.I)),
    ('adresse IP privée', 'la retirer', re.compile(r'\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))(?:\.\d{1,3}){2}\b')),
    ('adresse MAC', 'la retirer', re.compile(r'\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b', re.I)),
    ('chemin de ta machine', 'le retirer', re.compile(r'(?:/Users/|/home/|C:\\Users\\)\w{1,80}')),
    ('secret', "le révoquer, puis l'enlever", re.compile(r'(?:gh[pousr]_\w{20}|github_pat_|glpat-[\w-]{20}|AKIA[0-9A-Z]{12}|AIza[\w-]{30}|xox[abeprs]-|sk-[\w-]{20}|[rs]k_live_\w{16}|npm_\w{30}|hf_\w{30}|eyJ[\w-]{10,2000}\.eyJ[\w-]{10,2000}|-----BEGIN|hooks\.slack\.com/services|discord(?:app)?\.com/api/webhooks|\b[a-z]{2,20}://[^\s:/@"\']{1,80}:[^\s/@"\']{1,200}@)')),
    ('secret possible', "vérifier, et l'enlever si c'en est un", re.compile(r'(?i)\b(?:password|passwd|mot_?de_?passe|secret|api[_-]?key|access[_-]?token)\b["\']?\s{0,9}[:=]\s{0,9}["\'][^"\'\s<>{}$]{10,200}["\']')),
]
PERMIS = {l for _, l in lignes('autorises.txt')} | {'me@rsms.me'}   # auteur de la police, dans sa licence
DANGER = re.compile(r'\b(?:innerHTML|outerHTML|insertAdjacentHTML|createContextualFragment|srcdoc|eval)\b|document\.write|new Function|\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|EventSource|importScripts|postMessage|document\.cookie')
SUFFIXES = {'.html', '.css', '.js', '.webp', '.png', '.svg', '.woff2', '.txt', '.xml', '.pdf'}; RACINE = {'_headers', '_redirects', 'CNAME', '.htaccess', '.nojekyll'}; absents = {o for o in ('exiftool', 'tesseract', 'pdftotext') if not shutil.which(o)}
def cacher(f):   # le nom d'un fichier peut lui-même contenir ce qu'on protège
    for _, _, m in MOTIFS: f = m.sub('[...]', f)
    return sur.montrer(f)
def alerte(f, m, ligne=None): ALERTES.append(f'{cacher(f)}{f":{ligne}" if ligne else ""} : {m}')
def manque(outil, f): MANQUES.setdefault(outil, []).append(f)
def chercher(f, s, ou=''):
    for nom, quoi, m in MOTIFS:
        faits = set()
        for y in m.finditer(s):
            n = s.count('\n', 0, y.start()) + 1
            if y.group(0) in PERMIS or n in faits: continue
            faits.add(n); alerte(f, f'{nom}{ou} : {quoi}', None if ou else n)
            if len(faits) == 20: alerte(f, f"{nom}{ou} : d'autres encore dans ce fichier"); break
def a_la(s, i): return s.count('\n', 0, i) + 1
def page(f, s):
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', s)
    if not csp or 'unsafe' in csp.group(1) or "default-src 'none'" not in csp.group(1): alerte(f, 'politique de sécurité absente ou permissive')
    for quoi, m in (('style ou gestionnaire en ligne', r'<[^>]{1,2000}\s(?:style|on\w{1,30})='), ('script en ligne', r'<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)')):
        for t in re.finditer(m, s): alerte(f, quoi, a_la(s, t.start()))
    for t in re.finditer(r'<(?:script|img|link|iframe|source)[^>]*(?:src|href)="(?:https?:)?//[^"]*"[^>]*>', s):
        if 'rel="canonical"' not in t.group(0): alerte(f, "ressource d'un autre site : l'héberger ici", a_la(s, t.start()))
    for t in re.finditer(r'<a [^>]*href="https?://[^>]*>', s):
        if 'noopener' not in t.group(0): alerte(f, 'lien externe : ajouter rel="noopener"', a_la(s, t.start()))
    for t in re.finditer(r'(?:src|href)="/?(assets/(?:js|css)/[^"?]+)\?v=\w+" integrity="sha384-([^"]+)"', s):
        if base64.b64encode(hashlib.sha384(sur.lire(R, t.group(1))).digest()).decode() != t.group(2): alerte(f, "empreinte fausse : reconstruire le site", a_la(s, t.start()))
    for t in re.finditer(r'<(?:script src|link rel="stylesheet")[^>]*>', s):
        if 'integrity=' not in t.group(0): alerte(f, 'fichier sans empreinte (integrity)', a_la(s, t.start()))
def dessin(f, octets):
    im = sur.image(octets, cacher(f))
    for k in set(im.info) & {'exif', 'xmp', 'XML:com.adobe.xmp', 'photoshop', 'parameters', 'prompt', 'Comment', 'comment'}: alerte(f, f'métadonnées « {k} » : refaire l’image avec outils/images.py')
    if 'tesseract' in absents: return manque('tesseract', f)
    im = im.convert('RGB'); im.thumbnail((4000, 4000)); im.resize((im.width * 2, im.height * 2) if im.width < 1500 else im.size).save(f'{TMP}/_ocr.png')
    dispo = sur.outil(['tesseract', '--list-langs']); chercher(f, sur.outil(['tesseract', f'{TMP}/_ocr.png', '-', '-l', '+'.join(l for l in ('fra', 'eng') if l in dispo) or 'eng', '--psm', '11']), " lu dans l'image")
def etiquettes(f, c):
    meta = sur.outil(['exiftool', '-s', '-G', '--File:all', '--ExifTool:all', c]); chercher(f, meta, ' dans les métadonnées')
    for l in meta.splitlines():
        if re.search(r'GPS|Camera|SerialNumber|OwnerName|\bMake\b|LensModel|History|Creator(?!Tool)|Author|UserComment|Software', l) and 'ReportLab' not in l and ': anonymous' not in l:
            alerte(f, f"métadonnée {re.sub(r'[^A-Za-z:]', '', l.split(' : ')[0].split(': ')[0].replace(']', ':'))[:40]} : l'enlever (exiftool -all=)")
fichiers, _, problemes = sur.lister(R) if os.path.isdir(R) else sys.exit(f"✗ {sur.montrer(R)} n'est pas un dossier")
for f, p in problemes: alerte(f, f'{p} : une copie publierait ce qui est au bout. Mettre un vrai fichier')
for f in fichiers:
    n = os.path.basename(f); ext = os.path.splitext(n)[1].lower(); vus += 1; chercher(f, f.replace('/', ' / '), ' dans le nom du fichier')
    try:
        if f in RACINE: chercher(f, sur.texte(R, f)); continue
        if n.startswith('.') or ext not in SUFFIXES or re.search(r'_\d+\.\w+$| \d\.|copie|\.bak|~$', n): alerte(f, 'fichier inattendu : le retirer')
        if ext in ('.html', '.css', '.js', '.svg', '.txt', '.xml'):
            s = sur.texte(R, f); chercher(f, s)
            if ext == '.js' and n != 'i18n.js':
                for x in sorted(set(DANGER.findall(re.sub(r'/\*[\s\S]*?\*/', '', s)))): alerte(f, f'code à risque « {x} »')
            if ext == '.css' and re.search(r'url\(["\']?(?:https?:|//|data:)|@import', s): alerte(f, 'ressource extérieure')
            if ext == '.html': page(f, s)
        if ext in ('.webp', '.png'): dessin(f, sur.lire(R, f))
        if ext == '.pdf':
            sur.lire(R, f, None, 50 * sur.MO)
            for o in ('exiftool', 'pdftotext'):
                if o in absents: manque(o, f)
        if ext in ('.webp', '.png', '.pdf') and 'exiftool' not in absents: etiquettes(f, sur.chemin(R, f))
        if ext == '.pdf' and 'pdftotext' not in absents: chercher(f, sur.outil(['pdftotext', '-layout', sur.chemin(R, f), '-']), ' dans le PDF')
    except sur.Refus as e: alerte(f, f"n'a pas pu être contrôlé, donc ne doit pas partir : {cacher(str(e))}")
if not os.path.isfile(f'{K}/interdits.txt'): manque('interdits.txt', 'tous les fichiers')
QUOI = {'tesseract': "le texte visible dans les images n'a pas été lu", 'exiftool': "les métadonnées des PDF n'ont pas été lues", 'pdftotext': "le texte des PDF n'a pas été lu",
        'interdits.txt': "aucun nom de client, de personne ou de machine n'a été cherché. Créer ce fichier à partir de interdits_exemple.txt (vide s'il n'y a rien à protéger)"}
print(f'contrôle anti-fuite : {vus} fichiers, {len(ALERTES)} alerte(s)' + (' ; INCOMPLET' if MANQUES else ''))
for a in ALERTES: print('  ✗', a)
for o, fs in sorted(MANQUES.items()): print(f'  ? {o} absent : {QUOI[o]} ({len(fs)} fichier(s))' if o != 'interdits.txt' else f'  ? pas de interdits.txt : {QUOI[o]}')
if MANQUES and not ALERTES: print('  Contrôle incomplet accepté (--reduit) : regarder chaque image et chaque PDF.' if REDUIT else "  Installer ce qui manque, ou relancer avec --reduit après avoir tout regardé soi-même.")
sys.stdout.flush(); sys.exit(1 if ALERTES else 3 if MANQUES and not REDUIT else 0)
