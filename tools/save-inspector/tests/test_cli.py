"""Black-box CLI tests. All data and Godot outputs are synthetic and temporary."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "save_inspector.py"
EXAMPLES = HERE.parent / "examples"
GODOT = shutil.which("godot4") or shutil.which("godot")


class TestSaveInspectorCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def run_cli(self, *args, code):
        result = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                                cwd=self.work, capture_output=True, text=True,
                                encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result

    def put(self, name, data):
        path = self.work / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def report(self, *args, code=0):
        result = self.run_cli(*args, "--json", code=code)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_inspect_relative_file_from_another_working_directory(self):
        self.put("demo.save", '{"crew":[{"present":true}],"fuel":2.5,"name":"Nebula","port":null}')
        r = self.report("inspect", "demo.save")
        self.assertEqual([(row["path"], row["type"]) for row in r["rows"]],
                         [("", "object"), ("/crew", "array"), ("/crew/0", "object"),
                          ("/crew/0/present", "boolean"), ("/fuel", "number"),
                          ("/name", "string"), ("/port", "null")])
        self.assertNotIn("Nebula", str(r))
        self.assertNotIn("schema_version", r)

    def test_documented_demo_and_versions(self):
        before, after = EXAMPLES / "save-v1.json", EXAMPLES / "save-v2.json"
        r = self.report("diff", before, after, "--version-key", "schema_version", code=1)
        self.assertEqual([(c["path"], c["change"], c["before"], c["after"]) for c in r["changes"]],
                         [("/checkpoint", "added", None, "object"),
                          ("/checkpoint/id", "added", None, "string"),
                          ("/ship/shields", "type_changed", "number", "string")])
        self.assertEqual(r["schema_version"], {"before": {"present": True, "value": 1},
                                               "after": {"present": True, "value": 2}, "changed": True})
        self.assertIn("Structural changes: 3", self.run_cli("diff", before, after, code=1).stdout)

    def test_same_shape_arbitrary_numbers_and_reordered_keys(self):
        a = self.put("a", '{"id":1,"v":0,"k":"sample-a"}')
        b = self.put("b", '{"k":"sample-b","v":1e90000,"id":2.5}')
        r = self.report("diff", a, b)
        self.assertEqual((r["structural_changes"], r["omitted"], r["changes"]), (0, 0, []))
        self.assertNotIn("sample-", str(r))

    def test_opt_in_scalar_version_and_presence(self):
        a, b = self.put("a", '{"rev":"v1"}'), self.put("b", '{"rev":"v2"}')
        self.report("diff", a, b)
        r = self.report("diff", a, b, "--version-key", "rev", code=1)
        self.assertEqual(r["structural_changes"], 0)
        self.assertTrue(r["schema_version"]["changed"])
        self.assertEqual(r["schema_version"]["before"]["value"], "v1")
        self.assertEqual(self.report("inspect", a, "--version-key", "missing")["schema_version"],
                         {"present": False})
        wrong = self.put("badversion", '{"rev":{"other":"sensitive"}}')
        result = self.run_cli("inspect", wrong, "--version-key", "rev", code=2)
        self.assertNotIn("sensitive", result.stderr)

    def test_array_paths_added_and_removed(self):
        a = self.put("a", '[{"removed":false}, null]')
        b = self.put("b", '[{}]')
        r = self.report("diff", a, b, code=1)
        self.assertEqual([(c["path"], c["change"]) for c in r["changes"]],
                         [("/0/removed", "removed"), ("/1", "removed")])

    def test_escaping_and_terminal_safety(self):
        key = '\x1b[2J\n/~'
        a = self.put("a", json.dumps({"": {key: None}, "Ключ": "private"}))
        r = self.report("inspect", a)
        self.assertIn("//\x1b[2J\n~1~0", [row["path"] for row in r["rows"]])
        text = self.run_cli("inspect", a, code=0).stdout
        self.assertNotIn("\x1b", text)
        self.assertIn("\\u001b", text)
        self.assertNotIn("private", text)
        self.assertEqual(len(text.splitlines()), 5)

    def test_diagnostics_no_values_or_filename(self):
        for blob, msg in [(b'{"private":"secret",}', "invalid JSON at line 1, column"),
                          (b"\xff", "invalid UTF-8"),
                          (b'{"secret":3,"secret":5}', "duplicate object key"),
                          (b"[NaN]", "not valid JSON"),
                          (b'["\\ud800"]', "unpaired Unicode"),
                          (b'{"\\udfff":null}', "unpaired Unicode"),
                          (b'{}\n{}', "invalid JSON at line 2")]:
            with self.subTest(blob=blob):
                path = self.put("secret-filename.json", blob)
                result = self.run_cli("inspect", path, "--json", code=2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("secret", result.stderr)
                self.assertIn(msg, result.stderr)
        result = self.run_cli("diff", EXAMPLES / "save-v1.json", self.work / "does-not-exist", code=2)
        self.assertIn("after: file not found", result.stderr)
        self.assertNotIn("does-not-exist", result.stderr)

    def test_read_only_success_and_failure(self):
        path = self.put("save", b'\xef\xbb\xbf{"account":"FAKE-PASSWORD","flags":true}')
        snapshot = path.read_bytes(), path.stat().st_mtime_ns
        output = self.run_cli("inspect", path, code=0).stdout
        self.assertNotIn("FAKE-PASSWORD", output)
        self.report("diff", path, path)
        self.run_cli("diff", path, self.work / "absent", code=2)
        self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), snapshot)
        self.assertEqual(sorted(p.name for p in self.work.iterdir()), ["save"])

    def test_size_nesting_node_and_path_budgets(self):
        for data, msg in [(b" " * (1024 * 1024 + 1), "file exceeds"),
                          (b"[" * 49 + b"]" * 49, "nesting exceeds"),
                          (b"[" + b"0," * 20000 + b"0]", "more than 20000"),
                          (b'{"' + b"x" * 1024 + b'":0}', "field path exceeds")]:
            with self.subTest(msg=msg):
                path = self.put("over-limit", data)
                self.assertIn(msg, self.run_cli("inspect", path, code=2).stderr)
        path = self.put("depth-boundary", b"[" * 48 + b"]" * 48)
        self.report("inspect", path)
        data = json.dumps({"tag": ("[\"," * 100) + "]"})
        self.report("inspect", self.put("quoted", data))

    def test_truncation_does_not_change_status(self):
        a, b = self.put("a", '[0,true]'), self.put("b", '[true,false,2]')
        self.assertEqual(self.report("inspect", a, "--limit", "0")["omitted"], 3)
        result = self.report("diff", a, b, "--limit", "0", code=1)
        self.assertEqual((result["omitted"], result["changes"]), (2, []))
        self.assertEqual(self.report("diff", a, a, "--limit", "0")["omitted"], 0)
        self.run_cli("inspect", a, "--limit", "501", code=2)
        self.run_cli("inspect", a, "--limit", "-1", code=2)

    def test_directory_and_help(self):
        self.assertIn("inspect", self.run_cli("--help", code=0).stdout)
        self.assertIn("regular file", self.run_cli("inspect", self.work, code=2).stderr)
        self.run_cli("diff", code=2)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "named pipes are POSIX-only")
    def test_fifo_rejected_without_waiting(self):
        fifo = self.work / "pipe"
        os.mkfifo(fifo)
        self.assertIn("regular file", self.run_cli("inspect", fifo, code=2).stderr)

    @unittest.skipUnless(GODOT, "Godot not installed; synthetic JSON tests still run")
    def test_godot_writes_a_real_synthetic_save(self):
        (self.work / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="Save Inspector Test"\n',
            encoding="utf-8")
        shutil.copyfile(HERE / "make_demo.gd", self.work / "make_demo.gd")
        out = self.work / "roundtrip.save"
        env = os.environ.copy()
        for key in ("XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "APPDATA", "LOCALAPPDATA"):
            env[key] = str(self.work / key)
        version = subprocess.run([GODOT, "--version"], capture_output=True, text=True,
                                 timeout=10, env=env)
        if not version.stdout.strip().startswith("4."):
            self.skipTest("requires Godot 4.x")
        result = subprocess.run([GODOT, "--headless", "--path", str(self.work),
                                 "--script", "res://make_demo.gd", "--", str(out)],
                                capture_output=True, text=True, timeout=30, env=env)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        report = self.report("inspect", out, "--version-key", "schema_version")
        self.assertEqual(report["schema_version"], {"present": True, "value": 7})
        self.assertIn({"path": "/crew/0/ready", "type": "boolean"}, report["rows"])
        self.assertNotIn("Demo-only", str(report))


if __name__ == "__main__":
    unittest.main()
