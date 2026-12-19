# 0.8.18 palette ownership experiment

Base: supplied 0.8.17 material consolidation. No ACT palette changes, frozen hull changes, regression fixture replacements or library approval-baseline updates.

- House roof reservation: indices 40–47 inclusive. The fixed tonal wheelhouse shader uses 40, 42, 43, 44. Neutral roofs/decks remain neutral.
- Port navigation light: 183, unchanged.
- Candidate funnel reservation: indices 162–169 inclusive. Conventional cylinders use 162, 163, 164, 165, with the existing reflected-edge tone order. Specialist geometry samples the candidate ramp. The palest four indices are not needed by the conventional cylinder. This is a trial, not final artistic approval.
- `hull.purple`: indices 136–142, with the original height and normal-dependent formula extracted to `src/composition/hull_shader.py`. Existing edge and contact treatments remain separate.

Known conflicting uses have been migrated at their paint boundaries (including legacy frozen hull paint at load, cargo gear, exposed decks, doors and hovercraft accent colours). Hover trim now uses 182 and 184, not 183. The hull source layer adapts old red indices to dark boot-stripe or timber deck tones; frozen input assets remain untouched. This is not a blanket final-sprite remapping operation.

## Evidence and reproduction

`python -m tools.study_palette_reservations runs/palette-reservations` renders the previous and trial funnel treatments on identical traced cylinder hits, three sizes and eight headings (48 native indexed renders). Inspect `palette-reservations-atlas.png` for the retained comparison. The candidate is visibly lighter and less saturated than the old ramp. The production catalogue was rebuilt with `python -m tools.build_composition_catalogue`: 37 definitions, 156 reference PNGs and eight vessel applications.

`python -m pytest -q tests/test_composition.py tests/test_funnel_livery.py -k 'not production_rasters'`: 12 passed, one deselected. Includes reservation disjointness, sentinel-mask protection and equality with the old purple hull shading formula. The sample final-layer ownership audit (`palette-reservations-evidence.json`) covers 14 conventional views from seven examples, no sampled reserved roof pixels on hull or equipment and no sampled reserved funnel pixels outside stack components. Two barge views lack the necessary exported layer-directory evidence and are unchecked. The roof audit identifies component ownership, not full per-face ownership for every roof or exposed accommodation deck. The entire fleet is not certified; RoPax and working-craft paths need broader ownership verification.

The historical raster fixtures are unchanged and the historical replay context still uses old palettes. Exact raster regression migration and a complete routine/machinery test run remain outstanding. These are intentional paint changes, not a claim of full raster equivalence. No historical expectation hashes were regenerated. The approval checker remains advisory and its baseline is unchanged.
