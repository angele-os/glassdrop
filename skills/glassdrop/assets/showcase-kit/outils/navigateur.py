"""Chrome sans fenêtre, pour les outils. Il faut playwright (pip) et un Chrome ou Chromium sur la machine.
Une page n'est jamais ouverte en file:// : elle est servie depuis son dossier, sur cette machine seulement, et ne peut joindre rien d'autre.
Trois verrous indépendants : un proxy qui n'existe pas (chrome), l'interception de chaque requête et de chaque connexion (contexte), les appels directs retirés de la page."""
import glob, http.server, ipaddress, os, pathlib, re, shutil, socket, sys, threading, urllib.parse
SANS_APPEL = "for (const n of ['RTCPeerConnection', 'webkitRTCPeerConnection', 'WebTransport']) { try { delete window[n]; } catch { /* absent */ } }"
def contexte(b, site=None, **reglages):
    """un contexte de navigation fermé : tout ce qui ne va pas vers « site » est coupé ; ni téléchargement, ni service worker. contexte.coupees : ce qui a été refusé.
    site=None : ouvert, seulement avec l'accord explicite de la personne (--allow-network)"""
    c = b.new_context(accept_downloads=False, service_workers='block', **reglages); c.coupees = []; c.set_default_timeout(60000)
    if site:
        u = urllib.parse.urlsplit(site); ici = f'{u.scheme}://{u.netloc}/'
        def porte(r):
            if r.request.url.startswith((ici, 'data:', 'blob:')): r.continue_()
            else: c.coupees.append(r.request.url.split('?')[0][:120]); r.abort()
        c.add_init_script(SANS_APPEL); c.route('**/*', porte); c.route_web_socket(re.compile('.*'), lambda s: c.coupees.append(s.url.split('?')[0][:120]))   # sans connect_to_server, une connexion reste muette
    return c
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = {'.html', '.css', '.js', '.mjs', '.json', '.svg', '.webp', '.png', '.jpg', '.jpeg', '.avif', '.gif', '.ico', '.woff', '.woff2', '.mp4', '.webm', '.pdf', '.xml', '.webmanifest'}
def publique(ip):
    """une adresse d'internet : ni cette machine, ni le réseau autour, ni l'une d'elles écrite dans la nouvelle forme"""
    if ip.version == 6:
        dedans = ip.ipv4_mapped or (ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF) if ip in ipaddress.ip_network('64:ff9b::/96') else None)
        if dedans: return publique(dedans)
        if ip.sixtofour or ip.teredo or ip.is_site_local: return False
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_unspecified)
def verifier_adresse(u, privee=False):
    """la seule adresse IP que Chrome utilisera pour ce site, vérifiée avant de l'ouvrir : un nom peut mener à ta box, ou changer entre deux demandes"""
    nom, port = (u.hostname or '').lower(), u.port or (443 if u.scheme == 'https' else 80)
    if not re.fullmatch(r'[a-z0-9._-]{1,253}|[0-9a-f:.]{2,45}', nom): raise SystemExit('✗ ce nom de site est refusé (avec des accents : donner sa forme xn--)')
    ici = nom == 'localhost' or nom.endswith('.localhost')
    try: ips = [ipaddress.ip_address(nom)]; ici = ips[0].is_loopback
    except ValueError:
        try: reponses = ['127.0.0.1', '::1'] if ici else [a[4][0] for a in socket.getaddrinfo(nom, port, type=socket.SOCK_STREAM)]
        except (OSError, UnicodeError): raise SystemExit(f'✗ aucune adresse trouvée pour {nom}') from None
        ips = list(dict.fromkeys(ipaddress.ip_address(a.split('%')[0]) for a in reponses))
    jamais = [i for i in ips if i.is_link_local or i.is_multicast or i.is_unspecified]
    if jamais or not (ici or privee or all(map(publique, ips))):
        raise SystemExit(f'✗ {nom} mène à cette machine ou à un réseau privé, pas à internet : la page pourrait joindre tes propres appareils.' + ('' if jamais else ' Si cette machine est à toi et la page de confiance : --adresse-privee.'))
    for i in ips:   # un site ne répond parfois que sur une de ses adresses
        try: socket.create_connection((str(i), port), timeout=4).close(); return i
        except OSError: continue
    return ips[0]
def chrome(p, site=None, privee=False):
    """site : la seule adresse que la page peut joindre (None : aucune limite, pour une page de confiance, avec --allow-network) ; privee : accepter un site du réseau de la personne"""
    args = ['--disable-background-networking', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']; plus = {}
    bac = not (hasattr(os, 'geteuid') and os.geteuid() == 0)
    if not bac and os.environ.get('SANS_BAC_A_SABLE') != 'oui':
        raise SystemExit('En root, Chrome démarre sans bac à sable : une page piégée pourrait agir sur cette machine. Relancer sans root, ou, dans un conteneur jetable : SANS_BAC_A_SABLE=oui python3 ...')
    if site:
        u = urllib.parse.urlsplit(site); ports = [u.port] if u.port else [80, 443]; ip = verifier_adresse(u, privee)
        nom, fixe = (f'[{x}]' if ':' in x else x for x in (u.hostname, str(ip)))
        regle = f'EXCLUDE {nom}' if nom == fixe else f'MAP {nom} {fixe}'   # Chrome ne redemande jamais où mène ce nom
        args += ['--force-webrtc-ip-handling-policy=disable_non_proxied_udp', '--webrtc-ip-handling-policy=disable_non_proxied_udp',   # selon le navigateur, une seule des deux est lue
                 f'--host-resolver-rules={regle} , MAP * ~NOTFOUND']
        plus['proxy'] = {'server': 'http://127.0.0.1:9', 'bypass': ','.join(['<-loopback>', *(f'{nom}:{x}' for x in ports)])}
    derniere = None
    for c in [None] + [shutil.which(n) for n in ('google-chrome', 'chromium', 'chromium-browser')] + ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'] + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome'):
        if c is None or os.path.exists(c):
            try: return p.chromium.launch(args=args, chromium_sandbox=bac, **plus, **({'executable_path': c} if c else {}))
            except Exception as e: derniere = e
    if 'sandbox' in str(derniere).lower(): raise SystemExit('Ce Linux refuse le bac à sable de Chrome : utiliser une autre machine ou un conteneur.')
    raise SystemExit('Aucun Chrome trouvé : « playwright install chromium », ou installer Google Chrome.')
def servir(dossier):
    """sert les fichiers d'un site sur un port libre de cette machine ; renvoie l'adresse. Ni liste, ni fichier caché, ni .txt ou .py (interdits.txt), ni lien qui sort du dossier"""
    racine = pathlib.Path(dossier).resolve()
    class Muet(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=str(racine), **k)
        def log_message(s, *a): pass
        def do_GET(s):
            if s.path != '/_vide': return super().do_GET()   # page blanche, où images.py dessine
            s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.end_headers(); s.wfile.write(b'<!doctype html><title>.</title>')
        def send_head(s):
            try:
                if not set('\\:') & set(urllib.parse.unquote(s.path.split('?')[0])) and s.permis(): return super().send_head()   # ces deux signes changent de sens dans un chemin de Windows
            except (OSError, ValueError): pass   # un nom réservé par Windows, comme con
            s.send_error(404)
        def permis(s):
            f = pathlib.Path(s.translate_path(s.path)); f = f / 'index.html' if f.is_dir() else f; vrai = f.resolve()
            bon = s.headers.get('Host') == f'127.0.0.1:{s.server.server_port}' and vrai.is_file() and racine in vrai.parents
            return bon and vrai.suffix.lower() in WEB and not any(x.startswith('.') for x in vrai.relative_to(racine).parts)
    h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Muet); threading.Thread(target=h.serve_forever, daemon=True).start(); return f'http://127.0.0.1:{h.server_port}/'
