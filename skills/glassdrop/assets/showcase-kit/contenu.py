"""LE SEUL FICHIER À RÉÉCRIRE pour un nouveau sujet : l'identité, les textes, les cartes. build.py s'occupe du reste.
Un texte s'écrit  'texte'  (une seule langue) ou  ('français', 'English')  dans l'ordre de SITE['langues'].
Une section sans contenu (liste vide, None) disparaît de la page et du menu. Démonstration : un studio imaginaire."""

SITE = dict(
    nom='Studio Boréal',              # un ou deux mots courts : c'est le grand titre. Le retracer après tout changement : python3 outils/titre.py "Nom"
    domaine='https://exemple.fr/',    # avec la barre finale
    langues=['fr', 'en'],             # 1 à 3 ; la première est celle du premier affichage
    schema='Organization',            # Person, Organization, LocalBusiness, Product, SoftwareApplication, Event...
    courriel=('bonjour', 'exemple.fr'),   # coupée en deux contre les robots ; None pour ne rien afficher
    nombre=None, echeance=None,       # pour {n} dans la phrase du moment : un nombre fixe, ou une date 'AAAA-MM-JJ' (jours restants ; ajouter alors phraseApres et phraseFixe dans T)
    verre=None,                       # teinte du verre, '#B4651E' par exemple ; None : verre fumé, neutre
    effets=['goutte', 'lumiere', 'bords'],   # le verre vivant : la goutte qui quitte le titre, la lumière dans le noir, le bord de la barre. [] : page immobile
    scene_pc=True,                    # l'ordinateur 3D qui s'ouvre : seulement si le sujet a un rapport avec un écran
)

T = {
    # --- Onglet, moteurs de recherche, partage
    'pageTitre': ('Studio Boréal | Objets et interfaces calmes', 'Studio Boréal | Calm objects and interfaces'),
    'pageDescription': ('Un studio imaginaire qui dessine des objets et des interfaces, une chose à la fois.', 'A fictional studio designing objects and interfaces, one thing at a time.'),

    # --- Menu (les intitulés servent aussi de titres de section)
    'navMoment': ('En ce moment', 'Right now'),
    'navSelection': ('Projets', 'Work'),
    'navReperes': ('Savoir-faire', 'Skills'),
    'navParcours': ('Parcours', 'Story'),
    'navContact': ('Contact', 'Contact'),

    # --- Accueil : une ligne sous le titre, puis la phrase qu'on découvre dans le verre (15 à 28 mots, une seule idée)
    'metier': ('Des objets et des interfaces calmes.', 'Calm objects and interfaces.'),
    'manifeste': ('On dessine une chose à la fois, on la fabrique pour de vrai, et on enlève tout ce qui ne lui sert pas.',
                  'We design one thing at a time, we build it for real, and we remove everything it does not need.'),

    # --- La phrase du moment, écrite en très grand ({n} : le nombre qui tourne). Mettre None pour retirer la section
    'phrase': ('Quatre projets, une seule table.', 'Four projects, one table.'),
    'phraseTexte': ("Tout est dessiné, codé et testé au même endroit, par les mêmes personnes.", 'Everything is designed, coded and tested in one place, by the same people.'),

    # --- L'ordinateur (si scene_pc)
    'pcTitre': ('Tout commence ici.', 'It all starts here.'),
    'pcAlt': ("Un ordinateur portable blanc, en 3D, qui s'ouvre", 'A white laptop in 3D, opening'),

    # --- La suite grise des titres de section
    'selectionSuite': ('Ce qui est sorti du studio.', 'Fresh out of the studio.'),
    'reperesSuite': ('Ce que l’on sait faire, sans jauge.', 'What we do, no progress bars.'),
    'parcoursSuite': ('Trois dates suffisent.', 'Three dates are enough.'),

    # --- Fin de page
    'contactTitre': ('Écrivez-nous.', 'Write to us.'),
    'contactTexte': ('Une question, une idée, une envie de travailler ensemble : on lit tout.', 'A question, an idea, a wish to work together: we read everything.'),
    'pied': ('Studio imaginaire, contenu de démonstration', 'Fictional studio, demo content'),
}

# (genre, icône, cible, texte[, texte une fois l'action finie])   genre : plein (noir), gris ; sur fond noir : blanc, clair   icône : droite, bas, sortie, code, copie
# cible : '#section', 'https://...', un fichier du dossier fichiers/ (téléchargé), ou 'copier' pour copier l'adresse e-mail
BOUTONS = {
    'accueil': [('plein', 'droite', '#selection', ('Voir les projets', 'See the work')), ('gris', 'droite', '#contact', ('Nous écrire', 'Get in touch'))],
    'contact': [('blanc', 'copie', 'copier', ("Copier l'adresse", 'Copy address'), ('Copiée', 'Copied'))],
}

# Les cartes. ton : bleu ciel acier perle lin sable abricot menthe (clairs), nuit graphite (sombres : une carte ou deux, pas plus)
# genre : fenetre (1 capture), objet (1 photo détourée), duo (2 captures), lance (1 capture + 1 objet incliné),
#         photo (1 photo plein cadre, ton sombre ; cadre='50% 30%' pour choisir ce qui reste visible), papier (document noirci, sans image)
# sur (genre objet) : ce que l'objet cache du titre, en % de la carte : 1.4 par défaut ; plus pour un objet au bord incliné, moins si le titre devient dur à lire
# titre : 1 ou 2 mots, il occupe toute la largeur. details : (sous-titre ou None, [(terme, explication), ...]) ; après '+', ce qui se déplie
CARTES = [
    dict(id='brume', ton='ciel', genre='fenetre', nature=('Application météo', 'Weather app'), titre='Brume',
         accroche=('Le temps qu’il fait, en un regard.', 'The weather, at a glance.'),
         texte=("Une application météo qui tient en un écran. Le ciel occupe tout le fond, et une seule phrase dit s'il faut un manteau.",
                'A weather app that fits on one screen. The sky fills the background, and a single sentence tells you whether you need a coat.'),
         images=[('brume.webp', ("Écran de l'application Brume : 14 degrés, ciel voilé", 'Brume app screen: 14 degrees, hazy sky'))],
         boutons=[('https://exemple.fr/brume', ("Ouvrir l'application", 'Open the app'), True)],
         details=[(None, [(('Une phrase', 'One sentence'), ('Le conseil du moment remplace le tableau de chiffres.', 'One piece of advice replaces the table of numbers.')),
                          (('Hors ligne', 'Offline'), ('La dernière prévision reste lisible sans réseau.', 'The last forecast stays readable without a connection.'))])]),
    dict(id='galet', ton='perle', genre='objet', sur=1.2, nature=('Veilleuse', 'Night light'), titre='Galet',
         accroche=('Du verre fumé et une diode.', 'Smoked glass and one diode.'),
         texte=("Une veilleuse en verre fumé, sans bouton ni fil apparent. On la retourne pour l'éteindre.", 'A smoked-glass night light with no button and no visible wire. Flip it over to switch it off.'),
         images=[('galet.webp', ('Un galet de verre fumé, éclairé par-dessous', 'A smoked-glass pebble, lit from below'))],
         details=[(None, [(('Matière', 'Material'), ('Verre soufflé, teinté dans la masse.', 'Blown glass, tinted through.')), (('Autonomie', 'Battery'), ('Environ trois semaines par charge.', 'About three weeks per charge.'))])]),
    dict(id='carnet', ton='sable', genre='duo', nature=('Prise de notes', 'Notes'), titre='Carnet',
         accroche=('Une page par jour, pas plus.', 'One page a day, no more.'),
         texte=("Un carnet numérique qui n'ouvre qu'une page par jour. Le soir, elle se referme et rejoint les autres.", 'A digital notebook that opens a single page a day. At night it closes and joins the others.'),
         images=[('carnet-jour.webp', ('La page du jour, presque vide', "Today's page, almost empty")), ('carnet-mois.webp', ('Le mois vu en petites pages', 'The month shown as small pages'))],
         details=[(None, [(('Écrire', 'Write'), ('Le curseur est déjà là : aucun menu avant la première phrase.', 'The cursor is already there: no menu before the first sentence.'))]), '+',
                  (('Sous le capot', 'Under the hood'), [(('Format', 'Format'), ('Des fichiers texte, lisibles partout.', 'Plain text files, readable anywhere.')), (('Synchronisation', 'Sync'), ('Chiffrée de bout en bout.', 'End-to-end encrypted.'))])]),
    dict(id='reserve', ton='graphite', genre='papier', nature=('Projet confidentiel', 'Confidential project'), titre=('Réserve', 'Sealed'),
         accroche=('On ne montre que la méthode.', 'We only show the method.'),
         texte=("Certains projets ne se montrent pas. On peut quand même raconter la façon de travailler, sans nom, sans lieu et sans chiffre.", 'Some projects cannot be shown. We can still explain how we worked, with no name, no place and no figures.'),
         papier=(('Compte rendu', 'Report'), [(('Client', 'Client'), 5), (('Lieu', 'Place'), 3, 2), '-', (('Entretiens', 'Interviews'), 4), ('', 6, 2), (('Maquettes', 'Mock-ups'), 2), ('', 3, 4), (('Essais', 'Trials'), 3), ('', 7), (('Mise en service', 'Launch'), 4)]),
         details=[(None, [(('Comprendre', 'Understand'), ('Deux jours sur place avant le premier dessin.', 'Two days on site before the first sketch.')), (('Essayer', 'Try'), ('Trois maquettes, testées par les futurs utilisateurs.', 'Three mock-ups, tested by the people who would use them.'))])],
         note=('Le nom du client et les visuels restent confidentiels.', 'Client name and visuals remain confidential.')),
]

COLONNES = [   # deux à quatre colonnes de mots courts
    (('Dessiner', 'Design'), [('Interfaces', 'Interfaces'), ('Objets', 'Objects'), ('Typographie', 'Typography')]),
    (('Fabriquer', 'Build'), [('Sites sans bibliothèque', 'Library-free websites'), ('Prototypes', 'Prototypes'), ('Verre et métal', 'Glass and metal')]),
    (('Vérifier', 'Check'), [('Accessibilité', 'Accessibility'), ('Sécurité', 'Security'), ('Tous les écrans', 'Every screen')]),
]
ETAPES = [     # (date, titre, lieu ou précision), de la plus récente à la plus ancienne
    ('2026', ('Un seul atelier pour tout', 'One workshop for everything'), ('Dessin, code et prototypes', 'Design, code and prototypes')),
    ('2024', ('Premier objet vendu', 'First object sold'), 'Galet'),
    ('2022', ('Une table, deux chaises', 'One table, two chairs'), ('Ouverture du studio', 'Studio opens')),
]
LIENS = [('GitHub', 'https://exemple.fr/code')]                       # en bas de page : (texte, adresse)
MENTIONS = [('Éditeur : Studio Boréal, studio imaginaire.', 'Publisher: Studio Boréal, a fictional studio.'), ('Ce site ne dépose aucun cookie et ne mesure pas votre visite.', 'This site sets no cookies and does not track your visit.')]
