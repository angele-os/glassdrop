<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/images/home.webp"><img src="docs/images/drop.webp" width="900" alt="Une goutte de verre quitte la lettre o du mot Glassdrop, glisse sur le titre et le déforme, puis la page la traverse"></picture></p>

# Glassdrop

Un skill de design pour Claude : des pages web calmes et mémorables, avec du vrai verre, de la lumière et du mouvement, sans bibliothèque.

[English version](README.md) · [Installer](#installer) · [Ce qu’il contient](#ce-quil-contient) · [Sécurité](#sécurité) · [Vos retours](#vos-retours) · [Contribuer](CONTRIBUTING.md)

> Fais une page pour une boulangerie qui n’ouvre que la nuit. Utilise glassdrop.

**Le vide fait le luxe, le mouvement fait la surprise.** Un objet par écran, une seule audace, et le reste se tait. La page est complète avant de bouger : lisible sans script, sans carte graphique et en mouvement réduit.

## Ce qu’il contient

### Un site complet, à remplir

La page ci-dessus en vient. Un seul fichier de textes donne un site d’une page, en une à trois langues : une goutte de verre qui quitte le titre et le déforme, une phrase qui s’éclaire à la lecture, un ordinateur 3D qui s’ouvre (facultatif), un carrousel à ressorts dont les cartes se déploient, une barre de verre. Environ 0,6 Mo, aucune requête vers un autre site, une politique de sécurité stricte. Ses outils préparent les images, construisent, cherchent les fuites et photographient le résultat sur sept écrans.

### Douze pièces pour la page que tu as déjà

| Pièce | Ce que tu obtiens | Fait avec |
| --- | --- | --- |
| [`liquid-lens`](skills/glassdrop/recipes/liquid-lens/RECIPE.md) | Une goutte de verre qui grossit et déforme un titre | WebGL2 |
| [`shader-surface`](skills/glassdrop/recipes/shader-surface/RECIPE.md) | De l’eau, de l’encre ou une aurore derrière les mots | WebGL2 |
| [`image-melt`](skills/glassdrop/recipes/image-melt/RECIPE.md) | Une image qui devient une autre comme un liquide | WebGL2 |
| [`orbit-studio`](skills/glassdrop/recipes/orbit-studio/RECIPE.md) | Un objet à tourner, démonter et expliquer | WebGL2 |
| [`scene-story`](skills/glassdrop/recipes/scene-story/RECIPE.md) | Une scène 3D dirigée par des blocs de texte | WebGL2 |
| [`scroll-stage`](skills/glassdrop/recipes/scroll-stage/RECIPE.md) | Une scène fixe qui suit la lecture | CSS, JS |
| [`text-reveal`](skills/glassdrop/recipes/text-reveal/RECIPE.md) | Une phrase qui s’éclaire à la lecture, ou qui monte en place | CSS |
| [`spring-carousel`](skills/glassdrop/recipes/spring-carousel/RECIPE.md) | Un défilement natif qui a du poids | CSS, JS |
| [`morph-sheet`](skills/glassdrop/recipes/morph-sheet/RECIPE.md) | Une carte qui devient une fiche | View Transitions |
| [`press-button`](skills/glassdrop/recipes/press-button/RECIPE.md) | En cours, fait, raté : un bouton qui dit la vérité | CSS, JS |
| [`segmented-control`](skills/glassdrop/recipes/segmented-control/RECIPE.md) | Des boutons radio dont le curseur s’étire | CSS, JS |
| [`page-transitions`](skills/glassdrop/recipes/page-transitions/RECIPE.md) | Une vignette qui s’ouvre sur la page suivante | View Transitions |

Des modules JavaScript simples, avec des adaptateurs pour React, Vue et Svelte. Chacun décrit ses options, ses limites et ce qui se passe quand l’appareil ne suit pas.

| | | |
| --- | --- | --- |
| <img src="demo/assets/stills/glass.webp" width="270" alt="Un tableau d’opticien sous une goutte de verre"> | <img src="demo/assets/stills/movement.webp" width="270" alt="Un mouvement de montre en 3D"> | <img src="demo/assets/stills/daylight.webp" width="270" alt="Une maison éclairée et son bassin, la nuit"> |

Pour les voir sur ton ordinateur (Python 3.9 ou plus récent, rien à installer) :

```bash
python3 scripts/serve.py --open      # Windows : py scripts\serve.py --open
```

## Installer

**Claude Code**, dans un terminal (macOS, Linux) ou dans PowerShell (Windows):

```bash
claude plugin install glassdrop --marketplace angele-os/glassdrop
```

**Application Claude** : télécharge `glassdrop.skill` dans les [releases](https://github.com/angele-os/glassdrop/releases), ouvre **Plugins**, puis **Ajouter > Importer un plugin** (versions plus anciennes : **Personnaliser > Skills > Importer un skill**). L’exécution de code doit être activée.

**Un autre agent** : copie le dossier `skills/glassdrop` là où il range ses skills. Le format est celui, ouvert, d’[Agent Skills](https://agentskills.io).

Mettre à jour : `claude plugin marketplace update angele-os`, puis `claude plugin update glassdrop@angele-os`. Désinstaller : `claude plugin uninstall glassdrop@angele-os`.

## Sécurité

Un skill donne des consignes et des scripts à un agent qui travaille sur tes fichiers. Les scripts traitent donc tout projet comme hostile : une page est ouverte sans réseau et ne voit que son dossier, aucun lien n’est suivi, aucun dossier n’est vidé sauf si le script a fait chaque fichier qui s’y trouve, les secrets ne sont jamais affichés. Chaque attaque trouvée pendant les relectures est rejouée par un test, sous Linux, Windows et macOS. [SECURITY.md](SECURITY.md) dit ce qui est protégé, et ce qui ne l’est pas.

**Pas vérifié** : Android, les appareils lents, les lecteurs d’écran, et un audit par quelqu’un d’autre que les auteurs.

## Vos retours

Vous l’avez essayé ? Dites-moi ce qui marche et ce qui coince, même en une ligne.

- Avis ou question : [Discussions](https://github.com/angele-os/glassdrop/discussions)
- Un problème, ou un essai sur votre appareil : [ouvrir une issue](https://github.com/angele-os/glassdrop/issues/new/choose)
- Faille de sécurité : [la signaler en privé](https://github.com/angele-os/glassdrop/security/advisories/new)

## Développer

```bash
npm ci --ignore-scripts
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m playwright install chromium
npm test
python3 scripts/package_skill.py --check    # dist/glassdrop.skill
```

`skills/glassdrop/` est le skill. `home/` contient les textes de l’accueil, `site/` son résultat, `demo/` les cinq pages, `evals/` les cas qui mesurent ce que Claude fait avec le skill et sans lui.

## Licence

[MIT](LICENSE), sauf les polices, sous SIL Open Font License 1.1 : [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Projet indépendant, sans lien avec Anthropic. Claude est une marque d’Anthropic.
