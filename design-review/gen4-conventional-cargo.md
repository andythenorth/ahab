# Gen 4 conventional cargo — Arklow design language

Source: approved twelve-candidate Gen 4 round 1 (six GCV and six mini bulker lengths), derived from the Arklow Spirit reference study. Photo-derived proportions, not a ship lines plan.

## Generation contract

- All six nominal lengths for both `gcv` and `bulker` appear in Gen 4 automatic selection. Frozen hulls, including their existing forecastle and poop, are exactly the reviewed study hulls.
- `src/vessels/gen4_cargo.py` owns size anchors, the ordered house support graph, the cargo envelope and independent equipment. Two tiers at 44/64, three from 80 upward. Bridge wings use the reviewed explicit symmetric extension after resolving the support graph. Existing families and hulls are unchanged.
- Composition **One arrangement** uses the reviewed massing exactly; **Mixed arrangements** cycles the reviewed anchor, a one-pixel extended accommodation, and a modestly taller accommodation/bridge. Hulls do not vary with seed. The latter two are constrained new variants, not independently approved visual studies.
- Holds are never part of the frozen hull or house parts. Coamings and hatch panels are optional depth-tested geometry in the standard `hatches` overlay, reconstructed and exported independently. Cargo envelope precedes the optional hold construction; a hatch reroll changes only panel count. Larger mini bulkers have two holds.
- Roof decals use the neutral cargo-grey ramp; ordinary face-decal rules apply. Hints remain separate, optional overlays. Gear enables a new optional crane from 80 px, with no stays. Gear is intentionally empty at 44/64. Masts can be disabled independently.

## Reviewed anchor reproduction

Select Gen 4, GCV or mini bulker, any size, Automatic hull, One arrangement, grey deck, hatches on, gear off, masts on. Render hints if required. The reviewed 192 indexed base/hinted images are covered by pixel-hash regression tests. Mixed arrangements and warm decks are additional procedural outputs.

## Integration boundary

The base distribution is 0.6.11, not the discarded 0.6.12. The new family uses standard Studio routes and layer composition; it adds no alternative renderer and no special runtime dependencies. Do not overwrite an existing working copy blindly.
