# Boolean merchant bridge wings — 0.8.09 experimental revision

Base: delivered 0.8.08 bridge-wing experiment. Scope: reviewed 80–128px Gen 2 colliers. Replaces its three-state selection; see [historical experiment](bridge-wings.md) for the superseded narrow geometry.

- `wing.merchant-panelled` accepts `enabled=True` or `False`. Wing walls occupy the forward and outboard edges of the existing bridge deck. Off keeps the low perimeter safety rails. The cab, lower storey, stair geometry, hull and cargo allocation are unchanged by wing selection. No additional width parameter, new vocabulary identifier or approved preset.
- The wheelhouse-first collier adapter preserves reviewed endpoints with wings enabled and uses the existing lower-storey navigation light fallback when disabled. Studio selects seeded on/off pairs, independent of the other choices. The reviewed API default is unchanged. The old string choices are intentionally no longer accepted for new generation; saved graphs remain authoritative for historical replay.
- The concise [terminology and agent API](../composition.md#merchant-wheelhouse-terminology-and-agent-api-0809) includes an executable example. The updated Meshes catalogue has four native previews (two headings per setting); the six obsolete previews were removed. Library membership and approval baseline are unchanged.

## Reproduction and evidence

`python -m tools.study_bridge_wings --output runs/bridge-wing-boolean --audit-render` produces the eight same-seed on/off cases across four sizes, all eight headings, an atlas, pixel/palette hashes and independent checks. The retained [detail atlas](bridge-wings-boolean-atlas.png) was assembled from those native rasters. [Evidence](bridge-wings-boolean-evidence.json) includes matched recipe hashes and fresh native pixel/palette hashes against the supplied base. Recipe comparisons normalize only the explicit wing-policy/configuration metadata and label suffix; reviewed mode is compared unmodified.

- 120 reviewed recipes unchanged; 120 explicit on and 120 explicit off recipe comparisons match the corresponding 0.8.08 broad/none cases after metadata normalization.
- 64/64 fresh before/after native rasters and palettes identical. The intended visual difference between on and off is subtle, as the support beam is identical.
- Independent checks: 152 passed, 32 unchecked, zero failures. The historical 80px enabled sample still has four of six lateral running lights visible; the off cases and the other sampled enabled cases show all six.
- Routine `make test JOBS=0`: 196 passed, 122 deselected (183.29s; serial verification here, existing parallel defaults unchanged).
- Final focused tests: 20 passed, seven subtests passed. HTTP checks: Studio, five vocabulary pages, mesh API and four new PNGs passed. The documentation example executes. Advisory expansion detection succeeds with existing warnings.

Full machinery suite, parallel performance and live browser interaction were not verified. Companionway relocation and the unique wheelhouse roof palette reservation remain deferred.
