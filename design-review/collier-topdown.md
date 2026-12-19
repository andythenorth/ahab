# Wheelhouse-first collier composition — 0.8.07 candidate

## Architectural direction

The selected hull is the spatial environment of the house graph. It is not a wheelhouse component and does not have to be selected by the graph. Resolve the wheelhouse within the hull's available envelope, then resolve the supporting storeys below it. This is the owner's stated direction, not a claim that every family must immediately adopt the same traversal.

A storey owns its upper deck. That deck must accommodate the footprints of structures on it, including perimeter/rail ownership and contact shading. Bridge wings are composition-level attachments and not part of the intrinsic wheelhouse. Navigation lights belong to composition: use wings if present, otherwise the storey below. The present R26 proof does not change the existing wing/light rules or introduce wingless arrangements.

Planning order is independent of physical support edges and rasterisation order. Keep the existing `wheelhouse -> bridge-island -> hull` support relationships, native part order, established rail/occlusion/finishing machinery, and hull asset checks.

## Bounded implementation

Base: `ahab-0.8.06-wheelhouse-experiment.zip`, not an earlier branch.

`src/house_design/collier_topdown.py` resolves the reviewed R26 bridge island before the linked cargo allocator runs:

1. Select the existing arrangement slot and its allowed R26 wheelhouse definition. Read the checksum-verified hull `spec.json` and `profile.json` as environmental data.
2. Instantiate the library wheelhouse from the selected enclosure dimensions, hull beam, initial notch station and reviewed deck height.
3. Derive the lower island box: its longitudinal span follows the wheelhouse; its outer beam and lower datum follow the hull, and its deck elevation follows the wheelhouse seating interface.
4. Derive the six existing wing-wall and rail boxes. The outer rails follow the storey perimeter; forward rail termination follows the actual enclosure side. The two existing 112px enclosure widths demonstrate that the front rails change with the enclosure while the full-beam deck and exterior rails do not.
5. Guard the derived coordinates against the reviewed arrangement, preserving exact historical float endpoints for coincident surfaces. Any discrepancy greater than 1e-12 native units raises an error rather than silently adapting the design. Retain all original decoration and other part metadata.
6. Pass the island to the existing linked cargo allocator. This resolves the final longitudinal position of the whole island, with the same linked notch/profile accommodation and cargo banks as before. The frozen hull records remain unchanged.
7. Use the existing support graph and rasterisation. No changes to material, decal, mesh or component libraries; no new rendering rules or approvals.

This is a genuine bounded dependency migration of the geometry calculations, not a general graph solver. The old arrangement slots still choose the permitted styles, store the untouched stern/cargo/decorative details, and provide exact coordinate evidence. The compatibility assertion intentionally prevents new geometry from being generated through these reviewed arrangements. The lower storey heights and perimeter constants are the existing R20 dimensions, not newly exposed variation axes. Other ship families and legacy colliers remain unchanged.

## Verification

- 120 complete normal production recipes compared by canonical JSON SHA-256 against the untouched 0.8.06 archive: all identical. Seven frozen reviewed hull variants; seeds 42, 43, 44 across all arrangement slots.
- 104 fresh native indexed raster and palette comparisons: all identical. 13 recipes across the seven hull variants, eight headings each. See `collier-topdown-comparison.json` and `collier-topdown-recipes.json`.
- Independent rendered design audit of 80, 96, 112 and 128px colliers: 76 pass, 16 unchecked, no fail or suppressions. See `collier-topdown-quality.json`.
- Focused run: 16 tests and 127 subtests passed, including the existing R26 reference/raster, rail ownership, linked production geometry/policy checks and new top-down controls. The latter exercise enclosure-driven rail endpoints, reject invalid deck/hull interfaces, verify the actual normal generation call order and preserve historical endpoints.
- All 3,601 original files retained; frozen hulls, historical fixtures, catalogue definitions/previews, membership baseline and Makefile byte-identical. Existing version label, documentation, adapter and test manifest updates only; new top-down implementation and tests.

## Reproduction

With 0.8.06 unpacked separately:

```sh
python -m tools.study_r26_reference --stock /path/to/0.8.06/ahab --output runs/collier-topdown --jobs 4
python -m tools.check_design --case 2:bulker:80 --case 2:bulker:96 --case 2:bulker:112 --case 2:bulker:128 --seed 42 --render --output runs/collier-topdown-quality.json
python -m pytest -q tests/test_r26_reference.py tests/test_collier_r26.py tests/test_rail_ownership.py tests/test_collier_linked_production.py::LinkedProduction::test_geometry tests/test_collier_linked_production.py::LinkedProduction::test_layout_policy_precedence tests/test_collier_topdown.py
make test
```

For the canonical recipe comparison, run this snippet in both checkouts and compare the JSON output:

```python
import hashlib, json
from src.composer import HULLS, generate
from src.house_design.collier_reviewed import r20_arrangements
rows = []
for h in HULLS:
    if not h.get('collier_layout_variant'):
        continue
    n = h['length_px']
    for seed in (42, 43, 44):
        for i in range(len(r20_arrangements(n, h['collier_layout_variant']))):
            r = generate(2, 'bulker', n, h['id'], seed, i, 1)
            digest = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            rows.append(dict(hull=h['id'], seed=seed, ordinal=i, sha256=digest))
print(json.dumps(rows, indent=2))
```

## Outstanding boundaries

Optional wings and lower-storey navigation-light fallback are not newly implemented. Existing R26 roof palette reservation/recolour work is still pending. All existing library-approval warnings remain advisory and unchanged. The full machinery suite and parallel performance have not been reverified; prior historical fixture limitations remain. No new palette ownership, aesthetic approvals or non-collier migration claimed.

Routine suite: `make test JOBS=0` — 191 passed, 121 deselected in 301.14s. Serial mode was necessary in this environment; the existing default local parallel test configuration is unchanged.
