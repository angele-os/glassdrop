"""Règles communes aux outils du kit : quels fichiers on lit, où on écrit, ce qu'on a le droit d'effacer, combien de temps on attend.
Principe : un chemin, une image, un PDF ou un texte peut avoir été préparé par quelqu'un d'autre. Dans le doute, on refuse et on le dit, sans afficher le contenu."""
import ast, hashlib, io, json, os, re, shutil, stat, subprocess, sys, tempfile, threading, time, types, warnings
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _s in (sys.stdout, sys.stderr):   # lu par un autre programme, Windows écrit dans un vieil alphabet, où « ✗ » n'existe pas : l'outil s'arrêtait net
    if hasattr(_s, 'reconfigure'): _s.reconfigure(encoding='utf-8', errors='backslashreplace')
MO = 1_000_000; PIXELS = 60_000_000; COTE = 16_000   # une photo de 48 mégapixels passe ; au-delà, on refuse
TEXTES = {'.html', '.css', '.js', '.json', '.svg', '.txt', '.xml', '.py'}; IMAGES = {'.webp', '.png', '.jpg', '.jpeg', '.avif', '.gif', '.bmp', '.tif', '.tiff'}
class Refus(Exception): """ce qui n'est pas fait, et pourquoi"""

# ---------- Chemins ----------
def est_lien(c):
    """lien symbolique, même cassé, ou jonction de Windows"""
    try: i = os.lstat(c)
    except OSError: return False
    return stat.S_ISLNK(i.st_mode) or getattr(i, 'st_reparse_tag', 0) == 0xA0000003
def montrer(c): return re.sub(r'[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u206f]', '?', str(c))[:120]
def morceaux(rel):
    """un chemin relatif simple, découpé : ni absolu, ni « .. », ni séparateur de Windows, ni caractère de contrôle"""
    if not isinstance(rel, str) or not rel or len(rel) > 300 or re.search(r'[\x00-\x1f\x7f\\:]', rel) or rel.startswith('/'): raise Refus(f'chemin refusé : {montrer(rel)}')
    m = rel.split('/')
    if any(x in ('', '.', '..') for x in m): raise Refus(f'chemin refusé : {montrer(rel)}')
    return m
def chemin(racine, rel):
    """racine/rel, sans aucun lien entre les deux. Ne dit pas si le fichier existe"""
    c = racine
    for m in morceaux(rel):
        c = os.path.join(c, m)
        if est_lien(c): raise Refus(f'{montrer(rel)} passe par un lien : mettre une vraie copie')
    if os.path.commonpath([os.path.realpath(c), os.path.realpath(racine)]) != os.path.realpath(racine): raise Refus(f'{montrer(rel)} sort du dossier')
    return c
def lire(racine, rel, types_admis=None, maxi=20 * MO):
    """les octets d'un vrai fichier de ce dossier, et de rien d'autre"""
    c = chemin(racine, rel)
    if types_admis and os.path.splitext(rel)[1].lower() not in types_admis: raise Refus(f'{montrer(rel)} : type de fichier refusé')
    try: d = os.open(c, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NONBLOCK', 0))
    except OSError: raise Refus(f'{montrer(rel)} : fichier absent ou illisible') from None
    with os.fdopen(d, 'rb') as f:
        i = os.fstat(f.fileno())
        if not stat.S_ISREG(i.st_mode): raise Refus(f"{montrer(rel)} n'est pas un fichier normal")
        if i.st_size > maxi: raise Refus(f'{montrer(rel)} : trop gros ({i.st_size / MO:.0f} Mo, {maxi / MO:.0f} au plus)')
        return f.read(i.st_size)   # pas maxi : Windows garderait toute cette mémoire pour chaque fichier
def texte(racine, rel, maxi=5 * MO):
    try: return lire(racine, rel, None, maxi).decode('utf-8').replace('\r\n', '\n')   # un éditeur de Windows a pu changer les fins de ligne
    except UnicodeDecodeError: raise Refus(f"{montrer(rel)} n'est pas un texte en UTF-8") from None
def ecrire(racine, rel, donnees, remplacer=False):
    """écrit sans suivre de lien : le nouveau fichier est préparé à côté, puis prend sa place d'un coup"""
    c = chemin(racine, rel); d = os.path.dirname(c)
    if os.path.isdir(c) or (os.path.lexists(c) and not remplacer): raise Refus(f"{montrer(rel)} existe déjà : choisir un autre nom, ou ajouter --remplacer si c'est voulu")
    h, tmp = tempfile.mkstemp(dir=d, prefix='.ecriture-')
    try:
        with os.fdopen(h, 'wb') as f: f.write(donnees if isinstance(donnees, bytes) else donnees.encode('utf-8'))
        os.chmod(tmp, 0o644); os.replace(tmp, c)
    except BaseException: os.unlink(tmp); raise
    return c
RESERVES = {'con', 'prn', 'aux', 'nul', *(f'{p}{i}' for p in ('com', 'lpt') for i in range(1, 10))}   # noms spéciaux de Windows
def nom_simple(n):
    """un nom, jamais un chemin"""
    if not isinstance(n, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', n) or n.lower() in RESERVES: raise Refus(f'nom refusé « {montrer(n)} » : lettres sans accent, chiffres, - et _, 64 signes au plus')
    return n
def lister(racine):
    """(fichiers, dossiers, problèmes), en chemins relatifs. Un lien n'est jamais suivi : c'est un problème"""
    fichiers, dossiers, pb = [], [], []; rel = lambda d, n: os.path.relpath(os.path.join(d, n), racine).replace(os.sep, '/')
    for d, ds, fs in os.walk(racine, followlinks=False):
        for n in list(ds):
            if est_lien(os.path.join(d, n)): pb.append((rel(d, n), 'lien vers un dossier')); ds.remove(n)
            else: dossiers.append(rel(d, n))
        for n in fs:
            c = os.path.join(d, n)
            if est_lien(c): pb.append((rel(d, n), 'lien'))
            elif not stat.S_ISREG(os.lstat(c).st_mode): pb.append((rel(d, n), 'pas un fichier normal'))
            else: fichiers.append(rel(d, n))
    return sorted(fichiers), sorted(dossiers), pb

# ---------- Mettre un site en place sans jamais effacer le travail de quelqu'un ----------
def destination(sortie):
    """vérifie l'endroit avant de travailler ; renvoie le chemin absolu"""
    s = os.path.abspath(sortie); ici = os.path.realpath(K); maison = os.path.realpath(os.path.expanduser('~')); vrai = os.path.realpath(s); dans = lambda a, b: a == b or a.startswith(b.rstrip(os.sep) + os.sep)
    c = s
    while c != os.path.dirname(c):   # un lien posé à la racine du disque appartient au système (/tmp et /var sur macOS) ; partout ailleurs, il peut mener n'importe où
        if est_lien(c) and os.path.dirname(c) != os.path.dirname(os.path.dirname(c)): raise Refus(f'{montrer(s)} passe par un lien ({montrer(c)}) : donner le vrai chemin')
        c = os.path.dirname(c)
    if dans(maison, vrai) or dans(ici, vrai): raise Refus(f'{montrer(s)} contient tout ton dossier personnel, ou le kit : choisir un dossier neuf')
    if dans(vrai, ici) and os.path.relpath(vrai, ici).split(os.sep)[0] in {n for n in os.listdir(ici) if n in ('css', 'js', 'img', 'fonts', 'captures', 'fichiers', 'racine', 'outils', 'pc3d')}: raise Refus(f'{montrer(s)} est un dossier de travail du kit')
    if os.path.lexists(s) and not os.path.isdir(s): raise Refus(f"{montrer(s)} existe et n'est pas un dossier")
    return s
def empreintes(dossier): return {f: hashlib.sha256(lire(dossier, f, None, 200 * MO)).hexdigest() for f in lister(dossier)[0]}
def etrangers(dossier, connus, territoire):
    """ce qui empêche de remplacer ce dossier. Une liste, même exacte, ne suffit pas : elle peut être fausse. Chaque fichier doit aussi être à une place où
    le kit écrit, avec exactement le contenu qu'il y a mis. Un document personnel n'y est jamais"""
    fichiers, dossiers, pb = lister(dossier); r = [f'{f} ({p})' for f, p in pb]; faites = connus if isinstance(connus, dict) else {}
    for f in fichiers:
        if f not in faites or not territoire(f): r.append(f'{f} (ajouté)')
        elif hashlib.sha256(lire(dossier, f, None, 200 * MO)).hexdigest() != faites[f]: r.append(f'{f} (modifié)')
    parents = {'/'.join(f.split('/')[:i]) for f in fichiers for i in range(1, f.count('/') + 1)}
    return r + [f'{d}/ (ajouté)' for d in dossiers if d not in parents]
def mettre_en_place(neuf, sortie, connus, territoire):
    """neuf prend la place de sortie. L'ancien site est mis de côté, puis effacé fichier par fichier, seulement s'il est encore identique ; au moindre doute, rien ne bouge"""
    if os.path.lexists(sortie):
        if est_lien(sortie): raise Refus(f'{montrer(sortie)} est un lien')
        if os.listdir(sortie):
            r = etrangers(sortie, connus, territoire)
            if r: raise Refus(f"{montrer(sortie)} contient autre chose que ce que le kit y a mis : {', '.join(map(montrer, r[:6]))}{' ...' if len(r) > 6 else ''}. Rien n'a été touché. Choisir un autre dossier ; "
                              "un fichier à garder à la racine du site va dans racine/ ou fichiers/")
    os.chmod(neuf, 0o755); ancien = None
    if os.path.lexists(sortie): ancien = tempfile.mkdtemp(dir=os.path.dirname(sortie), prefix='.ancien-'); os.rmdir(ancien); os.rename(sortie, ancien)
    try: os.rename(neuf, sortie)
    except OSError:
        if ancien: os.rename(ancien, sortie)
        raise
    if ancien:
        for f in lister(ancien)[0]:
            if isinstance(connus, dict) and territoire(f) and hashlib.sha256(lire(ancien, f, None, 200 * MO)).hexdigest() == connus.get(f): os.unlink(chemin(ancien, f))
        for d in sorted(lister(ancien)[1], reverse=True) + ['']:
            try: os.rmdir(os.path.join(ancien, d))
            except OSError: pass
        if os.path.isdir(ancien): print(f"⚠ un fichier est arrivé pendant la construction : l'ancien dossier est gardé dans {montrer(ancien)}")

# ---------- Images, outils extérieurs, durée ----------
def image(octets, quoi):
    """une image entièrement décodée, ou un refus. Une image qui s'ouvre n'est pas encore une image saine : on vérifie, puis on décode tout"""
    from PIL import Image
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning); Image.init(); genres = [g for g in ('PNG', 'JPEG', 'MPO', 'WEBP', 'AVIF', 'GIF', 'BMP', 'TIFF') if g in Image.OPEN]
            with Image.open(io.BytesIO(octets), formats=genres) as im:
                l, h = im.size
                if l * h > PIXELS or max(l, h) > COTE or min(l, h) < 1: raise Refus(f'{montrer(quoi)} : {l} x {h} pixels, trop grand')
                im.verify()
            im = Image.open(io.BytesIO(octets), formats=genres); im.load(); return im
    except Refus: raise
    except Exception: raise Refus(f'{montrer(quoi)} : image malformée, incomplète ou trop grande') from None
def outil(cmd, secondes=None, maxi=5 * MO):
    """lance un programme extérieur avec une limite de temps, de mémoire et de longueur de réponse. Jamais de shell"""
    secondes = secondes or float(os.environ.get('DELAI_OUTIL', 60)); nom = os.path.basename(cmd[0])
    def limites():
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (int(secondes) + 5,) * 2); resource.setrlimit(resource.RLIMIT_FSIZE, (max(maxi, 200 * MO),) * 2)
        if sys.platform.startswith('linux'): resource.setrlimit(resource.RLIMIT_AS, (4_000 * MO,) * 2)
    with tempfile.TemporaryFile() as s:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=s, stderr=subprocess.DEVNULL, preexec_fn=limites if os.name == 'posix' else None); fin = time.monotonic() + secondes; pourquoi = None
        while p.poll() is None and not pourquoi:
            if time.monotonic() > fin: pourquoi = f'{nom} : délai de {secondes:.0f} s dépassé'
            elif os.fstat(s.fileno()).st_size > maxi: pourquoi = f'{nom} : réponse trop longue'
            else: time.sleep(.01)
        if pourquoi: p.kill(); p.wait(); raise Refus(pourquoi)
        if p.returncode: raise Refus(f'{nom} : ce fichier ne peut pas être lu (malformé ?)')
        s.seek(0); return s.read(min(maxi, os.fstat(s.fileno()).st_size)).decode('utf-8', 'replace')
def minuterie(secondes):
    """un décodeur peut tourner sans fin dans une image piégée : tout l'outil s'arrête"""
    def fin(): print(f'✗ arrêté après {secondes} s : un fichier demande un temps anormal', file=sys.stderr, flush=True); os._exit(2)
    t = threading.Timer(secondes, fin); t.daemon = True; t.start(); return t

# ---------- contenu.py : des données, lues sans être exécutées ----------
def charger(nom, executer=False):
    """Lit les réglages de nom.py : textes, nombres, listes, dict(...), et rien d'autre. Le fichier n'est PAS exécuté : reçu de quelqu'un, il ne peut rien faire.
    executer=True (option --executer-contenu) : l'importe comme un programme, avec tous tes droits. Seulement un fichier écrit par toi."""
    src = texte(K, f'{nom}.py', MO)
    if executer:
        print(f"⚠ {nom}.py est exécuté comme un programme, avec tous tes droits"); m = types.ModuleType(nom); m.__file__ = f'{K}/{nom}.py'; exec(compile(src, m.__file__, 'exec'), m.__dict__); return m
    env = {}
    def non(n, quoi): raise Refus(f"{nom}.py, ligne {getattr(n, 'lineno', '?')} : {quoi}. Ce fichier contient des réglages, pas un programme. Si tu l'as écrit toi-même et que ce code est voulu : --executer-contenu")
    def v(n):
        if isinstance(n, ast.Constant) and (n.value is None or isinstance(n.value, (str, int, float, bool))): return n.value
        if isinstance(n, ast.Tuple): return tuple(v(x) for x in n.elts)
        if isinstance(n, ast.List): return [v(x) for x in n.elts]
        if isinstance(n, ast.Dict):
            d = {}
            for k, x in zip(n.keys, n.values):
                if k is None: x = v(x); d.update(x if isinstance(x, dict) else non(n, '** attend un dictionnaire'))
                else: d[v(k)] = v(x)
            return d
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'dict' and not n.args:
            d = {}
            for k in n.keywords:
                x = v(k.value)
                if k.arg is None: d.update(x if isinstance(x, dict) else non(n, '** attend un dictionnaire'))
                else: d[k.arg] = x
            return d
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub) and isinstance(n.operand, ast.Constant) and type(n.operand.value) in (int, float): return -n.operand.value
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, b = v(n.left), v(n.right)
            if type(a) is type(b) and isinstance(a, (str, tuple, list)): return a + b
        if isinstance(n, ast.Name) and n.id in env: return env[n.id]
        non(n, 'du code, au lieu d\'une valeur')
    try:
        for s in ast.parse(src).body:
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant): continue
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name): env[s.targets[0].id] = v(s.value)
            else: non(s, 'du code, au lieu de NOM = valeur')
    except SyntaxError as e: raise Refus(f'{nom}.py, ligne {e.lineno} : faute de syntaxe') from None
    except (RecursionError, MemoryError, TypeError, ValueError): raise Refus(f'{nom}.py : valeurs trop imbriquées ou impossibles à lire') from None
    return types.SimpleNamespace(**env)

# Ce que contenu.py peut contenir. (nom, type attendu, obligatoire)
def schema(C):
    """vérifie les réglages : les types, et tout ce qui finit dans du CSS, une adresse ou un nom de fichier"""
    pb = []; dit = lambda ou, quoi: pb.append(f'contenu.py : {ou} : {quoi}')
    txt = lambda x: isinstance(x, str) and len(x) <= 20_000; mots = lambda x: txt(x) or (isinstance(x, (tuple, list)) and 0 < len(x) <= 3 and all(map(txt, x)))
    def genre(nom, t, oblige=False):
        x = getattr(C, nom, None)
        if x is None: return [dit(nom, 'manque')] and t() if oblige else t()
        if not isinstance(x, t) or len(x) > 500: dit(nom, f'il faut {"un dictionnaire" if t is dict else "une liste"}, de 500 éléments au plus'); return t()
        return x
    S, T, B = genre('SITE', dict, True), genre('T', dict, True), genre('BOUTONS', dict); connus = {'nom', 'domaine', 'langues', 'schema', 'courriel', 'nombre', 'echeance', 'verre', 'scene_pc', 'effets'}
    if not (txt(S.get('nom')) and 0 < len(S['nom']) <= 40): dit("SITE['nom']", 'un ou deux mots, 40 signes au plus')
    if not re.fullmatch(r'https?://[A-Za-z0-9.-]+(?::\d+)?(?:/[\w./~-]*)?', str(S.get('domaine'))): dit("SITE['domaine']", "une adresse comme https://exemple.fr/")
    if S.get('verre') is not None and not re.fullmatch(r'#[0-9A-Fa-f]{6}', str(S['verre'])): dit("SITE['verre']", "une couleur comme '#B4651E', ou None")
    if not re.fullmatch(r'[A-Za-z]{1,40}', str(S.get('schema', 'Thing'))): dit("SITE['schema']", 'un type de schema.org, en lettres')
    if S.get('courriel') is not None and not (isinstance(S['courriel'], (tuple, list)) and len(S['courriel']) == 2 and all(map(txt, S['courriel']))): dit("SITE['courriel']", "('avant', 'apres.fr') ou None")
    if S.get('echeance') is not None and not re.fullmatch(r'\d{4}-\d\d-\d\d', str(S['echeance'])): dit("SITE['echeance']", "une date 'AAAA-MM-JJ', ou None")
    if S.get('nombre') is not None and type(S['nombre']) is not int: dit("SITE['nombre']", 'un nombre entier, ou None')
    if set(S) - connus: print(f'⚠ contenu.py : SITE ne connaît pas {", ".join(sorted(map(montrer, set(S) - connus)))}')
    for k, x in T.items():
        if not re.fullmatch(r'[a-z]\w{0,40}', str(k)) or not (x is None or mots(x)): dit(f'T[{montrer(k)}]', 'un texte, ou un texte par langue')
    for k, x in B.items():
        if not isinstance(x, list) or any(not isinstance(b, (tuple, list)) or len(b) not in (4, 5) or not txt(b[2]) for b in x): dit(f'BOUTONS[{montrer(k)}]', '(genre, icône, cible, texte[, texte une fois fini])')
    for i, p in enumerate(genre('CARTES', list, True), 1):
        ou = f'carte {i}'; q = p if isinstance(p, dict) else {}
        if {'id', 'ton', 'genre', 'nature', 'titre', 'accroche', 'texte'} - set(q): dit(ou, 'il manque ' + ', '.join(sorted({'id', 'ton', 'genre', 'nature', 'titre', 'accroche', 'texte'} - set(q)))); continue
        if not all(txt(q[k]) for k in ('id', 'ton', 'genre')) or not all(mots(q[k]) for k in ('nature', 'titre', 'accroche', 'texte')): dit(ou, 'textes attendus')
        if 'sur' in q and type(q['sur']) not in (int, float): dit(ou, 'sur : un nombre')
        if 'cadre' in q and not re.fullmatch(r'\d{1,3}% \d{1,3}%', str(q['cadre'])): dit(ou, "cadre : deux pourcentages, comme '50% 30%'")
        for im in q.get('images') or []:
            if not (isinstance(im, (tuple, list)) and len(im) == 2 and re.fullmatch(r'[A-Za-z0-9][\w-]{0,80}\.(?:webp|png)', str(im[0])) and mots(im[1])): dit(ou, "images : ('nom.webp', description), depuis le dossier captures/")
    for n in ('COLONNES', 'ETAPES', 'LIENS', 'MENTIONS'): genre(n, list)
    if pb: raise Refus('\n✗ '.join(pb[:20]))
