#!/usr/bin/env python3
"""Look for known vulnerabilities in every Python package that this project asks for: python3 scripts/audit_python.py

Needs pip-audit:  pip install --require-hashes -r requirements-audit.txt       It asks pypi.org about names and versions, and sends nothing else.
Exit code: 0 = nothing, or only the exceptions below, still true; 1 = something to do; 2 = the audit could not be made, which is not a success.

An exception is for one flaw of one version of one package. It is refused again when a corrected version exists, when the package changes,
when the part of the package that is concerned appears in our code, or when nobody reports this flaw any more.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = ("requirements-dev.txt", "requirements-audit.txt", "skills/glassdrop/scripts/requirements.txt", "skills/glassdrop/assets/showcase-kit/requirements.txt")
EXCEPTIONS = {
    ("pillow", "CVE-2026-137940"): {
        "version": "13.0.0",
        "never used": r"\bImageMath\b",
        "reason": "a division by -1 in ImageMath stops the program (a crash, nothing is read or written). This project never calls ImageMath, and Pillow calls it nowhere by itself",
    },
}


def users(pattern):
    """our own files that use the part of the package that is concerned"""
    skip = {"node_modules", ".git", "dist", "_site", ".venv", "venv"}
    return [path.relative_to(ROOT).as_posix() for path in sorted(ROOT.rglob("*.py"))
            if not skip.intersection(path.relative_to(ROOT).parts) and path != pathlib.Path(__file__).resolve() and re.search(pattern, path.read_text(encoding="utf-8", errors="replace"))]


def judge(package, version, flaw):
    """(accepted, sentence) for one flaw"""
    names = {flaw["id"], *flaw.get("aliases", [])}
    key = next(((p, n) for p, n in EXCEPTIONS if p == package and n in names), None)
    title = f"{package} {version}: {flaw['id']}"
    if not key:
        return None, f"{title}. Corrected in: {', '.join(flaw['fix_versions']) or 'no version yet'}"
    rule = EXCEPTIONS[key]
    if flaw["fix_versions"]:
        return None, f"{title} is corrected in {', '.join(flaw['fix_versions'])}: update, then remove the exception"
    if version != rule["version"]:
        return None, f"{title}: the exception was written for {rule['version']}. Look again"
    if found := users(rule["never used"]):
        return None, f"{title}: the exception says that this part is never used, but it appears in {', '.join(found)}"
    return key, f"{title}: accepted, {rule['reason']}"


def main():
    tool = shutil.which("pip-audit")
    if not tool:
        print("NOT DONE: pip-audit is missing. pip install --require-hashes -r requirements-audit.txt (Python 3.13)")
        return 2
    problems, used, read = [], {}, set()
    for name in FILES:
        result = subprocess.run([tool, "--require-hashes", "--disable-pip", "--progress-spinner", "off", "-f", "json", "-r", str(ROOT / name)], capture_output=True, text=True, encoding="utf-8", check=False, timeout=600)
        try:
            packages = json.loads(result.stdout)["dependencies"]
        except (ValueError, KeyError):
            print(f"NOT DONE: no answer for {name}\n{result.stderr.strip()[-600:]}")
            return 2
        for package in packages:
            if "skip_reason" in package:
                problems.append(f"{name}: {package['name']} could not be audited")
                continue
            read.add((package["name"].lower(), package["version"]))
            for flaw in package["vulns"]:
                key, sentence = judge(package["name"].lower(), package["version"], flaw)
                if key:
                    used[key] = sentence
                else:
                    problems.append(f"{name}: {sentence}")
    problems += [f"the exception for {package} {flaw} is no longer needed: remove it" for package, flaw in EXCEPTIONS if (package, flaw) not in used and not any(flaw in p for p in problems)]
    for sentence in used.values():
        print(f"exception  {sentence}")
    for problem in problems:
        print(f"error: {problem}")
    print(f"{len(read)} packages read in {len(FILES)} files: {len(problems)} to correct, {len(used)} exception(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
