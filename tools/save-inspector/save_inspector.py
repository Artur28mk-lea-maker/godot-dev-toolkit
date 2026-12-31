#!/usr/bin/env python3
"""Read-only structural diagnostics for a single UTF-8 JSON save per file."""
import argparse
import hashlib
import re
import json
import os
from pathlib import Path
import stat
import sys

MIB = 1024 * 1024
MAX_DEPTH = 48
DEFAULT_NODES = 20000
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


def check_shape_budget(source, node_limit):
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
            if containers > node_limit:
                raise BadSave(f"more than {node_limit} nodes")
        elif c in "]}":
            depth = max(0, depth - 1)
        elif c == ",":
            commas += 1
            if commas >= node_limit:
                raise BadSave(f"more than {node_limit} nodes")


def read_json(file, byte_limit, node_limit):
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
            if info.st_size > byte_limit:
                raise BadSave(f"file exceeds {byte_limit} bytes")
            data = stream.read(byte_limit + 1)
    except FileNotFoundError:
        raise BadSave("file not found") from None
    except PermissionError:
        raise BadSave("permission denied") from None
    except OSError:
        raise BadSave("cannot open or read file") from None
    if len(data) > byte_limit:
        raise BadSave(f"file exceeds {byte_limit} bytes")
    try:
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BadSave("invalid UTF-8; binary saves are not supported") from None
    return parse_json(source, node_limit)


def parse_json(source, node_limit):
    check_shape_budget(source, node_limit)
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


def index(root, node_limit, select):
    types = {}
    selected = {}

    def visit(path, value):
        if len(types) >= node_limit:
            raise BadSave(f"more than {node_limit} nodes")
        kind = {dict: "object", list: "array", str: "string", Number: "number",
                bool: "boolean", type(None): "null"}[type(value)]
        types[path] = kind
        if path in select:
            selected[path] = value
        if kind == "object":
            for key, child in value.items():
                visit(field_path(path, key), child)
        elif kind == "array":
            for i, child in enumerate(value):
                visit(field_path(path, str(i)), child)
        elif kind == "string":
            valid_unicode(value)
    visit("", root)
    return types, selected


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


def pointer(text):
    if len(text) > MAX_POINTER or (text and not text.startswith("/")) or re.search(r"~(?![01])", text):
        raise argparse.ArgumentTypeError("expected a JSON Pointer with / separators and ~0 or ~1 escapes")
    return text


def unwrap(root, args):
    fields = {args.unwrap, args.sha256_at}
    _, selected = index(root, args.max_nodes, fields)
    text = selected.get(args.unwrap)
    if type(text) is not str:
        raise BadSave("the selected JSON string is missing or has the wrong type")
    if args.sha256_at is not None:
        digest = selected.get(args.sha256_at)
        if type(digest) is not str or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            raise BadSave("expected a 64-digit SHA-256 hex string at the checksum path")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != digest.lower():
            raise BadSave("SHA-256 mismatch for the selected JSON string")
    return parse_json(text, args.max_nodes)


def sample(file, args, label):
    try:
        root = read_json(file, args.max_mib * MIB, args.max_nodes)
        if args.unwrap is not None:
            root = unwrap(root, args)
        paths, selected = index(root, args.max_nodes, set(args.watch))
        ver = version(root, args.version_key) if args.version_key is not None else None
        return paths, ver, selected
    except BadSave as exc:
        raise BadSave(f"{label}: {exc}") from None


def watched_changes(paths, old, new):
    changes = []
    for path in dict.fromkeys(paths):
        if path not in old and path not in new:
            raise BadSave("watched path missing on both sides: " + quoted(path))
        if isinstance(old.get(path), (dict, list)) or isinstance(new.get(path), (dict, list)):
            raise BadSave("watch a scalar field, not a container: " + quoted(path))
        # A missing field or type change is already in the structural diff.
        if path in old and path in new and type(old[path]) is type(new[path]) and old[path] != new[path]:
            changes.append(path)
    return changes


def gather(args):
    if args.sha256_at is not None and args.unwrap is None:
        raise BadSave("--sha256-at requires --unwrap")
    if args.mode == "inspect":
        paths, ver, _ = sample(args.file, args, "input")
        rows = [{"path": p, "type": paths[p]} for p in sorted(paths)[:args.limit]]
        result = {"mode": "inspect", "nodes": len(paths), "rows": rows,
                  "omitted": len(paths) - len(rows)}
        if ver is not None:
            result["schema_version"] = ver
        return result, 0

    before, old_version, old = sample(args.before, args, "before")
    after, new_version, new = sample(args.after, args, "after")
    watched = watched_changes(args.watch, old, new)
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
    if args.watch:
        # Explicit watches take precedence over incidental array churn.
        shown = min(len(watched), args.limit)
        result["value_changes"] = len(watched)
        result["changed_paths"] = watched[:shown]
        result["changes"] = changes[:args.limit - shown]
        result["omitted"] = total + len(watched) - shown - len(result["changes"])
    return result, int(total > 0 or old_version != new_version or bool(watched))


def quoted(value):
    # Quoting field names and values prevents control characters changing log lines.
    return json.dumps(value, ensure_ascii=True)


def format_version(ver):
    return quoted(ver["value"]) if ver["present"] else "(not present)"


def lines(result):
    if result.get("sha256_verified"):
        yield "SHA-256 verified"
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
        if "value_changes" in result:
            yield f"Watched value changes: {result['value_changes']}"
            for path in result["changed_paths"]:
                yield "value_changed " + quoted(path)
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
    show.set_defaults(watch=[])
    diff.add_argument("--watch", action="append", type=pointer, default=[], metavar="PTR",
                      help="compare a scalar at this JSON Pointer, repeatable, values stay hidden")
    for mode in (show, diff):
        mode.add_argument("--unwrap", type=pointer, metavar="PTR",
                          help="inspect a JSON document stored in a string at this JSON Pointer")
        mode.add_argument("--sha256-at", type=pointer, metavar="PTR",
                          help="verify the selected UTF-8 string against this outer hex checksum")
        mode.add_argument("--max-mib", type=int, default=1, metavar="N",
                          help="maximum file size in MiB (1-16, default 1)")
        mode.add_argument("--max-nodes", type=int, default=DEFAULT_NODES, metavar="N",
                          help="maximum nodes per document (1-100000, default 20000)")
        mode.add_argument("--version-key", metavar="KEY",
                          help="explicitly display and compare this top-level version field")
        mode.add_argument("--limit", type=row_limit, default=60, metavar="N",
                          help=f"maximum output rows (default 60; 0 through {MAX_ROWS})")
        mode.add_argument("--json", action="store_true", help="emit a structured JSON report")
    args = parser.parse_args(argv)
    if not 1 <= args.max_mib <= 16 or not 1 <= args.max_nodes <= 100000:
        parser.error("choose --max-mib 1 to 16 and --max-nodes 1 to 100000")
    try:
        result, code = gather(args)
        if args.unwrap is not None:
            result["unwrapped"] = True
        if args.sha256_at is not None:
            result["sha256_verified"] = True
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
