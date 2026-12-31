# Scene Doctor · planned

**Problem:** moved or renamed assets can leave stale external references. Aim initially at links explicitly written inside text-format Godot scenes and resources, not all dynamic loads.

**First deliverable:** a read-only scan of a supplied test project reporting the referring file and absent static resource path. Define handling for path-only and UID-based references before claiming support for both.

**Acceptance:** a small good fixture passes; a missing external resource in a separate negative fixture is reported once with the referring scene and path; unsupported dynamic expressions are documented rather than called broken. No implementation yet. [Roadmap](../ROADMAP.md)
