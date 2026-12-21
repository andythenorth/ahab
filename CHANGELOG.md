# Release history

Historical release notes from the 0.6.35 README. Historical study outputs mentioned here may be available only in their original development archives.

## 0.8.25-development-candidate — Retire unreachable primitive presets

- Remove 77 of 132 legacy dimensional presets, their Studio rows and their
  preview images; retain all 55 reachable presets in their original order.
- Public generation dispatch across the frozen hull catalogue leaves only
  legacy Gen 2/3 barge and trawler routes. Enumerate all 54 eligible layouts
  across 20 generation/family/size combinations, including failed fits.
  All 8,068 successful and 12 failed branches produce the identical digest
  before and after removal (see `tools/audit_primitive_reachability.py`).
  Scope is supported hull/grammar combinations, not invented internal layouts.
- 128 explicit legacy recipe/part/vertex cases and 32 native final views
  unchanged. Low-level geometric primitives and frozen fixtures are untouched.
- Validation: `make test JOBS=8` 207 passed. Historical machinery suite not rerun.

## 0.8.24-development-candidate — Unified component library

- One public component catalogue (12 entries), including five funnel families,
  bridge wings and roof fittings. Mesh factories remain internal implementation.
- New single-solid authoring records refer to components; legacy mesh records
  remain readable. Existing ship-specific placement and finishing are retained.
- Regenerate native finished component specimens. No ship geometry or raster
  changes: 636 automatic recipe/geometry cases and 288 native views match 0.8.23.
- Validation: `make test JOBS=8` 207 passed. Historical machinery suite not rerun.

## 0.8.23-development-candidate — Test contract repair

- Align specialist and role evidence controls with the reserved funnel range
  162–169. Verify real ownership, obsolete body colours, permissible shared
  neutral cap/band colours, and leakage of a reserved index outside the funnel.
- Update literal house/deck palette contracts for existing material aliases;
  preserve checkerboard phase and assert the roof/funnel reservations.
- Check ferry storey glazing against the dedicated 16–19 range and the actual
  window mask, with an unpainted, unoccupied gap.
- Account for independently owned, unprotected low-rail hits in both the
  synthetic and native bridge-wing finishing tests. Protect neighbouring
  components, tall wing panels, apertures and navigation lights; retain the
  exact rim, transverse orientation and historical opt-in controls.
- Test-only release: no production code, assets, historical raster goldens,
  library approval baseline, or suite classifications changed.
- Validation: `make test JOBS=8` 207 passed; `make test-checks JOBS=4` 63 passed;
  affected specialist/role/component/ferry/bridge tests including native bridge
  deck rendering 15 passed. Full machinery/historical raster suite not rerun.

## 0.8.22-development-candidate — Production funnel library consumption

- Resolve conventional cylinders, native working-craft round/chamfered bodies and caps, and RoPax swept/oval variants through named library instances with explicit native fit parameters.
- Keep existing support, material, shape selection and seeded dimensions; no forced nominal-size quantisation. Round, chamfered, swept and oval families are consumed; rounded rectangle remains a specimen.
- 960 generated cases checked, 288 native final views pixel-identical with 0.8.21; no visual deferrals. See [production consumption evidence](design-review/funnel-consumption.md).

## 0.8.21-development-candidate — Funnel mesh vocabulary

- Extract common round, native working-craft and tapered geometry construction without changing existing production dimensions.
- Add five experimental funnel mesh definitions with discrete size and crown presets, and a single-solid instance/singleton authoring resolver.
- Regenerate the mesh catalogue. Preserve historical fixtures and approval baseline. New shapes are not yet automatically selected by production grammars.
- 28 recipe hashes and 12 native views match 0.8.20; one existing material-ramp test failure remains. See `design-review/funnel-mesh-consolidation.md`.

## 0.8.20-development-candidate — Decal coverage and complete light housings

- Add solid 2×2 and 2×3 access-door stencils; retain narrow solid doors and the existing panelled arrangement. Exact ordinary projected access/vent footprints reuse the atlas.
- Use fixed black–light–black house/wing sidelights (183/94), or single pixels on existing mast mounts. No partial housing; all-heading merchant selection and mast fallback retained. Inland mast lights use the common indices.
- Bring working craft, fishing vessels and hovercraft into common glazing. Promote exact projected native panes to atlas stencils without resizing irregular or larger physical apertures. No new randomness or graph/schema migration.
- Retain larger/specialist projected cutouts and equipment geometry. See the coverage notes and genuine all-family render comparison in design-review.
- The stricter light policy may reject previously visible wall lights. Targeted tests pass; historical raster and full-suite approval remains outstanding.

## 0.8.19-development-candidate — Fixed decal atlas

Replace eleven mixed decal/whole-façade definitions with twelve fixed native stencils, including four rectangular window sizes. Shared directional purple glazing across migrated families; native placement constraints and reusable deterministic attraction/clearance/repetition separate from the selected stencil. Existing physical projected bays, support graphs, seeds and lighting-independent arrangements retained. Mail material finishing separated; navigation pair planning retained. Rebuild the Studio atlas. See [decal atlas migration](design-review/decal-atlas.md); historical goldens and approval baseline unchanged.

## 0.8.18-development-candidate — Palette ownership experiment

Reserve 40–47 for house roofs, trial 162–165 within the 162–169 funnel reservation, retain port light 183 and declare the existing purple hull shader (136–142) as a seventh material. Migrate known conflicting paint roles at their source layers. See [palette reservation review](design-review/palette-reservations.md).

## 0.8.17-development-candidate — Six canonical materials

Collapse the material registry from eleven to six definitions. Ochre becomes timber; timber deck variants share one ramp; neutral deck serves conventional flat roofs; wheelhouse roof uses fixed reserved indices 162–165. Move hover trim off that ramp. Deduplicate R26 finish presets to eleven, trial wall-derived rail contrast and directional glazing. Rebuild catalogue with actual native renders. Historical raster fixture files and library approval baseline are not updated. See [material consolidation](design-review/material-consolidation.md).

## 0.8.16-development-candidate — Unconditional production funnel material

Remove the production funnel policy switch; retain explicit low-level fixture replay pending regression migration.

## 0.8.15-development-candidate — Single funnel material

Replace the ten production colour-named funnel definitions with `funnel.painted-steel`. New Studio recipes use the common R124 conventional cylinder shader and a single reserved body palette; preserve existing cap/band intent and geometry-specific lighting for swept and working-craft funnels. Retain legacy lookup and unmarked graph replay; no palette byte, hull, fixture or approval-baseline changes. See [canonical funnel review](design-review/canonical-funnel.md).

## 0.8.14-development-candidate — Material shader inventory and adoption

Route existing exact conventional roof, rail restoration, GCV, early collier and selected freight material treatments through the canonical library. Record current funnel equivalence and roof palette ownership conflicts using controlled Ahab specimens. No new definitions, palette reservations or approval changes. See [material library review](design-review/material-library-review.md).

## 0.8.13-development-candidate — Paired merchant navigation lights

New R26 wing experiments select one symmetric physical pair from actual native face ownership and finished aperture masks. Prefer wing panels, then the upper supporting wall, then the remaining supporting wall, then an existing eligible solid roof T-mast. Require six lateral headings and broadside backing for walls; oblique backing is optional. No LOA threshold, geometry edits or new library identifiers. Failed placement is reported in Studio and render records; old recipes retain the local painter. See [paired navigation study](design-review/merchant-navigation.md).

## 0.8.12-development-candidate — Complete bridge deck perimeter

Add the two beamwise aft rail returns to newly generated experimental R26 bridges, with or without wings. Existing front rails/solid panels remain unchanged. The rails end at the wheelhouse footprint and share the existing open rail section. Extend deck rim ownership to rear-facing walls. Retain reviewed replay and previously saved geometry. See [transverse bridge rails](design-review/bridge-deck-transverse-rails.md).

## 0.8.11-development-candidate — Expose deck aft of bridge wings

Use the same thin ordinary safety rails with wings on and off; on winged bridges the exposed deck aft of the solid walls receives the shared deck material and owned edge treatment. Retain solid panels, support geometry and old graph replay. See [aft bridge deck study](design-review/bridge-deck-aft-exposure.md).

## 0.8.10-development-candidate — Exposed wingless bridge deck

Replace the wingless solid low rail with a thin subpixel proxy. Preserve the supporting-storey envelope and reviewed wing-on geometry; paint the visible bridge deck using the shared deck material and consolidate the rail highlight onto the descending wall where no physical rail is sampled. New off recipes opt in; historical graph replay is unchanged. See [deck exposure study](design-review/bridge-deck-exposure.md).

## 0.8.09-development-candidate — Boolean bridge wings

Replace the three experimental wing choices with a boolean. Wing walls reach the existing supporting-storey edges; the off configuration uses low deck rails. Do not vary deck beam, wheelhouse geometry or stairs to select wings. Studio samples on/off; the default reviewed replay remains exact. Document Ahab terminology and the component/composition API in `composition.md`. No new library identifiers or approval-baseline changes.

## 0.8.08-development-candidate — Seeded merchant bridge wings

Extract the reviewed wing/rail geometry as `wing.merchant-panelled`. Studio generation and rerolls sample broad, compatible narrow, or no-wing options independently of the existing wheelhouse and cargo arrangements. Lower-storey deck ownership and conditional navigation-light mounting are retained; wingless lights use the shared local running-light decal. Historical broad replay remains the default low-level API policy. See [bridge-wing study](design-review/bridge-wings.md). New visual presets remain experimental.

## 0.8.07-development-candidate — Wheelhouse-first collier assembly

Resolve the existing R26 wheelhouse against the frozen hull environment before deriving its lower storey and deck-edge geometry. Retain physical support edges and native part order; use existing linked cargo allocation to settle longitudinal placement. No new vocabulary, visual policy or hull geometry. See [wheelhouse-first collier proof](design-review/collier-topdown.md).

## 0.8.06-development-candidate — R26 modular wheelhouse and global navigation

Activate the experimental R26 wheelhouse assembly on reviewed collier graphs, backed by independent material, decal and mesh libraries. Retain six existing enclosure geometries and 18 inherited configurations, historical mounting endpoints and finish rules. Add a Meshes catalogue, real native previews, mesh expansion warnings and common sticky global Studio navigation. No baseline approval or new palette reservation. See [delivery verification](design-review/r26-reference-delivery.md).

## 0.8.05-development-candidate — Existing composition treatment adoption

Use existing material and steam-mail decal definitions in barge, reviewed collier and RoPax finishing paths. Preserve existing palette, lighting, masks, geometry and paint order. No library additions or baseline updates. Record proposed finished wheelhouse and mast extraction scopes at the owner approval gate; no speculative components registered. See [migration review](design-review/composition-migration-gate.md).

## 0.8.04-development-candidate — Composition vocabulary recovery

Rebased exclusively on supplied 0.8.03. Add executable material/decal/component registries, isolated demonstration specimens, cross-linked Studio catalogues, reproducible native previews and advisory expansion detection. Extract current GCV and mail wheelhouse exemplars from authoritative graphs and share existing GCV glazing, deck painting, steam glazing and collier solid roof-mast operations. Preserve graph, hull, rendering core, livery ownership, test suites and historical raster fixtures. Candidate pending full verification; see [composition vocabulary](composition.md).

## 0.8.03-development — Modular testing by engineering purpose

Separate routine design/grammar verification, shared machinery and golden raster regressions, and validator positive/negative controls. Explicit method-level suite memberships preserve historical test IDs and all original assertions. Add Makefile entry points and fail-closed inventory checks; routine `make test` runs design and validator controls. Substantial refactoring requires `make test-all`. No hull, renderer, grammar, historical fixture or expected hash changes. See [test policy](design-review/test-policy.md).

## 0.8.02-development — Remove unreachable hull asset

Remove `steam-working-g2-128-t148` (T148), the sole catalogue entry with no family assignment and no generation route, together with its mesh, specification, heading data, indexed rasters and vocabulary preview. Preserve historical study records and all 203 explicitly selectable hulls. No changes to compatible hull pools, hull generation algorithms or raster expectations. The previous development archive retains T148 for historical recovery.

## 0.8.01-development — Opt-in hull and architecture design harness study

Based on the Mac-verified 0.7.13 consolidation baseline, including its Studio label correction. No changes to production generation, rendering or frozen assets. Add five bounded study presets, shared centred-native deck landing queries and rectangular/tapered placement, actual native raster sweeps and reproducible manifests. All 18 positive study cases rendered at eight headings with and without a neutral structure; eight focused contract tests passed. A deliberately stepped footprint is rejected rather than fitted. This is not generalised production hull adaptation or aesthetic approval. See [hull study harness](design-review/hull-study-harness.md).

## 0.7.13-development — Native raster baseline maintenance complete; full verification pending

Supplemental Mac capture completed: 40 funnel rasters and five subtests, all non-reference semantic assertions passed. All 34 overlapping records reproduce the first capture exactly; six missing headings are now present. Three additional raster hash discrepancies and one case-specific red/owned count change (39/39 to 36/36, Gen 4 deck-cargo 128, SE) are accepted in the exact Mac environment profile. Across both archives, 5,882 unique raster records, 5,023 historical matches and 859 differences; 855 Mac-specific exact expectations and four independently recovered pre-consolidation ferry expectations. Every unique record passes normal comparator replay. Four targeted comparator and livery invariant methods pass on Linux; full normal regression on both platforms remains outstanding. No production or historical fixture modifications. See [regression maintenance](design-review/regression-test-maintenance.md).

## 0.7.13-development — Native raster baseline candidate (supplemental capture required)

The owner-approved spot-checked 0.7.10 visual baseline is the basis for bounded test maintenance, not a certification of every historical image. Authenticate all 5,876 Mac evidence records: 5,020 match their historical hash, 856 differ. Four passenger ferry images are independently reproduced from 0.6.86; the other 852 differing records receive exact case- and environment-bound reference hashes, dimensions, indexed palette and transparency checks. No production or historical fixture changes. One interrupted funnel livery case needs six additional images and measurement evidence; all other capture methods exited successfully. Capture now records historical red/owned counts alongside native images while continuing to enforce every livery ownership, silhouette and colour invariant. The original counts remain enforced in normal mode until new evidence is accepted. Linux full verification is incomplete. See [regression maintenance](design-review/regression-test-maintenance.md).

## 0.7.13-development — Native raster evidence capture candidate

Owner verified the step 2 graph and seed tests on macOS (120 subtests). Add a test-only, explicit evidence capture mode for the 28 affected or directly related native raster methods. Capture every case/heading/layer rather than stopping at the first mismatching hash; retain all ordinary non-raster assertions. Normal mode still enforces the original historical hashes exactly. No alternate expectations accepted yet, no production changes. A full Mac evidence batch is required before completing step 3.

## 0.7.12-development — Regression maintenance step 2: ferry graphs

Retain the exact original graph hashes for the 24 RoRo and double-ended ferry cases. Replace the active comparison for the 12 passenger graphs, already failing before consolidation, with full graph payloads independently recovered from the original 0.6.86 handover. All 36 current graphs equal those references exactly (excluding candidate IDs); authored roles and storeys are now compared too. Earlier passenger hashes remain unchanged for provenance; their original payloads have not been recovered. No tolerance, production geometry, rendering or raster test change. See [test maintenance](design-review/regression-test-maintenance.md).

## 0.7.11-development — Regression maintenance step 1: exported meshes

Restore all 37 independent 0.6.94 working-craft mesh references against retained buffer hashes. Compare finite vertices and normals with 1e-12 absolute tolerance, preserving exact buffer structure and discrete values. Separate native raster checks from mesh checks so raster failures cannot hide geometry failures. Incorporate the owner-verified frozen freight vertex test patch. No production rendering, vocabulary or historical expected hash changes. Raster and ferry graph failures remain for subsequent steps. See [test maintenance](design-review/regression-test-maintenance.md).

## 0.7.10-development — Final consolidation review candidate

Compose the approved Gen 3 packet grammar directly rather than generating and discarding a preliminary house. The existing external family-study helper remains compatible. 270 full sampled recipes and 12 native image/layer hashes match 0.7.09 exactly; composition calls halve for that sample. Add a targeted one-composition regression. Complete the source-backed [final consolidation review](design-review/final-consolidation-review.md); recommend closing consolidation at 0.8.00 after owner release review. No frozen vocabulary, renderer, design-rule or historical fixture changes.

## 0.7.09-development — Verified numerical comparison corrections

Mac probe: 17 of 25 sampled native rasters exact; 39 changed pixels across eight samples, no changes to occupied masks. All 192 R124 geometry records agree in discrete structure; 62 differ only by roundoff (maximum 7.11e-15). The native deck reconstruction for the 44px Gulf deck-cargo hull fails due to a maximum vertex delta of 6.94e-18. Permit a 1e-12 absolute tolerance for ordered vertex comparison in the offline provenance auditor, with discrete buffers and existing normal tolerance unchanged. Compare R124 against retained raw historical payloads with exact structure and 1e-12 float tolerance. Add negative controls. No production geometry, rendering, asset or raster fixture changes. Other strict cross-platform raster and mesh fixtures remain diagnostic failures pending evidence; no blanket exemption. See [regression diagnostics](design-review/regression-diagnostics.md).

## 0.7.08-development — Targeted regression diagnostics

Add optional parallel pytest/xdist Makefile target with persistent logs and durations. Compare frozen freight unit normals with a tight absolute numerical tolerance while retaining exact discrete/vertex assertions. Add a cross-platform diagnostic probe using historical-hash-verified native raster and geometry payloads. Identify pre-existing passenger-ferry graph hash failures on both platforms; do not replace expected hashes. No renderer, procedural geometry, frozen vocabulary or deck provenance rule changes. See [regression diagnostics](design-review/regression-diagnostics.md).

## 0.7.07-development — Passenger-mail cargo references

Author F/G/I/J passenger-mail cargo groups on the resolved graph. The fore hold is hull-relative, and the central bay on divided-house forms follows the aft edge of the forward accommodation. Retain the reviewed dimensions, reach and native gear painter; reject infeasible edits instead of changing the silhouette. Historical recipes without declarations retain their original equipment. Twenty-four reference geometry/equipment records across all six lengths match 0.7.02. No new visual grammar.

## 0.7.06-development — Runtime regression and smoke coverage

Keep the packaged Studio version test tied to the packaged changelog. Check native roof ownership rather than requiring a duplicate legacy hint on explicitly finished Gen 2 roofs. Retain the overlay replay assertion. Add optional live browser regression against the packaged runtime.

## 0.7.05-development — Geared-mail cargo references

M11–M22 reviewed hold, winch, cargo mast pair and boom groups acquire explicit longitudinal anchors. Structure-adjacent stations follow the named lower-house or forecastle edge; hull-fixed groups retain their original coordinates. Preserve the reviewed hold shape and relative reach, adjusting seating to the hull profile. Reject infeasible plan edits instead of silently compressing cargo. Not a general clearance or reach solver. All 68 reference geometry/equipment records match 0.7.02.

## 0.7.04-development — Steam hull surface evidence

For T136/T140 hulls lacking labelled deck planes, measure the upper hull component at a 0.5px footprint sampling grid. Do not classify arbitrary upward faces as deck, or treat intersection evidence as full support certification. Preserve unchecked support status. No mesh changes.

## 0.7.03-development — R124 cargo and boom references

Resolve hatch spans from explicit graph boundary anchors. Crane foot and roots follow the resolved plinth; boom tips target the served hold. Retain reference geometry and legacy replay, refuse infeasible edits rather than clipping cargo. All 192 reference geometry/equipment records and 32 native indexed image hashes match 0.7.02. No frozen vocabulary changes.

## 0.7.02-development — Independent roof mast plan anchors

Extend the existing fixed equipment attachment contract with explicit roof-centre plan references for independent Gen 2 geared-mail signal masts and R124 liner/reefer island and enclosed-poop navigation masts. Preserve every reference coordinate on unchanged geometry and keep legacy vertical-only attachments valid. Cargo-serving boom groups remain vertical-only; their targets must be resolved through a cargo reservation, not rigidly translated with a crane foot. Reject duplicate/ambiguous attachment owners and malformed plan references. No new clearance certification or production geometry/livery changes.

## 0.7.01-development — Modern working-craft deck cap evidence

The original fishing and deck-cargo hull builders expose their explicitly authored top deck caps to the offline support audit. Reconstruct against exact ordered vertices, materials, component IDs/names and normals within four double-precision machine epsilons (historic arithmetic roundoff). Do not classify arbitrary upward faces, flatten ramps, or use the modern source to infer deck surfaces on steam donor hulls. Twenty frozen modern hull assets match; the 159-combination architecture audit adds 17 hull attachments with evidence across 16 combinations (six full flush footprints and eleven multiple-elevation cases). Complete hull support remains unchecked. No frozen assets, geometry, materials or rendering changes.

## 0.7.00-development — Approved generic coplanar rail joins

Activate the owner-approved coplanar roof contact rule only in the generic native painter. Preserve external edges, corners, apertures, silhouette, geometry and all existing family-specific rail policies. The subpixel profile remains offline. Cache the physical roof contact evidence per immutable part list within a render, including distinct bare-layer lists. The earlier study is replayable only as an offline comparator.

## 0.6.99-development — Navigation planning reuse

Retain canonical eight-heading planning and the approved light-pair ranking and visibility checks. In the conventional navigation prepass compile each immutable house/equipment mesh once per relevant physical scale, scoped to one candidate. Reuse the actual painter's aperture evidence across candidate searches with identical reserve choices. No persistent candidate cache, changed ranking, new appearance, or reduced heading coverage. Approved GCV/mail/bulker/tanker raster and plan fixtures pass. The independent four-worker full-length GCV benchmark shows mixed wall-time results: cold 4 variants/length 9.92 to 8.81 seconds, warm 4 variants 4.75 to 5.17, warm 8 variants 6.15 to 5.48. Exact benchmark preview hashes. These single paired measurements are not a universal performance guarantee.

## 0.6.98-development — Gen 2 steam trawler graph authority

The production T136 side-trawler arrangements now author the existing resolved native house graph after frozen-hull fitting. Preserve rounded raised bridges, apron/platform, cabin, casing, separate funnel/cap, vents and individual rail segments in original triangle and painter order. Facade coordinates and the winch resolve graph-owned reference offsets; hold spans follow the forward reserve while hull-fixed gallows and rigging remain hull-relative. The four explicitly selected older non-T136 hulls retain the legacy path. No general collision solver or physical support certification. The 41-case native comparison preserves 4,264 indexed images and 205 mesh buffers against 0.6.97; the historical F083 fixture remains unchanged.

## 0.6.97-development — Gen 2 utility graph authority

Gen 2 deck-cargo steam workboats now author resolved native swept solids after the frozen-hull fit. Split and compact accommodation, separate machinery casings, funnel foundations and collars, wheelhouse and service enclosures retain their existing grouped painter identities. Explicit graph edge references drive the fore working span and the stern mast (subject to its existing hull-fixed limit). Glazing reads resolved wheelhouse and lower-house dimensions; exported compatibility dimensions are now projected from the graph. Legacy recipes still author their original dimensions. Frozen meshes and donor selection are unchanged. Gen 2 trawlers are not migrated in this increment. The 42-case baseline comparison preserves all 4,368 indexed image hashes and 210 mesh buffers. The retained support audit distinguishes the centred native frame from the stored off-centre frozen hull; the sampled 80px hull lacks labelled deck planes and complete physical support remains unchecked. No new aesthetic grammar or support certification.

## 0.6.96-development — Working-craft house authority

Modern deck cargo and Gen 3 fishing use the existing resolved-house graph with native swept primitive sections, unique solid identities and explicit support roles. Existing grouped painter identities remain intact. Work-deck reservations follow the accommodation edge; fishing roof mast and glazing use the resolved wheelhouse. Native envelope and working-span export supplement the compatibility dimensions. Older recipes retain native authoring; Gen 2 steam working geometry is not yet graph-backed. The shared support audit measures the native graph's own coordinate frame and labelled deck planes only. This is not a new aesthetic grammar. Restore the generic composer for explicit legacy hulls by avoiding a local collier import shadowing its name. All 81 comparison cases preserve every indexed image and mesh buffer against 0.6.95.

## 0.6.95-development — Shared working-craft native layers

Use one native mesh-stage compositor for deck cargo, fishing and steam working craft. Family geometry, frozen projection, glazing and hint policies remain explicit callbacks. Consolidate cumulative mesh assembly, indexed difference layers, replay assertions, row export, mesh export and actual owner observations. Preserve the deck cargo empty variant and all previous layer names. The 81-case comparison against 0.6.94 checks all 8,424 indexed PNG arrays/palettes/transparency and 590 mesh-buffer hashes, plus recipes, geometry and diagnostics. Hovercraft remain a separate renderer. This is a pipeline consolidation, not yet an authoritative house graph migration.

## 0.6.94-development — Approved Gen 3 navigation and Gen 4 helm distribution

Extend the shared Gen 3 GCV light policy to bulker and tanker. Prefer a backed aperture-safe wheelhouse pair, with the existing accommodation fallback. Activate the approved clearance-aware Gen 4 helm interval where original final stations collapse, retaining the reference funnel, aft envelope, support topology and minimum cargo reserve. Strength-zero remains the original reference; numeric historical funnel targets retain their existing fixture replay. The 0.6.83 tests replay their original station proposal, not new expected hashes. No frozen asset edits. Verify 108 independent study geometry records, the retained S/SW raster targets and the 36-case navigation comparison.

## 0.6.93-development — Specialist native ownership diagnostics

Add an opt-in final-depth ownership adapter for fishing, steam working, deck cargo and hovercraft. Use the actual final shader owner IDs, separating explicit stack and cap geometry. For fishing and deck cargo, observe authoritative glazing masks only on paths without mixed service decals. Reviewed hovercraft final aperture typing, light clearance, structural backing and physical support remain unchecked. Common native and design-quality audit tools consume specialist evidence. No geometry, paint, palette or asset changes.

## 0.6.92-development — Gen 3 GCV and mail navigation

Activate the owner-approved face-native GCV light pair. Prefer the wheelhouse; if it cannot carry a symmetric backed pair, use an eligible white accommodation wall without altering glazing. Mail reserves at most one physical cabin bay nearest the aft wheelhouse edge on the middle saloon; preserve the remaining cadence and aft service door. Retain a compliant unreserved saloon placement if the bay is too small or would reduce coverage. Plan from all canonical headings and actual equipment occlusion, even for partial previews. Reuse ray hits and gear layers for requested headings within the batch. Bulker and tanker remain unchanged pending review. Historical 0.6.73/74 hashes use test-only replay of the previous navigation painter. No mesh, equipment or frozen asset edits.

## 0.6.91-development — Native material and aperture ownership diagnostics

Record explicitly painted funnel body, cap and band regions in the shared radial/rounded and unmodified legacy cylinder paths, excluding final equipment occlusion. Custom and later freight finishing paths without complete evidence remain unclassified. P026 reports known body/reservation defects separately from allowed cap/band overlap. Capture generic facade door/frame masks and emitted running-light/backing positions, including final visibility, alongside the painter's protected glazing mask. Gen 3 generic navigation evidence feeds the existing quality checks. This is not complete specialist door or navigation coverage or a new placement policy. No native raster changes.

## 0.6.90-development — Provenance-backed hull support evidence

Extend offline deck-plane evidence to checksummed R19/R20 surface labels, derived profile labels and exactly reconstructed triangle buffers. A differing triangle order, vertex, normal or material leaves provenance unchecked. Record full/partial flush footprints, vertical offsets and separate elevations; do not infer deliberate penetration, overhang or structural adequacy from those observations. Existing lateral and multi-parent evidence remains separate. No hull or renderer policy changes.

## 0.6.89-development — Authored Gen 2 steam architecture roles

Declare functional roles on Gen 2 bulker, passenger and mail construction graphs. Record occupied single-level envelopes where the reviewed design identifies a cabin or saloon; keep machinery, casing, rail, glazing-bearing wall skins and other non-occupied structures distinct. Lower sheer-following profiles retain their original floor authority. Small collier island occupancy and ambiguous end enclosures are not inferred. Legacy R19 recipes retain their original declarations. An optional conventional-render diagnostic records protected-detail mask hits relative to the authored envelope and local floor profile; it does not assert typed door/window separation. No geometry or finishing changes.

## 0.6.88-development — Isolated collier donors and allocation inputs

Route superseded R19 hulls through a named explicit donor composer. R20 generation uses only R20 arrangement data; selection mechanics are shared. Keep donor assets, checksums, explicit selection, stored recipe replay and the R20 freeze tool. Partition authored holds directly before linked allocation; construct the editable bank reservation only for the final stations. The fixed-bank resolver remains necessary for graph edits and historical recipes. No geometry or finish change, and no historical placement switch.

## 0.6.87-development — Linked Gen 2 collier allocation

Activate the approved R20 linked hold and bridge-island allocation across seven layouts. Choose mast intent before solving the cargo run; reserve working strips and move the complete island support subtree with the hull transition. Preserve frozen hulls, R19 donors, seeded arrangement selection, finishes and small sizes. Historical placements replay from independent fixtures, not a runtime switch. Studio manifests identify the derived asset per candidate; no persistent hull cache. Exact targets are retained as compact geometry and indexed raster hashes.

## 0.6.86-development — Collier vocabulary consolidation

Store reviewed parts once per arrangement and build independent previews from the graph. Freeze R21 dimensions in R20 definitions. Keep only the three production mast modes. Remove unused r23_trim metadata. Historical experimental modes are no longer accepted by production equipment generation. R19 remains an explicit donor and regression path. Balanced placement is still offline.

## 0.6.85-development — Architectural support evidence

Extend the offline audit to parametric graphs, classified deck evidence, reviewed barge boom attachment and scoped Gen 2 role projections. Exercise mixed derived and base profile export through the Studio HTTP endpoint. No production recipe, rendering or hull policy change.

## 0.6.84-development — Linked cargo runs and explicit derived hull profiles

Share the fixed-bank capacity calculation and the complete longitudinal run solver in `house_design.cargo_space`. The latter allocates equal-length holds and structural separators jointly. Promote the reviewed R20 above-water deck profile clipping, reconstruction and indexed hull painter to `hull_profile.py`; retained R20 tools delegate to the same implementation. Explicit R20 graph recipes may attach the aft notch transition to the bridge island forward edge. The conventional renderer groups by resolved profile, retains the frozen base on a zero displacement, materialises derived assets into the render output for export and validates the collier's existing assembly and hold constraints. Normal generated recipes do not opt in; the balanced mast-clearance allocation remains a separate review study. No frozen hull edits, general Boolean CSG, arbitrary manual-paint transfer or persistent derived mesh cache.

## 0.6.83-development — Larger Gen 4 funnel clearance and collier cargo banks

Activate the owner-approved 0.6.82 three-native-unit clearance for Gen 4 GCV/bulker funnels of diameter at least 2.5 units, retaining two units for smaller funnels. Trim the forward edge of the lower accommodation only as far as its upper support and pre-setback reference permit; this recovers the additional cargo loss relative to the two-unit arrangement. Historical two-unit raster fixtures remain independent through test-only policy selection. Reviewed R20 colliers now resolve equal-length cargo hold banks from the bridge island and machinery edges; associated cargo mast placement follows the resolved hold gap or machinery strip. Exact reference dimensions and positions are preserved. No bridge station, hull or unrelated finish changes.

## 0.6.82-development — Approved Gen 4 funnel clearance

Integrate the reviewed 0.6.81 two-native-unit physical aft funnel setback in Gen 4 conventional GCV and bulker. Shared longitudinal clearance planning uses the cylinder diameter rather than the bounding span edge. Preserve the existing bridge span clearance, funnel dimensions and aft support limits; when necessary, reserve a forward helm position and extend its support fronts. Graph-owned cargo allocation follows the lower house. Preserve the historical fixture hashes via test-only replay of the old placement; add the approved native raster fixture. Larger funnel clearance and lower-house shortening remain separate review studies. No other family, hull, palette or shader policy changes.

## 0.6.81-development — Approved Gen 4 grey weatherdecks

Activate the reviewed 0.6.80 grey weatherdeck material on base and upper Gen 4 GCV/bulker accommodation; retain the original wheelhouse roof declaration. Reuse the common physical projected perimeter method and darken-only funnel contact shader. The full perimeter filter is explicitly scoped to these recipes and retains the existing legacy fallback for projections with insufficient evidence. Other families retain their reviewed policies. Brown remains available in the shared material vocabulary. No changes to vessel massing, funnel position or cargo allocation. Preserve historical Gen 4 raster hashes via test-only replay of the prior finish; add new approved indexed raster fixtures. The separate funnel setback study is not activated.

## 0.6.80-development — Gen 4 helm composition and tanker deck ownership

Activate the owner-approved 0.6.79 Gen 4 helm-anchor variants in mixed GCV and bulker generation. Keep the existing anchor/extended/tall arrangement cycle and add an independent bounded reference/forward/aft cycle; all nine combinations occur over nine consecutive ordinals. Reserve the helm longitudinally before emitting support nodes; retain the bridge length, setback, aft limit, funnel dimensions/position and fixed cargo margins. The old strength-zero arrangement is unchanged. The distribution and ±max(1, round(LOA × 0.022, 1)) native-unit ranges are provisional and intended for later vessel-specific design studies. Keep the actual resolved cargo envelope as the legacy compatibility snapshot. Gen 2 tankers now author their longitudinal deck boundaries as named graph edge references; both mast planning and fitting decal coordinates use the current edges, preserving the exact reviewed station records at the reference geometry. A render-local projection feeds the existing painter. Legacy unmarked recipes preserve fixed coordinates. No new shader or livery policy. Arbitrary reattachment, collision solving and longitudinal swept-mesh edits are not supplied by this migration.

## 0.6.79-development — Graph-driven forward cargo reservations

Gen 4 GCV and bulker hatch envelopes and Gen 2 GCV hold allocation now consume an authored forward cargo reservation on the house graph. The hull-fixed start and aft limit are preserved; the aft cargo boundary follows the supporting accommodation's forward edge, preserving the reference clearance and respecting the fixed hull limit. Gen 4 panel count and split policy are graph-owned, with the legacy cargo envelope retained for older consumers. Gen 2 hold length ratios, working gaps and mast/boom locations are remapped together only when the reserve changes. Independent overlay switches and existing reroll streams remain intact. Invalid reserve geometry is rejected, not silently clipped or suppressed. The unchanged reference geometry retains its exact equipment coordinates and raster output. This is a narrow longitudinal reservation, not a general hold collision, arbitrary graph-transform or boom-reach solver. No new massing policy is activated.

## 0.6.78-development — Graph-owned roof equipment

Geared-mail bridge signal masts and R124 liner/reefer crane assemblies and roof-mounted navigation masts now resolve fixed equipment through graph-owned vertical roof anchors. Preserve exact reference coordinates, line order, independent overlay switches and legacy recipes. No new massing or finishing policy. This contract supports vertical roof changes only; longitudinal reservations, boom reach and clearance after arbitrary graph edits remain separate design work.

## 0.6.77-development — Reviewed inland assemblies and graph-owned fittings

The twelve reviewed Gen 2/3 inland barge arrangements now use resolved graph geometry in production. Author actual supports for split bridge plinths, cabin-mounted exhausts, wheelhouse roofs, flagstaffs, access lockers and the 44px geared foremast. The boom is an explicit sweep-only attached component; preserve its original mesh representation and vertex order. Declare occupied storeys for the living/crew cabins and helm, not the roof, plinth or equipment. Each graph-owned optional component retains its original independent hatch, gear or mast visibility group; hidden components remain valid graph members. Legacy unmarked barge recipes retain their original path. No massing, shader or palette change, and no modifications to checksummed hull assets. Extend rigid translation to envelope-free sweeps; lateral attachment does not imply planar support evidence.

## 0.6.76-development — Remaining graph-backed production geometry

Gen 4 GCV and bulker, legacy passenger-derived mail and small Gen 2 packet recipes now use authoritative house graphs. Gen 4 bridge wings are authored as explicit symmetric fractional hull-beam bounds in the parametric graph. The compiler first resolves the existing supported core, keeps its chamfer and longitudinal span, and extends only the lateral outline; the old post-compiler mutation is removed. The bounds must contain the supported core and lie within the overall hull beam. This is the existing reviewed overhang policy, not a universal bridge-wing design rule. All legacy recipes without the authority declaration retain their former rendering paths. No change to massing, palette, shaders, equipment policies or frozen hulls. Tests exercise absent/stale preview snapshots, JSON round-trip, physical wing limits, graph-only raster response and mast attachment.

## 0.6.75-development — Resolved freight, steam passenger and RoPax graph authority

Gen 2 R124 liner and reefer recipes, both Gen 2 steam mail lineages, Gen 2 steam passenger recipes and Gen 3 RoPax now explicitly resolve their existing architectural graphs in production. RoPax projects authoritative parts into one private render-local recipe view for its legacy paint, rail and equipment consumers, rather than requiring an external preview snapshot. Legacy unmarked recipes retain the old path. Steam passenger and mail glazing rerolls edit graph-owned part decoration atomically, preserving support declarations and other node metadata and refreshing the derived compatibility snapshot. Existing geometry, equipment, dimensions and procedural appearance are unchanged. R124 and geared-packet equipment still uses separately authored fixed placement records; graph edits do not imply automatic equipment reattachment.

## 0.6.74-development — Physical rails, grounded motor funnels and steam freight graph authority

Activate the approved Gen 3 conventional freight physical funnel-occlusion rail filter and darken-only contact treatment (GCV, bulker, tanker and forward-house packet). Preserve the separate historical helm and livery reference hashes through scoped test-only replay; add the approved finishing raster fixture. Reviewed Gen 2 GCV, collier and tanker composers now make their existing resolved graphs authoritative for mesh generation. Generic mast attachment uses the same semantic role-to-renderer-name mapping for parametric and resolved authoritative graphs. Maintain reviewed dimensions, order, material choices, and compatibility snapshots; no further massing changes. Existing cargo reservations and family-specific arrangement algorithms remain in place.

## 0.6.73-development — Wheelhouse-led Gen 3 motor freight

Activate the owner-approved 0.6.72 longitudinal helm anchor distribution for mixed Gen 3 GCV, bulker and tanker recipes. Reserve the helm before emitting the supporting graph, retain the reviewed bridge length, upper setback, aft limit, widths, heights and stack size; constrain infeasible anchors to the available longitudinal interval. The reference-strength arrangement and separate forward-house packet grammar are unchanged. Cargo equipment resolves against the new free span. Add approved native raster fixtures and keep historical livery fixtures on their original massing via test-only replay. The P023 rail correction and P007 contact-shadow experiment are reviewed separately and are not active in this release.

## 0.6.72-development — Production storey finishing and parametric freight authority

The Gen 3 ferry painter now consumes authored occupied-level intervals for its saloon windows, doors and wheelhouse glazing. One full-envelope interval reproduces the existing single-storey layout; multiple authored intervals independently place apertures with the same reviewed cadence. Roof shading remains a physical component operation. The passenger-ferry navigation mast resolves its roof from the authored wheelhouse role instead of a part-name prefix; existing centreline mast geometry is preserved. Gen 3 GCV, bulker, tanker and packet recipes opt into the existing `house_graph` authority contract with explicit `kind=parametric-house`, resolving their already-authored support graph against the selected frozen hull. Studio compatibility snapshots are still derived. This activates the existing parametric compiler in actual rendering rather than replacing reviewed freight dimensions. No production massing changes. The independent longitudinal helm-anchor trial is an external review study, not a production option.

## 0.6.71-development — Production ferry graph authority

Gen 3 passenger, RoRo and bidirectional ferries now explicitly select `geometry_source=house_graph`. The conventional renderer validates and resolves the graph, rather than consuming its duplicate preview snapshot. Studio refreshes the snapshot on job submission for backward-compatible exports; old recipes retain their original rendering path. Author semantic roles at ferry component construction, propagate them through subdivision and new attachments, and declare one occupied native-height interval for each reviewed single-level saloon and wheelhouse after seeded envelope variation. Do not infer storeys for walls, equipment, visors or service casings. The RoRo anchor stage reserves its longitudinal helm before constructing support masses and uses that reservation for the reviewed covered-ferry funnel position; seeded envelope variation is still family-specific. Share the actual Studio glazing reroll implementation. Add native raster tests proving that the graph, not the snapshot, controls rendering. No new massing dimensions, shader or decal rules; no changes to historical fixture expectations.

## 0.6.70-development — Semantic roles and rigid shared assemblies

Introduce a common architectural role reader that normalises existing authored role labels and selected legacy component identifiers. Gen 3 ferry split and bridge variation use the reader, retaining existing seeded policies and geometry. Optional canonical `semantic_role` and ordered native-height `storeys` declarations are validated by resolved graph construction; no invented storey counts or automatic conversion of legacy graphs. Add atomic rigid vertical translation of multiple primary attachment roots, including shared roofs, explicit sweeps and authored storey intervals. Reject partial shared-support movement, invalid sweep envelopes and known absolute-coordinate decal metadata. The operation is deliberately not a general scaling or hull-clearance solver. Extend the architecture audit with explicit role provenance and unchecked storey information.

## 0.6.69-development — Explicit multi-parent support relations

Keep version 1 resolved graphs and ordered mesh geometry, adding optional `also_on` structural support IDs beside the existing primary `on` attachment. Validate missing/duplicate/cyclic edges across both relation types; do not infer declarations from overlaps. Covered Gen 3 RoRo and bidirectional ferry roofs explicitly declare their second side wall and (RoRo) forward bulkhead. Measure the coplanar union of declared supports separately from candidate support evidence. Guard legacy subtree transforms against partial multi-parent movement and unsupported swept geometry before mutation; preserve original mesh order. Correct obsolete Gen 2 passenger-only hull family assertion to require both passenger and mail. Historical ferry graph fixture hashes remain authoritative for all original fields; separately assert the additional support metadata. No new massing or rendering policy.

## 0.6.68-development — Approved bell-vent seating and physical support evidence

Activate the owner-approved 0.6.67 swept bell-vent correction for Gen 2 R124 cargo liners and reefers. Move sweep vertices and box metadata together with the after-store roof; the intended native overlap remains 0.08. Preserve the original reference-height variants, equipment and frozen hull assets. Add 24 current-production approval fixtures; the earlier rail, contact and reserved-livery snapshots retain test-only historical vent replay. Share rigid vertical reattachment with ferry roof subdivision and swept envelope extraction with freight station remapping and RoPax stack shaping. Extend the offline architecture audit to horizontal extremal facets of longitudinal sweeps, coplanar candidate support unions, labelled hull deck planes and sweep-envelope consistency. These are diagnostic observations, not universal design acceptance limits or inferred support graph edges.

## 0.6.67-development — Native support-surface evidence and catalogue baseline

Share longitudinal station slicing across seven conventional geometry and equipment modules without changing station ordering, tolerances or per-family placement. Share planar contact measurements in the Gen 3 ferry and RoPax builders, retaining reviewed coverage and vertical tolerances. Add sweep-aware native end-face support evidence and an offline architecture audit, without applying a universal support threshold or changing generated parts. Add an exact catalogue audit comparison command. At seed 19/ordinal 0 all 159 recipe records and 1,272 final indexed rasters match the prior release. An independent two-variant geometry sweep matches 318 recipes and 232 conventional compiled meshes. The support audit exposes stale swept bell-vent geometry when the R124 after-store height varies; correction remains review-only.

## 0.6.66-development — Reserved red funnel livery

Activate the owner-approved interim bright red funnel body ramp (180, 181, 182, 184) at material selection in conventional, freight, RoPax and specialised working-craft painters. Preserve black caps and neutral bands; chromatic bands use darker red tones. Retain the historic non-funnel cylinder treatment, including small barge exhausts. Do not recolour the completed sprite or change palette bytes, hull geometry, contact shadows, equipment or navigation lights. Add a catalogue-wide native ownership audit and retain scoped historical livery replay for existing approved reference fixtures. The reserved ramp excludes waterline indices 178/179 and navigation light 183. Neutral funnel materials are not reserved.

## 0.6.65-development — Funnel material profiles and palette ownership evidence

Consolidate existing legacy funnel tone selection and named material ramps without changing their indices or caller geometry. Add an offline cross-heading P026 diagnostic based on final indexed sprites and explicit component ownership, excluding equipment overlays. Shared chromatic indices are failures; neutral body/band/cap evidence remains unchecked because those roles are not independently identified. Add a separate reproducible palette study tool; no experimental recolouring is activated in production. Existing approved outputs remain authoritative. No validation suppression.

## 0.6.64-development — Approved freight contact shading and common support queries

Activate the owner-approved 0.6.63 darken-only funnel contact study in reviewed Gen 2 tankers, cargo liners and reefers. Retain the earlier rail correction, reviewed GCV and collier contact policies, and all component geometry. Preserve historical rail-only fixture replay and add native indexed raster/palette reference hashes for the twenty approved cases. Share native hull station/deck/beam extraction across nine conventional modules and the existing plan-containment/vertical-contact predicate across four house grammars, without changing caller tolerances or selection policies. These support checks remain conventional plan-based approximations, not general swept-roof support verification. Isolate comparator-owned Studio process groups on POSIX and terminate their workers during cleanup; retain parent-only fallback on other platforms.

## 0.6.63-development — Physical rail ownership at funnel occlusions

Activate the owner-approved 0.6.63 rail study in Gen 2 tanker and freight-layout roof painters. A visible funnel is not a descending weatherdeck edge: retain only physical perimeter candidates adjacent to visible funnels where the planar projection is established. Retain genuine perimeter rails, existing rail ownership, deck materials and all geometry. Share the roof projection test and existing eight-neighbour mask helper. Preserve the legacy rim when projection evidence is insufficient. Freeze ten approved and ten extended same-policy reference recipes. Wider funnel-contact shading remains review-only.

## 0.6.62-development — Approved GCV grounding and shared support infrastructure

Activate the owner-approved 0.6.61 deep funnel contact-only study for the reviewed Gen 2 GCV composer (all six LOAs). Retain all geometry, body livery and rail policy. Freeze the eight reviewed recipes' native sprite hashes. Move the common resolved support graph writer and symmetric station shell builder out of passenger-family code; preserve legacy import aliases, support selection and per-caller station tolerance/uniqueness policy. Share the legacy banded steam funnel body painting across GCV and both collier painters without altering their ramps or cap treatment. Further contact-shadow trials remain review-only.

## 0.6.61-development — Shared component plans and material profiles

Consolidate conventional chamfered box footprints and prism rings across mesh, house support and surface queries, plus recessed hold and coaming section geometry across freight and collier planners. Centralise reviewed indexed house/deck material profiles and native checkerboard phase without changing palette indices or family choices. Preserve authored polygons/sweeps, part order, dimensional policies and all frozen hulls. Add component geometry contracts. GCV deep contact-shadow activation remains a separate review-only trial; no intentional production raster change.

## 0.6.60-development — Approved RoPax navigation-light grammar

Activate the 0.6.59 reviewed physical pair with dark lateral backing, native aperture clearance and minimum-disruption aperture planning. Owner approved all 14 sampled placements and leading-pane adjustments. No intentional hull, geometry, equipment or material changes; other vessel-family light painters retain existing behaviour. Reuse unchanged aperture fits and masks during the reservation search; consolidate eight-neighbour clearance in the existing collier and freight painters. See design-review/grammar for validation scope.

## 0.6.59-development — Working craft lighting and navigation evidence

Consolidate the reviewed continuous light profile and indexed ramp application across fishing, deck cargo and steam working renderers. Extend offline RoPax P017 evidence to actual aperture and backing positions on the composited raster, including known door frames and hull openings. Record the Gen 3 dark backing precept. Navigation-light reservation trials remain review-only; no intended production raster, recipe or hull change.

## 0.6.58-development — Shared lighting, apertures and companionways

Retain the historical lighting quantisation while migrating seven modules to the common shader helper. Share native rectangular fitting with barge and reviewed collier profiles; move collier and freight companionway planning and polygon distance queries out of family painters. Keep existing fit scores, thresholds, palette choices, placement order and legacy aliases. No intended raster or geometry change. Navigation-light anchor experiments are review-only and are not activated in this release. See design-review/grammar/AUDIT.md.

## 0.6.57-development — Systematic visual regression and shared freight shading

Detect repeated directed palette transitions across headings and generation/family cases; inspect existing final funnel-contact overlay evidence for lightening and coverage changes. All non-exact comparisons still require review. Label experimental shader comparisons distinctly. Consolidate R124 final funnel and wall tone operations into existing shared shader methods while retaining the reviewed profiles, masks and contact modes. Share native aperture placement across three freight finishing passes. Add opt-in P007 contact-surface and darkening checks. No intended raster, palette, hull or recipe change. See design-review/grammar for limits.

## 0.6.56-development — Naval grammar foundations

Capture P001–P035 and amendments, audit existing generation paths, recover rail/wing rules, integrate provisional visual comparator and independent design quality tool. Share reviewed roof ownership across RoPax and freight without fabricated material/role proxies; extract repeated aperture layout and local-axis house lighting without altering legacy profiles. Validation is opt-in through `tools.check_design`, defaults to warn, supports strict/off and evidenced per-check exceptions. Coverage is partial; no new hulls, livery changes or intended sprite changes. See `design-review/grammar/` for scope and verification.

## 0.6.55-development — Gen 2 steam working craft

Activate F061–F085 trawler house/gear/face finish templates (44–96px), including F083 raised bridge at 96px, and a fourth provisional 44px single-storey adaptation. Enable Gen 2 Deck cargo (44–112px) with U014–U025-derived tender arrangements. All funnels plumb; T140 notch explicit-only; T148 reserved. New runtime module and seeded templates, no study monkeypatching or frozen hull changes. Production retains reviewed face finish rather than generic hint overpaint. Tested 36 normal previews, explicit notch, F083 eight-heading reference equality, glazing reroll, 37-vessel export and two Gen 3 smoke previews. See steam-working design-review case for limitations.

## 0.6.54-development — Activate R26 in production

Corrects 0.6.53, which shipped the R26 painter but omitted its production activation flag. The R20 collier composer now sets D for 80/96 and C for 112/128 on the wheelhouse part and resolved graph, for both auto and explicit R20 selection. Legacy R19 and other families are unchanged. No geometry changes.

## 0.6.53-development — Collier wheelhouse decal grammar integration

Integrates the R26 wheelhouse decal grammar for the reviewed Gen 2 collier/mini bulker family. Wheelhouse windows are now strictly two pixels high and one to two pixels wide, set below the roofline, aligned with the door head, and grouped with one-pixel end pillars on bow-facing faces. Narrow projected side faces fall back to a door-led treatment instead of clipped glazing. No hull, hold, funnel, mast or poop geometry changes are introduced by this release; the change is purely a production decal-grammar integration for the fixed reviewed collier houses at 80–128 px.

## 0.6.52-development — R25 upper poop production integration

Corrects the incomplete 0.6.51 archive. Both 112px R20 layouts now select G (B4, lowered cabin) or H (B5, open poop with locker) in the production composer. E uses the reviewed working-deck dimensions; A uses a compact transverse fitting group. Lower house envelope, rails, funnel, hull, holds and R23 masts are unchanged. The recipe label identifies the selected finish. Other sizes and legacy layouts retain their existing geometry.

## 0.6.50-development — Collier R23 freeze and 112-E casing repair

Approved mast/roof modes: 80 P, 96 P/Q/T, 112 and 128 Q/T. Equal holds retain the R23 mast clearances. All six 112-E stern arrangements extend the boiler casing forward to a 1.1-unit margin from the lower machinery-house front; the funnel and rear cabin remain fixed. Original hull sweeps, H funnel and R22 hold finish retained. Other stern layouts unchanged.

## 0.6.49-development — Collier funnel H and hold finish

R21 H is fixed for all R20 collier arrangements (45% larger diameter, funnel top 2 canonical units above the actual wheelhouse roof, reviewed cylindrical finish). R22c applies one light-to-dark projected-depth ramp across the open hold aperture with aligned procedural internal stiffener shadows, and projection-aware exterior ribs. E4 coaming geometry, lip, palette index and all hold allocations are unchanged. The explicit R19 route and other families retain their prior rendering. See the R22 design-review case for validation and reproduction.

## 0.6.48-development — Original-sweep R20 collier deck profiles

Default Gen 2 Mini bulker at 80/96/112/128px now uses shortened forecastles and equal-hold layouts: 80 B/E (two), 96 E/A (two/three, provisional), 112 A/E (three/two), 128 A (three). The seven deck-profile meshes share the four existing R19 plan sweeps; station data, vertical deck datums and nominal dimensions are unchanged. Forty seeded house/stern/layout combinations retain every R19 architectural finish. E's forward rail return follows its extended machinery deck. E4 coamings and forecastle mast retained. R19 remains explicit-only; 44/64 and other families are unchanged.

## 0.6.47-development — Review sheet overflow repair

Sam-style review cells retain their original dimensions unless a native sprite exceeds them. The sheet then expands without resampling or clipping. The normal Studio route shares its crop layout across base, hinted and editable layers. No vessel geometry, palette or rasteriser changes.

## 0.6.46-development — Reviewed Gen 2 steam colliers (R19 E4)

Default Mini bulker generation at 80/96/112/128px uses four frozen collier hulls, 26 seeded house/stern combinations, fixed equal ribbed holds abutting the forecastle, tall stepped foremast, white aft rails and optional aft service cabins at the two larger lengths. E4 coaming thickness 1.20, lip .65, index 150. Opt-in face-local shaders and decals ported from the study. 44/64 and explicit legacy hull selections retained. All 32 E4 reference rasters match exactly. See the Gen 2 collier R19 case for validation scope and limitations.

## 0.6.45-development — Gen 2 frozen trawler renderer repair

Fix the 0.6.44 fishing renderer crash on the new T136 mesh roles and projection. Frozen hull ray hits use the original centre and heading scales, and the accepted indexed hull rasters supply exposed hull/deck pixels. Existing house/gear grammar is retained with interim beam/deck-height fitting. T140 is explicit-only at 80px; T147/T148 are retained as reserved hulls with no active family. Gen 3 fishing continues through its original renderer. No final accommodation/gear study.

## 0.6.44-development — Interim Gen 2 steam working hull freeze

T144/T145/T136/T146 selected as default 44/64/80/96px trawler hulls; T140 optional notch. This release had an incompatible fishing render path, corrected in 0.6.45.

## 0.6.43-performance-study — Experimental generation throughput

Persistent spawn process pool, configurable worker count (no previous eight-worker clamp) and configurable hull batches (`--batch-size`, default 2). Independent batch output directories prevent manifest/file collisions. Mesh cap orientation and triangle cross products avoid repeated NumPy dispatch. Hull section calculations are cached by geometry inputs with a bounded cache, returning independent list containers. No new dependencies or deliberate rendering changes. On a four-CPU-quota benchmark, warm Gen 3 GCV generation of 48 vessels (two headings and semantic hints) fell from 14.93s to 3.52s. Seeded recipes, all 2,400 PNGs and all 48 house mesh arrays matched the baseline for that page. Reproduce using `python -m tools.benchmark_ui --workers 4 --counts 4,4,8 --out /tmp/ahab-benchmark.json`. The first run uses whatever disk cache is present; repeat in a disposable checkout without `.ahab-cache` for cold measurements. This is an experimental build, not a fully validated production release.

## 0.6.42-development — Gen 2 mail packet integration

Normal Gen 2 Mail adds the 68 reviewed M11–M22 packet arrangements, with six mail-only hull entries, tangent raised forecastles at 80–128px, independent white/hull-coloured bulwark paint and C1/C2 glazing. Existing passenger-mail forms remain selectable. Forecastle houses, inset steering houses, enclosed poops, covered promenades and ungeared signal masts are admitted as validated discrete combinations. The composer and Studio use the same routes; equipment geometry is attached to the arrangement. See the Gen 2 mail design-review case. All 544 packet native renders and export rows validated.

## 0.6.41-development — Gen 2 freight architectural and industrial finish variation

R124 expands the normal 80–128px Packet cargo and Reefer pool to 24 choices per LOA/family: four stations, two stern treatments and three architecture profiles. 112px and 128px house stations now have disjoint ranges. Reefer gear is supported by dedicated taller refrigeration houses with face-local intake decals; cargo liners retain lower machinery plinths. Broad-low and stepped-high profiles vary wheelhouse dimensions, service-house height and funnel height, with a single command deck on the broad-low 128px profile. R118 ledges, R107 glazing/lights and R114 rail consolidation remain. Gear shading, hatch segmentation and face-contained stairs are extended. All 192 geometry recipes pass focused tests; 32 representative recipes rendered in SW/E/NW. Frozen R99 hulls and 44/64px generation unchanged. See R124 design-review case for scope and reproduction.

## 0.6.40-development — Gen 2 freight arrangement grammar

Normal Packet cargo and Reefer generation at 80–128px now uses the R123 arrangement grammar: four size-specific command-deck stations, two stern treatments, R118 bridge ledges, R107 glazing and lights, and R114 joined roof rails. Cargo banks are allocated before hatches and gear, with native minimum openings and fixed crane footprints. One arrangement selects the size-specific reference with flat afterdeck; mixed mode cycles eight choices. The original R99 hull and arrangement library remains unchanged and available through its existing Python loader. R123 uses A-derived accommodation massing; former B/C arrangements are not in the normal R123 pool. See the Gen 2 cargo liner design-review case. Smaller sizes are unchanged.

## 0.6.39-development — Gen 2 freight integration

Normal Packet cargo and Reefer generation now use the R99 frozen native hulls and arrangements at 80, 96, 112 and 128px, with the R99 semantic finish integrated into the renderer. The default pool excludes the two experimental arrangements. Reefers have grey working decks, white hulls and dark hatches. Smaller packet sizes retain legacy recipes; smaller reefers are not enabled. The geometry remains frozen while finishing and clearance review continue.

## 0.6.38-development — R99 freight mesh freeze

Frozen 12 Gen 2 cargo liner/reefer arrangements (80–128px) in a checksummed native geometry library, including resolved paired equipment. Explicit geometry preview command and discrete candidate selection; experimental finish and smaller sizes remain separate. Normal family generation and existing hull vocabulary are not replaced. See the Gen 2 cargo liner design-review case.

## 0.6.37 — Reviewed Gen 2 motor barges

Added the six Gen 2 inland barges using the reviewed hull family, charcoal finish, timber wheelhouses and ribbed holds. The four larger sizes use split accommodation. The 96 and 128 px versions include the rounded stern cabin and access fittings. Legacy barge hulls remain available by explicit selection.

## 0.6.36 — Reviewed Gen 3 motor barges

Automatic Gen 3 inland barges use the reviewed 44, 64, 80, 96, 112 and 128 px hulls and structures. Use a warm deck with semantic hints and enable holds, gear and masts to reproduce the reviewed sheets. Holds and fittings can be switched off independently. Explicit legacy hull selections and Gen 2 retain their existing recipes.

## Gen 4 conventional cargo

Choose **Generation 4 → Freighter (GCV) or Mini bulker → Default compatible hulls**. All six sizes are supported. **One arrangement**, grey deck, hatches on, cargo equipment off and navigation masts on reproduce the reviewed designs. Mixed arrangements vary the house within bounded dimensions. Hatches/holds are independent optional layers: switching them off does not change the hull or accommodation. Cargo equipment is available at 80 px and above.

## Shared house grammar (0.6.14)

Studio generation now uses house graphs for Gen 2/3 GCVs, mini bulkers and packet vessels; Gen 2 passenger vessels; Gen 2/3 mail vessels; and Gen 3 passenger, stern-loading and double-ended ferries. Gen 4 conventional cargo keeps its established support-graph implementation. Select the family normally: no study CLI is required. Install updated requirements (Shapely 2.x is now required for polygon validation and subdivision).

For the reviewed Gen 3 ferry anchors choose **One arrangement**, grey deck, hatches/gear/masts off. In mixed mode, seed 4100 and the first candidate reproduce the corresponding round-4 arrangement on the reviewed default hull. Use **Reroll windows** to change glazing alone. Inspect includes unpainted mesh and face-decal rows; exported graph-based vessels include a canonical house NPZ mesh and the editable graph in `house-geometry/`. Holds and handling equipment remain independent layers.

The older freighter grammar is an extrapolation from the retained steam-coaster studies, not a pixel-identical reproduction of every historical recipe. See `design-review/house-integration.md` in the development distribution for the scope and constraints.

## 0.6.15 maintenance

Freighter support-graph sampling no longer emits duplicate longitudinal stations when a computed footprint endpoint coincides numerically with a hull station. The mesh kernel still rejects invalid contours. The Studio version header is corrected.

## 0.6.16 production pixel hints

Pixel hints are applied by default when generating supported vessels, including fishing and deck cargo. Hovercraft use their existing unhinted renderer. Under **Generation options**, uncheck **Pixel hints (production)** before generating a diagnostic batch without hints. Rerolls and eight-heading inspection inherit the candidate recipe's mode; exports use that mode automatically. Existing runs retain their original recipe settings. The base and editable overlay files remain available, and the export includes a `production/` directory containing the final sprites and sheet for each vessel. The `/api/generate` parameter `pixel_hints` accepts a boolean or `semantic`/`off`; the legacy `/api/pixel-hints` diagnostic route remains available.

Frozen hull ray-hit maps are cached lazily per hull, heading and renderer revision in `.ahab-cache/hull-surfaces/`. This cache is reusable across runs and server restarts, never included in the distribution or exports, and can be deleted while the server is stopped. Geometry and renderer changes invalidate the maps. Fishing and deck-cargo renderers additionally reuse the final mesh's existing surface hits. Hint painting still runs for each candidate, and diagnostic layers are retained.

## 0.6.17 Studio workflow

The Studio starts with the catalogue's supported family/generation matrix and the full-range view (four variants per size). The single-size view defaults to 16 variants. Generation remains explicit. The routine controls sit above the gallery; hull overrides, composition, seed, overlays, hint diagnostics, eight-heading generation and reroll hull policy are under **Generation options**. Native-resolution previews are unchanged, with production hints on by default. The full-range table retains one column per size; single-size candidates use a wrapping grid. **More** exposes individual layer rerolls and recipe labels. Vocabulary pages and eight-heading Inspect are retained.

Each family/generation/size view has its own browser-persisted gallery and generation settings. Returning to a family/generation restores its most recently used size. **Keep** protects a slot from both Generate and Reroll; **Export** selects it for export independently. Regeneration retains kept candidates, even if the requested count decreases. Replacing a candidate clears its export selection. Rerolls inherit the source recipe's composition and heading count; the keep-hull control is an explicit reroll policy. Generate uses the displayed seed; use **New seed** or Reroll for new random samples.

The new browser state stores run/recipe references instead of full geometry. It migrates the 0.6.16 saved gallery, setting both Keep and Export for previously selected candidates. Keep the existing `runs/` directory when updating the local checkout. If saved run files are unavailable, the Studio reports the missing candidate count and restores those still present. The old storage key is left intact. Galleries and exports remain scoped to the active size view. The generator and renderer APIs are unchanged.

Optional UI regression (requires Playwright and Chromium, separate from runtime requirements): `python tools/test_studio_ui.py`. This exercises the real HTML in Chromium against fixture API responses; it does not replace the renderer regression suite.

## 0.6.21 reviewed hoverzellepins

Passenger and freight studies are integrated into ordinary Gen 3 Studio generation at all six lengths. Passenger architectures are selected by the frozen hull's length and beam: compact single-duct, coastal twin-duct or broad channel open-propeller. The original 80B vehicle hull remains explicitly selectable with the legacy generator. Utility craft and saved historical recipes retain their existing renderer.

Automatic freight generation selects the platform hull for the requested length. Smaller craft have compact centred rear houses and a substantial forward loading deck; wider craft at 96–128 px have mirrored continuous or stepped side machinery and raised forward bridges. Alternative compatible hulls remain selectable. The composer uses deterministic component seeds and validates deck support, cargo reservation, propulsion clearance (including compressed headings), collisions and symmetry.

Production hints include the reviewed roof and propulsion treatment and distinct cargo/service deck surfaces. Enable **Hatches / holds / deck cargo** for the optional proxy payload. Exports include `permanent-mesh.npz`, the combined `mesh.npz`, `cargo-mesh.npz` when loaded, face decals, separate hint layers and unloaded/loaded cargo overlay sprites. The payload is an illustrative freight proxy, not calibrated ISO cargo. No new dependencies or frozen hull changes.

## 0.6.22 reviewed utility hoverzellepins

Ordinary Gen 3 Studio utility generation now uses six bounded, independently seeded massing topologies: patrol, survey, compact response, split-bridge forward well, bow-loading and side-loading. Eligibility is determined from the frozen deck footprint, length and beam. Larger rear-house response variants are excluded from automatic generation to avoid duplicating freight. Split-bridge and lateral access geometries remain symmetric.

Reviewed round-2 face decals and roof/propeller shading are used, with grouped glazing, closed cargo-door panels, stowed ramp geometry and distinct working/service/loading deck textures. Glazing rerolls do not change geometry. An optional low cargo proxy is restricted to a clear work or service zone, independent of the permanent mesh; it is not a reviewed mission-equipment or ISO-container model. Cargo doors are face decals, not apertures. Saved historical recipes retain their existing renderer. Passenger and freight generators and frozen hulls are unchanged.

## 0.6.23

- Gen 3 tankers share the complete seeded aft-house grammar of Gen 3 mini bulkers and the conventional GCV hull catalogue. Tank access and pipework remain tanker-specific.
- Removed the Gen 3 80 px Low deck lighter from the active catalogue, geometry vocabulary and review sheets. The North Sea supply vessel remains available.

## 0.6.24

- Gen 3 GCV, mini bulker and tanker share an aft-only, size-dependent motor-freighter house grammar. Two storeys at 44–64 px, two or three at 80 px, three at 96–128 px. Lower and intermediate accommodation scale in native dimensions; independently seeded envelope, tier setbacks, breadth, bridge and funnel geometry. No extended/inset low-house layouts. Tanker deck equipment remains separate.
- Retired the Gen 3 96 px deck carrier and Gen 4 112 px module carrier. Gen 3 deck cargo has no 96 px hull until a replacement is approved.

## 0.6.25

- Restores Gen 3 96 px deck cargo with a newly authored offshore hull between the retained 80 and 112 px references. 27 px beam, deck elevation 7.7, raised forecastle 3.9, working-deck bulwarks 2.5. Both retired lighter silhouettes stay deleted. Uses existing deck cargo house and overlay machinery.

## 0.6.26 — Gen 2 passenger recovery grammar

Gen 2 passenger automatic and continuous-hull selection use the G/H recovery-study foundations at 44–128 px. Twelve new passenger-only frozen hulls preserve the reviewed lower saloon and swept white full-storey side walls; all previous hulls remain available by explicit selection. The original taller 44 px design is deliberately provisional, retained by request. The later narrow/single-storey experiments are excluded.

`src/house_design/steam_pax.py` generates I/J upperworks on G and K/L on H, with independent component seeds and bounded support fitting. One funnel at 44–64 px; one or two at 80–128 px. Funnel positions are fitted to available roof footprints. The underlying study generator is retained as executable production code, not a collection of final recipes. Cargo and crane overlays are disabled for these passenger vessels; the navigation mast is optional. Period funnel colours, swept side-wall geometry and face-native decals are opt-in by part/recipe. Mail and other families retain their previous grammar. Some original dark hull/bulwark junction marks remain. The full eight-heading regression run did not complete within the available time.

## 0.6.27 — passenger weather decks and family grammar defaults

The Family grammar study checkbox is retired. Its mail cargo/gear rules, grouped passenger/mail glazing defaults, Gen 3 packet service structure and deck-cargo massing/service marks are now part of ordinary composition; the separate House decals selector remains available. Old recipe flags remain readable for cargo equipment compatibility.

The Gen 2 G/H passenger foundations are unchanged on disk. `steam_weather.revise_foundation` lowers the first white storey by 1–2 native geometry pixels before the I–L upperworks and funnels are resolved. Side-wall windows are vertically centred against the local deck height. Solid fore and aft weather-deck plates close the open ends, with an inset working surface and a shallow white perimeter instead of fine rails. The inset is clamped vertically at shallow ends to keep the plate above the original deck. The warm/grey deck selector applies to these surfaces. Optional navigation masts are seated on the new weather deck. The 44 px hull remains the previously retained taller foundation.

Run `PYTHONPATH=. python tools/study_0627_pax.py OUTPUT` to compare the four 1/2 px reduction/inset combinations with the unchanged control and production defaults. The comparison uses one G/J arrangement per size, seed 42, SW and S headings, no masts. Production settings use size-dependent reductions and inset values. No frozen hull meshes have changed.

## 0.6.28 — Gen 2 passenger geometry E and period glazing

The twelve G/H passenger-only frozen hulls now have 2 native pixels less beam and a near-vertical stem (0.5 px longitudinal rake displacement). Their IDs and heading scales are retained; their hull checksums and preview sheets have been regenerated. Other frozen hulls are unchanged. The original foundation JSON remains in authoring coordinates: `steam_beam.fit_recipe` fits the resolved geometry, including polygons, swept side walls, weather-deck outlines and funnel centres, to the revised hull. Funnel diameters, storey heights and longitudinal architecture are unchanged. Do not reuse recipes or cached runs from 0.6.27 with these revised hull IDs.

`steam_glazing` adds separate first-storey and second-storey face patterns, based on the small lower lights and denser tall upper panes of the supplied steamer references. Regular and grouped patterns are selected independently of architecture; Studio's Reroll windows action switches between them without changing mesh vertices. The more open pattern remains available for studies only. Bridge glazing and roof treatments are unchanged. No new dependency.

The decal study uses four treatments on six saved geometry-E recipes, in SW and S views. All 48 views rendered. The new geometry and glazing tests passed; the wider regression run timed out. No full Studio HTTP/export or all-heading assembled-vessel regression is claimed.

## 0.6.29 — Gen 2 mail sectional accommodation

- Shared the twelve existing Gen 2 Pax geometry E hulls, unchanged, including headings and palette assets. New Gen 2 mail generation uses only these foundations.
- Reviewed forms F (continuous flush and covered aft), G (divided on larger vessels), I (stepped flush and covered stern), J (divided flush and covered stern). F/G at 44–64 px; F/G/I/J at 80–128 px. H and K–M not integrated.
- `src/house_design/steam_mail.py` contains the study-derived reusable hull-fitting, support and clearance rules, component seed streams, and face decal treatments. Cargo reservations and derricks are separate from house geometry. Covered companionways use actual inset walls and supported deck plates.
- C1/C2 independent face glazing rerolls; timber wheelhouse preserved. Cargo and mast overlays retain the study gear conventions; mail uses one or two holds depending on topology.
- Existing Pax and other family rendering paths are unchanged. Historic recipes can still be rendered using their frozen hulls, but new mail generation uses the shared hulls.

## 0.6.30 — Gen 2 GCV steam coaster

- Normal Studio generation now uses the reviewed compact aft-house grammar on the six unchanged coastal Gen 2 hulls. Seeded lower-house masses, bridge breadth, service room, house placement, hold rhythm and cargo gear; independent face-local door/bay and deck finish selection.
- Preferred deck-colour weather decks with pale edging; warm alternative. Hatch, gear and mast layers remain independently exportable and rerollable.
- Runtime modules: `src/house_design/gcv_g2.py`, `src/house_design/gcv_g2_decals.py`; runtime template data: `vocabulary/gcv-g2/`.
- [Complete native studies and validation](design-review/cases/gen2-gcv/README.md). 132 seed/ordinal cases and 96 integrated all-heading native renders checked. Earlier Gen 3 ferry fixture mismatches remain; no loaded-cargo-state validation.

## 0.6.31 — Gen 2 collier

Native seeded split-house bulk coaster grammar on the unchanged six Gen 2 hulls. Forward bridge island and aft machinery casing, independent holds, navigation masts and deck gear; no cargo derricks. See `design-review/cases/gen2-collier/README.md` for the full study and validation.

## 0.6.32 — Gen 2 collier weather-deck finish

Prefer deck-colour inset roofs and pale crowns/rails on collier machinery and support structures.

## 0.6.33 — Gen 2 freight house calibration and collier hull continuity

- Size-dependent house proportion corrections for GCV and collier: modest on smaller hulls, increased depth and height on larger hulls; same shared Gen 2 hull vocabulary.
- Collier lower island extends aft within the cargo reservation, with a raised hull-following foundation at 80–128px, authored as part of the house mesh. Native semantic contact treatment transfers the old lip contact pixels to the house layer and matches nearby hull-side palette indices. The frozen hull layer is not edited.
- Inset, divided wheelhouse glazing and optional seeded external stair decals, with projected stair paths in oblique headings. GCV receives the inset glazing treatment without collier foundation geometry.
- Native generation and renderer code, not study-time monkey patches. Independent hatch and mast definitions retained.
- [Release validation, rules and study history](design-review/cases/gen2-freight-0633/README.md).

## 0.6.35 — Gen 2 tanker house integration

- 44 px uses the existing Gen 2 GCV aft-house geometry and painter, without freight hatches or cranes.
- 64–128 px use collier-derived split houses, with independent forward and rear donors, hull-grounded shoulder placement, and proportional bridge and machinery envelopes.
- Optional unrigged masts; standard and parcel tankers only. Tanktop and pipework remain manual.
- Rounds 30–32 (219 native heading renders), metrics and profile charts are retained in the development archive. Four targeted tanker regression tests cover the new grammar. Shared hulls and other vessel composers are unchanged by this release bump. Full regression and browser testing remain outstanding; see [tanker study notes](design-review/cases/gen2-tanker/README.md).

## 0.6.34 — tanker restart development candidate

Collier-derived Gen 2 tanker house geometry and face decals, with retained tanker GA branches. See `design-review/cases/gen2-tanker/README.md`.

## 0.6.34 — Gen 3 RoPax ferries

Choose **Generation 3 → RoPax ferry**, then All or 80, 96, 112 or 128 px. The new family is separate from the existing RoRo and double-ended ferry families, preserving their recipes. Mixed arrangements vary the bridge-led architecture, roof and ramp finishes, glazing and doors, funnels, deck equipment and short/radar masts. Keep hull during house rerolls; individual overlays can be enabled independently. Production hints remain the default. The four B/B3 hulls are compiled render-clipped reference assets, not station-sweep regeneration targets.

See [the integration notes](design-review/cases/gen3-ropax/README.md) in the development distribution for verification, rendering contracts and limitations. Run `python -m unittest tests.test_0634_ropax` for the targeted regressions and `python -m tools.validate_ropax <output-directory>` for the seeded sweep.
