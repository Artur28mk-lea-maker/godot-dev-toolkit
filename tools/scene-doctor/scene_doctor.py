#!/usr/bin/env python3
"""Check external resource paths in Godot .tscn and .tres files without running the project."""
import argparse
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
import unicodedata


SKIP = {".godot", ".git", ".import"}
MAX_ENTRIES = 100_000
MAX_LINE = 16_384
MAX_TOTAL = 64 * 1024 * 1024
ATTRIBUTE = re.compile(r'\s+(\w+)\s*=\s*("[^"\\]*"|\d+)')


def inventory(root):
    if not (root / "project.godot").is_file():
        raise ValueError("choose a directory containing project.godot")
    # Match the exact on-disk spelling even on case-insensitive filesystems.
    files = set()
    pending = [root]
    count = 0
    while pending:
        folder = pending.pop()
        # Match Godot import boundaries; a bundled standalone fixture is not a host resource.
        if folder != root and (folder / ".gdignore").is_file():
            continue
        with os.scandir(folder) as entries:
            for entry in entries:
                count += 1
                if count > MAX_ENTRIES:
                    raise ValueError(f"project exceeds {MAX_ENTRIES} entries")
                if entry.name in SKIP:
                    continue
                info = entry.stat(follow_symlinks=False)
                name = Path(entry.path).relative_to(root).as_posix()
                if stat.S_ISLNK(info.st_mode) or (
                        os.name == "nt" and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT):
                    raise ValueError(f"unsupported link or junction {json.dumps(name)}")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(Path(entry.path))
                elif stat.S_ISREG(info.st_mode):
                    files.add(name)
                else:
                    raise ValueError(f"expected a regular file at {json.dumps(name)}")
    return files


def dependency(source, line):
    if not line.startswith("[ext_resource"):
        raise ValueError("expected an external resource or body section")
    fields = {}
    offset = len("[ext_resource")
    while match := ATTRIBUTE.match(line, offset):
        key, value = match.groups()
        if key in fields:
            raise ValueError("duplicate external resource attribute")
        if key in ("path", "uid") and not value.startswith('"'):
            raise ValueError("expected a quoted resource path or UID")
        fields[key] = value.strip('"')
        offset = match.end()
    if not re.fullmatch(r"\s*\]\s*(?:;.*)?", line[offset:]):
        raise ValueError("unsupported or malformed [ext_resource] declaration")
    path, uid = fields.get("path", ""), fields.get("uid", "")
    if path.startswith("uid://") or (not path and uid.startswith("uid://")):
        return path or uid, "uid_only"
    if not path:
        raise ValueError("missing resource path")
    if path.startswith("res://"):
        path = path[6:]
    else:
        path = posixpath.join(posixpath.dirname(source), path)
    target = posixpath.normpath(path)
    if (target.startswith("/") or target.split("/")[0] in SKIP | {"..", "."}
            or ":" in path or "\\" in path
            or any(not ch.isprintable() and unicodedata.category(ch) != "Zs" for ch in path)):
        raise ValueError("expected a path inside the project")
    return "res://" + target, "uid_fallback_absent" if uid else "missing"


def declarations(root, sources):
    total = 0
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    for source in sources:
        label = json.dumps("res://" + source)
        with os.fdopen(os.open(root / source, flags | getattr(os, "O_NOFOLLOW", 0)), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError(f"{label} is not a regular file")
            header = False
            number = 0
            while raw := stream.readline(MAX_LINE + 1):
                number += 1
                total += len(raw)
                if total > MAX_TOTAL or len(raw) > MAX_LINE:
                    raise ValueError(f"{label}:{number} exceeds header scan limits")
                try:
                    line = raw.decode("utf-8-sig").strip()
                    if not line or line.startswith(";"):
                        continue
                    if not header:
                        if not re.fullmatch(r"\[gd_(?:scene|resource)(?:\s.*)?\]\s*(?:;.*)?", line):
                            raise ValueError("expected a Godot text scene or resource header")
                        header = True
                        continue
                    # External declarations precede the body, which may contain arbitrary strings.
                    if re.match(r"\[(node|sub_resource|resource)(?:\s|\])", line):
                        break
                    target, status = dependency(source, line)
                    yield "res://" + source, number, target, status
                except ValueError as exc:
                    raise ValueError(f"{label}:{number} {exc}") from None
            else:
                raise ValueError(f"{label} has no body section")


def scan(root):
    files = inventory(root)
    sources = sorted(f for f in files if f.lower().endswith((".tscn", ".tres")))
    if not sources:
        raise ValueError("no .tscn or .tres files found")
    findings = {}
    checked = 0
    for source, number, target, status in declarations(root, sources):
        if status != "uid_only":
            checked += 1
            if target.removeprefix("res://") in files:
                continue
        findings.setdefault((source, target, status), {
            "source": source, "line": number, "target": target, "status": status
        })
        if len(findings) > MAX_ENTRIES:
            raise ValueError(f"more than {MAX_ENTRIES} findings")
    return {"files": len(sources), "paths_checked": checked, "findings": list(findings.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="Exit 0: checked paths exist. 1: missing path. 2: incomplete scan or UID review needed.")
    parser.add_argument("project", type=Path, help="directory containing project.godot")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args()
    try:
        report = scan(args.project)
    except (OSError, ValueError) as exc:
        print("error:", exc.strerror if isinstance(exc, OSError) else exc, file=sys.stderr)
        return 2
    rows = report["findings"]
    if args.json:
        print(json.dumps(report))
    else:
        for row in rows:
            print(f'{json.dumps(row["source"])}:{row["line"]} {row["status"]} {json.dumps(row["target"])}')
        print(f'Files: {report["files"]} | Paths checked: {report["paths_checked"]} | Findings: {len(rows)}')
    if any(row["status"] != "missing" for row in rows):
        return 2
    return int(bool(rows))


if __name__ == "__main__":
    sys.exit(main())
