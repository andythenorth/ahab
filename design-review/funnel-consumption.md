# 0.8.22: production funnel consumption

The selected library shape is instantiated through mesh_instances.resolve.
Existing authored dimensions are physical instance fit parameters, not arbitrary
vertex inputs. The nearest nominal preset is selected deterministically by
length, beam and height in log space. No forced quantisation of reviewed ships.
The graph keeps resolved geometry as its sole authority; no duplicate
instance pointer with stale dimensions is stored alongside it.

| Generation | Family | Mesh families actually called |
|---|---|---|
| 2 | barge | funnel.round |
| 2 | bulker | funnel.round |
| 2 | deck-cargo | funnel.round |
| 2 | gcv | funnel.round |
| 2 | mail | funnel.round |
| 2 | packet | funnel.round |
| 2 | pax | funnel.round |
| 2 | reefer | funnel.round |
| 2 | tanker | funnel.round |
| 2 | trawler | funnel.round |
| 3 | barge | funnel.round |
| 3 | bidi | funnel.round |
| 3 | bulker | funnel.round |
| 3 | deck-cargo | funnel.round |
| 3 | gcv | funnel.round |
| 3 | hover-freight | None — hovercraft |
| 3 | hover-pax | None — hovercraft |
| 3 | hover-utility | None — hovercraft |
| 3 | mail | funnel.round |
| 3 | packet | funnel.round |
| 3 | pax | funnel.round |
| 3 | ropax | funnel.oval, funnel.swept |
| 3 | roro | funnel.round |
| 3 | tanker | funnel.round |
| 3 | trawler | funnel.round |
| 4 | bulker | funnel.round |
| 4 | deck-cargo | funnel.chamfered |
| 4 | gcv | funnel.round |

## Scope

- All 159 generation/family/LOA combinations with auto selection, seed 19,
  ordinals 0–3: 636 cases, 564 with funnels/exhausts; 72 hovercraft without.
- Every advertised hull/family combination explicitly selected, seed 19,
  ordinal 0: 324 cases, 276 with funnels/exhausts; 48 without.
- All sampled cases generated successfully. Every funnel-bearing case called
  the registry resolver. Recipe and compiled vertex hashes match 0.8.21.
- 36 production cases (one per family/generation, plus eight RoPax cases)
  rendered in all eight headings. All 288 indexed final rasters, including
  palette, match the baseline. No visual regression deferrals.
- Quality audit in warn mode, one sample per family/generation: 267 passes,
  270 unchecked findings; no failures or suppressions. Unchecked is not pass.
- Test selection: make test JOBS=4 (201 passed, five failures; all five reproduce
  on the input release); composition machinery after adding the new test:
  15 passed. Funnel livery historical raster tests: five failing subcases
  reproduce unchanged on the input release (three other tests pass).
  Full machinery suite not executed, historical references unchanged.

## Manual decisions

None needed to replace existing funnel geometry with an exact native fit.
Changing circular Gen 3 funnels to oval/rounded rectangular forms, flattening
or sloping their crowns, or imposing fixed nominal size steps is a separate
visual design decision. The rounded-rectangle and sloping specimen forms are
not introduced into unchanged production ships. RoPax retains established
original/raked/squat swept and rounded oval arrangements. Working craft
retain separate body and cap solids. Exhausts on barges use the round
family without changing their original material semantics.

## Reproduction

Run from each checkout:

    python -m tools.audit_funnel_consumption runs/funnel-auto
    python -m tools.audit_funnel_consumption runs/funnel-explicit --explicit
    python -m tools.render_funnel_consumption runs/funnel-raster
    python -m tools.check_design --case 2:gcv:80 --case 3:ropax:80 --render --output runs/funnel-quality.json

Compare recipe/parts/vertices hashes and indexed raster arrays between
0.8.21 and 0.8.22 with the same environment. The 0.8.21 resolver call count
is zero for its production adapters; 0.8.22 calls are recorded in
funnel-consumption-evidence.json. Some families construct and consume the
same stack more than once; counts are call counts, not unique components.
No frozen asset or approval baseline changed.
