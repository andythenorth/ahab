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

## Composition vocabulary

- Consult [composition vocabulary](composition.md) and Studio Materials, Decals and Components before implementing new finishing or equipment. Prefer existing identifiers, permitted parameter variations and supported attachments. Select ship parts via components.get/find; mesh factories are internal geometry, not a competing public catalogue. Use the demonstration-only laboratory for controlled comparisons; never select a specimen as a production component.
- New material, decal, component geometry, production component or approved preset definitions require explicit owner approval. Explain the proposed identifier and appearance, why existing definitions/options cannot suffice, extension alternatives, broader uses and possible impact on existing designs. Do not introduce vessel-local equivalents to circumvent this policy.
- `make check-libraries` warns on additions, removals and definition changes; never silently update the baseline. Ordinary instances/parameter variations and laboratory scenes are not production expansion. Invalid definitions/references remain integrity errors. Initial extracted entries are proposals until reviewed; experimental use in R26 does not approve the baseline; preserve all existing test classifications and exact raster contracts.

- Wheelhouse-first composition is the current architectural direction: treat the selected hull as the environment, choose the wheelhouse within its constraints, then resolve supporting storeys and their deck/perimeter treatment downwards. Keep physical support relations and render ordering independent of planning order. A storey owns its deck; wings and navigation lights are composition-level attachments, not intrinsic wheelhouse features. Reuse existing rail, contact and occlusion machinery. The bounded R26 experiment is documented in [wheelhouse-first collier proof](design-review/collier-topdown.md); do not assume this mandates a universal traversal or unreviewed graph migration.

- Merchant wheelhouses: see [terminology and agent API](composition.md#merchant-wheelhouse-terminology-and-agent-api-0809). Select approved intrinsic presets; use `wing.merchant-panelled` with boolean `enabled` against the existing support box. Never narrow the deck or author a unique wing mesh to implement wing presence. The storey owns deck/rail finishing; the graph mounts lights on wings or the lower storey. Preserve reviewed replay.

- Merchant sidelights: use the shared paired placement planner with real native hit ownership; prefer the wing pair, then the supporting storey, then an existing eligible T-mast. Do not special-case LOA, move apertures, create new masts or independently choose a mount per heading. Inspect any P017 placement warning. See `composition.md`.

For new production funnel composition use `funnel.painted-steel` only (see `composition.md`). Old colour-named funnel library definitions have been removed. Low-level fixture replay is not selectable vocabulary. Fresh Studio and programmatic generation both use the canonical funnel material automatically. Do not create pigment variants for compile-time GRF recolouring.

Use the seven fixed materials in `composition.md`. Do not add colour, contrast or shading-style parameters. Reserve 40–47 for house roofs only; 162–169 are the experimental exclusive funnel range. Port light remains 183. Rails should provisionally derive their higher-contrast finish from the supporting wall; review this visually before generalising. Glazing is a decal.

For decals use the fixed pixel stencils in `src/composition/decals.py`. A decal is a single arrangement (including transparent cells), not a family, surface-wide pattern or fitting strategy. Selection, fitting, priority and repetition are separate application concerns. Common purple glazing uses 16–19 and receiving-face lighting; no arbitrary window colours. Preserve approved physical aperture layouts and cutouts when adapting an existing renderer. Apply intrinsic constraints against actual owned hits and support masks. Do not turn local projected fitting into a per-heading independent physical placement decision for paired navigation lights. Do not add decal reroll axes merely to find acceptable placements. See `composition.md`.

Navigation light decals: use the fixed 3×1 black–light–black housed stencil on a bridge wing or house; reject the whole footprint if blocked. Use the single coloured stencil only on an existing mast (normally a T-crossbar; existing inland foremast mounts retained). No one-sided housing or fabricated mast. Keep physical cross-heading ownership and report absent or occluded lights. Access doors support 1×2, 2×2, 1×3, 2×3; protect both 70 and 71 door pixels. Do not split an irregular projected opening into fake atlas panes.
