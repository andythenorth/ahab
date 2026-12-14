# Targeted regression investigation (0.7.08)

The local macOS pytest/xdist run collected 280 test methods. The XML has 31 methods containing 285 failing assertions/subtests, 249 methods without failures, and no errors. Wall time was about 116 seconds on eight workers. The earlier slow Linux run does not establish a local performance problem.

## Changes and limits

- `make test-parallel JOBS=8` is optional; `make test` is unchanged. The parallel target retains pytest's failing exit status through `tee` and saves verbose output, durations and JUnit XML. Install pytest and pytest-xdist first.
- Frozen freight mesh tests now compare unit normals with absolute tolerance 1e-12, zero relative tolerance, equal shapes and no NaN acceptance. Vertices, component IDs and materials remain exact. The supplied macOS error showed a maximum normal delta of 2.22044605e-16. This changes an assertion, not a mesh or its shading.
- No raster or JSON-hash expectations have been weakened. No production renderer changes. Exact provenance checks remain intact until actual macOS buffer deltas are available.
- All 12 Gen 3 passenger-ferry graph hash failures reproduce on Linux in both 0.6.87 and 0.7.07, with the same actual digests in the supplied macOS report. The 24 RoRo/bidi graph controls match their expected hashes. This mismatch predates the recent consolidation; the retained historical target is not replaced. The 0.6.30-era release notes already mention earlier Gen 3 ferry fixture mismatches. The precise original cause is not established.

## Cross-platform probe

From a development checkout:

```sh
./.venv/bin/python -m tools.regression_probe runs/regression-probe
```

Upload `runs/regression-probe/evidence.zip` for comparison. No full test rerun is necessary at this point. The probe captures 24 native headings (Gen 4 GCV 44 reference, Gen 3 GCV 44 navigation, Gen 3 64px hover utility) and one Gen 3 barge 44 review sheet. The retained reference ZIP contains actual indexed arrays, all 192 R124 geometry/equipment JSON payloads, and all five buffers of one steam workboat export. Every reference payload was independently checked against the existing historical hash before inclusion. The probe checks these hashes again before comparing. It also reports actual ordered reconstructed versus frozen buffer differences and deck levels for 20 modern hulls, including `deck-cargo-g3-44-gulf`.

The report provides actual/expected hashes, changed pixel counts, bounding boxes, palette transitions and silhouette-change counts (sheet-level measurements are not hull-level evidence), numeric JSON deltas and discrete structure changes, exported mesh buffer deltas and dependency/platform versions. Native reference and actual indexed images and difference masks are saved for mismatched same-shape rasters. It is a diagnostic, not an acceptance gate or a fixture updater. The renderer and geometry are unchanged. A hash mismatch alone does not establish visual significance. A small numeric delta alone does not explain raster defects. Inspect evidence before changing production rules or approving new visual targets.

Linux verification: 25 raster payloads, 192 R124 JSON payloads and five workboat buffers exactly match historical targets; all 20 modern deck reconstructions return evidence. Six focused frozen mesh and provenance tests passed. The complete local Mac comparison remains to be run; parallel xdist execution itself was not tested in the Linux environment (xdist is absent).

## Mac evidence and bounded corrections (0.7.09)

Mac probe environment: arm64 macOS 15.7.7, Python 3.12.6, NumPy 2.5.5, Pillow 13.0.0, Shapely 2.2.0, GEOS 3.14.1. The Linux environment also differs in library versions; architecture alone is not isolated as the cause.

- 17/25 indexed raster samples exact. Gen4 GCV 44: 4 changed pixels in NW. Gen3 GCV 44: 2 each in SE and NW. Hover utility 64: 4 NW, 3 NE, 7 SE, 2 SW, all transitions between adjacent indices 2 and 3. Barge 44 review sheet: 15 changed pixels, transitions 6 and 7. Zero index-0 mask changes. Local GCV colour changes were inspected; no material defect apparent. This sample is not a verdict on every failed raster fixture.
- 130/192 R124 payloads exact; remaining 62 contain 1,296 float differences, max 7.105427357601002e-15, zero discrete differences. New test compares the original hash-verified raw payloads already shipped in the probe, with 1e-12 absolute float tolerance. Integer, string, type, list order, shape and key changes fail. The actual 192 Mac payloads were replayed through the new comparison successfully.
- Sampled exported mesh: vertices, materials, component IDs/names exact; 120 differing normal elements, maximum absolute delta 2.220446049250313e-16. Other mesh hashes retained; only one actual raw mesh sample is available.
- Modern deck reconstruction: 19/20 vertex buffers exact; Gulf 44 has max delta 6.938893903907228e-18, discrete buffers exact, normal max delta 3.3306690738754696e-16. It was rejected only by exact vertex comparison. Provenance now permits 1e-12 absolute tolerance for ordered vertices in mesh units (6.4e-11 native px); discrete ownership exact, existing normal tolerance unchanged. Tests reject significant coordinate shifts and nonfinite values. The original frozen mesh is used for support measurement. This is not a new support certification or a changed hull.

The nine targeted Linux tests pass; the actual Mac R124 payloads pass the new comparator. Mac execution of the revised support auditor remains to be checked. No numerical changes to production rasterisation are proposed from this evidence. Exact raster assertions and historical hashes remain intact; the known ferry mismatch also remains documented separately. The two-minute local run does not justify a performance engineering programme. Resume the architectural work rather than chase a zero-failure headline by relaxing unrelated checks.
