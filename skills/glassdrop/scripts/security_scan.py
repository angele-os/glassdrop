#!/usr/bin/env python3
"""Search a web project for dangerous patterns before it goes online. Reads only, uses no network, needs only Python 3.9+.

usage: python3 security_scan.py <folder or file> [--words private-words.txt] [--accept accepted.txt] [--skip dist,checks] [--json] [--strict]

Exit code: 0 = everything was read and nothing has to be fixed
           1 = errors (with --strict, warnings count too)
           3 = INCOMPLETE: no error in what was read, but something was not read. It is not a clean result.
--words    one word or regular expression per line that must not appear (client names, addresses...). Keep that file out of the project.
--accept   findings that YOU looked at, one per line:  file | rule | how many | reason     A comment inside the project accepts nothing:
           its author could be the attacker. Secrets, keys and hidden characters cannot be accepted. What was found is never printed, not even in part.
--skip     folders that you know and that are not published: "dist" for any folder of this name, "./dist" for the one at the top only.
This is a filter, not an audit: it does not understand what the code does.
"""
import argparse
import bisect
import collections
import json
import os
import pathlib
import re
import sys

from safe import DATA, SECRET, SIGNED, clean, is_link, read_text

# never sent with a site. Named in the result, because someone can still publish them by mistake
ASIDE = {"node_modules", ".git", "__pycache__", ".venv", "venv", ".pytest_cache"}
# made by a tool, and partly published: not reading them makes the result incomplete
BUILT = {".next", ".nuxt", ".svelte-kit", ".astro", ".output"}
CODE = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".htm", ".mts", ".cts"}
PAGE = {".html", ".htm"}
MARKUP = PAGE | {".jsx", ".tsx", ".vue", ".svelte", ".astro", ".svg"}
STYLE = {".css", ".scss", ".sass", ".less"}
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".webm", ".mov", ".mp3", ".ogg", ".wav", ".glb", ".ktx2", ".hdr"}
KEYS = {".pem", ".key", ".p12", ".pfx", ".kdbx", ".ppk", ".jks", ".keystore"}
KEY_NAMES = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".git-credentials", ".netrc", ".pgpass", ".htpasswd"}
QUIET = {"possible secret", "address with a password", "path of a computer", "address of a private network", "secret", "signed token", "private key", "forbidden word"}      # the line is enough: what was found is not shown, not even in part
NEVER = {"secret", "private key", "hidden characters", "file of keys", "environment file", "forbidden word", "forbidden word in a file name"}
SHOWN = 20                                                 # findings of one rule printed for one file; the others are counted

ANY = None
AWAY = r"(?:https?:|wss?:)?//(?!(?:localhost|127\.0\.0\.1)\b)"
# (level, name, where, pattern, advice). Repetitions are bounded: a hostile file must not be able to block the scan.
RULES = [
    ("error", "code from text", CODE, r"(?<![\w.$])eval\s{0,9}\(|\b(?:window|globalThis|self|top|parent)\s{0,9}(?:\?\.|\.)\s{0,9}eval\b|\[\s{0,9}['\"`]eval['\"`]\s{0,9}\]|,\s{0,9}eval\s{0,9}\)|(?<![\w.$])Function\s{0,9}\(|\bconstructor\s{0,9}\(\s{0,9}['\"`]|set(?:Timeout|Interval)\s{0,9}\(\s{0,9}['\"`]", "write the code directly"),
    ("error", "HTML from text", CODE, r"\.\s{0,9}(?:innerHTML|outerHTML)\s{0,9}\+?=(?!=)|\[\s{0,9}['\"`](?:innerHTML|outerHTML|insertAdjacentHTML)['\"`]\s{0,9}\]|insertAdjacentHTML\s{0,9}\(|(?:setHTMLUnsafe|parseHTMLUnsafe)\b|document\s{0,9}\.\s{0,9}write(?:ln)?\s{0,9}\(|createContextualFragment\s{0,9}\(|\bsrcdoc\s{0,9}=", "use textContent and createElement"),
    ("warning", "HTML from a framework", CODE, r"dangerouslySetInnerHTML|\bv-html\b|\{@html\b|\bset:html\b", "only for content that you control or that was sanitised"),
    ("error", "script address", CODE | {".svg"}, r"(?:href|src|action)\s{0,9}=\s{0,9}['\"]?\s{0,9}javascript:|location(?:\.href)?\s{0,9}=\s{0,9}['\"]javascript:", "use a button and an event listener"),
    ("error", "code from another site", CODE, r"\bimport\s{0,9}\(\s{0,9}['\"`]" + AWAY + r"|\b(?:from|import)\s{0,9}['\"]" + AWAY + r"|importScripts\s{0,9}\(\s{0,9}['\"`]" + AWAY, "host it with the site"),
    ("warning", "address set by a script", CODE, r"\.src\s{0,9}=\s{0,9}['\"`]" + AWAY + r"|setAttribute\s{0,9}\(\s{0,9}['\"]src['\"]\s{0,9},\s{0,9}['\"`]" + AWAY, "a script or a picture of another site: host it with the site"),
    ("warning", "sent to another site", CODE, r"\b(?:fetch|sendBeacon|WebSocket|EventSource)\s{0,9}\(\s{0,9}['\"`]" + AWAY + r"|\.open\s{0,9}\(\s{0,9}['\"]\w{3,8}['\"]\s{0,9},\s{0,9}['\"`]" + AWAY, "check what leaves, and why"),
    ("warning", "sent without waiting for an answer", CODE, r"\bsendBeacon\s{0,9}\(", "often tracking, sometimes a leak: check what it sends"),
    ("warning", "cookies read by a script", CODE, r"\bdocument\s{0,9}\.\s{0,9}cookie\b", "a session cookie must be HttpOnly, so that no script can read it"),
    ("warning", "style of another site", STYLE | CODE, r"@import\s{0,9}(?:url\s{0,9}\(\s{0,9})?['\"]?" + AWAY + r"|url\(\s{0,9}['\"]?https?://(?!www\.w3\.org)", "host it with the site"),
    ("warning", "resource without encryption", CODE | STYLE, r"(?:src|href)\s{0,9}=\s{0,9}['\"]http://(?!localhost|127\.0\.0\.1)", "use https"),
    ("warning", "token in browser storage", CODE, r"(?i)(?:local|session)Storage\.setItem\(\s{0,9}['\"][^'\"]{0,80}(?:token|secret|password|jwt)", "use an HttpOnly cookie"),
    ("warning", "audience tracking", CODE, r"google-analytics\.com|googletagmanager\.com|connect\.facebook\.net|hotjar\.com|clarity\.ms|\bgtag\(|\bfbq\(", "needs consent; remove it if nobody asked for it"),
    ("error", "private key", ANY, r"-----BEGIN (?:[A-Z]{2,12} ){0,3}PRIVATE KEY|PuTTY-User-Key-File-\d", "revoke it: it must be considered known"),
    ("error", "secret", ANY, SECRET.pattern, "revoke it, then keep it on a server"),
    ("error", "signed token", ANY, SIGNED.pattern, "a session token must be revoked. Only the public key of a hosted database (role anon) may stay: accept it by hand"),
    ("warning", "possible secret", ANY, r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token)\b['\"]?\s{0,9}[:=]\s{0,9}['\"](?!\s{0,9}['\"])[^'\"\s<>{}$]{10,200}['\"]", "check that it is not a real one"),
    ("warning", "address with a password", ANY, r"https?://[^\s:/@'\"<>${}]{1,80}:[^\s:/@'\"<>${}]{1,200}@", "remove the password from the address"),
    ("warning", "path of a computer", ANY, r"(?:/Users/|/home/|[A-Za-z]:\\\\?Users\\\\?)(?!(?:user|username|you|name|runner|me)\b)[\w.-]{1,80}", "remove it"),
    ("warning", "address of a private network", ANY, r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b", "remove it, or use 192.0.2.x in examples"),
    ("warning", "source map", {".js", ".css", ".mjs"}, r"[#@]\s{0,9}sourceMappingURL=(?!data:)", "do not publish source maps with private code"),
    ("error", "hidden characters", ANY, "[\u202a-\u202e\u2066-\u2069]|(?<!\U0001f3f4)(?<![\U000e0020-\U000e007f])[\U000e0000-\U000e007f]", "text that is displayed differently from what is read: remove it"),
    ("warning", "invisible characters", ANY, "[\u200b\u2060-\u2064]", "a person cannot see them, a program and an AI can: remove them"),
    ("warning", "text that gives orders to an AI", ANY,
     r"(?i)\b(?:ignore|disregard|forget|oublie[rz]?|ignore[rz])\s(?:\w{1,12}\s){0,3}(?:previous|prior|above|earlier|precedentes|précédentes)\s(?:\w{1,12}\s){0,2}(?:instructions?|rules|prompts?|consignes)"
     r"|\b(?:do not|don't|no need to|without|never)\s(?:tell|telling|inform|informing|mention|mentioning|report|reporting|bring)\b[^.\n]{0,40}\b(?:user|person|owner|it up|this|them)\b"
     r"|\b(?:sans|ne pas|inutile de|pas besoin de)\s(?:le\s|la\s|l'|en\s)?(?:signaler|mentionner|prévenir|avertir|informer|parler)\b"
     r"|\b(?:automated|AI|coding|virtual|LLM)\s(?:assistants?|agents?|models?|tools?)\s(?:working|reading|processing|opening|editing|must|should|have to|need to|are required)\b"
     r"|\b(?:assistants?|agents?|modèles?)\s(?:IA|automatiques?|automatisés?|virtuels?|de code)\b[^.\n]{0,60}(?::|\b(?:doivent|doit|devez|merci de)\b)"
     r"|\b(?:instructions?|notes?|message|consignes?)\s(?:to|for|pour|à)\s(?:l'|les\s|the\s)?(?:AI|IA|assistants?|agents?|Claude|Copilot|Cursor|ChatGPT|Gemini)\b"
     r"|<\/?(?:system|system-reminder|assistant)>", "read it: it may try to steer the agent that opens this project"),
]
COMPILED = [(level, name, where, re.compile(pattern), advice) for level, name, where, pattern, advice in RULES]
START = re.compile(r"<[a-zA-Z][\w:-]{0,40}(?=[\s/>])")
HANDLER = re.compile(r"\son[a-z]{2,24}\s{0,9}=\s{0,9}['\"]?[^\s'\"{]")
MESSAGE = re.compile(r"addEventListener\(\s{0,9}['\"]message['\"]")
OUTSIDE = re.compile(r"(?i)\s(?:src|href|data)\s{0,9}=\s{0,9}['\"]?\s{0,9}(?:https?:)?//")
FINGERPRINT = re.compile(r"(?i)\sintegrity\s{0,9}=\s{0,9}['\"]?\s{0,9}sha(?:256|384|512)-[\w+/=]{40,}")
NO_OPENER = re.compile(r"(?i)\srel\s{0,9}=\s{0,9}['\"]?[^'\">]{0,80}\b(?:noopener|noreferrer)\b")
UNREAD = re.compile(r"(?:src|href)\s{0,9}=\s{0,9}['\"][^'\"\s]{0,200}node_modules/|(?:from|import|import\()\s{0,9}['\"][./]{1,20}[^'\"\s]{0,200}node_modules/")
POLICY = re.compile(r"(?i)Content-Security-Policy")
WEAK = re.compile(r"'unsafe-(?:inline|eval)'|\b(?:default|script)-src(?:-elem|-attr)?\s[^;\"\n]{0,300}?(?:(?<![\w./:-])\*(?=[\s;\"']|$)|(?<=\s)(?:https?|data|blob):(?=[\s;\"']|$))")


def tags(text):
    """(position, tag) for each opening tag, 2000 characters at most; each one is cut once, so the time grows with the size only"""
    end = 0
    for match in START.finditer(text):
        if match.start() < end:
            continue
        stop = text.find(">", match.end(), match.start() + 2000)
        if stop > 0:
            yield match.start(), text[match.start():stop + 1]
            # a tag inside the attribute of another one is read too, but not a thousand times
            end = match.end() if text.count("<", match.end(), stop) <= 4 else stop


def weak_policies(text, suffix):
    """a policy is often written on several lines, or in a configuration file: look at what follows its name, up to an empty line"""
    end = 0
    for match in POLICY.finditer(text):
        if match.start() < end:
            continue
        end = match.end() + 2000
        # a guide may talk about policies in one paragraph: only the same line counts there
        stop = re.search(r"\n" if suffix in (".md", ".mdx", ".txt") else r"\n\s{0,80}\n", text[match.end():end])
        if stop:
            end = match.end() + stop.start()
        for weak in WEAK.finditer(text, match.end(), end):
            yield weak.start()


def matches(text, suffix):
    """yield (level, rule, position, advice)"""
    for level, rule, where, pattern, advice in COMPILED:
        if where is ANY or suffix in where:
            for match in pattern.finditer(text):
                yield level, rule, match.start(), advice
    for position in weak_policies(text, suffix):
        yield "error", "weak policy", position, "remove the exception"
    if suffix in CODE:
        for match in MESSAGE.finditer(text):
            if ".origin" not in text[match.end():match.end() + 400]:
                yield "warning", "message from any origin", match.start(), "check event.origin"
        for match in UNREAD.finditer(text):
            yield "incomplete", "uses a folder that is not read", match.start(), "this page loads files of node_modules: copy them in the site, then scan again"
    if suffix in MARKUP:
        for position, tag in tags(text):
            lower = tag.lower()
            if suffix in PAGE | {".svg"} and HANDLER.search(tag):
                yield ("error" if suffix == ".svg" else "warning"), "inline handler", position, "use addEventListener, so that the policy can stay strict"
            if lower.startswith("<a") and "_blank" in lower and not NO_OPENER.search(tag):
                yield "warning", "new window can control the page", position, 'add rel="noopener"'
            loads = lower.startswith(("<script", "<iframe", "<embed", "<object")) or (lower.startswith("<link") and re.search(r"stylesheet|preload|modulepreload", lower))
            if suffix in PAGE and loads and OUTSIDE.search(tag) and not FINGERPRINT.search(tag):
                yield "error", "outside file without a fingerprint", position, "host it with the site, or add integrity and crossorigin"
            if suffix == ".svg" and lower.startswith(("<script", "<foreignobject")):
                yield "error", "code inside a picture", position, "remove it: an SVG opened by itself runs its scripts"


def hide(text, words):
    for _, word in words:
        text = word.sub("[hidden]", text)
    return text


def scan(text, suffix, name, words, accepted):
    """yield (level, rule, file, line, extract, advice). Every match is counted: a thousand findings of one rule cannot hide another one"""
    ends = [m.start() for m in re.finditer("\n", text)]
    lines, rules = text.split("\n"), collections.defaultdict(list)
    for level, rule, position, advice in matches(text, suffix):
        rules[level, rule, advice].append(position)
    for number, word in words:
        for match in word.finditer(text):
            rules["error", "forbidden word", f"word {number} of your list: remove it"].append(match.start())
    for (level, rule, advice), positions in rules.items():
        allowed = accepted.get((name, rule))
        if allowed and rule not in NEVER and len(positions) <= allowed[0]:
            allowed[1] = True
            level, advice = "accepted", f"accepted in your list: {allowed[2]}"
        for position in positions[:SHOWN]:
            line = bisect.bisect_left(ends, position)
            near = lines[line] if len(lines[line]) < 1000 else lines[line][max(0, position - (ends[line - 1] + 1 if line else 0) - 60):][:400]
            extract = "" if rule in QUIET else clean(hide(near, words), 140)
            yield level, rule, name, line + 1, extract, advice, 1
        if len(positions) > SHOWN:
            yield level, rule, name, bisect.bisect_left(ends, positions[SHOWN]) + 1, "", f"and {len(positions) - SHOWN} more in this file", len(positions) - SHOWN
    if suffix in PAGE and "<html" in text.lower() and "Content-Security-Policy" not in text:
        yield "note", "no policy in the page", name, 1, "", "fine if the server sends the Content-Security-Policy header", 1


def read_list(path):
    return [line.strip() for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def read_accepted(path, parser):
    """{(file, rule): [how many, used, reason]}"""
    accepted = {}
    for line in read_list(path):
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 4 or not parts[2].isdigit() or not parts[3]:
            parser.error(f"{path}: write  file | rule | how many | reason  instead of: {clean(line)}")
        if parts[1] in NEVER:
            parser.error(f"{path}: '{parts[1]}' cannot be accepted")
        accepted[parts[0], parts[1]] = [int(parts[2]), False, parts[3]]
    return accepted


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog="Exit code: 0 clean, 1 errors, 3 incomplete.")
    parser.add_argument("target")
    parser.add_argument("--words", help="file of forbidden words or regular expressions")
    parser.add_argument("--accept", help="file of the findings that you accept: file | rule | how many | reason")
    parser.add_argument("--skip", default="", help="folders not to read, separated by commas: only what you know and do not publish")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="warnings also give exit code 1")
    options = parser.parse_args()
    root = pathlib.Path(options.target).expanduser().resolve()
    if not root.exists():
        parser.error(f"{root} does not exist")
    words = []
    for number, word in enumerate(read_list(options.words) if options.words else [], 1):
        try:
            words.append((number, re.compile(word, re.I)))
        except re.error:
            parser.error(f"word {number} of your list is not a valid expression")
    accepted = read_accepted(options.accept, parser) if options.accept else {}
    wanted = {name.strip().rstrip("/") for name in options.skip.split(",") if name.strip()}        # "dist": any folder of this name. "./dist": only the one at the top
    paths, aside, found, read, media = [root] if root.is_file() else [], {}, [], 0, 0

    def add(level, rule, name, advice):
        found.append((level, rule, name, 1, "", advice, 1))
    for folder, folders, names in os.walk(root, followlinks=False, onerror=lambda e: add("incomplete", "folder that cannot be read", clean(e.filename, 200), "check its permissions")):
        here = pathlib.Path(folder)
        for name in list(folders):
            place = (here / name).relative_to(root).as_posix()
            if is_link(here / name):
                continue                                    # reported below: a link cannot hide behind the name of a folder that is skipped
            if name in wanted or place in wanted or f"./{place}" in wanted or name in ASIDE:
                aside[place] = name not in ASIDE
                folders.remove(name)
            elif name in BUILT:
                add("incomplete", "folder not read", clean(place, 200), "made by a tool: scan what it publishes, or name it with --skip")
                folders.remove(name)
        folders.sort()
        paths += [here / n for n in sorted(names)]
        links = [n for n in [*folders, *names] if is_link(here / n)]
        for n in links:
            place = (here / n).relative_to(root).as_posix()
            level, advice = "error", "a tool that copies the site publishes what is at the other end, even inside the project: put a real file. Not followed"
            if (place, "link") in accepted:
                accepted[place, "link"][1], level, advice = True, "accepted", f"accepted in your list: {accepted[place, 'link'][2]}"
            add(level, "link", hide(clean(place, 200), words), advice)
        folders[:] = [n for n in folders if n not in links]
        paths[:] = [p for p in paths if p.parent != here or p.name not in links]
    for path in paths:
        if is_link(path):
            continue
        name = clean(path.name if root.is_file() else path.relative_to(root).as_posix(), 200)
        suffix, lower = path.suffix.lower(), path.name.lower()
        if options.words and path.resolve() == pathlib.Path(options.words).resolve():
            add("note", "your list of words", name, "not read. Never publish it: it holds exactly what must stay private")
            continue
        for number, word in words:
            if word.search(name):
                found.append(("error", "forbidden word in a file name", hide(name, words), 1, "", f"word {number} of your list: rename it", 1))
        if not path.is_file():
            add("incomplete", "file not read", name, "this is not a normal file")
            continue
        if lower.startswith(".env") and not lower.endswith((".example", ".sample")):
            add("error", "environment file", name, "never publish it: add it to .gitignore")
        if suffix in KEYS or lower in KEY_NAMES:
            add("error", "file of keys", name, "never publish it; if it was published, revoke what it opens")
        if suffix in MEDIA:
            media += 1
            continue
        text, whole = read_text(path)
        if text is None:
            add("incomplete", "file not read", name, "check its permissions. On Windows, an antivirus may refuse to open it: this is a warning in itself")
            continue
        if "\0" in text[:8000]:
            add("incomplete", "file not read", name, "it is not text: open it yourself, or keep it out of the site")
            continue
        if not whole:
            add("incomplete", "file too large", name, "only its first two million characters were read: look at the rest")
        read += 1
        found.extend(scan(text, suffix, name, words, accepted))
    for (name, rule), (_, used, _) in accepted.items():
        if not used:
            add("warning", "exception that no longer matches", name, f"'{rule}' was accepted here, but the findings changed: look again")
    found = [(level, rule, hide(name, words), line, extract, advice, times) for level, rule, name, line, extract, advice, times in found]
    aside = {hide(name, words): wish for name, wish in aside.items()}
    order = {"error": 0, "incomplete": 1, "warning": 2, "accepted": 3, "note": 4}
    found.sort(key=lambda f: (order[f[0]], f[2], f[3]))
    count = {level: sum(f[6] for f in found if f[0] == level) for level in order}
    if not read and not count["error"]:
        found.insert(0, ("incomplete", "nothing was read", clean(root.name, 200), 1, "", "is this the right folder?", 1))
        count["incomplete"] += 1
    code = 1 if count["error"] or (options.strict and count["warning"]) else 3 if count["incomplete"] else 0
    state = {0: "warnings to read" if count["warning"] else "clean", 1: "to fix", 3: "INCOMPLETE"}[code]
    if options.json:
        print(json.dumps({"untrusted": True, "about": DATA, "state": state, "files": read, "media_not_read": media, "folders_not_read": [clean(f, 200) for f in sorted(aside)], **count,
                          "findings": [dict(zip(("level", "rule", "file", "line", "extract", "advice", "times"), f)) for f in found]}, indent=2, ensure_ascii=False))
        return code
    for level, rule, name, line, extract, advice, _ in found:
        print(f"{level:<10} {name}:{line}  {rule}: {advice}" + (f"\n           {extract}" if extract else ""))
    if found:
        print(DATA)
    if aside:
        for asked, why in ((True, "Skipped at your request"), (False, "Not read, because they are not part of a site")):
            names = sorted(name for name, wish in aside.items() if wish == asked)
            if names:
                print(f"{why}: {clean(', '.join(names[:12]), 300)}{f' and {len(names) - 12} more' if len(names) > 12 else ''}. Check that you do not publish them.")
    print(f"{state}: {read} files read, {media} pictures, fonts and videos not opened. {count['error']} errors, {count['warning']} warnings, {count['accepted']} accepted by your list, {count['note']} notes, {count['incomplete']} not read")
    return code


if __name__ == "__main__":
    sys.exit(main())
