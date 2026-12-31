# Coop Tester

Reproduce **graceful disconnect → fresh client process → same logical player** with a small, inspectable Godot 4 ENet game. The host stays up; other clients stay connected. Compare the authoritative state against each client's observed state, both before and after reconnect.

## Commands

Run from the toolkit root:

```sh
python3 tools/coop_tester/coop_tester.py
python3 tools/coop_tester/coop_tester.py --players 4 --report coop-report.json
python3 tools/coop_tester/coop_tester.py --players 4 --inject-duplicate
python3 tools/coop_tester/coop_tester.py --help
```

- **`--players 2|3|4`** includes the host. Defaults to 2.
- **`--godot PATH`** selects the executable. Otherwise we use `GODOT`, `godot4`, then `godot`. Godot 3 is rejected.
- **`--timeout SECONDS`** bounds the scenario (default 25 s, max 600 s). The separate version probe and teardown add a few seconds at most under normal OS scheduling.
- **`--startup-timeout SECONDS`** gives each of three stages its own budget (up to 600 s each). The host must become ready, the initial group must join, then the returning player must rejoin. Only time outside these stages counts toward `--timeout`. Omit this flag to keep the original single deadline.
- **`--port N`** requests a loopback UDP port (1024–65535). By default the demo asks the OS to choose a free port. The host must honor an explicit request.
- **`--redact`** keeps the failure path and event sequence while suppressing snapshot values, custom event payloads, peer IDs and adapter error details. Field names may contain identifiers. Check reports before sharing. This flag cannot sanitize files or logs written by your own project.
- **`--report PATH`** writes a new JSON file. Existing files are not overwritten. Use `--report -` for JSON-only stdout and a one-line summary on stderr. Reports include every *observed* protocol event up to failure: actor, phase, game state, engine version and result, when available.
- **`--project DIR [--scene res://tests/reconnect.tscn] [--expect expected.json]`** runs a trusted project's test adapter. No source editing by the runner. See [adapter protocol](../../docs/adapter.md).
- **`--inject-duplicate`** is specific to the bundled demo, not a fault injector for arbitrary games.

| Exit | Meaning |
| --- | --- |
| 0 | PASS; observations satisfied the checks. |
| 1 | FAIL; the scenario produced a valid state, but it was wrong. |
| 2 | ERROR; missing engine, bad arguments, impossible setup, timeout, or broken adapter. No conclusion about game correctness. |
| 130 | Interrupted by the operator (Ctrl+C). |

## How to read a failure

The bundled state maps player IDs to starter-item counts. In a four-player run, the expected final snapshot is `{"host":1,"p1":1,"p2":1,"p3":1}`. In the deliberate fault run, the host reports `p1:2`. The CLI names the phase, participant and first differing JSON Pointer, e.g. `"/p1" expected 1, got 2`. Without redaction, the JSON report still includes full snapshot events. A missing field differs from a JSON null.

In another game, project only the part of game state you actually want to **remain equal through reconnect**. Coordinates, timers, fresh network IDs and other intentionally changing values should not be part of that projection. Supply a small golden JSON with `--expect` to catch *consistently wrong* initial values as well as divergence.

## What this test does and doesn't prove

- Real processes, RPC traffic, ENet peer departure and client replacement. The sample host binds a UDP port on **127.0.0.1** only. No Internet service, paid API, or account.
- Client state is read from each client's own replica, not printed on its behalf by the host. The host owns one player slot. The fixture uses test names, not secure player authentication.
- This checks graceful reconnect in one local game session. It does **not** test persistence after server restart, real Internet conditions, packet loss, hostile peers, several physical devices, rendered UI or actual controller input.
- The runner owns its direct children and reaps them on normal completion, regression, timeout or Ctrl+C. It cannot clean up after the runner itself was forcibly killed, or after an adapter spawns unrelated background processes.
- Run only your own trusted adapters. Start with a disposable game copy and test saves. No third-party Godot plugin is needed. A project may still write files or run its own startup scripts.

## Developer checks

```sh
python3 -m unittest discover -s tests -v
```

Runner tests use temporary directories. Live integration cases launch the public CLI with 2, 3 and 4 participants, deliberately duplicate an item, and run a separate project copy with a golden snapshot. With no engine installed, the live test class is **skipped**, not proven.

The original scenario ran on Linux with Python 3.12. The expanded suite ran on Windows with Python 3.13. Both used Godot 4.8. Other Godot minors and macOS remain unverified. Use `--godot` and a longer timeout on slower machines.
