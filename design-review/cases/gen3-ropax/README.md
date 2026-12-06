# Gen 3 RoPax production integration — 0.6.34

Integrated from the 6 December 2026 19:09 handover into the supplied 0.6.33 development source. The 0.6.34 version bump and separate `ropax` family key are integration decisions: legacy RoRo and bi-di ferry generation remain available.

## Runtime

- Four frozen B/B3 hulls, 80–128px, registered with checksums, semantic surface metadata, previews and headings. The clipped mesh is authoritative; its open underside is intentional for waterline-clipped sprite rendering. Station rows are provenance, not a regeneration recipe. The original study measurements in decal metadata are historical; use the B/B3 geometry and sheer metadata for the final hull.
- Bridge-led house graph, fourteen size-dependent branches; the full Arran arrangement is available at 128px. Geometry generated from bounded options and deterministic seeded retries, not pre-rendered sprite selection.
- Normal composer, render task, hull cache, Studio, indexed layer export and graph interfaces. RoPax-specific surface, decal and shading functions are separated from the legacy render path. Navigation-light function is reusable, without changing existing family outputs.
- Company-colour hull 136–142; green ramp 96–103 or grey; outlined roof surfaces including passenger tan, GCV brown and neutral; shared roof-rail ownership for small height steps. Face-native bridge glazing, hull openings, doors and navigation lights. Rounded dark funnel shading in 170–177 with black cap; mesh-generated gear and optional short/radar masts.

## Verification

- All 32 canonical 19:09 final indexed sprites reproduced pixel-identically through the normal render task. Targeted unittest module: three tests passing, including graph resolution, family eligibility, overlay reconstruction and hints-off behaviour.
- Seeded production-route sweep: 128 distinct vessels, 32 per length, all fourteen architecture branches, 1,024 headings, support and layer reconstruction checks, no defective visible repeat groups. Six planned window groups were wholly occluded by paired stacks. The sweep preceded the last base-only layer separation and navigation-light helper refactor; the final reference fixture tests were rerun after those changes. Per-size results remain in the original 0.6.35 archive. Face-on exact glazing dimensions are not an assertion about oblique projections.
- Packaged runtime HTTP smoke: catalogue, full range, eight-heading inspection, indexed overlay reconstruction, keep-hull house reroll and hatch reroll passed. A separate 80px HTTP smoke on the integrated checkout also passed gear and mast rerolls and full indexed production export, including all eight headings and hull metadata.
- Legacy suite is not green. Targeted original-vs-integrated checks establish the same twelve historical ferry graph fixture failures and one historical ferry sprite fixture failure on both 0.6.33 and 0.6.34. Logs remain in the original 0.6.35 archive. The old Studio test also hardcodes 0.6.26, already stale on the supplied source. The full inherited suite has not been certified; existing fixtures have not been rewritten to hide failures.

## Reproduction

From the checkout after installing requirements:

```sh
python -m unittest tests.test_0634_ropax
python -m tools.validate_ropax /tmp/ropax-validation
python -m ui
```

No external study path or monkey patch is required at runtime. No generated run directories or ray-hit caches are included in the distribution.
