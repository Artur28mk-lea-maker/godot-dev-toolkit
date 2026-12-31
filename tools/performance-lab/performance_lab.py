#!/usr/bin/env python3
"""Repeat a synthetic headless Godot scene or compare two local JSON reports."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile


DEMO = Path(__file__).resolve().parent / "demo"
PREFIX = "PERF_LAB "
SETTINGS = {"fixture": "positions-v1", "fixed_fps": 60, "warmup": 30, "samples": 120}
ENVIRONMENT = ("engine", "os", "arch", "display")
DELAY_MS = 5


def distribution(frames):
    ordered = sorted(frames)
    return {"sample_count": len(ordered), "median_us": statistics.median(ordered),
            "p95_us": ordered[math.ceil(len(ordered) * 0.95) - 1]}


def summarize(runs):
    return distribution(frame for run in runs for frame in run)


def check_frames(frames, size):
    if (not isinstance(frames, list) or len(frames) != size
            or any(type(x) is not int or not 0 < x <= 30_000_000 for x in frames)):
        raise ValueError("invalid frame times or sample count")


def check_environment(environment):
    if (not isinstance(environment, dict) or set(environment) != set(ENVIRONMENT)
            or not all(isinstance(v, str) and v for v in environment.values())):
        raise ValueError("invalid environment metadata")


def measure(binary, delay_ms):
    with tempfile.TemporaryDirectory() as home:
        env = os.environ.copy()
        for key in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "APPDATA", "LOCALAPPDATA"):
            env[key] = home
        cmd = [binary, "--headless", "--fixed-fps", str(SETTINGS["fixed_fps"]),
               "--path", str(DEMO), "--log-file", str(Path(home) / "engine.log"),
               "--", str(SETTINGS["warmup"]), str(SETTINGS["samples"]), str(delay_ms)]
        result = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=30)
    lines = result.stdout.decode("utf-8", errors="replace").splitlines()
    payloads = [line[len(PREFIX):] for line in lines if line.startswith(PREFIX)]
    if (result.returncode or len(payloads) != 1
            or any(line.startswith(("SCRIPT ERROR:", "ERROR:")) for line in lines)):
        raise ValueError("Godot failed to complete the fixture. Check the Godot 4 executable.")
    record = json.loads(payloads[0])
    if not isinstance(record, dict):
        raise ValueError("invalid Godot result")
    frames = record.pop("frames_us", None)
    check_frames(frames, SETTINGS["samples"])
    check_environment(record)
    if not record["engine"].startswith("4.") or record["display"] != "headless":
        raise ValueError("expected Godot 4 in headless mode")
    return record, frames


def run(args):
    binary = args.godot or shutil.which("godot4") or shutil.which("godot")
    if not binary:
        raise ValueError("Godot 4 required on PATH or via --godot")
    if args.output.exists():
        raise ValueError("output already exists. Choose a new filename.")
    delay_ms = DELAY_MS if args.inject_delay else 0
    runs = []
    environment = None
    for i in range(args.repeats):
        current, frames = measure(binary, delay_ms)
        if environment and environment != current:
            raise ValueError("engine environment changed between runs")
        environment = current
        runs.append(frames)
        stats = distribution(frames)
        print(f"Run {i + 1}: median {stats['median_us']} us, p95 {stats['p95_us']} us")
    report = {"schema": 1, "environment": environment, "settings": dict(SETTINGS, repeats=args.repeats),
              "injected_delay_ms": delay_ms, "runs_us": runs, "summary": summarize(runs)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out)
        out.write("\n")
    stats = report["summary"]
    print(f"Headless, {stats['sample_count']} samples, injected delay {delay_ms} ms: "
          f"median {stats['median_us']} us, p95 {stats['p95_us']} us")
    return 0


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate report key")
    return obj


def load_report(path):
    if not path.is_file():
        raise ValueError("expected a regular report file")
    with path.open("rb") as source:
        data = source.read(256 * 1024 + 1)
    if len(data) > 256 * 1024:
        raise ValueError("report exceeds 256 KiB")
    report = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        raise ValueError("expected a Performance Lab schema 1 report")
    check_environment(report.get("environment"))
    settings = report.get("settings")
    if (not isinstance(settings, dict) or set(settings) != set(SETTINGS) | {"repeats"}
            or not isinstance(settings["fixture"], str) or not settings["fixture"]
            or any(type(settings[k]) is not int or settings[k] <= 0
                   for k in ("fixed_fps", "warmup", "samples", "repeats"))
            or not 2 <= settings["repeats"] <= 10):
        raise ValueError("invalid benchmark settings")
    delay = report.get("injected_delay_ms")
    runs = report.get("runs_us")
    if (type(delay) is not int or delay not in (0, DELAY_MS)
            or not isinstance(runs, list) or len(runs) != settings["repeats"]):
        raise ValueError("invalid delay or repeat count")
    for frames in runs:
        check_frames(frames, settings["samples"])
    summary = report.get("summary")
    if summary != summarize(runs) or any(type(x) not in (int, float) for x in summary.values()):
        raise ValueError("summary does not match frame times")
    return report


def compare(args):
    if not math.isfinite(args.threshold) or args.threshold < 0:
        raise ValueError("threshold must be a finite nonnegative percentage")
    before, after = load_report(args.baseline), load_report(args.candidate)
    changed = [key for section in ("environment", "settings") for key in before[section]
               if before[section][key] != after[section][key]]
    if changed:
        print("WARNING: incompatible reports. Changed: " + ", ".join(changed), file=sys.stderr)
        return 2
    print(f"Injected delay: {before['injected_delay_ms']} -> {after['injected_delay_ms']} ms")
    failed = False
    for metric in ("median_us", "p95_us"):
        a, b = before["summary"][metric], after["summary"][metric]
        change = 100 * (b - a) / a
        print(f"{metric}: {a} -> {b} ({change:+.2f}%)")
        failed |= change > args.threshold
    print(f"{'FAIL' if failed else 'PASS'} (allowed increase {args.threshold:g}%)")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("run", help="run the bundled fixture and save a new JSON report")
    runner.add_argument("--output", required=True, type=Path, help="new file, never overwritten")
    runner.add_argument("--godot", help="Godot 4 executable, defaults to godot4 or godot on PATH")
    runner.add_argument("--repeats", type=int, choices=range(2, 11), default=3,
                        help="fresh processes (default 3)")
    runner.add_argument("--inject-delay", action="store_true",
                        help=f"negative control: add {DELAY_MS} ms per frame")
    diff = commands.add_parser("compare", help="compare pooled frame times on the same machine")
    diff.add_argument("baseline", type=Path)
    diff.add_argument("candidate", type=Path)
    diff.add_argument("--threshold", type=float, default=20,
                      help="maximum allowed increase in median or p95, in percent (default 20)")
    args = parser.parse_args()
    try:
        return run(args) if args.command == "run" else compare(args)
    except subprocess.TimeoutExpired:
        parser.exit(2, "ERROR: Godot did not complete a run in 30 seconds.\n")
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
