# Hull design harness — 0.8.01 study

## Purpose and scope

Capture executable hull design knowledge rather than asking each agent to recreate historical studies. This is an opt-in development harness built on existing Ahab mesh builders, not a replacement generator, catalogue migration, or vessel aesthetic approval. It starts from the 0.7.13 Mac-verified regression baseline; no separate 0.8.00 archive is implied. Production dispatch, frozen assets and historical expectations are unchanged.

## Agent workflow

From the repository root:

```sh
.venv/bin/python -m tools.hull_study --presets
.venv/bin/python -m tools.hull_study runs/hull-study --jobs 4
.venv/bin/python -m tools.hull_study runs/next-study --plan my-plan.json --jobs 4
.venv/bin/python -m pytest tests/test_hull_study.py -q
```

The destination must not exist. Keep generated artifacts in `runs/`, not vocabulary. The default sweep renders all eight headings, hull-only and with neutral test architecture. A rejected design request is recorded in the manifest and does not stop the rest of the sweep. Unexpected rendering/integrity errors still fail the run.

A plan is a JSON array of cases, e.g.:

```json
[
  {"id":"long-bow", "preset":"trawler", "parameters":{"bow_run_scale":1.2,"stern_run_scale":0.8}},
  {"id":"aft-cabin", "preset":"barge", "parameters":{"beam_scale":0.95},
   "placement":{"a":70,"b":77,"width":12,"height":3.5,"min_width":4,"margin":1,"style":"tapered","assembly":"house-only"}}
]
```

Each case records the exact request, derived spec, mesh, semantic deck IDs, heading information, profile (where applicable), centred house mesh and parts, support polygons and native PNG hashes. Conventional hull frames are translated to/from the centred native study frame; the dedicated working-craft painter uses its original centred frame. Pixel art comparisons use real Ahab rasterisation and nearest-neighbour enlargement, not synthetic images. Deterministic parameter combinations have no random seeds.

## Bounded parameter vocabulary

| Preset | Donor | Options |
|---|---|---|
| collier | collier-g2-112-r20-a | Shift the existing aft profile transition ±4 native px; preserve deck elevations and waterline |
| barge | barge-reviewed-g2-80-v1 | Beam factor 0.9–1.1, freeboard −0.5 to +0.75 native px, bow/stern run factors 0.8–1.2 |
| trawler | trawler-g2-64-v1 (legacy station-built donor) | Same beam/freeboard/run factors; bow rake and stern overhang ratios 0–0.06 |
| deck-cargo | deck-cargo-g3-80-northsea | Beam ±2 px, forecastle end ±4 px, forecastle height ±1 px, side rail −1 to +0.5 px |
| raised-ends | coastal-g2-128-continuous-v2 | Existing R56 tangent walls and loft decks; discrete projected lifts 1, 1.5, 2 px; bow optional, poop mandatory in this preset |

Bounds are exploratory constraints for these named donors, not approved aesthetic limits or universal naval dimensions. Run factors remap station x positions monotonically with anchors at 0, 20%, 78%, 100%; they do not resculpt transverse sections or recalibrate heading scales. The station/contour freeboard operation changes deck height above water; contour layers above water are remapped. Some donor study metadata remains reference-only. All other parameters are rejected. Add vetted donors explicitly rather than loosening ranges blindly.

## Reusable placement interface

`src.hull_study.build(preset, parameters)` compiles the source mesh using existing builders. `candidate.deck()` provides `height_at(x,y)`, `usable_width(x,level,margin)`, `place_box(...)`, `place_tapered(...)`. Coordinates are native geometry pixels: bow x=0, centreline y=0, datum z=0. `renderer_parts` translates all geometry, including polygon and sweep vertices, into the renderer's coordinate frame. The shared `horizontal_deck_surfaces` function identifies labelled horizontal caps; the study removes areas shadowed in plan by higher hull facets and measures support against the real cap. Rectangular widths are reduced only when `min_width` authorises it; tapered footprints intersect the inset symmetric deck plan while retaining a continuous minimum-width core. No automatic longitudinal movement, step-spanning blocks, or guessed heights. Margin is native geometry clearance, not a guarantee of one visible pixel in every projection. Contact tolerance is 1e-7 native units, unrelated to raster regression tolerance. Probe houses use the existing mesh and decal paths; a short landing can use a single house. A neutral cabin/helm/stack is a support probe, not finished family grammar.

## Evidence and lessons

The first sweep exercised 12 cases across four builders. A narrow barge required width fitting. The next sweep added bow/stern run remapping, paired rectangle/taper comparison and R56 raised bow/poop landings. Visual inspection exposed a centred-to-conventional frame bug for polygon vertices; it was fixed and rerasterised, and a mesh translation regression test was added. All 18 positive cases render at all eight headings (288 native PNGs), and an explicit cross-step request is rejected. The four unmodified donor mesh vertex arrays reconstructed within 1e-12 world units; raised-end presets intentionally differ from the original shell. The narrow barge fits 11.36 px instead of 12; the aft rectangle fits 7.56 px while the tapered house reaches 12 px at its widest point. Modern forecastle changes move the cabin base from 11.3 to 13.3 native px; raised poop height from 13.6328037 to 14.7875043. No arbitrary painted-hull transformations were attempted.

The comparison sheet retained here is illustrative, not approval of the new geometry. Full run evidence is separate. Existing renderers produce study colours for conventional rebuilt hulls, not necessarily the exact frozen painted reference. Rebuilt defaults match source mesh positions for four donors, not necessarily production paint. The neutral probes do not certify windows, navigation, cargo, rails or full family grammar. Flat landing evidence is conservative: a continuous hull with shallow sheer may have no recognised planar landing; no general sloped-deck foundation, arbitrary bulwark notch/subtraction, midships tangent extension, arbitrary frozen mesh conversion, manifold certification or automatic promotion yet. Existing supported R56 limits are retained. Next work should be driven by actual vessel design needs (e.g. stepped/swept foundations or a specific notch), not a universal mesh abstraction.
