# 0.5.6 verification

- `python test_deck_cargo.py`: 1,536 deterministic recipe comparisons; 12 checksum-verified deck cargo anchors; Gen 4 deck cargo only. 36 assemblies, 288 native heading renders; mirrored vertex sets, indexed overlay reconstruction, and standard cell bounds verified. Both accommodation forms per anchor plus a changed gear/cargo/glazing combination. Not exhaustive across all combinations.
- Compared all 96 original-form loaded heading sprites to study v2: zero differing pixels.
- Compared all 127 prior hull catalogue entries and their checksummed files against release 0.5.5: unchanged.
- `node --check` on the UI script: pass.
- `python test_http_v056.py`: live API full-range Gen 3 and 4, eight-heading inspection, three overlay rerolls, hull lock, export, and fishing/GCV/hover freight smoke tests.
- Generated reviews: `review/v056/gen3-generated-1x.png`, `review/v056/gen4-generated-1x.png` (loaded, two house forms per anchor). Original study sheets are also included.

No browser automation, full collision audit or in-game validation. Gear and cargo placement are coupled to ensure the cargo sits beyond the boom footprint. Previous review sheets are historical.
