# R23 freeze / R24 112-E repair

Frozen R23 modes: 80 P, 96 P/Q/T, 112/128 Q/T. See `src/house_design/collier_r23.py` for geometry and roof paint rules. Seeded mode selection is independent of the arrangement stream. Strength 0 chooses P or Q as applicable. The R23 hold trimming preserves equal hold lengths and mast clearance.

All six 112-E arrangements had a 7.47-unit deck forward of the boiler casing. Tested forward margins 1.1, 2.3, 3.5 in four headings on F1-timber-2/B4 with Q. Selected 1.1 (6.37-unit casing extension), with no change to the casing height, beam, aft boundary, funnel centre, rails, or rear service cabin. Only the 112-E vocabulary was revised. R23 remains applied to all approved sizes.

All 80 arrangement/mode combinations passed geometry and equipment construction checks. The native full sweep rendered 56 reference headings plus all 12 affected 112-E combinations in at least five headings before the extended sweep timed out; missing reference headings were rendered separately. The five complete headings are shown in the retained sheet. `tests/fixtures/collier-r24.json` contains all 56 current reference hashes. Three focused geometry/routing and hold shader tests passed; the full fixture regression and exhaustive heading sweep were not rerun to completion. Mast feet require both gear and mast overlays. No hull files changed.

For the full sweep run `PYTHONPATH=. python -m tools.validate_collier_r24 /absolute/output/path` from the project root. The baseline R23 study uses 0.6.49 with the separate R23 study overlay, not this production route.
