"""End-to-end checks through the public CLI with real Godot 4 processes."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "tools/coop_tester/coop_tester.py"
DEMO = ENTRY.parent / "demo"
GODOT = shutil.which(os.environ.get("GODOT") or "godot4") or shutil.which("godot")


@unittest.skipUnless(GODOT, "Godot 4 not installed: live integration tests skipped")
class LiveGodotTests(unittest.TestCase):
    def cli(self, *args):
        result = subprocess.run([sys.executable, str(ENTRY), "--godot", GODOT, "--report", "-", *args],
                                cwd=ROOT, capture_output=True, text=True, timeout=40)
        return result.returncode, json.loads(result.stdout)

    def test_all_seat_counts(self):
        for n in (2, 3, 4):
            with self.subTest(players=n):
                code, report = self.cli("--players", str(n))
                self.assertEqual((code, report["status"]), (0, "PASS"), report["detail"])
                actors = {e["actor"] for e in report["events"]
                          if e["data"].get("phase") == "reconnected"}
                self.assertEqual(actors, {"host", "p1-return", *(f"p{i}" for i in range(2, n))})
                self.assertIsInstance(report["reconnect"]["old_peer"], int)
                self.assertIsInstance(report["reconnect"]["new_peer"], int)

    def test_duplicate_negative_control(self):
        code, report = self.cli("--players", "4", "--inject-duplicate")
        self.assertEqual((code, report["status"]), (1, "FAIL"), report["detail"])
        self.assertIn("reconnected/host", report["detail"])
        self.assertIn('at "/p1" expected 1, got 2', report["detail"])
        self.assertNotIn('"host":', report["detail"])

    def test_fixed_port_and_separate_startup(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind(("127.0.0.1", 0))
            port = udp.getsockname()[1]
        code, report = self.cli("--port", str(port), "--startup-timeout", "15")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["events"][0]["data"]["port"], port)

    def test_redacted_failure(self):
        code, report = self.cli("--redact", "--inject-duplicate")
        self.assertEqual(code, 1, report)
        self.assertEqual(report["detail"], 'reconnected/host: state mismatch at "/p1"')
        self.assertNotIn("reconnect", report)
        self.assertTrue(report["redacted"])
        for row in report["events"]:
            self.assertLessEqual(row["data"].keys(), {"event", "phase"})

    def test_redacted_invalid_expect_is_harness_error_not_game_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, content, error in (
                ("malformed", b'{"private-value":', "JSONDecodeError"),
                ("encoding", b"\xff", "UnicodeDecodeError"),
                ("missing", None, "FileNotFoundError"),
            ):
                with self.subTest(case=name):
                    path = Path(tmp) / ("private-filename-" + name + ".json")
                    if content is not None:
                        path.write_bytes(content)
                    result = subprocess.run(
                        [sys.executable, str(ENTRY), "--godot", GODOT, "--redact",
                         "--expect", str(path), "--report", "-"],
                        cwd=ROOT, capture_output=True, text=True, timeout=15)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual((report["status"], report["detail"]), ("ERROR", error))
                    self.assertTrue(report["redacted"])
                    self.assertEqual(report["events"], [])
                    for token in (tmp, "private-filename", "private-value", "Traceback"):
                        self.assertNotIn(token, result.stderr + result.stdout)

    def test_redacted_report_write_error_omits_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Early validation fails without starting Godot, then reporting also fails.
            target = Path(tmp) / "private-dir" / "report.json"
            result = subprocess.run(
                [sys.executable, str(ENTRY), "--godot", "nonexistent-godot-for-this-test",
                 "--redact", "--report", str(target)], cwd=ROOT,
                capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertIn("ERROR writing report", result.stderr)
            for token in (tmp, "private-dir", "Traceback"):
                self.assertNotIn(token, result.stdout + result.stderr)

    def test_startup_timeout_is_an_error(self):
        code, report = self.cli("--startup-timeout", "0.000001")
        self.assertEqual(code, 2)
        self.assertIn("timed out", report["detail"])

    def test_project_and_scene_with_expected_state(self):
        # Exercise the adapter entry point with a fresh standalone project path.
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "sample with spaces"
            project.mkdir()
            for file in ("project.godot", "fixture.tscn", "fixture.gd"):
                shutil.copyfile(DEMO / file, project / file)
            expected = Path(tmp) / "golden.json"
            expected.write_text('{"p1": 1, "host": 1}')
            args = ("--project", str(project), "--scene", "res://fixture.tscn", "--expect", str(expected))
            code, report = self.cli(*args)
            self.assertEqual((code, report["status"]), (0, "PASS"), report["detail"])
            expected.write_text('{"p1": 99, "host": 1}')
            code, report = self.cli(*args)
            self.assertEqual((code, report["status"]), (1, "FAIL"), report["detail"])
            self.assertIn("initial/host", report["detail"])


if __name__ == "__main__":
    unittest.main()
