# Godot Dev Toolkit · Editor checks

Place this directory at `res://addons/godot_dev_toolkit/`. Enable **Godot Dev Toolkit** in **Project Settings → Plugins**.

The two commands use **Python 3.9+** on the editor's PATH. On Windows, check `py -3 --version` in a terminal. On other systems, check `python3 --version`. Restart Godot after adjusting PATH. Tested with Godot 4.8 and Python 3.13 on Windows.

Save your edits, then open **Project → Tools**.

* **Scene Doctor** reads saved .tscn and .tres files. The Output panel lists missing static paths and the line that declares each one. Dynamic loads are outside its scope. UID-only references require review.
* **Localization Checker** opens a CSV picker. Select a UTF-8 table with a header like `keys,en,fr`. The first locale is the reference. Check Output for missing text, duplicate keys and changed named placeholders like `{name}`.

Each command runs its bundled Python script locally when invoked. No data is uploaded. Output may contain paths and translation keys. Review it before sharing.

Disable the plugin before removing its folder. The [full toolkit and documentation](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit) also include three command-line tools. [Report an issue](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues) with a minimal example and your Godot, Python and OS versions. Please keep private files out of issue reports.

MIT license. See LICENSE in this directory.
