# Save Inspector

**Development preview** · [По-русски](README.ru.md)

An offline, read-only CLI for a specific migration question: **did the shape of my JSON save change between builds?** Use two copies of a synthetic or local save: it lists added and removed field paths and JSON type changes, without dumping what the player stored. It doesn't change the files, contact a server or require a Godot plugin.

## Try it

Run these commands from this directory with Python 3.8+ (standard library only). On Windows, replace `python3` with `py -3` or `python`.

```sh
python3 save_inspector.py inspect examples/save-v1.json
python3 save_inspector.py diff examples/save-v1.json examples/save-v2.json --version-key schema_version
```

The second command deliberately exits **1** and prints:

```text
Structural changes: 3
Schema version: 1 -> 2
added "/checkpoint": - -> object
added "/checkpoint/id": - -> string
type_changed "/ship/shields": number -> string
```

The inventory quantity also changed, but it stayed a number: a value-only change is **not** a structural change. A numeric schema version also stays a number; it is printed and compared **only** because the command explicitly chose the top-level `schema_version` field. Other field values are never printed.

## Check a value inside a JSON string

```sh
python3 save_inspector.py diff examples/orchard-a.json examples/orchard-b.json --unwrap /record --sha256-at /digest --version-key edition --watch /trees/0/pears --json
```

The two orchard saves have identical structure. One fruit count changed. Expect exit 1, `structural_changes: 0`, `value_changes: 1` and the watched path in `changed_paths`. Remove `--watch` and this comparison returns 0. The report never prints the fruit count.

- `--unwrap PTR` selects one JSON **string** in the outer document. Its decoded text must be a complete JSON document. All reported paths, watches and the version key then refer to the inner document. Other envelope fields are outside the comparison.
- `--sha256-at PTR` requires `--unwrap`. Supply the outer path to a 64-character hexadecimal digest of the decoded string's exact UTF-8 bytes, including whitespace. A mismatch stops inspection with exit 2. A checksum does not establish who wrote a file.
- Repeat `--watch PTR` on `diff` to track scalar fields. Numbers compare by their JSON spelling, so `1` differs from `1.0`. An addition, removal or type change counts once as structural. A path absent on both sides or pointing to a container is an input error. Watched value changes get priority within the shared row limit.
- All pointers use JSON Pointer syntax. For larger saves, opt into `--max-mib N` (1–16) and `--max-nodes N` (1–100000). The node budget applies separately to the outer and inner documents.

## Use it on a Godot project

Point the CLI at a **filesystem path**, not `user://` or `res://`. For a save written using `FileAccess.store_string(JSON.stringify(data))`, find its OS path with `ProjectSettings.globalize_path("user://save.json")` inside your own project. Wait for the save to finish writing, then run the CLI on a **copy**. The inspector only opens files for reading; it doesn't request write access. The filename extension doesn't matter.

- Accepts one complete UTF-8 JSON document per regular file, with or without a UTF-8 BOM. Root objects, arrays and scalars are supported. Integer and fractional literals are both JSON `number`.
- Does **not** read Godot binary Variant saves (`store_var`), encrypted/compressed files, Resource/.tres text or newline-delimited JSON (including multiple `store_line(JSON.stringify(...))` records). Decode/export your **own** custom format separately if needed.
- Object fields are compared by name; order does not matter. Arrays are compared by **concrete index**, not by a game-specific ID. Length changes, including ordinary inventory growth, can therefore produce differences. It reports each affected descendant node, not just one line per added/removed subtree.
- Paths use JSON Pointer syntax. The root path is the empty string `""`; `/` inside a key becomes `~1`, and `~` becomes `~0`. Paths are sorted lexicographically and quoted for safe terminal output.
- This is a snapshot comparison, not a schema validator. No structural differences **does not prove** that the player can load the save, that two snapshots have the same values, or that a migration is safe. Test actual loading separately.

## Options and exit codes

| Option (after `inspect` or `diff`) | Effect |
| --- | --- |
| `--version-key KEY` | Explicitly display the named top-level version. Missing is reported; accepted versions are strings of ≤64 characters or non-negative JSON integers of ≤18 digits. No guessing by default. |
| `--json` | Print a JSON report to stdout for scripts. Invalid input is reported to stderr, not as a partial JSON document. |
| `--limit N` | Print at most N rows (0–500, default 60). Includes an omitted-row count; truncation does not change detection or exit status. Use 0 for a summary. |

| Code | Meaning |
| --- | --- |
| 0 | Valid inspection or no detected differences in the selected checks. |
| 1 | `diff` found a structural, selected version or watched value change. |
| 2 | Invalid arguments, unreadable/unsupported input, bad version field, or budget exceeded. On `diff`, an input error takes precedence over a detected difference. |

Default limits per file include **1 MiB**, **48** nested containers, **20,000** JSON nodes (including the root, array elements and object values), and **1,024** characters per escaped field path. Duplicate object keys, nonstandard NaN/Infinity and unpaired Unicode surrogates are rejected. These safeguards are deliberate; no file is partially treated as a successful comparison.

**Privacy:** no general-purpose value dump is provided. Field names (including dynamic object keys such as player IDs), array indices and counts are visible. If you explicitly choose a version key, its value is also visible. Reports are **not anonymized**: review them before sharing.

## Tests

```sh
python3 -B -m unittest discover -s tests -v
```

Tests run the same CLI in a fresh working directory. If a Godot 4 executable named `godot4` or `godot` is on PATH, one test creates an isolated, temporary Godot project, writes a synthetic save with `JSON.stringify` and `FileAccess`, and verifies it through the CLI. Otherwise that interoperability test is skipped. No real project saves or assets are included.
