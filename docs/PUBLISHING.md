# Publishing

For maintainers. Every step is done by a person: no workflow publishes anything by itself.

The commands are the same in Terminal (macOS, Linux) and in PowerShell (Windows, without administrator rights). On Windows, write `py` instead of `python3`. `gh` is the [GitHub command line](https://cli.github.com): run `gh auth login` once, it opens the browser and no token is written in a file.

## Before the first commit

The name and the address written in commits are public for ever. Use the account name and the private address that GitHub gives in **Settings > Emails**:

```bash
git init -b main
git config user.name "angele-os"
git config user.email "ID+angele-os@users.noreply.github.com"
```

Put the words that must never appear (people, clients, places, machines) in `interdits.txt`, one per line. Git ignores this file. Then:

```bash
python3 scripts/check_private.py --release          # refuses to go on without your list of words
python3 scripts/check_assets.py
npm ci --ignore-scripts
npm test
python3 scripts/build_site.py
python3 scripts/check_private.py _site              # the site as it would be online
python3 scripts/package_skill.py --check
claude plugin validate --strict .
```

## First publication

Start **private**: GitHub runs every check, and nobody else sees the result. Going public cannot really be undone, because copies are made within minutes.

```bash
git add .
git status --short          # read the list
git commit -m "feat: first public version of Glassdrop"
gh repo create angele-os/glassdrop --private --source . --remote origin --description "A design skill for Claude: calm, memorable web pages with real glass, light and motion. No library."
git push -u origin main
gh repo edit --add-topic "claude-skill,agent-skills,web-design,creative-coding,frontend,motion-design,webgl,interactive-design,3d-web,design-engineering"
gh run watch                # it must end well before going further
```

Every Monday the workflow of checks runs again by itself, because a flaw can be found in a package without any change here. If the job "Known flaws in Python packages" fails, read what it says: a correction is available, or the exception is no longer true.

Read the repository on GitHub as a stranger would: files, commits, name and address of the author. Then make it public:

```bash
gh repo edit angele-os/glassdrop --visibility public --accept-visibility-change-consequences
```

Give the list of private words to the release workflow, which refuses to work without it. It is stored encrypted, and never printed:

```bash
gh secret set PRIVATE_WORDS --repo angele-os/glassdrop < interdits.txt
```

In PowerShell: `Get-Content interdits.txt -Raw | gh secret set PRIVATE_WORDS --repo angele-os/glassdrop`

In the settings of the repository: add `docs/images/social-preview.png` as sharing picture, and turn on (some of these need a public repository):

- **Settings > Advanced Security**: private vulnerability reporting, Dependabot alerts, secret scanning with push protection, CodeQL default setup
- **Settings > Rules > Rulesets**: one for `main` (pull request, checks passed, no force push, no deletion), one for the tags `v*` (no update, no deletion), so that a published version can never be moved
- **Settings > Actions > General**: read-only permissions by default, approval for the pull requests of new contributors, actions pinned to a full commit
- **Settings > General > Releases**: immutable releases
- on the account itself: two-factor authentication with a passkey

The topic `threejs` is left out on purpose: the project does not contain Three.js.

## A release

1. Test on real devices: `python3 scripts/serve.py --report --open` on a computer, `python3 scripts/serve.py --report --phone` for a phone of the same network. Then open the home page and the five pages. Write the results in `docs/RELEASE_NOTES.md`.
2. Try the skill itself: `claude plugin eval . --scaffold --allow-tools "Write,Edit,Bash" --no-publish` (real runs, they use your plan: see `evals/README.md`). Look at the pages it makes.
3. `git switch -c release-1.0.0`, `python3 scripts/set_version.py 1.0.0`, then `npm test`. For a candidate that is already prepared (its version ends with `-rc.9`), go to the tag.
4. `main` is protected, so the change goes through a pull request. The tag comes after:

```bash
git commit -am "chore(release): 1.0.0"
git push -u origin release-1.0.0
gh pr create --fill
gh pr checks --watch
gh pr merge --squash --delete-branch
git switch main
git pull
git tag -a v1.0.0 -m "Glassdrop 1.0.0"
git push origin v1.0.0
gh workflow run release.yml -f tag=v1.0.0
```

5. The workflow checks everything again, signs the origin of the files, and creates a **draft** with `glassdrop.skill` and its fingerprints. `gh attestation verify glassdrop.skill --repo angele-os/glassdrop` must succeed. Install that file, try it, then publish: `gh release edit v1.0.0 --draft=false`.

## The demo online

**Settings > Pages > Source: GitHub Actions**, then `gh workflow run pages.yml`. The address is `https://angele-os.github.io/glassdrop/`. GitHub Pages cannot send security headers: the policy written in each page still applies.

## Directories of skills

Some directories index public repositories that contain a `SKILL.md`. Nothing guarantees that they will, nor when. A clear description, topics, a licence and a release help. There is nothing to submit from here.

## If something private was published

Removing a file is not enough: it stays in the history, in copies and in caches. Revoke the secret first, then rewrite the history (`git filter-repo`), then ask GitHub to clear its caches.
