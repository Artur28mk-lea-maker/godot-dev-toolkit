# Roadmap

This is the public plan, not a list of already-shipped tools. **Working MVP** marks a runnable core scenario verified end to end. **Development preview** means the named subset works and is tested, but the module is still under development. **Planned** means design only. No release dates are promised.

| Order | Module | Current state | Next evidence / acceptance gate |
| --- | --- | --- | --- |
| 1 | [Coop Tester](tools/coop_tester/README.md) | Working MVP | Local Linux ENet runs, 2–4 seats, fresh p1 process, observed JSON snapshots, negative control. Next: reproduce on another platform or independently adapted project. |
| 2 | [Save Inspector](docs/save-inspector.md) | Development preview | Read-only JSON inspection and structural/optional version diff with synthetic fixtures, invalid input checks and one real Godot-written save. Next: independent test with a documented third-party JSON save format and more than one OS. |
| 3 | [Bug Replay](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/4) | Planned | Capture recent allowlisted gameplay actions, sanitized Godot logs and build metadata locally; reproduce a known fixture bug and report divergences. |
| 4 | [Localization Checker](docs/localization-checker.md) | Planned | Point to a missing translation and mismatched named placeholder in a UTF-8 sample. A corrected sample passes. |
| 5 | [Scene Doctor](docs/scene-doctor.md) | Planned | Identify the exact scene/resource for a deliberately missing static dependency and avoid flagging a valid fixture. |
| 6 | [Performance Lab](docs/performance-lab.md) | Planned | Repeat a benchmark scene under fixed settings and compare the distribution to a baseline from the same machine. |

### Public planning issues

- [#1 · Localization Checker](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/1)
- [#2 · Scene Doctor](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/2)
- [#3 · Performance Lab](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/3)
- [#4 · Bug Replay](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/4)

### Before claiming a release

Every tool needs a small redistributable fixture, a command that works from a fresh checkout, at least one deliberately negative example, clear limitations, and evidence from a real run. A downloadable engine, editor plugin, new platform or external project is not supported just because a roadmap mentions it. Priorities can change after people try the working tools.
