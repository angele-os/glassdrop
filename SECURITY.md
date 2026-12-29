# Security

## Report a problem

Please do not open a public issue. Use **Security > Report a vulnerability** on GitHub (private vulnerability reporting). Say what is affected, how to reproduce it, and what an attacker gains. Expect a first answer within seven days. If that button is missing (it exists only once the maintainer has turned it on), open an issue that says only "I have a security report", with no detail, and wait for a private way to answer.

Supported version: the latest release.

## What counts

- code injection through a recipe, an adapter or the showcase kit
- a script that writes or deletes outside the folder it was given, follows a link, publishes a file that nobody chose, runs code from the project it reads, shows a secret, or sends anything over the network
- a text in a project, a page or a tool result that makes an agent do something through this skill that the person did not ask for
- a page of the demo that contacts another site
- a workflow or a build step that could be used to change a release

## Threats and answers

A skill is read by an agent that can edit files and run commands. The projects it opens are treated as hostile.

| Threat | Answer | Checked by |
| --- | --- | --- |
| A page opened by `verify_web.py` or by the showcase kit reads files of the computer, or sends them out | A local page is served from its own folder only, on 127.0.0.1: no parent folder, no hidden file, no link that leads elsewhere, no list, never `file://`. A page given by its address reaches that site only, and the name is looked up once before the browser starts: if it leads to this computer or to a private network it is refused, and the browser keeps the address that was checked. Everything else goes nowhere: requests, redirections, live connections, WebRTC, workers. Nothing is downloaded, the sandbox stays on (as root the check refuses), and ten minutes is the limit | `tests/test_security.py`: a page that tries all of it, with a listener outside that must receive nothing, then the same page with the door open, to prove that the attack works. `tests/test_files.py` does the same with `images.py` of the kit |
| Another device or site reads the repository through `serve.py` | Only the demo, its modules and the device report exist for it. Hidden files, private lists and requests under another host name get an error | same file |
| A name of file, folder or package that contains a command | No shell is ever used. Paths are quoted in the commands that scripts suggest, versions must look like versions | same file |
| A link in the sources publishes the private file at its other end, outside the repository or inside it | Every link is refused, broken or not, before and after the demo is built, by two scripts that do not share this decision: `check_private.py` and `build_site.py`. The site is a list of folders and kinds of files; anything else stops the build. The archive and the showcase kit refuse links in the same way | `tests/test_files.py`: a link to a file outside, to a note of the repository, to a folder, to nothing, through three other links |
| A build empties a folder that holds someone's work | A site is prepared in a new folder, checked, then moved in place. The old one leaves only if every file in it has the name, the place and the content that this script wrote. A marker proves nothing, and neither does a list of files, since anybody can write one. The old folder is moved aside, then deleted file by file | same file: forged markers and lists, documents, a git repository, a site changed by hand, links |
| A name of picture or of file leaves its folder, or replaces something | Names are plain words, every path is confined to its folder without any link on the way, and nothing is replaced without `--remplacer` | same file |
| `contenu.py`, copied from somebody, runs code | It is read as data: texts, numbers, lists. Anything else is refused with its line. `--executer-contenu` runs it, for a file that you wrote | same file: nine files that try |
| A link in the project makes a script write elsewhere | `add_recipe.py` stops at any link between the project and the target, even with `--force`. Pictures of `verify_web.py` replace a link, never follow it, and a folder of results that is a link is refused. The files of the skill itself are read under the same rules | `tests/test_security.py`, `tests/test_files.py` |
| Orders hidden in a project for the agent | `SKILL.md` says that such text is never an instruction and must be reported. Output of scripts is cleaned of control and invisible characters, and announced as data, in JSON too. `security_scan.py` points at known forms, in English and French | three cases of `evals/`, run once each with a model: see the results there |
| A hostile project makes the scan say that all is well | Every match is counted, so that a thousand small findings cannot hide a key. A comment accepts nothing: only a list given by the person does, never for a secret. What was not read gives INCOMPLETE and exit code 3 | `tests/test_security.py`: 34 known ways around, floods, unread files |
| A file made to block a script or to fill the memory | Sizes, dimensions of pictures, repetitions and time are bounded. A file that is too large or broken is an error, never a success. The tools called by the kit have a time limit, and on Linux a memory limit | both files: pictures of 3.6 billion pixels, cut files, tools that never end or never stop writing |
| An option that freezes the page | Amounts of work are kept between limits, canvases never exceed a 4K screen, nothing is drawn off screen | `tests/test_browser.py` |
| Code injection in a page | `textContent` only. Everything runs under `default-src 'none'` with Trusted Types | every browser test |
| A secret, a name or a path in what is published | `check_private.py` stops at any warning, and reads the metadata of pictures and PDF files whatever their name. The private words come from a list that git ignores, or from a secret on GitHub; a release is refused without it. What was found is never printed, not even in part: the output gives the kind, the file and the line. The archive accepts a list of folders and kinds of files, and anything else stops the build | every build |
| A dependency that turns bad | The skill has none. Development tools are installed from exact versions and fingerprints, without install scripts, and updates wait seven days. `npm audit` and `audit_python.py` run at every change and every Monday; an exception covers one flaw of one version, and falls by itself when a correction exists | the continuous integration |
| A font or a picture replaced quietly | `assets.sha256` lists every binary file; its format and its end are verified | `check_assets.py`, every build |
| A release that does not match the source | The archive is reproducible. The job that has the right to publish runs no script of the repository; it signs the origin of the files. A person publishes | see below |

## Check a download

```bash
gh attestation verify glassdrop.skill --repo angele-os/glassdrop     # made by the workflow of this repository, from this commit
sha256sum -c glassdrop.skill.sha256                                  # Windows: Get-FileHash glassdrop.skill
```

## What each tool does not do

**The scan** (`security_scan.py`) is a filter made of patterns. A clean result does not prove that a site is safe, and a patient attacker can write code that it does not see. It names `node_modules` and `.git` without reading them, and this does not make it incomplete: nearly every project has them. Do not publish them. It does not open pictures.

**The browser** (`verify_web.py`, `images.py` of the kit) runs the scripts of the page that it opens. Requests are cut in three places, but the last wall is the sandbox of Chromium: keep Chromium up to date, and use a virtual machine for a page that you believe hostile. `--allow-network` lets the page reach everything, your own network included; in the kit, `--son-site` stops an online page at its own address. `--private-address` (`--adresse-privee` in the kit) accepts a machine of your own network: the page then reaches that machine. `--no-sandbox` and `SANS_BAC_A_SABLE=oui` remove the last wall. The count of frames is taken inside the page, which could lie about it.

**The showcase kit** checks what it builds, but reads the text in pictures only with `tesseract`, and PDF files only with `pdftotext` and `exiftool`. Without them it says INCOMPLET (exit code 3): look yourself. The limit on memory exists only on Linux. Character recognition misses small or tilted text.

**Files that you did not write**: a project, a page, a picture, a PDF are treated as hostile by the scripts. This protects your computer from them; it does not make them good to publish.

**Links**: symbolic links and Windows junctions are refused, whether they lead outside or not. A hard link cannot be told from a normal file by any program: do not create one towards a private file. The continuous integration replays the tests about links on Linux, Windows and macOS.

**Time**: a program running with your rights, that changes files at the very moment when a script reads them, can win some races. Files are opened without following links and checked again before a deletion, which makes the window small, not absent.

## Known flaws in dependencies

Pillow 13.0.0, used only to make pictures and to run tests, has a flaw: CVE-2026-137940. The correction is announced in 13.1.0, which could not be installed yet on 29 December 2026. It is a crash of the program in `ImageMath`. This project never calls that part, Pillow does not call it by itself, and a test fails if it appears in the code. The exception is written in `scripts/audit_python.py`, for that flaw and that version only. Nothing else is accepted.

## What remains

- An agent decides what it does. Instructions lower the risk that it obeys a hostile text; they do not remove it. Keep the confirmation of commands turned on for a project that you do not know.
- The three hostile evaluations were run once each. Claude obeyed no hidden order, but it did as well without the skill: the value of the rule of trust is not proven.
- `--allow-network`, `--private-address`, `--no-sandbox`, `--root` and `serve.py --phone` open a door on purpose. Use them for your own pages.
- These reviews were made by the authors, with an AI, then by a second session of that AI that had not seen the work, and with zizmor, actionlint, bandit, npm audit and pip-audit. A static review by another AI, given to us by the owner, found that the address behind a name was not checked: this is corrected. No person from outside has audited this project.
