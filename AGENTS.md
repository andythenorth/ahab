# Repository conventions

- Please keep `README.md` limited to building, running, testing and links to essential documentation. Put release notes in `CHANGELOG.md` and design decisions in `design-review/`.
- Use the current code and vocabulary as the source of truth; design-review material is evidence and rationale, not an alternative implementation.
- Put generated study outputs in `runs/`, never in `design-review/`. Retain only useful design rationale, references, representative comparison sheets and selected recipes. Update `design-review/retained-files.txt` when curating evidence. Do not commit full seed sweeps, per-heading exports, compositor layers or caches.

- All Ahab study imagery must be rasterised from actual Ahab geometry and shaders; never substitute generative image output. Assemble comparison sheets programmatically from native sprites.
