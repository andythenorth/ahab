# Repository conventions

- Please keep `README.md` limited to building, running, testing and links to essential documentation. Put release notes in `CHANGELOG.md` and design decisions in `design-review/`.
- Use the current code and vocabulary as the source of truth; design-review material is evidence and rationale, not an alternative implementation.
- Put generated study outputs in `runs/`, never in `design-review/`. Retain only useful design rationale, references, representative comparison sheets and selected recipes. Update `design-review/retained-files.txt` when curating evidence. Do not commit full seed sweeps, per-heading exports, compositor layers or caches.

- All Ahab study imagery must be rasterised from actual Ahab geometry and shaders; never substitute generative image output. Assemble comparison sheets programmatically from native sprites.

- Read [naval design precepts](design-review/grammar/PRECEPTS.md) before changing generation or rendering; consult [audit and migration contracts](design-review/grammar/AUDIT.md). A failed quality rule is not a justification for suppressing it. Keep exceptions explicit, scoped and evidenced. Use the visual regression comparator alongside existing exact tests; uncalibrated minor differences require review.
- Run the independent [design quality checks](design-review/grammar/QUALITY.md) for affected families and retain unchecked findings as such. An owner-approval suppression requires actual owner approval; agents must not invent it. Never disable software integrity checks to pass a design review.

- For new hull geometry or hull-to-house contact studies, start with `python -m tools.hull_study --presets` and [the hull study harness](design-review/hull-study-harness.md). Extend the existing bounded options when demonstrated necessary; do not reinvent hull math or silently adapt approved frozen meshes.

## Required test selection

- New ship configurations, parameter sweeps or grammar changes: `make test` (design + validator controls), plus actual native Ahab design rasters for aesthetic approval. Routine design tests are semantic/invariant checks, not exhaustive historical raster comparisons.
- Changes to shared geometry construction, compression, projection/camera, composition machinery, shaders, decal machinery, rasterisation, layers or export: `make test-all` for substantial refactors. For a demonstrably local refactor, run `make test` and the affected machinery tests; state the exact selection and untested scope. If in doubt, run all. Never claim unchanged output from routine tests alone.
- Test or validator changes: `make test-checks` plus the affected design/machinery tests. Known-good cases must be accepted and known-bad cases rejected; no blanket tolerance or expectation changes. Preserve case and environment identity for historical goldens.
- Intentional visual changes: run `make test`, inspect native study rasters, and run affected machinery checks. Review any changed golden expectations against approved changes; do not suppress them indiscriminately.
- Assign every new test explicitly in `tests/suite_manifest.py`; shared tests can belong to both design and machinery. Keep test identities stable because they key historical raster references. Collection rejects unclassified tests, and the validation suite rejects stale entries. `make test-all` runs each collected test once.
- Keep the existing historical golden sets and pathological cases; do not invoke expensive full raster regressions for routine configuration changes. `TEST_ARGS`/`-k` subsets are diagnostics, not a full-suite pass. Report the actual suite(s) run and any blocked checks.

See [test policy](design-review/test-policy.md) for the modular contracts and examples.
