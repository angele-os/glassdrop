"""Contrôle du site construit, dans un vrai Chrome. Écrit une planche par format d'écran dans verif/ (à REGARDER : aucun test ne voit un mauvais cadrage).
usage : python3 outils/verifier.py [dossier du site] [--formats 1440x900,390x844] [--langue en] [--vite]
Contrôles : débordements, cibles trop petites, console, requêtes vers l'extérieur, politique de sécurité, chaque fiche, clavier, langues, sans script, mouvement réduit,
fichier manquant, et axe-core si on lui donne son chemin (AXE=/chemin/axe.min.js). Code de sortie 1 s'il y a un problème."""
import io, os, sys
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from navigateur import K, chrome, contexte, servir
import surete as sur
a = sys.argv[1:]; opt = lambda n, d: a[a.index(n) + 1] if n in a else d
R = a[0] if a and not a[0].startswith('--') else f'{K}/public'; URL = servir(os.path.abspath(R)); PB = []; S = f'{K}/verif'
if sur.est_lien(S): sys.exit('✗ verif/ est un lien : le supprimer')
os.makedirs(S, exist_ok=True); sur.minuterie(1800)
FORMATS = opt('--formats', '1440x900,390x844' if '--vite' in a else '1440x900,2560x1300,1180x820,820x1180,390x844,844x390,320x640')
# sans carte graphique, un visiteur aurait la version en images : ici on force la vraie 3D pour la voir
GPU = "(function(){var g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,o){if(o)delete o.failIfMajorPerformanceCaveat;return g.call(this,t,o)}}())"
CSP = "window.__csp=[];document.addEventListener('securitypolicyviolation',function(e){window.__csp.push(e.violatedDirective+' '+e.blockedURI)})"
def pb(m): PB.append(m); print('  ✗', m)
def page(b, l, h, **k):
    tel = min(l, h) < 600; c = contexte(b, URL, viewport={'width': l, 'height': h}, **{**(dict(device_scale_factor=1.5, has_touch=True, is_mobile=True) if tel else {}), **k}); p = c.new_page(); p.msgs = []; p.dehors = []
    p.on('pageerror', lambda e: p.msgs.append('erreur ' + str(e)[:200])); p.on('console', lambda m: p.msgs.append(m.type + ' ' + m.text[:200]) if m.type in ('error', 'warning') and 'ReadPixels' not in m.text else None)
    p.on('request', lambda r: None if r.url.startswith((URL, 'data:', 'blob:')) else p.dehors.append(r.url))
    if k.get('java_script_enabled', True): p.add_init_script(GPU); p.add_init_script(CSP)
    return p
def attendre(p, js, ms=25000):   # la politique de sécurité interdit wait_for_function : on interroge
    while ms > 0 and not p.evaluate(js): p.wait_for_timeout(250); ms -= 250
    return ms > 0
def aller(p, js, ms): p.evaluate("()=>{const a=document.querySelector('#passage'),e=document.querySelector('#ecran'),T=a?a.getBoundingClientRect().top+scrollY:0,D=a?a.offsetHeight-e.offsetHeight:0,y=s=>document.querySelector(s).getBoundingClientRect().top+scrollY;scrollTo({top:" + js + ",behavior:'instant'})}"); p.wait_for_timeout(ms)
MESURE = """()=>{const r=[],W=innerWidth;if(document.documentElement.scrollWidth>W)r.push('la page déborde de '+(document.documentElement.scrollWidth-W)+' px');
 const vis=e=>{const b=e.getBoundingClientRect(),s=getComputedStyle(e);return b.width>1&&b.height>1&&s.visibility!=='hidden'&&+s.opacity>.05&&b.bottom>0&&b.top<innerHeight&&!e.closest('.fiche,.evitement,.carte:not(.est-active),.ecran:not(.est-dedans) .page,[aria-hidden=true]')};
 for(const e of document.querySelectorAll('.moment-phrase,.moment-texte,.titre,.manifeste,.metier,.machine-titre,.contact-titre,.contact-texte,.courriel a,.btn,.colonne li,.etapes li>*,.carte-titre,.carte-accroche,.commandes>*,.capsule')){if(!vis(e))continue;const b=e.getBoundingClientRect();if(b.left<-1||b.right>W+1)r.push('hors champ : '+(e.className||e.tagName)+' '+Math.round(b.left)+'..'+Math.round(b.right))}
 for(const e of document.querySelectorAll('button,a')){if(!vis(e))continue;const b=e.getBoundingClientRect();if(b.width<24||b.height<24)r.push('cible trop petite '+Math.round(b.width)+'x'+Math.round(b.height)+' : '+(e.id||e.textContent.trim().slice(0,24)))}
 return r}"""
with sync_playwright() as pw:
    b = chrome(pw, URL)
    for f in FORMATS.split(','):   # ---------- une planche par format
        L, H = map(int, f.split('x')); p = page(b, L, H)
        if opt('--langue', ''): p.add_init_script(f"try{{localStorage.setItem('lang','{opt('--langue', '')}')}}catch(e){{}}")
        p.goto(URL); p.wait_for_timeout(2300); a_pc = p.evaluate("!!document.querySelector('#passage')"); trois = a_pc and attendre(p, "document.querySelector('#passage').classList.contains('en-3d')")
        if a_pc and not trois: pb(f'{f} : la 3D ne démarre pas')
        vues = [('accueil', '0', 300), ('phrase', "document.querySelector('#accueil').offsetHeight-2*document.querySelector('#scene').offsetHeight-20", 1300)] + [('moment', "y('#moment')-10", 2600)] * p.evaluate("!!document.querySelector('#moment')")
        vues += [(f'pc {q}', f'T+D*{q}', 2300) for q in (.01, .2, .38, .5, .76)] if a_pc else []
        n = p.evaluate("document.querySelectorAll('.carte').length"); vues += [('cartes', "T+D" if a_pc else "y('#selection')", 1600)] + [(f'carte {i + 1}', None, 1700) for i in range(1, n)]
        vues += [(s, f"y('#t-{s}')-innerHeight*.16", 1300) for s in ('reperes', 'parcours') if p.evaluate(f"!!document.querySelector('#{s}')")] + [('contact', 'document.documentElement.scrollHeight', 1500)]
        ims, notes, h = [], set(), 420
        for nom, js, ms in vues:
            if js is None: p.evaluate("()=>document.querySelector('#carSuiv').click()"); p.wait_for_timeout(ms)
            else: aller(p, js, ms)
            notes |= {f'{nom} : {x}' for x in p.evaluate(MESURE)}; ims.append(Image.open(io.BytesIO(p.screenshot(type='jpeg', quality=88))).convert('RGB').resize((round(h * L / H), h), Image.LANCZOS))
        w = ims[0].width; col = min(len(ims), max(1, 2000 // (w + 8))); P = Image.new('RGB', (col * (w + 8) + 8, -(-len(ims) // col) * (h + 8) + 8), (255, 0, 255))
        for i, im in enumerate(ims): P.paste(im, (8 + i % col * (w + 8), 8 + i // col * (h + 8)))
        P.save(f'{S}/{f}{"_" + opt("--langue", "") if opt("--langue", "") else ""}.jpg', quality=90); csp = p.evaluate('window.__csp')
        print(f'{f} : {len(ims)} vues, 3D {"oui" if trois else "sans objet" if not a_pc else "NON"}')
        for m in sorted(notes) + p.msgs + [f'requête extérieure {u}' for u in p.dehors] + [f'politique de sécurité : {c}' for c in csp]: pb(f'{f} : {m}')
        p.context.close()
    # ---------- fiches, clavier, langues, accessibilité
    for l, h in ((1440, 900), (390, 844)):
        p = page(b, l, h); p.goto(URL); p.wait_for_timeout(1500); axe = os.environ.get('AXE'); N = p.evaluate("document.querySelectorAll('.carte').length"); langs = p.evaluate("Object.keys(window.I18N)")
        def auditer(ou):
            if not axe: return
            for v in p.evaluate("async()=>(await axe.run({runOnly:['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v=>v.id+' : '+v.nodes.slice(0,2).map(n=>n.target.join(' ')).join(' | '))"): pb(f'axe {l} {ou} : {v}')
        if axe:
            q = page(b, l, h, bypass_csp=True); q.goto(URL); q.wait_for_timeout(1500); q.evaluate(open(axe, encoding='utf-8').read()); p.context.close(); p = q
        for g in langs:
            if len(langs) > 1: p.evaluate(f"()=>document.querySelector('.langues [data-lang={g}]').click()"); p.wait_for_timeout(600)
            if p.evaluate("document.documentElement.lang") != g: pb(f'{l} : la langue {g} ne s’applique pas')
            vides = p.evaluate("[...document.querySelectorAll('[data-i18n]')].filter(e=>!e.textContent.trim()).map(e=>e.dataset.i18n)")
            if vides: pb(f'{l} {g} : textes vides {vides}')
            auditer(f'{g} accueil'); p.evaluate("()=>{const e=window.SITE.etat.arrivee;scrollTo({top:e?e():document.querySelector('#selection').getBoundingClientRect().top+scrollY,behavior:'instant'})}"); p.wait_for_timeout(1500)
            for i in range(N):
                p.evaluate("i=>document.querySelectorAll('.point')[i].click()", i); p.wait_for_timeout(1300); p.evaluate("i=>document.querySelectorAll('.carte-plus')[i].click()", i)
                if not attendre(p, "document.querySelector('#fiche').open", 3000): pb(f'{l} {g} : la fiche {i + 1} ne s’ouvre pas'); continue
                p.wait_for_timeout(1000)
                if p.evaluate("(()=>{const f=document.querySelector('#fiche');return f.scrollWidth>f.clientWidth+1})()"): pb(f'{l} {g} : la fiche {i + 1} déborde')
                if g == langs[0]: p.screenshot(path=f'{S}/fiche{i + 1}_{l}.jpg', type='jpeg', quality=85)
                auditer(f'{g} fiche {i + 1}'); p.keyboard.press('Escape')
                if not attendre(p, "!document.querySelector('#fiche').open", 3000): pb(f'{l} {g} : Échap ne ferme pas la fiche {i + 1}')
                p.wait_for_timeout(700)
        if p.msgs: pb(f'{l} : console {p.msgs}')
        print(f'{l}x{h} : {N} fiches, langues {langs}, {"axe-core passé" if axe else "axe-core non fourni"}'); p.context.close()
    # ---------- situations dégradées : la page doit rester complète
    for nom, prep, k in (('sans script', None, dict(java_script_enabled=False)), ('mouvement réduit', None, dict(reduced_motion='reduce')), ('main.js manquant', 'main.js', {}), ('carrousel.js manquant', 'carrousel.js', {})):
        p = page(b, 1440, 900, **k)
        if prep: p.route(lambda u, prep=prep: f'/{prep}' in u, lambda r: r.abort())
        p.goto(URL); p.wait_for_timeout(1500)
        if nom == 'sans script':
            for _ in range(14): p.mouse.wheel(0, 700); p.wait_for_timeout(120)
        p.screenshot(path=f'{S}/degrade_{nom.replace(" ", "_")}.jpg', type='jpeg', quality=70, full_page=nom == 'sans script')
        vu = p.locator('.manifeste').is_visible() and p.locator('.carte-titre').first.is_visible() and p.locator('.contact-titre').is_visible()
        if not vu: pb(f'{nom} : du contenu manque')
        print(f'{nom} : {"page complète" if vu else "INCOMPLÈTE"}'); p.context.close()
    b.close()
print(f'\n{len(PB)} problème(s). Planches dans {S} : les ouvrir et les regarder.'); sys.exit(1 if PB else 0)
