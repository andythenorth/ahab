# Ahab 0.4 verification

- 12 new horizontal-contour barge hulls, 96 native hull heading renders; old hull assets retained.
- 57 vessel candidates, 456 native heading renders, including 24 small ferry candidates.
- 88 independent equipment heading renders across 11 styles.
- All 456 vessel heading layers and all 57 composite rows checked for exact indexed recomposition, with no sprite-cell clipping.
- 1,248 deterministic composition recipes across all eligible family/generation/size combinations.
- 748 asset files belonging to the 68 pre-existing frozen hulls matched their original SHA-256 hashes.
- Live full-range API generation checked for Gen 2/3 barge, Gen 3 single-direction and bi-di ro-ro, and Gen 3 trawler. Independent hatch/gear/mast rerolls preserve base geometry, pixels and other equipment geometry. Eight-heading inspection and aligned ZIP export passed.
- Node JavaScript syntax check passed. Live interactive browser and in-game tests not performed.

Commands: `python build_barge_v2.py`, `python review_v04.py`, `python equipment_review.py`. For HTTP tests run `python -m ui --port 8774 --no-browser` and `python test_http_v04.py` in a second shell.

See `review/v04/verification.json` for counts and measurements. The test report does not establish aesthetic approval or naval accuracy. The full collision solver is still outstanding.
