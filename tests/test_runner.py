"""Runner logic and process lifecycle checks. No Godot installation required."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "tools/coop_tester/coop_tester.py"
spec = importlib.util.spec_from_file_location("coop_tester", ENTRY)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def invoke(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = runner.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_nested_key_order_does_not_change_state(self):
        runner.compare("initial", "p1", {"x": {"b": 3, "a": 1}}, {"x": {"a": 1, "b": 3}})

    def test_booleans_and_numbers_differ(self):
        with self.assertRaises(runner.Regression):
            runner.compare("reconnected", "p1", {"item": True}, {"item": 1})

    def test_nested_mismatch_reports_one_escaped_pointer(self):
        old = {"a~/": [{"item": None}], "unrelated": "do not print"}
        new = {"a~/": [{}], "unrelated": "do not print"}
        with self.assertRaises(runner.Regression) as caught:
            runner.compare("initial", "p1", new, old)
        self.assertEqual(str(caught.exception),
                         'initial/p1: state mismatch at "/a~0~1/0/item" expected null, got <missing>')
        self.assertEqual(runner.first_difference([0], [0, 1]), ("/1", runner.MISSING, 1))
        self.assertEqual(runner.first_difference({"a": True}, {"a": 1})[0], "/a")

    def test_port_bounds(self):
        self.assertEqual(runner.port_number("65535"), 65535)
        for value in ("0", "1023", "65536"):
            with self.assertRaises(runner.argparse.ArgumentTypeError):
                runner.port_number(value)

    def test_empty_state_never_passes(self):
        for state in (None, [], {}):
            with self.subTest(state=state), self.assertRaises(runner.HarnessError):
                runner.compare("initial", "p1", state, state)

    def test_scene_must_stay_in_project(self):
        with self.assertRaises(runner.HarnessError):
            runner.ensure_scene(runner.DEMO, "res://../not-fixture.tscn")
        self.assertEqual(runner.ensure_scene(runner.DEMO, "res://fixture.tscn"), "res://fixture.tscn")

    def test_missing_binary_is_error_not_regression(self):
        code, out, _ = self.invoke(["--godot", "no-such-godot-dev-toolkit-fixture", "--report", "-"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["status"], "ERROR")
        self.assertIn("not found", json.loads(out)["detail"])

    def test_never_overwrites_user_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text("keep this")
            code, _, _ = self.invoke(["--report", str(path)])
            self.assertEqual(code, 2)
            self.assertEqual(path.read_text(), "keep this")

    def test_report_file_of_setup_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            code, _, _ = self.invoke(["--project", tmp, "--report", str(path)])
            self.assertEqual(code, 2)
            self.assertIn("project.godot", json.loads(path.read_text())["detail"])

    @unittest.skipIf(os.name == "nt", "POSIX-only child process liveness probe")
    def test_timeout_reaps_its_own_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stand in"
            pidfile = Path(tmp) / "pid"
            path.write_text(
                f"#!{sys.executable}\nimport os, sys, time\nfrom pathlib import Path\n"
                "if '--version' in sys.argv:\n print('4.0.fixture')\nelse:\n"
                f" Path({str(pidfile)!r}).write_text(str(os.getpid()))\n time.sleep(5)\n"
            )
            path.chmod(0o700)
            code, out, _ = self.invoke(["--godot", str(path), "--timeout", "0.6", "--report", "-"])
            self.assertEqual(code, 2)
            self.assertIn("timed out", json.loads(out)["detail"])
            pid = int(pidfile.read_text())
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)


if __name__ == "__main__":
    unittest.main()
