# Modular test policy

Tests protect distinct contracts. A design study selects plausible ship geometry
and finishing, while an implementation refactor should preserve the established
behaviour. A test which accepts an invalid result is itself a defect.

## Suites

| Suite | Contract | Examples |
| --- | --- | --- |
| `design` | Configured ship types and their procedural grammars produce valid geometry, composition, attachments and finish application. | Hull landings, supported roofs, cargo allocation, graph-driven gear, pane spacing, material ownership, representative native rendering with semantic assertions. |
| `machinery` | Shared implementation, geometry conversion/compression, camera/projection, shader/decal machinery, renderer, layer and export behaviour, historical compatibility. | Mesh order/buffers, native replay and layer reconstruction, exact historical indexed golden sets (with existing approved platform reference policy), known pathological projection and occlusion cases. |
| `checks` | The validators and comparators actually discriminate between valid and invalid results. | Good/bad indexed rasters, wrong palette or fixture identity, invalid mesh buffers, missing provenance, unsupported contact, visual classifier controls, suite-inventory negative controls. |

A test may serve two contracts. Small shared geometry/finish rule tests belong to
both design and machinery when appropriate. Mixed historical raster/semantic
methods are retained intact in machinery; their semantic assertions are not
removed. Add a small design-side test when a grammar change needs semantic
coverage that currently exists only in a historical method. Do not reproduce
large historical sweeps just to acquire routine coverage.

## Required commands

| Change | Required validation |
| --- | --- |
| Configure a ship, change parameters, or evolve a grammar using existing machinery | `make test`; actual native design study rasters for aesthetic assessment. |
| Change a shared machinery implementation or substantially refactor production | `make test-all`, including all existing golden sets and known pathological cases. |
| Local, demonstrably bounded refactor | `make test` plus affected machinery tests. State selection and exclusions; no blanket unchanged-output claim. When uncertain, `make test-all`. |
| Change validators, comparator, fixtures or test selection | `make test-checks` and affected design/machinery tests. Demonstrate positive and negative controls. |
| Intentional visual change | `make test`, native visual review, affected machinery checks, explicit review of changed expectations. |

`make test-design`, `make test-machinery`, and `make test-checks` isolate the
three modules. `make test` combines design and checks. `make test-all` runs their
union with no duplicates; `make test-parallel` is the legacy full-suite command.
Default `JOBS=8`; use `JOBS=0` for a serial run without xdist. Install pytest
and pytest-xdist for the parallel runner. Ordinary direct pytest/unittest full
runs remain available. Make targets clear diagnostic raster capture mode,
retain exit status, and write separate logs and XML under `runs/regression/`.

## What changes in this increment

`tests/suite_manifest.py` explicitly assigns each existing test method; no
historical files are moved because native reference keys include the test ID.
`tests/conftest.py` attaches purpose marks before filtering; a new unclassified
method is a collection error. The checks suite verifies both directions of the
inventory (no missing or stale entries), valid memberships, and that every
historical raster capture target remains in machinery only. For example, vent
contacts and graph rules are design tests; the 192 native vent golden rasters
remain in machinery. No golden expectations or test assertions are removed.

The classification is a practical first separation, not a proof of exhaustive
coverage. Some methods are still broad historical integration tests, and gaps
in independent geometry/finish validation should be addressed when relevant to
an actual grammar change. Avoid building an additional test framework or making
arbitrary coverage quotas. No runtime improvement is claimed until measured.

## Golden and pathological cases

Keep the original native indexed fixtures, exact case identities and approved
environment-specific expectations. A known-good input must pass its validator;
a known pathological input must trigger the intended failure/rejection, not an
unconditional xfail or skipped test. Unknown/missing evidence is not success.
For changes affecting renderer output use native Ahab output, not generative
images. See [regression maintenance](regression-test-maintenance.md) for how
historical differences were investigated and accepted. Test capture is evidence,
not a successful regression run.
