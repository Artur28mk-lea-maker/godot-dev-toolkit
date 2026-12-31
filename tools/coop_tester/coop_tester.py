#!/usr/bin/env python3
"""Run a Godot 4 host/client reconnect check on the loopback network."""
from __future__ import annotations

import argparse
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path


DEMO = Path(__file__).resolve().parent / "demo"
PREFIX = "COOP_TEST "
MAX_LINE = 64 * 1024


class HarnessError(Exception):
    """The infrastructure or the adapter did not complete the experiment."""


class Regression(Exception):
    """The experiment ran and an observed state violated the expected result."""


def encode(value):
    # Unlike Python dictionary equality, canonical JSON distinguishes True from 1.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def compare(phase, actor, state, expected):
    if not isinstance(state, dict) or not state:
        raise HarnessError(f"{actor}: snapshot state must be a nonempty JSON object")
    if encode(state) != encode(expected):
        raise Regression(
            f"{phase}/{actor}: state mismatch; expected {encode(expected)}, got {encode(state)}"
        )


def positive_seconds(text):
    value = float(text)
    if not math.isfinite(value) or not 0 < value <= 600:
        raise argparse.ArgumentTypeError("choose more than 0 and at most 600 seconds")
    return value


def ensure_scene(project, scene):
    if not (project / "project.godot").is_file():
        raise HarnessError("--project must contain project.godot")
    if scene is None:
        return None
    if not scene.startswith("res://") or not scene.endswith(".tscn"):
        raise HarnessError("--scene must be a res:// path ending in .tscn")
    path = (project / scene[6:]).resolve()
    if not path.is_relative_to(project) or not path.is_file():
        raise HarnessError("--scene must resolve to an existing file inside --project")
    return scene


class ChildPool:
    """Read stdout asynchronously and own only the direct children we started."""

    def __init__(self, binary, project, scene, settings, tmp, report):
        self.binary, self.project, self.scene = binary, project, scene
        self.settings, self.tmp, self.report = settings, Path(tmp), report
        self.children = {}
        self.readers = []
        self.notes = {}
        self.queue = queue.Queue(maxsize=256)
        self.stop_readers = threading.Event()
        self.pending = []
        self.started = time.monotonic()
        self.deadline = self.started + settings.timeout

    def _publish(self, record):
        while not self.stop_readers.is_set():
            try:
                self.queue.put(record, timeout=0.1)
                return
            except queue.Full:
                pass

    def _pump(self, actor, proc):
        try:
            with proc.stdout as stream:
                for raw in iter(lambda: stream.readline(MAX_LINE + 1), b""):
                    if len(raw) > MAX_LINE:
                        self._publish((actor, {"event": "error", "reason": "line exceeds 64 KiB"}))
                        return
                    line = raw.decode("utf-8", errors="replace").rstrip()
                    if line.startswith(PREFIX):
                        try:
                            event = json.loads(line[len(PREFIX):])
                            if not isinstance(event, dict) or not isinstance(event.get("event"), str):
                                raise ValueError("event is missing its name")
                            encode(event)
                        except (ValueError, TypeError, RecursionError):
                            event = {"event": "error", "reason": "malformed protocol JSON"}
                        self._publish((actor, event))
                    elif line:
                        self.notes[actor].append(line[:300])
                        if line.startswith(("SCRIPT ERROR:", "ERROR:")):
                            self._publish((actor, {"event": "error", "reason": line[:300]}))
        finally:
            self._publish((actor, None))

    def spawn(self, actor, role, player, port=0):
        home = self.tmp / actor
        home.mkdir()
        env = os.environ.copy()
        # Keep Linux & Windows engine logs and user data out of real game profiles.
        # A custom adapter is trusted code, not a sandbox.
        for key in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "APPDATA", "LOCALAPPDATA"):
            env[key] = str(home)
        command = [self.binary, "--headless", "--path", str(self.project),
                   "--log-file", str(home / "engine.log")]
        if self.scene:
            command.append(self.scene)
        command += ["--", f"role={role}", f"player={player}", f"players={self.settings.players}",
                    f"port={port}", "address=127.0.0.1"]
        if self.settings.inject_duplicate:
            command.append("fault=duplicate")
        self.notes[actor] = deque(maxlen=6)
        proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, env=env)
        self.children[actor] = proc
        thread = threading.Thread(target=self._pump, args=(actor, proc), daemon=True)
        self.readers.append(thread)
        thread.start()

    def wait(self, actor, name, **conditions):
        def matches(source, event):
            return (actor == source and event.get("event") == name
                    and all(event.get(k) == v for k, v in conditions.items()))

        for i, (source, found) in enumerate(self.pending):
            if matches(source, found):
                return self.pending.pop(i)[1]
        while True:
            remaining = self.deadline - time.monotonic()
            try:
                source, event = self.queue.get(timeout=max(0, remaining))
            except queue.Empty:
                raise HarnessError(f"timed out waiting for {actor}/{name} {conditions}") from None
            if event is None:
                code = self.children[source].wait(timeout=2)
                if source == "p1-first" and code == 0:
                    continue
                tail = " | ".join(self.notes[source])
                raise HarnessError(f"{source} exited early ({code})" + (": " + tail if tail else ""))
            if event["event"] == "error":
                raise HarnessError(f"{source}: {event.get('reason', 'unspecified adapter error')}")
            self.report["events"].append({"actor": source, "data": event})
            if len(self.report["events"]) > 128:
                raise HarnessError("adapter exceeded the 128-event scenario limit")
            if matches(source, event):
                return event
            self.pending.append((source, event))
            if remaining <= 0:
                raise HarnessError(f"timed out waiting for {actor}/{name} {conditions}")

    def join_retired(self):
        proc = self.children["p1-first"]
        remaining = self.deadline - time.monotonic()
        try:
            code = proc.wait(timeout=max(remaining, 0))
        except subprocess.TimeoutExpired:
            raise HarnessError("p1-first emitted retired but did not exit") from None
        if code != 0:
            raise HarnessError(f"p1-first did not exit cleanly ({code})")

    def close(self):
        self.stop_readers.set()
        for proc in self.children.values():
            if proc.poll() is None:
                try:
                    proc.terminate()
                except ProcessLookupError:
                    pass
        stop = time.monotonic() + 2
        for proc in self.children.values():
            try:
                proc.wait(timeout=max(0, stop - time.monotonic()))
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        for thread in self.readers:
            thread.join(timeout=1)


def run(pool, players, expected):
    names = [f"p{i}" for i in range(1, players)]
    pool.spawn("host", "host", "host")
    port = pool.wait("host", "ready").get("port")
    if type(port) is not int or not 0 < port <= 65535:
        raise HarnessError("host did not publish a valid loopback port")
    first = ["p1-first", *names[1:]]
    for actor, name in zip(first, names):
        pool.spawn(actor, "client", name, port)
    for name in names:
        pool.wait("host", "joined", player=name)
    baseline = pool.wait("host", "snapshot", phase="initial").get("state")
    compare("initial", "host", baseline, expected if expected is not None else baseline)
    for actor in first:
        state = pool.wait(actor, "snapshot", phase="initial").get("state")
        compare("initial", actor, state, baseline)
    departed = pool.wait("host", "departed", player="p1")
    pool.wait("p1-first", "retired", player="p1")
    pool.join_retired()
    # A genuinely new OS process uses the same stable player identity.
    pool.spawn("p1-return", "client", "p1", port)
    joined = pool.wait("host", "joined", player="p1")
    pool.report["reconnect"] = {"player": "p1", "old_peer": departed.get("peer"),
                               "new_peer": joined.get("peer")}
    for actor in ["host", "p1-return", *names[1:]]:
        state = pool.wait(actor, "snapshot", phase="reconnected").get("state")
        compare("reconnected", actor, state, baseline)
    pool.wait("host", "complete")
    for actor in ["host", "p1-return", *names[1:]]:
        if pool.children[actor].poll() is not None:
            raise HarnessError(f"{actor} was not alive at completion")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", default=os.environ.get("GODOT"), help="Godot 4 executable or GODOT env")
    ap.add_argument("--players", type=int, choices=(2, 3, 4), default=2,
                    help="total seats INCLUDING the host (default: 2)")
    ap.add_argument("--project", type=Path, default=DEMO, help="trusted local project with an adapter")
    ap.add_argument("--scene", help="optional res://path/to/harness.tscn inside --project")
    ap.add_argument("--expect", type=Path, help="JSON file containing the expected initial state")
    ap.add_argument("--timeout", type=positive_seconds, default=25.0, help="scenario seconds (default: 25)")
    ap.add_argument("--report", type=Path, help="write a JSON report to a NEW file; '-' prints JSON")
    ap.add_argument("--inject-duplicate", action="store_true", help="demo-only negative control; expect exit 1")
    args = ap.parse_args(argv)
    report = {"schema": 1, "scenario": "reconnect_state", "players": args.players, "events": []}
    started = time.monotonic()
    code = 2
    try:
        if args.report and str(args.report) != "-" and args.report.exists():
            raise HarnessError("--report will not overwrite an existing file")
        project = args.project.resolve()
        scene = ensure_scene(project, args.scene)
        if args.inject_duplicate and (project != DEMO or scene not in (None, "res://fixture.tscn")):
            raise HarnessError("--inject-duplicate applies only to the bundled demo")
        binary = (shutil.which(args.godot) if args.godot else
                  (shutil.which("godot4") or shutil.which("godot")))
        if not binary:
            raise HarnessError("Godot 4 executable not found; pass --godot PATH")
        probe = subprocess.run([binary, "--version"], capture_output=True, timeout=5, check=False)
        version = probe.stdout.decode("utf-8", errors="replace").strip()
        if probe.returncode or not re.fullmatch(r"4\.[^\r\n]+", version):
            raise HarnessError("requires a Godot 4 executable")
        report["godot"] = version
        expected = None
        if args.expect:
            expected = json.loads(args.expect.read_text(encoding="utf-8"))
            if not isinstance(expected, dict) or not expected:
                raise HarnessError("--expect must contain a nonempty JSON object")
            encode(expected)
        elif project == DEMO and scene in (None, "res://fixture.tscn"):
            expected = {k: 1 for k in ["host", *(f"p{i}" for i in range(1, args.players))]}
        with tempfile.TemporaryDirectory(prefix="godot-coop-") as tmp:
            pool = ChildPool(binary, project, scene, args, tmp, report)
            try:
                run(pool, args.players, expected)
            finally:
                pool.close()
        code, detail = 0, "replicas agree; p1 rejoined without changing retained state"
    except Regression as exc:
        code, detail = 1, str(exc)
    except (HarnessError, OSError, ValueError, subprocess.SubprocessError, RecursionError) as exc:
        code, detail = 2, str(exc)
    except KeyboardInterrupt:
        code, detail = 130, "interrupted"
    report.update(status={0: "PASS", 1: "FAIL", 2: "ERROR", 130: "INTERRUPTED"}[code],
                  detail=detail, duration_seconds=round(time.monotonic() - started, 3))
    json_stdout = str(args.report) == "-"
    print(f"{report['status']} [{args.players} players] {detail}", file=sys.stderr if json_stdout else sys.stdout)
    if args.report:
        try:
            if json_stdout:
                print(json.dumps(report, indent=2, ensure_ascii=False))
            else:
                with args.report.open("x", encoding="utf-8") as stream:
                    json.dump(report, stream, indent=2, ensure_ascii=False)
                    stream.write("\n")
        except OSError as exc:
            print(f"ERROR writing report: {exc}", file=sys.stderr)
            return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
