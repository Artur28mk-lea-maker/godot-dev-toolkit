# Godot Dev Toolkit

Six offline tools for Godot developers. Reproduce a reconnect bug, check saves and translations, find broken scene paths or measure a change on the same machine. Everything runs locally without third-party Python packages. Network, benchmark and replay demos require Godot 4.

**[Download editor add-on v0.2.0 ZIP](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/raw/main/docs/downloads/Godot-Dev-Toolkit-Editor-0.2.0.zip)** · [Installation](docs/editor-addon.md) · [Report a bug](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/new)

The install-ready ZIP is stored under `docs/downloads/` and is not GitHub’s automatic source archive.

**Coop Tester is built into the editor.** Open **Project → Tools → Coop Tester: Reconnect Lab…** to start a host and 1–3 real clients, reconnect a player, and compare state. Try a deliberate duplicate-item failure in an empty project; bring an adapter to test your game. The ZIP also includes Scene Doctor and Localization Checker. Requires Python 3.9+ on PATH; use the editor ZIP, not GitHub’s raw source archive.

[Actual headless reconnect demo (GIF)](docs/brand/coop-demo.gif) · [Русский](README.ru.md) · [Roadmap and acceptance criteria](ROADMAP.md) · [Contributing](CONTRIBUTING.md)

| Module | Status | What you can use |
| --- | --- | --- |
| [Coop Tester](tools/coop_tester/README.md) | **Working MVP** | Launch a local host and real clients, reconnect one, and check the resulting state on every participant. |
| [Save Inspector](tools/save-inspector/README.md) | **Development preview** | Inspect a JSON save or diff two snapshots for changes to paths, types and selected values, including JSON stored inside a string. |
| [Localization Checker](docs/localization-checker.md) | **Development preview** | Check UTF-8 translation CSVs for missing text, duplicate keys and mismatched placeholders. |
| [Scene Doctor](docs/scene-doctor.md) | **Development preview** | Find missing static dependencies in text scenes and resources, with line numbers. |
| [Bug Replay](docs/bug-replay.md) | **Development preview** | Capture recent gameplay actions and approved Godot log events; reproduce the known-start fixture bug. |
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

### Try Bug Replay (Godot 4.8, Python 3.10+)

```sh
python3 tools/bug-replay/run.py capture bug.json
python3 tools/bug-replay/run.py preview bug.json
python3 tools/bug-replay/run.py replay bug.json
```

A fresh fixture run reproduces the recorded error. In an adapted game, a local capture may be diagnostic only; arbitrary game/network replay is not supported. [Capture and privacy guide](docs/bug-replay.md).

### Running all checks

```sh
python3 scripts/test_all.py --require-engine
```

On Windows, substitute `py -3` for `python3`. To run Coop Tester without putting Godot on PATH, pass its full path with `--godot` (prefer the console executable on Windows). The strict combined suite requires Python 3.10+ and a compatible engine named `godot4` or `godot` on PATH (Godot 4.8 tested). The first five modules have been exercised on Windows with Python 3.13 and Godot 4.8. All six have been verified on Linux with Python 3.12 and Godot 4.8. Bug Replay and the Unicode Scene Doctor fix have not been verified on Windows; macOS remains unverified.

The toolkit is independent, not an official Godot project. The game and save fixtures are synthetic. No real project source, saves or assets are included. See the [MIT license](LICENSE); Godot itself is not bundled.
