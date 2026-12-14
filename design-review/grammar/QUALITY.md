# Design quality checks (initial implementation)

Independent offline entry point. Ordinary Studio generation remains unchanged; this avoids new runtime cost and prevents uncalibrated or incomplete validators from blocking existing previews. The design quality tool defaults to `warn`, not `off`. It does not mutate a recipe, mesh, seeded selection or shader output. It is not a comprehensive compliance test.

```sh
python -m tools.check_design --case 2:gcv:80 --case 2:trawler:96 --case 3:ropax:80 --render --output runs/quality.json
python -m tools.check_design --case 3:ropax:80 --render --validation strict --output runs/quality-strict.json
python -m unittest tests.test_design_quality tests.test_rail_ownership tests.test_compare_visual
```

`--render` enables the RoPax semantic adapter and, for conventional recipes that already select the shared contact shader, the contact-pass evidence adapter. For conventional parts, the vertical axis check covers cylinder extrusions; for steam working craft it examines actual stack mesh vertices, not merely a recipe flag. Arbitrary sweeps, legacy fishing and hover paths have no axis adapter yet. RoPax bridge fitting uses its existing native face-on defect evidence; lights check edge adjacency to known bridge glazing in the pre-equipment house layer only. Door clearance, pair count, full aperture dimensions, contact shadow completeness/radius, exact support ownership, roof eligibility, and the other precepts are not certified. Occluded/absent lights, missing evidence, arbitrary unsupported geometry and unchecked precepts are explicitly marked as such. `strict` blocks only implemented hard failures; it is not a complete certification. Software integrity checks remain independent.

## Exceptions

The initial checks were `P007.axis`, `P007.contact_surface`, `P007.contact_darkening`, `P008.bridge_fit`, `P017.window_clearance`. P007 and P017 have no established exception to these tested requirements; suppression requires explicit owner approval. P008 is advisory; reviewed evidence can justify a scoped exception. Lack of space can justify omitting a navigation light (P017), not placing it adjacent to a window. In strict mode an unchecked finding remains unchecked; absence of evidence is not a reason to suppress.

Supply `--suppress path.json` only for one case/ordinal, with each entry having check, reason, authorization (`owner-approval` or, where permitted, `reviewed-exception`), and a real reference. The checker validates the policy and presence of a reference, not the authenticity of external approval. An agent must not invent the approval. Suppressions are scoped to the invocation, reported along with original status, and cannot persist into recipes. `--validation off` explicitly skips design checks; does not alter any rendering function. No suppression has been adopted for production.

## First smoke result

Seed 19 ordinal 0: 80px Gen 2 GCV and 96px Gen 2 trawler pass their implemented axis checks. 80px Gen 3 RoPax bridge fit checks pass, but navigation lights abut known bridge glazing in six headings (NE, N, E, SW, S, W). This is an existing rule violation and has not been suppressed or corrected in this output-preserving migration. No coverage claim for all vessel types or all 35 precepts.

## 0.6.57 contact checks

The visual comparator reports baseline-relative changes using actual final funnel-contact overlays. Separately, the offline quality audit can request actual before/after contact-pass evidence from the renderer via the private `_audit_design` flag (normal generation does not compute it). `P007.contact_surface` fails for changed pixels outside unprotected visible horizontal structure faces. `P007.contact_darkening` warns when any changed pixel lightens or none darkens, based on linear luminance of the indexed palette colours. No visible edits, unsupported paths and inactive shader options are unchecked; the experimental plinth mode is not certified. These checks do not guarantee the shadow exists, is of the required thickness or reaches only the correct physical support. Both checks require owner approval for suppression. No suppression was applied.

Seed 19 ordinal 0: the 96px Gen 2 collier passes both new checks in eight headings. The ordinary 80px Gen 2 GCV is unchecked for both contact checks because it does not select the shared contact pass. Do not activate it solely to pass validation. The controlled GCV calibration explicitly selects that pass and is not an unchanged Studio production recipe.


## 0.6.59 navigation evidence and backing

The offline RoPax adapter now captures actual aperture masks at the painting calls (including door frames, hull openings and replacement bridge panes) and light/backing positions returned by the production painter. It inspects the final raster, excluding equipment-occluded pixels. `P017.window_clearance` retains its historical identifier but now tests known window and door apertures; `P017.backing` fails for a visible Gen 3 light lacking a dark side pixel; `P017.backing_clearance` fails for backing pixels clipping or edge-abutting known apertures. Double backing is reported, not required. All use four-connected edge clearance. All require explicit owner approval to suppress. Unknown/occluded lights are unchecked, not passed. This is a partial adapter (RoPax only); it does not certify pair uniqueness or coverage, or every aperture on all rendering paths. Normal Studio generation does not request this evidence.

The original RoPax painter remains active pending review of the separate reserved-light-bay study. Existing violations are not suppressed.

## 0.6.60 — Navigation activation

The approved RoPax placement is active; the 0.6.59 baseline violation described above is historical. The P017 checker remains independent and opt-in. An absent or occluded light remains unchecked; do not silently claim compliance. Individual anchor refinements are allowed without routine prompting, provided P017 remains satisfied; material visual departures or precept exceptions require review.


## 0.6.62 — GCV contact activation

The previous inactive GCV contact finding is historical for the reviewed `gcv_g2` production composer. The owner-approved deep contact-only mode is now selected there; all eight approved reference recipes are tested against study raster hashes and existing contact evidence. No edit/no evidence is still unchecked, and the audit does not establish radius or completeness. Other freight families retain their own policies. No exceptions or suppressions added.

## 0.6.63 — Rail ownership correction

P023: a projected visibility hole caused by a funnel is not a physical descending deck edge. The approved correction is active in the Gen 2 tanker and freight-layout painters. Reference fixtures distinguish ten owner-reviewed recipes from ten extended same-policy cases; native raster hashes freeze both sets. Projection uncertainty retains the legacy rim and is not evidence of compliance. The unit contracts cover interior funnel holes, genuine perimeter contacts and insufficient/non-affine roof projection. No new blanket P023 validator or suppression.

## 0.6.65 — P026 palette evidence

`--render` now audits conventional named funnel cylinders and RoPax stack roles with explicit component IDs and all three equipment masks. The audit requires all canonical heading records with supported evidence and combines their observed palette indices. `P026.chromatic_isolation` fails if an index with non-neutral RGB is used by both a visible funnel and another visible component across the same recipe's sampled headings. With no chromatic funnel pixels, unsupported layers or no visible funnel, it is unchecked. `P026.neutral_isolation` is always unchecked until neutral caps, body and bands have independent semantic evidence; observed shared neutral indices are reported, not silently excepted. Owner approval is required for any suppression of a failing implemented P026 check. Existing production outputs are not changed by validation. This is not catalogue-wide palette reservation or full P026 certification.

Example: `python -m tools.check_design --case 2:gcv:128 --case 3:ropax:80 --render --output runs/palette-quality.json`. `python -m tools.study_funnel_palette runs/palette-study 2:bulker:128:23:1 2:packet:128:19:0` generates candidate rasters for review, not production output.

## 0.6.66 — Reserved funnel livery

`material_profiles.FUNNEL_LIVERY` reserves 180, 181, 182 and 184 for visible funnel body/coloured-band material. Neutral caps and neutral bands retain their historical indices; these are not promised unique. Legacy non-funnel cylinders retain their original ramps. Run `python -m tools.verify_funnel_livery OUTPUT catalog` for the all-family/generation/LOA seed-19 ordinal-0 eight-heading audit, and `sample` for paired livery-only controls. The catalogue audit checks final and base raster reserved-index leakage using component ownership, including specialised stack masks; it is not exhaustive over procedural seeds or user settings. `historical_funnel_livery()` is a scoped fixture/study replay, not a Studio livery option. Current production must use the reserved ramp.


## 0.6.67 — Architectural support diagnostics

Run `python -m tools.audit_architecture runs/support.json --seed 19 --count 2` for native conventional support-graph measurements. Signed vertical offset is child base minus parent roof; coverage is intersection area divided by child base area. These are measurements, not pass/fail thresholds. Hull supports, specialised paths, missing/ambiguous parts and unsupported swept end faces are unchecked. No new validation suppressions or changes to runtime generation. Review physical geometry rather than accepting stale metadata. Existing family-specific structural checks remain active.


## 0.6.68 — Physical support evidence and approved vent correction

The owner-approved bell-vent translation is active in the R124 liner/reefer composer. The after-store roof and actual swept vent base retain the existing 0.08 native-unit overlap for all three height profiles. Approved current-renderer hashes cover 24 recipes and eight headings. `tests.vent_history.historical_vent_geometry` is a test-only replay for the earlier rail, contact and livery snapshots, not a production bypass or validation suppression.

The architecture audit uses renderer triangulation to recover horizontal extremal roof/base facets on longitudinal sweeps. Coplanar union evidence lists *candidate* supports with intersecting plans at the declared parent level; it does not invent additional graph edges or require a universal coverage ratio. Explicitly labelled horizontal hull deck planes are reported separately by elevation; hull edges remain unchecked because unlabelled, sloped or occluded hull surfaces are not fully resolved. Sweep envelope deltas compare actual vertex bounds with stored box metadata; the numerical equality flag is diagnostic, not an aesthetic criterion. No new automatic acceptance or suppression rules.


### Resolved graph integrity (0.6.69)

All declared primary and secondary support IDs must exist and all dependency paths must terminate at the hull. These are software integrity checks, not suppressable design preferences. `also_on` does not certify load bearing. Audit `declared_support_union` reports measured coverage, signed vertical offset, individual coverage and actually contacting parents, or unchecked with a reason where evidence is missing or supports are not coplanar. No new acceptance threshold. Legacy subtree transforms explicitly reject partial multi-parent or unsupported swept geometry edits before mutating parts.

### Semantic and transform integrity (0.6.70)

Canonical role declarations and authored storey intervals are software contracts; malformed declarations cannot be suppressed. `tools.audit_architecture` additionally emits role/source and storey-status evidence, with unknown roles and unauthored storeys marked unchecked. The report does not certify P034 visual articulation or P033 composition order. Use `tests.test_architecture_semantics` to exercise complete multi-root motion, sweep/box synchronisation, support contact invariance and atomic failure. Existing geometry editors do not automatically rewrite absolute decal, layout or equipment coordinates; do not use the new rigid translation for those assemblies until their coordinate contract is established.


### 0.6.71 — Production graph authority

`tests.test_ferry_graph_authority` exercises actual Gen 3 ferry generation at all six LOAs, legacy recipe fallback, invalid graph rejection, glazing rerolls, and a native SW render with missing preview snapshot and a deliberately edited graph. The test-only moved wheelhouse is not a reviewed design candidate. The resolved graph is authoritative for opt-in ferry recipes; graph identity, graph integrity and storey interval validation are non-suppressable software contracts. All newly authored role and occupied-level fields are tested separately from historical graph hashes; existing expected hashes are not replaced. P033 anchor planning and P034 storey semantics remain partial, not new design compliance passes.

### 0.6.72 — Storey and parametric graph consumption

For authoritative Gen 3 ferry recipes, occupied storey intervals are supplied to the existing ferry face painter. Windows and saloon door bounds are evaluated per interval, including grouped passenger bays; roof colour and rails remain tied to the entire physical roof. Legacy recipes without authored intervals retain the existing envelope-based painter. `tests.test_ferry_storey_finishing` proves both the synthetic two-level interval contract and native graph-only paint changes with identical geometry. It also tests passenger-ferry mast placement from the authored helm role, including rename and vertical-motion cases. No P034 aesthetic pass is inferred from valid intervals. Gen 3 GCV, bulker, tanker and packet use the parametric graph compiler against the selected base hull during rendering; `tests.test_parametric_freight_authority` tests snapshot independence, invalid dimensions and native graph edits. These checks are software integrity checks, not suppressable design precepts. External absolute-coordinate equipment and specialised graphs are not generally migrated.


0.6.74: the approved physical funnel-occlusion filter (P023) and monotone contact finish (P007) now run in the common Gen 3 freight painter for GCV, bulker, tanker and packet. The 21 approved cases retain independent native hash fixtures. This is not a complete rail or contact validator. No new exceptions or suppression permissions.


## 0.6.85 — Reporting scope

The nine checks in src.design_quality.CHECKS also include P017.backing, P017.backing_clearance, P026.chromatic_isolation and P026.neutral_isolation. Neutral overlap remains unchecked until cap, band and body ownership are known. Architectural diagnostics are separate. See AUDIT.md for measured versus unchecked edges and reviewed identifier projections. Storey review flags are triage only.


### 0.6.91

`tools.audit_native_roles` captures actual shared shader regions and final visible indexed ownership, not colour-derived classes. Body ramp and reservation defects are distinct from allowed cap/band overlaps; custom finish paths without complete region evidence remain unchecked. Generic facade paint records door frames, window masks and actual light/backing positions (not global red/green colour search); Gen 3 uses existing P017 checks. Generic mask observations do not prove whole-vessel aperture completeness or physical pair existence on occluded sides. Use a separate native study for appearance changes.
