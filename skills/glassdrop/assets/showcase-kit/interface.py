"""Mots de l'interface (menu, carrousel, fiche, page 404), par langue. Ajouter une langue : copier un bloc et le traduire."""
UI = {
    'fr': dict(skipLink='Aller au contenu', navMainAria='Navigation principale', navMobileAria='Menu', navToggleAria='Ouvrir le menu', navToggleCloseAria='Fermer le menu', langAria='Langue',
               carPrec='Carte précédente', carSuiv='Carte suivante', carPause='Mettre le défilement en pause', carLire='Lancer le défilement', carOuvrir='Ouvrir la fiche : {titre}', carPosition='Carte {n} sur {total} : {titre}',
               ficheFermer='Fermer la fiche', fichePlus='Voir tous les détails', mentionsTitre='Mentions légales', arobase=' (arobase) ', nouvelOnglet='{texte} (nouvel onglet)',
               perduTitre='Cette page n’existe pas.', perduTexte='Le lien est peut-être ancien, ou mal recopié.', perduRetour='Revenir à l’accueil'),
    'en': dict(skipLink='Skip to content', navMainAria='Main navigation', navMobileAria='Menu', navToggleAria='Open menu', navToggleCloseAria='Close menu', langAria='Language',
               carPrec='Previous card', carSuiv='Next card', carPause='Pause the slideshow', carLire='Play the slideshow', carOuvrir='Open: {titre}', carPosition='Card {n} of {total}: {titre}',
               ficheFermer='Close', fichePlus='See all details', mentionsTitre='Legal notice', arobase=' (at) ', nouvelOnglet='{texte} (new tab)',
               perduTitre='This page does not exist.', perduTexte='The link may be old or mistyped.', perduRetour='Back to home'),
}
