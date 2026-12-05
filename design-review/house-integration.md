# Shared house grammar integration — 0.6.14

Base: 0.6.13 development distribution. No frozen hull changes, no new hulls, no changes to the Gen 4 cargo massing/hold policies.

## Production routes

| Generation | Families | House implementation |
|---|---|---|
| 2, 3 | gcv, bulker, packet | `house_design.freight`: native-unit support graphs, fitted to chosen hull |
| 2 | pax | Existing `house_design.passenger` lower/upper matrix |
| 2, 3 | mail | Existing passenger/mail matrix |
| 3 | pax, roro, bidi | Reviewed ferry rounds 4–5, via `house_design.ferry` |
| 4 | gcv, bulker | Existing `vessels.gen4_cargo` (unchanged) |

All six nominal sizes per row. The Gen 3 passenger auto selection uses the reviewed continuous-v2 hull; explicit hull selection remains possible. Existing catalogue entries are not deleted or modified. Other families retain their former routing.

`house_design.operations` contains shared footprint, top/bottom, seed stream, polygon and supported-subtree transform helpers. `ferry_anchors` contains the family-specific initial layouts and size bands. `ferry_roles` handles saloon subdivision, helm and exhaust choices. `ferry` composes these with the access-envelope constraints. Invalid mixed arrangements are rejected and deterministically retried. The face painter is shared and renders the retained ferry face roles as well as the existing freight and passenger roles. No replacement renderer or process-global monkeypatch is required.

Freighter policies use the reviewed 80px compact house and 96px taller bridge proportions, a lower aft shoulder and a supported stack; independently seeded lengths, bridge breadth/height, stack dimensions and bounded layouts. Remaining sizes and Gen 3 motor variants are adaptations, not independently approved visual studies. Gen 2 passenger and mail expose the retained passenger matrix; mail no longer samples the old inherited packet/passenger layout sampler. These choices need visual review. Cargo is excluded from the house graph and retains standard deck equipment generation.

## Review and export

A resolved graph, canonical house mesh (native coordinate frame before heading projection), indexed mesh-only render, face-decal overlay, composite and optional hints are exported. Inspect shows the mesh-only and house-decals rows whenever present. Glazing reroll is available independently for Gen 3 ferries. Other house families keep seed-based house rerolls. The Shapely dependency is used only for geometry operations/validation, not shading.

The study's selected round 4/5 seeds are recorded in `tests/fixtures/gen3-ferry-rounds-4-5.json`. With grey deck, equipment off, mixed mode and first candidate, they reproduce the reviewed graphs. Tests cover all 36 graph hashes and representative SW/S base/hint hashes across the three families. Tests also cover ordinary Studio generation, hint export and independent ferry glazing rerolls. The test fixture stores only hashes, not precomputed candidate recipes.
