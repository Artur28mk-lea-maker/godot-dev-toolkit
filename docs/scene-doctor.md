# Scene Doctor · development preview

Find a stale path after moving or renaming a Godot asset. The command reads local files without running scripts, opening Godot or writing to the project.

[На русском](#проверка-ссылок) · [Good project](../tools/scene-doctor/examples/good) · [Broken project](../tools/scene-doctor/examples/broken) · [Roadmap](../ROADMAP.md)

### Try it

Use Python 3.9+ from the repository root. Replace the example folder with the directory containing your `project.godot`. Add `--json` for a machine-readable report.

```sh
python3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/good
python3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/broken
```

The first project has three files with two external dependencies. Both sprites in the second project reuse a missing texture. Its declaration appears once in the report.

```text
"res://main.tscn":3 missing "res://textures/stripe.tres"
Files: 1 | Paths checked: 1 | Findings: 1
```

| Exit | Meaning |
| --- | --- |
| 0 | All checked paths exist. |
| 1 | At least one path without a UID is missing. Check the path on the indicated line, including letter case. |
| 2 | Incomplete scan or UID review needed. This takes precedence over 1. Invalid input produces a diagnostic on stderr. |

### Scope

- Checks single-line `[ext_resource]` entries in UTF-8 `.tscn` and `.tres` headers. Supports quoted `res://` and file-relative paths with forward slashes. Spelling must match exactly on every OS. Repeated findings show the first line per file, target and status.
- With a UID, only the fallback path is checked. Godot may resolve an absent fallback by UID. Review `uid_fallback_absent` and `uid_only` in the editor. The scanner never resolves or validates UIDs.
- Excludes `.git`, `.godot` and `.import` directories. No script analysis, dynamic loads, binary resources, import checks or validation of scene bodies. Review paths before sharing a report.
- Unsupported declarations, links or junctions, nonregular files and projects without text scenes or resources stop the scan. Limits are 100,000 directory entries, 100,000 findings, 16 KiB per header line and 64 MiB of headers in total.

Run `python3 -B -m unittest discover -s tools/scene-doctor/tests -v` to reproduce the checks. With `godot4` or `godot` on PATH, Godot 4 loads the nested gradient, saves a second scene in a temporary copy and the scanner checks both. Verified on Windows with Godot 4.8.

### Проверка ссылок

Из корня репозитория выполни команды в PowerShell с Python 3.9 или новее. Для своего проекта укажи папку с `project.godot`. Флаг `--json` выдаёт отчёт в JSON. Утилита работает локально, читает файлы без изменений и не запускает проект.

```powershell
py -3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/good
py -3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/broken
```

Первый пример проходит с кодом **0**. Во втором две картинки используют одну отсутствующую текстуру. Отчёт один раз укажет строку 3 в `main.tscn` и путь `res://textures/stripe.tres`. Код **1** означает, что для ссылки без UID файл по указанному пути не нашёлся. Проверь и регистр букв.

Код **2** означает, что проверка прервалась или нужна сверка UID в редакторе. Он имеет приоритет над кодом 1. Утилита проверяет только запасной путь. Даже если его нет (`uid_fallback_absent` или `uid_only`), Godot может найти ресурс по UID.

Проверяются однострочные записи `[ext_resource]` в заголовках UTF-8 файлов `.tscn` и `.tres` с путями `res://` или относительно файла. Скрипты, динамические загрузки, бинарные ресурсы, импорт и содержимое узлов остаются вне проверки. Папки `.git`, `.godot` и `.import` пропускаются. Символические ссылки и точки соединения не поддерживаются. Лимиты составляют 100 000 записей каталогов, 100 000 результатов, 16 КиБ на строку и 64 МиБ на все заголовки. Перед отправкой отчёта проверь указанные в нём пути.
