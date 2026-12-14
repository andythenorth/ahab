# Visual regression comparator (integrated in 0.6.56)

Included in the development distribution. Existing exact tests remain separate.

```sh
python -m unittest tests.test_compare_visual
python -m tests.compare_visual baseline.zip candidate.zip --output runs/regression-smoke --case 2:gcv:44 --seeds 19 --all-sheets
python -m tests.compare_visual baseline.zip candidate.zip --output runs/regression-full
```

Default matrix: each baseline catalogue generation/family/length combination, seeds 19, 23 and 123, auto hull selection, warm deck, all eight headings, production sprites. This does not exhaust every explicit hull, material, or procedural variant. Use trusted local archives only; they are extracted and executed. Use a fresh output directory. Results: JSON report and integer-scaled PNG triptychs for non-exact cases (or all cases with `--all-sheets`). Yellow: changed opaque index; red: removed pixel; cyan: added pixel. No registration or resampling before measurement. Exit 0: exact; 1: minor, review or new combinations; 2: regression or removed combinations. A failed job is marked regression with error text. Exact release tests remain independent.

## Provisional policy per heading

Occupied denominator = union of baseline and candidate nonzero pixels. Exact means no changed indices. Minor: no silhouette changes, at most 0.5% (minimum one, maximum four pixels), largest 8-connected cluster <=2, every changed opaque pair in an explicitly approved ramp and CIE76 delta E <=5. Every non-identical output requires review, including minor classifications. `--ramps path.json` expects a JSON array of arrays of nonzero palette indices; groups must be reviewed, since palette alone does not identify semantic material. Regression if changed pixels > max(8,5% occupied), silhouette changes > max(2,1% occupied), largest cluster >8, or opaque changes with delta E >=15 exceed max(2,1% occupied). Other differences need review. Palette/transparency/canvas and selected frozen-hull checksum changes are hard failures. Worst heading wins. No visual score is sufficient to approve a semantic regression.

Thresholds are hypotheses, not calibrated acceptance criteria. Use reviewed known-bad and acceptable examples before enabling automatic acceptance. Use `--count 4` or `--count 8` for multiple ordinals, `--hull` for explicit hull selection (use with `--case`), `--strength`, and `--deck-colour`. Recipes matched by ordinal; top-level recipe key changes force review even if pixels match. Component masks, material roles and baseline caching remain future extensions. Keep existing exact and semantic contract tests. Current self-check: 0.6.55 against itself, Gen 2 GCV 44 seed 19, all eight headings exact; seven metric unit tests. Full sweep not run.

## First calibration exercise

`python -m tools.calibrate_visual runs/contact-calibration` renders actual GCV geometry with deep, dark and shadow contact profiles, same frozen hull, seed 19, all eight headings. 80px deep vs dark exact; the other three pairs are review, max six changed pixels per heading, no silhouette changes, clusters up to six. No aesthetic acceptance threshold is approved yet.

## 0.6.57 — Systematic-change review policy

Owner feedback on the controlled GCV experiment: consistent loss of funnel grounding is a quality regression even when only a handful of pixels change. Repeat directed opaque palette transitions in two or more headings trigger review, even when every individual heading is minor. Repeat transitions in two or more distinct cases within a generation/family (including lengths, seeds or ordinals) also promote minor cases to review. No automatic acceptance of any non-exact result. This is a conservative review trigger, not a claim that palette transitions identify the same component or imply deterioration. Other patterns of consistent change may not share an exact transition.

For changed headings, the comparator reads actual final `funnel-contact` overlay layers if exposed by both Studio results. It checks that their nonzero pixels equal the production pixels, then reports baseline contact pixel changes, perceptual lightening and disappearance from the candidate overlay. Missing evidence or zero baseline contact is unchecked. Lost overlay coverage alone is not proof of a lost shadow: another pass could produce equivalent pixels. The method does not assume that palette indices are ordered by lightness. This comparison is relative to baseline, not an absolute P007 compliance certificate.

Controlled shader experiments now label columns explicitly as reference vs experiment. The calibration script explicitly adds the deep option: it is not a comparison of an untouched Studio GCV recipe against a candidate. The reviewed collier recipes select deep; the sampled ordinary GCV, packet and reefer recipes do not carry that option. No production shader option is changed by this migration. Two headings/cases is a provisional conservative review threshold, not a calibrated aesthetic acceptance threshold.


## 0.6.67 — Exact whole-catalogue replay

`python -m tools.verify_funnel_livery runs/catalogue catalog` emits actual final native raster hashes, recipe records and ownership diagnostics for every supported generation/family/LOA, seed 19 ordinal 0, warm deck, all overlays. `python -m tools.compare_catalogue_audits OLD_DIR NEW_DIR runs/catalogue-comparison.json` compares these saved records, including all expected cases and headings. Missing/invalid/changed records fail the exact gate. Use the tolerance-aware visual comparator and genuine rasters to review any intentional or unexpected differences; hashes do not establish aesthetics. Keep full audit outputs outside source. The 0.6.67 replay matches the complete 0.6.66 catalogue audit (159 recipes, 1,272 final native hashes and ownership records). This is not a paired Studio API test, a base/layer hash comparison, or exhaustive procedural coverage.
