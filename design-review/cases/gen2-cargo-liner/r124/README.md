# R124 — architecture and industrial finishes

Based on committed 0.6.40. Three architecture profiles crossed with four house stations and two stern modes yield 24 choices per size and family. One arrangement retains reference/flat/primary. Mixed mode deterministically cycles all 24. The original B/C frozen assets are untouched and not used in this pool.

- Stations: 80 .46/.40/.505/.49; 96 .38/.36/.41/.44; 112 .51/.46/.49/.535; 128 .35/.39/.37/.42. The 112 and 128 ranges do not overlap. Slot 3 and broad-low favour larger hatches where three could fit.
- Broad-low and stepped-high vary command-deck width, depth and height, service-store roof heights, associated vents and mast supports, and funnel height. At 128 broad-low replaces the two-level command structure with a single deck. All use the R118 wing ledge.
- Reefer cargo stations have 2.7–3.15 native-unit machinery houses (rather than low liner plinths), paired posts and crossheads. Role-local shaders paint side panels and grilles without depending on component IDs' names. Gear solids are shaded by role; hatch covers have additional native geometry seams. The staircase pass is conservative and only paints free side-face pixels; it may omit stairs where space is insufficient. Running lights, bridge glazing and shared rails retain their previous grammar.
- No hull asset changes. No changes to 44/64px. No crane operating-sweep or full test-suite validation. Static boom/box clearance is not a guarantee of dynamic equipment clearance. No browser test. New architecture profiles are A-derived, not B/C restoration.

## Reproduce

```
PYTHONPATH=. python tools/study_gen2_freight_r124.py /tmp/ahab-r124 SW E NW
python -m unittest tests.test_freight_layout tests.test_frozen_freight tests.test_raised_ends
```

The raster study samples four configurations per LOA/family (32 recipes, 96 native renders). The four retained SW/E sheets are 2x nearest-neighbour enlargements. Geometry tests cover all 192 combinations, including graph reconstruction, mesh compilation, hatch lengths and static boom clearance against house and hatch bounding boxes. Ten focused tests passed across separate batches. The remaining headings and unsampled combinations have not been raster-validated. Keep generated runs outside the repository.
