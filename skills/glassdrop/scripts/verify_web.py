#!/usr/bin/env python3
"""Open pages in a real browser, photograph them on several screens and report what is wrong.

usage: python3 verify_web.py <folder | page.html | https://address> [--pages a.html,b.html] [--out checks] [--sizes 390x844,1440x900]
                             [--wait 1500] [--no-webgl] [--json] [--chrome /path/to/chrome]
                             [--root <folder>] [--private-address] [--allow-network] [--limit 600]

For each page: console errors, blocked or missing files, requests to other sites, horizontal scrolling, words cut by the edge of the
screen, pictures without a description, controls without a name, small targets, focus that cannot be seen. Then the same page with reduced motion, without JavaScript, and
without WebGL.
A page can be hostile, so it is opened in a closed room: the folder and nothing above it is served, on this computer only, without
hidden files and without links that lead elsewhere; the browser reaches no other address. If you give an https:// address, it reaches
that site and nothing else, redirections included. The name of the site is looked up once, before the browser starts: a name that leads to
this computer or to your own network is refused, and the browser keeps the address that was checked, even if the name changes its mind.
localhost is accepted; for another machine of yours, add --private-address. If pages use files of a folder above, name it with --root. --allow-network opens the
outside, for a page that you trust. The whole check stops after --limit seconds. As root, Chromium has no sandbox: the check refuses,
unless you say --no-sandbox because the page is yours or because the machine holds nothing private. Pictures never follow a link.

Needs:  pip install --require-hashes -r requirements.txt && playwright install chromium      (requirements.txt is next to this script,
        and needs Python 3.11 or later; with an older one: pip install playwright)
Exit code: 0 = no error, 1 = errors, 2 = the check could not run. Then LOOK at the pictures: no script sees an ugly page.
"""
import argparse
import functools
import http.server
import io
import ipaddress
import json
import os
import pathlib
import re
import shutil
import socket
import sys
import threading
import urllib.parse

from safe import DATA, clean, folder_for_results, inside, replace

SIZES = "360x740,390x844,820x1180,1280x720,1440x900,1920x1080"
NOISE = ("GL Driver Message", "Automatic fallback to software WebGL", "GroupMarkerNotSet", "favicon.ico")

AUDIT = """() => {
  const seen = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.closest('[inert], [aria-hidden="true"]'); };
  const label = (e) => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/)[0] : ''}`;
  const name = (e) => (e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') || '').split(' ').map((i) => document.getElementById(i)?.textContent || '').join('') || e.textContent
    || e.getAttribute('title') || e.getAttribute('placeholder') || [...(e.labels || [])].map((l) => l.textContent).join('') || [...e.querySelectorAll('img')].map((i) => i.alt).join('') || (e.type === 'submit' ? e.value : '') || '').trim();
  const controls = [...document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, [role=button], [tabindex="0"]')].filter(seen);
  const inline = (e) => e.tagName === 'A' && getComputedStyle(e).display === 'inline';
  // text outside the screen on the left or right, unless something scrolls to it or hides it on purpose
  const reachable = (e) => { for (; e && e !== document.documentElement; e = e.parentElement) { const s = getComputedStyle(e);
    if ((/auto|scroll/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 1) || s.opacity === '0' || /inset\\(50%/.test(s.clipPath) || e.clientWidth === 1) return true; } return false; };
  const cut = [], range = document.createRange(), texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (texts.nextNode() && cut.length < 5) {
    const node = texts.currentNode, e = node.parentElement;
    if (!node.data.trim() || !seen(e) || e.closest('script, style, noscript, template')) continue;
    range.selectNodeContents(node);
    if ([...range.getClientRects()].some((r) => r.height > 4 && (r.right > innerWidth + 8 || r.left < -8)) && !reachable(e)) cut.push(`${label(e)} "${node.data.trim().slice(0, 40)}"`);
  }
  return {
    lang: document.documentElement.lang, title: document.title, h1: document.querySelectorAll('h1').length, words: document.body.innerText.trim().split(/\\s+/).length,
    description: Boolean(document.querySelector('meta[name=description]')), viewport: Boolean(document.querySelector('meta[name=viewport]')),
    overflow: Math.round(document.documentElement.scrollWidth - document.documentElement.clientWidth),
    noAlt: [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.currentSrc.split('/').pop()),
    broken: [...document.images].filter((i) => i.complete && i.naturalWidth === 0 && i.currentSrc).map((i) => i.currentSrc.split('/').pop()),
    noName: controls.filter((e) => !name(e)).map(label),
    small: controls.filter((e) => { const r = (e.closest('label') || e).getBoundingClientRect(); return !inline(e) && (r.width < 24 || r.height < 24); }).map(label),
    cut, ids: [...document.querySelectorAll('[id]')].map((e) => e.id).filter((id, k, all) => all.indexOf(id) !== k)
  };
}"""

FOCUS = """() => { const e = document.activeElement; if (!e || e === document.body) return null;
  const s = getComputedStyle(e), box = e.closest('label') || e, b = getComputedStyle(box);
  const seen = (c) => (c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0) || c.boxShadow !== 'none';
  return { what: `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}`, visible: seen(s) || seen(b) || [...box.children].some((c) => seen(getComputedStyle(c))) }; }"""

NO_WEBGL = "HTMLCanvasElement.prototype.getContext = ((get) => function (kind, ...rest) { return /webgl|webgpu/.test(kind) ? null : get.call(this, kind, ...rest); })(HTMLCanvasElement.prototype.getContext);"
# pages may stay still without a graphics card: this check accepts slow drawing, to see the scenes anyway
SOFTWARE = "window.GLASSDROP_SOFTWARE = true; HTMLCanvasElement.prototype.getContext = ((get) => function (kind, options, ...rest) { return get.call(this, kind, options && { ...options, failIfMajorPerformanceCaveat: false }, ...rest); })(HTMLCanvasElement.prototype.getContext);"
# a second lock: if a future browser forgets the options above, there is nothing left to call with
NO_CALLS = "for (const name of ['RTCPeerConnection', 'webkitRTCPeerConnection', 'WebTransport']) { try { delete window[name]; } catch { /* not there */ } }"
COUNT_FRAMES = "window.__frames = 0; window.requestAnimationFrame = ((raf) => (f) => { window.__frames += 1; return raf.call(window, f); })(window.requestAnimationFrame);"


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript", ".woff2": "font/woff2", ".webp": "image/webp", ".avif": "image/avif"}

    def send_head(self):
        """only files that are really in the folder, only for pages opened at this very address"""
        name = urllib.parse.unquote(self.path.split("?")[0].split("#")[0])
        path = pathlib.Path(self.translate_path(self.path))
        hidden = any(part.startswith(".") for part in name.split("/")) or "\\" in name or ":" in name         # both have another meaning in a path of Windows
        try:
            real = not hidden and path.is_file() and inside(path, self.directory)
        except (OSError, ValueError):                                                                       # a name that Windows keeps for itself, such as con
            real = False
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or not real:
            self.send_error(404)
            return None
        return super().send_head()

    def log_message(self, *args):
        pass


def is_public(ip):
    """an address of the internet: not this computer, not the network around it, not one of these hidden in the new form"""
    if ip.version == 6:
        inner = ip.ipv4_mapped or (ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF) if ip in ipaddress.ip_network("64:ff9b::/96") else None)
        if inner:
            return is_public(inner)
        if ip.sixtofour or ip.teredo or ip.is_site_local:
            return False
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_unspecified)


def lookup(site, private=False):
    """the only address that the browser will use for this site, checked before it starts. A name can lead to your router, or change between two requests"""
    host, port = (site.hostname or "").lower(), site.port or (443 if site.scheme == "https" else 80)
    if not re.fullmatch(r"[a-z0-9._-]{1,253}|[0-9a-f:.]{2,45}", host):
        raise SystemExit(f"error: {clean(host) or 'nothing'} is not a name of site (letters with accents: give its xn-- form)")
    here = host == "localhost" or host.endswith(".localhost")
    try:
        found = [ipaddress.ip_address(host)]
        here = found[0].is_loopback
    except ValueError:
        try:
            answers = ["127.0.0.1", "::1"] if here else [a[4][0] for a in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
        except (OSError, UnicodeError):
            raise SystemExit(f"error: no address was found for {clean(host)}") from None
        found = list(dict.fromkeys(ipaddress.ip_address(a.split("%")[0]) for a in answers))
    never = [ip for ip in found if ip.is_link_local or ip.is_multicast or ip.is_unspecified]
    if never or not (here or private or all(map(is_public, found))):
        raise SystemExit(f"error: {clean(host)} leads to this computer or to a private network, not to the internet. A page opened there could reach your own machines."
                         + ("" if never else " If this machine is yours and you trust the page, add --private-address."))
    for ip in found:                                    # a site may answer on one of its addresses only
        try:
            socket.create_connection((str(ip), port), timeout=4).close()
            return ip
        except OSError:
            continue
    return found[0]


def launch(playwright, chrome, site, sandbox, private=False):
    args = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
    settings = {"args": args, "chromium_sandbox": sandbox}
    if site:                    # everything but this site goes to a proxy that does not exist: nothing gets out, whatever the page tries
        host = f"[{site.hostname}]" if ":" in site.hostname else site.hostname
        ports = [site.port] if site.port else [80, 443]
        ip = lookup(site, private)
        pinned = f"[{ip}]" if ip.version == 6 else str(ip)
        rule = f"EXCLUDE {host}" if host == pinned else f"MAP {host} {pinned}"      # the browser never asks again where the name leads
        # the first option is read by the light Chromium of Playwright, the second by Google Chrome and the complete Chromium: each ignores the other one
        args += ["--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--webrtc-ip-handling-policy=disable_non_proxied_udp", f"--host-resolver-rules={rule} , MAP * ~NOTFOUND", "--disable-background-networking"]
        settings["proxy"] = {"server": "http://127.0.0.1:9", "bypass": ",".join(["<-loopback>", *(f"{host}:{port}" for port in ports)])}
    paths = [chrome] if chrome else [None] + [shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")]
    last = None
    for path in paths:
        if chrome is None and path is None and paths.index(path) > 0:
            continue
        try:
            return playwright.chromium.launch(executable_path=path, **settings) if path else playwright.chromium.launch(**settings)
        except Exception as error:  # try the next browser
            last = error
    if "sandbox" in str(last).lower():
        raise SystemExit("This Linux system refuses the sandbox of Chromium. Use another machine or a container for a page that you do not know; --no-sandbox is only for your own pages.")
    raise SystemExit(f"No browser could be started. Run: playwright install chromium\n{clean(last, 600)}")


def ask(page, script):
    """run our questions in a world of their own: they see the page, but the page cannot change the functions they use"""
    session = page.context.new_cdp_session(page)
    try:
        frame = session.send("Page.getFrameTree")["frameTree"]["frame"]["id"]
        world = session.send("Page.createIsolatedWorld", {"frameId": frame, "worldName": "glassdrop"})["executionContextId"]
        answer = session.send("Runtime.evaluate", {"expression": f"({script})()", "contextId": world, "returnByValue": True})
    finally:
        session.detach()
    if "exceptionDetails" in answer:
        raise SystemExit(f"error: the page could not be examined: {clean(answer['exceptionDetails'], 300)}")
    return answer["result"].get("value")


def visit(browser, address, size, options, reduced=False, script=True, webgl=True):
    """open one page; returns (page, context, problems)"""
    width, height = size
    context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce" if reduced else "no-preference", java_script_enabled=script, has_touch=width < 1000, is_mobile=width < 700,
                                  accept_downloads=False, service_workers="block")
    context.add_init_script(COUNT_FRAMES)
    context.add_init_script(SOFTWARE)
    if not webgl:
        context.add_init_script(NO_WEBGL)
    problems, home = [], re.match(r"https?://[^/]+", address).group() + "/"
    homes = (home, "https" + home[4:]) if re.match(r"http://[^/:]+/", home) else (home,)      # a site may send its visitors from http to https

    def add(level, text):
        if not any(n in text for n in NOISE) and (level, text) not in problems and len(problems) < 60:
            problems.append((level, text))

    def door(route):
        if route.request.url.startswith((*homes, "data:", "blob:")):
            route.continue_()
        else:
            add("warning", f"blocked, request to another site: {clean(route.request.url.split('?')[0], 140)}")
            route.abort()
    if not options.allow_network:
        context.add_init_script(NO_CALLS)
        context.route("**/*", door)
        def live(socket):              # the page of a development server keeps its own connection, any other one stays mute
            if socket.url.startswith(tuple("ws" + h[4:] for h in homes)):
                socket.connect_to_server()
            else:
                add("warning", f"blocked, live connection to {clean(socket.url, 140)}")
        context.route_web_socket(re.compile(".*"), live)
    page = context.new_page()
    page.on("console", lambda m: add("error" if m.type == "error" else "warning", f"console: {clean(m.text, 220)}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: add("error", f"script stopped: {clean(e, 220)}"))
    page.on("response", lambda r: add("error", f"{r.status} for {clean(r.url, 160)}") if r.status >= 400 and "favicon.ico" not in r.url else None)
    word = "" if options.allow_network else "blocked, redirection: "
    page.on("request", lambda r: add("warning", f"{word}request to another site: {clean(r.url.split('?')[0], 140)}") if r.url.startswith("http") and not r.url.startswith(homes) and (word == "" or r.redirected_from) else None)
    try:
        page.goto(address, wait_until="domcontentloaded", timeout=60000)
    except Exception as error:
        hint = "" if options.allow_network else " If it leads to another address (www., https), give the final one; if it needs a proxy or another site and you trust it, add --allow-network."
        raise SystemExit(f"error: the page could not be opened: {clean(error, 300)}{hint}")
    page.wait_for_timeout(options.wait)
    return page, context, problems


def check(browser, address, name, sizes, options, out):
    found, pictures = [], []

    def note(level, where, text):
        text = clean(text, 260)
        if (level, where, text) not in found:
            found.append((level, where, text))
    for size in sizes:
        label = f"{size[0]}x{size[1]}"
        page, context, problems = visit(browser, address, size, options, webgl=not options.no_webgl)
        for level, text in problems:
            note(level, "every size", text)
        facts = ask(page, AUDIT)
        if facts["overflow"] > 1:
            note("error", label, f"horizontal scrolling: {facts['overflow']} px too wide")
        for what in facts["cut"]:
            note("warning", label, f"text cut by the edge of the screen: {what}")
        for key, level, text in (("noAlt", "error", "picture without alt"), ("broken", "error", "picture that does not load"), ("noName", "error", "control without a name"), ("ids", "error", "id used twice"), ("small", "warning", "target smaller than 24 px")):
            for what in facts[key][:8]:
                note(level, label if key == "small" else "every size", f"{text}: {what}")
        if size == sizes[0]:
            for key, text in (("lang", "no language on <html>"), ("title", "no title"), ("description", "no description"), ("viewport", "no viewport tag")):
                if not facts[key]:
                    note("warning" if key == "description" else "error", "every size", text)
            if facts["h1"] != 1:
                note("warning", "every size", f"{facts['h1']} h1 headings")
        if size == sizes[-1]:
            for _ in range(12):                                   # walk with the Tab key
                page.keyboard.press("Tab")
                focus = ask(page, FOCUS)
                if focus and not focus["visible"]:
                    note("warning", "keyboard", f"focus may be invisible on {focus['what']}")
            page.evaluate("document.activeElement && document.activeElement.blur(); scrollTo(0, 0)")
            page.wait_for_timeout(250)
        path = out / f"{name}-{label}.png"
        replace(path, page.screenshot())
        pictures.append(path)
        words = facts["words"]
        context.close()

    for label, settings in (("reduced motion", {"reduced": True}), ("without JavaScript", {"script": False}), ("without WebGL", {"webgl": False})):
        page, context, problems = visit(browser, address, sizes[min(1, len(sizes) - 1)], options, **settings)
        for level, text in problems:
            if label != "without JavaScript":
                note(level, label, text)
        if label == "reduced motion":
            before = page.evaluate("window.__frames")
            page.wait_for_timeout(1200)
            if page.evaluate("window.__frames") - before > 40:
                note("warning", label, "the page keeps drawing: something may still be moving")
        elif label == "without JavaScript":
            left = len(page.locator("body").inner_text().split())
            if left < words * 0.6:
                note("warning", label, f"only {left} of {words} words can be read")
            for what in ask(page, AUDIT)["cut"]:
                note("error", label, f"text cut by the edge of the screen: {what}")
        path = out / f"{name}-{label.replace(' ', '-').lower()}.png"
        replace(path, page.screenshot())
        pictures.append(path)
        context.close()
    return found, pictures


def contact_sheet(pictures, path):
    try:
        from PIL import Image
    except ImportError:
        return None
    thumbs = []
    for picture in pictures:
        image = Image.open(picture).convert("RGB")
        thumbs.append(image.resize((max(1, round(image.width * 420 / image.height)), 420)))
    rows, line, width = [], [], 0
    for thumb in thumbs:
        if line and width + thumb.width > 1900:
            rows.append(line)
            line, width = [], 0
        line.append(thumb)
        width += thumb.width + 12
    rows.append(line)
    sheet = Image.new("RGB", (1920, len(rows) * 432), (120, 124, 130))
    for y, row in enumerate(rows):
        x = 0
        for thumb in row:
            sheet.paste(thumb, (x, y * 432))
            x += thumb.width + 12
    data = io.BytesIO()
    sheet.save(data, "PNG")
    replace(path, data.getvalue())
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target")
    parser.add_argument("--pages", help="pages to open, separated by commas (default: every .html of the folder, 12 at most)")
    parser.add_argument("--out", default="checks")
    parser.add_argument("--sizes", default=SIZES)
    parser.add_argument("--wait", type=int, default=1500, help="ms before looking")
    parser.add_argument("--no-webgl", action="store_true", help="look at every size without WebGL")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--chrome", help="browser to use")
    parser.add_argument("--root", help="folder above the pages, when they use shared files outside their own folder")
    parser.add_argument("--allow-network", action="store_true", help="let the page reach other sites")
    parser.add_argument("--private-address", action="store_true", help="accept a site of your own network (only its address, and only if you trust the page)")
    parser.add_argument("--no-sandbox", action="store_true", help="start Chromium without its own protection: only for pages that you wrote, or in a container that holds nothing private")
    parser.add_argument("--limit", type=int, default=600, help="seconds before the check gives up (a page can loop for ever)")
    options = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(f"Playwright is missing. Run: pip install --require-hashes -r \"{pathlib.Path(__file__).with_name('requirements.txt')}\" && playwright install chromium", file=sys.stderr)
        return 2
    sizes = [tuple(map(int, s.split("x"))) for s in options.sizes.split(",")]
    if hasattr(os, "geteuid") and os.geteuid() == 0 and not options.no_sandbox:
        print("error: as root, Chromium has no sandbox: a hostile page could act on this computer. Run this check as a normal user.\n"
              "       If the page is yours, or if this machine is a container that holds nothing private, add --no-sandbox.", file=sys.stderr)
        return 2
    out = folder_for_results(options.out)
    server = None

    def give_up():
        print(f"error: stopped after {options.limit} seconds. A script of the page may never end.", file=sys.stderr, flush=True)
        os._exit(2)
    alarm = threading.Timer(options.limit, give_up)
    alarm.daemon = True
    alarm.start()
    if re.match(r"https?://", options.target):
        base, pages = options.target.rstrip("/") + "/", (options.pages or "").split(",")
        addresses = [(re.sub(r"\W+", "-", p) or "page", base + p if p else options.target) for p in pages]
    else:
        target = pathlib.Path(options.target).expanduser().resolve()
        if not target.exists():
            parser.error(f"{target} does not exist")
        root = target if target.is_dir() else target.parent
        pages = options.pages.split(",") if options.pages else [p.name for p in sorted(root.glob("*.html"))][:12] if target.is_dir() else [target.name]
        if not pages:
            parser.error("no page found: give --pages")
        top = pathlib.Path(options.root).expanduser().resolve() if options.root else root
        if not inside(root, top):
            parser.error("--root must be a folder that contains the pages")
        if inside(pathlib.Path.home(), top):
            parser.error(f"{top} holds everything you own: choose the folder of the project")
        for page in pages:
            if not (root / page).is_file() or not inside(root / page, root):
                parser.error(f"{clean(page)} is not a page of {root}")
            up = max((m.count("../") for m in re.findall(r"""(?:src|href)\s{0,9}=\s{0,9}["']((?:\.\./){1,20})""", (root / page).read_text(encoding="utf-8", errors="replace"))), default=0)
            if up > len(root.relative_to(top).parts):
                parser.error(f"{clean(page)} uses files {up} folder(s) above. If that is expected, add --root with the folder of the project.")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(top)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        prefix = "" if top == root else root.relative_to(top).as_posix() + "/"
        addresses = [(pathlib.Path(p).stem, f"http://127.0.0.1:{server.server_port}/{prefix}{p}") for p in pages]

    report, errors = {}, 0
    with sync_playwright() as playwright:
        for name, address in addresses:
            browser = launch(playwright, options.chrome, None if options.allow_network else urllib.parse.urlsplit(address), not options.no_sandbox, options.private_address)
            found, pictures = check(browser, address, name, sizes, options, out)
            browser.close()
            sheet = contact_sheet(pictures, out / f"{name}-sheet.png")
            report[name] = {"findings": [dict(zip(("level", "where", "what"), f)) for f in found], "pictures": [str(p) for p in pictures], "sheet": str(sheet) if sheet else None}
            errors += sum(1 for f in found if f[0] == "error")
            if not options.json:
                print(f"\n{name}: {sum(1 for f in found if f[0] == 'error')} errors, {sum(1 for f in found if f[0] == 'warning')} warnings" + (f"   look at {sheet}" if sheet else ""))
                for level, where, what in sorted(found):
                    print(f"  {level:<8} {where}: {what}")
        if not options.json:
            print(f"\n{DATA}")
    alarm.cancel()
    if server:
        server.shutdown()
    if options.json:
        print(json.dumps({"untrusted": True, "about": DATA, "pages": report}, indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
