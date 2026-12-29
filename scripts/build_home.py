#!/usr/bin/env python3
"""Make the home page of the project with the showcase kit: python3 scripts/build_home.py [--check]

home/ (texts and pictures) + the kit of the skill -> site/, which is kept in the repository so that anybody can open it without installing anything.
--check writes nothing: exit code 1 if site/ is no longer what home/ gives. Needs Pillow. Deletes nothing: a file that is no longer made is named.
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/glassdrop/scripts"))
from safe import replace, source, tree  # noqa: E402

KIT, HOME, SITE = ROOT / "skills/glassdrop/assets/showcase-kit", ROOT / "home", ROOT / "site"
EXAMPLES = ("brume.webp", "galet.webp", "carnet-jour.webp", "carnet-mois.webp")
MADE = ("__pycache__", "public", "public-refuse", "verif", "construits.json", "interdits.txt")


def copy(origin, target, leave=()):
    files, _, strange = tree(origin)
    if strange:
        raise SystemExit(f"error: {origin.name}/{strange[0]} is a link or a special file")
    for name in files:
        if name.split("/")[-1] not in leave and not set(name.split("/")) & set(MADE):
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            replace(target / name, source(origin / name, origin))


def build(folder):
    """{name: content} of the home page"""
    kit = pathlib.Path(folder) / "kit"
    kit.mkdir()
    copy(KIT, kit, EXAMPLES)
    copy(HOME, kit)
    (kit / "interdits.txt").write_text("# nothing: check_private.py reads the result with the real list\n", encoding="utf-8")
    result = subprocess.run([sys.executable, str(kit / "build.py"), "--reduit"], cwd=kit, capture_output=True, text=True, encoding="utf-8", check=False, timeout=600)
    if result.returncode:
        raise SystemExit(f"error: the kit refused\n{result.stdout}{result.stderr}")
    made = kit / "public"
    return {name: source(made / name, made) for name in tree(made)[0] if name not in ("404.html", "assets/css/404.css", "robots.txt", "sitemap.xml", "_headers")}      # these are for a site at the root of a domain


def comparable(name, data):
    """a picture can be compressed differently by another version of Pillow: its place is enough. In the page, so are the marks that follow"""
    if not name.endswith((".html", ".css", ".js", ".svg", ".txt")):
        return b""
    return re.sub(rb"\?v=[0-9a-f]{10}", b"", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        wanted = build(os.path.realpath(folder))
    present = {name: source(SITE / name, SITE) for name in tree(SITE)[0]} if SITE.is_dir() else {}
    extra = sorted(set(present) - set(wanted))
    late = sorted(n for n, data in wanted.items() if n not in present or comparable(n, data) != comparable(n, present[n]))
    for name in extra:
        print(f"error: site/{name} is not made any more: remove it")
    if options.check:
        for name in late:
            print(f"error: site/{name} is not up to date: python3 scripts/build_home.py")
    else:
        for name, data in wanted.items():
            (SITE / name).parent.mkdir(parents=True, exist_ok=True)
            replace(SITE / name, data)
        print(f"site/: {len(wanted)} files, {sum(map(len, wanted.values())) / 1_048_576:.2f} MB")
    return 1 if extra or (options.check and late) else 0


if __name__ == "__main__":
    sys.exit(main())
