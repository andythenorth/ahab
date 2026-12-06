# Gen 2 GCV — native house and deck decal study

Ahab 0.6.29 development (3), unmodified production source. Two rounds of five treatments, two existing seeded house masses per size (42 truncated; 67 short terrace) at 96, 112 and 128px, three headings SW/S/NE. All 180 complete hinted sprites rendered through the native ray tracer, face paint callback, equipment and compositor pipeline. Control sprites exactly match prior study, and 180 reconstruction checks passed. The native mesh-only, hull, structure mask, component IDs, funnel and equipment layers are identical within each controlled set. Decals are evaluated on depth-tested face hits in native coordinates with floor height interpolated from the frozen deck profile. Door and gallery patches do not modify geometry or transparency. They suggest recesses, not actual holes. Openings and door positions are fixed deterministic rules in this experiment, not yet seed-weighted production options. Decal masks include openings and doors, in addition to lights. Warm versus grey deck finish applied to exposed lower-house roof surfaces; main hull weather deck unchanged. No loaded cargo or eight-heading validation. No production changes.

First round: control, doors, grouped bays, broad gallery, grey gallery. `refined/`: darker recess and door colours, slightly taller openings, light wall treatment in bays/gallery; dark gallery retains darker walls and grey roof. Compare the two rounds using full 2x sheets and 4x house-detail sheets. Detail crops are from actual component masks, clipped intentionally to house vicinity; full sheets are uncropped complete sprites. Upscaling is nearest-neighbour after layout.

Reproduce from original Ahab checkout with dependencies installed:
```
PYTHONPATH=. python /path/to/ahab_gcv_native_decals/study.py
PYTHONPATH=. python /path/to/ahab_gcv_native_decals/refined/study.py
python /path/to/ahab_gcv_native_decals/validate.py
python /path/to/ahab_gcv_native_decals/refined/validate.py
```
Bundled `inputs` contains the previous study helper scripts, original recipes, frozen hull identity manifests, and control sprites. The Ahab baseline itself is not included. The study callback is not integrated into production decal grammar.
