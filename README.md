# Godot Dev Toolkit

Two small tools for people building games in Godot: reproduce a co-op reconnect bug, or inspect a save-format change before it breaks a player's progress. Run either offline. No pip packages, editor plugins, account or API key required.

[Русский](README.ru.md) · [Roadmap and acceptance criteria](ROADMAP.md) · [Contributing](CONTRIBUTING.md)

| Module | Status | What you can use |
| --- | --- | --- |
| [Coop Tester](tools/coop_tester/README.md) | **Working MVP** | Launch a local host and real clients, reconnect one, and check the resulting state on every participant. |
| [Save Inspector](tools/save-inspector/README.md) | **Development preview** | Inspect a JSON save or diff two snapshots for field path/type changes without editing their contents. |
| [Localization Checker](docs/localization-checker.md) | Planned | Find missing translations and mismatched placeholders. |
| [Scene Doctor](docs/scene-doctor.md) | Planned | Detect unresolved static scene/resource references. |
| [Performance Lab](docs/performance-lab.md) | Planned | Compare repeated measurements on the same machine. |

### Try 1: Does a reconnect grant a second starter item?

From the repo root, with Python **3.9+** and a **Godot 4** executable on PATH:

```sh
python3 tools/coop_tester/coop_tester.py --players 4
```

One headless host and three client processes start. One client leaves, exits, and starts again as the same player. Both the host and all clients must still report exactly one starter item per player.

```text
PASS [4 players] replicas agree; p1 rejoined without changing retained state
```

To prove this check goes red when the demo grants two items to the returning player:

```sh
python3 tools/coop_tester/coop_tester.py --players 4 --inject-duplicate
```

The expected result is `FAIL`, exit code 1, with `p1` changing from 1 to 2. [Recorded PASS/FAIL traces](docs/examples/README.md) · [Connect your game](docs/adapter.md).

### Try 2: What changed in my save format?

No Godot executable needed for this tool; run from the repo root:

```sh
python3 tools/save-inspector/save_inspector.py inspect tools/save-inspector/examples/save-v1.json
python3 tools/save-inspector/save_inspector.py diff tools/save-inspector/examples/save-v1.json tools/save-inspector/examples/save-v2.json --version-key schema_version
```

In the second sample the schema version changes from 1 to 2, the checkpoint is new, and the shield field changes from a number to a string. Exit 1 means the tool found the deliberately introduced differences. It doesn't compare ordinary field values or prove that a migrated save can be loaded. [Formats, reporting and exit codes](tools/save-inspector/README.md).

### Running both test suites

```sh
python3 scripts/test_all.py --require-engine
```

On Windows, substitute `py -3` for `python3`. To run Coop Tester without putting Godot on PATH, pass its full path with `--godot` (prefer the console executable on Windows). The strict combined suite requires an engine named `godot4` or `godot` on PATH. Verified on Linux; Windows and macOS remain unverified.

The toolkit is independent, not an official Godot project. The game and save fixtures are synthetic. No real project source, saves or assets are included. See the [MIT license](LICENSE); Godot itself is not bundled.
