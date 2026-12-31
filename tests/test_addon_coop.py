"""Fresh packaged install. Set GODOT_BIN and GDT_ADDON_ZIP to gate an exact release artifact."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ENGINE = os.environ.get("GODOT_BIN") or shutil.which("godot4") or shutil.which("godot")


@unittest.skipUnless(ENGINE, "a Godot editor is required")
class CoopEditorInstall(unittest.TestCase):
    def run_install(self, custom):
        with tempfile.TemporaryDirectory(prefix="gdt-clean-install-") as temp:
            work = Path(temp)
            project = work / "empty project"
            project.mkdir()
            (project / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="CoopInstallSmoke"\n'
                'run/flush_stdout_on_print=true\n[threading]\nworker_pool/max_threads=2\n'
                '[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            archive = os.environ.get("GDT_ADDON_ZIP")
            if not archive:
                archive = work / "toolkit.zip"
                subprocess.run([sys.executable, "-B", ROOT / "scripts/package_addon.py", archive],
                               cwd=work, check=True, capture_output=True, timeout=10)
            self.assertEqual([x.name for x in project.iterdir()], ["project.godot"])
            with zipfile.ZipFile(archive) as z:
                z.extractall(project)
            addon = project / "addons/godot_dev_toolkit"
            self.assertIn('version="0.2.0"', (addon / "plugin.cfg").read_text())
            self.assertTrue((addon / "runtime/.gdignore").exists())
            # Only this test observer and the later opt-in adapter are outside the product ZIP.
            probe = project / "addons/probe"
            probe.mkdir()
            shutil.copyfile(ROOT / "tests/coop_addon_probe.gd", probe / "probe.gd")
            (probe / "plugin.cfg").write_text(
                '[plugin]\nname="Probe"\nauthor="Test"\nversion="1"\ndescription="Test"\nscript="probe.gd"\n')
            with (project / "project.godot").open("a") as settings:
                settings.write('[editor_plugins]\nenabled=PackedStringArray('
                               '"res://addons/godot_dev_toolkit/plugin.cfg", "res://addons/probe/plugin.cfg")\n')
            env = os.environ.copy()
            env.pop("GDT_TEST_ADAPTER", None)
            for key in ("HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                        "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
                env[key] = str(work / key)
            if custom:
                for name in ("fixture.gd", "fixture.tscn"):
                    shutil.copyfile(addon / "runtime/demo" / name, project / name)
                (project / "expected.json").write_text('{"host":1,"p1":1}')
                env["GDT_TEST_ADAPTER"] = "1"
            engine = ENGINE
            if os.name == "nt":
                engine = shutil.copyfile(ENGINE, work / "godot.exe")
                (work / "_sc_").touch()
            result = subprocess.run([engine, "--headless", "--editor", "--path", project],
                                    env=env, cwd=work, capture_output=True, timeout=120)
            log = (result.stdout + result.stderr).decode("utf-8", "replace")
            self.assertEqual(result.returncode, 0, log)
            self.assertIn("COOP_EDITOR probe finished", log, log)
            self.assertNotIn("SCRIPT ERROR:", log, log)
            if custom:
                self.assertIn("COOP_EDITOR adapter: PASS", log, log)
            reports = [json.loads(p.read_text()) for p in work.rglob("reconnect-*.json")]
            self.assertCountEqual([r["status"] for r in reports], ["PASS", "FAIL"] + (["PASS"] if custom else []))
            self.assertTrue(all(r["redacted"] == True for r in reports))
            self.assertEqual(len(list(project.rglob("reconnect-*.json"))), 0)
            print("\n".join(l for l in log.splitlines() if l.startswith(("Godot Engine", "COOP_EDITOR"))))

    def test_clean_empty_project(self):
        self.run_install(False)

    def test_opt_in_custom_adapter(self):
        self.run_install(True)
