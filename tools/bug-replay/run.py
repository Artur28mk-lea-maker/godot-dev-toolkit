#!/usr/bin/env python3
"""Local launcher for the synthetic Godot Bug Replay fixture. Python >= 3.10."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "fixture"
PREFIX = "BUG_REPLAY_RESULT "
LIMIT = 512 * 1024


def launch(engine: str, mode: str, directory: Path, source: Path | None = None,
           enabled: bool = True) -> tuple[int, dict, str]:
    cmd = [engine, "--headless", "--path", str(FIXTURE), "--",
           "--mode=" + mode, "--dir=" + str(directory.resolve())]
    if enabled:
        cmd.append("--enable-bug-replay")
    if source is not None:
        cmd.append("--source=" + str(source.resolve()))
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         encoding="utf-8", errors="replace", timeout=20, check=False)
    rows = [line[len(PREFIX):] for line in run.stdout.splitlines() if line.startswith(PREFIX)]
    if len(rows) != 1:
        raise ValueError("Fixture did not finish. Check your Godot version.\n" + run.stdout[-1200:])
    result = json.loads(rows[0])
    if not isinstance(result, dict) or "status" not in result:
        raise ValueError("Missing fixture result")
    return run.returncode, result, run.stdout


def main(args=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", default=os.environ.get("GODOT_BIN") or shutil.which("godot")
                    or shutil.which("godot4") or "godot", help="Path to Godot 4 with the Logger API")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("capture", help="Record the synthetic fixture; never overwrites OUT.")
    p.add_argument("out", type=Path)
    p.add_argument("--case", choices=["bug", "clean"], default="bug")
    for verb, desc in (("preview", "Print the entire local report as JSON."),
                       ("replay", "Try replay on the known-start synthetic fixture.")):
        sub.add_parser(verb, help=desc).add_argument("file", type=Path)
    ns = ap.parse_args(args)
    try:
        if ns.cmd == "preview":
            with ns.file.open("rb") as src:
                raw = src.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("Report exceeds 512 KiB")
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict) or data.get("format") != "gdt-bug-replay-1":
                raise ValueError("Not a Bug Replay report")
            print(json.dumps(data, indent=2, ensure_ascii=True))
            return 0
        with tempfile.TemporaryDirectory(prefix="gdt-replay-") as tmp:
            root = Path(tmp)
            if ns.cmd == "capture":
                rc, result, _ = launch(ns.godot, "capture_" + ns.case, root)
                if rc == 0 and result.get("status") == "captured":
                    # Create, do not replace a previous user report.
                    with (root / "bug-replay-latest.json").open("rb") as src, ns.out.open("xb") as out:
                        shutil.copyfileobj(src, out)
                elif rc == 0:
                    raise ValueError("Expected a successful local capture")
            else:
                rc, result, _ = launch(ns.godot, "replay", root, ns.file)
        print(json.dumps(result, sort_keys=True))
        return rc
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired) as exc:
        print("Bug Replay: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
