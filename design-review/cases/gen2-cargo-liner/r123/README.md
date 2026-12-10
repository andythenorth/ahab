# R123 — procedural freight layout

The approved R107 finish, R114 shared roof rail ownership and R118 bridge ledge were integrated after the R119–R122 stern probes. Normal generation uses four command-deck stations and flat/enclosed stern choices at each LOA. A-derived superstructures remain paired across liner and reefer. R99 mesh checksums and archived B/C variants are retained; normal R123 selection does not use B/C. The primary station gives 112px an aft bridge and 128px a forward bridge. Mixed mode cycles all eight choices; first candidate is biased towards the primary and flat stern. One-arrangement mode selects the primary flat-deck recipe.

| LOA | Command deck stations from bow | Minimum cover length |
|---|---|---|
| 80 | .46, .40, .505, .49 | 6 |
| 96 | .38, .36, .50, .44 | 7 |
| 112 | .51, .46, .37, .535 | 7 |
| 128 | .35, .39, .49, .42 | 8 |

The 80 .53 and 112 .54 probes failed cargo length constraints and were moved forward. Hatches and handling gear are newly allocated in each free bank. Fixed 3–3.5px gear pads, 0.45px adjacent clearance, 0.65px coamings, up to three holds per bank. Gear serves adjacent holds; liner central mast and derrick, reefer paired posts and booms. Flat steering house is inset; enclosed poop follows the hull outline with white sides, portholes, deck roof and ventilation meshes. New plinth heights vary by layout. Full 3D crane operating sweep is not validated; static poses and deck occupancy are the present scope. 44/64px remain unchanged. All 64 recipes rendered in eight headings; SW/E retained for visual review. Six focused regression tests passed. No general full-suite or browser test was run.

## Reproduce

From the **0.6.40-development** repository root (R123 is historical; the current grammar is R124):

```
PYTHONPATH=. python tools/study_gen2_freight.py /tmp/ahab-r123 SW E
PYTHONPATH=. python tools/study_gen2_freight.py /tmp/ahab-r123 NE N SE S NW W
python -m unittest tests.test_freight_layout tests.test_frozen_freight tests.test_raised_ends
```

Study output stays outside the repository. The four retained sheets use native rasteriser output enlarged by nearest neighbour. In each cell the flat deck is above the enclosed variant. Production code is in `src/freight_layout/`; normal routing in `src/composer.py` and `src/render_variants.py`.
