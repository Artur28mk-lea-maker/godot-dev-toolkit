"""End-to-end recorder and fixture contract tests: no engine mocks or skips."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import importlib.util
spec = importlib.util.spec_from_file_location("gdt_bug_replay_cli", ROOT / "run.py")
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)

ENGINE = os.environ.get("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4") or "godot"


class ReplayTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name)
        self.report = self.base / "bug-replay-latest.json"

    def engine(self, mode, wanted, rc=0, enabled=True):
        got, res, output = br.launch(ENGINE, mode, self.base, self.report, enabled)
        self.assertEqual((got, res["status"]), (rc, wanted), output)
        self.assertNotIn("SCRIPT ERROR", output)
        return output

    def read(self):
        return json.loads(self.report.read_text(encoding="utf-8"))

    def write(self, obj):
        self.report.write_text(json.dumps(obj), encoding="utf-8")

    def buggy(self):
        return self.engine("capture_bug", "captured")

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "run.py"), "--godot", ENGINE, *map(str, args)],
                              capture_output=True, text=True, timeout=30)

    def test_capture_genuine_engine_error_game_action_and_version(self):
        self.assertIn("Locker latch jammed.", self.buggy())
        data = self.read()
        self.assertEqual(data["window_ms"], 60000)
        self.assertEqual(data["build"], "latch-fixture-1")
        self.assertTrue(data["engine"] and data["platform"])
        rows = data["events"]
        self.assertEqual(rows[0]["code"], "fresh_room")
        hits = [i for i, r in enumerate(rows) if (r["kind"], r["code"]) == ("error", "LATCH_JAM")]
        self.assertEqual(len(hits), 1)
        action, error = rows[hits[0]-1:hits[0]+1]
        self.assertEqual((action["kind"], action["code"], action["pressed"]), ("action", "open_latch", True))
        self.assertEqual(error["message"], "Locker latch jammed.")
        self.assertGreater(error["tick"], rows[1]["tick"])
        self.assertEqual(action["tick"], error["tick"])
        self.assertGreaterEqual(error["ms"], action["ms"])
        self.assertEqual(list(range(len(rows))), [r["n"] for r in rows])

    def test_error_reappears_on_fresh_process(self):
        self.buggy()
        self.assertIn("Locker latch jammed.", self.engine("replay", "reproduced"))

    def test_clean_case_and_accepted_stdout(self):
        self.engine("capture_clean", "captured")
        self.assertIn(("log", "LATCH_OPEN"), [(r["kind"], r["code"]) for r in self.read()["events"]])
        self.assertNotIn("Locker latch jammed.", self.engine("replay", "verified_clean"))

    def test_mismatched_observation_fails(self):
        self.buggy()
        d = self.read()
        wrong = next(r for r in d["events"] if r["kind"] == "error")
        wrong.update(code="LATCH_OPEN", message="Locker opened.")
        self.write(d)
        self.engine("replay", "diverged", 4)

    def test_missing_known_start_is_diagnostic_only(self):
        self.buggy()
        d = self.read()
        d["events"] = d["events"][1:]
        self.write(d)
        self.engine("replay", "diagnostic_only", 3)

    def test_build_mismatch(self):
        self.buggy()
        d = self.read()
        d["build"] = "other-build"
        self.write(d)
        self.engine("replay", "diagnostic_only", 3)

    def test_unlisted_action_rejected(self):
        self.buggy()
        d = self.read()
        d["events"][1]["code"] = "unknown_action"
        self.write(d)
        self.engine("replay", "invalid_report", 2)

    def test_rollover_count(self):
        self.engine("rollover_count", "captured")
        d = self.read()
        self.assertTrue(d["truncated"])
        self.assertLessEqual(len(d["events"]), 3)
        self.engine("replay", "diagnostic_only", 3)

    def test_rollover_time(self):
        self.engine("rollover_time", "captured")
        d = self.read()
        self.assertTrue(d["truncated"])
        self.assertNotIn("fresh_room", [r["code"] for r in d["events"]])
        self.engine("replay", "diagnostic_only", 3)

    def test_disabled_does_not_write(self):
        self.engine("disabled", "disabled", enabled=False)
        self.assertFalse(self.report.exists())

    def test_sensitive_messages_and_unlisted_events_excluded(self):
        stdout = self.engine("redact", "captured")
        self.assertIn("SYNTHETIC_SECRET_DO_NOT_CAPTURE", stdout)  # Godot's own output is unchanged
        text = self.report.read_text(encoding="utf-8")
        self.assertNotIn("SYNTHETIC_", text)
        self.assertNotIn("fixture.gd", text)
        self.assertIn(("warning", "REDACTED"), [(r["kind"], r["code"]) for r in self.read()["events"]])
        self.engine("replay", "diagnostic_only", 3)

    def test_explicit_fresh_export_replaces_and_erase_works(self):
        self.engine("replace", "captured")
        self.assertEqual(4, sum(1 for r in self.read()["events"] if r.get("pressed") is True))
        self.assertEqual([self.report], list(self.base.iterdir()))
        self.engine("delete", "deleted")
        self.assertFalse(self.report.exists())

    def test_invalid_and_oversized_input(self):
        for payload in (b"not json", b" " * (br.LIMIT + 1)):
            self.report.write_bytes(payload)
            self.engine("replay", "invalid_report", 2)

    def test_malformed_report_field_types_return_invalid_without_engine_errors(self):
        self.buggy()
        original = self.read()
        for key, value in (("format", []), ("adapter", {}), ("build", []),
                           ("engine", 7), ("truncated", []), ("truncated", None)):
            with self.subTest(key=key, value=value):
                report = copy.deepcopy(original)
                report[key] = value
                self.write(report)
                self.engine("replay", "invalid_report", 2)
        for field, value in (("kind", {}), ("code", []), ("kind", None)):
            with self.subTest(field=field):
                report = copy.deepcopy(original)
                report["events"][0][field] = value
                self.write(report)
                self.engine("replay", "invalid_report", 2)
        report = copy.deepcopy(original)
        error = next(row for row in report["events"] if row["kind"] == "error")
        error["message"] = "Not an approved message."
        self.write(report)
        self.engine("replay", "invalid_report", 2)

    def test_preview_rejects_excessive_json_nesting_without_traceback(self):
        depth = sys.getrecursionlimit() + 200
        self.report.write_text('{"format":"gdt-bug-replay-1","events":' +
                               '[' * depth + '0' + ']' * depth + '}', encoding="utf-8")
        result = self.cli("preview", self.report)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_public_cli_fresh_capture_preview_replay_noclobber(self):
        out = self.base / "play report.json"
        c = self.cli("capture", out)
        self.assertEqual(c.returncode, 0, c.stderr)
        before = out.read_bytes()
        view = self.cli("preview", out)
        self.assertEqual(json.loads(view.stdout)["format"], "gdt-bug-replay-1")
        replay = self.cli("replay", out)
        self.assertEqual((replay.returncode, json.loads(replay.stdout)["status"]), (0, "reproduced"))
        self.assertNotEqual(self.cli("capture", out, "--case", "clean").returncode, 0)
        self.assertEqual(before, out.read_bytes())


if __name__ == "__main__":
    unittest.main()
