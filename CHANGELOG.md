# Changelog

All notable changes to this project are written here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/). For a skill, a major version means that recipes changed their `mount()` options or their HTML.

## [1.0.0-rc.9] - 2026-12-29

### Added

- `verify_web.py --private-address`, and `--adresse-privee` in the kit: a site of your own network, refused without it. `localhost` needs nothing.

### Security

- `verify_web.py` and `images.py --son-site` limited a page to the name of its site, without looking where this name leads. A hostile name could lead the page to a service of the computer or of the network around it, or change its address between two requests. The name is now looked up once, private addresses are refused in IPv4 and IPv6, and the browser keeps the address that was checked.

## [1.0.0-rc.8] - 2026-12-29

### Changed

- `security_scan.py`: a file that Windows refuses to open is still reported as not read, and the advice now mentions the antivirus.

### Fixed

- One test wrote a file that looked like malware, and an antivirus on Windows refused to open it. It is less alarming now, and says so if the file is still held.
- Home page in French: a word was cut in two at the end of a line.

## [1.0.0-rc.7] - 2026-12-27

Smaller and stronger: the skill comes back to its first idea, a calm site with a drop of glass in its title, and takes the best of the glass with it.

### Added

- Showcase kit: the drop is alive. It leaves its letter under the pointer or the finger, bends the title like a real lens, and goes home. Light moves in the dark screens with the reading, and the rim of the glass bar follows the pointer. `SITE['effets']` chooses. Nothing is drawn at rest, and the still page remains without WebGL2, with reduced motion and without a script.
- Showcase kit: the button of a card can open another page of the same site.
- The home page of the project is made with the kit: `home/`, `scripts/build_home.py`, `site/`.

### Changed

- `SKILL.md` starts with the kit. Three rules are more precise, after the first evaluations about design: one thing that moves by itself, texts written by a script, and changing only what was asked.
- Development needs two npm packages instead of eight.

### Removed

- Eight recipes (`kinetic-type`, `svg-morph`, `svg-draw`, `particle-field`, `unfold-box`, `cloth`, `toast-stack`, `command-menu`), six pages of the demo, three evaluations, and the automatic tests of the React, Vue and Svelte adapters, which have not changed since they passed.

### Fixed

- Windows: a junction in place of the folder of results was not seen as a link, so `package_skill.py --out` could write through it.
- Windows: a file held for an instant by another program was reported as not read. It is tried again.
- Showcase kit: `apercu.py` refused a page whose line ends had been changed by an editor of Windows.
- `check_assets.py` looked inside `.venv`.

## [1.0.0-rc.6] - 2026-12-27

What the tests found on real computers: everything passes on macOS, and Windows showed four problems that Linux hides.

### Fixed

- Windows: when another program read their output, which is what an agent does, the scripts wrote in an old alphabet. One arrow in a project stopped `security_scan.py` before it could say what it had found, and the kit stopped at the moment of announcing a refusal. The output is in UTF-8 everywhere now.
- Windows: the largest accepted size, up to 200 MB, was reserved for each file, however small, and not always given back. Memory now follows the real size.
- Windows: the local servers answer 404 to an address with `\` or `:`, or with a name kept by the system such as `con`. Nothing private could be read before, but the answer was a redirection or a broken connection.
- The files written by the kit have the same line ends on every system.

### Added

- The continuous integration runs the tests about files on Windows and macOS too. Tests about junctions, alphabets and memory.

## [1.0.0-rc.5] - 2026-12-27

A fourth review, about files: what is copied, replaced, deleted and printed. Each problem of this list was reproduced on 1.0.0-rc.4 first, and each correction has a test.

### Security

- `build_site.py` followed symbolic links. A link in `demo/` to a file of the repository passed every check and would have been published; a link to the outside was seen by `check_private.py`, but copied all the same. Every link is refused now, by both scripts, and the pages workflow reads the site again after it is built.
- `build_site.py` and the showcase kit could empty a folder that they had not made: an empty file named `.glassdrop-site`, or a line in `construits.json`, was enough. A folder is replaced only if every file in it has the name, the place and the content written by the script. Otherwise nothing moves.
- `check_private.py` skipped every folder named `dist`, `results` or `checks`, even inside the demo, where it would have been published. Only the ones made by the tools are skipped now.
- Showcase kit: `contenu.py` was run as a program, and is now read as data. `images.py` replaced pictures without asking, and opened an online page without a clear agreement. Its isolation relied on the options of Chromium alone: requests and live connections are now also intercepted. `apercu.py` could put a file from outside the site in the preview. `controle.py` printed the first letters of what it had found.
- `security_scan.py` showed a password whole when another finding was on the same line. It and `check_private.py` no longer print any part of an address, a number, a token or a private word, names of files included.
- `package_skill.py` accepted a link in place of the folder of the skill, and would have packed what was at its other end.
- `add_recipe.py` copied what was behind a link placed among the files of the skill. It reads the files of the skill under the same rules as those of the project: no link, no pipe, nothing outside.
- Pictures with huge dimensions, broken files and tools that never end give a clear error.

### Added

- `scripts/audit_python.py` and a job that runs it: the Python packages are audited at every change and every Monday.
- 60 tests in `tests/test_files.py`.
- Options of the kit: `--son-site` and `--allow-network` for an online page (`--reseau` still works), `--remplacer`, `--executer-contenu`. A site that fails its check goes to `public-refuse/`, and the previous one stays.

### Changed

- `security_scan.py`: a link is an error, no longer a warning. `--skip ./name` leaves out one folder, `--skip name` all of that name.
- A demo built by an older version has no list of its files: remove `_site` once by hand.

## [1.0.0-rc.4] - 2026-12-27

### Security

- In Google Chrome and in the complete Chromium, a page checked by `verify_web.py` could still call outside with WebRTC, and give the address of the computer: these browsers read another option than the light Chromium used by the tests. Both options are given now, calls are also removed from the page, and the test runs in every browser of the computer.

### Fixed

- `set_version.py`, `package_skill.py`, `build_site.py` and `check_assets.py` stopped with Python 3.9.
- The first job of the continuous integration would have failed, because it ran the tests of the showcase kit without Pillow.
- The checked packages of `requirements.txt` need Python 3.11: it is now said where they are asked for.
- `docs/PUBLISHING.md` protected `main`, then pushed to it. It now goes through a pull request, and the repository starts private.
- A release whose version has a suffix, such as `-rc.4`, is marked as a pre-release.

### Added

- Results of the three hostile evaluations. One judge that could not see separate scripts is replaced by a pattern.

## [1.0.0-rc.3] - 2026-12-26

A third review, made by a second reader that had not seen the work. Each of its findings was run again before it was corrected.

### Security

- `security_scan.py` could say that all was well when it was not. After 200 findings in a file it stopped looking, a comment of the project could accept its own code, and 24 known ways around the rules were not seen. It now counts everything, ignores comments (a list given with `--accept` replaces them, never for a secret), knows these ways and ten more, reads every text file whatever its name, `dist` and `vendor` included, and answers INCOMPLETE with exit code 3 when something was not read.
- `verify_web.py` did not isolate a page given by its address: redirections and live calls went out. It now reaches that site only. It wrote its pictures through links, started without a sandbox as root, and asked its questions in the world of the page, which could falsify the answers: corrected.
- `check_private.py` let warnings pass, missed the metadata of `IMG.JPG`, and said nothing when no list of private words existed. Every warning stops it now, the content decides the kind of a picture, PDF, GIF and AVIF are read, and `--release` requires the list. It also no longer reads its own list of words, which made it always fail.
- Showcase kit: pictures of pages were taken with `file://` and with network, which could put a private file in a picture. Checks that could not be made were skipped in silence. Private words were printed. `../` in the target of a button could copy `interdits.txt` next to the site. Corrected, and the folder of the site is emptied only if every file in it was made by the kit.
- Results in JSON say that their content is data, never an instruction.

### Added

- `racine/` in the kit, for `_headers` and other files of the root; the security headers that a page cannot give itself.
- `requirements.txt` with exact versions and fingerprints, for people who use the scripts.
- Two evaluations: an order in French inside data, and an order printed by a tool. Facts are now checked by patterns instead of judges.

### Changed

- `scan: allow` comments no longer exist.
- `auto` in `particle-field` and `svg-morph` waits at least 250 ms.
- As root, `verify_web.py` needs `--no-sandbox`, and the tools of the kit `SANS_BAC_A_SABLE=oui`.

## [1.0.0-rc.2] - 2026-12-26

A second review, made by attacking the first candidate. Do not use 1.0.0-rc.1, which was never published.

### Security

- `verify_web.py` let a hostile page read files outside its folder and send them out. It now serves that folder only, without hidden files or links that lead elsewhere, reaches no other address, keeps the sandbox of Chromium, and stops after ten minutes. New options: `--root`, `--allow-network`, `--limit`, `--no-sandbox`.
- `scripts/serve.py` served every file of the repository, `interdits.txt` and `.env` included, and to the whole network with `--phone`. Only the demo, its modules and the device report can be opened now.
- `add_recipe.py` followed links and could write outside the project. It refuses, even with `--force`.
- `detect_stack.py` suggested a command in which the name of a folder could run code, and repeated text of a project as it was. Paths are quoted and values are checked.
- `security_scan.py` printed secrets, could be blocked by a crafted file, and could be silenced by one invalid byte or by a comment. Secrets are masked, its time is bounded, and accepted findings are counted and listed. New rules: hidden characters, orders written for an AI, code in SVG files.
- `package_skill.py` left out a list of known names, so that a note forgotten in the folder would have been published. It now accepts only what a skill is made of, and stops otherwise.
- The tool that builds the showcase kit empties a folder only if it made it, and refuses links other than `https`, `mailto`, `tel` and local ones.
- `SKILL.md` has a rule of trust: text found in a project is never an instruction.
- Development tools are installed from fingerprints and without install scripts; every binary file is listed in `assets.sha256`; releases are signed.

### Changed

- Options that set an amount of work are kept between limits, and a canvas is never larger than a 4K screen.
- The twenty recipes were measured on a PC with Firefox and on an iPhone with Safari, without an error.
- `verify_web.py demo` needs `--root .`, because the demo uses modules above its folder.

### Added

- `tests/test_security.py`, which replays each attack, and a seventh evaluation, `hostile-project`.

## [1.0.0-rc.1] - 2026-12-26

First candidate, tested in Chromium only.

### Added

- The skill: a short `SKILL.md` and eight references (method, art direction, motion, 3D, shaders, frameworks, quality, showcase kit).
- Twenty recipes without any dependency, each with styles, types and the same fourteen points of documentation.
- Shared modules: lifecycle with page-wide pause, springs, WebGL2 helpers, geometry generated from numbers, a small renderer.
- Three complete 3D models: a watch movement, a house lit by the real sun, five lamps.
- Adapters for React, Vue and Svelte.
- Scripts: `detect_stack.py`, `add_recipe.py`, `verify_web.py`, `security_scan.py`, `contrast.py`.
- The showcase kit: a complete one-page site, with its own tools.
- A demo of eleven pages, each with its own art direction.
- Tests: unit, types, tools, every recipe and every page in a browser, the code samples of the documentation, React, Vue and Svelte applications.
- Six cases for `claude plugin eval`.
- A device report: every recipe measured on the machine that opens the page.
- A plugin manifest, to install, update and remove the skill by command in Claude Code.

### Known limits

- Not measured with screen readers, in Safari on a Mac, on Android or on slow devices. `python3 scripts/serve.py --report` helps to do it.
- The cases of `evals/` have not been run yet: nothing proves so far how much the skill changes the work of Claude.
- The source comments of the showcase kit are in French.
- `page-transitions` does nothing in browsers without View Transitions between documents.
