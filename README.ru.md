# Godot Dev Toolkit

[Демонстрация реального теста (GIF)](docs/brand/coop-demo.gif) · [English](README.md) · [Дорожная карта и критерии готовности](ROADMAP.md)

Шесть инструментов для разработчиков Godot. Работают локально, без дополнительных пакетов Python и платных сервисов.

**[Скачать ZIP плагина v0.2.0](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/raw/main/docs/downloads/Godot-Dev-Toolkit-Editor-0.2.0.zip)** · [Установка](docs/editor-addon.md#установка) · [Сообщить об ошибке](https://github.com/Artur28mk-lea-maker/godot-dev-toolkit/issues/new)

Готовый установочный ZIP хранится в `docs/downloads/`, это не автоматический архив исходников GitHub.

**Coop Tester теперь в редакторе.** В меню **Проект → Инструменты → Coop Tester: Reconnect Lab…** запусти хост и 1–3 клиента, переподключи игрока и проверь состояние. Встроенное демо показывает и норму, и намеренный баг с двойной выдачей предмета. Для своей игры нужна сцена-адаптер. В ZIP также есть проверки сцен и таблиц переводов. Нужен Python 3.9+ в PATH.

**1. Coop Tester: не выдаёт ли кооператив второй стартовый предмет при переподключении?** Один процесс играет роль хоста, ещё три подключаются к нему по localhost. Один клиент выходит и запускается заново с тем же игровым именем. Тестер сравнивает состояние хоста и остальных игроков, печатает `PASS` или `FAIL` и закрывает свои процессы.

Открой терминал в папке репозитория. Установи Python 3.9 или новее и [Godot 4](https://godotengine.org/download/). Пример для Windows PowerShell с явно указанным путём к движку:

```powershell
py -3 tools/coop_tester/coop_tester.py --godot "C:\Godot\Godot_console.exe" --players 4
```

- `--inject-duplicate` специально включает баг в **демосцене**. Должен появиться **FAIL**: у p1 было 1, стало 2.
- `--startup-timeout 90 --timeout 30` даёт по 90 секунд на каждый из трёх этапов запуска и 30 секунд суммарно на остальные действия. Если нужен конкретный порт, укажи `--port 38080`.
- `--redact` убирает значения и сетевые идентификаторы из отчёта. Проверь пути полей перед публикацией.
- `--report coop-report.json` записывает события в новый файл. Программа его никуда не отправляет.
- Свой проект подключается через [отдельный тестовый сценарий](docs/adapter.md). Тестер не умеет сам угадать, где игра хранит предметы. [Полная инструкция](tools/coop_tester/README.md).

**2. Save Inspector: поменялась ли структура сохранения?** Для просмотра и сравнения двух JSON-файлов Godot не нужен, достаточно Python. Исходные файлы не меняются. Для проверки на готовом примере:

```powershell
py -3 tools/save-inspector/save_inspector.py diff tools/save-inspector/examples/save-v1.json tools/save-inspector/examples/save-v2.json --version-key schema_version
```

Появилась контрольная точка, а тип поля щитов поменялся с числа на строку. Для сравнения отдельных значений укажи `--watch /путь/к/полю`. Доступна проверка вложенного JSON и контрольной суммы SHA-256. Загрузку сохранения проверяй отдельно в движке. [Инструкция на русском](tools/save-inspector/README.ru.md).

**3. [Localization Checker](docs/localization-checker.md)** проверяет переводы в CSV, находит пустые строки, повторяющиеся ключи и подмену переменных.

**4. [Scene Doctor](docs/scene-doctor.md)** находит отсутствующие файлы в статических ссылках из `.tscn` и `.tres`. Показывает путь и строку объявления.

**5. [Performance Lab](docs/performance-lab.md)** запускает тестовую сцену без графики. Сравнивает медиану и 95-й перцентиль, учитывает прогрев и проверяет совместимость замеров.

```powershell
py -3 tools/localization-checker/localization_checker.py tools/localization-checker/examples/fixed.csv
py -3 tools/scene-doctor/scene_doctor.py tools/scene-doctor/examples/good
py -3 tools/performance-lab/performance_lab.py run --output reports/base.json
py -3 tools/performance-lab/performance_lab.py run --inject-delay --output reports/slow.json
py -3 tools/performance-lab/performance_lab.py compare reports/base.json reports/slow.json --threshold 20
```

Последняя команда должна выдать FAIL из-за искусственной задержки. Во всех этих утилитах есть примеры с намеренными ошибками.

**6. [Bug Replay](docs/bug-replay.md)** сохраняет последние 60 секунд разрешённых игровых действий и очищенных событий журнала Godot. В тестовой сцене можно независимо воспроизвести известную ошибку. Для самой игры требуется подключение, а произвольные и сетевые сессии пока не воспроизводятся.

```powershell
py -3 tools/bug-replay/run.py capture bug.json
py -3 tools/bug-replay/run.py preview bug.json
py -3 tools/bug-replay/run.py replay bug.json
```

Нужны Python 3.10+ и совместимый Godot (проверен 4.8). Отчёт сохраняется локально, без автоматической отправки.

Все тесты запускаются командой `py -3 scripts/test_all.py --require-engine`. Нужен Godot 4 в PATH. На Linux и macOS вместо `py -3` используй `python3`. Первые пять инструментов проверены в Windows с Python 3.13 и Godot 4.8. Все шесть проверены в Linux с Python 3.12 и Godot 4.8. Bug Replay и исправление Unicode в Scene Doctor ещё не проверялись в Windows; на macOS проверок не было. В репозитории только вымышленные тестовые данные.
