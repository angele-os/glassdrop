#!/usr/bin/env python3
"""Refuse to publish private information: python3 scripts/check_private.py [folder] [--release]      (standard library only)

1. No link anywhere, not even broken, not even one that stays in the repository: a tool that copies follows it, and publishes a private note.
   security_scan.py on every file: here every warning stops the check, and so does a file that could not be read.
2. Your private words (clients, people, machines), one per line in interdits.txt or private-words.txt, which git ignores.
   Without a list the result says INCOMPLETE. With --release that is an error: nothing is released before the names were looked for.
   On GitHub the list comes from the secret PRIVATE_WORDS. The words are never printed, only their number in the list.
3. Metadata inside pictures and PDF files. A kind of picture that this script cannot read is an error too.
4. Files that must never be there: keys, environment files, databases, archives, editor backups.
"""
import argparse
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/glassdrop/scripts"))
from safe import Refused, clean, is_link, source  # noqa: E402

# made by tools, ignored by git, never published. Only at these places: a folder named "results" inside the demo is read like any other
SKIP = {"node_modules", ".git", "dist", "_site", "checks", ".venv", "venv", "evals/results"}
LARGEST = 50_000_000
FORBIDDEN = {".pem", ".key", ".p12", ".pfx", ".kdbx", ".sqlite", ".db", ".zip", ".7z", ".rar", ".gz", ".tar", ".bak", ".orig", ".swp", ".log", ".pyc", ".mov", ".mp4", ".psd", ".blend"}
PICTURES = {".webp", ".png", ".jpg", ".jpeg", ".jfif", ".svg", ".gif", ".avif", ".heic", ".tif", ".tiff", ".bmp", ".pdf"}


def walk(root):
    """(files, links and special files) that could be published, as relative names; links are never followed"""
    files, strange, skip = [], [], SKIP if root == ROOT else set()
    for here, folders, names in os.walk(root, followlinks=False):
        for name in [*folders, *names]:
            path = pathlib.Path(here) / name
            place = path.relative_to(root).as_posix()
            if is_link(path):
                strange.append(place)
            elif name in names:
                (files if path.is_file() else strange).append(place)
        folders[:] = [n for n in folders if not is_link(pathlib.Path(here) / n) and (pathlib.Path(here) / n).relative_to(root).as_posix() not in skip and n != "__pycache__"]
    return sorted(files), sorted(strange)


def links_in_git(root):
    """names of the links that git knows. On Windows, git can write a link as a small text file: only its own list tells"""
    if not (root / ".git").exists():
        return []
    try:
        result = subprocess.run(["git", "-C", str(root), "-c", "core.fsmonitor=false", "ls-files", "-s", "-z"], capture_output=True, check=False, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [entry.split("\t", 1)[1] for entry in result.stdout.decode("utf-8", "replace").split("\0") if entry.startswith("120000 ")]


def metadata(path):
    """what is hidden in a picture. The kind is decided by the content: a name can lie, or be written in capitals"""
    data, found = source(path, path.parent, LARGEST), []

    def marks(*pairs):
        found.extend(name for mark, name in pairs if mark in data and name not in found)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        at = 12
        while at + 8 <= len(data):
            kind, size = data[at:at + 4], struct.unpack("<I", data[at + 4:at + 8])[0]
            if kind in (b"EXIF", b"XMP ", b"ICCP"):
                found.append(kind.decode().strip())
            at += 8 + size + size % 2
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        at = 8
        while at + 8 <= len(data):
            size, kind = struct.unpack(">I", data[at:at + 4])[0], data[at + 4:at + 8]
            if kind in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
                found.append(kind.decode())
            at += 12 + size
    elif data[:3] == b"\xff\xd8\xff":
        marks((b"Exif\x00", "EXIF"), (b"http://ns.adobe.com/xap", "XMP"), (b"Photoshop 3.0", "IPTC"))
        if re.search(rb"\xff\xfe[\x00-\x7f]", data[:65536]):
            found.append("comment")
    elif data[:4] == b"GIF8":
        marks((b"\x21\xfe", "comment"), (b"XMP DataXMP", "XMP"))
    elif data[4:12] in (b"ftypavif", b"ftypavis", b"ftypmif1", b"ftypheic"):
        marks((b"Exif", "EXIF"), (b"application/rdf+xml", "XMP"))
    elif data[:5] == b"%PDF-":
        marks((b"/Author", "author"), (b"/Creator", "creator"), (b"/Producer", "producer"), (b"<x:xmpmeta", "XMP"), (b"/EmbeddedFile", "attached file"), (b"/ObjStm", "compressed objects that this script cannot read"))
    elif path.suffix.lower() == ".svg":
        marks((b"<metadata", "metadata"), (b"inkscape", "Inkscape"), (b"sodipodi", "Sodipodi"), (b"Adobe", "Adobe"))
    else:
        found.append("unknown")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", default=str(ROOT))
    parser.add_argument("--release", action="store_true", help="the list of private words is required")
    options = parser.parse_args()
    root = pathlib.Path(options.folder).resolve()
    problems = 0
    command = [sys.executable, str(ROOT / "skills/glassdrop/scripts/security_scan.py"), str(root), "--strict", "--skip", ",".join(f"./{name}" for name in sorted(SKIP) if root == ROOT)]
    if root == ROOT:
        command += ["--accept", str(ROOT / "scripts/accepted.txt")]
    files, strange = walk(root)
    for name in sorted({*strange, *links_in_git(root)}):
        print(f"error: {clean(name)} is a link or a special file: put a real file, or remove it")
        problems += 1
    words = next((p for p in (ROOT / "interdits.txt", ROOT / "private-words.txt") if p.is_file()), None)
    with tempfile.TemporaryDirectory() as private:
        if not words and os.environ.get("PRIVATE_WORDS", "").strip():
            words = pathlib.Path(private) / "PRIVATE_WORDS"
            words.write_text(os.environ["PRIVATE_WORDS"], encoding="utf-8")
        listed = [line.strip() for line in words.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")] if words else []
        many = len(listed)
        for number, word in enumerate(listed, 1):
            try:
                re.compile(word)
            except re.error:
                print(f"error: word {number} of your list is not a valid expression")
                return 1
        if many:
            command += ["--words", str(words)]
        environment = {k: v for k, v in os.environ.items() if k != "PRIVATE_WORDS"}
        if subprocess.run(command, check=False, env=environment).returncode:
            problems += 1
    pictures = 0
    hidden = [re.compile(word, re.I) for word in listed]
    for place in files:
        path, name = root / place, clean(place, 300)
        for word in hidden:
            name = word.sub("[hidden]", name)
        if path.suffix.lower() in FORBIDDEN or path.name.startswith(".env") or path.name in ("id_rsa", "id_ed25519", ".DS_Store"):
            print(f"error: {name} must not be published")
            problems += 1
        if path.suffix.lower() in PICTURES:
            pictures += 1
            try:
                kinds = metadata(path)
            except Refused as reason:
                print(f"error: {reason}")
                kinds, problems = [], problems + 1
            for what in kinds:
                print(f"error: {name}: this is not a picture that can be checked" if what == "unknown" else f"error: {name} contains {what} data")
                problems += 1
    print(f"{pictures} pictures read, {'nothing hidden in them' if not problems else 'see above'}")
    if many:
        print(f"private words: {many} looked for")
    else:
        print(f"{'error' if options.release else 'INCOMPLETE'}: no list of private words (interdits.txt). The names of your clients, people and machines were NOT looked for.")
        problems += options.release
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
