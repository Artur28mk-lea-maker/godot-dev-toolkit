# Contributing

Try the bundled fixture for the relevant module first. Include the exact command, expected observation, actual result, engine/Python versions and OS in a bug report. A minimal standalone reproduction is better than an entire game. Inspect reports before sharing: adapted game state, field names and dynamic keys may contain private information. Do not upload API keys, production saves, private game source or identifying player data.

Run `python3 scripts/test_all.py --require-engine` from the repo root with Python 3.9+ and Godot 4 on PATH. Without `--require-engine`, the suite can run without Godot but skips real-engine tests. Include one useful negative test for a code change. Preserve readable diagnostics, bounded execution, no writes to inspected saves, and ownership of any child process. If you cannot exercise a platform, say so. All example assets must be original or appropriately licensed. Keep the [roadmap](ROADMAP.md) honest about what is implemented.
