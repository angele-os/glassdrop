"""Images du site. Tout est réécrit sans métadonnées (ni position GPS, ni appareil, ni logiciel).
  python3 outils/images.py icones                                  favicon, icône iPhone, image de partage : à refaire si le titre, « metier » ou le domaine changent
  python3 outils/images.py ecran [image | "#haut,#bas"]             écran de démarrage de l'ordinateur 3D : une image à toi, ou un dégradé avec l'emblème
  python3 outils/images.py fenetre <page.html> <nom> [largeurxhauteur]   capture nette (x2) d'une page de cette machine -> captures/<nom>.webp, sans aucun réseau
  python3 outils/images.py fenetre <https://...> <nom> --son-site        un site en ligne, qui ne joint que sa propre adresse (ses polices ou images venues d'ailleurs manquent)
                                                                          --adresse-privee : si ce site est sur ton propre réseau (sinon, refusé)
  python3 outils/images.py fenetre <https://...> <nom> --allow-network   un site en ligne qui peut tout joindre, ton réseau compris : seulement une page de confiance
  python3 outils/images.py photo <image> <nom> [largeur max]        photo -> captures/<nom>.webp
  python3 outils/images.py objet <image détourée, fond transparent> <nom> [hauteur max]   rogne au plus près de l'objet -> captures/<nom>.webp
--remplacer : écrase une capture qui existe déjà. Sans lui, rien n'est écrasé.   --executer-contenu : voir build.py"""
import io, json, os, re, subprocess, sys, urllib.parse
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from navigateur import K, chrome, contexte, servir
sys.path.insert(0, K)
from outils import surete as sur
from outils.teinte import goutte as verser, nuancer
OPTIONS = {'--son-site', '--adresse-privee', '--allow-network', '--reseau', '--remplacer', '--executer-contenu'}; REMPLACER = '--remplacer' in sys.argv; SON_SITE = '--son-site' in sys.argv; RESEAU = bool({'--allow-network', '--reseau'} & set(sys.argv)) and not SON_SITE   # les deux ensemble : le plus prudent
def ecrire(im, rel, q=86, remplacer=False):   # une image neuve, sans rien de l'originale que ses pixels
    n = Image.new(im.mode, im.size); n.paste(im); o = io.BytesIO(); n.save(o, 'WEBP' if rel.endswith('.webp') else 'PNG', **(dict(quality=q, method=6) if rel.endswith('.webp') else dict(optimize=True)))
    sur.ecrire(K, rel, o.getvalue(), remplacer or REMPLACER); print(rel, n.size, f'{len(o.getvalue()) / 1000:.0f} ko')
def noter(quoi, v):   # build.py s'en sert pour refuser les icônes ou l'écran d'un autre site
    d = json.loads(sur.texte(K, 'images.json')) if os.path.isfile(f'{K}/images.json') else {}; d[quoi] = v; sur.ecrire(K, 'images.json', json.dumps(d, ensure_ascii=False), remplacer=True)
def ouvrir(f):   # une image choisie par la personne, n'importe où sur sa machine ; les réglages d'entrée sont ceux de surete.py
    d, n = os.path.split(os.path.abspath(f)); return ImageOps.exif_transpose(sur.image(sur.lire(d, n, sur.IMAGES, 100 * sur.MO), n))
def entier(v, bas, haut):
    if not re.fullmatch(r'\d{1,5}', str(v)) or not bas <= int(v) <= haut: raise sur.Refus(f'taille refusée « {sur.montrer(v)} » : entre {bas} et {haut}')
    return int(v)
def emblemes():
    if not os.path.isfile(f'{K}/titre.json') or json.loads(sur.texte(K, 'titre.json'))['nom'] != C.SITE['nom']: subprocess.run([sys.executable, f'{K}/outils/titre.py', C.SITE['nom']], check=True, timeout=300)
    n = json.loads(sur.texte(K, 'titre.json')); c = n['creux']; return n, c, n['mots'][c['mot']][c['i']]
r = lambda v: format(round(v, 1), 'g')
def goutte(c, base):
    encre = N('#3A3C40')
    l, h = c['l'] * c['k'], c['h'] * c['k']
    return f'<clipPath id="c"><path d="{c["d"]}"/></clipPath><path d="{c["d"]}" fill="{encre}" stroke="{encre}" stroke-width="2.5"/><image clip-path="url(#c)" href="{base}img/goutte.webp" x="{r(c["x"] + c["l"] / 2 - l / 2)}" y="{r(c["y"] + c["h"] / 2 - h / 2)}" width="{r(l)}" height="{r(h)}" preserveAspectRatio="none"/>'
def photographier(taches):
    """[(html, largeur, hauteur, échelle, sortie)] ; les pages sont servies depuis le kit : police et images se chargent"""
    from playwright.sync_api import sync_playwright
    base = servir(K); sorties = []
    with sync_playwright() as p:
        b = chrome(p, base)
        for fab, l, h, e, sortie in taches:
            c = contexte(b, base, viewport={'width': l, 'height': h}, device_scale_factor=e); pg = c.new_page(); pg.goto(base + '_vide'); pg.set_content(fab(base), wait_until='networkidle'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(250)
            ecrire(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'), sortie, remplacer=True); c.close()
        b.close()
POLICE = '@font-face{font-family:I;src:url(%sfonts/inter.woff2);font-weight:400 700}body{margin:0;font-family:I;overflow:hidden;position:relative}'
def carre(o, m): cx, cy = (o['x0'] + o['x1']) / 2, (o['y0'] + o['y1']) / 2; m *= max(o['y1'] - o['y0'], o['x1'] - o['x0']); return f'{r(cx - m / 2)} {r(cy - m / 2)} {r(m)} {r(m)}'
def icones():
    import html
    verser(K, VERRE); n, c, o = emblemes(); un = lambda v: html.escape(v if isinstance(v, str) else v[0])
    sur.ecrire(K, 'favicon.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{carre(o, 1.02)}"><style>.a{{fill:#1d1d1f}}@media(prefers-color-scheme:dark){{.a{{fill:#f5f5f7}}}}</style>'
        f'<radialGradient id="g" cx=".56" cy=".82" r=".95"><stop offset="0" stop-color="{N("#E4E6EA")}"/><stop offset=".42" stop-color="{N("#9B9EA5")}"/><stop offset="1" stop-color="{N("#55585F")}"/></radialGradient>'
        f'<path class="a" d="{o["d"]}"/><path fill="url(#g)" d="{c["d"]}"/></svg>', remplacer=True); print('favicon.svg')
    iphone = lambda b: f'<body style="margin:0;background:#fff"><svg width="180" height="180" viewBox="{carre(o, 1.52)}"><path fill="#1d1d1f" d="{o["d"]}"/>{goutte(c, b)}</svg>'
    x, g, pos = 0, '', []
    for m in n['mots']: pos.append(x - m[0]['x0']); x += max(l['x1'] for l in m) - m[0]['x0'] + n['espace'] + 20
    fin = x - n['espace'] - 20; haut = min(l['y0'] for m in n['mots'] for l in m) - 14; bas = max(l['y1'] for m in n['mots'] for l in m) + 12; e = min(1056 / fin, 300 / (bas - haut)); pied = 126 + (bas - haut) * e
    def partage(b):
        g = ''.join(f'<g transform="translate({r(dx)} 0)">' + ''.join(f'<path d="{l["d"]}"/>' for l in m) + (goutte(c, b) if i == c['mot'] else '') + '</g>' for i, (dx, m) in enumerate(zip(pos, n['mots'])))
        return (f'<style>{POLICE % b}p{{position:absolute;left:72px;margin:0}}</style><svg style="position:absolute;left:72px;top:126px" width="{r(fin * e)}" height="{r((bas - haut) * e)}" viewBox="0 {r(haut)} {r(fin)} {r(bas - haut)}" fill="#1d1d1f">{g}</svg>'
                f'<p style="top:{r(pied + 30)}px;width:1056px;font:500 42px/1.2 I;letter-spacing:-.035em;color:#6e6e73;text-wrap:balance">{un(C.T["metier"])}</p><p style="top:548px;font:600 24px I;letter-spacing:-.02em;color:#1d1d1f">{C.SITE["domaine"].split("//")[-1].strip("/")}</p>')
    photographier([(iphone, 180, 180, 1, 'img/apple-touch-icon.png'), (partage, 1200, 630, 1, 'img/apercu.png')]); noter('icones', [C.SITE['nom'], VERRE, C.SITE['domaine'], C.T['metier'] if isinstance(C.T['metier'], str) else C.T['metier'][0]])
def ecran(quoi='#F4F5F7,#AEB4BD'):
    s = 'captures/pc-demarrage.webp'
    if os.path.isfile(quoi): ecrire(ImageOps.fit(ouvrir(quoi).convert('RGB'), (1024, 578), Image.LANCZOS), s, remplacer=True); noter('ecran', [C.SITE['nom'], VERRE]); return
    if not re.fullmatch(r'#[0-9A-Fa-f]{6},#[0-9A-Fa-f]{6}', quoi): raise sur.Refus('ecran : une image, ou deux couleurs comme "#F4F5F7,#AEB4BD"')
    verser(K, VERRE); h, b = quoi.split(','); n, c, o = emblemes()
    photographier([(lambda u: f'<body style="margin:0;height:578px;display:grid;place-items:center;background:radial-gradient(90% 120% at 50% 8%,{h},{b})"><svg width="150" height="150" viewBox="{carre(o, 1.02)}"><path fill="#1d1d1f" d="{o["d"]}"/>{goutte(c, u)}</svg>', 1024, 578, 1, s)]); noter('ecran', [C.SITE['nom'], VERRE])
def fenetre(page, nom, taille='1440x900'):
    rel = f'captures/{sur.nom_simple(nom)}.webp'
    if os.path.lexists(sur.chemin(K, rel)) and not REMPLACER: raise sur.Refus(f'{rel} existe déjà : choisir un autre nom, ou ajouter --remplacer')
    from playwright.sync_api import Error as ErreurDePage, sync_playwright
    if not re.fullmatch(r'\d{2,4}x\d{2,4}', taille): raise sur.Refus(f'taille refusée « {sur.montrer(taille)} » : comme 1440x900')
    l, h = (entier(v, 50, 4000) for v in taille.split('x'))
    if re.match(r'https?://', page):
        if not (RESEAU or SON_SITE): raise sur.Refus("un site en ligne demande ton accord : --son-site (il ne joint que sa propre adresse), ou --allow-network (il peut tout joindre : seulement une page de confiance)")
        adresse = site = page
    elif '://' in page: raise sur.Refus('adresse refusée : https://, ou un fichier .html de cette machine')
    else: d, f = os.path.split(os.path.abspath(page)); sur.lire(d, f, {'.html', '.htm'}); site = servir(d); adresse = site + urllib.parse.quote(f)
    with sync_playwright() as p:
        b = chrome(p, None if RESEAU else site, '--adresse-privee' in sys.argv); c = contexte(b, None if RESEAU else site, viewport={'width': l, 'height': h}, device_scale_factor=2); pg = c.new_page()
        try: pg.goto(adresse, wait_until='networkidle'); pg.wait_for_timeout(600); vue = pg.screenshot()
        except ErreurDePage: raise sur.Refus('la page n\'a pas pu être photographiée : elle ne répond pas, ne finit jamais, ou renvoie vers une autre adresse') from None
        finally: b.close()
    if c.coupees: print(f'{len(c.coupees)} demande(s) vers l\'extérieur coupée(s)')
    im = Image.open(io.BytesIO(vue)).convert('RGB'); ecrire(im.resize((min(2000, im.width), round(im.height * min(2000, im.width) / im.width)), Image.LANCZOS), rel)
def photo(f, nom, large='2000'):
    rel = f'captures/{sur.nom_simple(nom)}.webp'; im = ouvrir(f).convert('RGB'); im.thumbnail((entier(large, 16, 6000), 4000), Image.LANCZOS); ecrire(im, rel)
def objet(f, nom, haut='1500'):
    rel = f'captures/{sur.nom_simple(nom)}.webp'; im = ouvrir(f).convert('RGBA'); a = im.getchannel('A')
    if a.getextrema()[0] > 250: raise sur.Refus('cette image n’a pas de fond transparent : la détourer d’abord')
    cadre = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    if not cadre: raise sur.Refus('cette image est entièrement transparente')
    im = im.crop(cadre); im.thumbnail((2400, entier(haut, 16, 6000)), Image.LANCZOS); ecrire(im, rel, 88)
if __name__ == '__main__':
    mots = [a for a in sys.argv[1:] if a not in OPTIONS]; faire = dict(icones=icones, ecran=ecran, fenetre=fenetre, photo=photo, objet=objet); sur.minuterie(600)
    if not mots or mots[0] not in faire or any(m.startswith('--') for m in mots): sys.exit(__doc__)
    try: C = sur.charger('contenu', '--executer-contenu' in sys.argv); sur.schema(C); VERRE = C.SITE.get('verre'); N = lambda h: nuancer(h, VERRE); faire[mots[0]](*mots[1:])
    except sur.Refus as e: sys.exit(f'✗ {e}')
    except TypeError as e: sys.exit(__doc__ if 'argument' in str(e) else f'✗ {e}')
