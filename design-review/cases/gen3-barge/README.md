# Sam barge structures and native Ahab previews

The measurements use Sam's SW broadside, with the bow at column 0. Spans are half-open, so [10, 55) is 45 pixels wide. The 128 px entry is the approved Ahab control with the hold shifted one pixel into the fore house. Its divider columns follow the approved equal-bay fit.

| Size | Reference | Aft house | Wheelhouse roof | Hold | Divider columns | Bow house |
| --- | --- | --- | --- | --- | --- | --- |
| 44 | Sam Gen 3 barge hull, integrated hold | [31, 42) | [32, 39) | [6, 31) | None | No |
| 64 | Sam Gen 2 Pittman bulk-barge source | [44, 59) | [44, 52) | [12, 43) | [27, 28) | No |
| 80 | Sam Gen 3 Maryport | [56, 76) | [58, 65) | [10, 55) | None | No |
| 96 | Sam Gen 3 Lindau | [72, 92) | [74, 81) | [10, 71) | [40, 41) | No |
| 112 | Sam Gen 3 Detroit | [85, 108) | [87, 95) | [12, 84) | [47, 49) | No |
| 128 | Sam Gen 3 Roanoke and approved Ahab control | [101, 124) | [103, 111) | [12, 100) | [41, 42), [70, 71) in Ahab | Yes |

The 80/96 aft-house source crops are pixel-identical after a 16 px translation. The 112/128 aft-house crops are also pixel-identical after the same translation. This comparison covers the first 20 rows of the 27 px SW crop at source sheet coordinate (630, 31), within the aft-house columns above. Ahab uses shared longitudinal profiles for the two pairs. On 112 px the lower footprint follows the narrower frozen stern, with the same longitudinal arrangement as 128 px.

The 44 px sprite has a conspicuous bow cargo mast and short boom, a compact rear wheelhouse and a single hold. The 64 px Pittman sheet uses placeholder colours and is marked incomplete by Sam. It fixes the broadside stations and confirms two bays. Its transverse profile and finishes use the archived 64 px rear-house donor as a guide. The 80 and 96 px pair uses a compact bridge at the front of the aft house, a low exhaust and an aft staff. The 112 px barge has the large aft house and two cargo bays. The fore accommodation and the three equal bays belong to the approved 128 px Roanoke.

The exact checks cover the SW longitudinal extents of the house, wheelhouse roof, hold and individual dividers. Widths across the beam and the geometry seen in other headings are fitted to the frozen Ahab decks and available Sam artwork. The unfinished Sam source views do not establish exact transverse dimensions or an eight-heading pixel match. The study covers empty open holds.

## Sources

[Unsinkable Sam source at a37a999](https://github.com/andythenorth/unsinkable-sam/tree/a37a999). Measured hull sheets are in `src/graphics/hulls`. The cargo rows are in `src/graphics/ships/bulk_barge_gen_2B.png` and `freighter_barge_gen_3C_maryport.png`, `freighter_barge_gen_3D_lindau.png`, `freighter_barge_gen_3E_detroit.png`, and `freighter_barge_gen_3F_roanoke.png`. Vehicle definitions are in `src/vehicles`.

## Production implementation

Choose **Gen 3 → Inland motor barge → Automatic hull**, with a warm deck and semantic pixel hints. Enable holds, gear and masts to reproduce the six reviewed rows. The gear toggle controls the 44 px cargo boom. The hold and fitting placements are fixed for each size. Gen 2 and explicitly selected legacy Gen 3 hulls use their existing recipes.

The frozen specs, observed camera scales and mesh geometry are in `vocabulary/hulls/barge-reviewed-g3-*-v1/`. Each directory contains its canonical accommodation and hold dimensions in `accommodation.json`. The compositor depth-tests the hold, house and fittings. The fore house overlap on the 128 px hull is deliberate. Its SW hold retains a two-pixel outer wall, three 28-pixel floor spans and a one-pixel gap at the aft house. The 112 px hold has a nine-row SW extent, with its top one row closer to the roof than in the source.

Run `python -m unittest tests.test_0636_barge` from the Ahab root to compare all six native hinted sheets against the approved pixel hashes.
