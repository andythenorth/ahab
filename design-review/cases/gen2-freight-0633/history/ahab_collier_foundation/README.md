# Gen 2 collier bridge foundation — native Ahab study

Input: previously revised collier recipes (round 1 for 44–80, round 2 for 96–128), on the unmodified 0.6.32 shared coastal Gen 2 hulls. GCVs untouched. Ahab native mesh, trace, palette, decals and hint pipeline, no screen-space sprite painting. Study wrappers inject only the extra face-local foundation paint and, in the final variant, inset wheelhouse glazing. No production files edited.

Round 1: control, extended lower island (+0.35/0.55/0.8/1/1/1 longitudinal mesh units growing aft), shallow hull-following full-breadth foundation (0.55/0.75/1/1.2/1.3/1.4 above local deck, plus .35 after shoulder), taller foundation (1.5x; 80–128 only). Foundation replaces part of lower white island, with wheelhouse unchanged. Reserve space in aft hold zone, preserving forward hold and hold count. 34 recipes in SW and S, 68 renders.

Round 2: shallow foundation vs shallow foundation with whole upper island and wheelhouse lifted by 65% of foundation height, and native face-mask inset glazing (one cardinal pixel wall margin, grey-blue palette indices 16/17). 14 recipes, 28 renders. 80–128 only. Previous comparison column from round 1. Glazing can disappear on a very narrow projected face; needs eight-heading coverage test. No adjustment to existing aft house or hull geometry. All 96 unhinted compositor reconstructions and hull-layer identity checks passed, and hold counts retained. Only 1–2 seeds per size; no production integration or full seed sweep.

Reproduce from the 0.6.32 repository: `PYTHONPATH=. python /path/to/ahab_collier_foundation/study.py`; `PYTHONPATH=. python /path/to/ahab_collier_foundation/refinement/study.py`; `python /path/to/ahab_collier_foundation/sheets.py`.
