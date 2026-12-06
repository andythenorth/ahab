# Gen 2 freight — 0.6.33

This development release integrates the house proportion and collier bridge access studies into the normal Studio generation paths. The source of truth is `src/house_design/collier_g2.py`, `gcv_g2.py`, their decal modules, `foundation_join.py`, and the scoped hook in `src/render_variants.py`. No hull vocabulary changes.

## Production rules

- Size calibration: round 1 at 44–80, round 2 at 96–128. GCV's longitudinal house envelope remains governed by the existing constraints. Collier support may extend aft by up to 0.35/0.55/0.8/1/1/1 native units; preserve space for the allocated aft holds.
- At 80–128, seat the forward accommodation on a hull-following raised foundation. Native nominal foundation rises above the local deck are 1.0/2.35/3.15/2.55 units respectively; the white accommodation retains at least 2.4 units of wall height. The foundation belongs to the house mesh/layer, not the frozen hull. Reduce the extension or omit the raised foundation if the aft reservation cannot accommodate its shoulder.
- Collier wheelhouse gains up to 0.65 units of depth at 96–128, bounded by its support. Optional stairs use a dedicated seed stream; stair down aft / down forward / none. Draw only when there is a feasible face-local projected path and doorway arrangement. Exact 45-degree discrete steps in broadside, adapted projection elsewhere.
- Wheelhouse panes have a projected one-pixel cardinal wall surround and at least one column between panes; very small faces may have no panes. GCV and collier portholes that touch a face edge are suppressed. Doorways and open bays remain separate from glazing. Weather deck colours are inherited from 0.6.32.
- The contact shader uses the native semantic hull surface map to move nearby old bulwark lip pixels into the house layer and samples the nearest relevant hull-side palette index. Hinted and unhinted rendering use their respective hull shading source. This is a semantic renderer operation, not a modification of the source hull sprites.

## Evidence and checks

`validation/` includes integrated recipes, canonical house meshes, sprites, all compositor layers, and comparison sheets. Run `PYTHONPATH=. python tools/validate_g2_freight_0633.py` from the application root.

144 geometry cases (two families, six sizes, six seeds, two ordinals), zero fallback retries. Determinism, geometric fit and independent hatch/mast definition toggles checked. 96 native renders (seed 42, both families, six sizes, eight headings); exact composite and hint-overlay reconstruction and identical common hull layers checked. All-heading rendering was not repeated for every sampled seed. Loaded cargo states, full unrelated-family regression suite and exhaustive visual pane/rail/stair verification are outstanding. Minor oblique contact shade discontinuities can remain. The optional unhinted contact path has not been separately exercised by this release sweep.

`history/` retains the original studies, recipes, meshes, comparison PNGs and their scripts. Historical scripts refer to the original baseline and study paths; they are retained for provenance, not as the production entry point. Older collier and GCV validation directories are historical snapshots from their respective releases. The new integrated validation is here.
