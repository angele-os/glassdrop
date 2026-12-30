<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/images/home.webp"><img src="docs/images/drop.webp" width="900" alt="A drop of glass leaves the letter o of the word Glassdrop, slides over the title and bends it, then the page dives through it"></picture></p>

# Glassdrop

A design skill for Claude: calm, memorable web pages, with real glass, light and motion, and no library.

[Version française](README.fr.md) · [Install](#install) · [What it holds](#what-it-holds) · [Safety](#safety) · [Feedback](#feedback) · [Contribute](CONTRIBUTING.md)

> Make a page for a bakery that only opens at night. Use glassdrop.

**Emptiness makes the luxury, movement makes the surprise.** One object per screen, one bold thing, and everything else quiet. The page is complete before it moves: readable without a script, without a graphics card, and with reduced motion.

## What it holds

### A complete site, ready to fill in

The page above was made with it. One file of texts gives a one-page site in one to three languages: a drop of glass that leaves the title and bends it, a sentence lit while reading, a 3D laptop that opens (optional), a spring carousel whose cards unfold, a glass bar. About 0.6 MB, no request to another site, a strict security policy. Its tools prepare the pictures, build, look for leaks, and photograph the result on seven screens. The comments of its files are in French.

### Twelve pieces for the page you already have

| Piece | What you get | Made with |
| --- | --- | --- |
| [`liquid-lens`](skills/glassdrop/recipes/liquid-lens/RECIPE.md) | A drop of glass that magnifies and refracts a headline | WebGL2 |
| [`shader-surface`](skills/glassdrop/recipes/shader-surface/RECIPE.md) | Water, ink or aurora behind the words | WebGL2 |
| [`image-melt`](skills/glassdrop/recipes/image-melt/RECIPE.md) | A picture that turns into another like a liquid | WebGL2 |
| [`orbit-studio`](skills/glassdrop/recipes/orbit-studio/RECIPE.md) | An object to turn, take apart and explain | WebGL2 |
| [`scene-story`](skills/glassdrop/recipes/scene-story/RECIPE.md) | A 3D scene directed by blocks of text | WebGL2 |
| [`scroll-stage`](skills/glassdrop/recipes/scroll-stage/RECIPE.md) | A pinned scene that follows the reader | CSS, JS |
| [`text-reveal`](skills/glassdrop/recipes/text-reveal/RECIPE.md) | A sentence lit while reading, or rising into place | CSS |
| [`spring-carousel`](skills/glassdrop/recipes/spring-carousel/RECIPE.md) | A native scroller with weight | CSS, JS |
| [`morph-sheet`](skills/glassdrop/recipes/morph-sheet/RECIPE.md) | A card that becomes a dialog | View Transitions |
| [`press-button`](skills/glassdrop/recipes/press-button/RECIPE.md) | Busy, done, failed: a button that tells the truth | CSS, JS |
| [`segmented-control`](skills/glassdrop/recipes/segmented-control/RECIPE.md) | Radio buttons with a stretching thumb | CSS, JS |
| [`page-transitions`](skills/glassdrop/recipes/page-transitions/RECIPE.md) | A thumbnail that opens into the next page | View Transitions |

Plain JavaScript modules, with adapters for React, Vue and Svelte. Each one documents its options, its limits and what happens without support.

| | | |
| --- | --- | --- |
| <img src="demo/assets/stills/glass.webp" width="270" alt="An optician's chart under a drop of glass"> | <img src="demo/assets/stills/movement.webp" width="270" alt="A watch movement in 3D"> | <img src="demo/assets/stills/daylight.webp" width="270" alt="A lit house and its pool at night"> |

See them on your computer (Python 3.9 or later, nothing to install):

```bash
python3 scripts/serve.py --open      # Windows: py scripts\serve.py --open
```

## Install

**Claude Code**, in a terminal (macOS, Linux) or in PowerShell (Windows):

```bash
claude plugin install glassdrop --marketplace angele-os/glassdrop
```

**Claude app**: download `glassdrop.skill` from the [releases](https://github.com/angele-os/glassdrop/releases), open **Plugins**, then **Add > Upload plugin** (earlier versions: **Customize > Skills > Upload a skill**). Code execution must be turned on.

**Another agent**: copy the folder `skills/glassdrop` where it keeps its skills. The format is the open [Agent Skills](https://agentskills.io) one.

To update: `claude plugin marketplace update angele-os`, then `claude plugin update glassdrop@angele-os`. To remove: `claude plugin uninstall glassdrop@angele-os`.

## Safety

A skill gives instructions and scripts to an agent that works on your files. So the scripts treat every project as hostile: a page is opened without network and sees only its own folder, no link is followed, no folder is emptied unless the script made every file in it, secrets are never printed. Each attack found during the reviews is replayed by a test, on Linux, Windows and macOS. [SECURITY.md](SECURITY.md) says what is protected, and what is not.

**Not checked**: Android, slower devices, screen readers, and an audit by somebody else than the authors.

## Feedback

Tried it? Tell me what worked and what did not, even in one line.

- Opinion or question: [Discussions](https://github.com/angele-os/glassdrop/discussions)
- Something broken, or a test on your device: [open an issue](https://github.com/angele-os/glassdrop/issues/new/choose)
- Security flaw: [report it in private](https://github.com/angele-os/glassdrop/security/advisories/new)

## Develop

```bash
npm ci --ignore-scripts
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m playwright install chromium
npm test
python3 scripts/package_skill.py --check    # dist/glassdrop.skill
```

`skills/glassdrop/` is the skill. `home/` holds the texts of the home page, `site/` is its result, `demo/` the five pages, `evals/` the cases that measure what Claude does with the skill and without it.

## Licence

[MIT](LICENSE), except the fonts, under the SIL Open Font License 1.1: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Independent project, not affiliated with Anthropic. Claude is a trademark of Anthropic.
