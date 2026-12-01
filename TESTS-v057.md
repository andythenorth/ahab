# 0.5.7 verification

- Full 44, 64, 80, 96, 112, 128 px compatibility in Gen 3 and 4 deck cargo.
- Fourteen deck cargo hulls. All 141 frozen hull entries pass file checksum verification; all 139 prior catalogue entries match the original 0.5.6 catalogue, including hashes.
- 1,792 deterministic recipes across fourteen deck cargo anchors (16 seeds × 8 ordinals per anchor).
- 14 new assemblies, covering both accommodation alternatives and every allowed gear choice for each new size. 112 headings; bilateral vertex symmetry, bounds, indexed-layer reconstruction passed.
- Review: `review/v057/new-sizes-1x.png` and complete generation sheets. New size review rows are generated examples, not pixel-identical study anchors.
- No exhaustive geometry collision audit, no in-game testing.
- Live HTTP smoke test: full range for each generation, inspection, three overlay rerolls, fixed hull reroll, export and representative fishing, GCV and freight hovercraft regressions all passed.
