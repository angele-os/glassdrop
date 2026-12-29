#!/usr/bin/env python3
"""Change the version everywhere: python3 scripts/set_version.py 1.0.0 [--date 2027-01-05]      (standard library only)

SKILL.md, the plugin manifest, package.json, package-lock.json, and the first section of CHANGELOG.md. Makes no commit and no tag.
"""
import argparse
import datetime
import json
import re

from browser import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    options = parser.parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?", options.version):
        parser.error("use semantic versions: 1.2.3 or 1.2.3-rc.1")
    page = ROOT / "skills/glassdrop/SKILL.md"
    text = page.read_text(encoding="utf-8")
    old = re.search(r'^  version: "([^"]+)"$', text, re.M).group(1)
    page.write_bytes((text.replace(f'  version: "{old}"', f'  version: "{options.version}"', 1)).encode("utf-8"))
    for name in (".claude-plugin/plugin.json", "package.json", "package-lock.json"):
        path = ROOT / name
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            data["version"] = options.version
            if "packages" in data:
                data["packages"][""]["version"] = options.version
            text = json.dumps(data, indent=2, ensure_ascii=False)
            text = re.sub(r"\[\s+(\"[^\[\]{}]*?\")\s+\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m.group(1)) + "]", text) if name.startswith(".") else text
            path.write_bytes((text + "\n").encode("utf-8"))
    log = ROOT / "CHANGELOG.md"
    text = log.read_text(encoding="utf-8")
    section = "Unreleased" if re.search(r"^## \[Unreleased\]", text, re.M) else old
    log.write_bytes((re.sub(rf"^## \[{re.escape(section)}\].*$", f"## [{options.version}] - {options.date}", text, count=1, flags=re.M)).encode("utf-8"))
    print(f"{old} -> {options.version}: SKILL.md, plugin.json, package.json, package-lock.json, CHANGELOG.md")


if __name__ == "__main__":
    main()
