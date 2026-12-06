# Gen 2 GCV massing and decals — Ahab 0.6.29

Disposable study. Same exact common hull specifications and heading calibrations as the preceding shared-hull study. Uses Ahab's native hull geometry, polygon extrusion, ray tracing, indexed palette, face paint, compositor and semantic pixel hints. No image generation, independent renderer or production source changes. The custom study code supplies geometry, equipment definitions and a face-paint wrapper only.

## Reproduce
Extract this archive. From the original Ahab 0.6.29 checkout, with its dependencies installed:

```
PYTHONPATH=. python /path/to/gcv_study.py /path/to/study /path/to/study
PYTHONPATH=. python /path/to/round2.py /path/to/study
```

The first argument to gcv_study is the directory containing each size's spec.json and headings.json. These are included here. shared_study.py supplies the previously used hatch and derrick geometry. Round 1 renders A/B/C at all six lengths, with two decal styles at 64/96/128. Round 2 renders B0/D/E at 64/96/128. All decks are actual supported mesh masses, not post-render pixel translations.

## Options
- A: long single inset house on moderate poop, open aft terrace.
- B: taller compact foundation and low aft casing.
- C: high hull-sided quarterdeck, broader lower house and inset wheelhouse.
- M: actual mail C1 wheelhouse decal dispatch (grey walls, dark panes); warm weather deck, sparse lower lights.
- W: native standard wheelhouse face decals (white walls, lights); neutral grey weather deck and slightly closer accommodation lights. Both use face-local inset paint adapted from mail weather deck treatment.
- B0: B/W control with neutral hatch cover ramp (mail hatch palette).
- D: lower continuous casing, compact raised foundation and enclosed bridge; funnel seated on lower casing.
- E: additional supported bridge deck stage, broad lower foundation, tall funnel on lower machinery deck.

Round 1: 27 recipes x four headings = 108 hinted sprites. Round 2: nine recipes x two headings = 18 hinted sprites. Round 1 massing sheets 1x/2x, decals 1x/2x; bare-masses shows native unhinted base layer before cargo equipment; round2 sheets 1x/2x. Geometry/support containment assertions run for new massing. Validation checks same previous common hull spec across all lengths and matching unoccluded hull pixels across same-style A/B/C recipes. Different deck finishes intentionally change hull deck paint but not geometry.

## Limitations
- Bridge heights are in native longitudinal mesh coordinate units (not real-world metres or projected screen heights). The large silhouettes still converge; the second round separates the stack and bridge but needs further geometry variation by size.
- Full eight-heading tests not performed on these variants. Round 1 uses N/NE/S/SW; round 2 S/SW only.
- No production graph or Studio integration. Upper hull caps remain within native house layers; actual reusable compositor overlay separation has not been implemented. The common shell geometry is unchanged.
- M/W compare coupled finish choices rather than isolated factorial variables. No bespoke door/vent, lifeboat or cargo-state study.
- The SmugMug parent page was reachable but did not expose gallery photos to retrieval, so supplied coaster references and actual mail grammar informed this study instead.
