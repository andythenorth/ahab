# Ahab 0.4.1 verification

- 34 completed vessel candidates (24 inland barges, 10 coastal/ferry examples), 272 native heading renders. All 34 registered composite rows fit their cells. Pixel-exact reconstruction from both the compatibility base and the funnel-free base with its separate funnel layer.
- 1,248 deterministic recipe/design checks across all eligible family/generation/size combinations. Every navigation mast member is axis-aligned, even with a legacy rigging request. No bridge wing or upper saloon in the revised inland assemblies; nominal cabin height <= 2.7, helm height <= 3.1, exhaust height <= 3.5.
- All 880 file checksums across 80 frozen hull assets matched the catalogue. 184 non-barge recipe pairs matched the previous composer for the checked seed and ordinals (using the updated catalogue).
- 132 current independent primitive sheets regenerated (1,056 heading renders); 10 current equipment sheets regenerated (80 heading renders). Stay omitted from the equipment catalogue.
- Live HTTP tests passed for full-range Gen 2 and Gen 3 barges, single-direction and bi-di ferries, and trawlers; independent hatch, gear and mast rerolls, eight-heading inspection, and aligned ZIP export (120 files in test export). Legacy rigging flag ignored in API. JavaScript syntax checked with Node.
- No live interactive browser or in-game validation. New houses and funnel ramp are aesthetic candidates for human review. Hull geometry was not revised in this patch. No general collision solver.

Reproduce: `python review_v041.py`, `python primitive_review.py`, `python equipment_review.py`; run `python -m ui --port 8741 --no-browser` and then `python test_http_v041.py` separately. See `review/v041/verification.json`.
