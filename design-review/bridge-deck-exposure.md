# Wingless bridge deck exposure — 0.8.10 experimental correction

Base: supplied 0.8.09. Scope: newly generated reviewed R26 colliers with `wing_policy=False` (including mixed Studio selections). The support-storey envelope, intrinsic wheelhouse, stairs, wing-on geometry, hull and cargo allocation are unchanged. Existing saved wingless graphs retain their original finish.

## Finding and correction

At broadside the previous solid rail box could occlude the whole narrow deck. Native ray-hit comparisons tested three thinner sections across 14 hull/arrangement samples (42 cases), after an initial five-section 128px study. The selected 0.45-unit rail thickness and 0.45-unit height above the supporting deck are a pixel-art proxy, not an assertion about real-world rail height. No new parameter or preset. The storey's deck uses the existing brown or neutral checkerboard material. Where a physical rail falls between pixel samples, the shared `exposed_deck_wall_rim` operation selects the uppermost owned descending-wall pixel directly below the visible deck, inside an actual perimeter rail span, outside protected aperture/stair/light pixels and away from sampled rail pixels. This does not consume deck pixels or create a duplicate rail. Do not apply this operation to an enclosed wing wall.

## Evidence

Run `python -m tools.study_bridge_wings --output runs/bridge-deck-final --audit-render` for the 64 native views across all four sizes. See [atlas](bridge-deck-exposure-atlas.png) and [128px timber comparison](bridge-deck-timber-comparison.png). The latter uses hull `collier-g2-128-r20-a`, generation 2, family `bulker`, seed 42, ordinal 1, strength 1, `wing_policy=False`, overlays hatches/gear/masts enabled, semantic pixel hints, warm deck. Generate the same recipe on 0.8.09 for the reference. Both resolved timber recipes and pixel hashes are in [evidence](bridge-deck-exposure-evidence.json); the sweep records actual visible roof and rail hit counts, two paints per heading for the full and no-funnel layers. The final native-visibility test checks that the broadside deck belongs to the supporting-storey mesh and remains visible in the rendered sprite at all four sizes.

- 32/32 wing-on pixel and palette comparisons identical to 0.8.09. All 32 off comparisons intentionally change; all palettes remain identical.
- 152 independent design passes, 32 unchecked, zero failures. The four off samples retain all six lateral navigation lights; existing 80px wing-on light coverage is unchanged.
- Historical fixtures and the reviewed vocabulary baseline are unchanged. The two off mesh catalogue previews are regenerated from the revised geometry. No new vocabulary identifiers.

- Routine `make test JOBS=0`: 197 passed, 123 deselected in 179.49s. Native open-deck visibility passed at all four sizes. Serial testing here because pytest-xdist is unavailable; the default local parallel configuration is unchanged.
