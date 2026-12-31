# Performance Lab · development preview

Compare the same [synthetic Godot scene](../tools/performance-lab/demo/benchmark.gd) on one computer. It updates 4,096 integer positions per frame. **Headless wall-clock timings** include CPU work, scheduling and any deliberate delay. They say nothing about GPU cost or rendered FPS.

### Offline quick start · Запуск без сети

Use Python 3.9+ and Godot 4 (`godot4` or `godot` on PATH). From the repository root, run the baseline and an independent unchanged control under similar load. Then run the deliberately slower scene. On Windows, substitute `py -3` for `python3`. You can also pass `--godot` with the executable path to `run`.

Из корня репозитория запустите базовый замер, повтор без изменений и тест с задержкой. Нужны Python 3.9+ и Godot 4 в PATH (`godot4` или `godot`). В Windows подойдёт `py -3` вместо `python3`. Путь к движку можно указать через `run --godot`.

```sh
python3 tools/performance-lab/performance_lab.py run --output reports/base.json
python3 tools/performance-lab/performance_lab.py run --output reports/control.json
python3 tools/performance-lab/performance_lab.py compare reports/base.json reports/control.json --threshold 20
python3 tools/performance-lab/performance_lab.py run --inject-delay --output reports/slow.json
python3 tools/performance-lab/performance_lab.py compare reports/base.json reports/slow.json --threshold 20
```

### Reading results

- Each report defaults to three fresh processes (`--repeats` accepts 2–10), each limited to 30 seconds. `--fixed-fps 60` fixes the simulation step. The scene times consecutive frame starts with `Time.get_ticks_usec()`, discards 30 warm-up intervals and keeps 120 per process.
- JSON stores settings, environment, every interval in microseconds by run, and pooled statistics. The median and nearest-rank p95 cover all 360 default samples. Use fresh filenames. Existing reports are preserved. `compare` works without Godot.
- Exit **0** means success. Exit **1** means either time grew by more than the allowed percentage (default 20%). The last command should return **1** because `--inject-delay` requests a 5 ms sleep each frame. Actual sleep duration varies.
- Exit **2** indicates an error or incompatible reports. Changed engine version, OS family, architecture, display driver or test settings block comparison. The injected delay is shown separately. Reports contain no machine identifier, so use the same computer, power mode and background load. If the unchanged control fails, investigate noise and rerun before drawing conclusions.

### Как читать результат

Сцена без графики обновляет 4096 координат. По умолчанию запускаются три отдельных процесса Godot (`--repeats` от 2 до 10, до 30 секунд на процесс). Шаг симуляции фиксирован. После 30 интервалов прогрева сохраняются 120 реальных интервалов между кадрами в микросекундах на процесс. В JSON входят настройки, окружение, исходные замеры, общая медиана и 95-й перцентиль. Для каждого отчёта выберите новое имя. Для сравнения достаточно Python.

Код **0** означает успех. Код **1** означает, что медиана или 95-й перцентиль выросли больше чем на заданный процент. По умолчанию порог равен 20%. Последняя команда должна вернуть **1** из-за задержки 5 мс на кадр. Код **2** означает ошибку или несовпадение версии движка, ОС, архитектуры, видеодрайвера или условий теста.

Отчёт не содержит идентификатора компьютера. Повторяйте тест на одной машине с одинаковыми настройками питания и фоновой нагрузкой. Если контроль без изменений вышел за порог, сначала выясните причину разброса. Тест учитывает задержки планировщика и не оценивает GPU или FPS с графикой.

### Example run · Пример замера

Windows, Godot 4.8 stable, Python 3.13.2. Each row pools 3 × 120 samples. These values apply only to this run.

| Run / Замер | Median (µs) | p95 (µs) | 20% threshold / Порог 20% |
| --- | ---: | ---: | --- |
| Baseline / База | 748 | 878 | — |
| Unchanged / Без изменений | 741 | 876 | PASS (0) |
| Added delay / С задержкой | 6701.5 | 7297 | FAIL (1) |

[Roadmap](../ROADMAP.md) · [CLI tests](../tools/performance-lab/tests/test_performance_lab.py)
