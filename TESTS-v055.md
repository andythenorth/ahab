# 0.5.5 — revised freight hoverzellepins

- `python test_freight_055.py`: 9,216 deterministic hovercraft recipes (all 18 hover hulls, compatible families, 32 seeds, six ordinals); 546 twin elevated aft bridge recipes and 259 forward paired wheelhouse quad recipes. The latter include optional mirrored inter-fan machine rooms. All passed recipe validation.
- Three negative tests rejected: paired houses behind the forward fan pair, quad propulsion on the elevated aft bridge, and an unsupported elevated wheelhouse.
- Ten compiled example assemblies passed bilateral vertex symmetry and conservative component/fan plan-envelope separation. 80 heading renders passed native cell bounds, DOS indexed palette and exact layer reconstruction. Review sheets and recipe/mesh/overlay examples in `review/v055/`.
- 1,920 passenger and utility recipes (16 seeds, four ordinals, all compatible hulls) match 0.5.4 exactly by canonical JSON SHA-256.
- `python test_http_v05.py`: passed full-range generation for passenger, utility and freight hovercraft; inspection, window reroll, fixed-hull reroll, wide export, conventional freight regression.
- Recursive diff of the entire frozen hull vocabulary against 0.5.4: no differences. No fishing geometry or grammar changes.
- Limitations: conservative envelope checks, not exhaustive engineering collision validation. Wide hulls still require nonstandard Sam cells; no interactive browser or in-game test. The elevated bridge is restricted to eligible 80–128 px bases. Earlier saved recipes are not automatically migrated; reroll them for the corrected layouts. Historical review sheets may show superseded arrangements. The broader `test_quad_working.py` render sweep was not rerun; its expected layout count was updated for the new twin-only restriction.
