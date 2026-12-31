# Coop Tester · Godot Dev Toolkit 0.2.0

Does the reconnecting player keep **one** starter item or get **two**? Run a real loopback host and up to three headless clients from the Godot editor. No cloud, login or Python packages.

1. Extract this editor ZIP into an empty Godot 4 project. Confirm `res://addons/godot_dev_toolkit/plugin.cfg` exists, then enable **Godot Dev Toolkit** under **Project Settings → Plugins**.
2. Install Python 3.9+ on the editor's PATH. Check `py -3 --version` on Windows (Python launcher required), `python3 --version` elsewhere. Restart the editor after PATH changes. Godot supplies its own executable to the runner.
3. Open **Project → Tools → Coop Tester: Reconnect Lab…**. Choose 2, 3 or 4 participants (count includes the host), leave **Bundled demo · healthy reconnect** selected and click **Run reconnect test**. Expect **PASS**.
4. Select **Bundled demo · grant a duplicate item (expect FAIL)** and run again. One returning client now gets a second item: expect **FAIL** with field path `/p1`. **ERROR** means setup, an unreadable input or an incomplete run, not a verified mismatch.

The demo is a small separate project with synthetic data, not your game. To exercise real game code choose **Current project · trusted adapter scene**, select your saved `.tscn` adapter in this project and optionally its expected-state JSON. Implement the [adapter protocol](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/blob/v0.2.0/docs/adapter.md) first. A normal gameplay scene is not an adapter. Use a disposable copy: custom project code is trusted and can change its own files.

The editor stays responsive while one run is active. Closing the dialog does not cancel it; reopen it for the result. On disable or exit the editor waits for the active check so its child processes can be closed. A fresh JSON report is saved under `user://godot-dev-toolkit/reports/`; copy its exact path from **Report**. Snapshot-value redaction is **on** by default. Field names can remain visible; review any report before sharing.

Two more saved-file checks remain in **Project → Tools**:
* **Scene Doctor: Check Project** reports missing static scene/resource dependencies. Dynamic loads are outside its scope; UID-only references need review.
* **Localization Checker: Choose CSV…** checks UTF-8 translations against the first locale (e.g. `keys,en,fr`) for missing text, duplicate keys and named placeholders.

Nothing is uploaded by the toolkit. To uninstall, disable the plugin and remove its add-on folder; local reports can be deleted separately. [Source, documentation and other CLI tools](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit) · [Report a bug](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues).

Independent community project. MIT license; see LICENSE.
