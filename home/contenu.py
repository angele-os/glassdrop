"""The home page of this project, made with its own showcase kit. After a change: python3 scripts/build_home.py  (writes site/)"""

SITE = dict(
    nom='Glassdrop',
    domaine='https://angele-os.github.io/glassdrop/',
    langues=['en', 'fr'],
    schema='SoftwareApplication',
    courriel=None,
    nombre=12, echeance=None,
    verre=None,
    effets=['goutte', 'lumiere', 'bords'],
    scene_pc=True,
)

T = {
    'pageTitre': ('Glassdrop | A design skill for Claude', 'Glassdrop | Un skill de design pour Claude'),
    'pageDescription': ('A skill that teaches Claude to make calm, memorable web pages, with real glass, light and motion, and no library.',
                        'Un skill qui apprend à Claude à faire des pages calmes et mémorables, avec du verre, de la lumière et du mouvement, sans bibliothèque.'),

    'navMoment': ('Pieces', 'Pièces'),
    'navSelection': ('See it', 'Voir'),
    'navReperes': ('Inside', 'Dedans'),
    'navParcours': ('Install', 'Installer'),
    'navContact': ('Use it', 'Essayer'),

    'metier': ('A design skill for Claude. Take the drop.', 'Un skill de design pour Claude. Prenez la goutte.'),
    'manifeste': ('Most pages want to show everything at once. This one shows one thing, waits for your hand, then gets out of the way.',
                  'La plupart des pages veulent tout montrer d’un coup. Ici, une seule chose se montre, attend votre main, puis s’efface.'),

    'phrase': ('{n} pieces of glass, light and motion.', '{n} pièces de verre, de lumière et de mouvement.'),
    'phraseTexte': ('Take one for the page you already have, or start from a complete site. Nothing to install in your project.',
                    'Prenez-en une pour la page que vous avez déjà, ou partez d’un site complet. Rien à installer dans votre projet.'),

    'pcTitre': ('It starts with a sentence.', 'Tout part d’une phrase.'),
    'pcAlt': ('A white laptop in 3D, opening', 'Un ordinateur portable blanc, en 3D, qui s’ouvre'),

    'selectionSuite': ('Five pages to play with.', 'Cinq pages à prendre en main.'),
    'reperesSuite': ('What Claude gets from it.', 'Ce que Claude y trouve.'),
    'parcoursSuite': ('Two lines, once.', 'Deux lignes, une fois.'),

    'contactTitre': ('Say it simply.', 'Dites-le simplement.'),
    'contactTexte': ('“Make a page for a bakery that only opens at night. Use glassdrop.”', '« Fais une page pour une boulangerie qui n’ouvre que la nuit. Utilise glassdrop. »'),
    'pied': ('MIT licence. Independent project, not affiliated with Anthropic.', 'Licence MIT. Projet indépendant, sans lien avec Anthropic.'),
}

BOUTONS = {
    'accueil': [('plein', 'droite', '#selection', ('See it at work', 'Voir ce que ça donne')), ('gris', 'droite', '#parcours', ('Install it', 'L’installer'))],
    'contact': [('blanc', 'sortie', 'https://github.com/angele-os/glassdrop', ('Open on GitHub', 'Ouvrir sur GitHub'))],
}

CARTES = [
    dict(id='lens', ton='perle', genre='fenetre', nature=('Refraction', 'Réfraction'), titre=('Lens', 'Loupe'),
         accroche=('Read the small print through a drop.', 'Lire les petites lettres à travers une goutte.'),
         texte=('An optician’s chart under real glass. Water, crown, flint or diamond: each one bends light with its own index.',
                'Un tableau d’opticien sous du vrai verre. Eau, crown, flint ou diamant : chacun plie la lumière selon son indice.'),
         images=[('lens.webp', ('An optician’s chart, two letters swollen by a drop of glass', 'Un tableau d’opticien, deux lettres gonflées par une goutte de verre'))],
         boutons=[('demo/glass.html', ('Take the drop', 'Prendre la goutte'), True)],
         details=[(None, [(('Piece', 'Pièce'), 'liquid-lens'), (('Without a graphics card', 'Sans carte graphique'), ('The chart stays, sharp and selectable.', 'Le tableau reste, net et sélectionnable.'))])]),
    dict(id='gears', ton='acier', genre='objet', sur=1.2, nature=('Object in 3D', 'Objet en 3D'), titre=('Gears', 'Rouages'),
         accroche=('A watch you can take apart.', 'Une montre qui se démonte.'),
         texte=('Every wheel is calculated from its number of teeth, and really meshes with its neighbour. No model file.',
                'Chaque roue est calculée à partir de son nombre de dents, et engrène vraiment avec sa voisine. Aucun fichier de modèle.'),
         images=[('gears.webp', ('A watch movement: steel bridges, blue screws, brass wheels', 'Un mouvement de montre : ponts en acier, vis bleues, roues en laiton'))],
         boutons=[('demo/movement.html', ('Take it apart', 'La démonter'), True)],
         details=[(None, [(('Piece', 'Pièce'), 'orbit-studio'), (('Weight', 'Poids'), ('Shapes are numbers: a few kilobytes.', 'Les formes sont des nombres : quelques kilo-octets.'))])]),
    dict(id='house', ton='nuit', genre='photo', nature=('Scroll story', 'Récit au défilement'), titre=('House', 'Maison'),
         accroche=('The sun turns as you read.', 'Le soleil tourne pendant la lecture.'),
         texte=('A house told by scrolling, from dawn to the lamps in the evening. The light follows the real path of the sun.',
                'Une maison racontée au défilement, de l’aube aux lampes du soir. La lumière suit la vraie course du soleil.'),
         images=[('house.webp', ('A low glass house at night, lit from inside, its pool in front', 'Une maison basse en verre, la nuit, éclairée de l’intérieur, avec son bassin'))],
         boutons=[('demo/daylight.html', ('Spend a day there', 'Y passer la journée'), True)],
         details=[(None, [(('Pieces', 'Pièces'), 'scene-story, scroll-stage, image-melt'), (('Scrolling', 'Défilement'), ('Never taken over: only the picture is smoothed.', 'Jamais confisqué : seule l’image est lissée.'))])]),
    dict(id='lamp', ton='sable', genre='objet', sur=1.2, nature=('Product page', 'Page produit'), titre=('Lamp', 'Lampe'),
         accroche=('Switch one on, the shop goes dark.', 'Allumez-en une, la boutique s’éteint.'),
         texte=('A carousel with weight, and cards that open into a page. Switch a lamp on and the room answers.',
                'Un carrousel qui a du poids, et des cartes qui s’ouvrent en page. Allumez une lampe et la pièce répond.'),
         images=[('lamp.webp', ('A round lamp, lit, on a stone base', 'Une lampe ronde, allumée, sur un socle en pierre'))],
         boutons=[('demo/lamps.html', ('Switch it on', 'L’allumer'), True)],
         details=[(None, [(('Pieces', 'Pièces'), 'spring-carousel, morph-sheet, orbit-studio'), (('Keyboard', 'Clavier'), ('Everything works without a mouse.', 'Tout marche sans souris.'))])]),
    dict(id='water', ton='graphite', genre='photo', nature=('Living surface', 'Surface vivante'), titre=('Water', 'Eau'),
         accroche=('Sunlight on the floor of a pool.', 'Le soleil au fond d’une piscine.'),
         texte=('Water, ink or northern lights behind your words. It ripples where you touch it, and stops when nobody looks.',
                'De l’eau, de l’encre ou une aurore derrière vos mots. La surface ondule là où on la touche, et s’arrête quand personne ne regarde.'),
         images=[('water.webp', ('A net of sunlight on the floor of a pool', 'Un filet de lumière au fond d’une piscine'))],
         boutons=[('demo/surface.html', ('Touch the water', 'Toucher l’eau'), True)],
         details=[(None, [(('Piece', 'Pièce'), 'shader-surface'), (('Reading', 'Lecture'), ('The words above it stay real text.', 'Les mots posés dessus restent du vrai texte.'))])]),
]

COLONNES = [
    (('Decide', 'Décider'), [('A direction drawn from the subject', 'Une direction tirée du sujet'), ('One bold thing per screen', 'Une seule audace par écran'), ('What it refuses, and why', 'Ce qu’il refuse, et pourquoi')]),
    (('Build', 'Construire'), [('A complete site, ready to fill in', 'Un site complet, à remplir'), ('12 pieces without a library', '12 pièces sans bibliothèque'), ('React, Vue, Svelte, or nothing', 'React, Vue, Svelte, ou rien')]),
    (('Protect', 'Protéger'), [('Strict security policy', 'Politique de sécurité stricte'), ('Readable without a script', 'Lisible sans script'), ('Scripts that delete nothing of yours', 'Des scripts qui n’effacent rien à vous')]),
]
ETAPES = [
    ('1', ('In a terminal', 'Dans un terminal'), 'claude plugin install glassdrop --marketplace angele-os/glassdrop'),
    ('2', ('In a conversation', 'Dans une conversation'), ('“Use glassdrop”, then what you want', '« Utilise glassdrop », puis ce que vous voulez')),
]
LIENS = [('GitHub', 'https://github.com/angele-os/glassdrop')]
MENTIONS = [('No cookie, no measure of audience, no request to another site.', 'Aucun cookie, aucune mesure d’audience, aucune requête vers un autre site.'),
            ('Code under the MIT licence. Inter, by The Inter Project Authors, under the SIL Open Font License 1.1.', 'Code sous licence MIT. Inter, de The Inter Project Authors, sous SIL Open Font License 1.1.')]
