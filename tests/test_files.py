"""What the scripts may read, copy, delete, print, and how long they may work. Each test replays an attack in its own temporary folder.

run:  python3 -m unittest tests.test_files -v      (the classes Kit* need Pillow, the class KitBrowser needs Playwright)
Every private value here is invented. The real repository is only read: tests work on copies.
"""
import contextlib
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import unittest
import zlib

from tests.test_security import PIL, UNBOXED, Folder, Outside, http, playwright
from tests.test_tools import ROOT, SKILL, run

NOTE = "PRIVATE-NOTE-OF-THIS-TEST"
PARTS = ("scripts", "skills", "demo", "site", "home", "docs", "evals")
LEFT = shutil.ignore_patterns("__pycache__", "node_modules", "results", ".build", "public", "public-refuse", "verif", "construits.json")


def content(folder):
    """everything in a folder, to prove that nothing moved (Python writes its own __pycache__ when a script runs)"""
    return {p.relative_to(folder).as_posix(): os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None for p in sorted(folder.rglob("*")) if "__pycache__" not in p.parts}


class Repository(Folder):
    def setUp(self):
        super().setUp()
        self.copy = self.folder / "repository"
        for name in PARTS:
            shutil.copytree(ROOT / name, self.copy / name, ignore=LEFT)
        for name in ("LICENSE", "README.md", "requirements-dev.txt"):
            shutil.copy(ROOT / name, self.copy / name)
        self.site = self.folder / "site"
        self.outside = self.write("elsewhere/private.txt", NOTE)

    def script(self, name, *args, **more):
        return run(name, *args, home=self.copy, **more)

    def assertRefused(self, reason=""):
        """the check fails, the build fails, and nothing of the target is in a site"""
        check, build = self.script("check_private.py"), self.script("build_site.py", "--out", self.site)
        self.assertEqual(check.returncode, 1, check.stdout[-400:])
        self.assertIn("link", check.stdout)
        self.assertNotEqual(build.returncode, 0, build.stdout)
        self.assertFalse(self.site.exists(), "nothing is put in place")
        self.assertEqual([p.name for p in self.folder.iterdir() if p.name.startswith(".site")], [], "nothing is left behind")
        for result in (check, build):
            self.assertNotIn(NOTE, result.stdout + result.stderr)
        return check, build


class Links(Repository):
    def test_the_copy_is_clean_without_a_link(self):
        """without this, the tests below could be green because the copy is refused for another reason"""
        self.assertEqual(self.script("check_private.py").returncode, 0, self.script("check_private.py").stdout[-600:])
        self.assertEqual(self.script("build_site.py", "--out", self.site).returncode, 0)

    def test_a_link_to_a_file_outside(self):
        self.link("repository/demo/a.txt", self.outside)
        self.assertRefused()

    def test_a_link_to_a_private_file_of_the_repository(self):
        self.write("repository/docs/note.md", NOTE)
        self.link("repository/demo/a.txt", pathlib.Path("../docs/note.md"))
        self.assertRefused()

    def test_a_link_to_a_folder(self):
        self.link("repository/demo/assets/more", self.outside.parent)
        self.assertRefused()

    def test_a_broken_link(self):
        self.link("repository/demo/a.txt", self.folder / "nothing/here")
        self.assertRefused()

    def test_a_link_to_a_link_to_a_link(self):
        self.link("repository/docs/two", self.outside)
        self.link("repository/docs/one", pathlib.Path("two"))
        self.link("repository/demo/a.txt", pathlib.Path("../docs/one"))
        self.assertRefused()

    def test_a_link_with_the_name_of_a_folder_that_is_skipped(self):
        for name in ("node_modules", "results", "dist", "__pycache__"):
            with self.subTest(name=name):
                path = self.link(f"repository/demo/{name}", self.outside.parent)
                self.assertRefused()
                path.unlink()

    def test_a_part_of_the_sources_that_is_a_link(self):
        for part in ("demo", "skills/glassdrop/lib", "skills/glassdrop"):
            with self.subTest(part=part):
                shutil.move(self.copy / part, self.folder / "moved")
                self.link(f"repository/{part}", self.folder / "moved")
                self.assertNotEqual(self.script("build_site.py", "--out", self.site).returncode, 0)
                self.assertFalse(self.site.exists())
                (self.copy / part).unlink()
                shutil.move(self.folder / "moved", self.copy / part)

    def test_a_site_already_there_is_kept_when_a_build_is_refused(self):
        self.assertEqual(self.script("build_site.py", "--out", self.site).returncode, 0)
        before = content(self.site)
        self.link("repository/demo/a.txt", self.outside)
        self.assertNotEqual(self.script("build_site.py", "--out", self.site).returncode, 0)
        self.assertEqual(content(self.site), before)

    def test_a_folder_named_like_a_result_is_read(self):
        self.write("repository/demo/results/notes.txt", "see /ho" + "me/somebody/file")
        self.assertEqual(self.script("check_private.py").returncode, 1)
        self.assertNotEqual(self.script("build_site.py", "--out", self.site).returncode, 0, "the site is read before it is put in place")
        self.assertFalse(self.site.exists())

    def test_a_kind_of_file_that_is_not_expected_stops_the_build(self):
        for name in ("demo/notes.md", "demo/.env", "demo/data.json", "skills/glassdrop/lib/key.pem", "demo/.hidden/a.js"):
            with self.subTest(name=name):
                path = self.write(f"repository/{name}", "x")
                self.assertNotEqual(self.script("build_site.py", "--out", self.site).returncode, 0)
                self.assertFalse(self.site.exists())
                path.unlink()

    @unittest.skipIf(shutil.which("git") is None, "git is not installed")
    def test_a_link_that_only_git_knows(self):
        """on Windows, git writes a link as a small text file"""
        self.write("repository/demo/a.txt", "../docs/note.md")
        git = lambda *args, **more: subprocess.run(["git", "-C", str(self.copy), *args], capture_output=True, text=True, check=True, **more).stdout.strip()
        git("init", "-q")
        blob = git("hash-object", "-w", "--stdin", input="../docs/note.md")
        git("update-index", "--add", "--cacheinfo", f"120000,{blob},demo/a.txt")
        result = self.script("check_private.py")
        self.assertEqual(result.returncode, 1)
        self.assertIn("demo/a.txt is a link", result.stdout)

    def test_the_scanner_calls_every_link_an_error_and_follows_none(self):
        self.write("web/index.html", "<html></html>")
        self.write("web/docs/note.md", NOTE)
        for name, target in (("in.txt", pathlib.Path("docs/note.md")), ("out.txt", self.outside), ("folder", self.outside.parent), ("broken", pathlib.Path("no/where"))):
            with self.subTest(link=name):
                path = self.link(f"web/{name}", target)
                result = run("security_scan.py", self.folder / "web")
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"{name}:1  link", result.stdout)
                accepted = self.write("accepted.txt", f"{name} | link | 1 | I know this one")
                self.assertEqual(run("security_scan.py", self.folder / "web", "--accept", accepted).returncode, 0, "a person can accept it, by hand")
                path.unlink()

    def test_a_link_never_enters_the_archive(self):
        for name, target in (("lib/more.js", self.outside), ("references/more.md", pathlib.Path("quality.md")), ("recipes/more", self.outside.parent), ("scripts/broken.py", pathlib.Path("no"))):
            with self.subTest(link=name):
                path = self.link(f"repository/skills/glassdrop/{name}", target)
                result = self.script("package_skill.py", "--out", self.folder / "dist")
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.folder / "dist").exists())
                path.unlink()
        self.link("dist", self.outside.parent)
        self.assertNotEqual(self.script("package_skill.py", "--out", self.folder / "dist").returncode, 0)
        self.assertEqual([p.name for p in self.outside.parent.iterdir()], ["private.txt"])
        for part in ("skills/glassdrop", "skills"):          # the folder itself
            with self.subTest(part=part):
                shutil.move(self.copy / part, self.folder / "moved")
                self.link(f"repository/{part}", self.folder / "moved")
                self.assertNotEqual(self.script("package_skill.py", "--out", self.folder / "other").returncode, 0)
                self.assertFalse((self.folder / "other").exists())
                (self.copy / part).unlink()
                shutil.move(self.folder / "moved", self.copy / part)
        self.assertEqual(self.script("package_skill.py", "--out", self.folder / "other").returncode, 0, "and the real one is packed")


@unittest.skipUnless(os.name == "nt", "only Windows has junctions")
class Junctions(Repository):
    """a link between folders that Windows lets everybody create, and that Python does not call a link"""
    def junction(self, name, target):
        import _winapi
        path = self.folder / name
        try:
            _winapi.CreateJunction(str(target), str(path))
            os.readlink(path)
        except OSError:
            self.skipTest("no junctions here (Wine): nothing would be tested")
        return path

    def test_in_the_sources(self):
        self.write("repository/docs/private/note.txt", NOTE)
        for target in (self.outside.parent, self.copy / "docs/private"):
            with self.subTest(target=target.name):
                path = self.junction("repository/demo/more", target)
                self.assertRefused()
                self.assertNotEqual(run("security_scan.py", self.copy / "demo").returncode, 0)
                path.rmdir()
        self.junction("repository/skills/glassdrop/lib/more", self.outside.parent)
        self.assertNotEqual(self.script("package_skill.py", "--out", self.folder / "dist").returncode, 0)

    def test_as_a_destination(self):
        self.write("mine/thesis.txt", "three years")
        self.junction("way", self.folder / "mine")
        for script, out in (("build_site.py", "way"), ("build_site.py", "way/site"), ("package_skill.py", "way")):
            with self.subTest(script=script, out=out):
                self.assertNotEqual(self.script(script, "--out", self.folder / out).returncode, 0)
                self.assertEqual([p.name for p in (self.folder / "mine").iterdir()], ["thesis.txt"])


class Destination(Repository):
    """what build_site.py may delete"""
    def build(self, out):
        return self.script("build_site.py", "--out", out)

    def assertUntouched(self, folder, out=None):
        before = content(folder)
        result = self.build(out or folder)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(content(folder), before)
        self.assertNotIn("Traceback", result.stderr)

    def test_a_forged_marker_proves_nothing(self):
        self.write("mine/thesis.txt", "three years")
        self.write("mine/.glassdrop-site", "")
        self.assertUntouched(self.folder / "mine")

    def test_even_an_exact_list_proves_nothing(self):
        data = b"three years"
        self.write("mine/thesis.txt", data)
        self.write("mine/.glassdrop-site", json.dumps({"files": {"thesis.txt": hashlib.sha256(data).hexdigest()}}))
        self.assertUntouched(self.folder / "mine")

    def test_strange_lists(self):
        self.write("mine/thesis.txt", "three years")
        for text in ("[]", "null", '{"files": 3}', '{"files": [1]}', "{" * 5000, b"\xff\xfe"):
            with self.subTest(list=text[:20]):
                self.write("mine/.glassdrop-site", text)
                self.assertUntouched(self.folder / "mine")

    def test_personal_documents(self):
        self.write("mine/index.html", "<html>my own page</html>")
        self.assertUntouched(self.folder / "mine")

    def test_a_git_repository(self):
        self.write("mine/.git/HEAD", "ref: refs/heads/main")
        self.write("mine/.glassdrop-site", "")
        self.assertUntouched(self.folder / "mine")

    def test_a_site_that_was_changed_by_hand(self):
        self.assertEqual(self.build(self.site).returncode, 0)
        for what in ("added", "changed", "folder", "link"):
            with self.subTest(what=what):
                page = self.site / "demo/glass.html"
                original = page.read_bytes()
                if what == "added":
                    extra = self.write("site/demo/mine.html", "x")
                elif what == "changed":
                    page.write_bytes(original + b"<!-- mine -->")
                elif what == "folder":
                    extra = self.site / "photos"
                    extra.mkdir()
                else:
                    extra = self.link("site/demo/more.html", self.outside)
                self.assertUntouched(self.site)
                page.write_bytes(original)
                if what != "changed":
                    extra.rmdir() if what == "folder" else extra.unlink()
        self.assertEqual(self.build(self.site).returncode, 0, "exactly as it was made: it can be replaced")

    def test_a_destination_that_is_a_link(self):
        self.write("mine/thesis.txt", "three years")
        self.link("site", self.folder / "mine")
        self.assertUntouched(self.folder / "mine", self.site)
        self.assertTrue(self.site.is_symlink())

    def test_a_parent_that_is_a_link(self):
        self.write("mine/thesis.txt", "three years")
        self.link("way", self.folder / "mine")
        self.assertUntouched(self.folder / "mine", self.folder / "way/site")
        self.assertUntouched(self.folder / "mine", self.folder / "way/deeper/site")

    def test_folders_that_hold_work(self):
        for out in (self.copy, self.copy / "demo", self.copy / "skills/new", self.folder):
            with self.subTest(out=out.name):
                before = content(self.copy)
                self.assertNotEqual(self.build(out).returncode, 0)
                self.assertEqual(content(self.copy), before)
        self.write("mine", "a file")
        self.assertNotEqual(self.build(self.folder / "mine").returncode, 0)
        self.assertEqual((self.folder / "mine").read_text(), "a file")
        home = {**os.environ, "HOME": str(self.folder / "person"), "USERPROFILE": str(self.folder / "person")}
        (self.folder / "person").mkdir()
        self.assertNotEqual(self.script("build_site.py", "--out", self.folder / "person", env=home).returncode, 0)

    def test_a_new_and_an_empty_destination_then_a_second_build(self):
        (self.folder / "empty").mkdir()
        for out in (self.folder / "new/deep/site", self.folder / "empty"):
            with self.subTest(out=out.name):
                self.assertEqual(self.build(out).returncode, 0)
                first = content(out)
                self.assertIn("index.html", first)
                self.assertEqual(self.build(out).returncode, 0, "its own site can be built again")
                self.assertEqual(content(out), first)
                self.assertEqual([p.name for p in out.parent.iterdir() if p.name.startswith(f".{out.name}")], [])

    def test_an_old_page_leaves_with_the_old_site(self):
        self.write("repository/demo/old.html", "<!doctype html><html><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'\"><title>x</title></html>")
        self.assertEqual(self.build(self.site).returncode, 0)
        (self.copy / "demo/old.html").unlink()
        self.assertEqual(self.build(self.site).returncode, 0)
        self.assertFalse((self.site / "demo/old.html").exists())


class AddRecipe(Folder):
    """a skill whose own files were replaced by links"""
    def setUp(self):
        super().setUp()
        self.skill = self.folder / "skill"
        shutil.copytree(SKILL, self.skill, ignore=LEFT)
        self.project = self.folder / "project"
        self.project.mkdir()
        self.outside = self.write("elsewhere/private.txt", NOTE)

    def add(self, *args):
        return run("add_recipe.py", "liquid-lens", "--to", self.project, *args, home=self.skill)

    def test_a_companion_that_is_a_link_is_never_read(self):
        for name in ("recipes/liquid-lens/liquid-lens.css", "recipes/liquid-lens/liquid-lens.d.ts", "recipes/liquid-lens/liquid-lens.js", "lib/stage.js", "lib/types.d.ts", "LICENSE"):
            for target in (self.outside, self.skill / "SKILL.md", self.folder / "nothing"):
                with self.subTest(file=name, target=target.name):
                    path = self.skill / name
                    original = path.read_bytes() if path.exists() else None
                    path.unlink(missing_ok=True)
                    self.link(f"skill/{name}", target)
                    for more in ((), ("--dry-run",), ("--force",)):
                        result = self.add(*more)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertNotIn(NOTE, result.stdout + result.stderr)
                        self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(list(self.project.iterdir()), [])
                    path.unlink()
                    if original is not None:
                        path.write_bytes(original)

    def test_a_folder_of_the_skill_that_is_a_link(self):
        shutil.move(self.skill / "lib", self.folder / "elsewhere/lib")
        self.link("skill/lib", self.folder / "elsewhere/lib")
        self.assertNotEqual(self.add().returncode, 0)
        self.assertEqual(list(self.project.iterdir()), [])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no pipes on this system")
    def test_a_pipe_does_not_block(self):
        path = self.skill / "recipes/liquid-lens/liquid-lens.css"
        path.unlink(missing_ok=True)
        os.mkfifo(path)
        started = time.monotonic()
        self.assertNotEqual(self.add().returncode, 0)
        self.assertLess(time.monotonic() - started, 10)

    def test_options_still_do_what_they_say(self):
        self.assertIn("would copy", self.add("--dry-run").stdout)
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertEqual(self.add().returncode, 0)
        target = self.project / "glassdrop/recipes/liquid-lens/liquid-lens.js"
        self.assertEqual(target.read_bytes(), (SKILL / "recipes/liquid-lens/liquid-lens.js").read_bytes())
        target.write_text("// mine\n")
        self.assertIn("KEPT", self.add().stdout)
        self.assertEqual(target.read_text(), "// mine\n")
        self.assertEqual(self.add("--force").returncode, 0)
        self.assertNotEqual(target.read_text(), "// mine\n")


# invented values, cut in two so that the scan of this repository does not find them here
PRIVATE = {"an address": "camille.fictif" + "@exemple-prive.fr", "a telephone": "06 98" + " 76 54 32", "a name of the list": "Zorglub" + "Industries", "a private network": "192.168." + "77.41",
           "a token": "gh" + "p_" + "Zz9Yy8Xx7Ww6" * 3, "a key": "AK" + "IA" + "FICTIFFICTIF1234", "a secret": "pass" + 'word = "tournesol-bleu-42"', "a path": "/ho" + "me/camillefictive/site"}
PIECES = ("camille.fictif", "exemple-prive", "98 76", "54 32", "zorglub", "77.41", "zz9yy8", "fictiffictif", "tournesol", "camillefictive")


class Quiet(Folder):
    """what was found must not travel further: terminal, JSON, reports"""
    def assertQuiet(self, *texts):
        for text in texts:
            for piece in PIECES:
                self.assertNotIn(piece, text.lower())

    def test_the_scanner_and_the_private_check(self):
        words = self.write("words.txt", "zorglubindustries\n")
        for what, value in PRIVATE.items():
            with self.subTest(what=what):
                self.write("site/page.html", f"<html>\n<p>{value}</p>\n<script>x.inner" + f"HTML = '{value}'</script></html>")
                plain, data = (run("security_scan.py", self.folder / "site", "--words", words, *more) for more in ((), ("--json",)))
                self.assertEqual(plain.returncode, 1)
                self.assertQuiet(plain.stdout, plain.stderr, data.stdout, data.stderr)
                self.assertIn("page.html:3", plain.stdout, "the place is said")
                json.loads(data.stdout)
                check = run("check_private.py", self.folder / "site", home=ROOT, env={**os.environ, "PRIVATE_WORDS": "zorglubindustries"})
                self.assertEqual(check.returncode, 1)
                self.assertQuiet(check.stdout, check.stderr)

    def test_a_private_value_in_the_name_of_a_file(self):
        words = self.write("words.txt", "zorglubindustries\n")
        self.write("site/ZorglubIndustries.html", "<html></html>")
        self.write("site/folder of ZorglubIndustries/a.js", "ev" + "al(x)")
        result = run("security_scan.py", self.folder / "site", "--words", words)
        self.assertEqual(result.returncode, 1)
        self.assertQuiet(result.stdout, run("security_scan.py", self.folder / "site", "--words", words, "--json").stdout)

    def test_a_wrong_expression_is_named_by_its_number(self):
        words = self.write("words.txt", "fine\nZorglubIndustries(\n")
        self.write("site/a.html", "<html></html>")
        result = run("security_scan.py", self.folder / "site", "--words", words)
        self.assertEqual(result.returncode, 2)
        self.assertIn("word 2", result.stderr)
        self.assertQuiet(result.stdout, result.stderr)
        result = run("check_private.py", self.folder / "site", home=ROOT, env={**os.environ, "PRIVATE_WORDS": "ZorglubIndustries("})
        self.assertEqual(result.returncode, 1)
        self.assertQuiet(result.stdout, result.stderr)


class Alphabet(Repository):
    """Windows, when another program reads the output: an old alphabet, without arrows. An agent always reads the output this way"""
    old = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252"}

    def test_a_strange_character_does_not_stop_a_script(self):
        text = "\u2192 \u2717 \u6f22\u5b57 \u00ab caf\u00e9 \u00bb"
        self.write("web/a.html", f"<html><script>x.inner" + f"HTML = '{text}'</script></html>")
        result = run("security_scan.py", self.folder / "web", env=self.old)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(text, result.stdout)
        self.write("repository/demo/a.html", f"<html><script>x.inner" + f"HTML = '{text}'</script></html>")
        result = self.script("build_site.py", "--out", self.site, env=self.old)
        self.assertEqual(result.returncode, 1)
        self.assertIn(text, result.stderr, "the reason is said")
        self.assertFalse(self.site.exists())

    def test_memory_follows_the_size_of_the_file(self):
        """the largest size that is accepted was reserved for each file, however small"""
        self.write("small.txt", "x" * 1000)
        for folder, code in ((SKILL / "scripts", "import safe; read = lambda: (safe.source(f'{d}/small.txt', d), safe.read_text(f'{d}/small.txt'))"),
                             (SKILL / "assets/showcase-kit/outils", "import surete; read = lambda: surete.lire(d, 'small.txt', None, 200_000_000)")):
            with self.subTest(folder=folder.name):
                result = subprocess.run([sys.executable, "-c", f"import sys, tracemalloc; sys.path.insert(0, {str(folder)!r}); d = {str(self.folder)!r}; {code}; tracemalloc.start(); read(); print(tracemalloc.get_traced_memory()[1])"],
                                        capture_output=True, text=True, check=False)
                self.assertLess(int(result.stdout or 10 ** 12), 1_000_000, result.stderr)


class Audit(unittest.TestCase):
    """the exception for a known flaw must stay narrow"""
    def judge(self, package="pillow", version="13.0.0", name="CVE-2026-137940", fixed=()):
        from audit_python import judge
        return judge(package, version, {"id": name, "aliases": [], "fix_versions": list(fixed)})[0]

    def test_only_this_flaw_of_this_version_is_accepted(self):
        self.assertTrue(self.judge())
        for other in ({"name": "CVE-2026-1"}, {"package": "playwright"}, {"version": "13.0.1"}, {"fixed": ["13.0.2"]}):
            with self.subTest(**other):
                self.assertIsNone(self.judge(**other))

    def test_the_part_that_has_the_flaw_is_used_nowhere(self):
        from audit_python import EXCEPTIONS, users
        for rule in EXCEPTIONS.values():
            self.assertEqual([name for name in users(rule["never used"]) if not name.startswith("tests/")], [])

    def test_a_missing_tool_is_not_a_success(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/audit_python.py")], capture_output=True, text=True, check=False, env={**os.environ, "PATH": ""})
        self.assertEqual(result.returncode, 2)
        self.assertIn("NOT DONE", result.stdout)


class Workflows(unittest.TestCase):
    """the checks exist only if GitHub runs them, in the right order"""
    def steps(self, name):
        return (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")

    def assertOrder(self, text, *steps):
        places = [text.find(step) for step in steps]
        self.assertNotIn(-1, places, dict(zip(steps, places)))
        self.assertEqual(places, sorted(places))

    def test_the_demo_is_checked_before_and_after_it_is_built(self):
        self.assertOrder(self.steps("pages.yml"), "check_private.py\n", "build_site.py", "check_private.py _site", "upload-pages-artifact")
        self.assertOrder(self.steps("ci.yml"), "check_private.py\n", "build_site.py", "check_private.py _site")

    def test_every_check_is_run(self):
        text = self.steps("ci.yml")
        for step in ("validate_skill.py", "check_assets.py", "audit_python.py", "npm audit", "test:unit", "test:types", "test:tools", "test:kit", "windows-latest", "macos-latest", "test:browser", "package_skill.py --check", "npm ci --ignore-scripts"):
            self.assertIn(step, text)
        self.assertNotIn("continue-on-error", text + self.steps("pages.yml") + self.steps("release.yml"))
        self.assertOrder(self.steps("release.yml"), "check_private.py --release", "check_assets.py", "package_skill.py --check", "actions/attest@")


# ---------------------------------------------------------------- the showcase kit
class KitFolder(Folder):
    def setUp(self):
        super().setUp()
        self.kit = self.folder / "kit"
        shutil.copytree(SKILL / "assets/showcase-kit", self.kit, ignore=LEFT)
        (self.kit / "interdits.txt").write_text("# nothing to protect\n", encoding="utf-8")
        self.outside = self.write("elsewhere/private.webp", NOTE)

    def tool(self, name, *args, **env):
        return subprocess.run([sys.executable, str(self.kit / name), *map(str, args)], cwd=self.kit, capture_output=True, text=True, encoding="utf-8", check=False, timeout=300,
                              env={**os.environ, "SANS_BAC_A_SABLE": "oui", **env})

    def build(self, *args):
        return self.tool("build.py", *args, "--reduit")


@unittest.skipIf(PIL is None, "Pillow is not installed")
class KitFiles(KitFolder):
    def assertUntouched(self, folder, out=None):
        before = content(folder)
        result = self.build(out or folder)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(content(folder), before)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual([p.name for p in self.folder.iterdir() if p.name.startswith((".construction", ".ancien"))], [])

    def test_a_forged_list_proves_nothing(self):
        data = b"three years"
        self.write("mine/thesis.txt", data)
        for known in (["thesis.txt"], {"thesis.txt": hashlib.sha256(data).hexdigest()}, 3, None):
            with self.subTest(list=str(known)[:20]):
                (self.kit / "construits.json").write_text(json.dumps({str(self.folder / "mine"): known}))
                self.assertUntouched(self.folder / "mine")
        for text in ("[]", "nothing", ""):
            (self.kit / "construits.json").write_text(text)
            self.assertUntouched(self.folder / "mine")

    def test_personal_documents_and_a_git_repository(self):
        self.write("mine/index.html", "<html>my own page</html>")
        self.write("work/.git/HEAD", "ref: refs/heads/main")
        for name in ("mine", "work"):
            self.assertUntouched(self.folder / name)

    def test_a_destination_or_a_parent_that_is_a_link(self):
        self.write("mine/thesis.txt", "three years")
        self.link("site", self.folder / "mine")
        self.link("way", self.folder / "mine")
        for out in ("site", "way/site"):
            with self.subTest(out=out):
                self.assertUntouched(self.folder / "mine", self.folder / out)

    def test_its_own_site_can_be_built_again_unless_someone_worked_on_it(self):
        site = self.folder / "deep/site"
        for _ in range(2):
            result = self.build(site)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        page = site / "index.html"
        original = page.read_bytes()
        page.write_bytes(original + b"<!-- mine -->")
        self.assertUntouched(site)
        page.write_bytes(original)
        self.write("deep/site/assets/img/mine.webp", "x")
        self.assertUntouched(site)

    def test_a_site_that_leaks_does_not_replace_the_good_one(self):
        site = self.folder / "site"
        self.assertEqual(self.build(site).returncode, 0)
        before = content(site)
        (self.kit / "interdits.txt").write_text("brume\n", encoding="utf-8")
        result = self.build(site)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(content(site), before)
        self.assertTrue((self.folder / "site-refuse/index.html").is_file())

    def test_no_link_is_copied_from_the_kit(self):
        for name in ("fonts/more.woff2", "img/more.webp", "captures/galet.webp", "racine/CNAME", "css/style.css", "js/main.js", "page.html", "favicon.svg", "titre.json", "contenu.py", "fichiers/LISEZMOI.txt"):
            with self.subTest(link=name):
                path = self.kit / name
                original = path.read_bytes() if path.exists() else None
                target = self.outside if name != "contenu.py" else self.write("elsewhere/contenu.py", original)
                if original is not None:
                    path.unlink()
                self.link(f"kit/{name}", target)
                if name.startswith("fichiers/"):
                    self.setting("BOUTONS = {**BOUTONS, 'accueil': [('plein', 'bas', 'LISEZMOI.txt', ('x', 'x'))]}")
                result = self.build(self.folder / "site")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn(NOTE, result.stdout + result.stderr)
                self.assertFalse((self.folder / "site").exists())
                path.unlink()
                if original is not None:
                    path.write_bytes(original)

    def setting(self, line):
        path = self.kit / "contenu.py"
        if not hasattr(self, "settings"):
            self.settings = path.read_text(encoding="utf-8")
        path.write_text(f"{self.settings}\n{line}\n", encoding="utf-8")

    def test_the_settings_are_read_and_never_run(self):
        mark = self.folder / "RAN"
        for line in (f"open({str(mark)!r}, 'w')", f"import os; os.system('touch {mark}')", f"X = __import__('os').system('touch {mark}')", f"X = [open({str(mark)!r}, 'w') for _ in (1,)]", f"def f(x=open({str(mark)!r}, 'w')): pass",
                     f"X = dict(a=open({str(mark)!r}, 'w'))", "X = 'a' * 10 ** 10", "while True: pass", "X = (" * 300):
            with self.subTest(line=line[:40]):
                self.setting(line)
                for tool in ("build.py", "outils/images.py"):
                    result = self.tool(tool, *(("icones",) if "images" in tool else (self.folder / "site",)))
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("contenu.py", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(mark.exists())
        self.setting(f"open({str(mark)!r}, 'w').close()")
        self.assertEqual(self.build(self.folder / "site", "--executer-contenu").returncode, 0, "a person can still ask for it")
        self.assertTrue(mark.exists())

    def test_settings_that_would_enter_the_style_or_an_address(self):
        for line in ("SITE = dict(**SITE, verre='red;} body{display:none')", "CARTES = [{**dict(id='a', ton='ciel', genre='objet', nature='a', titre='a', accroche='a', texte='a', images=[('galet.webp', 'a')]), 'sur': '1;}*{color:red'}]",
                     "SITE = {**SITE, 'domaine': 'https://a.fr/\"><script>'}", "CARTES = [dict(id='a', ton='ciel', genre='fenetre', nature='a', titre='a', accroche='a', texte='a', images=[('../interdits.webp', 'a')])]", "T = 3", "CARTES = ('a',)", "SITE = {**SITE, 'nom': 'x' * 3}"):
            with self.subTest(line=line[:50]):
                self.setting(line)
                result = self.build(self.folder / "site")
                self.assertEqual(result.returncode, 1)
                self.assertIn("contenu.py", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    # ---- outils/images.py
    def test_strange_names_of_pictures(self):
        picture, before = self.kit / "img/apercu.png", content(self.folder)
        for name in ("../escaped", "a/b", "a\\b", "..", ".hidden", "/tmp/escaped", "C:x", "a\nb", "a\tb", "", "x" * 65, "con", "é", "a.b", "-a"):
            with self.subTest(name=name[:20]):
                for command in ("photo", "objet"):
                    result = self.tool("outils/images.py", command, picture, name)
                    self.assertEqual(result.returncode, 1)
                    self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(content(self.folder), before)

    def test_a_picture_is_not_replaced_without_asking_and_never_through_a_link(self):
        picture = self.kit / "img/apercu.png"
        photo = lambda *more: self.tool("outils/images.py", "photo", picture, "galet", *more)
        before = (self.kit / "captures/galet.webp").read_bytes()
        self.assertEqual(photo().returncode, 1)
        self.assertEqual((self.kit / "captures/galet.webp").read_bytes(), before)
        self.assertEqual(photo("--remplacer").returncode, 0)
        self.assertNotEqual((self.kit / "captures/galet.webp").read_bytes(), before)
        (self.kit / "captures/galet.webp").unlink()
        self.link("kit/captures/galet.webp", self.outside)
        self.assertEqual(photo("--remplacer").returncode, 1)
        self.assertEqual(self.outside.read_text(), NOTE)
        shutil.move(self.kit / "captures", self.folder / "moved")
        self.link("kit/captures", self.folder / "moved")
        self.assertEqual(self.tool("outils/images.py", "photo", picture, "new").returncode, 1)
        self.assertFalse((self.folder / "moved/new.webp").exists())

    # ---- outils/apercu.py
    def test_the_preview_takes_files_of_the_site_only(self):
        site, out = self.folder / "site", self.folder / "preview.html"
        self.assertEqual(self.build(site).returncode, 0)
        preview = lambda *more: self.tool("outils/apercu.py", site, out, *more)
        self.assertEqual(preview().returncode, 0, preview().stderr)
        self.assertGreater(out.stat().st_size, 300_000)
        self.assertEqual(preview().returncode, 0, "a preview replaces a preview")
        page, original = site / "index.html", (site / "index.html").read_text(encoding="utf-8")
        shutil.copy(self.outside, self.folder / "private.webp")
        self.link("site/assets/img/link.webp", self.outside)
        self.write("site/assets/img/heavy.webp", b"\0" * 21_000_000)
        self.write("site/assets/img/data.json", "{}")
        out.unlink()
        for source in ("assets/../../private.webp", "assets/img/link.webp", "assets/img/heavy.webp", "assets/img/data.json", "assets/img/%2e%2e/a.webp", "assets//etc/passwd", "assets/img/nothing.webp"):
            with self.subTest(source=source):
                page.write_text(original.replace("</body>", f'<img src="{source}"></body>'), encoding="utf-8")
                result = preview()
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(out.exists())
        page.write_text(original, encoding="utf-8")
        self.write("preview.html", "<html>my own work</html>")
        self.assertEqual(preview().returncode, 1, "another file is not replaced")
        self.assertEqual(out.read_text(), "<html>my own work</html>")
        page.write_bytes(original.replace("\n", "\r\n").encode("utf-8"))             # as an editor of Windows leaves it
        result = preview("--remplacer")
        self.assertEqual(result.returncode, 0, result.stderr)
        for wrong in (site / "preview.html", self.folder / "preview.txt", self.folder / "no/where.html"):
            self.assertEqual(self.tool("outils/apercu.py", site, wrong).returncode, 1)
            self.assertFalse(wrong.exists())
        self.link("linked.html", self.outside)
        self.assertEqual(self.tool("outils/apercu.py", site, self.folder / "linked.html", "--remplacer").returncode, 1)
        self.assertEqual(self.outside.read_text(), NOTE)

    # ---- controle.py: what it says
    def check(self, *args, **env):
        return self.tool("controle.py", self.folder / "web", "--reduit", *args, **env)

    def test_the_check_never_prints_what_it_found(self):
        (self.kit / "interdits.txt").write_text("zorglubindustries\n", encoding="utf-8")
        quiet = Quiet.assertQuiet
        for what, value in PRIVATE.items():
            with self.subTest(what=what):
                self.write("web/page.txt", f"one\ntwo {value}\n")
                self.write("web/more.html", f"<html>\n<a href=\"https://a.example/{value}\">x</a><img src=\"https://a.example/{value}\"><script src=\"{value}\"></script></html>")
                result = self.check()
                self.assertEqual(result.returncode, 1)
                self.assertIn("page.txt:2", result.stdout)
                quiet(self, result.stdout, result.stderr)
        self.write("web/ZorglubIndustries.txt", "x")
        (self.kit / "interdits.txt").write_text("zorglubindustries\nZorglubIndustries(\n", encoding="utf-8")
        result = self.check()
        self.assertIn("ligne 2", result.stderr)
        quiet(self, result.stdout, result.stderr)

    @unittest.skipUnless(os.name == "posix", "false tools are shell scripts")
    def test_metadata_is_named_not_quoted(self):
        tools = self.false_tools(exiftool='echo "[PDF] Author : Camille.Fictif ZorglubIndustries"')
        self.write("web/a.pdf", b"%PDF-1.4")
        result = self.check(PATH=tools)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Author", result.stdout)
        Quiet.assertQuiet(self, result.stdout, result.stderr)

    # ---- controle.py: limits
    def false_tools(self, **scripts):
        folder = self.folder / "tools"
        folder.mkdir(exist_ok=True)
        for name in ("tesseract", "pdftotext", "exiftool"):
            path = folder / name
            path.write_text(f"#!/bin/sh\n{scripts.get(name, 'exit 0')}\n")
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return f"{folder}{os.pathsep}/usr/bin{os.pathsep}/bin"

    @unittest.skipUnless(os.name == "posix", "false tools are shell scripts")
    def test_a_tool_that_never_ends_or_never_stops_talking(self):
        self.write("web/a.pdf", b"%PDF-1.4")
        for script, reason in (("sleep 60", "délai"), ("yes AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "trop longue"), ("exit 3", "malformé")):
            with self.subTest(script=script):
                started = time.monotonic()
                result = self.check(PATH=self.false_tools(pdftotext=script), DELAI_OUTIL="2")
                self.assertEqual(result.returncode, 1, "what could not be read must not be published")
                self.assertIn(reason, result.stdout)
                self.assertLess(time.monotonic() - started, 20)

    def png(self, width, height, data=b""):
        chunk = lambda kind, body: len(body).to_bytes(4, "big") + kind + body + zlib.crc32(kind + body).to_bytes(4, "big")
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\x08\x00\x00\x00\x00") + chunk(b"IDAT", data or zlib.compress(b"\0" * 100)) + chunk(b"IEND", b"")

    def test_pictures_that_are_too_large_or_broken(self):
        real = (self.kit / "img/apercu.png").read_bytes()
        cases = {"huge dimensions": self.png(60_000, 60_000), "too many pixels": self.png(15_000, 15_000), "cut": real[: len(real) // 2], "no data": self.png(100, 100), "not a picture": b"hello", "empty": b"", "wrong end": real[:-300] + b"\0" * 300}
        for what, data in cases.items():
            with self.subTest(what=what):
                shutil.rmtree(self.folder / "web", ignore_errors=True)
                self.write("web/a.png", data)
                started = time.monotonic()
                result = self.check()
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("a.png", result.stdout)
                self.assertNotIn("Traceback", result.stderr)
                photo = self.tool("outils/images.py", "photo", self.folder / "web/a.png", "new")
                self.assertEqual(photo.returncode, 1)
                self.assertNotIn("Traceback", photo.stderr)
                self.assertFalse((self.kit / "captures/new.webp").exists())
                self.assertLess(time.monotonic() - started, 20)

    def test_files_that_are_too_heavy_or_are_not_text(self):
        for name, data in (("a.txt", b"a" * 6_000_000), ("a.pdf", b"%PDF" + b"\0" * 51_000_000), ("b.txt", b"\xff\xfe\x00bad"), ("a.webp", b"\0" * 21_000_000)):
            with self.subTest(name=name):
                shutil.rmtree(self.folder / "web", ignore_errors=True)
                self.write(f"web/{name}", data)
                result = self.check()
                self.assertEqual(result.returncode, 1)
                self.assertIn("ne doit pas partir", result.stdout)
                self.assertNotIn("Traceback", result.stderr)

    def test_a_link_in_the_site_is_an_alert(self):
        self.write("web/a.txt", "x")
        for name, target in (("b.txt", self.outside), ("more", self.outside.parent), ("c.txt", pathlib.Path("a.txt"))):
            with self.subTest(link=name):
                path = self.link(f"web/{name}", target)
                result = self.check()
                self.assertEqual(result.returncode, 1)
                self.assertIn("lien", result.stdout)
                self.assertNotIn(NOTE, result.stdout)
                path.unlink()


HOSTILE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>x</title><link rel="stylesheet" href="http://127.0.0.1:PORT/style"></head><body style="margin:0;background:#fff">
<img src="http://127.0.0.1:PORT/picture"><img src="../private/key.png" width="200" height="200"><iframe src="SECRET" width="200" height="200"></iframe><a id="d" download href="http://127.0.0.1:PORT/download">x</a>
<script>
fetch('http://127.0.0.1:PORT/fetch', { mode: 'no-cors' }).catch(() => {}); try { new WebSocket('ws://127.0.0.1:PORT/live'); } catch {} navigator.sendBeacon('http://127.0.0.1:PORT/beacon', 'x');
document.getElementById('d').click();
for (const p of ['/../private/key.png', '/%2e%2e/private/key.png', '/.env', '/notes.txt', '/link.png', '/'])
  fetch(p).then((r) => { if (r.ok) document.body.style.background = '#f00'; });
navigator.serviceWorker?.register('/worker.js').then(() => { document.body.style.background = '#f00'; }).catch(() => {});
</script></body></html>"""


@unittest.skipIf(playwright is None or PIL is None, "Playwright or Pillow is not installed")
class KitBrowser(KitFolder):
    """a page that tries to leave its folder while images.py takes its picture"""
    def attack(self, *more, online=False):
        outside = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Outside)
        outside.seen = []
        threading.Thread(target=outside.serve_forever, daemon=True).start()
        self.addCleanup(outside.server_close)
        self.addCleanup(outside.shutdown)
        from PIL import Image
        (self.folder / "work/private").mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (50, 50), "#f00").save(self.folder / "work/private/key.png")
        secret = self.write("work/private/key.html", "<body style='background:#f00'>")
        for name in (".env", "notes.txt"):
            self.write(f"work/page/{name}", NOTE)
        self.write("work/page/worker.js", "")
        with contextlib.suppress(unittest.SkipTest, FileExistsError):
            self.link("work/page/link.png", self.folder / "work/private/key.png")
        page = self.write("work/page/index.html", HOSTILE.replace("PORT", str(outside.server_port)).replace("SECRET", secret.as_uri()))
        folder = page.parent
        if online:                                          # the same page, given by its address like a site online
            class Site(http.server.SimpleHTTPRequestHandler):
                def __init__(site, *args, **options):
                    super().__init__(*args, directory=str(folder), **options)

                def log_message(site, *args):
                    pass

            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            page = f"http://127.0.0.1:{server.server_port}/index.html"
        result = self.tool("outils/images.py", "fenetre", page, "attack", "600x400", *more)
        return result, {path.split("?")[0] for path in outside.seen}

    def test_nothing_leaves_and_nothing_else_is_seen(self):
        result, seen = self.attack()
        self.assertEqual(result.returncode, 0, result.stderr[-600:])
        self.assertEqual(seen, set(), "something reached the outside")
        self.assertIn("coupée", result.stdout)
        from PIL import Image
        colors = Image.open(self.kit / "captures/attack.webp").convert("RGB").getcolors(2_000_000)
        self.assertEqual([c for n, c in colors if c[0] > 200 and c[1] < 90 and c[2] < 90], [], "no private file in the picture, no path that opened, no service worker")
        self.assertEqual([p.name for p in self.kit.rglob("*download*")], [])

    def test_this_attack_works_when_the_door_is_open(self):
        """without this, the test above could be green because the attack is broken"""
        result, seen = self.attack("--allow-network")
        self.assertEqual(result.returncode, 0, result.stderr[-600:])
        self.assertLessEqual({"/style", "/picture", "/fetch", "/live", "/beacon"}, seen)

    def test_a_site_online_can_be_kept_at_its_own_address(self):
        result, seen = self.attack("--son-site", online=True)
        self.assertEqual(result.returncode, 0, result.stderr[-600:])
        self.assertEqual(seen, set())
        result, seen = self.attack("--allow-network", "--remplacer", online=True)
        self.assertEqual(result.returncode, 0, result.stderr[-600:])
        self.assertLessEqual({"/style", "/picture", "/fetch", "/live", "/beacon"}, seen)

    def test_a_page_that_never_ends_or_leaves_gives_a_clear_answer(self):
        page = self.write("a.html", "<script>location.href = 'http://127.0.0.1:9/'</script>")
        result = self.tool("outils/images.py", "fenetre", page, "leaves")
        self.assertIn("coupée", result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        result = self.tool("outils/images.py", "fenetre", "http://127.0.0.1:9/", "new", "--son-site")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.kit / "captures/new.webp").exists())

    def test_a_site_online_needs_a_clear_yes(self):
        for address in ("https://example.com/", "http://127.0.0.1:9/", "file:///etc/hosts", "ftp://example.com/a"):
            result = self.tool("outils/images.py", "fenetre", address, "new")
            self.assertEqual(result.returncode, 1)
            self.assertFalse((self.kit / "captures/new.webp").exists())

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() == 0, "only for root")
    def test_the_sandbox_is_never_removed_in_silence(self):
        result = self.tool("outils/images.py", "fenetre", self.write("a.html", "<p>x"), "new", SANS_BAC_A_SABLE="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bac à sable", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
