# Passenger and mail house generation

Run this from the Ahab checkout to generate the Gen 2 passenger storey matrix.

```sh
python -m tools.passenger_candidate runs/passenger --generation 2 --family pax --length 112 --matrix --headings SW S
```

For Gen 3 mail use `--generation 3 --family mail`. Gen 3 ferries use
`--family roro` or `--family bidi`. Use `--family hover-pax` for the
native passenger hovercraft. The shipped catalogue covers 44, 64, 80, 96,
112 and 128 px. Omit headings to export all eight.

The mail and passenger generator first places the lower storey and fits its
shoulder to the local hull. It then chooses an upper saloon length and width,
places the bridge at the front of that upper mass and fits a funnel on a
supporting roof. The short and tall saloon and stepped aft-casing choices
should read separately at native scale. Sample across layouts before making
small dimensional changes. Preserve useful foredeck on mail ships and a
regular saloon stretch on passenger ships.

The vehicle-ferry grammar preserves the clear width of the loading lane when
varying the supported upperworks. The alternate architecture can also vary the
size and placement of the vehicle deck. Keep both loading ends open on bidi
and mirror the masses where the design is double-ended. Passenger hovercraft
go through their native assembly renderer.

## Editing a graph
See [a worked passenger graph](examples/passenger-hull-side.json).

The default batch emits three alternatives; `--matrix` crosses three lower
and three upper layouts. Each conventional graph has a hull ID, family, and
nodes. A node names its support with `on` and contains a renderer-native
`part`. The part uses nominal hull units, with x measured towards the stern.
A box is `[x0, x1, y0, y1, z0, z1]`. Its optional `poly` gives the plan
outline in that order around the boundary. A cylinder is
`[x, y, z, radius, height]`. The graph reader checks topology and finite
dimensions. Check hull fit again when editing node dimensions or positions.

```sh
python -m tools.passenger_candidate runs/edited \
  --graph runs/passenger/L1U2-graph.json --headings SW S
```

The nominal house mesh is saved as NPZ. The indexed `house-decals.png`
per heading is a transparent overlay containing only graph-applied paint.
It aligns with the native sprite and structure layers. The hint output
contains the hull-side join cue. Hover exports carry the native full mesh,
window and vent layers. The ferry and hover graph routes are opt-in.

Repeat windows within local usable wall spans. Reserve bridges for a stronger
pane band and keep the bow and stern returns readable. Treat roof paint and
access bays as local choices. Place stairs only where both landings are visible
and supported by the mesh.
