# Gen 2 GCV — rearward house study

Disposable study on the frozen `coastal-g2-{96,112,128}-v1` hulls from Ahab 0.6.29 development (3). Hull file SHA-256 manifests match the prior frozen-hull study. No hull or production source changes.

Three branches: `shift` translates the existing house; `truncate` moves its leading edge further aft while reducing the trailing accommodation/casing; `short-terrace` translates the full house leaving about 2.4–3.0 longitudinal mesh units to the stern. All preserve bridge/funnel/service-room relative positions, refit lower shell width to hull station breadth and reseat the house against the local deck. The seed controls minor longitudinal jitter; prior seeded house/hold/mast variation remains. Branch is explicitly selectable in this study; no production branch-selection policy is committed. The earlier house roof height is retained unless minimum deck clearance requires raising it. The expanded cargo well ends before the existing quarterdeck rise; hold count, longitudinal division, mast gaps and hatch/gear separation are retained.

36 geometrically checked recipes (four seeds x three branches x three sizes). 18 regular candidates and three hatch-disabled candidates rendered in SW, S, NE; 63 exact compositor checks. Six extra NE baseline controls. 44–80px are unchanged and not included. Full eight-heading testing and loaded cargo states remain outstanding. Native Ahab rendering, no independent rasteriser.

Reproduce from the original Ahab checkout: `PYTHONPATH=. python /path/to/ahab_gcv_aft/aft.py` (bundled source recipes and control sprites); `python /path/to/ahab_gcv_aft/validate.py`.
