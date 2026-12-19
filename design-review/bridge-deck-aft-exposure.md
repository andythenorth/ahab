# Exposed deck aft of solid bridge wings — 0.8.11

Base: supplied 0.8.10. Newly generated explicit or mixed wing-on R26 graphs retain the existing solid front and outboard panels and the same deck envelope. The ordinary rails aft of the panels now use the same 0.45-unit width and 0.45-unit height above deck as the wing-off configuration. The supporting-storey painter finishes actual visible deck samples aft of the wing termination using the existing deck material, and applies the owned descending-wall rim only within the low-rail spans, excluding protected aperture/light/stair pixels. The high forward panels retain their historical identifiers but are excluded from the low-rail finish. No additional configuration parameter, geometry preset, or library identifier.

Historical `reviewed` endpoint resolution retains the old rail geometry; previously saved graphs preserve the old finish. The existing 0.8.10 wingless configuration is unchanged. Intrinsic wheelhouse, support, companionway, wing wall and hull geometry are unchanged.

## Reproduce

Run `python -m tools.study_bridge_wings --output runs/aft-final --audit-render` in this tree. Run the same command in the supplied 0.8.10 tree for comparison. Both use seed 42, ordinal 0, strength 1, first reviewed hull per size, semantic pixel hints and warm deck. Compare final indexed pixels and palettes per heading. The additional timber comparison uses `collier-g2-128-r20-a`, seed 42, ordinal 1, strength 1, `wing_policy=True`, with hatches, gear, masts and semantic hints enabled and warm deck. The recipe audit enumerates all reviewed arrangement slots across the seven frozen hull variants for seeds 19, 42 and 43, for each of `reviewed`, `False`, `True`.

- [Native before/after crops](bridge-deck-aft-comparison.png) and [128px timber crop](bridge-deck-aft-timber.png).
- [Evidence](bridge-deck-aft-evidence.json) includes recipe and raster hashes and independent checks.
- 32/32 wing-off views remain identical; all 32 wing-on views intentionally change; all 64 palettes and navigation-light counts are unchanged. The independent audit reports 152 passes, 32 unchecked, zero failures.
- 360 recipe comparisons: 120 historical and 120 wing-off exact; 120 wing-on differ only in the two aft rails and deck finish metadata.
- Focused tests: 12 passed (including broadside native deck ownership for both wing settings at all four sizes); fixture and approval baseline files unchanged. The full machinery suite is not part of this local correction.
- Routine `make test JOBS=0`: 197 passed, 123 deselected in 168.29s. R26 approved-raster and reference tests: 4 passed and 7 subtests passed. Serial fallback used because pytest-xdist is not installed; the parallel default is unchanged.
