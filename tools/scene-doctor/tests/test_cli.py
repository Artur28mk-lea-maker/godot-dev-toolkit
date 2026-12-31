"""Black-box tests using only synthetic text resources."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "scene_doctor.py"
EXAMPLES = HERE.parent / "examples"
GODOT = shutil.which("godot4") or shutil.which("godot")


class SceneDoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "project"
        shutil.copytree(EXAMPLES / "good", self.project)

    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, str(CLI), *map(str, args)], cwd=self.root,
                                capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result

    def report(self, code=0):
        result = self.run_cli("project", "--json", code=code)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def scene(self, declaration):
        (self.project / "main.tscn").write_bytes(
            (f'\ufeff[gd_scene format=3]\n{declaration}\n[node name="Demo" type="Node"]\n').encode())

    def test_samples_and_read_only(self):
        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in self.project.rglob("*") if p.is_file()}
        before = snapshot()
        self.assertEqual(self.report(), {"files": 3, "paths_checked": 2, "findings": []})
        self.assertEqual(snapshot(), before)
        output = self.run_cli(EXAMPLES / "broken", code=1).stdout
        self.assertEqual(output.count("res://textures/stripe.tres"), 1)
        self.assertIn('"res://main.tscn":3 missing "res://textures/stripe.tres"', output)

    def test_gdignore_hides_embedded_project_from_host(self):
        isolated = self.project / "addons" / "tool" / "runtime"
        nested = isolated / "demo"
        nested.mkdir(parents=True)
        (isolated / ".gdignore").touch()
        (nested / "fixture.tscn").write_text('[gd_scene format=3]\n[ext_resource path="res://fixture.gd" id="1"]\n')
        self.assertEqual(self.report(), {"files": 3, "paths_checked": 2, "findings": []})

    def test_nested_missing_and_repaired(self):
        asset = self.project / "textures" / "sunset.tres"
        asset.rename(asset.with_name("Sunset.tres"))
        self.assertEqual(self.report(1)["findings"], [{
            "source": "res://textures/stripe.tres", "line": 3,
            "target": "res://textures/sunset.tres", "status": "missing"
        }])
        asset.with_name("Sunset.tres").rename(asset)
        self.assertFalse(self.report()["findings"])

    def test_comments_embedded_strings_and_generated_directories(self):
        self.scene('; [ext_resource path="res://missing"]')
        with (self.project / "main.tscn").open("a", encoding="utf-8") as stream:
            stream.write('text = "Line one\n[ext_resource path=\\"res://fake\\"]\n"\n')
        (self.project / ".godot").mkdir()
        (self.project / ".godot" / "bad.tres").write_bytes(b"\xff")
        (self.project / "demo.gd").write_text('var item = load("res://fake")', encoding="utf-8")
        self.assertEqual(self.report()["paths_checked"], 1)

    def test_relative_paths_spaces_and_duplicates(self):
        path = self.project / "textures" / "stripe.tres"
        path.write_text('[gd_resource type="Resource" format=3]\n'
                        '[ext_resource id="1" path = "../blue sky.tres" type="Resource"] ; test\n'
                        '[ext_resource path="res://blue sky.tres" id="2"]\n[resource]\n',
                        encoding="utf-8")
        findings = self.report(1)["findings"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["target"], "res://blue sky.tres")
        path.with_name("sunset.tres").rename(self.project / "blue sky.tres")
        self.report()

    def test_unicode_spaces_in_resource_names(self):
        asset = self.project / "textures" / "sunset.tres"
        source = self.project / "textures" / "stripe.tres"
        # A normal editor-visible filename, with a non-breaking space.
        name = "Қоңыр\u00a0аспан.tres"
        asset = asset.rename(asset.with_name(name))
        source.write_text(source.read_text(encoding="utf-8").replace("sunset.tres", name),
                          encoding="utf-8")
        self.assertEqual(self.report()["findings"], [])
        asset.unlink()
        self.assertEqual(self.report(1)["findings"], [{
            "source": "res://textures/stripe.tres", "line": 3,
            "target": "res://textures/" + name, "status": "missing"
        }])
        self.scene('[ext_resource path="res://bad\tname.tres" id="1"]')
        self.run_cli(self.project, code=2)

    def test_uids_are_not_reported_as_broken(self):
        self.scene('[ext_resource uid="uid://abc" path="res://textures/stripe.tres" id="1"]')
        self.assertEqual(self.report()["paths_checked"], 2)
        self.scene('[ext_resource uid="uid://abc" path="res://old.tres" id="1"]\n'
                   '[ext_resource uid="uid://xyz" id="2"]')
        self.assertEqual([f["status"] for f in self.report(2)["findings"]],
                         ["uid_fallback_absent", "uid_only"])

    def test_invalid_input_is_not_a_pass(self):
        self.assertIn("project.godot", self.run_cli(".", code=2).stderr)
        for decl in ('[ext_resource path="res://../outside"]', '[ext_resource path="/tmp/demo"]',
                     '[ext_resource path="bad]', '[ext_resource type="Texture2D"]',
                     '[ext_resource path="res://ok" path="res://hidden"]', "x" * 16385):
            with self.subTest(decl=decl[:60]):
                self.scene(decl)
                result = self.run_cli(self.project, "--json", code=2)
                self.assertEqual(result.stdout, "")
                self.assertIn('"res://main.tscn":2', result.stderr)
        (self.project / "main.tscn").write_bytes(b"\xff")
        self.assertIn("utf-8", self.run_cli(self.project, code=2).stderr)

    @unittest.skipUnless(GODOT, "Godot 4 required for scene round trip")
    def test_godot_loads_nested_resources_and_saves_a_scene(self):
        env = os.environ.copy()
        for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CACHE_HOME",
                    "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
            env[key] = str(self.root / key)
        probe = subprocess.run([GODOT, "--version"], capture_output=True, timeout=10, env=env)
        if not probe.stdout.strip().startswith(b"4."):
            self.skipTest("requires Godot 4")
        shutil.copyfile(HERE / "roundtrip.gd", self.project / "roundtrip.gd")
        result = subprocess.run([GODOT, "--headless", "--path", str(self.project),
                                 "--script", "res://roundtrip.gd"], cwd=self.root, env=env,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertTrue((self.project / "copy.tscn").is_file())
        self.assertEqual(self.report(), {"files": 4, "paths_checked": 3, "findings": []})


if __name__ == "__main__":
    unittest.main()
