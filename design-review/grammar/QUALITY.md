# Design quality checks (initial implementation)

Independent offline entry point. Ordinary Studio generation remains unchanged; this avoids new runtime cost and prevents uncalibrated or incomplete validators from blocking existing previews. The design quality tool defaults to `warn`, not `off`. It does not mutate a recipe, mesh, seeded selection or shader output. It is not a comprehensive compliance test.

```sh
python -m tools.check_design --case 2:gcv:80 --case 2:trawler:96 --case 3:ropax:80 --render --output runs/quality.json
python -m tools.check_design --case 3:ropax:80 --render --validation strict --output runs/quality-strict.json
python -m unittest tests.test_design_quality tests.test_rail_ownership tests.test_compare_visual
```

`--render` enables the RoPax semantic adapter and, for conventional recipes that already select the shared contact shader, the contact-pass evidence adapter. For conventional parts, the vertical axis check covers cylinder extrusions; for steam working craft it examines actual stack mesh vertices, not merely a recipe flag. Arbitrary sweeps, legacy fishing and hover paths have no axis adapter yet. RoPax bridge fitting uses its existing native face-on defect evidence; lights check edge adjacency to known bridge glazing in the pre-equipment house layer only. Door clearance, pair count, full aperture dimensions, contact shadow completeness/radius, exact support ownership, roof eligibility, and the other precepts are not certified. Occluded/absent lights, missing evidence, arbitrary unsupported geometry and unchecked precepts are explicitly marked as such. `strict` blocks only implemented hard failures; it is not a complete certification. Software integrity checks remain independent.

## Exceptions

The current checks are `P007.axis`, `P007.contact_surface`, `P007.contact_darkening`, `P008.bridge_fit`, `P017.window_clearance`. P007 and P017 have no established exception to these tested requirements; suppression requires explicit owner approval. P008 is advisory; reviewed evidence can justify a scoped exception. Lack of space can justify omitting a navigation light (P017), not placing it adjacent to a window. In strict mode an unchecked finding remains unchecked; absence of evidence is not a reason to suppress.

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
