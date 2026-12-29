# Contributing

Corrections, tests on real devices, translations and new recipes are welcome. For anything larger than a fix, open an issue first: it avoids work for nothing.

## Set up

Python 3.11+ for the tests in a browser (the scripts themselves accept 3.9), Node 22+. On Windows, in PowerShell, write `py` instead of `python3`.

```bash
npm ci --ignore-scripts
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m playwright install chromium
python3 scripts/serve.py --open
```

## Before a pull request

```bash
npm test
python3 scripts/validate_skill.py
python3 scripts/check_private.py
python3 scripts/check_assets.py            # after adding a picture or a font: --update
python3 scripts/build_home.py              # after a change of home/ or of the kit: writes site/
python3 scripts/build_site.py              # the site, as it would be published; no link, no unexpected file
python3 scripts/package_skill.py --check
```

The Python packages are audited apart, with Python 3.13: `python3 -m pip install --require-hashes -r requirements-audit.txt`, then `python3 scripts/audit_python.py`. An exception there needs the flaw, the version and a reason.

Then look at the pages you changed: `python3 skills/glassdrop/scripts/verify_web.py demo --root . --pages lamps.html --out checks`.

## A new recipe

Ten remarkable recipes are worth more than fifty average ones. A proposal must do something that no other recipe does, for a reason that is not decoration.

- `recipes/<name>/<name>.js` exports `mount(host, options)` and returns a handle with `destroy()`, which leaves the page exactly as it was
- options in `const DEFAULTS`, types in `<name>.d.ts`, styles in `<name>.css` with the prefix `gd-`
- use `createStage` from `lib/stage.js`: it handles size, visibility, reduced motion and pause
- an option that sets an amount of work goes through `within()`: a wrong number must not freeze the page
- no dependency, no `innerHTML`, no `eval`, no style attribute in HTML, no request to another site, nothing that touches `window` during import
- content readable without script, without WebGL, and with reduced motion; classes that give a component its shape can be written in the HTML
- the code samples of `RECIPE.md` run as they are: a test executes them
- `RECIPE.md` with the same fourteen headings as the others; `validate_skill.py` compares the options with the code
- a fixture in `tests/browser/harness.html`, and a line in the tables of `SKILL.md` and both READMEs
- an original work. Do not reproduce the visual identity of an existing site or brand

## Style

- Code: modern JavaScript modules, two spaces, short functions, comments that say why.
- Words: plain, precise, no promise that a test does not prove. British spelling in the documentation.
- Commits: [Conventional Commits](https://www.conventionalcommits.org), for example `feat(shader-surface): add silk`, `fix(morph-sheet): return focus to the trigger`, `docs: ...`, `test: ...`, `chore: ...`.
- Everything you contribute is published under the MIT licence. Say where every borrowed piece comes from, with its licence.

## Privacy

A finding of the scan that is really harmless goes in `scripts/accepted.txt`, with its number and its reason; a comment in the code accepts nothing. On Windows, turn on the Developer Mode first (Settings, System, For developers): without it, a normal user cannot create symbolic links, and the tests about them are skipped. Junctions are tested in any case.

No symbolic link can enter the repository: the checks refuse them all. After a change of `requirements-dev.txt`, copy the same packages in the two `requirements.txt` of the skill: `validate_skill.py` compares them.

Never commit a client name, an address, a screenshot with personal information, a key, or a path of your computer. Put private words in `interdits.txt` at the root: git ignores that file, and `check_private.py` refuses any file that contains one of them.
