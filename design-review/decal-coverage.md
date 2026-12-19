# 0.8.20 — Decal coverage and housing footprints

Owner clarified native stencil options from hand-drawn references:
- 1×2, 2×2, 1×3, 2×3 solid access doors. The reviewed 1×3 panelled
  arrangement remains because it is a distinct fixed marking, not a width variant.
- House/wing: black–port–black or black–starboard–black (indices 1/183/1
  and 1/94/1). Existing mast: 183 or 94 only. No left- or right-only backing.
- Reject the whole housed footprint rather than erasing a black pixel.
  T-mast fallback uses the existing owned crossbar, not added geometry.
  Barge foremast single lights retain their reviewed location with the common
  palette. The separate mast demonstration is actual traced geometry.

## Production coverage

The fixed atlas and common projected-aperture adapter are used by all 28
enabled family/generation combinations sampled at 80px, seed 42, ordinal 0.
These are G2 GCV, bulker/collier, packet/cargo liner, mail, pax, barge,
trawler, tanker, deck cargo and reefer; G3 GCV, bulker, packet, mail, pax,
RoRo, bi-di, barge, trawler, tanker, hover pax/utility/freight, deck cargo
and RoPax; G4 GCV, bulker and deck cargo. That does not mean that every
aperture is an independently placed native decal.

- Rectangular projected panes of supported dimensions and one normal use
  the native stencil; larger or nonrectangular connected projections use
  the common glazing shader with the same physical footprint. Existing
  native rail/door/window joint fits, reviewed grounding, and station
  placement continue to define their eligible masks.
- The exact-fit access and recess adapters use the fixed stencil where
  supported; unsupported physical openings retain their existing
  projected finish. The new general placer still does not replace all
  legacy fitters or validate a ship-wide constraint graph.
- RoPax promenade/vehicle/service cutouts, the GCV/collier recessed
  galleries and stair treatments, broad saloon/bridge strips, and
  specialist hovercraft loading doors, grilles, and machinery vents
  remain procedural/projected. Rendered geometry such as skylights,
  vents, rails and companionways is not converted to decal geometry.
- Old historical replay/study-only variants may still have local markings.
  The palette file, frozen mesh assets, historical raster fixtures and
  library expansion approval baseline are preserved.
- Navigation is not universally cross-heading paired: the strict
  merchant mount planner still owns that policy, conventional and RoPax
  retain their existing paired planning, and several local family
  fitters retain their native-view location procedures. An existing
  generic line mast without eligible solid crossbar evidence is not
  automatically promoted to a new mount. The final companionway
  occupancy TODO is not considered resolved.

## Evidence

Run `python -m tools.study_decal_atlas --all-families --samples runs/decal-coverage`
against the two code versions with identical dependencies. The earlier
version must use this same updated sample script to dispatch specialists
through their actual renderers. Then use `--compare BEFORE AFTER DEST`
and `--atlas PATH`. Retained comparison is 56 native sprites, 28
family/generation combinations and two headings (E and SW). There are
580 changed indexed pixels, zero alpha changes. The entire comparison
and the iteration changes were inspected. This is not a whole-fleet
exhaustive regression or proof of all-heading decal coverage.

Strict all-heading merchant trial, seed 42, ordinal 0, 80/96/112/128px,
wing on and off: **all eight configurations used the existing T-mast**.
No planned mast light was lost in its six lateral headings. Full housed
stencils did not satisfy the existing six-heading mount requirement;
this is an important visual consequence, not grounds to permit partial
housing. Other 80px SW samples that previously had a visible port light
but now lack it: G2 bulker, packet, reefer; G3 GCV, bulker, tanker.
These need a later mount-location/eligibility review, not a single
unbacked house decal.

Independent final design audit: 16 cases, all headings, seed 42;
114 measured passes and 150 unchecked findings, no measured warnings
or failures. Unchecked navigation/geometry evidence is not a pass.
Targeted regression selection passed 38 tests and 288 subtests before
the final inland mast adjustment; the final narrow rerun is documented
separately below. `make test-checks` reported 58 passed / 3 failed;
all three failures reproduce in 0.8.19 (specialist evidence, bridge deck
rim ownership, palette role evidence). The two bridge-wing focused
failures also reproduce in 0.8.19. The broader regression suite reports
failures and is not approved; no frozen raster expectations were
refreshed to accommodate the intentional changes.

Final narrow rerun after the inland mast adjustment: 25 passed and 96
subtests passed (composition, barge authority, merchant navigation and
navigation quality). The earlier full-suite attempt reached 99% with
failures visible but no completed summary at packaging time; it
predates the last small adjustments and is not a final full-suite pass.
