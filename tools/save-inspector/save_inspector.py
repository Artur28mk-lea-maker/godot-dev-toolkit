#!/usr/bin/env python3
"""Read-only structural diagnostics for a single UTF-8 JSON save per file."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

MAX_BYTES = 1024 * 1024
MAX_DEPTH = 48
MAX_NODES = 20000
MAX_POINTER = 1024
MAX_ROWS = 500


class BadSave(ValueError):
    """A safe diagnostic with no copied input values."""


class Number(str):
    """Keep a numeric lexeme without allocating an enormous integer/float."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BadSave("duplicate object key")
        result[key] = value
    return result


def reject_constant(_):
    raise BadSave("NaN and Infinity are not valid JSON")


def check_shape_budget(source):
    """Budget nested containers before handing the input to a recursive decoder."""
    depth = commas = containers = 0
    quoted = escaped = False
    for c in source:
        if quoted:
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c in "[{":
            depth += 1
            containers += 1
            if depth > MAX_DEPTH:
                raise BadSave(f"nesting exceeds {MAX_DEPTH} containers")
            if containers > MAX_NODES:
                raise BadSave(f"more than {MAX_NODES} nodes")
        elif c in "]}":
            depth = max(0, depth - 1)
        elif c == ",":
            commas += 1
            if commas >= MAX_NODES:
                raise BadSave(f"more than {MAX_NODES} nodes")


def read_json(file):
    try:
        # Reject pipes/devices before reading. On POSIX, a path replaced with a
        # FIFO between stat and open must not hang this read-only diagnostics tool.
        if not stat.S_ISREG(file.stat().st_mode):
            raise BadSave("expected a regular file")
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(file, flags), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise BadSave("expected a regular file")
            if info.st_size > MAX_BYTES:
                raise BadSave(f"file exceeds {MAX_BYTES} bytes")
            data = stream.read(MAX_BYTES + 1)
    except FileNotFoundError:
        raise BadSave("file not found") from None
    except PermissionError:
        raise BadSave("permission denied") from None
    except OSError:
        raise BadSave("cannot open or read file") from None
    if len(data) > MAX_BYTES:
        raise BadSave(f"file exceeds {MAX_BYTES} bytes")
    try:
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BadSave("invalid UTF-8; binary saves are not supported") from None
    check_shape_budget(source)
    try:
        return json.loads(source, object_pairs_hook=unique_object, parse_int=Number,
                          parse_float=Number, parse_constant=reject_constant)
    except json.JSONDecodeError as exc:
        raise BadSave(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from None


def valid_unicode(s):
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        raise BadSave("unpaired Unicode surrogate in a string or key") from None


def field_path(parent, key):
    valid_unicode(key)
    result = parent + "/" + key.replace("~", "~0").replace("/", "~1")
    if len(result) > MAX_POINTER:
        raise BadSave(f"field path exceeds {MAX_POINTER} characters")
    return result


def index(root):
    types = {}

    def visit(path, value):
        if len(types) >= MAX_NODES:
            raise BadSave(f"more than {MAX_NODES} nodes")
        kind = {dict: "object", list: "array", str: "string", Number: "number",
                bool: "boolean", type(None): "null"}[type(value)]
        types[path] = kind
        if kind == "object":
            for key, child in value.items():
                visit(field_path(path, key), child)
        elif kind == "array":
            for i, child in enumerate(value):
                visit(field_path(path, str(i)), child)
        elif kind == "string":
            valid_unicode(value)
    visit("", root)
    return types


def version(root, key):
    if not isinstance(root, dict) or key not in root:
        return {"present": False}
    value = root[key]
    if isinstance(value, Number) and value.isascii() and value.isdigit() and len(value) <= 18:
        return {"present": True, "value": int(value)}
    if type(value) is str and len(value) <= 64:
        return {"present": True, "value": value}
    raise BadSave("requested version must be a short string (<=64 characters) "
                  "or non-negative integer (<=18 digits)")


def sample(file, key, label):
    try:
        root = read_json(file)
        paths = index(root)
        return paths, version(root, key) if key is not None else None
    except BadSave as exc:
        raise BadSave(f"{label}: {exc}") from None


def gather(args):
    if args.mode == "inspect":
        paths, ver = sample(args.file, args.version_key, "input")
        rows = [{"path": p, "type": paths[p]} for p in sorted(paths)[:args.limit]]
        result = {"mode": "inspect", "nodes": len(paths), "rows": rows,
                  "omitted": len(paths) - len(rows)}
        if ver is not None:
            result["schema_version"] = ver
        return result, 0

    before, old_version = sample(args.before, args.version_key, "before")
    after, new_version = sample(args.after, args.version_key, "after")
    changes, total = [], 0
    for p in sorted(before.keys() | after.keys()):
        old, new = before.get(p), after.get(p)
        if old == new:
            continue
        total += 1
        if len(changes) < args.limit:
            kind = "added" if old is None else "removed" if new is None else "type_changed"
            changes.append({"change": kind, "path": p, "before": old, "after": new})
    result = {"mode": "diff", "structural_changes": total, "changes": changes,
              "omitted": total - len(changes)}
    if old_version is not None:
        result["schema_version"] = {"before": old_version, "after": new_version,
                                    "changed": old_version != new_version}
    return result, int(total > 0 or old_version != new_version)


def quoted(value):
    # Quoting field names and values prevents control characters changing log lines.
    return json.dumps(value, ensure_ascii=True)


def format_version(ver):
    return quoted(ver["value"]) if ver["present"] else "(not present)"


def lines(result):
    if result["mode"] == "inspect":
        yield f"JSON structure: {result['nodes']} nodes"
        if "schema_version" in result:
            yield "Schema version: " + format_version(result["schema_version"])
        for row in result["rows"]:
            yield f"{quoted(row['path'])}: {row['type']}"
    else:
        yield f"Structural changes: {result['structural_changes']}"
        if "schema_version" in result:
            ver = result["schema_version"]
            yield "Schema version: " + format_version(ver["before"]) + " -> " + format_version(ver["after"])
        for row in result["changes"]:
            old, new = row["before"] or "-", row["after"] or "-"
            yield f"{row['change']} {quoted(row['path'])}: {old} -> {new}"
    if result["omitted"]:
        yield f"... {result['omitted']} rows omitted; adjust --limit (maximum {MAX_ROWS})"


def row_limit(text):
    try:
        n = int(text)
    except ValueError:
        n = -1
    if not 0 <= n <= MAX_ROWS:
        raise argparse.ArgumentTypeError(f"expected an integer from 0 to {MAX_ROWS}")
    return n


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    show = modes.add_parser("inspect", help="list paths and JSON types without values")
    show.add_argument("file", type=Path)
    diff = modes.add_parser("diff", help="compare concrete paths and JSON types")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    for mode in (show, diff):
        mode.add_argument("--version-key", metavar="KEY",
                          help="explicitly display and compare this top-level version field")
        mode.add_argument("--limit", type=row_limit, default=60, metavar="N",
                          help=f"maximum output rows (default 60; 0 through {MAX_ROWS})")
        mode.add_argument("--json", action="store_true", help="emit a structured JSON report")
    args = parser.parse_args(argv)
    try:
        result, code = gather(args)
    except BadSave as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    else:
        for line in lines(result):
            print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
