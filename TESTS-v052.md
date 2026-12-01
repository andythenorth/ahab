# 0.5.2 — working quad verification

- `python test_quad_working.py`: 9,216 deterministic recipes, 817 utility/freight quad recipes, one deliberate collision rejected. All sampled recipes passed canonical bilateral symmetry and working quad plan-envelope clearance validation. All six working layouts were represented at 96, 112 and 128 px.
- 18 compiled quad assemblies passed vertex symmetry and actual component AABB separation in plan view; 144 heading renders passed row bounds and exact indexed overlay reconstruction assertions. Review sheets and candidate records in `review/v052/`.
- Compared 2,304 passenger recipes against the original 0.5.1 module (32 seeds × 6 ordinals × 12 bases): identical.
- Live local HTTP server: generated one quad freight and one quad utility candidate on the 96 px platform through `/api/generate`, all eight headings. Overlay reconstruction passed; both review URLs returned successfully.
- No base/hull assets, shaders, or conventional ship composer modified. 80 px quads excluded. Quad choices at 96–128 px require beam >=37 and the existing fan diameter rules. Narrower bases still use twin machinery. Selection is seeded, not an explicit quad toggle.
- Clearance is conservative plan-view separation against complete fan envelopes, including the compressed heading scales. It is not exhaustive structural/engineering validation, nor a full collision audit for nonquad vessels. Large platforms remain elongated and broadside fans remain simplified. Wide sheets remain incompatible with the standard Sam template. No interactive browser or in-game test.
