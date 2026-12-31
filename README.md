# Godot Dev Toolkit

Five offline command-line tools for Godot developers. Reproduce a reconnect bug, check saves and translations, find broken scene paths or measure a change on the same machine. Everything runs locally with the Python standard library. The network and benchmark demos also require Godot 4.

**[Download editor add-on v0.1.0](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/releases/download/v0.1.0/Godot-Dev-Toolkit-Editor-0.1.0.zip)** · [Installation](docs/editor-addon.md) · [Report a bug](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/new)

Check saved scenes and translation CSVs from **Project → Tools**. Requires Python 3.9+ on PATH. Tested on Windows with Godot 4.7 and 4.8. The remaining three tools run from the command line. Use the linked add-on ZIP for installation. GitHub's source archive requires a packaging step.

[Русский](README.ru.md) · [Roadmap and acceptance criteria](ROADMAP.md) · [Contributing](CONTRIBUTING.md)

| Module | Status | What you can use |
| --- | --- | --- |
| [Coop Tester](tools/coop_tester/README.md) | **Working MVP** | Launch a local host and real clients, reconnect one, and check the resulting state on every participant. |
| [Save Inspector](tools/save-inspector/README.md) | **Development preview** | Inspect a JSON save or diff two snapshots for changes to paths, types and selected values, including JSON stored inside a string. |
| [Localization Checker](docs/localization-checker.md) | **Development preview** | Check UTF-8 translation CSVs for missing text, duplicate keys and mismatched placeholders. |
| [Scene Doctor](docs/scene-doctor.md) | **Development preview** | Find missing static dependencies in text scenes and resources, with line numbers. |
| [Performance Lab](docs/performance-lab.md) | **Development preview** | Compare median and p95 from repeated runs of a headless benchmark. |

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

For large projects, try separate startup and action budgets with `--startup-timeout 90 --timeout 30`. Use `--redact` to omit snapshot values from reports. Field paths remain visible.

### Try 2: What changed in my save format?

No Godot executable needed for this tool; run from the repo root:

```sh
python3 tools/save-inspector/save_inspector.py inspect tools/save-inspector/examples/save-v1.json
python3 tools/save-inspector/save_inspector.py diff tools/save-inspector/examples/save-v1.json tools/save-inspector/examples/save-v2.json --version-key schema_version
```

In the second sample the schema version changes from 1 to 2, the checkpoint is new, and the shield field changes from a number to a string. Exit 1 means the tool found the deliberately introduced differences. Add `--watch /path/to/field` for selected scalar changes. Check actual loading separately. [Formats, reporting and exit codes](tools/save-inspector/README.md).

### Try the other three tools

```sh
python3 tools/localization-checker/localization_checker.py tools/localization-checker/examples/fixed.csv
python3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/good
python3 tools/performance-lab/performance_lab.py run --output reports/base.json
python3 tools/performance-lab/performance_lab.py run --inject-delay --output reports/slow.json
python3 tools/performance-lab/performance_lab.py compare reports/base.json reports/slow.json --threshold 20
```

The CSV and scene checks should pass. Try `broken.csv` and `examples/broken` to see the diagnostics. The final comparison should fail because of the deliberate delay. See the [benchmark guide](docs/performance-lab.md) for the unchanged control and limits of headless timing.

### Running all checks

```sh
python3 scripts/test_all.py --require-engine
```

On Windows, substitute `py -3` for `python3`. To run Coop Tester without putting Godot on PATH, pass its full path with `--godot` (prefer the console executable on Windows). The strict combined suite requires an engine named `godot4` or `godot` on PATH. All five modules have been exercised on Windows with Python 3.13 and Godot 4.8. Earlier versions of the first two also ran on Linux. The full set remains unverified on Linux and macOS.

The toolkit is independent, not an official Godot project. The game and save fixtures are synthetic. No real project source, saves or assets are included. See the [MIT license](LICENSE); Godot itself is not bundled.
