"""Tests of the scripts. Standard library only.

run:  python3 -m unittest tests.test_tools -v
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import warnings
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/glassdrop"
sys.path.insert(0, str(ROOT / "scripts"))


def run(script, *args, home=SKILL, **more):
    return subprocess.run([sys.executable, str(home / "scripts" / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", **more)


class Tools(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)

    def write(self, name, text):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    # ---- the skill itself
    def test_skill_is_valid(self):
        result = run("validate_skill.py", home=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_validation_sees_mistakes(self):
        copy = self.folder / "glassdrop"
        shutil.copytree(SKILL, copy)
        page = copy / "SKILL.md"
        page.write_text(page.read_text(encoding="utf-8").replace("name: glassdrop", "name: Glass_Drop").replace("references/motion.md", "references/nothing.md"), encoding="utf-8")
        guide = copy / "recipes/liquid-lens/RECIPE.md"
        guide.write_text(guide.read_text(encoding="utf-8").replace("| `bend` |", "| `curve` |"), encoding="utf-8")
        result = run("validate_skill.py", copy, home=ROOT)
        self.assertEqual(result.returncode, 1)
        for expected in ("name:", "dead link references/nothing.md", "options differ from the code: ['bend', 'curve']"):
            self.assertIn(expected, result.stdout)

    def test_archive_is_reproducible_complete_and_clean(self):
        for name in ("a", "b"):
            result = run("package_skill.py", "--check", "--out", self.folder / name, home=ROOT)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        first, second = ((self.folder / n / "glassdrop.skill").read_bytes() for n in ("a", "b"))
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())
        with zipfile.ZipFile(self.folder / "a/glassdrop.skill") as archive:
            names = archive.namelist()
            self.assertEqual({n.split("/")[0] for n in names}, {"glassdrop"})
            self.assertIn("glassdrop/SKILL.md", names)
            self.assertIn("glassdrop/LICENSE", names)
            self.assertIn("glassdrop/assets/showcase-kit/fonts/LICENCE_Inter.txt", names)
            self.assertFalse([n for n in names if any(bad in n for bad in ("__pycache__", ".DS_Store", "interdits.txt", "node_modules", ".git/", "tests/"))])
            self.assertEqual({i.date_time for i in archive.infolist()}, {(1980, 1, 1, 0, 0, 0)})

    def test_installed_archive_works_alone(self):
        run("package_skill.py", "--out", self.folder / "dist", home=ROOT)
        skills = self.folder / "home/.claude/skills"
        with zipfile.ZipFile(self.folder / "dist/glassdrop.skill") as archive:
            archive.extractall(skills)
        project = self.folder / "project"
        project.mkdir()
        result = run("add_recipe.py", "press-button", "--to", project, home=skills / "glassdrop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((project / "glassdrop/recipes/press-button/press-button.js").is_file())
        self.assertTrue((project / "glassdrop/lib/spring.js").is_file())

    # ---- detect_stack
    def test_detects_frameworks(self):
        cases = {"Next.js": ({"next": "16.1.0", "react": "19.3.1", "three": "0.188.0"}, "react"), "Nuxt": ({"nuxt": "4.2.0"}, "vue"), "SvelteKit": ({"@sveltejs/kit": "2.50.0", "svelte": "5.63.0"}, "svelte"),
                 "Astro": ({"astro": "6.0.0"}, None), "Vue": ({"vue": "3.5.48"}, "vue")}
        for name, (dependencies, adapter) in cases.items():
            with self.subTest(framework=name):
                self.write("package.json", json.dumps({"dependencies": dependencies, "devDependencies": {"tailwindcss": "4.1.0"}}))
                self.write("pnpm-lock.yaml", "")
                report = json.loads(run("detect_stack.py", self.folder, "--json").stdout)
                self.assertEqual((report["framework"], report["adapter"], report["package_manager"], report["styling"]), (name, adapter, "pnpm", ["Tailwind CSS"]))
                self.assertEqual(report["animation_libraries"], ["three"] if name == "Next.js" else [])

    def test_detects_a_plain_page_and_its_policy(self):
        self.write("index.html", '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'">')
        report = json.loads(run("detect_stack.py", self.folder, "--json").stdout)
        self.assertEqual((report["framework"], report["adapter"], report["security_policy"]), ("plain HTML, CSS and JavaScript", None, ["index.html"]))

    def test_broken_manifest_does_not_stop_it(self):
        self.write("package.json", "{ not json")
        self.assertEqual(run("detect_stack.py", self.folder).returncode, 0)

    # ---- add_recipe
    def test_every_recipe_can_be_copied_with_what_it_imports(self):
        names = [p.name for p in (SKILL / "recipes").iterdir()]
        result = run("add_recipe.py", *names, "--scene", "watch-movement", "--scene", "pavilion", "--scene", "lamps", "--adapter", "react", "--to", self.folder)
        self.assertEqual(result.returncode, 0, result.stderr)
        base = self.folder / "glassdrop"
        for path in base.rglob("*.js"):
            for target in re.findall(r"from '(\.[^']+)'", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / target).resolve().is_file(), f"{path.name}: {target}")
        self.assertIn("MIT License", (base / "LICENSE").read_text(encoding="utf-8"))

    def test_files_changed_by_hand_are_kept(self):
        run("add_recipe.py", "liquid-lens", "--to", self.folder)
        target = self.folder / "glassdrop/recipes/liquid-lens/liquid-lens.css"
        target.write_text("/* mine */", encoding="utf-8")
        result = run("add_recipe.py", "liquid-lens", "--to", self.folder)
        self.assertIn("KEPT", result.stdout)
        self.assertEqual(target.read_text(encoding="utf-8"), "/* mine */")
        run("add_recipe.py", "liquid-lens", "--to", self.folder, "--force")
        self.assertIn("gd-lens", target.read_text(encoding="utf-8"))

    def test_refuses_what_does_not_exist(self):
        for args in (("nothing", "--to", self.folder), ("../../LICENSE", "--to", self.folder), ("liquid-lens", "--to", self.folder / "missing")):
            self.assertEqual(run("add_recipe.py", *args).returncode, 2)
        self.assertEqual(list(self.folder.iterdir()), [])

    # ---- security_scan
    def test_finds_dangerous_code(self):
        self.write("a.js", "ev" + "al('1');\nbox.inner" + "HTML = name;\nsetTimeout('go()', 1);\nlocalStorage.setItem('authToken', t);\n")
        self.write("b.html", "<html><a href=\"java" + "script:go()\">x</a><script src=\"https://cdn.example/x.js\"></script><p onclick=\"go()\"></p></html>")
        self.write("c.md", "key AKIA" + "ABCDEFGHIJKLMNOP and server 192.168." + "1.20 in /ho" + "me/alice/site")
        self.write(".env", "A=1")
        report = json.loads(run("security_scan.py", self.folder, "--json").stdout)
        rules = {f["rule"] for f in report["findings"]}
        for rule in ("code from text", "HTML from text", "script address", "outside file without a fingerprint", "inline handler", "secret", "address of a private network", "path of a computer", "token in browser storage", "environment file"):
            self.assertIn(rule, rules)
        self.assertEqual(run("security_scan.py", self.folder).returncode, 1)

    def test_accepts_clean_code(self):
        self.write("a.js", "title.textContent = name;\nmodel.evaluate(1);\nconst same = a.innerHTML === b;\nfetch('/api/menu');\nimport('./more.js');\nimage.src = 'img/a.webp';\nclass MyFunction {}\nconst policy = document.title;\n")
        self.write("a.css", "@import url('more.css');\n.a { background: url(img/a.webp); }\n")
        self.write("a.html", """<html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self';\n img-src 'self' data: https:"><a href="https://example.org" target="_blank" rel="noopener">x</a></html>""")
        result = run("security_scan.py", self.folder, "--strict")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("clean: 3 files read", result.stdout)

    def test_forbidden_words(self):
        self.write("page.html", "<html><p>Made for Contoso</p></html>")
        words = self.folder.parent / f"{self.folder.name}-words.txt"
        words.write_text("# clients\n\\bcontoso\\b\n", encoding="utf-8")
        self.addCleanup(words.unlink)
        self.assertEqual(run("security_scan.py", self.folder).returncode, 0)
        self.assertEqual(run("security_scan.py", self.folder, "--words", words).returncode, 1)

    # ---- contrast
    def test_contrast(self):
        self.assertIn("21.00:1", run("contrast.py", "#000", "#fff").stdout)
        self.assertEqual(run("contrast.py", "#000", "#fff").returncode, 0)
        result = run("contrast.py", "#8a99", "#ffffff")
        self.assertEqual(result.returncode, 1)
        self.assertIn("nearest text colour that passes", result.stdout)
        self.assertNotEqual(run("contrast.py", "red", "#fff").returncode, 0)

    # ---- repository
    def test_scripts_compile_without_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for path in [*ROOT.glob("scripts/*.py"), *SKILL.rglob("*.py")]:
                with self.subTest(script=path.name):
                    compile(path.read_text(encoding="utf-8"), str(path), "exec")

    def test_version_is_changed_everywhere(self):
        for name in ("scripts", ".claude-plugin"):
            shutil.copytree(ROOT / name, self.folder / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("package.json", "package-lock.json", "CHANGELOG.md", "skills/glassdrop/SKILL.md"):
            self.write(name, (ROOT / name).read_text(encoding="utf-8"))
        before = {name: (ROOT / name).read_text(encoding="utf-8") for name in ("package.json", ".claude-plugin/plugin.json")}
        old = json.loads(before["package.json"])["version"]
        self.assertEqual(run("set_version.py", "9.8.7", "--date", "2030-01-02", home=self.folder).returncode, 0)
        for name, text in before.items():
            self.assertEqual((self.folder / name).read_text(encoding="utf-8"), text.replace(f'"{old}"', '"9.8.7"'), "only the version changes")
        self.assertEqual(json.loads((self.folder / "package-lock.json").read_text(encoding="utf-8"))["version"], "9.8.7")
        self.assertIn('version: "9.8.7"', (self.folder / "skills/glassdrop/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("## [9.8.7] - 2030-01-02", (self.folder / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertNotEqual(run("set_version.py", "v1", home=self.folder).returncode, 0)

    def test_nothing_private(self):
        result = run("check_private.py", home=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_hidden_data_in_pictures_is_found(self):
        from check_private import metadata
        path = self.folder / "a.webp"
        path.write_bytes(b"RIFF\x1a\0\0\0WEBPEXIF\x04\0\0\0abcd")
        self.assertEqual(metadata(path), ["EXIF"])
        for name, data, expected in (("IMG.JPG", b"\xff\xd8\xff\xe1\x00\x10Exif\x00\x00GPS", ["EXIF"]), ("a.jpeg", b"\xff\xd8\xff\xe0" + b"\0" * 90000 + b"http://ns.adobe.com/xap/1.0/", ["XMP"]), ("a.gif", b"GIF89a\x21\xfe\x05hello", ["comment"]),
                                     ("a.pdf", b"%PDF-1.7 /Author (someone)", ["author"]), ("A.AVIF", b"\0\0\0\x20ftypavif...Exif", ["EXIF"]), ("a.png", b"not a picture", ["unknown"]), ("a.heic", b"\0\0\0\x20ftypheix", ["unknown"])):
            with self.subTest(name=name):
                path = self.folder / name
                path.write_bytes(data)
                self.assertEqual(metadata(path), expected)
                self.assertEqual(run("check_private.py", self.folder, home=ROOT).returncode, 1)
                path.unlink()

    def test_private_words_are_required_to_release_and_never_printed(self):
        self.write("page.html", "<html><p>Made for Contoso</p></html>")
        clean = {k: v for k, v in os.environ.items() if k != "PRIVATE_WORDS"}
        if not any((ROOT / name).exists() for name in ("interdits.txt", "private-words.txt")):
            result = run("check_private.py", self.folder, home=ROOT, env=clean)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("INCOMPLETE", result.stdout)
            self.assertEqual(run("check_private.py", self.folder, "--release", home=ROOT, env=clean).returncode, 1)
            result = run("check_private.py", self.folder, "--release", home=ROOT, env={**clean, "PRIVATE_WORDS": "nobody\ncontoso\n"})
            self.assertEqual(result.returncode, 1)
            self.assertIn("page.html:1  forbidden word: word 2 of your list", result.stdout)
            self.assertNotIn("ontoso", result.stdout)
            self.assertEqual(run("check_private.py", self.folder, "--release", home=ROOT, env={**clean, "PRIVATE_WORDS": "nobody"}).returncode, 0)

    def test_what_was_a_simple_warning_stops_a_publication(self):
        for text in ("see /ho" + "me/alice/site", "server 192.168." + "1.20", 'pass' + 'word: "correct-horse-battery"'):
            with self.subTest(text=text):
                self.write("notes.md", text)
                self.assertEqual(run("check_private.py", self.folder, home=ROOT).returncode, 1)

    def test_site_is_built_and_served_with_headers(self):
        out = self.folder / "site"
        self.assertEqual(run("build_site.py", "--out", out, home=ROOT).returncode, 0)
        self.assertTrue((out / "index.html").is_file())
        self.assertFalse((out / "skills/glassdrop/SKILL.md").exists())
        server = subprocess.Popen([sys.executable, str(ROOT / "scripts/serve.py"), "--port", "0", "--folder", str(out)], stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait)
        self.addCleanup(server.terminate)
        address = server.stdout.readline().split()[1]
        with urllib.request.urlopen(address) as answer:
            self.assertEqual(answer.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn(b"Glassdrop", answer.read())
        self.write("mine/keep.txt", "x")
        self.assertNotEqual(run("build_site.py", "--out", self.folder / "mine", home=ROOT).returncode, 0, "never deletes a folder it did not make")


if __name__ == "__main__":
    unittest.main(verbosity=2)
