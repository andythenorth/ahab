# 0.3 verification

- All 68 catalogue assets passed stored checksums; independently compared all 396 files belonging to the 36 prior hulls against the 0.2.2 ZIP, byte-identical.
- 32 new specialist hulls × 8 headings = 256 final hull renders. All native indexed sheet cells fitted.
- 5,040 deterministic recipes over three seeds, 12 candidate ordinals and eligible family/generation/length/hull-selector combinations. 487 distinct family/size/layout combinations, 118 of 123 primitives used. Five spare primitives were not selected in this sweep (`special-barge-coaming-18`, `-84`, `-96`, `special-barge-house-30`, `special-trawler-house-9`); all still have isolated previews.
- Recipe constraints include placement and upper-deck bounds, aft barge house, short motor exhausts, coaming clearance, mirrored bi-di bridge and funnel placement, inherited mail provenance, and unsupported family/size checks. These are not a general mesh collision test.
- Final review: 153 vessel candidates × 8 headings = 1,224 actual renders. All fitted Sam's native sheet cells without clipping; renderer assertions verified unchanged unoccluded hull pixels and exact indexed layer recomposition. 10 coaming candidates and 3 large twin-bridge central-upper-deck candidates included.
- 123 independently rendered primitive rows × 8 headings = 984 actual renders. The vehicle passage and coaming previews use their actual component geometry.
- Live HTTP smoke tests: 8 full-range runs (single-direction, bi-di, barge G2/G3, trawler G2/G3, continuous mail G2 and packet G3), 44 vessels/88 preview headings. All had 273×86 indexed two-heading sheets. Eight-heading inspection, fixed-hull reroll and ZIP export also passed; exported ZIP contained 73 files, including layers, hull mesh and vocabulary. See `test_http_v03.py` (against a local server).
- Python compilation and JavaScript syntax check passed. Direct browser UI interaction and in-game rendering were not tested. Full general collision and hydrostatic checks were not performed.

Earlier release verification records follow.

# 0.2 verification

- 12 frozen hull assets: original catalogue SHA-256 checks passed.
- 3,744 deterministic compositions, 3 seeds × 16 variants × 78 family/generation/size combinations. Basic mesh bounds passed, no exceptions. All 78 primitives selected at least once; 232 family/generation/size/layout combinations observed.
- 78 assembled candidates rendered in both preview headings and all eight headings (156 + 624 native renders); all 78 full Sam template sheets written without clipping.
- 78 isolated primitives × 8 headings (624 native renders). Each composed into a native indexed review row.
- 21 bridge diagnostic renders (7 variants × 3 headings). Restored shader-only reference matches the previous accepted image pixel-for-pixel in SW, S and NE.
- All renders produced with existing ray tracer, indexed DOS palette, and internal assertions for unchanged unoccluded hull pixels and exact layer recomposition.
- Live HTTP test: catalogue, primitive page, full-range generation (6 items), individual reroll with frozen hull, inspection (8 headings, 900×109), export (73 files including primitive vocabulary). Passed.
- Python compilation and JavaScript syntax check passed. No live browser or in-game testing in this round.

The composition test does not prove aesthetic quality or complete collision-free geometry. Bridge and decal experiments are still experimental; primitive entries are not human-approved.


## 0.2.1 targeted tests

- Verified SHA-256 and byte preservation of 12 original hulls, checksums of 12 trial hulls.
- 384 deterministic pax/mail recipes, 72 stern-reaching instances, all size/generation/hull-type combinations represented.
- 96 checks of default and trial selection.
- 60 rendered candidate composite sheets, 480 headings. Layer recomposition checked by renderer; all sheets fit.
- Python compilation and JavaScript syntax passed.
- Full prior regression suite timed out; not claimed passed. Live UI/backend HTTP and in-game testing not repeated.

## 0.2.2

- All 24 older frozen hull assets unchanged; all 36 checksums passed.
- 2,016 deterministic recipe/design checks, 54 distinct architecture names.
- 38 candidate vessels × 8 headings = 304 heading renders. No clipping; pixel-exact layer checks passed. Stern-conforming polygons sampled for containment in the deck outline.
- Live HTTP catalogue, six-size Gen 3 pax v2 previews, 900×109 all-heading inspection, and fixed-hull reroll passed.
- Python compile checks passed. Full broad mesh compilation sweep timed out; complete collision testing, browser interaction and in-game validation not performed.
