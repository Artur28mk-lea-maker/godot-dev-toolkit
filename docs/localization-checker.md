# Localization Checker · development preview

[По-русски](#по-русски) · [Broken CSV](../tools/localization-checker/examples/broken.csv) · [Fixed CSV](../tools/localization-checker/examples/fixed.csv) · [Roadmap](../ROADMAP.md)

Check a translation CSV offline before importing it. Run from the repository root with Python 3.9+ and its standard library. On Windows use `py -3` in place of `python3`.

```sh
python3 tools/localization-checker/localization_checker.py tools/localization-checker/examples/broken.csv
python3 tools/localization-checker/localization_checker.py tools/localization-checker/examples/fixed.csv
```

The first command exits **1** with three findings. The corrected sample exits **0** with `PASS: 0 findings`. Invalid arguments, unreadable files and malformed input exit **2**.

```text
line 2: key 'HELLO', locale ru: expected ['{player}'] from en, found ['{name}']
line 3: key 'SHOP', locale kk: missing text
line 5: duplicate key 'SHOP' (first on line 3)
FAIL: 3 findings
```

### Input and limits

- Use a UTF-8 file, optionally with a BOM. Separate columns with commas. Quote fields containing commas or newlines and double embedded quotes. Every record needs the same number of fields. Include a trailing comma for a missing final translation.
- Start with a key label and 2–128 unique locale labels, e.g. `keys,en,ru,kk`. Locale labels match `[A-Za-z][A-Za-z0-9_@-]*`. Use at least one data row with a nonblank key. Keys and locale labels are case-sensitive.
- The first locale is the reference. Append `--base ru` to choose Russian. Empty or whitespace-only cells count as missing, including the reference. A blank reference skips placeholder comparison for its row.
- The checker compares occurrences of `{name}` matching `\{[A-Za-z_][A-Za-z_0-9]*\}`. Reordering is fine. It does not interpret brace escaping, positional or printf formats, plurals, context columns or locale validity. Check translation quality separately.
- One regular file up to 1 MiB, up to 131,072 characters per cell. Reports show the first 50 findings, up to 1,024 characters each. All findings count. Line numbers refer to the start of each record. Files stay unchanged. Review keys and placeholder names before sharing reports.

### Verification

```sh
python3 -B -m unittest discover -s tools/localization-checker/tests -v
```

With a Godot 4 editor named `godot4` or `godot` on PATH, the optional test imports a temporary copy of the fixed CSV and reads all nine messages from the three generated translation resources. Verified on Windows with Godot 4.8 and Python 3.13.2.

## По-русски

Запустите две команды в начале страницы из корня репозитория. Нужен Python 3.9+ без дополнительных пакетов. В Windows замените `python3` на `py -3`. Утилита работает локально и только читает исходный файл.

В `broken.csv` русский перевод `HELLO` содержит `{name}` вместо `{player}`, у `SHOP` пропущен казахский перевод и повторяется сам ключ. Код выхода **1** означает, что найдены замечания. Исправленный `fixed.csv` проходит с кодом **0**. Ошибки аргументов, чтения и формата дают код **2**.

- Формат — CSV в UTF-8 с необязательной меткой BOM. После названия столбца ключей укажите от 2 до 128 уникальных языковых меток, например `keys,en,ru,kk`. Регистр важен. В каждой записи должно быть одинаковое число полей. Значения с запятыми и переносами строк заключайте в двойные кавычки, внутренние кавычки удваивайте.
- Первый язык служит образцом. Чтобы сверять с русским, добавьте `--base ru`. Пустые строки перевода и поля из пробелов считаются пропусками. При пустом образце подстановки в этой записи не сравниваются.
- Учитываются имена вида `{player}` с латинскими буквами, цифрами и подчёркиваниями, а также число повторов. Имя нельзя начинать с цифры. Порядок подстановок свободный. Качество перевода, коды языков, экранирование скобок, числовые подстановки, printf, контексты и формы множественного числа утилита не проверяет.
- Лимиты — 1 МиБ на файл и 131 072 символа на поле. В отчёте видны первые 50 замечаний до 1024 символов каждое и их общее число. Номер строки указывает начало записи. Перед публикацией проверьте ключи и имена подстановок в отчёте.
