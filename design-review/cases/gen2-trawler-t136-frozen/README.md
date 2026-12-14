# Gen 2 trawler frozen hull handover

**0.8.02 update:** T148 (128 px) was removed from the live vocabulary because it had no generation route. References below describe the historical study; recover its mesh from the 0.8.01 development archive if needed. T147 and T140 remain available.

- Default retained Gen 2 trawler hulls: T144 (44 px), T145 (64 px), T136 (80 px), T146 (96 px).
- Optional notch variant: T140 at 80 px only, explicit selection only; it is **not** auto/default.
- Reserved/non-trawler follow-on hulls retained from study: T147 (112 px) and T148 (128 px).
- Runtime integration is interim: hulls are live for Gen 2 trawlers, but the trawler house / greeble fitting has not yet been adapted to the new hull family.
- Source study retained externally as `ahab-steam-T136-frozen-study.zip`; key manifest and validation copied below.

## 0.6.45 interim renderer repair

The conventional frozen meshes use positive transverse coordinates and per-heading scales, unlike the legacy fishing meshes. The renderer now uses the frozen hull ray hits, preserving accepted hull/deck indices while depth-compositing the existing fishing parts. Interim support fit only: lower the part base to the actual deck and reduce accommodation widths to the available beam. Optional semantic hints no longer replace the accepted hull paint; grey deck selection intentionally remaps timber indices. The larger hulls are present in the vocabulary but have no family assignments. T140 has no shared auto archetype.

## 0.6.55 architecture integration

The interim accommodation has been superseded for normal generation by [Gen 2 steam working craft](../gen2-steam-working/README.md). T147 is now enabled for G2 Deck cargo only; T148 remains reserved. T140 remains explicit-only. The frozen hull bytes have not changed.
