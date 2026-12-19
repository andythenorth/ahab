# R26 wheelhouse experiment and global navigation — 0.8.06 candidate

Base: `ahab-0.8.05-r26-reference-study.zip`, itself based on `ahab-0.8.05-composition-candidate.zip` and the owner's known-good 0.8.03. This delivery uses the existing R26 extraction, not the obsolete 0.6.x composition archives or speculative wheelhouse families. Only the reviewed R26 collier composer (80–128px) activates the experimental family; legacy and other vessel grammars remain unchanged.

## Architecture

- `materials` exposes the existing tonal roof treatment and its legacy grey counterpart; the established wall materials are consumed as before.
- `decals` exposes native fitted glazing and side doors as one executable fitting operation (`window.fitted-wheelhouse-access`), not a separate entry per count or heading.
- `mesh_geometry` exposes six reviewed enclosures, one solid T mast with five existing height presets, one compass and one vent. Meshes own no palette; previews use neutral shared materials. The roof-fitting clearance uses actual instantiated mesh bounds.
- `components.get('wheelhouse.r26-reference')` exposes a single experimental assembly with 18 existing resolved configurations. Normal reviewed collier generation selects from that closed set, validates the canonical dimensions, retains the original reviewed mount endpoint representation and substitutes the part in the authoritative graph. No Cartesian product of style choices or new dimensions is introduced. Original ship-specific wing/rail/light/support/cargo machinery remains in the collier adapter and painter paths.
- `make check-libraries` now also detects mesh membership and checks component mesh references. Baseline is unchanged; candidate definitions and inherited warnings remain advisory.
- One global nav is inserted at the top of all 12 served HTML pages. Native anchor appearance, sticky top, opaque browser Canvas background and an HR; no wider CSS redesign. New `/meshes` page and cross-references use the existing catalogue mechanism.

## Decisions and outstanding work

The owner specified globally unique red roof indices for compile-time GRF recolouring, not a procedural colour input. This candidate removes any independent roof-colour choice from the component-facing preset API, but preserves inherited red/grey appearances and palette indices. No new reservation has been made. Reserving a ramp globally and changing the legacy roof palette require separate palette ownership evidence and an intentional visual regression review; the existing funnel reservation must remain isolated. No production baseline approval is implied by experimental use. No expansion to other ship families or extraction of wings or nav-light positioning. No changes to the five earlier catalogue observations beyond the requested global navigation. The 202 isolated previews and 16 application images were regenerated through the Ahab renderer; the original unaffected barge SW application preview was retained after detecting an environment-dependent regenerated pixel difference.

## Reproduction

From this tree with unmodified 0.8.05 composition candidate unpacked separately:

```sh
python -m tools.study_r26_reference --stock /path/to/stock/ahab --output runs/r26-reference --jobs 4
python -m tools.check_design --case 2:bulker:80 --case 2:bulker:96 --case 2:bulker:112 --case 2:bulker:128 --seed 42 --render --output runs/r26-quality.json
make composition-previews
make test
```

The study compares actual normal generated recipes (not an opt-in render substitution) against the original production recipes. The existing comparison and quality files record native evidence. Original historical fixtures are retained without updates. No generated runs/caches are included in the delivery ZIP.

## Verification

- All 104 before/after native indexed rasters and palette hashes match unmodified 0.8.05, covering 13 recipes and all eight headings. Final candidate replay against the same stock evidence also matches 104/104.
- Normal graph selections tested across 120 seeded arrangement slots; exact idempotent substitution, all six shapes and all 18 inherited configurations, correct ownership links.
- 13 focused tests and seven subtests passed (composition, R26 reference, historical approved R26 raster fixture and global navigation). Following final clearance ownership adjustment, five focused tests passed and the 104-view replay remained exact.
- Independent rendered quality audit: 76 pass, 16 unchecked, zero fail, no suppressions. Not comprehensive certification.
- HTTP: all 12 pages, five catalogue APIs and 218 unique PNGs responded successfully; nav contains all route links. Chromium live interaction attempt failed with `net::ERR_BLOCKED_BY_ADMINISTRATOR` before page load. Actual sticky behaviour and browser interactivity remain unverified in this environment.
- `pytest-xdist` is absent from this environment; `make test JOBS=0` uses the existing serial fallback, not a repository test infrastructure change. Full-suite testing and parallel benchmarking remain outstanding.
- Routine `make test JOBS=0`: **188 passed, 121 deselected** in 341.89s (serial Linux verification with competing verification processes). The final local fitting-clearance adjustment occurred during the run; its targeted tests and full 104-view replay passed afterward.
- Additional R20, linked production, hold shader and packaged-runtime checks: eight tests passed, 126 subtests passed, eight historical raster subtests failed (four each in `CollierR20.test_reference_pixels` and `LinkedProduction.test_native_targets`, SE headings at 96/112px). Reproduced exactly on unmodified 0.8.05 composition candidate: identical eight actual/expected digest pairs, no new failures demonstrated. Linux x86_64 Python 3.13.5, NumPy 2.3.5, Pillow 12.3.0 differs from the recorded macOS baseline profile. No fixture edits or tolerance changes. The historical discrepancies remain unresolved; this is not full-suite sign-off.
- All 3,552 original files retained. Frozen hulls, historical test fixtures, palette ACT, reviewed membership baseline and Makefile are byte-identical to the supplied study archive.
