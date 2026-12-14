# Regression maintenance — step 1 (0.7.11)

Scope: test-only repair of exported working-craft mesh comparisons. The owner spot-checked 0.7.10 native sprites and found them satisfactory; this is not exhaustive visual approval. No production geometry, rasteriser, vocabulary, or historical expected hash is changed.

## Historical reference provenance

`tests/fixtures/working-mesh-0695-reference.zip` contains 37 NPZ files from the independent 0.6.94 development archive, not regenerated expectations from 0.7.10. Entries are `<zero-based row index>/<original mesh filename>` for all 25 cases in `working-layers-0695.json`. Every buffer in every exported file was verified against the retained SHA256 for that row and filename before inclusion. The test repeats that authentication before any numerical comparison. The retained reference archive is needed for continuous-value comparisons; hashes alone cannot measure numerical differences.

Source archive SHA256: `15a3c2d0a54fda9bfaa0f96c2cb40e6dc9cfedc661d14047be68aa1eb4a65f8d`. Reference ZIP SHA256: `4b7e2af3a24cf5b5c899944260eb70fd654025844a1ed221feb8c58a97b3d6b5`.

Reproduction: extract 0.6.94, use the original `working-layers-0695.json` case parameters, call `generate(g,f,n,choice,seed,i,1)` and `overlay_options` with all three overlays set to `on` and deck colour warm if on, grey otherwise. Set `_audit_design=True`, call the appropriate native deck-cargo or fishing renderer for `DIRS`, export the named NPZ files and validate their buffer hashes before archiving. Use the original fixture, not hashes computed from the current candidate.

## Test contract

- Exact buffer inventory, shape, dtype, ordering, materials, component IDs and names.
- Finite vertex/normal arrays: absolute tolerance 1e-12, relative tolerance zero, no NaN equivalence. Same tolerance as the previously reviewed frozen freight and R124 comparisons.
- Negative controls for geometry, normals, nonfinite values, dtype, shape, discrete arrays and reference authenticity.
- Native raster assertions remain exact and unchanged, now in a separate method so a raster failure cannot mask a mesh failure. Mesh-only tests export SW and S; exports are independent of heading selection.
- Incorporate the owner-verified frozen freight vertex test patch.

## Local verification

```sh
.venv/bin/python -m pytest tests/test_0695_working_layers.py -k 'exported_meshes or mesh_comparison_contract or indexed_composite' -v --tb=short
```

The targeted command intentionally omits native raster assertions, which remain in the full suite. Do not interpret a passing targeted mesh run as resolution of all raster failures. The 15 previously reported mesh-buffer subtest failures were exposed only after raster assertions passed; splitting the tests additionally checks the previously masked cases.

Next independent class: historical ferry graph discrepancies. Raster expectation review follows separately. No changes to those classes in this increment.

# Step 2 (0.7.12) — historical ferry graph expectations

The owner reported the 0.7.11 targeted mesh checks passing on macOS. This step changes only the historical ferry graph test, not native raster assertions or production code.

The original rounds 4–5 fixture contains 36 cases (12 passenger, 12 RoRo, 12 double-ended). In the original 0.6.86 pre-consolidation handover, and again in 0.6.87 and 0.7.11, all 24 RoRo/double-ended graph hashes match the historical fixture after the existing candidate/metadata projection. The 12 passenger hashes differ. The 0.6.87 and 0.7.11 projected payloads agree for all 36 cases, and the full 0.6.86 and 0.7.11 graphs agree for all 36 cases excluding only candidate IDs. The three currently available explicit passenger hulls at each size do not reproduce the older passenger hashes. The original payloads behind the older passenger hashes are not available in the supplied archives; the exact original cause remains unresolved. This is a documented replacement of an active expectation with independent pre-consolidation evidence, not proof of equality to the original round 4–5 passenger design.

Reference: `tests/fixtures/gen3-ferry-0686-graphs.json`, captured directly from `ahab-ui-0.6.86-development.zip` nested in the original `context.zip`. Source archive SHA256: `671e963fd43830a5ae2655575fd8a212053a18d88f4f0fcc7945d6b0d2dd8840`. Reference file SHA256: `c5a708212313b865dfdce186dddc814500fa855c5e807de6b8a192460872761a`.

Reproduction from extracted 0.6.86 repository root:

```python
import json
from src.composer import generate
rows = json.load(open('tests/fixtures/gen3-ferry-rounds-4-5.json'))
refs = []
for row in rows:
    f, n, s = row['family'], row['size'], row['seed']
    graph = generate(3, f, n, 'auto', s, 0)['house_graph']
    graph.pop('candidate')
    refs.append(dict(family=f, size=n, seed=s, graph=graph))
with open('gen3-ferry-0686-graphs.json', 'w') as out:
    json.dump(refs, out, indent=2, allow_nan=False)
```

The new test compares all 36 full graph payloads exactly, including authored semantic roles, occupied storeys, attachment relationships, geometry and component order. No new numerical tolerance. The 24 reproducible historical hashes remain active; all 36 original hash entries and all historical native pixel assertions remain unchanged. The 12 earlier passenger graph hashes are provenance only, superseded in the active test by the pre-consolidation payloads.

Linux verification: 2 methods and 120 subtests pass (36 graph rows and 84 route/replay rows); the pixel test was deliberately deselected. Mac verification outstanding:

```sh
.venv/bin/python -m pytest tests/test_house_integration.py -k 'reviewed_ferry_graphs or routes_and_seed_reproduction' -v --tb=short
```

Next independent class: native raster expectations. Do not consider the full suite passing based on this targeted result.

# Step 3 (0.7.13 capture candidate) — native rasters

The owner verified step 2 on macOS: two methods, 120 subtests passed. The remaining reported 255 raster assertion failures are not a count of individual differing images: earlier assertions often stopped a subtest after its first failing heading/layer. The 0.7.11 mesh split also exposes previously masked raster comparisons.

Capture command from repository root (fresh output directory):

```sh
.venv/bin/python -m tools.capture_raster_references runs/raster-reference-mac --jobs 8
```

Upload `runs/raster-reference-mac/evidence.zip`, even if the command reports a non-raster assertion failure. Every captured record contains a test/case/heading/layer identifier, original expected digest, actual digest, native PNG, and environment signature. The archive also contains per-method logs, source fingerprint, and method exit statuses. The 28 selected methods include the related navigation partial preview. No test outcome in capture mode constitutes a passing regression suite: only explicitly designated historical raster assertions are recorded instead of enforced; all remaining checks still run. Ordinary unittest/pytest without capture mode still uses the original exact historical hashes. No approved alternative baseline is included.

Next, compare actual Mac and Linux evidence against the retained historical hashes and native images; review changes in mask, palette and pixels. A replacement expectation must be exact, case-specific and linked to the environment; preserve the original reference. A Linux mismatch is not automatically a cross-platform difference. The initial complete Linux ferry capture found 4 mismatches among 12 images, while the broader Linux capture trials were stopped at the execution limit. This is not exhaustive Linux verification.


## Step 3 continuation — first Mac baseline and historical ferry correction

The submitted Mac archive has the same source fingerprint as the capture candidate. All 5,876 native PNGs, record IDs, original/actual digest associations, mode and dimensions have been checked; 5,020 exact historical matches and 856 differences. 27 of 28 selected methods exited zero in capture mode. This is not a normal regression pass. The last method, funnel livery, stopped at `4-deck-cargo-128-19-0-grey`, SE: actual red/owned counts 36/36 versus historical 39/39. Six headings remain unrecorded (SE, E, SW, S, NW, W). No replacement counts or hashes for those headings have been inferred.

The four passenger ferry images are independently reproduced from the original 0.6.86 archive, including complete indexed palette/transparency digests, and equal the submitted Mac images. These replace their earlier historical expectations on all environments; the older fixture hashes are retained. The exact Linux passenger/RoRo/double-ended raster test passes after this change. The precise reason why the earlier passenger hashes differ is not known.

The remaining 852 mismatching recorded images are pinned to the exact submitted Mac profile (Darwin/arm64, Python 3.12.6, NumPy 2.5.5, Pillow 13.0.0). They are test-maintenance references for the owner spot-checked 0.7.10 production baseline, not a claim that each historical image has been independently reconstructed or compared visually. Each replacement is keyed by method, case, digest mode and retained historical digest. It also verifies the shape, mode and full indexed palette/transparency digest. The selected profile requires the new exact value, not either value; other profiles continue to use original references except for the independently recovered passenger ferry cases. This is deliberately strict; changing dependency versions can require new evidence. No global tolerance, xfail or arbitrary hash acceptance. The source and evidence SHA256s are recorded in `tests/fixtures/raster-baselines-0713.json`. Keep the original user evidence archive with review material; it is not duplicated into the development ZIP.

Negative controls verify strict default behaviour, capture opt-in, wrong case, wrong environment, wrong historical hash, wrong pixel/palette, and wrong livery measurement. All 5,876 submitted images pass a reference-only replay with the new comparator; this does not substitute for running Ahab again. Full Linux capture was not completed, and a supplemental Linux livery capture hit the execution limit.

Supplemental capture (new output directory):

```sh
.venv/bin/python -m tools.capture_raster_references runs/raster-livery-mac --match test_funnel_livery --jobs 1
```

Upload `runs/raster-livery-mac/evidence.zip`. This capture still enforces reserved colour ownership, no out-of-funnel changes, no silhouette changes between livery variants and unchanged ownership. It records the historical and actual red/owned counts along with the exact images. Normal tests continue to enforce exact counts until a specific replacement is recorded. Do not consider step 3 finished until these six headings have been captured, semantic invariants pass, and the normal suite runs without unexpected failures. Production rendering and all earlier frozen fixtures remain unchanged.


## Step 3 completion — supplemental funnel evidence

The supplemental Mac archive matches the baseline candidate source fingerprint and the previously recorded environment. It contains 40 native rasters (five cases, eight headings); the capture method exited zero with five subtests passing. Every record ID, native PNG digest, dimensions and indexed mode were verified. The 34 overlapping records match the first capture exactly, including their full indexed digests. Six missing headings are recovered. Three new mismatches occur for `4-deck-cargo-128-19-0-grey` (SE, SW, NW). SE red/owned counts are 36/36 against the earlier 39/39. All ownership, out-of-funnel colour, chromatic and livery silhouette invariants passed. Accept the exact recorded image and counts for the named case and environment, not a count tolerance. Other platforms retain their historical expectations. All original expected values remain in the original fixtures.

The combined evidence has 5,882 unique raster records, of which 5,023 match the original hashes and 859 differ. The active baseline comprises 855 exact Mac-specific replacements and four independently recovered pre-consolidation ferry replacements. Every unique submitted image passes the normal comparator under its recorded profile; this is evidence replay, not a fresh production test run. Four Linux comparator and livery invariant methods pass. No claim is made of complete Linux verification or exhaustive visual equivalence to every older raster. The baseline is based on the owner's spot-checked 0.7.10 appearance; the original fixtures are retained as provenance. No production code changes.

Next: run the full ordinary suite (not capture) on the owner's Mac with the pinned environment. For a complete record:

```sh
make test-parallel JOBS=8
```

Or:

```sh
.venv/bin/python -m pytest -n 8 tests --durations=20 --tb=short --junitxml=regression-0713.xml 2>&1 | tee regression-0713.log
```

Full Linux verification is still outstanding; unsupported environments fall back to the original expectations. Do not designate 0.8.00 as a fully verified release until remaining unexpected failures are accounted for.
