#!/usr/bin/env python3
"""Build dist/glassdrop.skill, a zip that contains the folder glassdrop/ and nothing else.

usage: python3 scripts/package_skill.py [--out dist] [--check]        (standard library only)

The same files always give the same archive: fixed order, dates and permissions. (Two different versions of Python may compress
differently: compare glassdrop.files.sha256, which lists the fingerprint of every file.) --check builds twice, compares, unpacks
the archive in a temporary folder and validates it there.
"""
import argparse
import hashlib
import io
import pathlib
import sys
import tempfile
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from validate_skill import ROOT, check  # noqa: E402

sys.path.insert(0, str(ROOT / "skills/glassdrop/scripts"))
from safe import folder_for_results, is_link, replace, source  # noqa: E402

SKILL = ROOT / "skills/glassdrop"
# results of the tools and of the systems, left out silently
IGNORED = {"__pycache__", ".DS_Store", "Thumbs.db", "desktop.ini", "public", "public-refuse", "verif", "construits.json"}
# what a skill is made of. Anything else stops the build: a note, a list of words or a key must never leave by accident
FOLDERS = {"adapters", "assets", "lib", "recipes", "references", "scenes", "scripts"}
KINDS = {".md", ".py", ".js", ".ts", ".css", ".html", ".svg", ".webp", ".png", ".woff2"}
SINGLE = {"LICENSE", *(f"assets/showcase-kit/{name}" for name in (".gitignore", "images.json", "titre.json", "interdits_exemple.txt", "fichiers/LISEZMOI.txt", "fonts/LICENCE_Inter.txt", "pc3d/lampes.json", "requirements.txt", "racine/_headers")), "scripts/requirements.txt"}


def files():
    unexpected = [f"{step} (link)" for step in (SKILL, SKILL.parent) if is_link(step)]        # the folder itself: everything in it would come from elsewhere
    for path in sorted(SKILL.rglob("*"), key=lambda p: p.relative_to(SKILL).as_posix()):
        name, parts = path.relative_to(SKILL).as_posix(), path.relative_to(SKILL).parts
        if is_link(path):
            unexpected.append(f"{name} (link)")
        elif path.is_file() and not IGNORED.intersection(parts):
            hidden = any(part.startswith(".") for part in parts)
            if name in SINGLE or name == "SKILL.md" or (parts[0] in FOLDERS and len(parts) > 1 and path.suffix in KINDS and not hidden):
                yield path, f"{SKILL.name}/{name}"
            else:
                unexpected.append(name)
    if unexpected:
        raise SystemExit("error: not expected in the skill, so nothing was built. Move them, or add them to package_skill.py:\n" + "\n".join(f"  {name}" for name in unexpected))


def build():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, name in files():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            runs = path.parent.name == "scripts" and path.suffix == ".py"
            info.external_attr = (0o100755 if runs else 0o100644) << 16
            archive.writestr(info, source(path, SKILL))
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(ROOT / "dist"))
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    problems, _ = check(SKILL)
    if problems:
        print("\n".join(f"error: {p}" for p in problems))
        return 1
    data, out = build(), folder_for_results(options.out)
    if options.check:
        if data != build():
            print("error: two builds are different")
            return 1
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                unsafe = [n for n in archive.namelist() if n.startswith("/") or ".." in n.split("/") or not n.startswith(f"{SKILL.name}/")]
                if unsafe or archive.testzip():
                    print(f"error: bad entries {unsafe}")
                    return 1
                archive.extractall(folder)
            problems, _ = check(pathlib.Path(folder) / SKILL.name)
            if problems:
                print("\n".join(f"error in the archive: {p}" for p in problems))
                return 1
    target = out / f"{SKILL.name}.skill"
    replace(target, data)
    digest = hashlib.sha256(data).hexdigest()
    replace(out / f"{SKILL.name}.skill.sha256", f"{digest}  {target.name}\n".encode("utf-8"))
    listing = "".join(f"{hashlib.sha256(source(path, SKILL)).hexdigest()}  {name}\n" for path, name in files())
    replace(out / f"{SKILL.name}.files.sha256", listing.encode("utf-8"))
    print(f"{target}  {len(data) / 1024:.0f} kB, {listing.count(chr(10))} files{', checked' if options.check else ''}\nsha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
