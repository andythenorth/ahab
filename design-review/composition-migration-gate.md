# Composition migration — next owner approval gate

## Scope and provenance

Base: supplied `ahab-0.8.04-recovery-candidate.zip` (SHA-256 `e9ce0348dfdf8405d1162e7f0acf95176f7eec1538de0b76332c1b7d97f30d9e`). The owner reported 186 routine tests passing in 12.61 seconds. That archive was based on the supplied 0.8.03. No later Git checkout was verified. No 0.6.x source was restored. The library baseline, production definitions, catalogue rasters, fixture files, test membership and test runner remain unchanged.

This round does **not** approve earlier library additions, register further production components or change aesthetic treatments. The design-system observations are logged separately below; they are not implementation instructions.

## Completed adoption without expansion

| Source | Existing library entry | Retained caller responsibilities |
|---|---|---|
| `barge_reviewed_decals.py` | `deck.brown` | Original roof masks, rim overpaint, parity and detailing |
| `barge_gen2_decals.py` | `deck.brown`, `window.steam-mail` | Plinth geometry and rim; original temporary illumination/timber buffer, pane treatment and blend |
| `collier_reviewed_base.py` | `house.white`, `deck.brown`, `deck.tan` | Existing per-stage shade arrays, foundation and service roof ownership, clearance, apertures |
| `collier_r26.py` | `house.white`, `house.ochre`, `house.timber` | Existing R26 lighting and C/D aperture fitter, door and glazing colours |
| `ropax_decals.py` | `deck.brown`, `deck.tan`, `deck.neutral`, `house.white` | Existing local lighting, deck style selection, eligible weather roofs, rail and opening ownership |
| `ropax_surfaces.py` | `house.white` | Hull surface and band masks, original local shade quantisation |

The library API is authoritative for applying these selected existing materials; no new parameter combinations or metadata changes were introduced. The common native rectangle fitting machinery is already shared by several freight and collier painters, but their application masks and paints are not assumed equivalent. Deferred freight R101/R102/R107 and RoPax aperture extraction should be reviewed as their actual final production operations, not isolated early-pass approximations.

The exact comparison is reproducible using `python -m tools.composition_migration_probe OUTPUT.json` on this tree and the recovery base (copy the probe script to the base or execute it with that tree on `PYTHONPATH`). The retained comparison JSON records five cases, all eight headings, and both indexed pixel and palette digests. This is not exhaustive across all seeds or variants.

## Gate A — already implemented but not yet owner-reviewed

The advisory baseline dates from the initial 0.6.64 inventory. It was never owner-approved. `make check-libraries` currently reports:

| Pending identifier(s) | Review decision |
|---|---|
| `wheelhouse.gcv-white-112` | Fixed 112px-GCV-derived white bridge (7.54 × 10.44 × 5.60 native units), red roof, fitted panes. Does not bundle wings, navigation lights or mast. |
| `wheelhouse.mail-timber-80` | Fixed mail-packet-derived timber-like bridge (6.10 × 8.05 × 3.01); C1/C2 equivalent for this role. Does not bundle mast or other equipment. |
| `mast.collier-t-solid` | R23 solid T mast, five production height presets (5.4, 6.7, 9.5, 11.8, 13.0), with optional foot and independently owned layer. |
| `window.gcv-fitted` | Native separated panes, at most four columns, optional second row from height 4.1. Unlike `window.native-rectangle`, it owns the GCV-specific column fitting and paint. |
| `funnel.{black,buff,generic,ochre,red}` and `funnel-rounded.{black,buff,generic,ochre,red}` | Ten existing definitions changed their palette metadata to reflect P026 reserved current funnel livery (180, 181, 182, 184). The existing names are legacy shader-profile names, not reliable current pigment descriptions. No livery or naming change is proposed in this round. |

The other entries in the initial inventory are also not independently owner-reviewed. Approval of existing production geometry is not automatically approval of its reuse vocabulary, identifier, scope or presentation. The current two wheelhouse definitions explicitly exclude additional attachments; the observed need for more fully finished components remains a separate design decision. Do not silently mark the entire baseline reviewed merely because the routine suite passes. Review the current catalogues and choose the entries/metadata to accept; unresolved changes remain warnings.

## Gate B — next proposed extraction, not registered

The following identifiers are suggestions only. No entries, presets, standalone substitutes or new production geometry have been introduced. The reference atlas shows complete current vessels in context. It does not assert that isolated component renders are finished or approved. Replay using `python -m tools.review_composition_candidates`; the output includes the actual source recipes and equipment records.

### B1 — `wheelhouse.collier-r26`

Extract a discrete collection of current reviewed collier wheelhouses rather than a continuously scaled generic wheelhouse. Select a small set of complete existing combinations of geometry, paint, aperture mode and roof treatment, not the Cartesian product of their parameters. The four reference examples are evidence, not automatically approved presets:

| LOA | Seed / ordinal | Wall finish | R26 glazing mode | Roof | Native envelope (L × B × H) |
|---|---|---|---|---|---|
| 80 | 42 / 0 | White | D | Tonal rich | 7.34 × 10.05 × 4.20 |
| 96 | 42 / 0 | Timber | D | Tonal grey | 8.34 × 12.37 × 4.55 |
| 112 | 42 / 0 | Timber | C | Tonal rich | 9.14 × 13.82 × 5.95 |
| 128 | 42 / 0 | White | C | Tonal rich | 10.19 × 12.80 × 5.60 |

Current geometry: reviewed collier storage and authoritative `house_graph` parts. Finish order: `collier_reviewed_decals.paint_faces` (R22 chain), `collier_r23.roof_paint`, `collier_r25.paint`, `collier_r26.paint`. R26 restores its face-owned wall finish before applying the projected pane/door fit; the side-end door can fall back to a single fit in D mode. R23 roof tonal/perimeter treatment differs from the existing red flat GCV roof. Navigation lights and stairs depend on real wing or lower-house faces; do not bake them into unrelated bridge glazing. R23 roof equipment has footprint and layer constraints and may be attached separately using existing components/options. A standalone bridge should show the reviewed roof and complete wall finish; disclose any dependency that requires a supported assembly.

**Why existing entries are insufficient:** GCV fitted windows do not reproduce R26 C/D fitting or doors, and mail glazing does not reproduce them either. Materials alone do not provide the R23 tonal roof and R26 finish. Extending GCV with all collier rules would turn it into a family dispatch instead of a reusable component. Candidate shared decal identifier `window.bridge-fitted-door` and material identifier `roof.tonal-perimeter` are optional extraction proposals, only if exact audited separation demonstrates distinct reusable operations. Their actual eligible parameters must be reviewed; do not register them merely to fulfil a dependency diagram.

**Potential reuse:** steam freight, tanker and other conventional bridges where footprint, landing, wings and support fit. **Impact:** no default ship selection or aesthetic change; require exact original graph replay and native eight-heading comparisons for each accepted variant, including unchanged separate roof/gear overlays. Request owner approval of the candidate scope before adding any component/decal/material identifier or preset.

### B2 — `wheelhouse.barge-period`

Extract a composite bridge from actual Gen 2 reviewed barge accommodation. It has a distinct wheelhouse body and separate green-finished roof, with attachment to a plinth or cabin via the authoritative graph. 64px reference: body 7.84 × 8.60 × 4.76, roof 8.00 × 9.00 × 0.61. 80px reference: body 4.84 × 10.00 × 4.56, roof 5.00 × 10.40 × 0.61. Both use existing reviewed hulls; neither shape is automatically rescaled for other hulls.

The real finish runs `barge_reviewed_decals.paint` then `barge_gen2_decals.period_structure` and the mail-derived timber treatment; glazing can survive the final blend, trim is role-specific and the separate roof changes red indices to green. Preserve exact role ownership and the pre-paint illumination buffer. Existing `window.steam-mail` is now used for that constituent pass, but it is insufficient on its own: the barge painter retains its own glazing, timber door, trim, roof and navigation policy. A finished composite must include its own roof and appropriate fitting details and declare placement constraints. Avoid moving cabin, hold or hull detailing into the bridge recipe.

**Potential reuse:** inland motor and steam barges, small working craft with matching beam/proportions. **Impact:** no unreviewed substitution; demonstrate complete body/roof graph replay. Investigate whether the green-roof treatment is a reusable material or a legitimate specialist operation before requesting a separate definition. Approve discrete reference variants rather than a general scale generator.

### B3 — mast and gear extraction (following wheelhouses)

| Proposed ID | Existing source and behaviour | Why not reuse the solid R23 T mast | Required scope |
|---|---|---|---|
| `mast.signal-stroke` | Mail-packet independent roof signal mast (`mail_packet.equipment`, `equipment_attachments.mast_attachment`); one projected, depth-tested line with roof-relative support. | R23 is a meshed shaft/crossbar/head with distinct role ramps and optional foot. | Discrete actual source lengths/thickness/colour, preserve independent roof plan motion and layer toggle. Consider one parameterised stroke rather than several family-named entries. |
| `mast.freight-derrick-t` | `freight_layout.arrangements`: line shaft and crossbar plus mesh step/winch and hold-serving booms; graph-owned cargo reservation. | R23 roof T mast is not cargo-serving and its foot/crossbar are solids. | Parameterised hold targets and existing height/reach constraints; separate mount and gear/mast ownership. Retain attachments before layer filtering and actual target clearance. |
| `gear.reefer-paired-post` | `freight_layout.arrangements`: paired feet/posts, crosshead, central winch and individual boom lines. | A single T mast cannot describe two separate posts and paired holds; the component is H/gantry-like cargo gear, not a navigation mast. | Preserve native support, physical spacing, both target booms and gear layer. Use actual frozen/current arrangement as reference. |

The generic `deck_gear.make` plain/T stroke generation and GCV's derrick geometry are related but do not use identical attachment, height or colouring rules. `steam_working.trawl_equipment` uses actual triangulated beams and rigging on a different native-coordinate origin; trawler gallows are independent side gear, not H-shaped cargo masts. These remain specialist until compatible contracts are verified. Never select a generic stroke in place of a reviewed solid by visual similarity alone.

**Broader use:** liner/reefer, mail, GCV or other compatible cargo compositions. **Impact:** existing hold/gear graph and overlay contracts must remain authoritative. Parameterising a common assembly is preferable to registering every height/boom count. No approval is sought for new shapes or extra equipment. An explicit new component/preset approval and an output-preserving adapter are needed before production integration; the current `Component` interface supports only fixed wheelhouse and mast operations, so any cargo-equipment extension should be small and justified by actual assembly needs.

## Separate observations backlog (owner, not implementation instructions)

- OBS-01 CSS drift between libraries and generator.
- OBS-02 Reduce default visible headings to two or four, denser atlas layout.
- OBS-03 Fully finished production components should be depicted fully finished.
- OBS-04 Legacy/developmental terminology (e.g. red funnels labelled ochre).
- OBS-05 Excessively specific decal definitions may expose implementation history.

No CSS, catalogue layout, naming, or component-presentation changes in this round. Keep these independent of the extraction approvals. Do not consolidate definitions on the basis of names or visible similarity without review.

## Verification results

- `make test JOBS=0`: 186 passed, 120 deselected, 286.69s. Serial fallback in this environment; not a comparison to the owner's eight-worker run.
- Affected suites: `python -m pytest -q tests/test_composition.py tests/test_collier_r26.py tests/test_0636_barge.py tests/test_0634_ropax.py tests/test_barge_graph_authority.py`: 18 passed, 113 subtests passed. Includes approved historical barge, R26 collier and RoPax references.
- 40 fresh before/after native indexed rasters (five recipes, eight headings) and all corresponding palette hashes are identical.
- Independent `tools.check_design` render audit: 59 pass, 36 unchecked, no failures. No suppressions.
- All 3,536 base files retained; six production modules changed. Baseline, catalogue definitions and previews, fixtures, test suite manifest and Makefile byte-identical.
- Advisory expansion output unchanged byte-for-byte.
- Full suite not rerun for this local refactor; known missing historical mesh fixture remains unresolved. Parallel timing unverified, Git HEAD not verified.

See `composition-migration-verification.json` for exact case identities, digests and audit findings, and `composition-candidates.png` for the genuine production reference atlas.
