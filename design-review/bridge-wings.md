# Merchant bridge wings — historical 0.8.08 experimental integration

**Superseded:** 0.8.09 uses a boolean wing option on an unchanged support deck. The old narrow configuration and three-state API below are historical evidence, not current instructions. See [terminology and API](../composition.md#merchant-wheelhouse-terminology-and-agent-api-0809).

Base: 0.8.07 wheelhouse-first experiment. Scope: reviewed Gen 2 colliers, 80–128px. No other family or intrinsic wheelhouse geometry is changed. Companionway longitudinal relocation is explicitly deferred.

## Composition contract

- `wing.merchant-panelled` is an independent mesh definition with discrete broad, narrow and none configurations. Broad preserves the existing R26 construction. Narrow insets the supporting storey 1.25 native units per side, requiring at least 0.80 clear side passage after the rail/edge allowance. None retains the full deck and low perimeter safety rails. The approved historical geometry is not arbitrarily scaled.
- The wheelhouse-first adapter selects and locates the cab, resolves compatible wing geometry and lower-storey deck/rail interfaces, then delegates to the existing linked cargo allocator. The supporting storey owns the deck and its finishing; neither deck nor lights are intrinsic to the wheelhouse. Stair lateral metadata follows the changed support; longitudinal placement is unchanged.
- Studio generation/rerolls sample a deterministic shuffled cycle independently of the other choices. Narrow is withheld where it cannot fit. Strength zero retains broad. The programmatic `generate` default is `reviewed` for exact legacy replay; `wing_policy='mixed'` requests Studio behaviour and explicit `broad`, `narrow`, `none` are available for controlled studies. Explicit incompatible choices reject rather than rescale. Saved graph replay remains authoritative.
- Lights on wings retain the legacy operation. Without wings, the existing running-light decal uses a new upper-storey placement profile, fitting available lateral pixels near the upper forward wall without overwriting windows, doors or stairs. It may abut a stair in a constrained oblique view. This is a per-heading local fit rather than a fixed 3D fixture anchor.

## Reproduction and evidence

Run `python -m tools.study_bridge_wings --help` for the native raster study options. The retained study JSON records the ten cases, resolved recipes, file hashes and independent evidence. Atlas images are nearest-neighbour compositions of the genuine native rasters. The retained reviewed comparison records stock/candidate native pixel/palette hashes across 13 recipes and eight headings; recipe comparison records 120 unchanged reviewed-mode cases. Full native intermediate outputs belong under `runs/` and are excluded from the delivery archive.

## Verification

- Routine: 196 passed, 121 deselected (197.62s, serial `JOBS=0` in this environment). The routine run started before the last metadata/support and light fallback refinements; affected tests were repeated on final source.
- Final focused: 20 tests and 4 subtests passed. Earlier affected regression: 14 tests and 127 subtests passed. Real Studio mixed-profile generation/export: 1 passed.
- Reviewed-mode complete recipe comparison: 120/120 identical. Native raster/palette comparison: 104/104 identical to pristine 0.8.07.
- New experimental output: 80 native rasters, ten compatible configurations. Independent quality evidence: 190 pass, 40 unchecked, no failures. All four no-wing samples have the intended light in all six lateral headings; the reviewed 80px broad sample retains its historical four-of-six visibility. Remaining tested modes show six-of-six.
- `make check-libraries` succeeds with advisory warnings; new mesh and changed light definition remain unapproved in the baseline. No historical fixture changes.

Not verified: complete machinery suite, parallel performance (pytest-xdist unavailable), interactive browser rendering. This is a candidate for review, not blanket approval of new mesh presets or light placement. Reserved red roof palette change remains separate and outstanding.
