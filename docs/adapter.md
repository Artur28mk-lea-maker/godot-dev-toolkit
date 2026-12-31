# Adapting a game to the reconnect scenario

**Using a different project folder alone is not enough.** Provide a headless Godot scene that exercises your real join/leave path and observes each replica. The shipped [fixture](../tools/coop_tester/demo/fixture.gd) is a working example and may be adapted under the MIT license. The runner does not run shell snippets, inject RPC methods, inspect arbitrary games, or send files anywhere.

### Launch

```sh
python3 tools/coop_tester/coop_tester.py --project "/path/to/test checkout" --scene res://tests/reconnect.tscn --expect my-expected-state.json --players 3 --report coop-report.json
```

Without `--scene`, the project's configured main scene must implement the same protocol. Arguments arrive after Godot's `--` in `OS.get_cmdline_user_args()`. They are individual `key=value` strings:

| Key | Value |
| --- | --- |
| role | host or client |
| player | host, p1, p2 or p3; a new process rejoins as p1 |
| players | 2–4 total including host |
| address | 127.0.0.1 |
| port | host gets 0 for automatic allocation or the requested `--port N`. Clients get the bound port. |

Set an explicit loopback bind on the server (`ENetMultiplayerPeer.set_bind_ip("127.0.0.1")`). **Game-specific steps** are yours: map the synthetic player ID to the right test user, drive its normal login/disconnect/rejoin code, read its actual state, and leave other players connected. Do not include real account IDs, tokens, or player saves.

Pass the host's `port` argument to `create_server` and publish the actual bound port in `ready`. For a project that rejects port zero or loads a large scene, choose a free local port and add e.g. `--port 38080 --startup-timeout 90 --timeout 30`. The startup budget applies separately to host readiness, initial joins as a group and rejoin. All remaining work shares the 30 seconds. Without a startup budget, one deadline covers the entire scenario.

### Observations

Write one JSON object per line to stdout prefixed with `COOP_TEST ` (one trailing space). Flush output. Other output is diagnostic; Godot `ERROR:` and `SCRIPT ERROR:` expose a broken run. Each line must be at most 64 KiB and the small scenario permits at most 128 events. The emitting process is identified by the runner, not a field the adapter supplies.

1. When listening, host prints `{"event":"ready","port":49152}` with its actual port.
2. When a player has joined, host prints `{"event":"joined","player":"p1","peer":123}` (also once per other client). `peer` is a diagnostic network ID, not the player identity.
3. After all clients have joined and a consistent state is replicated, host **and each client** print `{"event":"snapshot","phase":"initial","state":{"p1_items":1}}`, reading their own game state. Use signals/acknowledgements instead of fixed sleeps. States must be nonempty JSON objects, normalized for comparison. The runner checks players agree, and checks against `--expect` if supplied.
4. The adapter instructs p1 to leave through the normal game/network path. When the host sees that disconnection, it prints `{"event":"departed","player":"p1","peer":123}`. When the departing client sees its connection close, it prints `{"event":"retired","player":"p1"}` and exits **0**. Both are awaited. The runner waits for the original client process to exit and launches a **new** client with the same player ID and port.
5. Host emits `joined` for the returning p1. After replication, host and every current client emit `snapshot` with phase `reconnected`. Compare all those states to the original baseline. No changing clock/peer IDs in that projection.
6. Once all replicas acknowledge receipt, host prints `{"event":"complete"}`. All current participants must still be alive; the runner closes them. The adapter can abort with `{"event":"error","reason":"short human-readable reason"}`.

Read the current replica again at each snapshot. A network update can replace an object, leaving a previously cached reference readable but stale. If you can, compare the initial projection against `--expect` and deliberately alter one value in a disposable test to check that the observation path catches it.

`--redact` strips values from the runner's mismatch messages and omits snapshot contents, custom payloads and peer IDs from its report. The JSON Pointer is still visible. Avoid identifying keys and check your project's own logs separately.

For even smaller local experiments, the same protocol can represent an inventory, a quest flag or a shared counter. Write an explicit golden state if an equally wrong answer on every participant should fail. This protocol trusts the adapter to **observe the game**, not fabricate events. Use a disposable copy when integrating; another project's own code is outside the runner's control.
