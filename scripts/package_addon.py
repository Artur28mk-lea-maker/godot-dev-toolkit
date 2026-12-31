#!/usr/bin/env python3
"""Build a deterministic allowlisted editor ZIP, never including user projects/reports."""
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ADDON = Path("addons/godot_dev_toolkit")
FILES = {
    **{f: ADDON / f for f in ("plugin.cfg", "plugin.gd", "coop_lab.gd", "README.md")},
    "LICENSE": Path("LICENSE"),
    "scene_doctor.py": Path("tools/scene-doctor/scene_doctor.py"),
    "localization_checker.py": Path("tools/localization-checker/localization_checker.py"),
    "runtime/coop_tester.py": Path("tools/coop_tester/coop_tester.py"),
    "runtime/.gdignore": None,  # Hide the standalone fixture from the host editor's importer.
    **{f"runtime/demo/{f}": Path("tools/coop_tester/demo") / f
       for f in ("project.godot", "fixture.gd", "fixture.tscn")},
}


def main():
    if len(sys.argv) != 2 or not sys.argv[1].lower().endswith(".zip"):
        sys.exit("Usage: python3 scripts/package_addon.py toolkit.zip")
    try:
        contents = {name: (ROOT / path).read_bytes() if path is not None else b""
                    for name, path in FILES.items()}
        with zipfile.ZipFile(sys.argv[1], "x") as archive:
            for name, data in sorted(contents.items()):
                archive.writestr(zipfile.ZipInfo((ADDON / name).as_posix()), data, zipfile.ZIP_DEFLATED)
    except OSError as exc:
        sys.exit(f"Cannot create add-on: {exc}")
    print("Created", sys.argv[1])


if __name__ == "__main__":
    main()
