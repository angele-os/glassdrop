#!/usr/bin/env python3
"""Check every binary file against the list kept in assets.sha256: python3 scripts/check_assets.py [--update]      (standard library only)

Nobody can read a font or a picture in a review, so a changed one must be visible. Each file must be in the list with the right
fingerprint, be what its name says, and end where its format ends: data can be hidden after the end of a picture.
Use --update after a wanted change, then read the difference of assets.sha256 before you commit it.
"""
import argparse
import hashlib
import pathlib
import struct
import sys

from check_private import walk

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "assets.sha256"
KNOWN = {".woff2", ".webp", ".png"}


def end(suffix, data):
    """where the format says that the file ends; None when the file is not of this format"""
    if suffix == ".woff2" and data[:4] == b"wOF2":
        return struct.unpack(">I", data[8:12])[0]
    if suffix == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return 8 + struct.unpack("<I", data[4:8])[0]
    if suffix == ".png" and data[:8] == b"\x89PNG\r\n\x1a\n":
        at = 8
        while at + 12 <= len(data):
            size, kind = struct.unpack(">I", data[at:at + 4])[0], data[at + 4:at + 8]
            at += 12 + size
            if kind == b"IEND":
                return at
    return None


def binaries(root):
    for place in walk(root)[0]:              # the same files as check_private.py, so that both look at what git would publish
        path = root / place
        data = path.read_bytes()
        if path.suffix in KNOWN or b"\0" in data[:4096]:
            yield place, path.suffix, data


def check(root, known):
    problems, seen = [], {}
    for name, suffix, data in binaries(root):
        seen[name] = hashlib.sha256(data).hexdigest()
        if suffix not in KNOWN:
            problems.append(f"{name}: a binary file of a kind that is not expected here")
        elif (stop := end(suffix, data)) is None:
            problems.append(f"{name}: this is not a real {suffix[1:]} file")
        elif stop != len(data):
            problems.append(f"{name}: {len(data) - stop} bytes after the end of the {suffix[1:]} data")
        if name not in known:
            problems.append(f"{name}: not in the list")
        elif known[name] != seen[name]:
            problems.append(f"{name}: changed since the list was made")
    problems += [f"{name}: in the list, but missing" for name in known if name not in seen]
    return seen, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update", action="store_true", help="write the list again from the files")
    options = parser.parse_args()
    known = {}
    if LIST.is_file() and not options.update:
        known = {line[66:]: line[:64] for line in LIST.read_text(encoding="utf-8").splitlines() if line}
    seen, problems = check(ROOT, known)
    if options.update:
        LIST.write_bytes(("".join(f"{digest}  {name}\n" for name, digest in seen.items())).encode("utf-8"))
        problems = [p for p in problems if not p.endswith("not in the list")]
    for problem in problems:
        print(f"error: {problem}")
    print(f"{len(seen)} binary files, {f'{len(problems)} problems' if problems else 'all as listed'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
