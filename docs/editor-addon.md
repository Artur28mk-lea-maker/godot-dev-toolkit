# Coop Tester in the Godot editor

[Русский](#установка) · [What the game adapter must implement](adapter.md) · [Scene Doctor](scene-doctor.md) · [Localization Checker](localization-checker.md)

**Coop Tester** runs a real local host and 1–3 clients. It disconnects one player, launches a new client with that player's ID, and checks the observed state on each peer. You can try it without writing a line of game code; testing a real game requires an adapter.

1. [Download the v0.2.0 **editor ZIP**](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/raw/main/docs/downloads/Godot-Dev-Toolkit-Editor-0.2.0.zip). GitHub's automatic “Source code” downloads are **not** that ZIP. Building from source: run `python3 scripts/package_addon.py toolkit.zip` or `py -3 scripts/package_addon.py toolkit.zip` with a new filename.
2. Extract into the project root; enable **Godot Dev Toolkit** in **Project Settings → Plugins**. The ZIP includes the local Python scripts and their separate synthetic Godot fixture. Requires Python 3.9+ on PATH: `py -3 --version` (Windows), `python3 --version` elsewhere. Restart the editor after changing PATH.
3. Choose **Project → Tools → Coop Tester: Reconnect Lab… → Run reconnect test**. The healthy demo should give **PASS**. Select the duplicate-item demo and rerun; a real state mismatch should give **FAIL** at `/p1`. **ERROR** means invalid input, broken adapter or an incomplete run, not proof of a gameplay regression.
4. To test your own project, save a trusted adapter scene and select **Current project · trusted adapter scene**. An optional baseline JSON detects even an initially incorrect state shared by all peers. See the [protocol and caveats](adapter.md). The add-on does not generate a network adapter for an arbitrary game. Use a test copy.
5. Reports are fresh JSON files under `user://godot-dev-toolkit/reports/`, outside the source checkout. Copy the full path shown in the dialog. Redaction is enabled by default; field names may remain. The toolkit does not upload data. Only one check runs at a time. Closing the window does not cancel a run; shutting down the editor waits for worker cleanup.
6. Also available in **Project → Tools**: Scene Doctor (saved static resource paths) and Localization Checker (select a UTF-8 translation CSV). Check the editor's **Output** for findings. To uninstall, disable the plugin and remove `addons/godot_dev_toolkit`. Delete old local reports separately if desired.

### Reproduce the package check

With Python and the official Godot editor, run `python3 -B -m unittest discover -s tests -p "test_addon*.py" -v`. Set `GODOT_BIN` to the full editor executable to select a version. Set `GDT_ADDON_ZIP` to the full release ZIP path to test those exact bytes in the Coop Tester install probe. Each run starts from a new isolated project with no game scenes, imports the packaged plugin and invokes its real editor callbacks, including a positive reconnect and a deliberately failing one. A separate check exercises an opt-in synthetic game adapter. These are headless editor runs, not interactive mouse clicks.

## Установка

Скачай **ZIP плагина v0.2.0** по ссылке выше, распакуй в корень проекта и включи **Godot Dev Toolkit** в настройках проекта → **Плагины**. Нужен Python 3.9+ в PATH редактора. В Windows проверь `py -3 --version`, в Linux/macOS: `python3 --version`.

**Проект → Инструменты → Coop Tester: Reconnect Lab…**. Выбери 2–4 участника вместе с хостом. Первый сценарий должен дать **PASS**, а демо с повторной выдачей предмета должно дать **FAIL** на поле `/p1`. **ERROR** означает, что проверка не смогла получить результат, а не что в игре обнаружен баг. При тесте своего проекта выбери сохранённую сцену-адаптер по [протоколу](adapter.md). Обычная игровая сцена сама по себе не подойдёт.

Результат появится в окне тестера, а полный путь к новому JSON-отчёту в поле **Report**. Значения снимков скрыты по умолчанию, названия полей могут остаться. Перед публикацией отчёт стоит проверить.
