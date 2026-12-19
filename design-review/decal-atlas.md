# 0.8.19 fixed native decal atlas

The owner requested individual deterministic pixel arrangements rather than a
catalogue of entire family-specific façade painters. A decal is a stencil
(with transparent cells allowed), fixed shader, allowed surface kind and
intrinsic placement constraints. Repetition, arrangement and physical
placement are separate. This increment does not introduce another seed
stream, a ship-schema rewrite, a cross-heading constraint solver or an editor.

## Definitions and migration boundaries

- Four fixed rectangular purple window stencils: 1×1 fallback, 2×1, 1×2, 2×2.
  One recessed 1×1 porthole, three access-door stencils, two vent recesses and
  separate single-pixel port/starboard lights. These make twelve fixed
  definitions versus eleven mixed definitions, not twelve visual styles.
- A common glazing shader uses 16–19 from existing R26 directional lighting.
  Stencil cells 16 and 17 are lower/upper roles, not user-selectable colours;
  the same face lighting applies to existing projected bay masks.
- New native applications use explicit owned-face and optional obstruction and
  deck-landing masks. Per-edge minimum/maximum distance, separation and
  grounding are validated before painting. Nearest/repeated target placement
  is deterministic with optional bounded snap distance. The caller must
  identify the semantic surface. Existing fitters retain their reviewed
  geometric margins and use the ownership-checked internal stamp adapter.
  Joint R26 door/window layout remains separate; old projected doors do not
  suddenly acquire a universal grounding solver.
- GCV, R26, conventional rows, older collier native fitting, native freight
  stages/corrections/R97 rows, and native barge accommodation stamps use the
  atlas. Physical passenger/mail/inland/barge/ferry/RoPax bridge aperture
  projections share the glazing shader without discretising reviewed shapes
  at different headings. Broad historical panes and projected promenade
  cutouts remain fit/layout operations rather than arbitrary atlas sizes.
- Mail finish (timber/roof/companionway wall) is explicit and separate from
  glazing. Existing family-specific grammar choices and replay records
  remain readable but aren't atlas definitions. The selected light pair is
  still planned by the existing cross-heading planner, with backing a mount
  concern. The existing companionway/light TODO remains.
- Not a complete migration of every legacy/specialist painter. Working-craft
  and hovercraft graphics, dark RoPax promenade/cutout modules, some earlier
  replay-only face treatments, larger projected openings and ventilation
  geometry retain their specialist paths. No claim that every aperture is
  a native stencil instance or uses shared placement constraints yet.
- Component links and Studio previews describe executable atlas definitions.
  Previous family-decal PNGs are removed from the catalogue only; frozen
  geometry, palette file, fixtures and advisory library baseline are unchanged.

## Evidence

Use `tools.study_decal_atlas` to render and compare the same recipes in the
two releases and build an atlas from actual mesh ray hits. The retained
atlas uses native previews with integer nearest-neighbour magnification.
The retained comparison contains 13 recipes / 26 views (E, SW), drawn from
GCV, colliers, passenger, mail, cargo liner, reefer, inland barge Gen 2/3,
RoPax, RoRo and tanker. 266 indexed pixels changed, all from existing
glazing ranges (16–19, 129–132) to the canonical range 16–19; zero alpha
pixels changed. All projected layouts remain in the same pixel positions in
these samples. The comparison is evidence for those inputs, not a global
pixel-equivalence or palette-exclusivity proof.

Independent `tools.check_design` was invoked on 11 cases, all headings,
with seed 42 and ordinal 0. No measured warning/failure was reported;
unchecked evidence (including both reviewed barge cases and several bridge
fit/navigation checks) remains unchecked. No suppressions were added.

The focused regression selection passed 35 tests and 288 subtests. The final
archive was independently extracted and the composition/aperture selection
passed 14 tests. A broader `make test-all` run reached 99% with failures
reported by pytest but no completed summary was available at packaging time;
this candidate is not a fully regression-approved release. Historical
fixtures and the library approval baseline have not been refreshed.
