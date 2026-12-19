# R26 reference wheelhouse extraction — experimental proof

Historical study record. For subsequent normal collier activation and library registration, see [delivery verification](r26-reference-delivery.md).

Base: `ahab-0.8.05-composition-candidate.zip`. No release version change, new approved registry entries, baseline changes, or ordinary collier component selection changes. This study replaces speculative merchant wheelhouse authoring with extraction from the strongest reviewed collier reference. It deliberately does not integrate into GCV, cargo liner, mail, or other families; barge Gen 3 and hover cockpits remain separate.

## Dependency direction

The owner wants independent libraries of material shaders, decals and pre-approved mesh geometries, also composed into reusable pre-defined finished components. The reusable operations must not depend on their consumers. Ship grammars select, mount and provide vessel context; the component owns intrinsic finishing.

| Layer | Implementation | Scope |
|---|---|---|
| Existing wall materials | `src/composition/materials.py` | `house.white`, `house.timber`, legacy `house.ochre`; reviewed view tones |
| Roof shader | `src/composition/roof_shader.py` | Existing R23 tonal roof and legacy phase/perimeter operations; receives visible roof mask and bounds |
| Decal operation | `src/composition/face_apertures.py` | Existing R26 native fitted glazing/door placement with face ownership, mullions, roof and corner clearance; no wall material policy |
| Independent mesh geometry | `src/composition/mesh_geometry.py` | Six rectangular enclosure shapes extracted from R20/R26, existing solid T mast geometry and reviewed height presets |
| Roof fittings | `src/composition/roof_fittings.py` | Reuse T mast geometry; retained compass and vent meshes, clearances and placement |
| Reference component | `src/composition/reference_wheelhouse.py` | Uses the above operations with an existing closed combination of shape, wall, roof, aperture policy and roof mast |
| Collier adapter | `src/house_design/collier_reference_adapter.py` | Selects from historical reviewed recipe, validates dimensions and substitutes experimental assembly in authoritative graph; retains support links and historical painter metadata |

The shared roof and aperture operations and equipment factory are also called by the original R23/R26 painters; the existing component registry continues to expose the T mast via a compatibility import of the mesh factory. The reference component itself imports no collier grammar. New operations are executable study extraction candidates, not new canonical identifiers. No new registry entries were approved or registered. A canonical mesh-geometry catalogue, metadata and expansion detection for mesh definitions are a subsequent step requiring review. The existing material, decal and production component library membership and approval baseline are unchanged.

## Geometry and configuration inventory

Local enclosure origin is the forward-port-lower corner; all dimensions in native units. A newly mounted component is generated from its own geometry and mounting origin, without scaling. Frozen graph values vary by a few floating-point ULPs. The adapter validates independently reconstructed box dimensions within 1e-12 native units, and retains the exact reviewed endpoint representations when replacing an existing graph. This is required for exact native raster preservation: a first experiment without the complete endpoint snap changed 3 of 104 views, 12 pixels in total. No fixture was altered; no tolerance was applied to raster comparisons. The exact geometry endpoint representation is preserved for old graph mounts, so the proof does not establish bitwise raster invariance under arbitrary retranslation.

| Geometry | L | B | H | Existing finish/equipment choices |
|---|---:|---:|---:|---:|
| 80-compact | 7.34 | 10.05114 | 4.2 | 2 |
| 96-standard | 8.34 | 10.8834 | 4.2 | 3 |
| 96-broad | 8.34 | 12.3675 | 4.55 | 2 |
| 112-standard | 9.14 | 12.1638 | 5.6 | 4 |
| 112-broad | 9.14 | 13.8225 | 5.95 | 1 |
| 128-standard | 10.19 | 12.804 | 5.6 | 6 |

40 reviewed arrangement slots, seven frozen collier hull variants, four LOAs. Enumerating the existing R23 modes with the original arrangement table gives 18 distinct resolved geometry/finish/mast combinations. No product of independent random axes is added. Ochre is retained only where it was already present. The provisional component's validation rejects choices outside this finite set. Whether to reduce this inherited set further is an artistic/production decision, not part of extraction.

## Ownership boundary

Reference assembly currently includes the rectangular enclosure, wall finish, native fitted windows and side doors, roof shading, roof mast/foot, compass and vents. Physical bridge-wing slabs, rails, light anchors, companionways, lower accommodation, funnel contact and cargo gear remain collier-owned. R26 side-access decal visibility is still heading-dependent. R26 roof and glazing fitting are native-pixel/context sensitive, so isolated sprites need not be identical to the same component cropped from a complete vessel. Earlier collier painter metadata is retained in the adapter because those stages paint adjacent accommodation and wing surfaces; removing the preceding historical cab paint passes or extracting the whole bridge island is outside the proof. Do not mistake the isolated enclosure and roof fittings for an approved complete bridge assembly.

## Reproduction

From the modified 0.8.05 study tree, with pristine 0.8.05 extracted separately:

```sh
python -m tools.study_r26_reference --stock /path/to/pristine/ahab --output runs/r26-reference --jobs 4
```

For independent component work without generating ships:

```sh
python -m tools.study_r26_reference --phase isolated --output runs/r26-isolated
```

The first command replays 13 existing recipes on all eight headings through the actual production renderer, once per tree. It compares raw indexed pixels, dimensions and palette bytes, and refuses nonexact results. The second renders eight representative extracted assemblies at all eight headings via the actual mesh tracer, shared roof and aperture operations, and `deck_gear.draw`; retains resolved parts/equipment and owned-surface evidence. All generated assets belong in `runs/`. Comparison evidence: `r26-reference-comparison.json`. Independent normal production-path audit: `r26-reference-quality.json` (seed 42 ordinal 0, four LOAs, 76 pass, 16 unchecked, zero fail; not a comprehensive design certification).

## Approval gate

Review the extracted roof, aperture and mesh operations as candidate independent library entries first. Establish mesh definition membership and governance before extending the production catalogue. Once approved, expose the reference configuration in the production registry and use it in normal collier selection; preserve existing appearance and review whether the legacy metadata can be retired safely. No new artistic treatments or other vessel integrations in this commission.

## Recorded verification

- Routine `make test JOBS=0`: 187 passed, 121 deselected, 279.72 seconds in this constrained serial environment with other verification processes running. Parallel performance is unmeasured; existing worker defaults and test memberships are unchanged except the two new tests.
- Affected `pytest -q tests/test_r26_reference.py tests/test_collier_r26.py tests/test_composition.py tests/test_collier_r22.py`: 14 passed, 7 subtests passed. The historical approved R26 fixture is unchanged.
- Final separation of the collier adapter, shared mast policy and closed choice table: reran both new tests plus the component geometry and catalogue tests (4 passed). The full routine run was started before these final local edits.
- Final candidate replay using `tools.study_r26_reference.py`: 104/104 raw indexed rasters and palette hashes match pristine 0.8.05. No updated raster goldens, exceptions or visual tolerances.
- Full `make test-all` not run; xdist unavailable locally. The isolated atlas was visually inspected; no browser/UI changes.
- `make check-libraries`: unchanged pre-existing warnings, no new registry changes.
