#!/usr/bin/env python3
"""Prepare the demo for static hosting (GitHub Pages) in _site/. Publishes nothing. Standard library only.

usage: python3 scripts/build_site.py [--out _site]      then: python3 scripts/serve.py --folder _site

What goes in:  a list of folders and of kinds of files, below. A link, a hidden file or a kind that is not in the list stops the build:
               a link would publish what is at its other end, even a private note of this repository.
How it goes:   the site is made in a new folder next to the destination, compared with its sources, read by check_private.py, then moved in place.
What goes away: only a site made by this script and not touched since. A marker proves nothing, since anybody can write one: each file must also
               be at a place where this script writes, with the content that it wrote. If one thing differs, nothing moves.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from browser import ROOT

sys.path.insert(0, str(ROOT / "skills/glassdrop/scripts"))
from safe import Refused, clean, is_link, source, tree  # noqa: E402

MARK = ".glassdrop-site"
PARTS = {                              # folder: (kinds that are published, kinds that stay here)
    "site": ({".html", ".css", ".js", ".svg", ".webp", ".png", ".woff2", ".txt"}, set()),            # the home page, published at the root
    "demo": ({".html", ".css", ".js", ".svg", ".webp", ".png", ".woff2", ".txt"}, set()),
    "skills/glassdrop/lib": ({".js", ".css"}, {".ts", ".md"}),
    "skills/glassdrop/recipes": ({".js", ".css"}, {".ts", ".md"}),
    "skills/glassdrop/scenes": ({".js", ".css"}, {".ts", ".md"}),
}
WORK = {"demo", "site", "home", "skills", "scripts", "tests", "docs", "evals", "node_modules", ".git", ".github", ".claude-plugin"}
POLICY = "default-src 'none'; img-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'"
LOST_PAGE = f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{POLICY}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not here | Glassdrop</title>
<h1>This page does not exist.</h1>
<p><a href="/glassdrop/">Go to Glassdrop</a></p>
</html>
"""


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def collect(root):
    """{name in the site: content}. Everything is read once, here, so that what was checked is what is written"""
    site, problems = {}, []
    for part, (kinds, stay) in PARTS.items():
        folder = root / part
        if any(is_link(step) for step in (folder, *folder.parents) if step != root and root in step.parents):
            problems.append(f"{part} goes through a link")
            continue
        files, folders, strange = tree(folder)
        problems += [f"{part}/{clean(name)} is a link or a special file" for name in strange]
        problems += [f"{part}/{clean(name)} is not expected here" for name in folders if name.split("/")[-1].startswith((".", "node_modules"))]
        for name in files:
            suffix = pathlib.PurePosixPath(name).suffix.lower()
            if suffix in kinds and not any(p.startswith(".") for p in name.split("/")):
                site[name if part == "site" else f"{part}/{name}"] = source(folder / name, root)
            elif suffix not in stay and "__pycache__" not in name:
                problems.append(f"{part}/{clean(name)} is not a kind of file that is published")
    if problems:
        raise Refused("nothing was built:\n  " + "\n  ".join(problems[:20]))
    site["LICENSE"] = source(root / "LICENSE", root)
    site["404.html"] = LOST_PAGE.encode("utf-8")
    site[".nojekyll"] = b""
    return site


def belongs(name):
    """a place where this script writes"""
    return name in {"LICENSE", "index.html", "favicon.svg", "404.html", ".nojekyll", MARK} or any(re.fullmatch(re.escape("assets" if part == "site" else part) + r"/(?:[\w-][\w.-]*/)*[\w-][\w.-]*", name) and pathlib.PurePosixPath(name).suffix.lower() in kinds for part, (kinds, _) in PARTS.items())


def destination(out):
    """checked before any work. Nothing on the way may be a link, except the ones that the system itself puts at the root of the disk (/tmp on macOS)"""
    out, home = pathlib.Path(os.path.abspath(out)), pathlib.Path.home().resolve()
    for step in (out, *out.parents):
        if is_link(step) and step.parent != pathlib.Path(out.anchor):
            raise Refused(f"{out} goes through a link ({step}): give the real path")
    real = out.resolve()
    if real in (home, ROOT) or real in home.parents or real in ROOT.parents or (ROOT in real.parents and real.relative_to(ROOT).parts[0] in WORK):
        raise Refused(f"{out} holds your work: choose a new folder")
    if is_link(out) or (os.path.lexists(out) and not out.is_dir()):
        raise Refused(f"{out} exists and is not a folder")
    return out


def differences(folder):
    """why this folder is not exactly a site made by this script; an empty list when it is"""
    files, folders, strange = tree(folder)
    try:
        made = json.loads(source(folder / MARK, folder, 5_000_000))["files"]
        made = {str(name): str(value) for name, value in made.items()}
    except (Refused, ValueError, KeyError, TypeError, AttributeError):
        return ["it has no valid list of its files"], {}
    reasons = [f"{clean(name)} is a link" for name in strange]
    for name in files:
        if name == MARK:
            continue
        if name not in made or not belongs(name):
            reasons.append(f"{clean(name)} was not made by this script")
        elif fingerprint(source(folder / name, folder)) != made[name]:
            reasons.append(f"{clean(name)} was changed")
    parents = {str(parent) for name in files for parent in pathlib.PurePosixPath(name).parents}
    return reasons + [f"{clean(name)}/ was added" for name in folders if name not in parents], made


def place(new, out):
    """`new` takes the place of `out`. The old site is moved aside first, then deleted file by file, and only what is still identical"""
    old = None
    if out.is_dir() and any(out.iterdir()):
        reasons, made = differences(out)
        if reasons:
            raise Refused(f"{out} is not exactly a site made by this script ({'; '.join(reasons[:4])}). Nothing was touched: choose another folder, or remove it yourself")
        old = pathlib.Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}.old-"))
        old.rmdir()
        os.rename(out, old)
    elif out.is_dir():
        out.rmdir()
    try:
        os.rename(new, out)
    except OSError:
        if old:
            os.rename(old, out)
        raise
    if old:
        for name in tree(old)[0]:
            if name == MARK or (belongs(name) and fingerprint(source(old / name, old)) == made.get(name)):
                (old / name).unlink()
        for name in sorted(tree(old)[1], reverse=True) + ["."]:
            try:
                (old / name).rmdir()
            except OSError:
                print(f"note: something arrived during the build, so {old} was kept")
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(ROOT / "_site"))
    options = parser.parse_args()
    new = None
    try:
        out = destination(options.out)
        site = collect(ROOT)
        site[MARK] = json.dumps({"made_by": "scripts/build_site.py", "files": {name: fingerprint(data) for name, data in site.items()}}, indent=0).encode("utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        new = pathlib.Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}.new-"))
        for name, data in site.items():
            (new / name).parent.mkdir(parents=True, exist_ok=True)
            (new / name).write_bytes(data)
        files, _, strange = tree(new)
        if strange or set(files) != set(site) or any(source(new / name, new) != data for name, data in site.items()):
            raise Refused("the site that was written is not the one that was prepared")
        check = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/check_private.py"), str(new)], capture_output=True, text=True, encoding="utf-8", check=False, timeout=600)
        if check.returncode:
            raise Refused(f"the site was built, but it must not be published, so it was not put in place:\n{check.stdout}{check.stderr}")
        new.chmod(0o755)
        place(new, out)
    except Refused as reason:
        raise SystemExit(f"error: {reason}") from None
    finally:
        if new and new.is_dir():       # our own new folder, that nobody else knows: the only one removed as a whole
            shutil.rmtree(new, ignore_errors=True)
    print(f"{out}  {sum(map(len, site.values())) / 1_048_576:.1f} MB, {len(site)} files, checked")


if __name__ == "__main__":
    main()
