# Roadmap

This is the public plan, not a list of already-shipped tools. **Working MVP** marks a runnable core scenario verified end to end. **Development preview** means the named subset works and is tested, but the module is still under development. **Planned** means design only. No release dates are promised.

| Order | Module | Current state | Next evidence / acceptance gate |
| --- | --- | --- | --- |
| 1 | [Coop Tester](tools/coop_tester/README.md) | Working MVP | Local ENet for 2–4 participants, reconnect, fault injection and fixed-port support. Expanded suite exercised on Windows and Linux. Next: independent real-game adapter checks. |
| 2 | [Save Inspector](docs/save-inspector.md) | Development preview | JSON, optional unwrap and checksum, structural and selective value diffs. Next, exercise a documented third-party format with permission. |
| 3 | [Bug Replay](docs/bug-replay.md) | Development preview | Opt-in 60-second capture with approved Godot log events, local bundle and independent replay of the known-start fixture, clean and divergent controls. Next: adapt another game and verify on Windows. |
| 4 | [Localization Checker](docs/localization-checker.md) | Development preview | Broken and corrected CSV samples, plus real Godot import. Next, confirm which other translation formats users need. |
| 5 | [Scene Doctor](docs/scene-doctor.md) | Development preview | Checks static paths and flags UID uncertainty. Unicode space handling verified on Linux; next, test more editor-generated declarations. |
| 6 | [Performance Lab](docs/performance-lab.md) | Development preview | Repeated headless runs, same-machine control and an injected delay. Next, check variance on a second system. |

The [optional editor add-on](docs/editor-addon.md) features Coop Tester first, alongside Scene Doctor and Localization Checker. The packaged install probe opens the reconnect dialog in an empty project, exercises healthy/fault cases and runs a separate opt-in, synthetic project adapter. A headless test is not an interactive click-through.

### Original acceptance criteria

- [#1 · Localization Checker](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/1)
- [#2 · Scene Doctor](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/2)
- [#3 · Performance Lab](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/3)
- [#4 · Bug Replay](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/4)

### Before claiming a release

Every tool needs a small redistributable fixture, a command that works from a fresh checkout, at least one deliberately negative example, clear limitations, and evidence from a real run. A downloadable engine, editor plugin, new platform or external project is not supported just because a roadmap mentions it. Priorities can change after people try the working tools.
