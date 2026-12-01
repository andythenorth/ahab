# Ahab 0.4.2 verification

- 18 new barge assets: six reviewed anchors (exact source mesh/spec bytes), twelve frozen length derivatives.
- All 80 previous frozen hull assets preserved byte-for-byte (880 files checked against 0.4.1 ZIP). All 98 catalogue checksums verified.
- 384 deterministic automatic barge recipe checks across two generations, six lengths, four seeds and eight ordinals.
- 36 new vessel candidates, 288 heading renders; positive funnel visibility in every heading. All composite sheets fit the existing sprite cells and reconstruct exactly from indexed layers.
- Live HTTP tests passed: both barge generations, both ro-ro families and Gen 3 trawlers, independent hatch/gear/mast rerolls, eight-heading inspection and aligned ZIP export. Full-range archetype selection, fixed-hull reroll and independent barge hatch reroll also passed.
- JavaScript syntax checked with Node. No interactive browser or in-game testing performed.

Reproduce: `python review_v042.py`; run `python -m ui --port 8742 --no-browser` and `python test_http_v042.py` in separate shells. Full review details in `review/v042/verification.json`.
