"""Tests that need a browser: every recipe alone, then every page of the demo.

run:  python3 -m unittest tests.test_browser -v      (needs: pip install playwright && playwright install chromium; npm ci for axe-core)
"""
import functools
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests import base
from tests.base import ROOT

RECIPES = sorted(p.name for p in (ROOT / "skills/glassdrop/recipes").iterdir() if p.is_dir())
WEBGL = ["liquid-lens", "shader-surface", "image-melt", "orbit-studio", "scene-story"]
PAGES = sorted(p.stem for p in (ROOT / "demo").glob("*.html"))
WITHOUT = "HTMLCanvasElement.prototype.getContext = () => null;"
AXE = ROOT / "node_modules/axe-core/axe.min.js"
NO_WEBGL = "HTMLCanvasElement.prototype.getContext = ((get) => function (kind, ...rest) { return /webgl/.test(kind) ? null : get.call(this, kind, ...rest); })(HTMLCanvasElement.prototype.getContext);"


class Recipes(base.Browser):
    def test_each_recipe_starts_runs_and_leaves_no_trace(self):
        page = self.harness()
        for name in RECIPES:
            with self.subTest(recipe=name):
                info = page.evaluate("(n) => start(n)", name)
                self.assertIn("destroy", info["methods"])
                if name in WEBGL:
                    self.assertTrue(info["supported"], "WebGL2 was expected here")
                page.wait_for_timeout(500)
                result = page.evaluate("(n) => stop(n)", name)
                self.assertEqual(result["after"], result["before"], "destroy() must restore the page")
                page.wait_for_timeout(120)
                before = page.evaluate("window.__frames")
                page.wait_for_timeout(300)
                self.assertLessEqual(page.evaluate("window.__frames") - before, 1, "still drawing after destroy()")
        self.clean(page)

    def test_nothing_moves_by_itself_with_reduced_motion_or_pause(self):
        for label, settings, before in (("reduced motion", {"reduced_motion": "reduce"}, None), ("pause", {}, "motion.pause()")):
            page = self.harness(**settings)
            if before:
                page.evaluate(before)
            for name in RECIPES:
                with self.subTest(recipe=name, when=label):
                    page.evaluate("(n) => start(n)", name)
                    page.wait_for_timeout(300)
                    rest = self.quiet(page)
                    page.evaluate("(n) => stop(n)", name)
                    self.assertTrue(rest, "still drawing after 6 seconds")
            self.clean(page)

    def test_nothing_is_drawn_off_screen(self):
        page = self.harness()
        for name in ("liquid-lens", "shader-surface", "orbit-studio"):
            with self.subTest(recipe=name):
                page.evaluate("(n) => start(n)", name)
                page.wait_for_timeout(300)
                page.evaluate("(n) => { const s = document.querySelector(`[data-fixture=\"${n}\"]`); s.style.position = 'absolute'; s.style.top = '-5000px'; }", name)
                page.wait_for_timeout(500)
                count = page.evaluate("window.__frames")
                page.wait_for_timeout(400)
                drawn = page.evaluate("window.__frames") - count
                page.evaluate("(n) => { const s = document.querySelector(`[data-fixture=\"${n}\"]`); s.style.position = ''; s.style.top = ''; s.removeAttribute('style'); stop(n); }", name)
                self.assertLessEqual(drawn, 1)
        self.clean(page)

    def test_without_webgl_the_content_stays(self):
        self.content_stays(self.harness(script=NO_WEBGL))

    def test_without_a_graphics_card_the_content_stays(self):
        """this browser draws with the processor, like a virtual machine or a remote desktop: recipes must refuse"""
        self.content_stays(self.harness(software=False))

    def content_stays(self, page):
        for name in WEBGL:
            with self.subTest(recipe=name):
                info = page.evaluate("(n) => start(n)", name)
                self.assertFalse(info["supported"])
                page.wait_for_timeout(150)
                text = page.evaluate("(n) => document.querySelector(`[data-fixture=\"${n}\"]`).innerText.length + document.querySelectorAll(`[data-fixture=\"${n}\"] img`).length", name)
                self.assertGreater(text, 0)
                self.assertEqual(page.evaluate("(n) => { const r = stop(n); return r.after === r.before; }", name), True)
        self.clean(page)

    def test_a_wrong_or_hostile_number_does_not_freeze_the_page(self):
        page = self.harness()
        for name, options in (("liquid-lens", "{ radius: 1e9 }"), ("liquid-lens", "{ satellites: Infinity, magnification: NaN }"), ("shader-surface", "{ resolution: 1e6 }")):
            with self.subTest(recipe=name, options=options):
                page.evaluate(f"start('{name}', {options})")
                page.wait_for_timeout(200)
                pixels = page.evaluate("(n) => { const c = document.querySelector(`[data-fixture=\"${n}\"] canvas`); return c ? c.width * c.height : 0; }", name)
                self.assertLessEqual(pixels, 3840 * 2160 * 4)
                result = page.evaluate("(n) => stop(n)", name)
                self.assertEqual(result["after"], result["before"])
        self.clean(page)

    def test_a_lost_webgl_context_comes_back(self):
        page = self.harness()
        for name in WEBGL:
            with self.subTest(recipe=name):
                page.evaluate("(n) => start(n)", name)
                page.wait_for_timeout(300)
                if name == "image-melt":
                    page.evaluate("async () => { await handle('image-melt').next(); }")
                page.evaluate("""(n) => { const c = document.querySelector(`[data-fixture="${n}"] canvas`); window.__x = c.getContext('webgl2').getExtension('WEBGL_lose_context'); window.__x.loseContext(); }""", name)
                page.wait_for_timeout(200)
                page.evaluate("window.__x.restoreContext()")
                page.wait_for_timeout(500)
                drawn = page.evaluate("""(n) => { const c = document.querySelector(`[data-fixture="${n}"] canvas`), gl = c.getContext('webgl2'); return [gl.isContextLost(), gl.getError()]; }""", name)
                self.assertEqual(drawn, [False, 0])
                page.evaluate("(n) => stop(n)", name)
        self.assertEqual([p for p in page.problems if "context" not in p.lower()], [])

    def test_button_tells_the_truth(self):
        page = self.harness()
        page.evaluate("start('press-button')")
        button = page.locator("[data-fixture='press-button'] button")
        button.click()
        self.assertEqual(button.get_attribute("data-state"), "busy")
        self.assertEqual(button.get_attribute("aria-disabled"), "true")
        page.wait_for_timeout(400)
        self.assertEqual(button.inner_text().strip(), "Sent")
        self.assertEqual(page.locator("[role=status]").first.inner_text(), "Sent")
        page.wait_for_timeout(700)
        self.assertEqual(button.inner_text().strip(), "Send")
        page.evaluate("window.failNext = true")
        button.click()
        page.wait_for_timeout(400)
        self.assertEqual(button.get_attribute("data-state"), "failed")
        self.clean(page)

    def test_segments_sheet_and_carousel(self):
        page = self.harness()
        page.evaluate("start('segmented-control')")
        page.locator("input[value=day]").focus()
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.evaluate("handle('segmented-control').value"), "week")
        page.evaluate("stop('segmented-control'); void start('morph-sheet')")
        page.wait_for_timeout(300)
        opener = page.locator("[data-gd-sheet]")
        opener.click()
        page.wait_for_timeout(900)
        self.assertTrue(page.evaluate("document.getElementById('harness-sheet').open"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(900)
        self.assertFalse(page.evaluate("document.getElementById('harness-sheet').open"))
        self.assertTrue(page.evaluate("document.activeElement.hasAttribute('data-gd-sheet')"), "the focus returns to the button")
        page.evaluate("stop('morph-sheet'); void start('spring-carousel')")
        page.wait_for_timeout(300)
        self.assertEqual(page.locator("[data-gd-prev]").get_attribute("aria-disabled"), "true")
        for _ in range(3):
            page.locator("[data-gd-next]").click()                   # faster than the movement: nothing is lost
        page.wait_for_timeout(1800)
        self.assertEqual(page.evaluate("handle('spring-carousel').index"), 3)
        self.assertEqual(page.locator("[data-gd-next]").get_attribute("aria-disabled"), "true")
        self.clean(page)

    def test_controls_have_their_shape_before_the_script(self):
        """classes written in the HTML are enough for the layout, and destroy() leaves them there"""
        page = self.harness()
        page.evaluate("async () => { for (const n of ['segmented-control', 'spring-carousel']) { await start(n); stop(n); } }")      # loads the styles
        page.evaluate("""() => { const at = (n, s) => document.querySelector(`[data-fixture="${n}"] ${s}`.trim());
          document.querySelectorAll('[data-fixture]').forEach((e) => e.classList.add('is-on'));
          at('segmented-control', 'fieldset').classList.add('gd-segments'); at('spring-carousel', '').classList.add('gd-carousel');
          at('spring-carousel', 'ul').classList.add('gd-carousel__track'); }""")
        shape = """() => ({
          row: new Set([...document.querySelectorAll('[data-fixture="segmented-control"] label')].map((l) => l.offsetTop)).size,
          track: (() => { const t = document.querySelector('[data-fixture="spring-carousel"] ul'); return [getComputedStyle(t).display, t.scrollWidth > t.clientWidth]; })() })"""
        expected = {"row": 1, "track": ["flex", True]}
        self.assertEqual(page.evaluate(shape), expected)
        self.assertFalse(page.locator("[data-gd-next]").is_visible(), "a button that does nothing is not shown")
        for name in ("segmented-control", "spring-carousel"):
            page.evaluate("(n) => start(n)", name)
        page.wait_for_timeout(300)
        self.assertTrue(page.locator("[data-gd-next]").is_visible())
        for name in ("segmented-control", "spring-carousel"):
            page.evaluate("(n) => void stop(n)", name)
        page.evaluate("document.querySelectorAll('[data-fixture]').forEach((e) => e.classList.add('is-on'))")
        self.assertEqual(page.evaluate(shape), expected)

    def test_object_answers_to_the_keyboard(self):
        page = self.harness()
        page.evaluate("start('orbit-studio', { idle: 0 })")
        page.wait_for_timeout(600)
        picture = lambda: page.evaluate("async () => { const c = document.querySelector('[data-fixture=orbit-studio] canvas'); handle('orbit-studio').refresh(); await new Promise(requestAnimationFrame); return c.toDataURL().length; }")  # noqa: E731
        canvas = page.locator("[data-fixture=orbit-studio] canvas")
        self.assertEqual(canvas.get_attribute("tabindex"), "0")
        first = picture()
        canvas.focus()
        for _ in range(3):
            page.keyboard.press("ArrowUp")
        page.wait_for_timeout(1500)
        self.assertNotEqual(first, picture())
        self.clean(page)

    def test_device_report(self):
        page = self.open("tests/browser/harness.html?seconds=0.15#report", width=390, height=844)
        page.get_by_role("button", name="Start").click()
        page.get_by_text("Done.").wait_for(timeout=90000)
        text = page.locator("pre").inner_text()
        self.assertIn(f"{len(RECIPES)} of {len(RECIPES)} recipes without a problem", text)
        self.assertIn("Graphics", text)
        self.clean(page)

    def test_split_text_is_read_once(self):
        page = self.harness()
        for name, selector in (("text-reveal", "p"),):
            page.evaluate("(n) => start(n)", name)
            host = page.locator(f"[data-fixture={name}] {selector}")
            self.assertEqual(host.locator("[aria-hidden=true]").count() >= 1, True)
            whole = host.locator(".gd-sr").first.text_content()
            self.assertEqual(whole, "Type is the cheapest special effect on the web.")
        self.clean(page)


class Samples(base.Browser):
    """the code written in each RECIPE.md really runs, under the strictest policy"""
    # what the samples take for granted: buttons, data and functions of the page around them
    AROUND = {
        "image-melt": "const turn = document.body;",
        "press-button": "const button = document.querySelector('button'), body = '';",
        "scene-story": "const clock = document.body.appendChild(document.createElement('p'));",
        "scroll-stage": "const scene = { set() {} };",
        "segmented-control": "const show = () => {};",
    }

    @staticmethod
    def answer(body, kind, route):
        route.fulfill(body=body, content_type=kind)

    def test_samples_of_the_documentation(self):
        policy = re.search(r'content="(default-src[^"]+)"', (ROOT / "tests/browser/harness.html").read_text(encoding="utf-8")).group(1)
        for name in RECIPES:
            with self.subTest(recipe=name):
                guide = (ROOT / f"skills/glassdrop/recipes/{name}/RECIPE.md").read_text(encoding="utf-8")
                blocks = dict(re.findall(r"^```(html|js)\n(.*?)^```", guide, re.M | re.S))
                code = blocks["js"].replace("'./", f"'/skills/glassdrop/recipes/{name}/").replace("'../../", "'/skills/glassdrop/")
                styles = [n for n in ("scroll-stage" if name == "scene-story" else "", name) if (ROOT / f"skills/glassdrop/recipes/{n}/{n}.css").is_file()]
                links = "".join(f'<link rel="stylesheet" href="/skills/glassdrop/recipes/{n}/{n}.css">' for n in styles)
                html = f'<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{policy}"><title>{name}</title>{links}<body>{blocks.get("html", "")}<script type="module" src="sample.js"></script>'
                page = self.open("tests/browser/harness.css")
                for file, body, kind in (("sample.html", html, "text/html"), ("sample.js", f"{self.AROUND.get(name, '')}\n{code}\nwindow.done = true;", "text/javascript")):
                    page.context.route(f"**/{file}", functools.partial(self.answer, body, kind))
                page.goto(self.base + "tests/browser/sample.html")
                page.wait_for_timeout(900)
                self.assertTrue(page.evaluate("window.done === true"), page.problems)
                self.assertEqual([p for p in page.problems if "404" not in p], [])
                self.assertEqual(page.evaluate("window.__blocked"), [])


class Demo(base.Browser):
    def test_pages_have_no_error_and_ask_nothing_from_outside(self):
        for name in PAGES:
            with self.subTest(page=name):
                page = self.open(f"demo/{name}.html")
                page.wait_for_timeout(1500)
                self.clean(page)

    def test_no_horizontal_scrolling(self):
        for name in PAGES:
            for width, height in ((320, 640), (390, 844), (844, 390), (1024, 768), (1920, 1080)):
                with self.subTest(page=name, width=width):
                    page = self.open(f"demo/{name}.html", width, height)
                    page.wait_for_timeout(500)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    @unittest.skipUnless(AXE.is_file(), "axe-core is not installed (npm ci)")
    def test_accessibility_rules(self):
        source = AXE.read_text(encoding="utf-8")
        for name in PAGES:
            for state in ("page", "notes"):
                with self.subTest(page=name, state=state):
                    page = self.open(f"demo/{name}.html", reduced_motion="reduce")
                    page.wait_for_timeout(700)
                    if state == "notes":
                        page.locator("[data-notes]").click()
                    page.evaluate(source + "; 0")
                    found = page.evaluate("axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] }).then((r) => r.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(', ')}`))")
                    self.assertEqual(found, [])

    def test_readable_without_script(self):
        for name in PAGES:
            with self.subTest(page=name):
                words = []
                for script in (True, False):
                    page = self.open(f"demo/{name}.html", java_script_enabled=script)
                    page.wait_for_timeout(500)
                    if script:          # split text exists twice, once for the eyes and once for screen readers: count one
                        page.evaluate("document.querySelectorAll('.gd-split').forEach((e) => e.remove())")
                    words.append(len(page.locator("main").inner_text().split()))
                # no button that does nothing, no word that the edge of the screen cuts
                self.assertEqual(page.evaluate("""[...document.querySelectorAll('button, input, select')].filter((e) => e.checkVisibility({ visibilityProperty: true }) && getComputedStyle(e).pointerEvents !== 'none').map((e) => e.className || e.id)"""), [])
                self.assertEqual(page.evaluate("""[...document.querySelectorAll('h1, h1 *, h2, p, td, li')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.right > innerWidth + 1 && !e.closest('.gd-carousel__track, .scroller, pre'); }).map((e) => e.className || e.tagName)"""), [])
                self.assertGreater(words[1], words[0] * 0.7, f"{words[1]} words of {words[0]}")

    def test_pause_button_is_remembered(self):
        page = self.open("demo/surface.html")
        page.wait_for_timeout(600)
        page.locator("[data-pause]").click()
        self.assertEqual(page.locator("[data-pause]").get_attribute("aria-pressed"), "true")
        self.assertTrue(self.quiet(page), "the water calms down under the mouse, then stops")
        page.goto(self.base + "demo/glass.html")
        page.wait_for_timeout(400)
        self.assertEqual(page.locator("[data-pause]").get_attribute("aria-pressed"), "true")

    def test_links_lead_somewhere(self):
        for name in PAGES:
            page = self.open(f"demo/{name}.html")
            for target in page.evaluate("[...document.querySelectorAll('a[href], img[src], link[href], script[src]')].map((e) => e.getAttribute('href') || e.getAttribute('src'))"):
                with self.subTest(page=name, target=target):
                    if target == "../":                                  # the home page: site/ here, the root online
                        continue
                    if target.startswith("#"):
                        self.assertEqual(page.locator(target).count(), 1)
                    elif not target.startswith("https://github.com/angele-os/"):
                        self.assertTrue((ROOT / "demo" / target.split("#")[0]).resolve().is_file(), target)


class LivingGlass(base.Browser):
    """the home page, made with the kit: the drop leaves its letter, comes back, and nothing is lost where it cannot live"""
    AWAY = "getComputedStyle([...document.querySelectorAll('.nom')].find((n) => n.getClientRects().length).querySelector('.goutte')).opacity"
    CANVASES = "document.querySelectorAll('canvas.toile').length"

    def home(self, *size, **settings):
        page = self.open("site/index.html", *size, **settings)
        page.wait_for_timeout(1200)
        return page

    def settle(self, page):
        """the presentation of the first seconds is over, and the glass is asleep"""
        page.wait_for_timeout(5500)
        self.assertTrue(self.quiet(page, 15, rest=2), "nothing may be drawn at rest")         # longer than any pause of the presentation
        self.assertEqual(page.evaluate(self.AWAY), "1")

    def test_the_drop_leaves_and_comes_back(self):
        page = self.home()
        self.assertEqual(page.evaluate(self.CANVASES), 3)
        self.settle(page)
        title = page.locator(".nom-ligne").bounding_box()
        page.mouse.move(title["x"] + title["width"] * 0.3, title["y"] + title["height"] * 0.5, steps=5)
        page.wait_for_timeout(1500)
        self.assertEqual(page.evaluate(self.AWAY), "0", "it left its letter")
        page.mouse.move(5, 790)
        self.settle(page)
        page.mouse.move(title["x"] + title["width"] * 0.3, title["y"] + title["height"] * 0.5, steps=5)
        page.wait_for_timeout(900)
        page.evaluate("scrollTo(0, 400)")
        page.wait_for_timeout(700)
        self.assertEqual(page.evaluate(self.AWAY), "1", "the reader dives through it, so it is home")
        self.clean(page)

    def test_it_answers_to_a_finger(self):
        page = self.home(390, 844, has_touch=True, is_mobile=True)
        self.settle(page)
        title = page.locator(".nom:visible").bounding_box()
        page.touchscreen.tap(title["x"] + title["width"] * 0.25, title["y"] + title["height"] * 0.5)
        page.wait_for_timeout(1300)
        self.assertEqual(page.evaluate(self.AWAY), "0")
        self.settle(page)
        self.clean(page)

    def test_a_still_page_loses_nothing(self):
        for label, settings in (("reduced motion", {"reduced_motion": "reduce"}), ("no WebGL", {"script": WITHOUT}), ("no script", {"java_script_enabled": False})):
            with self.subTest(when=label):
                page = self.home(**settings)
                self.assertEqual(page.evaluate(self.CANVASES), 0)
                self.assertEqual(page.evaluate(self.AWAY), "1")
                self.assertGreater(len(page.locator("main").inner_text().split()), 60)
                self.assertEqual(page.problems, [])

    def test_a_lost_context_gives_the_still_pictures_back(self):
        page = self.home()
        self.settle(page)
        lose = "document.querySelectorAll('canvas.toile').forEach((c) => { const x = c.getContext('webgl2').getExtension('WEBGL_lose_context'); (window.__x ||= []).push(x); x.loseContext(); })"
        page.evaluate(lose)
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate("document.querySelectorAll('.est-vivant').length"), 0)
        page.evaluate("window.__x.forEach((x) => x.restoreContext())")
        page.wait_for_timeout(500)
        self.assertEqual(page.evaluate("document.querySelectorAll('.est-vivant').length"), 2)
        title = page.locator(".nom-ligne").bounding_box()
        page.mouse.move(title["x"] + title["width"] * 0.3, title["y"] + title["height"] * 0.5, steps=5)
        page.wait_for_timeout(1500)
        self.assertEqual(page.evaluate(self.AWAY), "0")

    def test_no_horizontal_scrolling_and_accessibility(self):
        for width, height in ((320, 640), (390, 844), (844, 390), (1024, 768), (1920, 1080)):
            with self.subTest(width=width):
                page = self.home(width, height)
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
        if AXE.is_file():
            page = self.open("site/index.html", reduced_motion="reduce", bypass_csp=True)
            page.wait_for_timeout(700)
            page.evaluate(AXE.read_text(encoding="utf-8") + "; 0")
            found = page.evaluate("axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }).then((r) => r.violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(', ')}`))")
            self.assertEqual(found, [])

    def test_its_buttons_open_pages_that_exist(self):
        page = self.home()
        links = page.evaluate("[...document.querySelectorAll('a[href$=html]')].map((a) => a.getAttribute('href'))")
        self.assertEqual(sorted(links), [f"demo/{name}.html" for name in PAGES])


class ShowcaseKit(base.Browser):
    """the ready-made site that the skill can copy: it builds, opens everywhere, and stays complete without a script"""
    def test_builds_and_opens(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            copy = pathlib.Path(folder) / "kit"
            shutil.copytree(ROOT / "skills/glassdrop/assets/showcase-kit", copy, ignore=shutil.ignore_patterns("__pycache__", "public", "verif"))
            (copy / "interdits.txt").write_text("# nothing to protect\n", encoding="utf-8")
            built = subprocess.run([sys.executable, "build.py", "--reduit"], cwd=copy, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            path = (copy / "public/index.html").relative_to(ROOT).as_posix()
            for width, height, settings in ((1440, 900, {}), (390, 844, {}), (820, 1180, {"reduced_motion": "reduce"}), (390, 844, {"java_script_enabled": False})):
                with self.subTest(width=width, **settings):
                    page = self.open(path, width, height, **settings)
                    page.wait_for_timeout(1500)
                    self.assertEqual(page.problems, [])
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                    self.assertGreater(len(page.locator("main").inner_text().split()), 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
