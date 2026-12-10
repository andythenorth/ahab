# Gen 2 cargo liners and reefers — R99 mesh freeze

## Scope
The 80, 96, 112 and 128px native hulls and all twelve R99 house arrangements are frozen in `vocabulary/gen2-cargo-liner/`. Each size has A/B/C; the liner and reefer share house geometry but have independent resolved hatch/gear specifications. The library retains original recipe IDs, resolved graph, canonical house mesh, raised-end hull mesh and equipment solids/lines. Ahab verifies the assets against their SHA-256 catalog. 80 B and 112 C remain selectable experiments but are excluded from the default discrete selection pool. The normal Gen 2 packet and reefer routes use the R99 hulls at 80–128px. Existing GCV and mail/pax hull assets are unchanged. 44 and 64px are deliberately not part of this freeze.

## Usage
From the Ahab root, run `python -m tools.preview_frozen_freight 80 A runs/freight80 --headings SW E` (choose size and A/B/C). `src.frozen_freight.load(size, variant, kind)` returns frozen hull input, heading scales and recipe; `select` cycles the admitted arrangements using a seed and ordinal. The normal family selectors now offer Gen 2 Packet cargo (80–128px frozen arrangements) and Reefer (80–128px), using the integrated R99 semantic finish by default. Older 44/64px packet recipes remain available as legacy designs; smaller reefers are not enabled. The separate study handover is for additional research and decal development.

## Decisions
- Continuous stern bulwark, no raised poop. Raised bow wall/loft, 45° projected fillets and long raised midships plinth with an additional 1px lift; no short island branch at large sizes. Off-white/grey band, one brighter top pixel, portholes, no white tails. Far hull rail inset, near rail outset; suppression under raised extensions. R67 locally faired 128px donor; smaller native hulls, not scaled 128px geometry.
- Symmetry about the longitudinal plane; mirrored equipment, wide centred hatch modules (bounded by available deck), preserved longitudinal cargo reservations. More facilities behind bridge, cold stores and vents ahead of bridge where room, double forward gear at 128, optional island mast, half-height stern mast behind inset steering house. No stays. Hull, house and hatch meshes and gear mountings are fixed; no interpolation between candidates.
- Windows of the same type/size do not scale; bridges can use fewer panes or smaller discrete apertures. Preserve legible heights and use component counts for size progression. See general `component-scale.md`.
- Liners: rose/dark-brown working/weather decks, hatch treatment and purple company-colour hull range. Reefers: white hull, grey working decks and dark insulated hatches; denser gear. At 44px fish carrier is the agreed reefer role; cargo liner unresolved (split house trial R98 challenged; tender/packet or enclosed-hold puffer alternative, or omit). 64px transitional, not frozen.

## Evidence and limitations
`r99-SW-2x.png` and `r99-E-2x.png` are retained original Ahab study comparisons, not new renders. Full R1–R99 history, executable experimental finishing pipeline, Sam references, native sprites and maps are in the separate study handover. Freeze covers shape and equipment geometry; the working R99 finish is integrated but remains open to refinement. All-heading visual review, full 3D boom interference and decals remain outstanding. Do not mistake fixed candidate selection for a validated combinatorial grammar.

## R123 procedural continuation

See [R123](r123/README.md) for the integrated layout grammar and retained comparison sheets.

R124 architectural and industrial finish variation: [study and reproduction](r124/README.md).
