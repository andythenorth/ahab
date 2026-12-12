# Repository conventions

- Please keep `README.md` limited to building, running, testing and links to essential documentation. Put release notes in `CHANGELOG.md` and design decisions in `design-review/`.
- Use the current code and vocabulary as the source of truth; design-review material is evidence and rationale, not an alternative implementation.
- Put generated study outputs in `runs/`, never in `design-review/`. Retain only useful design rationale, references, representative comparison sheets and selected recipes. Update `design-review/retained-files.txt` when curating evidence. Do not commit full seed sweeps, per-heading exports, compositor layers or caches.

- All Ahab study imagery must be rasterised from actual Ahab geometry and shaders; never substitute generative image output. Assemble comparison sheets programmatically from native sprites.

- Read [naval design precepts](design-review/grammar/PRECEPTS.md) before changing generation or rendering; consult [audit and migration contracts](design-review/grammar/AUDIT.md). A failed quality rule is not a justification for suppressing it. Keep exceptions explicit, scoped and evidenced. Use the visual regression comparator alongside existing exact tests; uncalibrated minor differences require review.
- Run the independent [design quality checks](design-review/grammar/QUALITY.md) for affected families and retain unchecked findings as such. An owner-approval suppression requires actual owner approval; agents must not invent it. Never disable software integrity checks to pass a design review.
