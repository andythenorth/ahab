# Hull geometry — plan, cross-sections and bulwark fillets

Status: general design-review guidance, agreed 2026-12-09. Implementation and validation pending. Origin: Gen 2 cargo liner bow-fillets study, R71–R72, and review of existing hull construction methods.

## Parallel midbody

For conventional displacement hulls, the middle majority of the hull should normally have a constant transverse cross-section. Author this as one section swept longitudinally between two stations. Both stations have identical transverse and vertical coordinates relative to the hull datum: deck, upper side, bilge, keel, sheer and forefoot parameters. Any intermediate tessellation must preserve the section exactly; it must not introduce longitudinal variation. This is a geometric principle, not a requirement that the entire hull contain only two stations.

Loft bow and stern separately into the parallel body, avoiding unintended changes of slope or surface normals at the joins. Preserve appropriate end forms. Specialist hulls (e.g. hovercraft) may depart from the parallel-body principle when their function or form requires it. No universal station fractions are prescribed.

## Rectangular deck and transitional sections

The rectangular deck interval and constant-section midbody interval are separate design decisions. The deck may remain rectangular beyond either end of the constant-section sweep. Within those transitional sections the deck breadth can remain constant while the lower hull sections progressively narrow towards the keel. The end stations of the rectangular deck therefore need not coincide with the end stations of the constant-section midbody.

A typical longitudinal arrangement, not to scale:

```
bow       forward transition       parallel body       aft transition       stern
           |---------------- rectangular deck ----------------|
                         |--- constant section ---|
```

Constant deck breadth alone is not evidence of a constant transverse hull section.

## Bulwark fillets (step-up / step-down)

Place longitudinal bulwark fillets wholly on the rectangular deck section, including the complete slope and its toe. Do not place a fillet on the curved bow or stern plan radius. This applies to forecastle, midships and poop bulwark transitions wherever such fillets are used; it does not prohibit a raised bulwark following the curved bow or stern away from its transition.

The relevant constraint is the straight deck edge in plan, not the start or end of the full constant-section midbody. A fillet may lie in a transitional section where the lower hull tapers, provided its supporting upper edge is straight and the local geometry permits the intended transition.

For the established cargo-liner pixel grammar, the fillet should descend or ascend at 1:1 in the longitudinal broadside projection (one pixel vertically per pixel horizontally). Its toe meets the hull-top contrast line without an additional drop or ledge. A multi-pixel rise is acceptable if each step remains 1:1. Do not confuse 45 degrees in geometry space with 45 degrees in projection. Prevent physical intersection of adjacent holds and equipment with the fillet, and preserve its visual reading. Longitudinal overlap alone is not disallowed: the R78 study permits the near bulwark to occlude a hatch where actual footprint/support clearance is valid. Preserve the one-pixel rail where specified by the family grammar. Rail treatment is not a substitute for correct geometry.

## Review and validation

- Inspect plan, longitudinal profile and transverse sections together. Check that the parallel-body sections are identical and that their sweep produces planar longitudinal faces. Check the end lofts for unintended kinks or extrusions.
- Record rectangular-deck limits separately from parallel-body limits in the hull recipe or study notes. Check the complete fillet interval against the former, including its endpoints.
- Compare native Ahab hull-only and complete sprites at 1x in SW (longitudinal profile), then inspect all supported headings. Check the fillet against the hull-top contrast line, ensure the intended rail is not overpainted and check actual cargo/equipment occlusion. Do not require a 45-degree screen slope in every heading.
- Inspect the existing forward sheer step and aft waterline extrusion in the Gen 2 cargo-liner study when developing the next hull. Prefer geometric corrections over compensating shader patches; retain legitimate surface-bound shading and occlusion.
- Validate representative lengths and arrangements before generalising a generator. Do not silently alter frozen hull assets or retrofit unrelated families.

## Existing implementation precedents

- `src/hull.py`: station-based hull construction; stations distinguish keel, bilge, upper-side and deck breadths, sheer and forefoot rise.
- `tools/rectangular_decks.py`: `rectangular_stations()` makes deck breadth constant over a chosen interval but retains independently interpolated lower breadths. It is a precedent for rectangular deck geometry, not a guarantee of a constant-section sweep.
- `src/vessels/deck_cargo_geometry.py`: `contour()` establishes a rectangular deck region around the forecastle termination. This is a precedent for locating bulwark transitions on straight deck edges, not a general implementation of the new fillet rule.

The Gen 2 cargo liner is the next study case. Exact station locations, section dimensions and shader changes remain open for native-render review. This note does not record an approved new hull mesh or a production change.

## Later study evidence (R73–R94)

R73–R74 long rectangular-deck experiments degraded the preferred R71 proportions. The current freight study retains R67 local fairing with the R78 +2 bow extension and geometry-aware pixel finishing. This is a documented experimental compromise, not proof that all fillets are on straight deck sections or that a shared hull replacement is approved. Prefer preserving the overall pixel-art form over tuning a hull around a single pixel. No universal shader exception or retrofit is mandated.
