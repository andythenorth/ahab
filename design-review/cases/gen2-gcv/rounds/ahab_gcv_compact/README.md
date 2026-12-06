# Compact Gen 2 GCV studies — Ahab 0.6.29

No production changes. Native Ahab geometry, indexed rendering and semantic pixel hints. The supplied common Gen 2 hull specs are unchanged, byte-for-byte. Gen 3 controls use `coastal-g3-{n}-v1` and the baseline motor freighter grammar (seed 42, strength 0); not a reconstruction of the user's screenshot.

F = compact single lower accommodation plus small enclosed bridge. G = higher hull-coloured poop, broad low accommodation plus inset enclosed bridge. H = dark stepped casing, compact bridge on the taller forward portion. Target enclosed longitudinal envelope is Gen 3 house length plus 1, 3, or 2 native mesh units respectively. The lower casing of H ends slightly short of the target; poop is excluded from the enclosed house dimension. All upper parts use the existing hull's local plan. G2/H2 raise the bridge foundation by 0.45 units at 64px or 1.15 at 96/128px; they increase the steam funnel height by 2.1 or 3.2 units, brighten wheelhouse faces and use neutral machinery roofs, retaining warm exposed forecastle and poop decking. The refined bridge remains physically supported; H2 has a low aft casing and the stack is on the main accommodation block.

Reproduce from baseline checkout with installed requirements, where STUDY is this extracted directory:

```
PYTHONPATH=. python "$STUDY/compact.py" "$STUDY" "$STUDY"
PYTHONPATH=. python "$STUDY/refine.py" "$STUDY"
```

72 primary hinted renders, 24 baseline control renders, 12 refinement renders. 1x sheets and nearest-neighbour 2x comparison sheets. All original hull and house render algorithms retained; study-only equipment and face-paint wrappers are included. No independent rasteriser or generated imagery.

Limitations: refinement at 64/96/128 only; not all eight headings rendered. The extended poop/forecastle are still house-layer geometry. No new hull profile or cargo-state validation. G2/H2 jointly vary geometry and decals, not a controlled factorial test. The lower house lights remain regular and need stronger doors/vents and period detail in a later decal study. Neutral Gen 2 hatch covers versus native Gen 3 cargo covers are deliberately not a like-for-like cargo-gear comparison.
