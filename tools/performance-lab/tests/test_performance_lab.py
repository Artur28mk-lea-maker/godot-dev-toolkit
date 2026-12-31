"""Exercise the CLI with synthetic reports and an optional live Godot scene."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "performance_lab.py"
GODOT = shutil.which("godot4") or shutil.which("godot")


class TestPerformanceLab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, str(CLI), *args], cwd=self.work,
                              capture_output=True, text=True, timeout=75)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        self.assertNotIn("Traceback", proc.stderr)
        return proc

    def report(self, name, tail=100):
        data = {"schema": 1, "settings": {"fixture": "sample", "warmup": 10, "samples": 20,
                                         "repeats": 2, "fixed_fps": 60},
                "environment": {"engine": "4.8", "os": "test", "arch": "test", "display": "headless"},
                "injected_delay_ms": 0, "runs_us": [[100] * 20, [100] * 17 + [tail] * 3],
                "summary": {"sample_count": 40, "median_us": 100, "p95_us": tail}}
        (self.work / name).write_text(json.dumps(data), encoding="utf-8")
        return data

    def test_stable_threshold_boundary_and_tail_only_failure(self):
        self.report("a")
        self.report("b", 120)
        self.assertIn("PASS", self.cli("compare", "a", "a", "--threshold", "0").stdout)
        self.assertIn("PASS", self.cli("compare", "a", "b", "--threshold", "20").stdout)
        self.report("b", 121)
        result = self.cli("compare", "a", "b", code=1)
        self.assertIn("median_us: 100 -> 100", result.stdout)
        self.assertIn("p95_us: 100 -> 121", result.stdout)
        self.assertIn("FAIL", result.stdout)

    def test_changed_environment_or_settings_blocks_verdict(self):
        self.report("a")
        for section, field, value in (("environment", "engine", "4.7"),
                                      ("environment", "arch", "other"),
                                      ("settings", "warmup", 20)):
            with self.subTest(field=field):
                data = self.report("b")
                data[section][field] = value
                (self.work / "b").write_text(json.dumps(data), encoding="utf-8")
                result = self.cli("compare", "a", "b", code=2)
                self.assertIn("WARNING", result.stderr)
                self.assertIn(field, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_reject_invalid_frames_forged_summary_and_bad_inputs(self):
        data = self.report("a")
        path = self.work / "b"
        for value in (0, -1, True, 1.25, None):
            with self.subTest(value=value):
                data["runs_us"][0][0] = value
                path.write_text(json.dumps(data), encoding="utf-8")
                self.cli("compare", "a", "b", code=2)
        data = self.report("b")
        data["summary"]["median_us"] = 1
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("summary", self.cli("compare", "a", "b", code=2).stderr)
        for blob in (b"{", b"[]", b'{"schema":1,"schema":1}', b" " * (256 * 1024 + 1)):
            path.write_bytes(blob)
            self.cli("compare", "a", "b", code=2)
        self.cli("compare", "a", "a", "--threshold", "nan", code=2)
        self.cli("run", "--repeats", "1", "--output", "out", code=2)

    def test_run_preserves_existing_output_and_missing_engine_creates_nothing(self):
        original = self.work / "original"
        original.write_text("keep", encoding="utf-8")
        self.cli("run", "--output", "original", "--godot", "missing-engine", code=2)
        self.assertEqual(original.read_text(encoding="utf-8"), "keep")
        self.cli("run", "--output", "absent", "--godot", "missing-engine", code=2)
        self.assertFalse((self.work / "absent").exists())

    @unittest.skipUnless(GODOT, "Godot unavailable, offline report tests still run")
    def test_live_repeats_and_negative_control(self):
        version = subprocess.run([GODOT, "--version"], capture_output=True, timeout=10)
        if not version.stdout.strip().startswith(b"4."):
            self.skipTest("requires Godot 4")
        for name, injection in (("base", []), ("slow", ["--inject-delay"])):
            self.cli("run", "--output", name, "--repeats", "2", *injection)
            report = json.loads((self.work / name).read_text(encoding="utf-8"))
            self.assertEqual(report["environment"]["display"], "headless")
            self.assertTrue(report["environment"]["engine"].startswith("4."))
            self.assertEqual(report["settings"]["warmup"], 30)
            self.assertEqual([len(run) for run in report["runs_us"]], [120, 120])
            self.assertEqual(report["summary"]["sample_count"], 240)
            self.assertEqual(report["injected_delay_ms"], 5 if injection else 0)
        self.cli("compare", "base", "base", "--threshold", "0")
        self.cli("compare", "base", "slow", "--threshold", "20", code=1)


if __name__ == "__main__":
    unittest.main()
