# Gen 2 GCV: archetypal steam coaster — rounds 5–7

Study only. Ahab 0.6.29 native geometry, ray tracing, indexed palette, compositor layers and semantic pixel hints. Shared Gen 2 hull specs unchanged (six byte-identical specs; 48/48 exported unoccluded hull layers match previous common hull study).

Round 5: I compact, J stepped casing/raised bridge with central derrick, K high poop with end derricks. At 44 and 64 the gear is single-mast regardless of branch. Forecastles follow original common hull stations. No increase in enclosed house footprint relative to the compact inputs. Golden section is applied only to the cargo-well partition (0.382/0.618, before working gaps), not claimed as a historical design standard. Round 6 isolates finish while retaining geometry: Ivory, Ochre, Slate. Round 7 combines light enclosed bridge with burgundy roof, dark lower casing, grey machinery decks, timber inset hatch covers and banded funnel. Funnel height and radius increase subject to physical support and bridge clearance. No stays, rigging or service-room cuboids. Hull-coloured upper works remain in the house layer.

Reproduction from Ahab baseline checkout with its requirements installed:
```
STUDY=/path/to/ahab_gcv_ideal
PYTHONPATH=. python "$STUDY/ideal.py" "$STUDY" "$STUDY/inputs" 1
PYTHONPATH=. python "$STUDY/ideal.py" "$STUDY" "$STUDY/inputs" 2
PYTHONPATH=. python "$STUDY/final_round.py" "$STUDY" "$STUDY/inputs"
```
The input folder contains exact compact recipes, shared hulls, heading metadata and comparison sprites from preceding rounds. Study wrappers are not integrated with production Ahab. All 156 new hinted renders included. Final six recipes rendered in eight headings; the first two rounds use 2 and 4 headings respectively. `validation.json` records proportions and common-hull checks. The golden-section effect was not isolated in a controlled experiment against equal holds (the massing round also changes house and forecastle). The largest end-mounted rear derricks can obscure the bridge in oblique views. Cargo-state compositing and seed-range behaviour not tested. Final hybrid has geometry as well as decal changes. No independent rasteriser or image generation. No production Ahab changes.
