# Performance Lab · planned

**Problem:** a one-off frame-time number is a poor basis for calling a change faster or slower.

**First deliverable:** repeat a deterministic fixture with fixed settings, discard warm-up samples, and save a structured report with engine version, sample count and frame-time distribution. CPU-only/headless counters and GPU/rendered measurements must be clearly distinguished.

**Acceptance:** a same-machine comparison reports median and tail latency across repeats, detects a deliberately slowed sample under a declared threshold, and warns when key environment settings differ. No universal FPS promises. No implementation yet. [Roadmap](../ROADMAP.md)
