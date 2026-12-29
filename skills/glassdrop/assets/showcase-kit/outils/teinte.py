"""Teinte du verre. Chaque gris garde sa clarté et ne prend que la nuance demandée : les contrastes du design, déjà vérifiés, ne bougent pas."""
import io, math, re
from PIL import Image
from outils import surete as sur
def _lin(v): return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
def _gam(v): return 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
def oklab(h):
    r, g, b = (_lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)); c = lambda x: math.copysign(abs(x) ** (1 / 3), x)
    l, m, s = c(.4122214708 * r + .5363325363 * g + .0514459929 * b), c(.2119034982 * r + .6806995451 * g + .1073969566 * b), c(.0883024619 * r + .2817188376 * g + .6299787005 * b)
    return .2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s
def rvb(L, a, b):
    l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3
    return 4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s
def nuancer(gris, teinte):
    """un gris '#rrggbb' -> la même clarté, dans la nuance de la teinte"""
    if not teinte: return gris
    L = oklab(gris)[0]; _, a, b = oklab(teinte); C = math.hypot(a, b); k = min(1, L / .32) * min(1, max(0, (1 - L) / .22)); f = k * min(C, .15) / C if C > .004 else 0
    while f > .001 and not all(-.0005 <= v <= 1.0005 for v in rvb(L, a * f, b * f)): f *= .96   # reste dans les couleurs affichables
    return '#' + ''.join(f'{round(255 * _gam(min(1, max(0, v)))):02X}' for v in rvb(L, a * f, b * f))
def nuancer_css(s, teinte): return re.sub(r'(--graphite(?:-fin)?: )([^;]+)', lambda m: m.group(1) + re.sub(r'#[0-9A-Fa-f]{6}', lambda h: nuancer(h.group(0), teinte), m.group(2)), s)
def goutte(K, teinte):
    """img/goutte.webp : la goutte de verre fumé d'origine, ou la même dans la teinte du sujet"""
    im = sur.image(sur.lire(K, 'outils/goutte_fume.webp'), 'goutte_fume.webp').convert('RGB')
    if teinte:
        t = [nuancer(f'#{v:02X}{v:02X}{v:02X}', teinte) for v in range(256)]; g = im.convert('L'); im = Image.merge('RGB', [g.point([int(h[i:i + 2], 16) for h in t]) for i in (1, 3, 5)])
    o = io.BytesIO(); im.save(o, 'WEBP', quality=90, method=6); sur.ecrire(K, 'img/goutte.webp', o.getvalue(), remplacer=True)
