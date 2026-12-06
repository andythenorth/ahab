# Gen 2 common hull study — Ahab 0.6.29-development

Disposable native-rendering experiments against the supplied checkout. Nothing in the baseline source tree or frozen catalogue was modified. No generated imagery and no independent renderer.

## Reproduction

From the original Ahab checkout, run the three scripts in order, with the study directory as the output:

```
PYTHONPATH=. python /path/to/study.py /path/to/output
PYTHONPATH=. python /path/to/round2.py /path/to/output
PYTHONPATH=. python /path/to/round3.py /path/to/output
```

Requires the original 0.6.29 dependencies. The scripts import the native hull station loft (`src.hull.ship_faces`), house graph (`src.house_design.graph.build_parts`), native mesh compiler, `src.render_variants.task`, deck equipment compositor, normal palette, heading calibrations and semantic pixel hints. `study.py` substitutes study-specific hatch/pipe/derrick *definitions* via `deck_gear.make`, not their renderer. `round3.py` wraps native `paint_faces` to shade the visible forecastle and poop top surfaces. It also moves the GCV funnel forward. These wrappers are study-only and are not production APIs.

## Cases

- Controls: unchanged frozen Gen 2 hull and ordinary native family recipes, deterministic seed 42, zero variation; SW/S.
- A: common hull flattened at its main deck, original station breadths and stern overhang parameter retained; reduced full-depth rake 0.55–0.95 native pixels. Six sizes, three families, all eight headings.
- B: alternate foredeck length, GCV aft house position, collier/tanker island position, and tanker island height. 64/96/128, SW/S/NE/N.
- C/D: genuine longitudinal open passage beneath bridge platform, two side supports, clear centre width 60% beam. The pipe stroke is occluded by the bridge where appropriate. 64/96/128, SW/S/NE/N.
- Rake: 96px GCV, original 1.728px, slight 0.798px, and plumb 0px, all other geometry held constant. SW/S. Pixel difference is minor because visible freeboard is only part of full-depth rake.
- Deck: 64/96/128 revised A with raised deck roof colour + native hull-coloured lip; GCV funnel moved towards bridge. SW/S.

## Evidence

Each size contains exact native spec and heading calibration, common hull mesh NPZ, recipes, native resolved house graphs and mesh NPZs, indexed original/hinted sprites, occlusion/component maps and separate compositor layers. The shared-hull check compares the unoccluded `hull.png` layer byte-for-byte as pixel arrays across the three A recipes in all 8 headings. 48/48 comparisons pass. This does not imply identical visible final hull pixels after overlays and hint contact shading. The study hull is not yet a frozen catalogue item; heading scaling is borrowed unchanged from the matching baseline rather than recalibrated.

Review PNGs are nearest-neighbour 2x or native 1x contact sheets, not independent drawings. `opposite-headings` covers E/SE/W/NW. `families-*` covers SW/S/NE/N.

## Limitations

- The underlying bow breadth remains the baseline's fairly full plan. A more pronounced plumb stem at sprite scale will require a dedicated forefoot / entrance study rather than reducing rake alone.
- Upper hull caps are separate full-width solid overlays, not actual thin bulwarks. They are included in the native house layer; a production export needs separate reusable upper-hull layers if hand shading is to be shared that way.
- A low raised trunk is a visual hypothesis, not a reconstruction of a named tanker. Portal clearances are geometric proxies, not a naval-engineering design.
- C/D side supports still mask the opening in strict side view. The deck study is not combined with the portal variations; no production merge or Studio/HTTP tests performed.
- Original forefoot rise, plan breadth and stern overhang parameters retained; flattening station sheer changes the original 3D shell, not just its paint.
