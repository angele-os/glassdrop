#!/usr/bin/env python3
"""Copy recipes, with the shared modules they need, into a project. Uses no network, needs only Python 3.9+.

usage: python3 add_recipe.py --list
       python3 add_recipe.py liquid-lens orbit-studio --to my-site/src [--scene watch-movement] [--adapter react] [--dry-run] [--force]

Files go to <folder>/glassdrop/, with the same layout as here, so that the imports keep working. A file that was changed by
hand in the project is never overwritten without --force. Nothing is ever written outside that folder: a link that leads
elsewhere is refused, even with --force. Nothing outside this skill is ever read: a link in the skill itself is refused too.
"""
import argparse
import os
import pathlib
import re
import sys

from safe import Refused, inside, is_link, replace, source

HOME = pathlib.Path(__file__).resolve().parent.parent
IMPORT = re.compile(r"""(?:from\s+|import\s*\(\s*|import\s+)['"](\.{1,2}/[^'"]+)['"]""")


def available(kind):
    if kind == "recipes":
        return sorted(p.name for p in (HOME / "recipes").iterdir() if (p / f"{p.name}.js").is_file())
    return sorted(p.stem for p in (HOME / kind).glob("*.js"))


def writable(target, project):
    """no link between the project and the file, and a real place inside the project"""
    step = target
    while step != project:
        if is_link(step):
            return False
        step = step.parent
    return inside(target, project)


def collect(start):
    """{file: content} for the file, everything it imports, and the types and styles next to each. Each one is a normal file of this skill, checked before it is read"""
    queue, seen = [start], {}
    while queue:
        path = queue.pop()
        if path in seen:
            continue
        seen[path] = source(path, HOME)
        for target in IMPORT.findall(seen[path].decode("utf-8")):
            queue.append(pathlib.Path(os.path.normpath(path.parent / target)))        # not resolve(): it would follow a link before the check
        for neighbour in (path.with_suffix(".css"), path.with_name(path.stem + ".d.ts")):
            if os.path.lexists(neighbour) and neighbour not in seen:
                seen[neighbour] = source(neighbour, HOME)
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recipes", nargs="*", metavar="recipe")
    parser.add_argument("--to", help="folder of the project that receives glassdrop/")
    parser.add_argument("--scene", action="append", default=[], help="also copy a 3D scene (can be repeated)")
    parser.add_argument("--adapter", choices=available("adapters"))
    parser.add_argument("--list", action="store_true", help="show what exists")
    parser.add_argument("--dry-run", action="store_true", help="show what would be copied")
    parser.add_argument("--force", action="store_true", help="overwrite files changed by hand")
    options = parser.parse_args()
    if options.list:
        for name in available("recipes"):
            title = source(HOME / "recipes" / name / "RECIPE.md", HOME).decode("utf-8").splitlines()[2]
            print(f"{name:<20} {title}")
        print(f"\nscenes:   {', '.join(available('scenes'))}\nadapters: {', '.join(available('adapters'))}")
        return
    if not options.to or not (options.recipes or options.scene or options.adapter):
        parser.error("give at least one recipe and --to <folder> (or --list)")
    for kind, wanted in (("recipes", options.recipes), ("scenes", options.scene)):
        unknown = [name for name in wanted if name not in available(kind)]
        if unknown:
            parser.error(f"unknown {kind}: {', '.join(unknown)}. Available: {', '.join(available(kind))}")
    project = pathlib.Path(options.to).expanduser().resolve()
    if not project.is_dir():
        parser.error(f"{project} is not a folder")

    starts = [HOME / "recipes" / n / f"{n}.js" for n in options.recipes] + [HOME / "scenes" / f"{n}.js" for n in options.scene]
    if options.adapter:
        starts.append(HOME / "adapters" / f"{options.adapter}.js")
    try:
        wanted = {HOME / "LICENSE": source(HOME / "LICENSE", HOME)}
        for start in starts:
            wanted.update(collect(start))
        if any(p.suffix == ".js" and p.parent.name != "adapters" for p in wanted):
            wanted[HOME / "lib" / "types.d.ts"] = source(HOME / "lib" / "types.d.ts", HOME)
    except Refused as reason:
        parser.error(f"this skill was changed, so nothing was copied: {reason}. Install it again.")
    base, copied, same, kept = project / "glassdrop", [], [], []
    refused = [t for t in (base / origin.relative_to(HOME) for origin in wanted) if not writable(t, project)]
    if refused:
        parser.error(f"{refused[0].relative_to(project)} goes through a link that leads elsewhere: nothing was written")
    for origin, content in sorted(wanted.items()):
        target = base / origin.relative_to(HOME)
        if target.is_file():
            if target.read_bytes() == content:
                same.append(target)
                continue
            if not options.force:
                kept.append(target)
                continue
        copied.append(target)
        if not options.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            if not writable(target, project):
                parser.error(f"{target.relative_to(project)} became a link: stopped")
            replace(target, content)
    for label, paths in (("would copy" if options.dry_run else "copied", copied), ("already there", same), ("CHANGED IN THE PROJECT, KEPT", kept)):
        for path in paths:
            print(f"{label}: {path.relative_to(project)}")
    if kept:
        print("Compare the kept files with the originals, then run again with --force if they can be replaced.", file=sys.stderr)
    for name in options.recipes:
        print(f"documentation: {HOME / 'recipes' / name / 'RECIPE.md'}")


if __name__ == "__main__":
    main()
