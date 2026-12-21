# Composition vocabulary

Browse `/materials` and `/decals` in Studio. Both pages are generated from the executable Python definitions and retained indexed specimens; neither is an independently maintained list of materials or decals. The API is `src.composition.materials` and `src.composition.decals`. Geometry, component/face ownership, protection masks, composition order and the frozen hull remain the caller's responsibility.

## Select and apply

```python
from src.composition import materials, decals

# Discover, resolve and inspect the executable definitions.
materials.definitions()
materials.find('deck', 'checkerboard')
decals.find('window')
white = materials.get('house.white')
print(white.parameters, white.palette, white.source)

# Visible, unoccluded owned masks on native raster arrays.
white.apply(pixels, wall_mask, normals=local_normals, heading=heading)
materials.get('deck.brown').apply(pixels, deck_interior)

```

The canonical material library has seven fixed definitions: `house.white`, `house.timber`, `deck.brown`, `deck.neutral`, `roof.wheelhouse-tonal`, `funnel.painted-steel` and `hull.purple`. No pigment or contrast choices, arbitrary tone arrays or lighting-policy arguments are exposed. Supply surface normals and the heading if normals are vessel-local. Checkerboard phase is native canvas parity. The neutral deck is also the conventional flat-roof material. House roof indices 40–47 are reserved for compile-time recolouring; the tonal wheelhouse shader uses 40, 42, 43, 44. Hover trim now uses 182/184, distinct from port light 183. The hull material uses 136–142 with the existing height and normal shader. Timber replaces ochre. Glazing belongs to decals; the R26 fitted glazing samples 16–19 by face lighting. Rails use a higher-contrast treatment derived from their supporting wall material, currently trialled on R26 white supporting walls; review before generalising. Deck material does not imply a rail, outline, contact shadow or ownership rule. **Funnels:** `materials.find('funnel')` returns only `funnel.painted-steel`. Its experimental body uses 162–165 within the proposed exclusive 162–169 reservation; colour is GRF compile-time livery, not a component parameter. All conventional cylinders use the R124 reflected-edge lighting convention. Swept RoPax and working-craft geometry retain their own lighting coordinates and sample the same ordered body ramp (`material_profiles.funnel_body_ramp`). A neutral cap and optional band are separate finishing operations (`structure_shader.paint_funnel_cap`, `paint_funnel_band`); preserve existing marking intent. No new cap or band vocabulary is implied.

```python
# Explicit canonical material application to actual cylinder-owned hits.
stack = materials.get('funnel.painted-steel')
stack.apply(pixels, visible_stack, normals=local_normals,
            heading=heading, height=world[..., 2], cylinder=part['cylinder'],
            roles=optional_native_role_map)
# Studio and programmatic generation both do this automatically.
recipe = generate(2, 'bulker', 112, 'auto', 42, 0)
```

The recipe marker `funnel_material: funnel.painted-steel` is descriptive metadata, not a randomisation axis. Fresh recipes always use the canonical material. Historical colour-named funnel definitions have been deleted from the library, including direct lookup. Low-level fixture replay code remains pending regression migration; it is not a production choice. The common round shader rejects arbitrary `profile` overrides; optional established band ramps are markings, not body-colour choices.

## Fixed decal atlas (0.8.20)

The decal registry describes **one indexed stencil per identifier**, with a transparent 0, dimensions, tags, shader and intrinsic constraint metadata. Glazing uses the same fixed directional shader (16–19) for every shape. There is no family/style/width/colour selector on a decal. Standard window stencils are 1×1 (compact fallback), 2×1, 1×2 and 2×2; porthole is one recessed pixel. Solid access doors (1×2, 2×2, 1×3, 2×3), the existing panelled access door (1×3), and vent recesses (1×1, 2×1) are separate stencils. Port/starboard use 183/94: black–light–black (3×1) on house or wing, and a single luminous pixel on an existing mast. No one-sided housing. The mount chooser must reject the whole housed footprint if it cannot fit. Wall/roof backing material and upper vent trim belong to the caller.

New native applications use one owned eligible face, explicit blockers/landing and a deterministic placer:

```python
from src.composition import decals
from src.composition.decal_placement import nearest, repeat

pane = decals.get('window.rectangle-2x2')
# targets are native raster centres; face names/eligibility belong to the caller
anchors = repeat(pane, face, [(3, 7), (3, 10), (3, 13)], blocked=obstacles,
                 max_distance=2)
occupied = obstacles.copy()
for row, col in anchors:
    occupied |= pane.apply(pixels, row=row, col=col, face=face,
                           blocked=occupied, normals=local_normals, heading=heading)
```

Per-edge bounding-box minima/maxima are in top/right/bottom/left order. Required grounding uses actual supporting deck hits directly below the stencil; blocked clearance is a hard pixel separation. Failed placement does not paint. Gapped stencils are permitted; transparent cells do not occupy pixels, and the stencil bounding box must remain on the eligible face. The atlas declares vertical-wall/lateral-mount eligibility; the caller selects semantic surface and ensures the provided mask belongs to that face. This is local native fitting, **not** a cross-heading physical-constraint graph solver.

Existing geometry-aware fitters remain application procedures, not decal definitions. Conventional native rows, GCV column fitting, R26 joint door/window fitting, freight and collier native fitters, and barge native fittings now use the fixed stamps. Steam passenger/mail, inland bands, RoPax bridge, and existing other physically projected aperture masks use the same glazing shader on actual owned ray hits; geometry-derived bay layouts and wide reviewed projections are retained rather than cut into artificial new styles. The mail wall/roof/companionway finish is composed explicitly before glazing. Physical navigation pairing remains independent; the shared lamp stencil painter does not choose the mount. The merchant selector tests wing, supporting house, then existing T-crossbar, requiring a valid pair across the six lateral headings. Other family planners retain their existing mount eligibility and may reject a light rather than have an eligible mast. The existing TODO concerning final companionway occupancy remains outstanding. Historical recipe metadata is still supported but is not selectable atlas vocabulary.

Exact connected rectangular projected panes promote to the corresponding fixed stencil; true larger/irregular projected glass retains its owned mask and common shader. The same exact-fit adapter is used for projected door and vent masks; no cutting a wide pane into artificial windows. Fishing, deck cargo, steam-working and hovercraft now use common glazing. RoPax promenade cutouts, large specialist vehicle doors and ventilation grilles retain their geometry-projected markings. The seed streams, arrangement grammar and stored graphs are unchanged by this migration. No new decal reroll axis is introduced. See [decal atlas migration](design-review/decal-atlas.md) for reviewed scope and evidence.

## Catalogue and library checks

```sh
make check-libraries
make composition-previews
python -m pytest tests/test_composition.py
```

`make test` and normal Studio startup invoke the advisory membership check. Additions/removals/metadata changes produce warnings and leave normal work successful. Duplicate IDs, broken lookups and invalid declared palette indices fail. The baseline stores definition metadata fingerprints and is not rewritten by the check. It does **not** hash every underlying shader function or guarantee raster equivalence; existing raster fixtures and design checks remain essential. Initial inventory is authorised by the commission, not separately owner-approved. Subsequent baseline changes require explicit approval.

Previews use standard Ahab box/cylinder meshes, `render_variants.mesh`, `mesh.trace`, the normal dimetric projection and executable finishing operations. They are isolated native-resolution specimens at scale 1; full application examples use deterministic production recipes and the production renderer at actual heading scales. The application labels describe the sampled family, not proof that every possible profile is present in that recipe. Retained catalogue assets live in `composition-previews/` (as with equipment and primitive previews); intermediate production runs remain in `runs/composition-catalogue/`. Rebuild previews after deliberate definition changes.

## Scope and migration backlog

| Existing execution path | Classification / decision |
|---|---|
| `house_design/material_profiles.py` and `structure_shader.py` | Shared ramps, canvas parity, three distinct wall-lighting policies. One canonical funnel body material and shared conventional cylinder shader; older variants are historical replay only. Swept and working-craft lighting remains geometry-specific. |
| `house_design/decals.py`, `steam_glazing.py`, `steam_mail.py`, `aperture_layout.py`, `inland_windows.py` | Fixed native rectangular decals; bridge/cabin rows, inland, passenger/mail styles and D/C profiles remain application logic outside the atlas. Projected bays use common glazing; wall/roof paint is separate. Legacy port locations still parse. |
| GCV and early collier painters | Adopt canonical brown/tan deck material on existing roof interiors. Preserve rail/edge ownership, wall ramps, openings, stair/door/gallery grammar. Reusable white/ochre/timber definitions exposed, not wholesale migrated. |
| `freight_layout/materials.py` and `corrections.py` | Native grouped rectangle fitting is shared; stages/refined/corrections retain existing fitting and scoring, using fixed window stencils for fitted glass. Distinct liner/reefer wall and roof ramps, hull plating, stern and service markings, vents, doors and light policies remain embedded. |
| `freight_finish.py`, `house_design/tanker_g2_decals.py`, `barge_*_decals.py` | Family-specific and potentially reusable apertures, roof colours, side steps, doors, hull markings. Preserve exact role and geometric semantics before extracting. |
| `ropax_render.py`, `ropax_decals.py`, `ropax_surfaces.py` | Specialist clipped hull and sweep ownership, modules, bridge fitting, door planning, navigation pair, deck and livery ramps. Do not conflate with conventional rectangular houses; plan/fit and painting should remain separate. |
| `render_variants.py`, `pixel_hints.py`, `hull_edge_finish.py`, `barge_hull_paint.py` | Embedded hull ramps, waterline/boot stripe, deck contact/rim, legacy structure colours, window/funnel variants. Some overlap common ramp values but not necessarily lighting or compositing. Inventory role/heading/generation before extraction. |
| `vessels/steam_working.py`, `fishing_geometry.py`, `deck_cargo_geometry.py`, `hover_reviewed.py`, `hover_utility.py` | Shared continuous working-craft lighting and indexed ramp painter; specialist part and hull palettes remain embedded. Hover windows and skirt details are distinct. |
| `hold_shader.py`, `navigation_lights.py`, `rail_ownership.py`, `companionways.py`, `foundation_join.py`, `surface_geometry.py` | Hold floor/interior material and stiffeners may be reusable. Contact, physical support, occlusion, geometry, rails, stairs and pair planning are separate operations rather than forced into the material/decal API. Local light painter is exposed; all-heading planner remains separate. |

Priority next:

1. Inventory exact embedded indexed ramps in freight, hull/pixel hints and working craft; migrate one verified role at a time and preserve paint order and lighting. Verify using before/after indexed rasters, not similarity alone.
2. Inventory and extract remaining family-local window/door/vent/port painters, especially freight final corrections and RoPax, with real ownership/occupancy masks and explicit parameters. Do not mistake equivalent fitting helpers for equivalent visual treatments.
3. Separate existing funnel-band, hull-stripe and hold-rib treatments from their coupled family shaders only where the separation can preserve exact rasters. Add catalogued band and livery parameters after review; do not invent a new palette to complete the catalogue.
4. Extend catalogue application evidence to more sizes and specialist families, including RoPax, tanker and working craft; show varied geometry and marking applications of the single funnel material rather than obsolete colour profiles.
5. Improve source-change detection and catalogue freshness verification if useful. No generic material DSL, engine rewrite, general mesh optimisation or universal vessel grammar.

This is a first usable library, not an exhaustive extraction of every embedded visual technique. No approval for new aesthetic treatments is implied by this migration.

## Production components and demonstration laboratory (phase 2)

`/components` lists production vocabulary; `/specimens` lists demonstration-only scenes. The primitive page now contains only 55 reachable legacy barge/trawler dimensional presets; it is not a production-component library. Audit with `python -m tools.audit_primitive_reachability`. The older equipment page remains historical/authoring vocabulary. The composition catalogues cross-link actual material/decal dependencies, isolated specimens and representative family applications. A family image remains context rather than proof that a particular frozen exemplar or option is present. The fixed wheelhouse exemplars are extracted from the recorded source recipes, not newly designed. Existing grammars retain their own geometry and arrangement decisions while using the same component finishing or equipment interface.

```python
from src.composition import components, specimens
from src.composition.laboratory import render_decal, render_material, render_component

components.find('wheelhouse')
wh = components.get('wheelhouse.gcv-white-112')
part = wh.instantiate((40, 8, 15)) # native x-forward, y-centre, z-bottom
# Add the returned part to a compatible conventional house graph, with real support.
# Its production_component marker is handled by house_design.decals.paint_faces.
# Existing GCV uses the same extracted pane-fitting function on its own geometry.

mast = components.get('mast.collier-t-solid')
equipment = mast.equipment((43, 8, 21), height=6.7, foot=True)
# Append gear_solids/mast_solids to the normal equipment spec in original order.
# deck_gear.draw handles depth and the actual R23 material roles.

# Controlled native comparison: identical mesh/camera for each treatment.
specimen = 'specimen.wheelhouse'
a = render_decal(specimen, 'window.rectangle-1x1', 'SW')
b = render_decal(specimen, 'window.rectangle-2x2', 'SW')
c = render_decal(specimen, 'window.rectangle-1x2', 'SW')
```

Wheelhouse instances are fixed geometry translated in native units. New scale variants are not automatically approved; the production finish may be applied to existing caller-owned geometry where the grammar already establishes its dimensions. The mail component uses the canonical ochre ramp with the original mail-specific illumination thresholds, not the generic timber-wall shader. Both mail C1 and C2 give the same wheelhouse treatment; their other accommodation applications differ. The GCV component bundles the extracted native pane fitting and red roof; other house details and navigation lights are separate. The solid T mast exposes the five existing R23 height values (5.4, 6.7, 9.5, 11.8, 13.0); callers retain the size-specific selection and roof footprint constraint. Its foot belongs to the gear layer. Retained R23 study modes can still access the original parameterised geometry operation, outside production vocabulary selection.

The catalogue's five demonstration scenes are the plain deckhouse, horizontal deck, plain wheelhouse, wheelhouse with landing, and funnel. All are actual Ahab meshes. Specimen IDs cannot resolve from `components.get`, and specimen definitions have no production instantiation interface. Low-level mesh builders remain available for deliberate experiments; a programmer can still explicitly copy arbitrary geometry, which is not library approval.

```sh
python -m tools.study_composition --list
python -m tools.study_composition --specimen specimen.wheelhouse --heading SW \
  --case '{"kind":"decal","id":"window.rectangle-1x1"}' \
  --case '{"kind":"decal","id":"window.rectangle-2x2"}' \
  --case '{"kind":"decal","id":"window.rectangle-1x2"}' \
  --output runs/glazing-comparison
```

The laboratory always includes an untreated example, preserves native canvas coordinates across cases, saves palette-indexed PNGs and writes a reproducible JSON manifest. Catalogue crops and nearest-neighbour enlargement are presentation only. Python `render_material`, `render_decal` and `render_component` also return full native indexed arrays for studies. The lab uses native scale 1; it does not claim bit-exact equivalence to a cropped component inside every vessel's heading-dependent projection and occlusion context. Certain specialist operations require the landing scene or appropriate facade role and may legitimately produce no visible marks at some headings. No duplicate shader or synthetic rendering path was added.

### Extraction backlog

- Plain/derrick-equipped masts and H or paired geared structures in `deck_gear`, `steam_working` and `frozen_freight`: investigate equipment-depth and support dependencies before extraction; retain their existing line/solid distinctions.
- Reviewed collier timber/white wheelhouses in `collier_reviewed_decals` and R26: further extract the whole finish including the door, front-pane fitting and R23 roof treatment. Some rely on stairs and wing geometry; do not advertise an incomplete standalone component.
- Gen 2 barge timber wheelhouses: split the role-local finish from the positional part IDs and cabin context before reuse.
- Add standard hull-section, mast-section and rail/perimeter specimens when the related existing operations can be demonstrated honestly on them. These are intentionally deferred rather than introducing unreviewed production geometry or misleading approximations.

The original composition branch inventory baseline remains unchanged; this is not an owner-approved baseline. The supplementary inventory adds three production definitions and one extracted decal; ten funnel definitions also reflect the existing P026 reserved livery indices; `make check-libraries` warns until a human reviews and updates the baseline. Component geometry snapshots, options and references participate in fingerprints, so new presets change the definition warning. Specimens are not governed production entries. The check still does not fingerprint all implementation code; exact raster regression remains necessary.

The twelve-treatment comparison is retained as a small reproducible recipe, not generated imagery: `python -m tools.study_composition --recipe design-review/grammar/composition-glazing-lab.json --output runs/glazing-laboratory`.

## Recovery provenance

The supplied `ahab(9).zip` (0.8.03-development) is the integration base. GitHub was unreachable. No 0.6.x production files or fixtures were restored. The old composition modules supplied the initial registry/catalogue scaffold; production adapters and frozen wheelhouse definitions were re-extracted from 0.8.03. The test manifest adds explicit entries only. See `design-review/composition-recovery.json` for same-environment before/after evidence.

## Progressive migration — pending approval

The next adoption round uses existing definitions in reviewed collier, barge and RoPax painters, preserving their masks, lighting, parity and ordering. See [the migration gate](design-review/composition-migration-gate.md) for exact comparisons, the already-pending library review and proposed collier/barge wheelhouse and mast extraction scopes. No new vocabulary or presets have been registered. The candidate review tool renders ordinary vessels only and does not alter production selection.

### Reference-component direction (experimental)

Materials, decals and internal geometry support the component library; ship grammars select and mount components. The R26 collier proof is documented in [R26 reference wheelhouse extraction](design-review/r26-reference-extraction.md). It is an opt-in study, not a new approved production component or mesh catalogue. Preserve existing visual references and keep the reviewed choice set bounded; do not expose arbitrary combinations as production options.


## R26 modular wheelhouse experiment (0.8.06 candidate)

The normal reviewed R26 collier path selects `wheelhouse.r26-reference`. This is an experimental component family, not an approval of new designs. Six frozen enclosure meshes and 11 deduplicated configurations cover existing 80–128px R26 arrangements; no new size or style combinations, no independent colour or randomisation axes. Other conventional wheelhouses use the same roof shader where integrated; specialist painters still require review. The component depends on independent material, decal and mesh definitions. Bridge wings, lights, landings, stairs, lower accommodation and cargo gear remain vessel-owned.

All Studio pages share a sticky, native-link global navigation bar. `/components` is the only public ship-part catalogue; the former /meshes URL redirects there. `/components?id=wheelhouse.r26-reference` shows the intrinsic enclosure and roof fittings in isolation. The component is explicitly experimental. The underlying production vessel context is linked from the catalogue.

```python
from src.composition import materials, decals, components
from src.composition.laboratory import render_component

components.get('mast.collier-t-solid').equipment((0, 0, 0), height=11.8)
materials.get('roof.wheelhouse-tonal')
decals.get('window.rectangle-2x2')
wh = components.get('wheelhouse.r26-reference')
print(wh.parameters['preset']) # closed inherited set
part = wh.instantiate((0, 0, 0)) # forward-port-lower corner
image = render_component(wh.id, 'SW')
```

The inherited presets retain the old red/grey roof distinction for exact raster compatibility. No independent roof-colour input is offered. Owner direction for the future: allocate a globally exclusive red wheelhouse-roof palette ramp, owned only by the tonal roof shader, with recolouring at GRF compile time. This delivery does **not** reserve new palette indices, change historical colour/grey arrangements or claim global roof isolation. That change needs a separate palette ownership and appearance regression review (including the existing reserved funnel range).

`make check-libraries` now includes meshes and component-to-mesh references. Mesh geometry itself owns no palette. Approval baseline remains untouched; warnings explicitly identify the candidate entries.


## Wheelhouse-first composition direction (0.8.07 experiment)

Treat the selected hull and its spatial/cargo constraints as the environment for the house graph, not as a component to be chosen or generated by that graph. Choose the wheelhouse first within that envelope; resolve support storeys downwards from its known footprint. A storey owns its upper deck, rails and accommodation of any structures on it. Wings are separate composition geometry, not part of the intrinsic enclosure. Navigation lights belong to the composition rules (wing-mounted if present; otherwise on the lower storey). Do not move either responsibility into the wheelhouse definition.

The first bounded implementation is `src/house_design/collier_topdown.py`. Its reviewed R26 adapter derives the island box and six existing rail/wing-wall boxes from the chosen wheelhouse and frozen hull spec/profile. It then hands the assembly to the existing linked hold allocator, which resolves the final longitudinal station and the existing linked notch attachment. Historical endpoint equality is enforced before deployment; unchanged authored decoration, stairs, roof/contact/rail painting, support edges and renderer part ordering are retained. Frozen arrangement slots still choose the permitted wheelhouse and supply review evidence; this is not yet a general-purpose top-down graph generator. A no-wing production variant is not introduced, nor is existing nav-light fallback behavior changed in this exact-output experiment.

See [wheelhouse-first proof and verification](design-review/collier-topdown.md).

## Merchant wheelhouse: terminology and agent API (0.8.09)

### Terminology (Ahab conventions)

| Term | Meaning |
|---|---|
| Wheelhouse | Enclosed navigation cabin, roof and intrinsic roof equipment. |
| Bridge | Wheelhouse and bridge wings, if present. |
| Bridge deck | Upper deck of the supporting storey. |
| Bridge wings | Open lateral spaces with solid front and outboard walls; no deck overhang. |
| Monkey island | Equipment-bearing wheelhouse roof. |
| Flying bridge | Separate elevated open navigation position; not merely a monkey island. |

### API

```python
from src.composition import components
from src.composer import generate

wh = components.get('wheelhouse.r26-reference')
print(wh.parameters['preset'])  # only existing reviewed combinations
cab = wh.instantiate((0, 3.5, 5.6))  # forward-port-lower corner, native units

# Controlled R26 collier composition: the same support and wheelhouse in both.
on = generate(2, 'bulker', 112, 'auto', 42, 0, 1, wing_policy=True)
off = generate(2, 'bulker', 112, 'auto', 42, 0, 1, wing_policy=False)
# Seeded Studio behaviour:
mixed = generate(2, 'bulker', 112, 'auto', 42, 0, 1, wing_policy='mixed')

# Independent geometry operation on the resolved cab and supporting deck:
parts = {p['name']: p for p in on['preview_parts']}
perimeter = components.get('wing.merchant-panelled').instantiate(
    cab=parts['wheelhouse'], deck=parts['bridge-island']['box'], enabled=False)
```

`wing_policy` is `True`, `False`, `'mixed'`, or `'reviewed'` (the historical replay default). `wing_configuration` is a boolean in newly generated non-reviewed recipes. Old saved graphs still replay as authored. The old `broad`, `narrow`, `none` selection API is superseded; do not regenerate a historical narrow study with the new policy.

`wing.merchant-panelled` has one boolean `enabled` argument. It derives the walls from the supplied cab and support boxes. Do not generate unique wing meshes or change the support beam to simulate wing selection. The storey owns its deck and rail finishing; the graph owns light placement (wing walls when enabled, lower storey otherwise). The minimum clear lateral passage is 0.80 native units after rail thickness and edge offset. Explicit incompatible enabled choices reject. `mixed` uses independent seeded shuffled pairs; at zero strength it retains reviewed wings where compatible. Ordinary deck rails use thin safety-rail proxies (0.45 native units wide and 0.45 high above the deck) in both configurations. With wings on, the high solid front and outboard wing panels are retained and only the exposed deck aft of the panels uses the thin rails. The support owns the visible checkerboard deck, and its descending wall provides a one-pixel edge highlight only when a sampled rail does not already own that edge. Newly generated non-reviewed graphs carry `open_bridge_deck=True`; previously saved graphs and `reviewed` mode retain their original paint. On winged bridges this finish applies only aft of the solid wing panels; it never consumes a wing-wall pixel. The front perimeter comprises solid wing panels when enabled and ordinary rails when disabled. Both new configurations include low beamwise aft rail returns from the side rails to the cabin edges, with no rail across the wheelhouse footprint. Rear-facing deck edge highlights use the same ownership rule. No companionway relocation in this change.

The intrinsic component remains independent of deck, wings and navigation lights. Wall and roof shaders, glazing decals and roof equipment meshes remain reusable independently. The historical roof-colour reservation work is still outstanding. See [bridge-wing review](design-review/bridge-wings.md).

### Merchant navigation-light placement (0.8.13)

The vessel composition provides candidate outboard faces; the wheelhouse does not own sidelights. New R26 on/off/mixed recipes opt into `navigation_policy='merchant-pair'`. `src.house_design.merchant_navigation.plan(recipe, parts, faces, unoccluded, landings, mast_faces=None)` uses the real painter and shared `navigation_lights.plan_pair` to choose both sides together. `faces` holds `(ids, normals, world, visible)` for every canonical heading; `unoccluded` excludes equipment. `mast_faces` is optional actual equipment hit evidence from `deck_gear.draw`. No ship-length threshold or unique mesh. Inspect `navigation_plan` and `design_warnings` in render records or Studio. No eligible pair means a warning, not a silently fabricated mast. Old saved recipes and reviewed mode retain their legacy behaviour.

## Material shader migration (0.8.14 candidate)

The conventional house, ferry and coplanar-rail restoration paths now use the existing canonical checkerboard materials through `materials.ROOF_MATERIALS` for historical recipe names. Exact white/ochre and deck ramp matches in GCV, early collier and selected freight painters also use `Material.apply`, retaining caller-owned masks and tone indices. The material registry no longer takes the steam roof ramp from the decal module. The legacy `decals.ROOF` mapping remains for compatibility.

See [material library review](design-review/material-library-review.md) for the shader inventory, exact current funnel equivalence groups, and proposed roof palette ownership. The proposed red roof range is **not reserved**: existing hover accents conflict. Keep the current roof shader and historical ramp choices until the palette allocation and appearance have been reviewed. No production identifier/preset additions or metadata changes in this round. Reproduce the controlled comparison with `python -m tools.study_material_profiles runs/material-review`.

## Funnel mesh vocabulary and geometry ownership (0.8.21 experiment)

`components.find('funnel')` lists the five experimental single-solid funnel definitions. Select a preset, not an arbitrary combination of dimensions. `parameters['preset']` exposes the dimensions and crown drop in native units. The origin is the base centre, x increases aft. Funnel material and cap/band treatments are separate from geometry. The existing production adapters still retain their reviewed dimensions.

```python
from src.composition import components

# Authored instance: a live reference, resolved afresh at authoring time.
record = dict(id='aft-stack', kind='instance', component='funnel.oval',
              origin=[70, 0, 8], parameters={'preset': 'sloping'})
part = components.resolve(record)

# A context-owned singleton uses independent geometry, with provenance only.
owned = dict(id='aft-stack', kind='singleton', derived_from='funnel.oval',
             part=part)
local_part = components.resolve(owned)
```

The resulting part uses the existing renderer format. Keep the authored record separate from the resolved graph; do not store a live reference beside independently editable geometry and pretend both are authoritative. `mesh_instances.resolve()` is an authoring API, not yet a universal replacement for the graph resolver. New oval and rounded-rectangle shapes are catalogue studies until their ship-specific mounting and finishing have been reviewed. See `design-review/funnel-mesh-consolidation.md`.


### Production consumption (0.8.22)

Existing production funnel consumers now instantiate named definitions through
the authoring resolver, and conventional frozen raw cylinder parts are fitted
through the round definition at mesh consumption. The five existing mesh
definitions retain their nominal preset sizes. For migration the nearest
nominal preset is selected deterministically and the exact physical dimensions
are explicit instance fit parameters; they are not a new random axis.
Working craft use the same round or chamfered factory for separately painted
body and cap. RoPax uses the swept or oval family with the reviewed form.
Existing graph editing remains authoritative; library fitting happens before
or during existing geometry resolution rather than adding a second geometry
authority.

```python
from src.composition.funnel_meshes import round_record
from src.composition.components import resolve

record = round_record('funnel-main', [70, 10, 8], radius=1.65, height=7.3)
part = resolve(record)
```

The supported fit fields are shape-specific: round radius/height and legacy
tessellation/fixed-axis convention (or native section representation);
chamfered span/beam/height/front and rear chamfers; RoPax swept/oval span,
beam, crown level, nominal length, lateral limits and reviewed form. No
arbitrary rings can be supplied. New sloping crown and rounded-rectangle
designs remain available as specimens, not silently imposed on existing ships.
See [production funnel consumption](design-review/funnel-consumption.md).


### Unified component catalogue (0.8.24)

Select ship parts with `components.find(...)` / `components.get(id)`.
The catalogue includes the five funnel families, wing perimeter, mast,
roof fittings and existing wheelhouses. A component owns its shape factory
and finishing contract; internal enclosure and mast geometry are not
separate selectable parts. Materials and decals remain independent.
For single-solid authoring use `components.resolve` with a `component`
reference (legacy `mesh` references remain readable). Attachment,
fit and resolved graph authority remain vessel-owned. Existing specialist
funnel painters preserve their reviewed cap/lighting; isolated funnel
previews use the common painted-steel material. No geometry or material
redesign was undertaken.
