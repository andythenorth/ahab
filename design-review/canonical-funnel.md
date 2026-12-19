# Canonical funnel material (0.8.15 candidate)

## Decision

Use one painted-steel funnel body material (`funnel.painted-steel`): reserved palette indices 180, 181, 182, 184. Colour is a GRF compile-time operation. Do not model historic black, red, ochre or buff as production choices. The common conventional cylinder shader adopts R124, with its reflected-edge tone order and directional lighting. The cap and optional band are independent finishing operations, retaining established marking intent. Swept/slab-sided and working-craft geometry-specific lighting remains appropriate; these are not additional material definitions.

The ten historical definitions are explicitly addressable for replay but absent from ordinary discovery and the production catalogue. Studio generation/rerolls and normal programmatic generation mark new recipes with `funnel_material='funnel.painted-steel'`. Historical output now requires the explicit `historical_funnel_livery()` study/regression context; there is no production funnel policy or generation switch.

## Reproduction

From the checkout, run `python -m tools.study_canonical_funnel runs/canonical-funnel --workers 3`. This uses real mesh hits, existing render paths and actual funnel ownership evidence. The controlled specimen study compares three sizes, banded and plain, at eight headings against generic R124 and R21. All 48 canonical specimen cases match R124 exactly. Enlarged atlas images are nearest-neighbour displays of native indexed sprites.

The vessel comparison covers 16 recipes across generations 2–4 and eight headings (128 before/after pairs). 87 views change, 41 remain exact; 1199 native pixels change, all funnel-owned. No changes to silhouette, ownership masks, non-funnel base or final pixels, or reserved index leakage. Evidence: [specimens](canonical-funnel-specimen-evidence.json), [vessels](canonical-funnel-vessel-evidence.json), [specimen atlas](canonical-funnel-specimens.png), [vessel close-ups](canonical-funnel-closeups.png). This is representative coverage, not exhaustive fleet verification. The close-up sheet crops around the actual reserved body pixels for visual inspection only; validation uses full native rasters and ownership masks.

## Boundaries

No new palette reservations, geometry, hulls or historical fixture changes. Approval baseline unchanged; advisory membership detection reports consolidation. Forty obsolete catalogue preview PNGs were removed, and the catalogue rebuilt. Historical design-review assets remain. Roof red palette ownership is separate and outstanding. The paired navigation-light/companionway TODO is retained. Default parallel test configuration unchanged; local verification uses serial pytest because pytest-xdist is unavailable. See verification record for completed checks and limitations.
