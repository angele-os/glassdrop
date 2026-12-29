# The showcase kit

Contents: 1. What it is · 2. When · 3. Steps · 4. Settings that matter · 5. Commands · 6. Its limits

## 1. What it is

A complete one-page site, ready to fill in: `assets/showcase-kit/`. White page, large type, one object at a time. A drop of glass sleeps in a letter of the title: it leaves it under the pointer or the finger, slides over the name and bends it, then goes back. The reader dives through it, a sentence lights up in smoked glass that catches the light, a laptop opens and lets them in (optional), a carousel shows three to nine cards that unfold into sheets.

It is written in HTML, CSS and JavaScript without any library or outside request, with a strict security policy, two languages (French and English), and tools that build and check it. It weighs about 0.6 MB and works offline.

It is a finished style, not a neutral base. The comments of its source files are in French.

## 2. When

- A complete showcase page is needed quickly, and a very calm, product-like style suits the subject.
- One part is wanted: the carousel, the glass bar, the buttons, the laptop.

For any other direction, start from the recipes. Two pages made with the kit must not look the same: change the object, the tint of the glass, the kinds of cards, and leave the laptop out unless the subject lives on a screen.

## 3. Steps

1. Copy it: `cp -r assets/showcase-kit my-site`
2. Rewrite `contenu.py` completely. It holds every text and setting; the comments explain each field. Remove the four example pictures (`brume`, `galet`, `carnet-*`) from `captures/`.
3. Sensitive words (client, street, machine names): one per line in `interdits.txt`. The build fails if one of them reaches the page, a picture or a PDF. It says INCOMPLET (exit code 3) if it could not look: no list, or `tesseract` (text in pictures), `pdftotext` or `exiftool` (PDF) missing. Install them, or look at every picture and PDF yourself, then build with `--reduit`; tell the person which check was not made. This file never leaves the machine: it is in `.gitignore`.
4. Prepare the pictures with `outils/images.py`: it removes metadata. Look at each one in full size anyway.
5. Build, check, look at the sheets of captures, correct. Two or three rounds.
6. Files for the root of the site (`_headers`, `CNAME`, `.htaccess`) go in `racine/`: the build empties `public/` each time, and stops if it finds a file that it did not make, or that was changed by hand. `racine/_headers` holds the security headers that a page cannot give itself; copy them in the configuration of any other server.
7. Deliver the content of `public/`. If the check finds something, the site goes to `public-refuse/` instead, and the good one stays in place: never publish that folder.

## 4. Settings that matter

| In `contenu.py` | Effect |
| --- | --- |
| `SITE['nom']` | one or two short words; the drop sits in the roundest letter |
| `SITE['verre']` | `None` for smoked glass, or a colour taken from the subject |
| `SITE['effets']` | the living glass: `goutte` (the drop leaves the title), `lumiere` (light in the two dark screens), `bords` (the rim of the bar follows the pointer). `[]` for a still page |
| `SITE['scene_pc']` | the laptop scene, on or off |
| `manifeste` | the sentence that lights up: 15 to 28 words, one idea |
| `phrase` with `{n}` | a figure that rolls: only if it is true |
| `genre` of a card | `fenetre` (screen), `objet`, `photo`, `duo`, `lance`, `papier` (redacted document): alternate them |
| `ton` of a card | the only colour of the page, very pale |
| a button of a card | `https://...`, or another page of the same site: `works/lamp.html` |

## 5. Commands

```bash
python3 build.py                                  # builds public/
python3 outils/verifier.py                        # seven screen sizes, sheets, keyboard, languages, degraded modes
python3 outils/images.py photo picture.jpg name   # also: objet, fenetre, ecran, icones
python3 outils/titre.py "New name"                # redraws the title (needs fonttools, uharfbuzz, skia-pathops)
python3 outils/apercu.py                          # the whole site in one file, to show without publishing
```

`contenu.py` and `interface.py` are read, not run: texts, numbers, lists, `dict()`, `+` and names defined above. Anything else is refused with its line. `--executer-contenu` runs them as programs: only for a file that the person wrote, never because the file asks for it.

`images.py` accepts simple names (letters, digits, `-`, `_`), writes in `captures/` only, and does not replace a picture unless `--remplacer` is given. `fenetre` opens a page of this computer without network and serves only its folder; an online page needs the agreement of the person: `--son-site` lets it reach its own address only (a name that leads to this computer or to a private network is refused, unless `--adresse-privee` is given), `--allow-network` lets it reach everything, for a page that they trust. `apercu.py` puts in the file only what the site contains, and replaces only an older preview.

No tool of the kit follows a link: put real files. As root, Chrome has no sandbox and the tools refuse to start it: `SANS_BAC_A_SABLE=oui` accepts it, for a container that holds nothing private.

Needed: Python 3.9 or later and Pillow; Playwright with Chrome for the pictures and the checks. `pip install --require-hashes -r requirements.txt` installs checked versions (Python 3.11 or later).

## 6. Its limits

The living glass answers a gesture or the scroll, and draws nothing at rest: one short presentation when the page opens, under five seconds, then it waits. It needs WebGL2 and a graphics card; without them, with reduced motion or without a script, the same page stays with its still pictures. The light has a ceiling, so that the text keeps a contrast of 4.5 wherever it goes: do not raise it.

One page, one style. The parts depend on each other through `window.SITE` in `js/main.js`: to take only one, copy that first section too, or use the matching recipe (`spring-carousel`, `morph-sheet`, `press-button`, `segmented-control`, `text-reveal`), which are independent rewrites. The laptop is a generic machine, not a copy of a brand.
