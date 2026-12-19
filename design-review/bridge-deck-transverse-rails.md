# Transverse bridge deck rails — 0.8.12

Base: 0.8.11. Existing forward cross rails or solid wing panels already connect the side perimeter to the cabin sides. The missing two aft returns now use the existing thin 0.45-unit open-rail section in both wing configurations. The aft face of the cabin meets the aft edge of the current R26 supporting storey, so the two separate returns terminate at the cabin sides rather than crossing the cabin footprint. They are owned by the supporting storey, not the intrinsic wheelhouse. Existing longitudinal rails, wings, stair geometry and deck dimensions are unchanged. Companionway relocation remains deferred.

`wing.merchant-panelled` supplies the rail boxes from the existing cabin and deck dimensions. No new library identifier or option. The graph includes the new rails with explicit support edges; reviewed replay preserves the historical node set and exact geometry. The descending-wall edge shader distinguishes forward and aft transverse rail stations and uses the appropriate facing normal. Actual rail hits, deck pixels and protected apertures are not overwritten by the fallback highlight.

## Reproduce and verify

Run `python -m tools.study_bridge_wings --output runs/transverse --audit-render` on this tree and on 0.8.11. Native renders use the first reviewed hull per length, seed 42, ordinal 0, strength 1, semantic hints and warm deck. The comparison covers all headings of both wing settings at 80/96/112/128px. All 64 palettes and navigation-light counts match. Twenty views are pixel-identical; 44 change by one to six pixels. The independent audit reports 152 passes, 32 unchecked, zero failures. The 360 recipe comparisons enumerate all 40 reviewed arrangement slots for seeds 19/42/43, each with reviewed, explicit on and explicit off policy. All 120 reviewed recipes are exact; the other 240 differ only by the two rail nodes, their support edges and corresponding preview parts.

- [Comparison atlas](bridge-deck-transverse-comparison.png), [evidence](bridge-deck-transverse-evidence.json).
- Focused tests: `python -m pytest -q tests/test_bridge_wings.py tests/test_collier_topdown.py` (11 passed); final rear-facing rim and geometry controls (2 passed). `python -m pytest -q tests/test_collier_r26.py` (2 passed, 7 subtests passed).
- Existing approved fixtures and baseline are not edited. The Meshes catalogue previews for the wing entry were regenerated. No live browser or full machinery suite verification.

- Routine `make test JOBS=0`: 197 passed, 123 deselected in 176.12s. Serial fallback; parallel performance not measured.
