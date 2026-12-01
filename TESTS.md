# Ahab 0.4.3 verification

- 600 heading renders covering 18 revised inland hulls, all eligible decal styles and the legacy control; 75 vessel configurations.
- 1,296 deterministic generation checks across 12 seeds, 18 hulls and six ordinals; independent reroll always chooses a different eligible style.
- All 98 frozen hull catalogue checksums verified; vocabulary files unchanged from 0.4.2.
- For every render, silhouette, component IDs, hull, funnel, hatch, gear, mast and structure-mask layers are unchanged. Pixel differences relative to control confined to the wheelhouse component. Each style is distinct across the set of eight headings for each tested hull.
- All composite sprites reconstruct pixel-exactly from the indexed layers; sheets fit existing sprite cells.
- Live HTTP generation, independent window reroll and eight-heading ZIP export passed. Frontend JavaScript syntax checked with Node.
- No interactive browser or in-game testing. Only one house assembly per hull rendered in the controlled decal comparison; both assemblies use the same wheelhouse geometry.

Reproduce: `python review_v043.py`; `python test_http_v043.py`.
