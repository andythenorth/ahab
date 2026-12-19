# Material library review — 0.8.14 candidate

Base: supplied `ahab-0.8.13-paired-navigation.zip`. Scope: existing shader operations and palette ownership; no new production vocabulary or accepted aesthetic changes. The owner approval baseline is deliberately untouched.

## 1. What a material owns

A material definition selects its indexed ramp and surface treatment. Lighting coordinates and ray-hit ownership are explicit inputs. The caller owns geometry, apertures, occlusion, physical rails, perimeter/join removal, contact shading, deck masks and paint order. These are not extra materials. Do not merge finishes solely because they look similar. Do not infer material identity from final pixel indices.

| Current implementation | Classification | Next action |
|---|---|---|
| `house_design/material_profiles.py`, `composition/materials.py` | Shared 3-tone white/ochre/timber walls; 2-tone native checkerboard decks and steam roof | Existing definitions authoritative. Route exact matches through them. |
| `house_design/structure_shader.py` | Distinct local 1.45, RoPax 1.5 and heading-relative lighting; continuous working-craft lighting | Keep lighting policies distinct; caller can supply existing tones. |
| `structure_shader.funnel`, `rounded_funnel` | Shared round-cylinder shader families, reserved red body, cap and optional band | Review current equivalence classes below; retain historical replay and distinct cap/stripe contracts. |
| `structure_shader.legacy_banded_body`, `legacy_collier_body`, `freight_finish.paint_recovery` | Legacy three-tone/other barrel overlays; cap and top may be painted elsewhere | Do not fold into radial cylinder shader. Trace callers and band ownership first. |
| `composition/roof_shader.py`, `reference_wheelhouse.py` | R26 native directional edge + five-phase tonal roof, red and charcoal replay | One future production roof material with exclusive red indices; no colour parameter. See palette gate. |
| `house_design/decals.py`, `rail_ownership.py`, `gcv_g2_decals.py`, `collier_g2_decals.py` | Existing exact matches for generic roofs and deck fields; white and ochre walls | Migrated matched ramp applications to canonical `Material.apply`. Historical roof-name mapping remains compatible. |
| `collier_reviewed_base.py`, `collier_reviewed_decals.py`, `collier_r26.py`, `barge_gen2_decals.py`, `barge_reviewed_decals.py`, `ropax_decals.py`, `ropax_surfaces.py` | Already partly canonical; other treatments retain separate ownership | No blanket replacement. R26 experimental component already calls shared wall and roof material operations. |
| `freight_finish.py`, `freight_layout/materials.py`, `roof_rails.py`, `stern.py`, `freight_semantic_finish.py` | Layered freight finish, e.g. walls [9,11,13] vs [11,13,14], plinths [8,10,12], [5,6] or [41,42] deck, [42,43] roof | Shared exact white treatment migrated in recovery/shoulder paths only; other ramps not equivalent to current definitions. Trace final overpaint and classify. |
| `house_design/hold_shader.py` | Depth gradient and coaming/floor stiffness cues based on physical aperture and projection | Candidate specialist material/operation; do not turn into generic checkerboard. |
| `pixel_hints.py`, `hull.py`, `barge_hull_paint.py`, `hull_edge_finish.py`, `raised_bulwark_finish.py` | Hull-specific surface roles, draft, deck edge, dither, waterline, contact; overlapping red/brown indices | Do not change established rendering core. Inventory ownership before any hull palette allocation. |
| `vessels/fishing_geometry.py`, `deck_cargo_geometry.py`, `steam_working.py` | Shared continuous view-space tone and indexed-ramp painter; family-local ramps | Good second extraction target for wall and equipment shaders, without changing coordinate frame or ramp cardinality. |
| `vessels/hover_reviewed.py`, `hover_utility.py` | Specialist cabin, duct, skirt, red markings and glass treatments | Distinct architecture; respect existing colours. Red trim conflicts with candidate roof reservation. |
| `deck_gear.py`, `ropax_render.py`, `house_design/ropax_decals.py` | Specialist painted/geometry equipment, hatch/hold, clipped and swept surfaces | Audit role and final ownership before promoting a material; geometry stays independent. |

Not an exhaustive per-branch execution proof. Scope deliberately avoids new general rendering abstractions.

## 2. Migration performed

- The material registry no longer imports the decal module for the steam roof ramp. `STEAM_ROOF` lives with material profiles. `ROOF_MATERIALS` maps legacy recipe names to current identifiers; `decals.ROOF` remains the compatibility mapping of the same profile constants.
- Conventional house and ferry roof field painting, and coplanar rail restoration, consume the same material API. Masks, rail pixels, native parity and paint order are retained.
- GCV/early collier white/ochre wall and brown/tan/neutral deck applications with exact ramp matches consume the library. Freight recovery/shoulder white wall bands use the same existing material; distinct darker bands are retained.
- No registry metadata, IDs, parameters, reviewed palette or catalogue images changed. Library expansion check produces the same warnings as 0.8.13. No new preset. No roof geometry or navigation logic change; the deferred companionway clipping problem is documented beside the planner.

## 3. Funnel nomenclature and duplication (approval required)

Render the ten definitions on one genuine cylindrical mesh, fixed placement and eight headings, in current and historical modes. Compare both native pixel bytes and body/cap region ownership. See `material-profile-evidence.json` and `material-profile-atlas.png`.

Current plain, default-profile groups:

| Shader family | Exact current specimen equivalence group | Legacy source ramp order after reservation |
|---|---|---|
| R124 | `funnel.ochre` | 180,182,184,181 |
| R124 | `funnel.black`, `funnel.red` | 180,182,184,182 |
| R124 | `funnel.buff`, `funnel.generic` | 180,181,184,182 |
| Rounded R21 H | `funnel-rounded.ochre` | 180,182,184,181 |
| Rounded R21 H | `funnel-rounded.black`, `.red`, `.buff`, `.generic` | 180,181,184,182 |

Historical black/red/buff/generic/ochre names describe old pigments, not current red livery. Recommend a future production presentation with two shader families and only distinct reviewed tone profiles. Keep old identifiers readable for saved graphs and exact historical replay. Do not remove or alias entries in the runtime yet. The specimen equivalence does not prove equivalence under arbitrary overrides: `vessel_funnel_material` chooses band and stripe limits based on legacy style, R124 supports stripes and R21 H ignores them. Need exact banded cases, and different heights/diameters, before reducing selection. Name production treatments for behaviour, rather than old pigments or revision numbers. Owner review needed before baseline/identifier changes.

## 4. Wheelhouse roof palette gate

Owner direction: single red default roof ramp, globally exclusive to wheelhouse roof shader; compile-time GRF recolour, no colour randomisation parameter. Keep historical replay for old graphs.

R26 tonal roof currently paints 41 (dark edge), 42/43 (field), 44 (near edge) or grey 5/6/7/8. None of these are exclusive. `pixel_hints.paint` explicitly writes 41/42 on Gen 2 waterlines, `deck_gear.HOLD` uses 40–43, and freight roof/field code uses 41–43. Grey tones are shared throughout. The funnel reservation (180,181,182,184) must remain exclusive; 178/179 are waterline, 183 is a navigation-light index.

The trial uses the same production tonal shader with an owned-hit index substitution 41→162, 42→163, 43→164, 44→165. Only roof-owned pixels change; no silhouette or geometry edit. This is a **trial**, not a new material or reserved range. The atlas shows it is materially brighter/salmon-toned, so an aesthetic decision is needed as well as a reservation decision. `hover_reviewed.py` and `hover_utility.py` explicitly paint red accent indices 163 and 165, so this range is not currently available. Static source evidence is sufficient to reject an immediate reservation, not sufficient to certify other indices as free. Dynamic ramp/nearest-palette consumers and animated palette ranges also need examination.

Recommended approval: investigate making 162–165 exclusive via a reviewed hover accent migration and whole-fleet ownership audit. Alternative: preserve the darker legacy red appearance by clearing 41–44, which would touch far more consumers. Do not repurpose the funnel, navigation or waterline indices. Do not change the DOS palette bytes. After approval of actual indices and appearance, the production roof shader should paint the reserved tones directly (not remap full sprites); keep legacy red and grey only for explicit historical replay, verify every affected rendered owner, and expose no roof colour parameter. Scope later to the other wheelhouse families.

## 5. Reproduction and limitations

```
python -m tools.study_material_profiles runs/material-review
python -m tools.material_migration_probe runs/material-review/migration.json
make check-libraries
```

Run the migration probe in the pristine base and candidate with the same environment and compare JSON. The atlas uses cropped real native raster samples enlarged 4x; PNGs are generated under runs. No new approved treatments; no approval baseline update. No catalogue styling work.

Verification: 88/88 native before/after views including their palettes matched on 11 recipes. Routine run: 200 passed (serial, started before the final alias/rail-join refinement); final focused checks including R26 golden rasters: 14 passed and 7 subtests passed. Independent six-family design audit: 73 pass, 37 unchecked, 0 fail. See `material-migration-verification.json`. Full final routine rerun and full machinery suite not completed; parallel performance not benchmarked (`pytest-xdist` unavailable). No changes to historical fixture files, palette bytes or approval baseline.
