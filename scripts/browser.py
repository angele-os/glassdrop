"""Shared helpers for the scripts and tests that need a real browser (Playwright, Chromium).

Install once:  pip install playwright pillow  &&  playwright install chromium
"""
import functools
import http.server
import pathlib
import shutil
import sys
import threading
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".woff2": "font/woff2", ".webp": "image/webp", ".md": "text/plain; charset=utf-8"}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Files only, never a list of a folder, and only for pages opened at the address of this server (Host is checked).
    With `allowed`, nothing else than these folders exists: no private list, no .git, no .env."""
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **TYPES}
    allowed = None

    def send_head(self):
        try:
            if self.may_send():
                return super().send_head()
        except (OSError, ValueError):       # a name that Windows keeps for itself, such as con or nul
            pass
        self.send_error(404)
        return None

    def may_send(self):
        if set("\\:") & set(urllib.parse.unquote(self.path.split("?")[0])):
            return False                    # both have another meaning in a path of Windows
        path = pathlib.Path(self.translate_path(self.path))
        path = path / "index.html" if path.is_dir() else path
        root = pathlib.Path(self.directory).resolve()
        host, port = self.server.server_address[:2]
        known = (self.headers.get("Host") or "").removesuffix(":80") in {f"{name}:{port}".removesuffix(":80") for name in (host, "localhost")}
        real = path.resolve()
        if not (known and real.is_file() and root in real.parents):
            return False
        name = real.relative_to(root)
        return self.allowed is None or (name.as_posix().startswith(self.allowed) and not any(p.startswith(".") for p in name.parts))

    def log_message(self, *args):
        pass


def serve(directory=ROOT, port=0):
    """Serve a folder on this machine only; returns (server, base address)."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


# Recipes stay still on a machine without a graphics card. Tests and pictures are made on such machines: this accepts slow drawing.
SOFTWARE = "window.GLASSDROP_SOFTWARE = true;"


def launch(playwright):
    """Chromium with software WebGL2, so that it also works on machines without a graphics card. It only opens the pages of
    this repository. Its sandbox is on, except on Linux, where the machines of GitHub and containers refuse it."""
    args = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
    settings = {"args": args, "chromium_sandbox": not sys.platform.startswith("linux")}
    try:
        return playwright.chromium.launch(**settings)
    except Exception:
        for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
            path = shutil.which(name)
            if path:
                return playwright.chromium.launch(executable_path=path, **settings)
        raise SystemExit("No Chromium found. Run: playwright install chromium")


def is_noise(text):
    """Messages of the software renderer and of the browser itself, not of the page."""
    return "GL Driver Message" in text or "Automatic fallback to software WebGL" in text or "GroupMarkerNotSet" in text
