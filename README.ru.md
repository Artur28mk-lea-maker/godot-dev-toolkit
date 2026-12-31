# Godot Dev Toolkit

[English](README.md) · [Дорожная карта и критерии готовности](ROADMAP.md)

У набора две работающие утилиты. У них разные задачи, обе работают локально, без платных сервисов.

**1. Coop Tester: не выдаёт ли кооператив второй стартовый предмет при переподключении?** Один процесс играет роль хоста, ещё три подключаются к нему по localhost. Один клиент выходит и запускается заново с тем же игровым именем. Тестер сравнивает состояние хоста и остальных игроков, печатает `PASS` или `FAIL` и закрывает свои процессы.

Открой терминал в папке репозитория. Установи Python 3.9 или новее и [Godot 4](https://godotengine.org/download/). Пример для Windows PowerShell с явно указанным путём к движку:

```powershell
py -3 tools/coop_tester/coop_tester.py --godot "C:\Godot\Godot_console.exe" --players 4
```

- `--inject-duplicate` специально включает баг в **демосцене**. Должен появиться **FAIL**: у p1 было 1, стало 2.
- `--report coop-report.json` записывает события в новый файл. Программа его никуда не отправляет.
- Свой проект подключается через [отдельный тестовый сценарий](docs/adapter.md). Тестер не умеет сам угадать, где игра хранит предметы. [Полная инструкция](tools/coop_tester/README.md).

**2. Save Inspector: поменялась ли структура сохранения?** Для просмотра и сравнения двух JSON-файлов Godot не нужен, достаточно Python. Исходные файлы не меняются. Для проверки на готовом примере:

```powershell
py -3 tools/save-inspector/save_inspector.py diff tools/save-inspector/examples/save-v1.json tools/save-inspector/examples/save-v2.json --version-key schema_version
```

Появилась контрольная точка, а тип поля щитов поменялся с числа на строку. Обычные изменения значений с тем же типом программа намеренно не выводит. Рабочая предварительная версия; не гарантирует, что игра сможет загрузить сейв. [Инструкция на русском](tools/save-inspector/README.ru.md).

На Linux/macOS вместо `py -3` используй `python3`. Для проверки обеих программ со всеми интеграционными тестами: `python3 scripts/test_all.py --require-engine`, Godot 4 должен быть в PATH. Обе программы проверены на Linux. Windows/macOS пока не проверялись.

[Localization Checker](docs/localization-checker.md), [Scene Doctor](docs/scene-doctor.md) и [Performance Lab](docs/performance-lab.md) **пока в планах**. Ни исходники настоящей игры, ни личные сохранения в репозиторий не входят.
