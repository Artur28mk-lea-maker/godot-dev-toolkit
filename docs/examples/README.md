# Example runs

These are historical outputs from before the CLI began reporting the first mismatched field by JSON Pointer. Both traces come from the same four-player CLI scenario on Linux, Python 3.12 and Godot 4.8. The ephemeral network port, peer IDs, order between processes and elapsed time will vary; they are not part of the state oracle.

- [PASS run](reconnect-pass.json): fresh p1 process, same starter item count as before departure.
- [FAIL run](reconnect-fail.json): in the injected fault case the host now owns an authoritative state with two items for p1; the comparison stopped at the first failed assertion. The process exits 1 by design.

Try the commands in the [module guide](../../tools/coop_tester/README.md) rather than treating stored traces as a substitute for running on your own game.
