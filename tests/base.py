"""What every browser test shares: a local server, one Chromium, pages that record their problems."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
from browser import SOFTWARE, is_noise, launch, serve  # noqa: E402

# __frames: pictures drawn; __waiting: pictures asked for and not drawn yet. A page that is only slow has one waiting, a page at rest has none
FRAMES = """window.__frames = 0; window.__waiting = new Set(); (() => { const ask = window.requestAnimationFrame, drop = window.cancelAnimationFrame;
  window.requestAnimationFrame = (f) => { window.__frames += 1; const id = ask.call(window, (t) => { window.__waiting.delete(id); f(t); }); window.__waiting.add(id); return id; };
  window.cancelAnimationFrame = (id) => { window.__waiting.delete(id); drop.call(window, id); }; })();"""
POLICY = "window.__blocked = []; document.addEventListener('securitypolicyviolation', (e) => window.__blocked.push(`${e.violatedDirective} ${e.blockedURI} ${e.sample}`));"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.base = serve(ROOT)
        cls.playwright = sync_playwright().start()
        cls.browser = launch(cls.playwright)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def open(self, path, width=1280, height=800, script=None, software=True, **settings):
        """open a page; the one opened before is closed, so that scenes do not pile up"""
        if getattr(self, "context", None):
            self.context.close()
        context = self.context = self.browser.new_context(viewport={"width": width, "height": height}, **settings)
        for code in (SOFTWARE if software else None, FRAMES, POLICY, script):
            if code:
                context.add_init_script(code)
        page = context.new_page()
        page.problems = []
        page.on("console", lambda m: page.problems.append(f"{m.type}: {m.text[:300]}") if m.type in ("error", "warning") and not is_noise(m.text) else None)
        page.on("pageerror", lambda e: page.problems.append(f"stopped: {str(e)[:300]}"))
        page.on("request", lambda r: page.problems.append(f"outside: {r.url}") if not r.url.startswith((self.base, "data:", "blob:")) else None)
        page.goto(self.base + path, wait_until="domcontentloaded")
        return page

    def harness(self, **settings):
        page = self.open("tests/browser/harness.html", **settings)
        page.wait_for_function("() => window.ready")
        return page

    def tearDown(self):
        if getattr(self, "context", None):
            self.context.close()
            self.context = None

    def quiet(self, page, seconds=6, rest=0.5):
        """wait for the page to stop drawing for `rest` seconds (slow machines need more time); False if it never does.
        A frozen page draws nothing either: at rest, no picture is waiting"""
        calm = 0
        for _ in range(seconds * 2):
            count = page.evaluate("window.__frames")
            page.wait_for_timeout(500)
            drawn, waiting = page.evaluate("[window.__frames, window.__waiting.size]")
            calm = calm + 0.5 if drawn - count <= 1 and not waiting else 0
            if calm >= rest:
                return True
        return False

    def clean(self, page):
        self.assertEqual(page.problems, [])
        self.assertEqual(page.evaluate("window.__blocked"), [])
