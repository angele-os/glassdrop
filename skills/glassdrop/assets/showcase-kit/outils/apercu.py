"""Tout le site dans un seul fichier HTML, à ouvrir d'un double-clic pour le montrer. À ne jamais publier : les protections du vrai site n'y sont pas.
usage : python3 outils/apercu.py [dossier du site] [sortie.html] [--remplacer]
Seuls des fichiers de ce dossier entrent dans l'aperçu : ni lien, ni « .. », ni type inattendu, 20 Mo au plus chacun. Un fichier qui n'est pas un aperçu n'est écrasé qu'avec --remplacer."""
import base64, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outils import surete as sur
K = sur.K; a = [x for x in sys.argv[1:] if not x.startswith('--')]; R = os.path.abspath(a[0] if a else f'{K}/public'); OUT = os.path.abspath(a[1] if len(a) > 1 else f'{K}/Apercu_a_ouvrir.html'); MARQUE = '<!-- APERÇU LOCAL, à ne pas publier'
MIME = {'.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.pdf': 'application/pdf', '.txt': 'text/plain'}; total = 0
def data(f):
    global total
    f = f.split('?')[0].split('#')[0]; o = sur.lire(R, f, MIME); total += len(o)
    if total > 80 * sur.MO: raise sur.Refus('ce site pèse plus de 80 Mo : trop lourd pour un seul fichier')
    return f'data:{MIME[os.path.splitext(f)[1].lower()]};base64,' + base64.b64encode(o).decode()
def lire(f): return sur.texte(R, f)
def place():
    """où écrire, sans rien écraser par erreur"""
    d, n = os.path.split(OUT)
    if os.path.splitext(n)[1].lower() != '.html': raise sur.Refus("la sortie est un fichier .html")
    if not os.path.isdir(d): raise sur.Refus(f"{sur.montrer(d)} n'est pas un dossier")
    if os.path.commonpath([os.path.realpath(d), os.path.realpath(R)]) == os.path.realpath(R): raise sur.Refus("l'aperçu ne va pas dans le dossier du site : il serait publié")
    c = sur.chemin(d, n); ancien = os.path.isfile(c) and MARQUE in open(c, encoding='utf-8', errors='replace').read(20000)   # un aperçu précédent se remplace, un autre fichier non
    return d, n, ancien or '--remplacer' in sys.argv
def apercu():
    d, n, remplacer = place()
    if os.path.lexists(OUT) and not remplacer: raise sur.Refus(f"{sur.montrer(n)} existe et n'est pas un aperçu : choisir un autre nom, ou --remplacer")
    p = lire('index.html')
    p = re.sub(r'<!-- Politique de sécurité[\s\S]*?-->\n', '', p); p = p.replace('<head>', f'<head>\n{MARQUE} : le vrai site a des protections que ce fichier n\'a pas. -->', 1)
    p = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n', '<meta name="robots" content="noindex">\n', p)
    p = re.sub(r'<link rel="(?:preload|canonical|apple-touch-icon)"[^>]*>\n', '', p); p = re.sub(r'<meta (?:property="og:|name="twitter:)[^>]*>\n', '', p); p = p.replace('href="favicon.svg"', f'href="{data("favicon.svg")}"')
    css = lire('assets/css/style.css').replace('../fonts/inter.woff2', data('assets/fonts/inter.woff2')).replace('</style', '<\\/style'); p = re.sub(r'<link rel="stylesheet"[^>]*>', lambda m: '<style>' + css + '</style>', p)
    js = lambda f: '<script>' + lire(f'assets/js/{f}').replace('</script', '<\\/script') + '</script>'
    p = re.sub(r'<script src="assets/js/boot\.js[^>]*></script>', lambda m: js('boot.js'), p)
    suite = re.findall(r'<script src="assets/js/(\w+\.js)[^>]*defer></script>\n', p); p = re.sub(r'<script src="assets/js/\w+\.js[^>]*defer></script>\n', '', p); p = p.replace('</body>', '\n'.join(js(f) for f in suite) + '\n</body>')
    p = re.sub(r'(src|<image href)="(assets/[^"]+)"', lambda m: f'{m.group(1)}="{data(m.group(2))}"', p); p = re.sub(r'data-cartes="([^"]+)"', lambda m: 'data-cartes="' + ' '.join(map(data, m.group(1).split())) + '"', p)
    p = re.sub(r'href="([^":#]+)" download', lambda m: f'href="{data(m.group(1))}" download="{os.path.basename(m.group(1))}"', p)
    if re.search(r'(?:src|href)="(?!data:|#|https?://|mailto:|tel:|/")([^"]*)"', p): raise sur.Refus("index.html demande un fichier que l'aperçu ne sait pas inclure : il n'a pas été fait par ce kit ?")
    sur.ecrire(d, n, p, remplacer); print(OUT, round(len(p) / 1e6, 2), 'Mo')
if __name__ == '__main__':
    sur.minuterie(120)
    try: apercu()
    except sur.Refus as e: sys.exit(f'✗ {e}')
