"""Install the public ZIP in a disposable editor project, never in the user's project."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GODOT = os.environ.get("GODOT_BIN") or shutil.which("godot4") or shutil.which("godot")


class EditorAddon(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.package = self.work / "toolkit.zip"
        self.command = [sys.executable, "-B", ROOT / "scripts/package_addon.py", self.package]
        subprocess.run(self.command, cwd=self.work, check=True, capture_output=True, timeout=10)

    def test_contents_and_no_overwrite(self):
        with zipfile.ZipFile(self.package) as archive:
            self.assertEqual(sorted(archive.namelist()), ["addons/godot_dev_toolkit/" + name for name in (
                "LICENSE", "README.md", "coop_lab.gd", "localization_checker.py", "plugin.cfg", "plugin.gd",
                "runtime/.gdignore", "runtime/coop_tester.py", "runtime/demo/fixture.gd",
                "runtime/demo/fixture.tscn", "runtime/demo/project.godot", "scene_doctor.py")])
        original = self.package.read_bytes()
        result = subprocess.run(self.command, cwd=self.work, capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.package.read_bytes(), original)

    @unittest.skipUnless(GODOT, "Godot editor required")
    def test_editor_callbacks(self):
        project = self.work / "editor project"
        shutil.copytree(ROOT / "tools/scene-doctor/examples/good", project)
        with zipfile.ZipFile(self.package) as archive:
            archive.extractall(project)
        probe = project / "addons/probe"
        probe.mkdir()
        shutil.copyfile(ROOT / "tests/addon_probe.gd", probe / "probe.gd")
        (probe / "plugin.cfg").write_text(
            '[plugin]\nname="Probe"\nauthor="Test"\nversion="1"\ndescription="Test"\nscript="probe.gd"\n')
        with (project / "project.godot").open("a") as settings:
            settings.write('\n[editor_plugins]\nenabled=PackedStringArray('
                           '"res://addons/godot_dev_toolkit/plugin.cfg", "res://addons/probe/plugin.cfg")\n')
        csv = project / "translations.csv"
        csv.write_text("keys,en,fr\nHELLO,Hello {name},Bonjour {user}\n")
        env = os.environ.copy()
        for key in ("HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                    "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
            env[key] = str(self.work / key)
        engine = GODOT
        if os.name == "nt":
            engine = shutil.copyfile(GODOT, self.work / "godot.exe")
            (self.work / "_sc_").touch()
        run = subprocess.run([engine, "--headless", "--editor", "--path", project],
                             env=env, cwd=self.work, capture_output=True, timeout=60)
        log = (run.stdout + run.stderr).decode("utf-8", errors="replace")
        self.assertEqual(run.returncode, 0, log)
        self.assertIn("Toolkit probe finished", log, log)
        self.assertIn("[Toolkit] PASS", log, log)
        self.assertIn("[Toolkit] FAIL", log, log)
        self.assertIn("locale fr", log, log)
        self.assertNotIn("SCRIPT ERROR:", log, log)
        self.assertIn("Bonjour {user}", csv.read_text())
