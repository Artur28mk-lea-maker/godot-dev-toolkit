# Save Inspector · development preview

**Problem:** after updating a game, a field that used to be a number might be read as a string. The tool locates changed paths and types without printing ordinary field values.

**Working:** inspect one local UTF-8 JSON document; compare two with optional top-level schema version; choose a human-readable or JSON report; limit printed rows without silently treating truncated output as a pass. It does not edit the inputs or try to load binary saves.

[English guide and limits](../tools/save-inspector/README.md) · [Инструкция на русском](../tools/save-inspector/README.ru.md) · [before fixture](../tools/save-inspector/examples/save-v1.json) · [after fixture](../tools/save-inspector/examples/save-v2.json)

**Acceptance evidence:** the supplied diff detects two added field paths and one type change, read-only checks keep original bytes and timestamps, malformed and out-of-budget input returns an explicit error, and an optional real Godot test reads a temporary save written through FileAccess.

**Not yet verified:** external adoption, another OS, or actual migration success. A matching structure doesn't establish game compatibility. Proposed next step: a second documented JSON format, with permission to use a synthetic fixture modeled on it. [Roadmap](../ROADMAP.md)
