#!/usr/bin/env python3
"""Run all suites through their real module entry points, without pip."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-engine", action="store_true",
                        help="fail if live checks cannot run with Godot 4 on PATH")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.require_engine:
        godot = shutil.which("godot4") or shutil.which("godot")
        if not godot:
            parser.exit(2, "ERROR: Godot 4 on PATH is required for the complete suite.\n")
        try:
            probe = subprocess.run([godot, "--version"], stdin=subprocess.DEVNULL,
                                   capture_output=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            parser.exit(2, f"ERROR: Cannot check Godot version ({exc}).\n")
        if probe.returncode or not probe.stdout.strip().startswith(b"4."):
            parser.exit(2, "ERROR: A working Godot 4 executable on PATH is required.\n")
    failed = False
    for name, folder in (
        ("Coop Tester + editor add-on", "tests"),
        ("Save Inspector", "tools/save-inspector/tests"),
        ("Localization Checker", "tools/localization-checker/tests"),
        ("Scene Doctor", "tools/scene-doctor/tests"),
        ("Performance Lab", "tools/performance-lab/tests"),
        ("Bug Replay", "tools/bug-replay/tests"),
    ):
        print(f"\n== {name} ==", flush=True)
        result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", folder, "-v"],
                                cwd=root)
        failed = failed or result.returncode != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
