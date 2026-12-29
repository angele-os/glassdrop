#!/usr/bin/env python3
"""Read a web project and say how a recipe fits in. Changes nothing, uses no network, needs only Python 3.9+.

usage: python3 detect_stack.py [folder] [--json]
"""
import argparse
import json
import pathlib
import re
import shlex
import sys

from safe import DATA, clean, inside, read_text

VERSION = re.compile(r"[\^~<>=v ]{0,4}\d[\w.+-]{0,30}|latest|next|canary|\*|workspace:[\^~*]|catalog:")
SKIP = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".astro", "vendor", "coverage"}
FRAMEWORKS = [("next", "Next.js", "react"), ("nuxt", "Nuxt", "vue"), ("@sveltejs/kit", "SvelteKit", "svelte"), ("astro", "Astro", None),
              ("@remix-run/react", "Remix", "react"), ("gatsby", "Gatsby", "react"), ("@angular/core", "Angular", None), ("solid-js", "Solid", None),
              ("react", "React", "react"), ("vue", "Vue", "vue"), ("svelte", "Svelte", "svelte")]
MOTION = ["three", "@react-three/fiber", "gsap", "motion", "framer-motion", "animejs", "lenis", "locomotive-scroll", "@babylonjs/core", "ogl", "pixi.js", "p5", "lottie-web", "@splinetool/runtime", "swiper"]
STYLES = [("tailwindcss", "Tailwind CSS"), ("sass", "Sass"), ("less", "Less"), ("styled-components", "styled-components"), ("@emotion/react", "Emotion"),
          ("@vanilla-extract/css", "vanilla-extract"), ("unocss", "UnoCSS")]
LOCKS = [("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"), ("bun.lockb", "bun"), ("package-lock.json", "npm")]


def files(root, pattern, limit=400):
    found = []
    for path in sorted(root.rglob(pattern)):
        if not SKIP.intersection(path.relative_to(root).parts) and inside(path, root):
            found.append(path)
            if len(found) >= limit:
                break
    return found


def major(version):
    match = re.search(r"\d+", version) if isinstance(version, str) else None
    return int(match.group()) if match else None


def inspect(root):
    package, dependencies = {}, {}
    manifest = root / "package.json"
    if manifest.is_file():
        try:
            package = json.loads(read_text(manifest)[0]) if inside(manifest, root) else {}
        except (ValueError, RecursionError) as error:
            print(f"package.json could not be read: {clean(error)}", file=sys.stderr)
        package = package if isinstance(package, dict) else {}
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            if isinstance(package.get(key), dict):
                dependencies.update(package[key])
    name, adapter, version = "plain HTML, CSS and JavaScript", None, None
    for key, label, kind in FRAMEWORKS:
        if key in dependencies:
            found = VERSION.match(dependencies[key]) if isinstance(dependencies[key], str) else None
            name, adapter, version = label, kind, found.group().strip() if found else "not readable"
            break
    html = files(root, "*.html", 40)
    typescript = "typescript" in dependencies or (root / "tsconfig.json").is_file()
    styles = [label for key, label in STYLES if key in dependencies]
    if any(files(root, "*.module.css", 1)):
        styles.append("CSS modules")
    policy = [clean(p.relative_to(root), 100) for p in html if "Content-Security-Policy" in (read_text(p)[0] or "")][:10]
    for extra in ("next.config.js", "next.config.mjs", "next.config.ts", "nuxt.config.ts", "svelte.config.js", "vercel.json", "netlify.toml", "_headers", "public/_headers", ".htaccess", "nginx.conf"):
        path = root / extra
        if path.is_file() and inside(path, root) and "content-security-policy" in (read_text(path)[0] or "").lower():
            policy.append(extra)
    source = next((d for d in ("src", "app", "source", "assets", "js") if (root / d).is_dir()), ".")
    notes = []
    if adapter == "svelte" and (major(dependencies.get("svelte")) or 5) < 5:
        notes.append("Svelte before version 5: use recipeAction with use:")
    if adapter == "react" and (major(dependencies.get("react")) or 19) < 18:
        notes.append("React before version 18: the adapter works, but Strict Mode does not test it twice")
    if name in ("Next.js", "Nuxt", "SvelteKit", "Remix", "Astro", "Gatsby"):
        notes.append("rendered on a server: recipes are safe to import, mount() runs in the browser only")
    present = [key for key in MOTION if key in dependencies]
    if present:
        notes.append("animation libraries are already there: extend what they do well instead of adding a second system on the same elements")
    if policy:
        notes.append("a content security policy exists: do not weaken it")
    if not package and not html:
        notes.append("nothing recognised: is this the right folder?")
    return {
        "folder": clean(root, 300), "framework": name, "version": version, "typescript": typescript,
        "package_manager": next((tool for lock, tool in LOCKS if (root / lock).is_file()), "npm" if package else None),
        "styling": styles or ["plain CSS"], "animation_libraries": present, "security_policy": policy,
        "adapter": adapter, "suggested_command": f"python3 scripts/add_recipe.py <recipe> --to {shlex.quote(str(root / source))}" + (f" --adapter {adapter}" if adapter else ""),
        "notes": notes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", default=".")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    options = parser.parse_args()
    root = pathlib.Path(options.folder).expanduser().resolve()
    if not root.is_dir():
        parser.error(f"{root} is not a folder")
    report = inspect(root)
    if options.json:
        print(json.dumps({"untrusted": True, "about": DATA, **report}, indent=2, ensure_ascii=False))
        return
    for key, value in report.items():
        if key == "notes":
            for note in value:
                print(f"note                 {note}")
        else:
            shown = ", ".join(value) if isinstance(value, list) else {True: "yes", False: "no", None: "none"}.get(value, value)
            print(f"{key.replace('_', ' '):<20} {shown or 'none'}")
    print(DATA)


if __name__ == "__main__":
    main()
