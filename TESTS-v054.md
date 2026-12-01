# 0.5.4 — fishing vessels

- Eleven refined frozen hulls, 22 authored accommodation/deck arrangements. Freeboard reduced by 0.9 px at 44–64 and 0.7 px at 80–96; straightened upper sides. These are provisional derivatives, not pixel-identical to the study anchors.
- `python test_fishing.py`: 704 deterministic recipes; eleven hull meshes and 22 assembled variants checked for bilateral vertex symmetry. 176 heading renders, all with hatches, gear and optional masts enabled. Every heading and row passed exact indexed overlay reconstruction and standard cell bounds. All review rows have the DOS palette.
- `python test_http_v054.py`: live full-range generation in Gen 2 and 3; inspection, window and gear reroll, fixed-hull reroll, export and legacy trawler / conventional freight / hover-freight regression passed. Additional two-heading grey deck render passed.
- All 1,294 files inside the 116 pre-existing frozen hull asset directories verified byte-identical. Eight old trawler catalogue entries set explicit-only; new default family label is Fishing vessel, internal key remains trawler.
- No full structural collision audit, exhaustive rendered seed sweep, browser interaction or in-game test. Some side profiles still read as blocky cargo vessels; gear and accommodation variation is discrete and relatively limited. No factory vessels or rigging.
