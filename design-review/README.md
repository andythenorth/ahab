# Mesh review

Start with [the review prompt](review-prompt.md). Give the agent the current Ahab checkout, the reference sprite, the relevant recipe and the heading to compare. Add [the Trondheim case](cases/trondheim/decisions.md) if its decisions are relevant.

The mesh recipe and rendered sprites are the evidence. Use [the decision template](decision-template.md) to record what the reviewer saw, which alternatives they rejected, and where the preference applies. Record contradictory results as separate cases under their own conditions.

When a decision is ready for production, encode it in the generator with explicit selection conditions. A result on one ship does not establish the conditions for a whole family. Check another size or arrangement and any other supported headings before broadening the rule.

Cross-ship observations: [house decal patterns](house-decals.md).

## House candidates

Start from [the aft steam coaster graph](examples/aft-steam-coaster.json).

```sh
python -m tools.house_candidate design-review/examples/aft-steam-coaster.json runs/house-study --pixel-hints
```

The command renders SW and S by default and writes the resolved recipe, sprites and layers. Use `--headings` to check the candidate from other angles.

- The graph lists supports before their children. Each node has an ID, a role, a supporting node or `hull`, a longitudinal `span` measured from the bow, a centred `width`, and a `height` above its support, all in hull units. Use `fit_stern` on a house base that needs to follow the narrowing deck. The bridge anchors the front of its support. Add funnels as supported nodes where the type calls for them. The funnel-forward puffer is an explicit archetype.
- Author masses and decals together. Give each repeated aperture a usable face and a regular pitch. Glazing can be `bridge` or `cabin`. A `side` or `end` door requires a visible landing and reserves adjacent pixels. A `running_light` reserves the forward end of the visible side. `roof` can use a deck or warm inset with a pale perimeter.
- On a genuinely sheltered first storey, `passage` can shade a side-wall longitudinal span and optionally add a pale post. The author supplies the overhead plane and usable wall. Review the visible slit and the end of the passage at 1×.
- Vary arrangement, mass proportions, and positions across candidates. Score silhouette, storey separation, bridge direction, and detail rhythm in SW at 1×, then check S and opposite headings. Preserve accepted dimensions and palette choices on a per-archetype basis.

The opt-in mesh and paint entry points are in `src/house_design/`. The example is a study recipe for a small steam coaster. Trondheim decisions are evidence for a larger stepped cargo-liner house. Ferry and passenger layouts need their own review.

For passenger and mail storey variations and ferry exports, see [the passenger grammar](passenger-grammar.md).

- [Family-specific massing and deck studies](family-studies.md)
- [Barge and trawler massing](working-boat-grammar.md)
- [Passenger and mail decal studies](cases/passenger-decals/README.md)
- [Studio generation routes](generation-routes.md)

- [Gen 2 GCV grammar, studies and release checks](cases/gen2-gcv/README.md)

## Family case notes

- [Gen 2 collier](cases/gen2-collier/README.md)
- [Gen 2 freight calibration](cases/gen2-freight-0633/README.md)
- [Gen 2 tanker](cases/gen2-tanker/README.md)
- [Gen 3 RoPax](cases/gen3-ropax/README.md)
- [Gen 2 steam trawlers and utility vessels](cases/gen2-steam-working/README.md)

This directory is curated for mesh, procedural and decal design. Full historical runs are available in the original development archives. The retained-files manifest controls development packaging; new generated results belong in `runs/`.

- [Gen 3 motor barge structure fits](cases/gen3-barge/README.md)

- [Gen 2 motor barge backdate](cases/gen2-barge/README.md)

## General geometry

- [Hull plan and transverse sections](hull-geometry.md)
- [Longitudinal symmetry](longitudinal-symmetry.md)

- [Native component scaling](component-scale.md)
- [Gen 2 cargo liner and reefer mesh freeze](cases/gen2-cargo-liner/README.md)
