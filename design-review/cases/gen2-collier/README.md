# Gen 2 collier

Current default at 80–128px: [R19 integration](r19/README.md). The following is the historical legacy grammar, still selectable by explicit hull ID; 44/64 remain unchanged.

# Gen 2 collier — production candidate, 0.6.31

Production routes: `src/house_design/collier_g2.py` and `collier_g2_decals.py`, called only for Gen 2 bulkers on `coastal-g2-{44,64,80,96,112,128}-v1`. Existing hulls are frozen and all upper works are fitted to the original deck profile. Three weighted island types (forward, Dyna, flatiron), independent seeded support/bridge/plant/hold/mast/decal domains, compact/stepped/long aft casings. Wheelhouse longitudinal depth 4.6–6.9 native units, minimum height 3; no thin bridges. Original forward bulwark preserved. Flatirons have lower supports and shorter masts/funnels; conventional vessels have taller funnels. Main wells have size-dependent asymmetric divisions; larger vessels can acquire a raised quarterdeck hold where sufficient level deck remains. No cargo derricks. Face-local doors, bays, portholes, bridge glazing and white-edged deck or warm weather decks. All finishes are indexed palette and rendered natively.

`history/` retains initial massing and mast comparison sheets; `validation/` retains the final massing/layer comparisons and selected recipe batches. Historical raw runs and wrappers remain in the original 0.6.35 archive. Reproduce current validation using `PYTHONPATH=. python tools/validate_collier_g2.py` (output: `runs/gen2-collier/validation/`). The original validation sampled 192 seed/ordinal combinations, 144 full native renders and 36 layer-disabled renders. Both original integrated rounds completed their sampled geometry and compositor checks without fallback. Disabling a layer did not mutate other equipment definitions or the base hull/house/funnel images; independent equipment rerolls were checked.

Limitations: no loaded cargo-state test, no exhaustive seed proof, white perimeter shading is face-local and not guaranteed precisely one projected pixel, open holds use solid coaming meshes and dark floor rather than hand-shaded ribbing. Hull shape below deck deliberately deferred to the shared-hull context.
