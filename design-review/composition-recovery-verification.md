# Composition recovery verification

Status: 0.8.04-development-candidate, not a signed-off release.

Base: supplied ahab(9).zip, 0.8.03-development. Canonical GitHub history could not be accessed from the execution environment. No upstream equivalence is asserted.

- `OPENBLAS_NUM_THREADS=1 make test JOBS=0`: 186 passed, 120 deselected, 268.28 seconds. Routine run preceded final catalogue provenance refinements; focused composition and suite-contract checks were repeated afterward.
- Full-suite coverage across completed independent invocations: 250 passed, 1 failed, 55 not completed, out of 306 classified methods. The full suite was not completed. See composition-recovery-verification.json for exact method names.
- Known failure: WorkingLayers.test_exported_meshes requires tests/fixtures/working-mesh-0695-reference.zip, absent from the supplied base. Reproduced on untouched 0.8.03. No fixture or expected output changed.
- pytest-xdist unavailable, installation unsuccessful. Existing default JOBS=8 and suite filters preserved. Serial timing is not a benchmark of local parallel performance.
- Seven vessel recipes, 14 native before/after images: exact pixel and palette hashes. See composition-recovery.json and tools.composition_recovery_probe.
- Two extracted wheelhouses substituted in actual production graphs: 16 exact headings, including palette. Replay with `python -m tools.verify_composition_components`.
- Catalogue: four endpoints, 174 PNG responses verified over HTTP. Live browser interaction not tested.
- Glazing lab: 26 indexed PNGs, byte-identical replay. Independent design audit: 41 passed, 23 unchecked, 0 failed.
- Initial approval baseline remains unapproved; new entries and changes are advisory warnings.
- requirements.txt restored from previous archive because absent from 0.8.03; runtime packaging updated for catalogue assets.

Before release: verify canonical checkout, restore the authentic missing historical fixture, install pytest-xdist in the normal development environment, run `make test` and `make test-all`, and review library changes.
