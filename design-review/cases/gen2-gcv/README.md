# Gen 2 GCV — 0.6.30

The reviewed all-aft steam coaster grammar is integrated in `src/house_design/gcv_g2.py`; `gcv_g2_decals.py` applies face-local paint. `vocabulary/gcv-g2/` contains the six approved intermediate massing templates and their source profile metadata, not replacement hulls. The only rendered hulls are the unchanged `coastal-g2-{44,64,80,96,112,128}-v1` frozen vocabulary assets. Template forecastle/poop parts are discarded before rendering. Tanker/collier geometry is not changed.

## Rules

- One or two lower volumes, compact enclosed bridge, optional small service room between bridge and stack, tall steam funnel. Lower house length/breadth, bridge breadth, and service placement use separate seed domains. Large ships have a weighted shift/truncate/short-terrace branch. House span limited to Gen 3 equivalent +3.1 units.
- Size-biased hold count and asymmetric/equal divisions, independent working gaps, cargo mast heights/thicknesses and derrick placement. Each hold assigned a derrick; gear rerolls do not shift holds. Hatch rerolls preserve count but redistribute span and refit gear. Mast rerolls adjust connected booms with mast height. Separate hatch, gear and mast compositor layers and toggles. No rigging stays.
- Doors and bays are supported across sizes where they fit; light gallery only at 112/128. No dark facade branch. Default biased towards deck-colour weather deck (71/72) with pale edge (13); warm (109/110) alternative. Openings are face decals, not holes in mesh. Timber inset covers with contrasting coamings.
- Deterministic bounded retry for an infeasible candidate. `gcv_trial` and `gcv_retries` expose the actual seed used. Ordinal contributes to component seed; strength is recorded but not used to scale these parameters.

## Evidence

`rounds/` preserves the original native studies including recipe JSONs, resolved graphs, meshes, layers, images and scripts. Earlier common-hull variants are superseded by the frozen-hull round. The original side-elevation studies are included for design history. The failed independent rasteriser and screen-space decal experiments are excluded from the accepted evidence; historical wrappers retain their original temporary-path assumptions and are not supported production entry points. `references/` holds the supplied visual references. `release-validation/` contains the integrated 0.6.30 recipes, native meshes, all-heading sprites, layer checks and seed-sweep results. The production route does not import any historical wrapper.

## Limits

132 seed/ordinal combinations checked, no retries; 96 integrated native renders (six sizes × eight headings × with/without hatches), exact reconstruction including semantic hints and identical base hull layers for matched headings. Frozen hull bytes verified against 0.6.29. Actual loaded cargo sprites remain downstream work. Deck rim is face-local, not guaranteed exactly one screen pixel at every angle. No independent tanker-agent digest provided. The older Gen 3 ferry fixture failures are present in baseline; do not update those fixture hashes as part of GCV work.
