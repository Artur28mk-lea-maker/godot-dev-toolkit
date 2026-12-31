"""Black-box tests with synthetic CSV files and an optional Godot 4 import."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "localization_checker.py"
EXAMPLES = HERE.parent / "examples"
GODOT = shutil.which("godot4") or shutil.which("godot")


class TestLocalization(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.csv = self.work / "test.csv"

    def check(self, data, code, *args):
        self.csv.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        before = self.csv.read_bytes(), self.csv.stat().st_mtime_ns
        result = subprocess.run([sys.executable, str(CLI), self.csv.name, *args],
                                cwd=self.work, capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertEqual((self.csv.read_bytes(), self.csv.stat().st_mtime_ns), before)
        self.assertNotIn("Traceback", result.stderr)
        if code == 2:
            self.assertEqual(result.stdout, "")
            return result.stderr
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_examples(self):
        output = self.check((EXAMPLES / "broken.csv").read_bytes(), 1)
        self.assertIn("line 2: key 'HELLO', locale ru: expected ['{player}'] from en, found ['{name}']", output)
        self.assertIn("line 3: key 'SHOP', locale kk: missing text", output)
        self.assertIn("line 5: duplicate key 'SHOP' (first on line 3)", output)
        self.assertIn("FAIL: 3 findings", output)
        self.assertIn("PASS: 0 findings", self.check((EXAMPLES / "fixed.csv").read_bytes(), 0))

    def test_quoted_text_bom_multiline_and_physical_line_numbers(self):
        data = ('\ufeffkeys,en,ru\r\n"КҮН,АЙ","Sun, ""Moon""\r\nHello","Солнце, Луна"\r\n'
                '"КҮН,АЙ",Hello,  \r\n')
        output = self.check(data, 1)
        self.assertIn("line 4: duplicate key 'КҮН,АЙ' (first on line 2)", output)
        self.assertIn("line 4: key 'КҮН,АЙ', locale ru: missing text", output)

    def test_base_selection_order_counts_and_empty_source(self):
        data = ("keys,en,ru,kk\n"
                "A,{x} {y} {x},{x} {x} {y},{x} {y}\n"
                "B,{x},  ,{z}\n")
        output = self.check(data, 1, "--base", "ru")
        self.assertIn("key 'A', locale kk: expected ['{x}', '{x}', '{y}'] from ru", output)
        self.assertIn("key 'B', locale ru: missing text", output)
        self.assertIn("FAIL: 2 findings", output)
        self.assertIn("base locale absent", self.check(data, 2, "--base", "es"))

    def test_malformed_files_never_pass_or_print_partial_results(self):
        for data, message in [
            (b"keys,en,ru\nA,A,\xff", "invalid UTF-8"),
            (b"A\0B", "NUL"),
            ("keys,en\nA,Text\n", "two locales"),
            ("keys,en,en\nA,A,A\n", "duplicate locale"),
            ("keys,en,\nA,A,A\n", "empty locale"),
            ("keys" + ",en" * 129, "more than 128 locales"),
            ("keys,en,ru\n", "no translation rows"),
            ("keys,en,ru\n ,Hi,Hi\n", "empty key"),
            ("keys,en,ru\nA,Hi,\nB,Bye\n", "line 3: expected 3 columns"),
            ('keys,en,ru\nA,"unfinished', "invalid CSV near line 2"),
            (b"x" * (1024 * 1024 + 1), "exceeds 1 MiB"),
        ]:
            with self.subTest(message=message):
                self.assertIn(message, self.check(data, 2))

    def test_report_limit_and_terminal_controls(self):
        data = "keys,en,ru\n" + "".join(f"K{i}\x1b,Hello,\n" for i in range(52))
        output = self.check(data, 1)
        self.assertNotIn("\x1b", output)
        self.assertIn("2 more findings omitted", output)
        self.assertIn("FAIL: 52 findings", output)
        long_key = self.check("keys,en,ru\n" + "X" * 2048 + ",Hi,\n", 1)
        self.assertEqual(len(long_key.splitlines()[0]), 1024)

    @unittest.skipUnless(GODOT, "Godot not on PATH")
    def test_real_import(self):
        env = os.environ.copy()
        for key in ("HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                    "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
            env[key] = str(self.work / key)
        engine = GODOT
        if os.name == "nt":
            # Keep the Windows editor's self-contained profile next to a temporary copy.
            engine = shutil.copyfile(GODOT, self.work / "godot.exe")
            (self.work / "_sc_").touch()
        version = subprocess.run([engine, "--version"], cwd=self.work, env=env,
                                 capture_output=True, timeout=10)
        if not version.stdout.strip().startswith(b"4."):
            self.skipTest("requires Godot 4")
        project = self.work / "project"
        project.mkdir()
        (project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="CSV Test"\n'
            '[threading]\nworker_pool/max_threads=2\n', encoding="utf-8")
        shutil.copyfile(EXAMPLES / "fixed.csv", project / "fixed.csv")
        shutil.copyfile(HERE / "check_import.gd", project / "check_import.gd")
        for args in (["--import"], ["--script", "res://check_import.gd"]):
            result = subprocess.run([engine, "--headless", "--path", str(project), *args],
                                    cwd=project, env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertIn(b"PASS: imported translations", result.stdout, (result.stdout, result.stderr))


if __name__ == "__main__":
    unittest.main()
