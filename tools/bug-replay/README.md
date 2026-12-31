# Bug Replay · development preview

**One key collects what just happened.** During an opt-in test run, capture the last minute of accepted digital actions, game markers, and matching Godot logs in one local JSON report. F8 works even if there is no engine error: e.g., a gate opens but the player stays put. A capture is evidence, **not** proof of reproduction.

## Try it
Requires a Godot 4 debug-capable executable with the `Logger` API (tested on 4.8 stable Linux) and Python 3.10+ for the optional CLI. No external packages. From this directory:

```sh
python3 run.py capture bug.json
python3 run.py preview bug.json
python3 run.py replay bug.json
python3 run.py capture clean.json --case clean
python3 run.py replay clean.json
python3 -m unittest discover -s tests -v
```

Use a new filename for each CLI capture. The CLI won't overwrite one. Pass `--godot PATH` before the subcommand, or set `GODOT_BIN`; substitute `python` for `python3` on systems where needed. The capture command opens the synthetic scene headlessly, injects actions through its viewport and triggers the same capture action as F8. The buggy case emits a real Godot error, **Locker latch jammed.** Replaying in a fresh process matches the expected error to the observed error. The clean case logs **Locker opened.** This fixture is event-driven, not physics-dependent. It replays accepted edge order, not wall-clock intervals.

For the playable fixture:

```sh
godot --path fixture -- --enable-bug-replay
```

Press **D, D, E** to trigger the bug from startup, then **F8**. **P** shows a short plain-text preview; open the JSON for all events before sharing. **Delete** erases the saved report. Without the opt-in switch the recorder is off and F8 writes nothing. Restart for a clean known initial state. F8 replaces **only** `user://bug-replay-latest.json` (temporary sibling during write). The launcher uses a private temporary directory instead. Never point the recorder at a public/shared folder.

### Result meanings

| Result | Code | Meaning |
|---|---:|---|
| `captured` | 0 | Local diagnostic available; no replay claimed. |
| `reproduced` / `verified_clean` | 0 | In the known-start fixture, actions and independently observed log events match the recording; the expected bug recurred / control stayed clean. |
| `invalid_report` | 2 | Malformed, unsupported action or oversized fixture input. |
| `diagnostic_only` | 3 | Missing initial state, truncated window, build/engine/adapter mismatch or redacted error. Do not call it a reproduced bug. |
| `diverged` | 4 | The actual replay did not match the captured observations. |

### Integrate into a game

Copy [tape.gd](fixture/recorder/tape.gd) into your project. Do **not** copy the fixture gameplay or replace the game's InputMap. See [fixture.gd](fixture/fixture.gd) for the complete reference integration.

1. Keep a `Tape.new()` instance. When a tester explicitly opts in, call `configure(requested, build, adapter, actions, markers, safe_logs)`. Choose static, non-sensitive IDs and a meaningful build revision. The recorder refuses release exports and starts disabled.
2. At the point where the game accepts a **gameplay** action, call `action(name, pressed)`. Feed only action names and press/release, not key events, strings from UI fields or chat. Call `tick(...)` with a nondecreasing simulation tick. Mark important state transitions with predeclared names via `marker(...)` (not a save dump).
3. Map your capture action to a configurable InputMap key and call `export_latest()`; check its return value. Provide a local preview of the saved file and an explicit delete button using `clear_latest()`. Call `close()` when the recording/session ends; it unregisters the logger.
4. For actual replay, write a **game-specific adapter** to restore a documented start, inject the accepted inputs through gameplay, and compare newly observed outputs against explicit expected effects. Do not automatically replay untrusted game data. Missing initial state, RNG state, external events, network messages or incompatible builds can make a general clip diagnostic only.

### Logs and privacy

- The logger runs only while enabled. It listens to Godot's actual logger callbacks; the buffer (last 60 seconds, max 1,000 events) is synchronized for engine callbacks from multiple threads. Events include sequence number, milliseconds since capture started and most recently reported simulation tick.
- The project supplies **exact static approved messages** mapped to public error codes: e.g. `{"Locker latch jammed.": "LATCH_JAM"}`. Matching messages retain timestamp, severity, code and approved text. Unknown standard output is ignored. Unknown engine errors/warnings retain only a timestamp, severity and `REDACTED`. Define allowlists in code, **never** from runtime player text, paths or secrets. The data does not include stack traces, full console output, raw keyboard codes, chat, environment variables, or saves.
- Normal Godot/OS logs outside this tool follow the **host project's own settings**. Redaction applies to the exported report only. Read what you are sharing. No upload, analytics or automatic GitHub issue creation. Released games are not silently instrumented.
- The report is a bounded local JSON file, not video or a crash dump. F8 is a manual capture; an abrupt process crash before capture can lose in-memory history. No cross-machine, multiplayer, arbitrary-save or exact physics replay is claimed. Linux headless fixture and InputMap event path tested; native keyboard/desktop interaction, release exports and other platforms not manually tested.

[Инструкция на русском](README.ru.md)
