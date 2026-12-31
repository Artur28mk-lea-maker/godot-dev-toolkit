#!/usr/bin/env python3
"""Package only the editor plugin, two read-only checkers and their license."""
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ADDON = Path("addons/godot_dev_toolkit")
FILES = (ADDON / "plugin.cfg", ADDON / "plugin.gd", ADDON / "README.md", Path("LICENSE"),
         Path("tools/scene-doctor/scene_doctor.py"),
         Path("tools/localization-checker/localization_checker.py"))


def main():
    if len(sys.argv) != 2 or not sys.argv[1].lower().endswith(".zip"):
        sys.exit("Usage: python3 scripts/package_addon.py toolkit.zip")
    try:
        contents = {file.name: (ROOT / file).read_bytes() for file in FILES}
        with zipfile.ZipFile(sys.argv[1], "x") as archive:
            for name, data in contents.items():
                archive.writestr(zipfile.ZipInfo((ADDON / name).as_posix()), data, zipfile.ZIP_DEFLATED)
    except OSError as exc:
        sys.exit(f"Cannot create add-on: {exc}")
    print("Created", sys.argv[1])


if __name__ == "__main__":
    main()
