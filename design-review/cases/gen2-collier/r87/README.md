# 0.6.87 — Approved linked R20 allocation

Scope: seven reviewed R20 Gen 2 collier layouts, no R19 donor or 44/64 changes. The mast mode selects a working strip before the shared longitudinal solver allocates equal holds and the bridge island. The island's complete attachment subtree moves; the deck transition is graph-owned. The aft machinery remains fixed. Normal generation has no historical placement toggle.

The supplied approved representative sheet is retained here. Independent native indexed comparisons against that handover passed 56/56 (all eight headings for seven layouts); 120 sampled geometry rows match exactly. `tests/fixtures/collier-balanced-0687.json` retains fixed indexed hashes, palette/size/transparency and geometry from the supplied targets. `collier-reference-0686.json` and `collier-study-controls-0686.json` are historical recipe controls captured from the unchanged 0.6.86 archive, not the current generator. No old expected pixel hashes were regenerated.

Production constraints live in `house_design/collier_linked.py`; the only linked allocator is `cargo_space.plan_linked_run`. Matching physical clearances retain their authored station representation to avoid ULP-induced raster changes. Render-local resolution is idempotent and uses the existing derived profile materialiser, without changing frozen assets or adding a persistent cache. Historical study replay requires the unmodified 0.6.86 source.

The manifest now identifies the frozen source, resolved profile and derived asset directory for each R20 candidate. The HTTP fixture generates four and eight 96 A candidates, exports one zero-delta and one derived recipe, and checks all eight indexed sprites against independent replay. This is not a browser interaction or full-range performance benchmark.

The architecture audit resolves derived profiles before collecting deck evidence; 636 recipes completed (462 measured, 174 unchecked); 1,990 measured and 1,492 unchecked support relationships. The scoped quality sweep has 144 passes and 40 unchecked findings; no suppressed or blocked findings. This is not fleet-wide precept compliance.
