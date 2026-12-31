#!/usr/bin/env python3
"""Check one Godot-style UTF-8 CSV for duplicate keys, empty text and named placeholders."""
import argparse
import csv
import io
from pathlib import Path
import re
import sys

MAX_BYTES = 1024 * 1024
MAX_DETAILS = 50
MAX_LOCALES = 128
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z_0-9]*\}")


def read_csv(path):
    if not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("CSV exceeds 1 MiB")
    if b"\0" in data:
        raise ValueError("unexpected NUL byte")
    return csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)


def placeholders(text):
    return sorted(PLACEHOLDER.findall(text))


def findings(rows, base):
    header = next(rows, [])
    if len(header) < 3 or not header[0].strip():
        raise ValueError("expected a key label and at least two locales, e.g. keys,en,ru")
    locales = header[1:]
    if len(locales) > MAX_LOCALES:
        raise ValueError(f"more than {MAX_LOCALES} locales")
    if any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_@-]*", name) for name in locales):
        raise ValueError("invalid or empty locale in header")
    if len(set(locales)) != len(locales):
        raise ValueError("duplicate locale in header")
    if base is None:
        base = locales[0]
    if base not in locales:
        raise ValueError("base locale absent from header")
    base_column = locales.index(base) + 1
    seen = {}
    while True:
        line = rows.line_num + 1
        row = next(rows, None)
        if row is None:
            break
        if len(row) != len(header):
            raise ValueError(f"line {line}: expected {len(header)} columns, got {len(row)}")
        key = row[0]
        if not key.strip():
            raise ValueError(f"line {line}: empty key")
        if key in seen:
            yield f"line {line}: duplicate key {key!r} (first on line {seen[key]})"
        else:
            seen[key] = line
        source = row[base_column].strip()
        expected = placeholders(source)
        for locale, text in zip(locales, row[1:]):
            if not text.strip():
                yield f"line {line}: key {key!r}, locale {locale}: missing text"
            elif locale != base and source:
                actual = placeholders(text)
                if actual != expected:
                    yield (f"line {line}: key {key!r}, locale {locale}: "
                           f"expected {expected} from {base}, found {actual}")
    if not seen:
        raise ValueError("no translation rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="Exit 0: clean, 1: findings, 2: input error.")
    parser.add_argument("file", type=Path, help="comma-separated CSV with a keys,en,ru,... header")
    parser.add_argument("--base", metavar="LOCALE", help="reference locale (default: first locale)")
    args = parser.parse_args()
    details = []
    total = 0
    try:
        rows = read_csv(args.file)
        for total, message in enumerate(findings(rows, args.base), 1):
            if total <= MAX_DETAILS:
                details.append(message if len(message) <= 1024 else message[:1021] + "...")
    except UnicodeDecodeError:
        parser.exit(2, "error: invalid UTF-8\n")
    except csv.Error as exc:
        parser.exit(2, f"error: invalid CSV near line {rows.line_num}: {exc}\n")
    except OSError:
        parser.exit(2, "error: cannot read CSV\n")
    except ValueError as exc:
        parser.exit(2, f"error: {exc}\n")
    for message in details:
        print(message)
    if total > len(details):
        print(f"... {total - len(details)} more findings omitted")
    print(f"{'FAIL' if total else 'PASS'}: {total} finding{'s' if total != 1 else ''}")
    return int(total != 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
