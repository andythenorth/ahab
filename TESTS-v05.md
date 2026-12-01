# Ahab 0.5 verification

- 1,536 deterministic recipe checks across all eligible hull/family combinations, four seeds, eight ordinals. These checks verify reproducibility, not full collision testing.
- 18 new frozen hovercraft bases × 8 headings = 144 base renders; the eight v3 anchors were compared pixel-for-pixel with the prior study (64 base sprites).
- 54 final review candidates × 8 headings = 432 renders; two additional quad-fan candidates × 8 = 16, total 448 final vessel heading renders. All indexed, layer recomposition verified at sprite and row level, no cell overflow. Wide cells expanded to accommodate 128 px freight height. 128 px broadsides may occupy full canvas width.
- 98 prior hulls preserved, 1,096 prior asset hashes verified; 116 total hulls and 1,294 catalogue asset checks passed.
- Live server: full-range generation all three hovercraft families; preview and layer reconstruction; eight-heading inspect; window-only reroll with unchanged other layers; fixed-hull reroll; wide-sheet ZIP export; conventional Gen 2 freight generation regression. All passed.
- `node --check` frontend JS, `py_compile` Python modules passed. Interactive browser and in-game validation not performed.
- Earlier wider primitive-geometry sweep timed out; final deterministic-only checks and reviewed render samples passed. No comprehensive collision solver.
