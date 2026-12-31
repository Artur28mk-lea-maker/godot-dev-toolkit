# Godot Dev Toolkit editor add-on

[На русском](#установка) · [Scene Doctor](scene-doctor.md) · [Localization Checker](localization-checker.md)

The optional editor plugin puts two checks under **Project → Tools**. It runs the same Python scripts as the CLI in a background thread. It starts only when you choose a check. Use a trusted checkout and Python 3.9+ on the editor's PATH (`py.exe -3` on Windows, `python3` elsewhere). Restart the editor after changing PATH.

1. [Download the v0.1.0 editor ZIP](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/releases/download/v0.1.0/Godot-Dev-Toolkit-Editor-0.1.0.zip). To build from source instead, create the installable ZIP with `python3 scripts/package_addon.py toolkit.zip` or `py -3 scripts/package_addon.py toolkit.zip`. Use a new filename. The ZIP contains six files, including the quick start, license and both Python scripts. Copying the bare add-on source directory will omit those scripts.
2. Extract into a test project's root. Confirm that `res://addons/godot_dev_toolkit/plugin.cfg` exists. Enable **Godot Dev Toolkit** in **Project Settings → Plugins**.
3. Save any edits first. Run **Scene Doctor: Check Project** for static file references or **Localization Checker: Choose CSV…** for a translation table. The first locale is the reference. Check the **Output** panel for the result.
4. Disable the plugin and remove its directory to uninstall it.

One check runs at a time. The panel shows at most 8,192 characters. Use the CLI for longer results, a different reference language or machine-readable reports. Results can contain local paths, translation keys and placeholder names. Keep the output private until you have reviewed it. The plugin has no upload feature.

The integration test runs the packaged plugin with a temporary project in the Godot 4.7 and 4.8 headless editors on Windows. It exercises the scene check and CSV selection signal, including a deliberate mismatch. It does not automate clicking through the file chooser.

## Установка

Плагин добавляет две команды в **Проект → Инструменты**. Нужен Python 3.9 или новее в PATH, доступном редактору. В Windows используется `py.exe -3`, на других системах `python3`. После изменения PATH перезапусти редактор.

1. [Скачай ZIP плагина v0.1.0](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/releases/download/v0.1.0/Godot-Dev-Toolkit-Editor-0.1.0.zip). Для самостоятельной сборки в корне репозитория выполни `py -3 scripts/package_addon.py toolkit.zip` или `python3 scripts/package_addon.py toolkit.zip`. Выбери новое имя архива. В него входят оба скрипта Python, код плагина, настройки, инструкция и лицензия.
2. Распакуй архив в корень тестового проекта и включи **Godot Dev Toolkit** в настройках проекта на вкладке плагинов.
3. Сохрани правки на диск. **Scene Doctor: Check Project** проверит ссылки в текстовых сценах и ресурсах. **Localization Checker: Choose CSV…** проверит выбранную таблицу переводов относительно первого языка. Результат появится в панели вывода.
4. Для удаления отключи плагин и удали папку `res://addons/godot_dev_toolkit`.

Одновременно выполняется одна проверка. В панели видны первые 8192 символа. Для полного вывода используй консольные версии. В отчёте могут быть пути, ключи и имена переменных. В тесте редактора без графики в Windows проверены обе команды, включая намеренную ошибку. Выбор файла мышью не проверялся.
