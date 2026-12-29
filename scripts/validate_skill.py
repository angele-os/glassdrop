#!/usr/bin/env python3
"""Check that the skill follows the Agent Skills format and that its documentation matches its code.

usage: python3 scripts/validate_skill.py [skill folder]        (standard library only)
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/glassdrop/scripts"))
from safe import is_link  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
POINTS = ["Goal", "Result", "Use it for", "Technologies", "Code", "Architecture", "Options", "Integration", "Performance", "Limits", "Responsive", "Accessibility", "Reduced motion", "Without support"]


def frontmatter(text):
    """the small part of YAML that the format needs: key: value, quoted text, one level of nesting"""
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None, text
    data, parent = {}, None
    for line in match.group(1).splitlines():
        found = re.match(r"^(\s*)([\w-]+):\s*(.*)$", line)
        if not found:
            raise ValueError(f"line not understood: {line}")
        indent, key, value = found.groups()
        value = json.loads(value) if value.startswith('"') else value
        if indent:
            data[parent][key] = value
        elif value == "":
            data[key], parent = {}, key
        else:
            data[key] = value
    return data, text[match.end():]


def check(skill):
    problems = []

    def need(condition, message):
        if not condition:
            problems.append(message)
    page = skill / "SKILL.md"
    if not page.is_file():
        return ["SKILL.md is missing"], {}
    text = page.read_text(encoding="utf-8")
    try:
        data, body = frontmatter(text)
    except ValueError as error:
        return [f"SKILL.md: {error}"], {}
    if data is None:
        return ["SKILL.md has no frontmatter"], {}
    name, description = data.get("name", ""), data.get("description", "")
    need(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64, "name: lowercase letters, digits and single hyphens, 64 characters at most")
    need(name == skill.name, f"name ({name}) and folder ({skill.name}) must be the same")
    need("claude" not in name and "anthropic" not in name, "name: reserved word")
    need(0 < len(description) <= 1024, f"description: {len(description)} characters, 1 to 1024 allowed")
    need(not re.search(r"[<>]", description), "description: no angle brackets")
    need(len(data.get("compatibility", "x")) <= 500, "compatibility: 500 characters at most")
    need(set(data) <= FIELDS, f"unknown fields: {set(data) - FIELDS}")
    need(all(isinstance(v, str) for v in data.get("metadata", {}).values()), "metadata: text values only")
    need(body.count("\n") < 500, "SKILL.md: 500 lines at most")
    need(len(body.split()) < 3500, "SKILL.md: too long, move details to references/")

    recipes = sorted(p.name for p in (skill / "recipes").iterdir() if p.is_dir())
    for recipe in recipes:
        folder = skill / "recipes" / recipe
        need(f"| `{recipe}` |" in body, f"{recipe} is not in the table of SKILL.md")
        for suffix in (".js", ".d.ts"):
            need((folder / f"{recipe}{suffix}").is_file(), f"{recipe}{suffix} is missing")
        guide = folder / "RECIPE.md"
        if not guide.is_file():
            problems.append(f"{recipe}/RECIPE.md is missing")
            continue
        doc, code = guide.read_text(encoding="utf-8"), (folder / f"{recipe}.js").read_text(encoding="utf-8")
        need(doc.startswith(f"# {recipe}\n"), f"{recipe}/RECIPE.md: wrong title")
        need(re.findall(r"^## (.+)$", doc, re.M) == POINTS, f"{recipe}/RECIPE.md: the fourteen points are not all there, in order")
        block = re.search(r"const DEFAULTS = \{(.*?)\n\};|const DEFAULTS = \{(.*?)\};", code, re.S)
        if block:
            source = re.sub(r"//.*|/\*.*?\*/", "", next(g for g in block.groups() if g))
            source = re.sub(r"'[^']*'|`[^`]*`", "''", source)
            while re.search(r"[\[({][^\[\](){}]*[\])}]", source):
                source = re.sub(r"[\[({][^\[\](){}]*[\])}]", "0", source)
            wanted = set(re.findall(r"(\w+)\s*:", source))
            table = doc.split("## Options")[1].split("## Integration")[0]
            described = set(re.findall(r"^\| `(\w+)` \|", table, re.M))
            need(wanted == described, f"{recipe}/RECIPE.md: options differ from the code: {sorted(wanted ^ described)}")
    for listed in re.findall(r"^\| `([a-z-]+)` \|", body, re.M):
        need(listed in recipes, f"SKILL.md lists {listed}, which does not exist")

    for guide in [page, *sorted(skill.rglob("*.md"))]:
        content = re.sub(r"```.*?```", "", guide.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", content):
            if not re.match(r"[a-z]+:", target):
                need((guide.parent / target).resolve().exists(), f"{guide.relative_to(skill)}: dead link {target}")
        need("`demo/" not in content, f"{guide.relative_to(skill)}: the demo is not installed with the skill, explain without it")
        if guide.parent.name == "references":
            need(content.count("\n") < 100 or "Contents:" in content, f"{guide.name}: more than 100 lines without a table of contents")
    for path in skill.rglob("*"):
        need(not is_link(path), f"link not allowed: {path.relative_to(skill)}")
        need(path.is_dir() or path.stat().st_size < 2_000_000, f"too heavy: {path.relative_to(skill)}")
    return problems, data


def check_repository(data):
    problems, version = [], data.get("metadata", {}).get("version")
    if not (ROOT / "package.json").is_file():
        return problems
    for name in ("package.json", ".claude-plugin/plugin.json"):
        if json.loads((ROOT / name).read_text(encoding="utf-8"))["version"] != version:
            problems.append(f"{name} and SKILL.md have different versions")
    plugin, market = (json.loads((ROOT / ".claude-plugin" / name).read_text(encoding="utf-8")) for name in ("plugin.json", "marketplace.json"))
    if [entry["name"] for entry in market["plugins"]] != [plugin["name"]] or plugin["name"] != data["name"]:
        problems.append("the plugin, the marketplace entry and the skill must have the same name")
    if f"## [{version}]" not in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"):
        problems.append(f"CHANGELOG.md has no section for {version}")
    kit = ROOT / "skills/glassdrop/assets/showcase-kit"          # pc3d.js is made from its source: only the line of data may differ, and it is only data
    made, source = ((kit / name).read_text(encoding="utf-8").splitlines() for name in ("js/pc3d.js", "pc3d/pc3d_source.js"))
    different = [k for k, line in enumerate(source) if k >= len(made) or made[k] != line]
    if len(made) != len(source) or len(different) != 1 or "/*MODELE*/" not in source[different[0]] or re.search(r"[^\w\s\[\]{},:.=;-]", re.sub(r"\"[^\"\\]*\"|'[^'\\]*'", "", made[different[0]])):
        problems.append("showcase-kit/js/pc3d.js no longer matches pc3d/pc3d_source.js: run assembler.py again")
    blocks = lambda path: {package: (version, set(re.findall(r"sha256:\w{64}", rest))) for package, version, rest in re.findall(r"^([a-z][\w.-]*)==(\S+)(.*?)(?=^[a-z]|\Z)", path.read_text(encoding="utf-8"), re.M | re.S)}
    checked, copies = blocks(ROOT / "requirements-dev.txt"), {"scripts/requirements.txt": None, "assets/showcase-kit/requirements.txt": None}
    for name in copies:
        copy = blocks(ROOT / "skills/glassdrop" / name)
        if any(copy.get(package) != wanted for package, wanted in checked.items()) or not all(prints for _, prints in copy.values()):
            problems.append(f"{name} and requirements-dev.txt do not ask for the same packages and fingerprints")
    if (ROOT / "LICENSE").read_bytes() != (ROOT / "skills/glassdrop/LICENSE").read_bytes():
        problems.append("the two LICENSE files are different")
    for guide in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
        content = re.sub(r"```.*?```", "", guide.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)|(?:src|href)=\"([^\"#]+)\"", content):
            link = target[0] or target[1]
            if not re.match(r"[a-z]+:", link) and not (guide.parent / link).resolve().exists():
                problems.append(f"{guide.relative_to(ROOT)}: dead link {link}")
    return problems


def main():
    skill = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "skills/glassdrop"
    problems, data = check(skill)
    if len(sys.argv) == 1:
        problems += check_repository(data)
    for problem in problems:
        print(f"error: {problem}")
    if not problems:
        print(f"{data['name']} {data['metadata']['version']} is valid ({len(list((skill / 'recipes').iterdir()))} recipes, description of {len(data['description'])} characters)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
