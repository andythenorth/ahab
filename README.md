# Ahab Variant Studio 0.6.1 — optional pixel-hint pass

## 0.6.1

- **Render pixel hints** adds one shade of underside separation, dither at tonal transitions on curved shell faces, dark funnel caps and a Sam-style waterline. The Project carrier has a separate continuity repair for its thin stripe.
- The optional overlay includes a red 42/43 wheelhouse roof marker and small surface-fitted marks where visible. Inspect and opted-in exports include separate indexed roof-marker and fitting layers. The combined overlay already includes both layers. To recolour a roof, use its marker layer as the mask over the hinted sprite.
- New 128 px Project carriers use the 24-unit frozen hull with a 19-unit lower house to clear the rail. The 28-unit hull remains selectable for existing recipes.

## Generating and exporting

Each non-hovercraft candidate has a **Render pixel hints** action. It creates a separate full-heading preview with a checkerboard deck, hull shading and painted details. Base candidate pixels and geometry stay unchanged. Compare base, applied hints and the transparent indexed overlay in Inspect, then choose **Include hints in export** for each candidate. Export includes the unchanged base plus the applied sprite and editable per-heading overlay files. Hints use native 1× DOS palette indices and are currently unavailable for hovercraft.

The pass keeps the study’s brown 71/72 deck checker, purple topsides and lips, and semantic edge shading. Conventional ships and barges also use the study’s accommodation contact shading. Fishing and deck cargo use their own raycast hull surfaces with the same checker and edge treatment. Original grey selects a grey checker while retaining the study’s purple hull treatment.

Launch with Python 3: `python3 -m venv .venv`, `./.venv/bin/python -m pip install -r requirements.txt`, then `./.venv/bin/python -m ui` (local server on port 8765). Generations 2 and 3 for earlier families; generation 4 is enabled for deck cargo only. All earlier vessel families remain available.


## 0.5.7 deck cargo size completion

- Both generations now support 44, 64, 80, 96, 112 and 128 px. Added a Gen 3 128 px traditional heavy project carrier (single funnel, rounded working stern), and Gen 4 44 px compact modern workboat (paired exhausts, short raised forecastle).
- Fourteen frozen hulls, 28 accommodation arrangements. No previous frozen assets changed. Native 1× only.
- See `extend_deck_cargo_hulls.py`, `test_deck_cargo_v057.py`, `test_http_v057.py`, `TESTS-v057.md`, and `review/v057/`.

## 0.5.6 deck cargo vessels (historical)

- Project cargo carriers, deck lighters, offshore supply and multipurpose service vessels share one `deck-cargo` family. Gen 3: 44, 64, 80, 96, 112 px; Gen 4: 64, 80, 96, 112, 128 px. No additional size derivatives.
- Twelve unchanged study-v2 hull meshes and their indexed base sprites are frozen and checksummed. Each has its original accommodation and a discrete alternate with a narrower, shorter wheelhouse and contrasting house form. Three glazing treatments. Native projection and false-colour material ramps are preserved.
- Hatches / holds / deck cargo enables illustrative pipe or module loads. Cargo equipment enables removable gear (none, winch, crane, knuckle boom, heavy crane, size-restricted). Fixed protective coamings and stern fittings remain. Navigation masts are disabled for this family. Cargo, gear and windows may be rerolled; changing gear can change the available cargo footprint. The empty row omits cargo while retaining selected equipment.
- All eight headings fit standard 900×109 Sam rows; preview remains 273×86. Export includes the recipe, assembled and empty meshes, indexed layers, frozen hull and family catalogue. Native 1× only.
- `deck_cargo.py`, `deck_cargo_geometry.py`, `vocabulary/deck-cargo.json`, `build_deck_cargo_hulls.py` (offline importer of the prior study results), `test_deck_cargo.py`, `test_http_v056.py`, `TESTS-v056.md` and `review/v056/`.
- No previous frozen assets changed. Accommodation alternates are modest, cargo proxies are simplified, and no comprehensive collision audit or in-game testing was performed.

## 0.5.5 freight hovercraft correction

- Paired wheelhouses are wholly forrard of the forwardmost propulsors, including their nacelle envelopes in compressed headings. Optional mirrored machinery rooms occupy the old inter-fan house bay. Separate wheelhouse component IDs keep glazing confined to each cabin.
- Elevated aft bridge uses twin rear propulsion only, on 80–128 px bases with beam at least 28 px. A broad 6–8.5 px high machinery deck supports the taller (at least 6.4 px) wheelhouse; machinery uses the existing mint ramp with separate vent decals. Cargo remains forward of the machinery deck.
- New recipes for these two layouts use grammar version 6; historical saved recipes remain inspectable. Reroll to obtain the corrected geometry. All other layouts retain their existing primitive definitions; the larger freight layout selection changes where newly eligible.
- See `test_freight_055.py`, `TESTS-v055.md`, and `review/v055/`. Earlier review sheets are historical. No new frozen hull assets or modifications to fishing vessels.

## 0.5.4 fishing vessels

The existing `trawler` family key is retained for compatibility, but the UI calls it **Fishing vessel**. Gen 2/3, 44–96 px. Eleven revised study hulls are frozen; upper topsides are straighter and freeboard reduced by 0.9 px at 44–64 and 0.7 px at 80–96. Each base has two explicitly authored house/deck arrangements, two helm profiles and three glazing styles. Fishing gear includes winches, solid trap stacks, seine drums, booms, gallows and stern portals. Small fish-hold covers replace cargo hatches. No rigging or factory ships. The old trawler hulls are explicit selections only. All pre-existing hull files are unchanged.

Layer order: base, house, hatches, gear, masts, windows. `no-windows` contains the shaded assembly without glazing. The standard Sam cells remain unchanged. Existing overlay controls enable fishing gear and independent window rerolls; hatches, gear and mast seeds select limited discrete equipment variations. See `review/v054/`, `test_fishing.py`, `TESTS-v054.md`. `build_fishing_hulls.py` is offline-only; do not run it on the populated catalogue. The authoritative frozen base dimensions are in the hull specs; the vocabulary JSON retains the study anchor dimensions plus the authored alternate layouts.

## 0.5.3 freight quad arrangements (historical; superseded by 0.5.5)

Adds two new freight-only quad arrangements on suitable 96–128 px hovercraft bases: **side wheelhouses** (paired wheelhouses flanking the cargo lane, LCAC-inspired) and **elevated aft bridge** (a raised centre wheelhouse above a machinery block, LACV-30-inspired). These extend the existing freight grammar without changing the frozen hull assets, passenger quad selection, or utility family layouts. Conservative quad clearance validation remains active. See `TESTS-v053.md` and `review/v053/`.

## 0.5.2 quad working craft

Reuses the existing four-fan procedure, without changing passenger selection or frozen hull assets. Forward/aft/central utility and flatdeck/side-machinery/covered freight layouts can all select quad propulsion. In 0.5.3, freight quads also added side wheelhouses and elevated aft bridge arrangements; 0.5.5 restricts the latter to twins. Conservative plan-view clearance is validated for the canonical geometry and compressed headings. Old non-quad recipes remain compatible. See `TESTS-v052.md`, `test_quad_working.py` and `review/v052/`. The newer focused freight study is in `review/v053/`. The 0.5.1 review sheets remain historical examples.

## 0.5.1 symmetry correction

Offset cockpit and offset cargo layouts removed. Paired machinery pods have identical dimensions and mirrored positions. Propeller blade geometry is aligned symmetrically. Existing asymmetric 0.5 hover recipes must be rerolled, not re-inspected/exported unchanged. All frozen hull meshes and base sprites are unchanged. Centred the exhausts in both curated house arrangements for all 18 revised inland barge hulls; their accommodation JSON and catalogue hashes have been updated. Other ship grammars remain unchanged. See `TESTS-v051.md`.

## New families

Select generation 3 and **Hoverzellepin — passenger, utility, or freight**. All six lengths (44, 64, 80, 96, 112, 128 px) are available in single-size or full-range mode. The first two preview headings face left; Inspect renders all eight. All new bases remain provisional. The eight v3 study bases preserve their rendered pixels exactly; four larger conventional bases and six industrial platform bases are new. None of the 98 prior ship hulls have changed.

Composition is seeded and selects discrete cockpit, saloon and propulsion primitives. It supports integrated/split/raised passenger accommodation, roofed vehicle passages, forward/aft/central utility cabins, flatdeck, covered freight, matched side machinery, paired side wheelhouses, and an elevated aft-centre freight bridge. These are fictional civilian interpretations, not engineering reproductions. Quad propulsion remains available on broad 112–128 px passenger vehicle craft. Utility and freight quad propulsion is available on suitable 96–128 px bases (beam at least 37 px, existing fan diameter constraints retained). Quad working decks and houses occupy a protected central lane; mirrored machinery houses may occupy the gap between fan pairs. Small craft use simpler arrangements. Larger craft require appropriately larger propulsion.

The existing ship gear/mast options are disabled for hovercraft. The hatch checkbox enables a mint cargo-area proxy where an open working deck exists; covered freight and passenger variants need not have a cargo overlay. Window-only reroll changes decal style independently, but tiny decals can yield identical pixels in some views. Other rerolls preserve the hull by default. `base`, `cabin`, `propulsion`, `cargo`, `vents`, `windows`, `no-decals`, `no-windows`, and `composite` are aligned indexed layer sheets. Apply cabin, propulsion, cargo, vents and windows in order over base. Rows are native 1×; overlay index 0 is transparent. No rescaling, no rigging. Propulsion and cabin overlays contain visibility-resolved replacement pixels rather than unoccluded standalone parts.

**Wide craft:** beam >28 px uses wider end-on cells and taller broadside/diagonal cells, with consistent cell sizes for a given base. These sheets are not directly compatible with Sam's present template. Preview dimensions are 273×86 or 273×98; full rows have 109 px height and variable width. Largest 128 px broadsides may occupy the entire 128 px render canvas width. No in-game validation. All sprites are editable underdrawings, not finished art. Comprehensive mesh collision and load-deck validation are outstanding. Freight layouts preserve open deck space; some large craft remain visually elongated, and broadside fan housings remain simplified. Existing vessel overlay paths are unchanged.

## Files

- `hovercraft.py`: discrete component lists and layout/placement logic (authoritative source).
- `hover_shader.py`, `hover_baseline.py`: v3-derived geometry and shading kernel using existing Ahab ray tracer.
- `vocabulary/hovercraft.json`: exported vocabulary reference and material ramps; edit the Python component lists to change generation.
- `vocabulary/hulls/hover-*`: frozen meshes, specs, eight base images, and checksums.
- `build_hover_hulls.py`: offline builder for a catalogue without hovercraft assets; optional `--prior` checks original study pixels. Do not run against the already populated catalogue.
- `review/v05/`: final 54 candidate sets plus two quad-fan checks, native review sheets, recipes, meshes and layer PNGs.
- `review_hover.py`: reproduce the review; `test_http_v05.py`: live backend regression test.
- `TESTS-v05.md`: actual verification results.

The UI remains browser-native HTML with no CSS. Sam's source is read-only and not included/modified.

---

## Earlier documentation (0.4.3 and prior)

# Ahab Variant Studio 0.4.3

Local native HTML UI backed by the existing Ahab Python triangle renderer. Sam remains read-only; no external service or image generator.

## Launch

From the extracted `ahab-ui` directory, with Python 3.10+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ui
```

Open http://127.0.0.1:8765/ if the browser does not open. Windows activation: `.venv\Scripts\activate`. `python -m ui --port 8766 --workers 2 --no-browser` overrides defaults. Ctrl-C stops the server. Local-only HTTP server; do not expose it to the public internet.

## Changes in 0.4.3

- Revised inland barges now have independent `helm_window_style` selection: small individual panes, divided bands, narrow glazing, and occasional broad glazing on Rhine hulls of 96 px or larger.
- The first three slots per seed use distinct treatments. Large Rhine hulls can substitute broad glazing occasionally. Window placement is evaluated on visible wall faces in native sprite units, with solid margins and mullions.
- **Reroll windows** changes the decal only, not the house assembly, hull, funnel, hatches, gear, or masts. The next style is always different from the current style. Saved 0.4.2 recipes retain their original window treatment until rerolled.
- All 98 hull assets, house geometry and palette are unchanged. Older explicitly selected barge hulls and all non-barge families retain their previous decal rules.
- Review: `review/v043/comparison-1x.png` and the three full archetype sheets. Tests: `python review_v043.py` and `python test_http_v043.py` (starts a local test server).

## Changes in 0.4.2

| Area | Implementation |
|---|---|
| Reviewed barge anchors | Six exact hull meshes, specifications and heading sprites from the second archetype study, at 64 and 112 px. |
| Length derivatives | Twelve frozen trial assets at 44, 80, 96 and 128 px. Local end contours and beam are adapted separately from parallel cargo-body length. |
| Availability | Gen 2 Dutch; Gen 3 péniche and Rhine. All six lengths for each. Automatic barge selection now uses these assets. Earlier barge hulls remain explicitly selectable. |
| Forecastle | Separate upright open bulwark with level top; flat main deck and distinct rubbing band. |
| Accommodation | D-independent and E-low-cabin assemblies from the reviewed study, retained exactly on anchor hulls. Fitted offline for length derivatives. No on-the-fly hull deformation. |
| Exhaust | Prominent, separate blue-grey funnel with dark cap; independent overlay retained. |
| Cargo | Covered/open proxies selected by hatch seed, respecting the raised bulwark and accommodation clearance. |
| UI | Native HTML; new archetype selection works in both single-size and full-range modes. |

Review all 36 new assemblies in `review/v042/{dutch,peniche,rhine}-1x.png`. The previous 80 hull assets remain byte-identical. Six reviewed hulls and twelve new trial derivatives bring the catalogue to 98 hull assets. The length derivatives are not separately human-approved. The study's two independent-wheelhouse assemblies are the new default; the old stacked-house grammar remains available on the old hulls. Other families and exports retain their previous behaviour.

`build_barge_archetypes.py` imports the extracted `ahab-barge-house-study.zip` and builds the frozen derivatives. Normal use does not require that archive: the resulting assets are already included. `review_v042.py` and `test_http_v042.py` reproduce the current checks. No naval hydrostatic or in-game validation.

## Changes in 0.4.1

| Area | Implementation |
|---|---|
| Inland houses | Dedicated Gen 2 and Gen 3 inland composer. Discrete 10–20 px low cabins, 2.3/2.7 px nominal height; directly mounted 4–7 px wheelhouses, 2.6–3.1 px tall. No flying bridge, wings, or upper saloon. Front/aft helm choices retained. |
| Exhaust | 2 px diameter, 2.5–3.5 px tall on barge cabin roofs. |
| Navigation masts | Vertical shaft and horizontal crossbar only. Stays and rigging removed from the live generator, UI, and equipment browser; legacy rigging flags are ignored. Cargo booms retained. |
| Funnels | Muted blue-grey indexed ramp 155, 157, 159, 160; existing dark cap 2, 4, 7. Same palette for both generations; all other shaders unchanged. |
| Layer export | `funnel.png` is a separate visible indexed overlay. `base-no-funnel.png` is a real rerender without the funnel, so the underlying house roof/walls are present. The original `base.png` still includes funnels for backward compatibility. |
| Hulls | All 80 frozen assets retained, including all existing barge geometry. |

Composite order: `base-no-funnel`, `funnel`, `hatches`, `gear`, `masts`. Alternatively use `base`, `hatches`, `gear`, `masts`. Every layer has the same registration; all overlays use palette index 0 for transparency. These are visibility-resolved overlays; removing a later layer may require rerendering to reveal other gear hidden behind it. The funnel-free base is deliberately rerendered to avoid this issue with the cabin itself. No palette entries changed.

New review: `review/v041/` includes 1× barge sheets across both generations, funnel and mast studies, aligned layer example, and test results. `review_v041.py` reproduces the tests; `primitive_review.py` refreshes the independent primitive browser. `test_http_v041.py` exercises the current live API. Earlier release reviews are historical and may show superseded rigging and shaders.

## Changes in 0.4 (historical)

| Area | Implementation |
|---|---|
| Inland barges | 12 frozen v2 trials, Gen 2/3, six lengths. Horizontal closed plan contours at successive heights; flat keel, bilge bevel, parallel vertical sides. Prior v1 assets retained, explicit selection only. |
| Small pax/ro-ro/bi-di | 44/64 px assembled accommodation height budgets, reduced tiers, restrained wings and funnels. Mail inherits pax budgets where applicable. |
| Hatches | Mint-green covered hatch, optional segmented cover, mint pallet platform, maroon open-hold proxy inside coamings. |
| Gear | Depth-tested projected 3D strokes, solid crane casing and pedestal, derricks, paired posts, pallet booms, trawl booms, gallows. Navigation mast and optional stay. |
| Deck | Warm brown default; original grey selectable. Recolour only upward-facing grey hull deck pixels, preserving H shading and the existing frozen files. |
| Layers | Base, hatches, gear, masts and composite PNG rows with identical crop and offsets. Overlay rows transparent at palette index 0; base/composite blue sprite cells. |
| UI | Native HTML only. Independent proxy toggles and per-candidate layer rerolls. Equipment vocabulary inspection page. |

### Usage

Set the proxy checkboxes before generation. Cargo overlays are only added to compatible exposed working-deck regions. The default warm deck is a proxy colour, not a livery. Individual overlay rerolls change the respective seed while preserving the hull and accommodation geometry; existing candidate settings are retained. Inspect renders all eight headings and exposes individual aligned row PNG download links. Export includes the same rows, native individual heading layers, recipes, resolved geometry and frozen hull assets.

### Palette

The original indexed DOS palette is unchanged. Warm deck uses reserved browns (105–111, with 109/110 dominant); cover and platform use mint (97, 99, 101, 103), coamings darker green (96, 97, 98, 100), open-hold proxy maroon (40–43), and equipment ochre (61, 63, 65, 66). No RGB quantisation or palette replacement. The original hull and superstructure shaders are retained. Palette indices can also occur in other legacy materials; layer masks, not colour alone, distinguish all components.

### Reviews

`review/v04/`: old/new barge hull comparisons, completed barge studies, small ferry studies, equipment composites, isolated equipment vocabulary, aligned overlay comparison, deck-colour comparison, recipes and verification report. `equipment-previews/`: 11 independent examples, each with eight heading images and explicit geometry. `build_barge_v2.py`, `deck_gear.py`, `equipment_review.py`, `review_v04.py` implement the new work.

### Limitations

- Barge end shapes remain simplified faceted trials. The horizontal construction method is implemented, not yet approved as an aesthetic solution. No naval hydrostatic validation. Old barge v1 remains selectable.
- Small vessel height budgets operate on architectural dimensions; local hull sheer and separate funnel projection mean a nominal deck-relative pixel budget is not an absolute on-screen silhouette limit. No full collision solver.
- Open holds are raised coaming and floor-colour proxies, not holes cut into hull meshes. Rigs and hatch shapes are for overpainting. Thin strokes can overlap in end-on views; no cable physics or fine gear details.
- Deck equipment uses conservative longitudinal clearance; rigging and booms can project across a cargo area. Some cramped candidates have no eligible space for a requested overlay. A layer reroll can repeat a discrete choice. The exported layers exactly reproduce the selected composite; removing a layer may reveal geometry that requires rerendering to get fully correct occlusion.
- Live local HTTP API and JavaScript syntax tested; no interactive browser or in-game validation. Prior test scripts are historical and may have old catalogue-count assumptions.

## Changes in 0.3

| Area | Implementation |
|---|---|
| Frozen hull catalogue | 68 assets: 36 earlier assets unchanged, 32 new specialist trials |
| Single-direction ro-ro | Gen 3, 44–128 px; plumb bow, broad loading transom, physical rear-opening vehicle passage |
| Bidirectional ro-ro | Gen 3, 44–128 px; mirrored hull stations, paired or central bridges, both ends open; larger three-tier alternative |
| Inland motor barge | Gen 2/3, 44–128 px; flat-bottomed, low freeboard, extended parallel body, aft motor house, optional removable cargo coaming |
| Trawler | Gen 2/3, 44/64/80/96 px; broad, deep-bodied, restrained rake, raised forward deck; steam side and motor side/stern-working arrangements |
| Mail | Inherits actual packet and passenger grammars; architecture_family records its origin |
| Cargo packet | New Amethyste-style central house and Gen 3 forward house / separated aft machinery alternatives |
| Shared hulls | Continuous-deck v2 now selectable for cargo packet as well as pax and mail; no inverse reconstruction of Sam sprites |
| Primitives | 123 discrete entries including vehicle-deck shell, inland cabins/exhausts, cargo coamings and fishing wheelhouses |
| UI | Ten selectable families, family-specific size limits, native HTML hull catalogue, no CSS |
| Output | Native 1x indexed blue composite sheets, two left-facing preview views, eight-heading inspect/export; separate repaintable layers |

The four specialist hull profiles were explicitly authored using naval form grammar in `build_special_hulls.py`. New meshes are frozen and marked trial — approval pending. They are automatically eligible **only for their specialist families**, which have no approved alternative. The old ro-ro family is now the single-direction family; freight/continuous hull files are unchanged, but generic coastal hulls are no longer eligible for ro-ro. Continuous v2 hulls remain explicit trials. Hull station values, projection scales, compiled mesh, indexed sprites and checksums are stored for each asset. No hull is deformed by the composer. The new trawler profiles were revised before release for a fuller beam and higher foredeck, not an elongated raked stem. Earlier release assets remain unchanged.

The Sam source was read-only. `src/vehicles/cargo_liners.py` confirms Amethyste uses `TempHouseNone` and is incomplete, while Gen 3 Inisheer through Trondheim use `ShipHouseForward` and are marked complete. The supplied purchase-menu sprites informed the architectural vocabulary; Ahab's shared hulls are authored approximations, **not exact Sam mesh reconstruction or aligned pixel substitutes**. Reusing the packet, mail and pax base geometry avoids adding more coastal hull variants unnecessarily. The barge family is an accommodation/geometry base for the separate freight/bulk/tanker/flatdeck cargo composites, not four implemented cargo classes.

### Review

`review/v03/selected-1x.png` is a compact native-resolution comparison. Six specialist hull sheets and six corresponding vessel sheets cover every eligible size and generation; `shared-g{2,3}-1x.png` compares packet, mail and passenger on the same freight hull, and `mail-g{2,3}-1x.png` compares both inherited grammars on the continuous-deck v2 hulls. `review/v03/recipes.json` records the exact 153 reviewed candidates. Individual indexed full sheets are under `review/v03/individual/` in the release archive. The hull and primitive browser links provide separate native eight-heading reviews.

To reproduce the 0.3 review and its raw layers:

```sh
python review_v03.py
python primitive_review.py
python test_v03.py
```

`build_special_hulls.py`, `expand_vocabulary.py` and `refine_specials.py` are offline authoring scripts for applying this change to the previous vocabulary, not normal launch commands. Do not rerun over approved meshes. All output hull/house/funnel layers are independently available from the UI export; cargo coamings are part of the house layer and individually identifiable in the component ID map.

### Limitations

- All new hulls and structures remain experimental and need human review. Trawler hull and house alone still resemble coastal freighters until trawling gear is added by hand. No tiny gallows, rigging or fishing equipment meshes.
- Ro-ro physical passages are schematic roof-and-wall meshes with open loading ends and restrained ventilation decals. Ramps, doors, internal vehicle lanes and real loading mechanics are not modelled. The basic lower vehicle deck can look slab-sided, particularly on large single-direction vessels.
- Barge cargo coamings are separate shallow geometry over the deck, not a physically recessed cargo hold. No push barges.
- No independent mail grammar, no procedural hull deformation, no new dedicated cargo-liner hull mesh. Sam's exact hand-drawn silhouettes are not reproduced.
- No comprehensive 3D collision solver, hydrostatic validation, live browser interaction or in-game validation. The recipe checks cover deterministic choices and selected dimensional constraints, not every mesh intersection. All 153 actual reviewed vessels fitted the existing Sam sheet cells without clipping.
- Gen 1/4, inland passenger ferries, push barges, tugs, product and pressure tankers remain excluded.

## Changes in 0.2.2

- Twelve new frozen continuous-deck v2 hulls: main deck raised 1.5–2 native geometry units above the freight parent, restrained continuous sheer, slightly revised small-ship extremities. All 24 prior hulls remain byte-identical, including the v1 continuous trials. The **Continuous deck v2 (trial)** selector uses only v2; previous v1 assets remain selectable individually. No new hulls are automatically eligible.
- Stern-reaching saloons use a piecewise-linear inset of the actual deck outline with approximately 0.65–0.85 px edge clearance. Chords are simplified to around 0.1 px tolerance. Near-stern upper saloons use the same technique. The final end face remains faceted. The longitudinal extent stops one native geometry unit short of LOA. Roofs are level, not raked.
- New continuous-deck-only passenger layouts: small coastal steamers, stepped promenade packets, compact island ferry, Claymore-inspired mixed-traffic ferry (64–112 px), long saloon ferry with forward bridge, compact upperworks/aft promenade and long low island ferry. Upper saloon extents and funnel positions are independently constrained; the new layouts favour a single prominent central funnel. Existing layouts remain available. They are compositional interpretations of the supplied reference photographs, not scale replicas. These layouts are sampled in Mixed arrangements mode.
- H hull shader, structure shader, native HTML controls, 1× blue-background composite sheets, seven families and generation limits are unchanged. Existing recipes with stern-reaching structures will render with the revised footprint rule; use their original release for pixel-identical historical rerenders. Hull files themselves have not changed.
- Review sheets: `review/v022/gen{2,3}-hulls-1x.png` and `review/v022/gen{2,3}-vessels-1x.png`. All eight headings for 38 vessels; 304 vessel sprites, with indexed layers and recipes. `review_v022.py` regenerates these sheets. `check_v022.py` runs deterministic recipe/design checks. `build_continuous_hulls.py` is an offline authoring script; it refuses to overwrite existing v2 assets. Older review artefacts document earlier releases.
- Verification: 2,016 deterministic recipe/design checks, all 36 hull checksums verified, prior 24 preserved, 38 complete native sheets without clipping. Tested representative inset polygons for containment in the deck outline. Live HTTP catalogue, full-range preview, inspection and fixed-hull reroll passed. Broad mesh compilation sweep timed out; no comprehensive collision solver, browser interaction or in-game validation.

## Changes in 0.2.1

- Twelve frozen trial continuous-deck derivatives (Gen 2/3, all six sizes), compatible with mail and passenger. Original twelve hulls and H shading are unchanged. The trial hulls are excluded from automatic selection; choose **Continuous deck (trial)** for either single size or full range, or a specific hull ID.
- New stern-reaching passenger layouts in both generations, in addition to existing open-stern arrangements. The lower accommodation ends one nominal longitudinal pixel before the stern and uses a coarse tapered footprint fitted to the actual deck outline. The upper tier remains inset longitudinally. Deckhouse roofs remain horizontal; this is not a full deck-conforming naval architecture solver.
- Continuous hulls retain station breadths, keel/forefoot parameters and heading scales from their freight parents. The sheer fractions have been re-authored to remove discontinuous deck breaks; because the loft interpolates vertically between keel and deck this can also alter underwater sections. They are not validated hydrostatic designs.
- Review: `review/stern-study/` contains 60 all-eight-heading composite sheets, original/continuous comparisons at native resolution, recipes and separate render layers; `review/continuous-hulls/` contains new hull-only sheets.
- Offline authoring and review: `python build_continuous_hulls.py` and `python review_stern.py`. Neither is invoked during normal UI composition. Do not rerun the hull builder over approved assets; author a new version instead.
- Verification: existing 12 frozen hull assets byte-identical; checksums verified for all 24 assets; 384 deterministic pax/mail recipe checks; 72 stern-reaching cases; 96 default/continuous selection checks; 60 composite rows (480 heading renders), no sheet clipping; Python and JavaScript syntax checked. The full old regression suite timed out in this environment; live browser and in-game testing were not performed for this revision.

## Changes since 0.1.3 (0.2 baseline)

| Area | Implementation |
|---|---|
| Hulls | Twelve unchanged frozen provisional hulls, checked by SHA-256 |
| Hull shader | H unchanged |
| House shader | Exact approved shader-only grey ramp (5, 8, 11, 13) |
| Bridge wings | Retained; 1.5 and 2 px platform alternatives |
| Faceting | Discrete 0.65 and 1 px authored chamfers; actual corner size limited by footprint |
| Decals | Narrower vertical band on small ships; avoid chamfered faces |
| Vocabulary | 78 experimental component entries, including 24 main houses, 16 upper saloons, 12 bridge assemblies, 8 casings, 18 cylindrical funnels |
| Composition | Select layouts and discrete component dimensions; fit placement and beam; no continuous random dimension perturbation |
| Grammar | 13 family/generation sets, with size bands and numeric eligibility constraints |
| UI | Composition mode replaces variation strength; native HTML primitive catalogue with eight-heading sheets |
| Previews | Single 1x indexed blue-background PNG per vessel; SW + S initially; inspect renders all eight |
| Export | Includes frozen hull assets, primitive catalogue, grammar, recipes and separate pixel layers |

The primitive vocabulary is a first authored catalogue, not 78 independently approved designs. All funnels are circular cylinders with discrete diameters and heights; raked, tapered and transverse twin arrangements are future additions. A bridge assembly is multiple solids; the hull beam is still used to resolve its width. Continuous variation is no longer the primary mechanism. Component collision checking is limited to layout and roof-fit constraints, not a general 3D collision solver.

## Families in 0.2 (historical)

| Family | Gen 2 | Gen 3 |
|---|---|---|
| Freighter (GCV) | Steam coaster | Motor coaster |
| Mini bulker | Collier | Motor bulker |
| Packet cargo | Central-house cargo steamer | Forward-house pallet carrier |
| Mail | Express packet | Motor mail ship |
| Passenger | Coastal passenger steamer | Passenger ferry |
| Vehicle ferry | — | Open and enclosed ro-ro |
| General tanker | Split house | Motor tanker |

In the 0.2 baseline all available combinations supported 44, 64, 80, 96, 112 and 128 px. At that stage Gen 1/4, product and pressure tankers, inland vessels, barges and tugs were deferred. No cargo gear, hatches, actual vehicle ramps, or cargo tank meshes. A low-profile collier uses existing freight hulls, not a dedicated flatiron hull.

## UI workflow

Choose family, generation and single size or full range, number of variants per size, seed and hull selection. Mixed arrangements cycles architectural layouts with an independent choice of discrete primitives within them. One arrangement aims to retain a common layout for a seed/size; infeasible assemblies may fall back to another layout. Different sizes have independent choices. Select Keep to prevent batch reroll. Keep hull on reroll is on by default. Individual reroll, per-size reroll, batch reroll, inspection and export retain the existing interactions. The local storage key has changed to avoid restoring obsolete runs from 0.1.3.

The primitive vocabulary link opens a native HTML table of standalone eight-heading composite renders. Each uses a reference hull's beam and compression, with the hull hidden. It does not imply the same width fits every hull. The catalogue is editable JSON; a hull is not mutated during composition. A compatible additional frozen hull can be added via the hull catalogue with its mesh, heading metadata, sprite PNGs and checksums.

## Source

- `composer.py`: deterministic discrete selection, placement and fit.
- `vocabulary/primitives.json`: experimental primitives.
- `vocabulary/grammars.json`: eligible layouts, coverage bands and arrangements.
- `vocabulary/hulls/`: frozen hull meshes, specs and sprites.
- `render_variants.py`: existing ray tracer and shader, accepts resolved recipes.
- `primitive_review.py`: regenerates isolated eight-heading catalogue (including raw intermediate layers).
- `review/`: representative fleet rows at 1x, full eight-heading sheets, bridge experiment and recipe catalogue.
- `test_v02.py`: deterministic composition, hull checksum, and basic mesh bounds checks.

To regenerate the fleet review from its recipes:

```sh
python render_variants.py --recipes review/recipes.json --output review/rendered --workers 4
python primitive_review.py
python test_v02.py
```

No full collision solver or fleet-wide aesthetic optimisation; generated results need human review. The hulls are still provisional, particularly gen 3. In-game alignment has not been verified.
