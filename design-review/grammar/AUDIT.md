# 0.6.55 grammar audit and migration contracts

Source inspected: supplied 0.6.55 development archive. This is a path-level audit, not proof every branch complies. No frozen hull is to be edited for a shader migration. References below are under `src/` unless specified. The reviewed output is a regression baseline, not automatically the design ideal.

| Precept | Existing implementation / evidence | Consolidation or quality gap |
|---|---|---|
| P001 | hull.py, sprites.py, mesh.py | Keep projection and native raster; evaluate shallow sweeps visually. |
| P002 | composer.py `_generate`, vocabulary/grammars.json, vessels/hovercraft.py | Dispatcher contains many direct family branches; no uniform composition protocol. |
| P003 | composer.compatible/hull_input, frozen_freight.py, raised_ends.py | Frozen checksums and extensions already exist; compare selected assets, not just sprite. |
| P004 | hull.hull_rings/ship_faces, raised_ends.py | Station profiles differ; frozen RoPax clipped meshes authoritative, not station recipe. |
| P005 | render_variants.design tapered outline, house_design.graph.build_parts, operations.footprint | Share physical footprint fitting only after comparing edge conditions. |
| P006 | graph.build_parts clips with .15 margin; render_variants.design uses width fractions | No general flush-or-inset enforcement; must use actual hull contour and distinguish overhang. |
| P007 | structure_shader.funnel/rounded_funnel/funnel_contact_finish, ropax_decals, vessels/steam_working.py | Multiple styles; sweep and cylinder representations differ; RoPax taper may shift centroid. Do not assume every stack is cylindrical. Need role evidence and actual support mask. |
| P008 | house_design.decals._windows, steam_glazing.row, ropax_decals.fit_bridge/module_plan, collier_reviewed_decals.paint_bridge | Face fitting algorithms vary; native face-on dimensions vs oblique projected dimensions must be distinguished. |
| P009 | pixel_hints.paint, house_design.decals.ROOF, steam_weather.py, freight_layout/roof_rails.py, structure_shader | Roof materials, checkerboards and edge ownership need separate semantic roles; current ramps vary. |
| P010 | deck_gear.py, vessels/steam_working.py, house_design/collier_r23.py | Need explicit mast axis/gear plans, base masks, SW angle checks and optional exceptions. |
| P011 | pixel_hints.py, barge_hull_paint.py, hull_edge_finish.py | Retain preview exceptions; do not implement runtime colour flag yet. |
| P012 | deck_gear.py, freight_layout/detail.py, steam_working.py | Need deck availability/population plan and semantic equipment evidence. |
| P013 | deck_gear.py, collier_reviewed_base.py, freight_layout/arrangements.py | Record hold intervals and planned rhythm; compare ratio, not absolute projected width. |
| P014 | render_variants.design, freight_layout/geometry.py, house_design/tanker.py, vessels/gen4_cargo.py | See recovered rules below. Separate ledge from full storey. |
| P015 | family composers and reviewed layouts | Visual review; no invented stance scalar. |
| P016 | composer.small_ferry_limit, vessel size anchors, house_design/graph.py | Compare across sizes and seed distributions, not single sprite. |
| P017 | house_design/navigation_lights.py and decals.py, RoPax and steam painters | Common helper chooses eligible face, excludes windows but does not guarantee non-abutment with all doors; unique planned pair not count of visible pixels. |
| P018 | house_design/hold_shader.py, collier_reviewed_decals.py | Coaming shading established; lip thickness needs face-aware evidence. |
| P019 | collier R20/R23 layout, deck_gear.py, freight_layout/joins.py | Document direct-contact exceptions; distinguish beamwise band from longitudinal gap. Occlusion requires hits/depth. |
| P020 | hull.py, vocabulary/hulls/catalog.json, generation-specific frozen assets | Analyse sweep/beam/rake by group; retain frozen authority. |
| P021 | no dedicated paddle grammar identified | Future attachment type; no implementation now. |
| P022 | pixel_hints.py, hull_edge_finish.py, raised_bulwark_finish.py | Optional treatment; no universal outline test. |
| P023 | ropax_decals.contacts/shared_rails, freight_layout/roof_rails.py, structure_shader.physical_roof_edges | Physical footprint vs visible mask; preserve real risers and ignore occluder holes. |
| P024 | house_design/decals.py, passenger.py, steam_mail.py | Preserve layered semantic cutout, posts and backing, not generic black window row. |
| P025 | decals.py, ropax_decals.door_bay, collier_reviewed_decals.py | Door fits should use same occupancy plan as windows and lights. |
| P026 | structure_shader.MATERIALS, ropax dedicated 170–177, family painters | Palette ownership needs role-aware map; index-only rules insufficient. |
| P027 | ropax_decals.shared_rails, freight_layout/roof_rails.py | Existing reusable algorithm via freight proxy; consolidate ownership as independent common operation. |
| P028 | render_variants.py, gcv_g2_decals.py, steam_working.py | Keep reviewed material profiles; white not one palette index. |
| P029 | structure_shader.wall_tones/legacy_or_view_tones, family shade computations | Different legacy lighting quantisation; retain until tested. |
| P030 | design-review retained case references | Research procedure rather than runtime test. |
| P031 | role names in house graphs, deck_gear.py and family recipes | Explicit component roles and support/adjacency; below-deck functional constraints future. |
| P032 | retained design-review references | Research scope; no numeric validation. |
| P033 | house_design/ropax.make, vessels/gen4_cargo.py, house_design/graph.py | RoPax bridge-first layout already explicit, while support resolution must be parent-first. Keep design decision order distinct from resolution order. |
| P034 | size-dependent house graphs and family decals | Need storey metadata even when continuous outer mesh. |
| P035 | wheelhouse role in graph.py, family composers | Absence of a recognised bridge name not proof of an open bridge. Require explicit semantic evidence. |

## Recovered subsidiary rules (implementation evidence, not new owner precepts)

**Rail ownership:** `house_design/ropax_decals.py` uses actual planar top sweep polygons. Contact eligible only with non-overlapping footprint interiors, shared boundary length >=1.2 units, projected height step <=0.80px and plan gap <=0.12 units in subpixel mode (coplanar mode .001/.001). Higher roof owns; tie broken by centroid x then name. Remove only losing rail pixels whose four neighbours are own roof or owning rail, preserving exposed corners, gaps, risers, and at least two pixels of each participating outline. Restore underlying checkerboard. `freight_layout/roof_rails.py` reuses the algorithm with a proxy neutral palette and eligible masses; tiny roofs excluded and equipment occlusion protected. These numerical thresholds are reviewed implementation parameters, not universal hard bounds. `structure_shader.physical_roof_edges` additionally distinguishes footprint edges from holes in visible masks. Do not generalise to all roofs indiscriminately.

**Bridge wings:** `render_variants.design` builds a wide wing slab atop its support, then a narrower wheelhouse with fore/aft inset. `design-review/cases/trondheim/decisions.md` explicitly distinguishes a shallow wing slab from the mass of a full middle storey. `design-review/gen4-conventional-cargo.md` records symmetric wing extension after support resolution, two tiers at 44/64 and three from 80. `freight_layout/geometry.py` contains variant-specific wing adjustments and `house_design/tanker.py` contains bridge island adaptation. Recover geometry from these functions and reference fixtures before any change. No single universal wing width or storey height inferred.

## Target spine and staged migration

1. Existing hull selection -> immutable hull identity + station/surface metadata. Adapt raised ends separately; keep specialised hull meshes.
2. Family arrangement chooses bridge anchor, cargo envelope, size band, generation and roles; independent seeded substreams where already used. Resolve support graph parent-first into parts; bridge-first *design decision* is not necessarily first mesh. Existing `house_graph` version 1 and resolved representation remain supported. No new DSL.
3. Common component functions consume role, local coordinate footprint, support/attachment, material profile and optional per-family parameters. Both conventional part dictionaries and specialised primitive pipelines need adapters; no assumption of matching origins or scale.
4. Common surface operations consume visible component IDs, normals, local world hits, depth and explicit protection masks, before/after equipment as required. Materials are indexed ramps; preserve legacy quantisation, compositing order and palette ownership until verified. Separate roof role from weatherdeck and physical edge ownership from visible mask boundaries.
5. Aperture planner emits intended face/role/groups plus rendered per-heading masks. Rail and contact shaders emit ownership/protection evidence. Validators consume evidence independently, never alter recipes, random streams or pixels. Missing evidence = unchecked, not success. Start with explicit offline entry point and integrate runtime only after coverage and cost measurements.
6. Migrate one method or family at a time. Baseline by exact input archive, selected hull hashes, generation, family, LOA, seed, ordinal, strength, overlays, headings. Compare actual production indexed rasters. Non-exact changes always need review until calibration. Retain old profiles where output differences cannot yet be justified. Remove superseded methods once all callers migrated.

## Suppression policy

The initial validator checks only a narrow subset of explicit geometry/evidence. Strict fails implemented hard violations; warn records them; off explicit diagnostic only. Individual suppression requires ID, reason, and reference/approval, is scoped to invocation, and cannot turn absent evidence into compliance. No production exception allowlist has been invented. No changes to ordinary UI render behaviour in this stage. Existing software assertions remain active.

## Next migration gates

Recover face/role evidence for all renderers; calibration using genuine before/after rasters with known approved and rejected changes; consolidate material profile ownership without changing ramp values; then face containment and physical rail ownership; then component/support adapters; finally bridge-led architecture and population. Do not infer that an exact diff establishes P001–P035 compliance.

## 0.6.57 migration increment

R124 final detail pass now calls the existing common `structure_shader.funnel` with the same visibility/equipment mask and reviewed material. Rounded and normal funnel profiles share radial face/quantisation logic, retaining separate thresholds, caps and stripe semantics. R124 material, correction, detail and stern passes use the existing common wall tone helper. Earlier palette-selected and world-position radial freight funnel passes, steam-working and RoPax specialist funnels are retained: distinct masks, material semantics and cap geometries have not been proven equivalent. No contact-mode, palette, geometry or recipe policy changes. The visual comparator now escalates recurring directed palette transitions and uses existing contact overlays as baseline-relative evidence.

The native rectangular aperture placement loop is shared by freight R102, R104 and R106 through `aperture_layout.native_group`. It owns fit containment, one-pixel spacing and deterministic station/tie order; caller-specific dimensions, physical margins, station selection, cost and sequential score accumulation remain intact. Existing 1x1 fallback profiles are preserved pending semantic classification (window vs porthole). Do not treat the helper as complete P008 certification. Cross-heading RoPax fitting and barge/collier fitters are not yet migrated.

Independent offline P007 contact checks consume opt-in renderer evidence; they check edited horizontal/unprotected surfaces and actual darkening, not completeness or radius. The reviewed collier library selects deep, but ordinary tested GCV, packet and reefer recipes do not; the `default_structure_shader` helper is not a production activation guarantee. No automatic activation or suppression.


## 0.6.58 migration increment

- All remaining literal occurrences of the historical 1.45 local-axis three-tone expression in seven production modules call `structure_shader.legacy_or_view_tones` with no heading. This is not a migration to view-dependent lighting: local and view profiles retain distinct semantics. Equipment top thresholds remain caller-owned.
- `aperture_layout.interior4` consolidates the identical four-connected visible-mask erosion. It is not a physical roof perimeter test. `aperture_layout.panes` retains the reviewed barge/collier scoring and dimensions while sharing `native_group`; the collier R3 fitter also uses `native_group`. Cross-heading RoPax fit and centroid-scored collier front profiles remain distinct.
- `companionways.py` owns the two identical collier stair fitters and the freight broadside profile; freight retains its distinct broadside bounds/score and shares the foreshortened planner. `surface_geometry.distpoly` owns the polygon distance operation formerly imported from the barge painter. Compatibility imports remain for previous studies.
- The next review gate is navigation-light placement. Per-heading clearance-only placement can make a light disappear. A separate study uses a common physical longitudinal/vertical anchor across opposite side views and prefers forward-shoulder walls where present. The study is not activated in this release. Do not classify an absent light as a successful clearance check. A design review is needed for changed locations, backing treatment and the new placement policy.


### 0.6.59 migration

Shared continuous working-craft light profile and indexed ramp application in `structure_shader.py` now serve fishing, deck cargo and steam working paint paths. Their ramps, geometry and decal choices remain local and unchanged. RoPax aperture painting exposes explicit optional evidence; P017 validates light and backing against it in the final raster. The physical anchor/backing experiment exposed competition for wall space with glazing; a reserved bay is a compositional/decal planning change, not a shader-only migration. No such appearance change is activated here.

## 0.6.60 — Approved RoPax navigation planning

Activate the owner-approved 0.6.59 adaptive placement treatment. `navigation_lights.plan_pair` and `paint_pair` are shared face-native operations; `ropax_render.plan_navigation` coordinates eligible components, aperture evidence and reserved wall bays. The default prioritises six side-visible headings, two dark backing pixels and minimum aperture disruption. Prefer forward shoulder, then wheelhouse, then forward saloon. Existing leading panes may be trimmed (whole panes only), or a fore-bay refit selected if the search scores it better. No changes to doors, hull, geometry or bridge pane fitting are intended. `navigation_options` is an internal recipe-level preference (`anchor_offset`, `reserves`), not a Studio control or automatic suppression. Keep the existing per-heading painter for unmigrated families; adoption there needs separate evidence. All eight canonical headings are planned even for partial previews.

Reuse unchanged face-local aperture fits during reserve trials. A common `aperture_layout.clearance8` now serves the reviewed collier and cargo-liner/reefer lights while retaining their existing eight-neighbour margin (RoPax uses four-neighbour clearance). Do not change the margin of an existing family merely to unify the method. `tests/test_0660_navigation.py` freezes all 14 approved study cases; the original 0.6.34 fixtures remain historical silhouette evidence and 0.6.60 reference hashes track the deliberate decal changes.

Navigation reservation trials now reuse unchanged aperture masks, recalculating only the modified module with the same `module_apertures` method used in actual painting. The approved search score and order are unchanged. A developer-only `_verify_navigation_masks` check compares these cached trial masks with full painter evidence. Canonical all-heading tracing remains necessary for stable preview and export placements; the new navigation planning adds preview overhead.

## 0.6.61 — Common component geometry and material profiles

`src/component_geometry.py` now owns conventional chamfered box plans, planar prism rings and recessed hold/coaming sections. Mesh compilation, explicit RoPax box plan construction, house footprint queries, roof rail plan construction, and contact shading footprint queries consume the same plan operation. Authored polygons still win over inferred outlines; authored sweeps still win in mesh and freight roof-ring construction. The legacy `roof_polygon` and `operations.footprint` APIs retain their box/base-plan semantics; they are not arbitrary swept-top adapters. No new clipping, clamping, hull adaptation, support resolution or corner-cut policy is imposed. Preserve per-caller part names, face order, chamfers, thickness, floor height and hold metadata. Generic deck gear, reviewed and legacy colliers, GCV, freight layout and conventional cargo coamings share the wall/centre geometry. Working-craft and hover solid builders remain specialised.

`house_design/material_profiles.py` centralises identical reviewed house and deck material ramps and the native-canvas checkerboard phase used by conventional, freight, RoPax and hover renderers. Brown (71/72), tan (109/110), neutral (8/9) and higher-contrast brown (71/73) remain distinct profiles; no attempt to equalise the family's deck colours or lighting profiles. Funnel palette values deliberately remain separate even where numerical indices overlap house colours. P026 palette isolation still requires a role-aware review. `tests/test_component_geometry.py` checks mesh/plan agreement, sweep precedence, coaming order and coverage, native parity and exact material values. These are shared-method software contracts, not comprehensive P005/P009/P018/P019/P026 certification.

Next visual gate: actual Gen 2 GCV production recipes do not select the shared funnel contact shader. A separate contact-only study compares those recipes with `structure_shader.funnel_contact='deep'` (all six LOAs, two additional variants). No funnel body, rail-clearance, hull, or layout option is changed. Do not automatically enable this option or treat an unchanged/occluded heading as a passed contact check. Review the actual baseline vs trial rasters before activation. Keep study output out of the source distribution.


## 0.6.62 — Approved GCV grounding and shared support infrastructure

Owner approved the 0.6.61 GCV contact-only study across all six LOAs. `gcv_g2.compose` explicitly selects `structure_shader.funnel_contact=deep`; this is not a global default-structure-shader activation. Preserve the approved sprite hashes in `tests/fixtures/gcv-0662-approved.json`; eight unchanged (occluded/no visible edit) contact headings remain unchecked. Non-GCV recipes and policies remain unchanged.

`component_geometry.shell` and `station_plan` own the common station envelope; `span_stations` preserves caller-owned tolerance, ordering and duplicate policy. The generative graph retains its existing near-coincident-station tolerance and deduplication. `resolved.graph_from_parts` now owns the shared resolved graph writer and the historical vehicle-aware fallback support inference. All production callers use these common modules directly rather than depending on the passenger family; `passenger.shell` and `passenger.graph_from_parts` are retained as study compatibility aliases. Explicit support edges still win. The fallback remains a longitudinal and height heuristic; it does not establish physical load-bearing coverage, support on arbitrary sweeps, or a unified architectural composition graph.

`structure_shader.legacy_banded_body` owns the existing strict cap cutoff and three-tone body/stripe overlay used by both collier variants and GCV. Their ramps, shade quantisation, stripe limits and existing cap/top pixels are preserved; this is not a switch to the newer rounded funnel shader or a P026 palette isolation migration. New tests exercise support graph identity, station ordering/tolerance and legacy band equality. Further deep-contact studies on cargo liners, reefers and tankers are not automatically enabled by this approval.

## 0.6.63 — Physical perimeter versus occlusion

Owner-approved correction: the legacy visible-mask rim in the Gen 2 tanker and freight-layout roof painters could incorrectly surround a funnel with white pixels. `rail_ownership.funnel_occlusion_rim` now filters only candidates adjacent to visible funnel cylinders using `structure_shader.projected_roof_perimeter`, a single shared affine projection/physical footprint query. Legitimate outer edge candidates and the existing rail ownership logic remain. Unsupported/non-affine/degenerate projections retain the legacy rim; absence of evidence is not compliance. This is a scoped migration, not a general solution for other equipment, all descending-wall conditions or arbitrary swept roofs. Do not remove real rails merely to improve a funnel's apparent grounding. Contact shading is an independent subsequent pass.


## 0.6.64 — Approved freight contact shading and shared support queries

Owner approved the 0.6.63 darken-only contact shader for Gen 2 reviewed tankers, cargo liners and reefers. `tanker_g2.compose` and the reviewed frozen-freight branch of `composer._generate` select `deep-monotone`; the shared contact shader admits only strictly lower luminance than the original supporting pixel, preserving the reviewed radius, support mask, rail protection and all other finish rules. The approved darker colour can come from another deck ramp; do not silently change this as part of migration. GCV and collier retain their existing `deep` treatment. The new fixture records the twenty reviewed native raster and palette hashes; the previous rail-only fixture explicitly replays its historical pre-contact policy (not a design validation suppression).

`hull.native_deck_profile` provides longitudinal native stations, deck heights and signed beam from authored rings. Nine existing conventional modules consume it; reviewed collier profile metadata, station tolerances, width factors and signed/absolute conventions remain caller-owned. `operations.supported_on` consolidates existing footprint containment and strict vertical contact checks in GCV, legacy collier, Gen 2 tanker and steam passenger grammars. Each caller retains its original tolerances. This is not a new universal quality threshold and does not certify actual swept-roof support, cantilever permissions, or load-bearing capacity. No new suppression policy.
