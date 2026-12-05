# Ahab Variant Studio

## Build and run

From the `ahab-ui/` directory, with Python 3 installed:

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m ui
```

Open the [Studio](http://127.0.0.1:8765/).

## Test

In the development checkout, run `make test` after installing the requirements.

Generate a 128 px coastal freighter with **Pixel hints (production)** checked (the default). Check that the gallery shows the hinted sprites and Inspect shows eight headings for both base and hinted versions. Select **Export** on the candidate and export; **Keep** independently protects the candidate. Check `production/<candidate>/` in the ZIP for the eight indexed production sprites and `sheet.png`, alongside the original base and editable indexed overlays.

## Further information

- Hull, equipment and primitive browsers are linked from the [Studio](http://127.0.0.1:8765/).
- Recipe generation and supported hulls are defined in [composer.py](src/composer.py) and the [hull catalogue](vocabulary/hulls/catalog.json).
- Preview and export routes are defined in [ui/__main__.py](ui/__main__.py).

Mesh studies and agent prompts: [design review](design-review/README.md) (development checkout).

## Gen 4 conventional cargo

Choose **Generation 4 → Freighter (GCV) or Mini bulker → Default compatible hulls**. All six sizes are supported. **One arrangement**, grey deck, hatches on, cargo equipment off and navigation masts on reproduce the reviewed designs. Mixed arrangements vary the house within bounded dimensions. Hatches/holds are independent optional layers: switching them off does not change the hull or accommodation. Cargo equipment is available at 80 px and above.

## Shared house grammar (0.6.14)

Studio generation now uses house graphs for Gen 2/3 GCVs, mini bulkers and packet vessels; Gen 2 passenger vessels; Gen 2/3 mail vessels; and Gen 3 passenger, stern-loading and double-ended ferries. Gen 4 conventional cargo keeps its established support-graph implementation. Select the family normally: no study CLI is required. Install updated requirements (Shapely 2.x is now required for polygon validation and subdivision).

For the reviewed Gen 3 ferry anchors choose **One arrangement**, grey deck, hatches/gear/masts off. In mixed mode, seed 4100 and the first candidate reproduce the corresponding round-4 arrangement on the reviewed default hull. Use **Reroll windows** to change glazing alone. Inspect includes unpainted mesh and face-decal rows; exported graph-based vessels include a canonical house NPZ mesh and the editable graph in `house-geometry/`. Holds and handling equipment remain independent layers.

The older freighter grammar is an extrapolation from the retained steam-coaster studies, not a pixel-identical reproduction of every historical recipe. See `design-review/house-integration.md` in the development distribution for the scope and constraints.

## 0.6.15 maintenance

Freighter support-graph sampling no longer emits duplicate longitudinal stations when a computed footprint endpoint coincides numerically with a hull station. The mesh kernel still rejects invalid contours. The Studio version header is corrected.

## 0.6.16 production pixel hints

Pixel hints are applied by default when generating supported vessels, including fishing and deck cargo. Hovercraft use their existing unhinted renderer. Under **Generation options**, uncheck **Pixel hints (production)** before generating a diagnostic batch without hints. Rerolls and eight-heading inspection inherit the candidate recipe's mode; exports use that mode automatically. Existing runs retain their original recipe settings. The base and editable overlay files remain available, and the export includes a `production/` directory containing the final sprites and sheet for each vessel. The `/api/generate` parameter `pixel_hints` accepts a boolean or `semantic`/`off`; the legacy `/api/pixel-hints` diagnostic route remains available.

Frozen hull ray-hit maps are cached lazily per hull, heading and renderer revision in `.ahab-cache/hull-surfaces/`. This cache is reusable across runs and server restarts, never included in the distribution or exports, and can be deleted while the server is stopped. Geometry and renderer changes invalidate the maps. Fishing and deck-cargo renderers additionally reuse the final mesh's existing surface hits. Hint painting still runs for each candidate, and diagnostic layers are retained.

## 0.6.17 Studio workflow

The Studio starts with the catalogue's supported family/generation matrix and the full-range view (four variants per size). The single-size view defaults to 16 variants. Generation remains explicit. The routine controls sit above the gallery; hull overrides, composition, seed, overlays, hint diagnostics, eight-heading generation and reroll hull policy are under **Generation options**. Native-resolution previews are unchanged, with production hints on by default. The full-range table retains one column per size; single-size candidates use a wrapping grid. **More** exposes individual layer rerolls and recipe labels. Vocabulary pages and eight-heading Inspect are retained.

Each family/generation/size view has its own browser-persisted gallery and generation settings. Returning to a family/generation restores its most recently used size. **Keep** protects a slot from both Generate and Reroll; **Export** selects it for export independently. Regeneration retains kept candidates, even if the requested count decreases. Replacing a candidate clears its export selection. Rerolls inherit the source recipe's composition and heading count; the keep-hull control is an explicit reroll policy. Generate uses the displayed seed; use **New seed** or Reroll for new random samples.

The new browser state stores run/recipe references instead of full geometry. It migrates the 0.6.16 saved gallery, setting both Keep and Export for previously selected candidates. Keep the existing `runs/` directory when updating the local checkout. If saved run files are unavailable, the Studio reports the missing candidate count and restores those still present. The old storage key is left intact. Galleries and exports remain scoped to the active size view. The generator and renderer APIs are unchanged.

Optional UI regression (requires Playwright and Chromium, separate from runtime requirements): `python tools/test_studio_ui.py`. This exercises the real HTML in Chromium against fixture API responses; it does not replace the renderer regression suite.

## 0.6.21 reviewed hoverzellepins

Passenger and freight studies are integrated into ordinary Gen 3 Studio generation at all six lengths. Passenger architectures are selected by the frozen hull's length and beam: compact single-duct, coastal twin-duct or broad channel open-propeller. The original 80B vehicle hull remains explicitly selectable with the legacy generator. Utility craft and saved historical recipes retain their existing renderer.

Automatic freight generation selects the platform hull for the requested length. Smaller craft have compact centred rear houses and a substantial forward loading deck; wider craft at 96–128 px have mirrored continuous or stepped side machinery and raised forward bridges. Alternative compatible hulls remain selectable. The composer uses deterministic component seeds and validates deck support, cargo reservation, propulsion clearance (including compressed headings), collisions and symmetry.

Production hints include the reviewed roof and propulsion treatment and distinct cargo/service deck surfaces. Enable **Hatches / holds / deck cargo** for the optional proxy payload. Exports include `permanent-mesh.npz`, the combined `mesh.npz`, `cargo-mesh.npz` when loaded, face decals, separate hint layers and unloaded/loaded cargo overlay sprites. The payload is an illustrative freight proxy, not calibrated ISO cargo. No new dependencies or frozen hull changes.

## 0.6.22 reviewed utility hoverzellepins

Ordinary Gen 3 Studio utility generation now uses six bounded, independently seeded massing topologies: patrol, survey, compact response, split-bridge forward well, bow-loading and side-loading. Eligibility is determined from the frozen deck footprint, length and beam. Larger rear-house response variants are excluded from automatic generation to avoid duplicating freight. Split-bridge and lateral access geometries remain symmetric.

Reviewed round-2 face decals and roof/propeller shading are used, with grouped glazing, closed cargo-door panels, stowed ramp geometry and distinct working/service/loading deck textures. Glazing rerolls do not change geometry. An optional low cargo proxy is restricted to a clear work or service zone, independent of the permanent mesh; it is not a reviewed mission-equipment or ISO-container model. Cargo doors are face decals, not apertures. Saved historical recipes retain their existing renderer. Passenger and freight generators and frozen hulls are unchanged.
