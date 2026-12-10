# Gen 2 mail: geared packet lineage (0.6.42)

Normal Gen 2 Mail generation now offers both the retained F/G/I/J passenger-mail lineage and M11–M22 geared packet lineage. Native G-based 44/64px hulls retain separate study rails; 80–128px use frozen R99-derived tangent hulls with a 1.35px minimum rail extension. The shared passenger hulls and R99 freight hulls are unchanged.

Mixed auto/continuous uses three packet choices and one passenger-mail choice per four candidates. One arrangement uses size-specific packet references. Select Passenger-mail lineage or Geared mail packet archetype to restrict generation. M11–M20 are available at all sizes; M21–M22 at 80–128px. Each template has resolved accommodation, holds and gear. Paint (white or hull-coloured bulwarks) and C1/C2 glazing are independent seeded choices. Equipment toggles retain placements; reroll the complete arrangement for different equipment. Signal masts are independent of geared masts.

## Evidence and reproduction

- The comparison sheets retain the relevant hull, massing and end-structure studies. Original full study archives are separate, not duplicated here.
- Historical study generators in `reproduction/` are retained as source references, not production dependencies. M6–M10 contained rejected candidates and is not directly admitted to production.
- Production recipes and equipment are checksummed in `vocabulary/hulls/mail-g2-*-packet/arrangements.json`. `tools/freeze_gen2_mail.py` imports the original M11–M22 study outputs; it needs the original external study folders.
- `python -m tools.validate_gen2_mail runs/mail-review` renders all 68 forms in all eight headings and validates export rows. Add `--sample` for three per size.
- `python -m unittest tests.test_gen2_mail_packet` checks catalogue, deterministic selection, graph, static equipment geometry and toggles.

## Limitations

68 discrete, validated arrangements, not a free Cartesian product of house/hold/end structure primitives. The larger tangent bulwark mesh is manifold; enclosed poop walls are separate solids and are not themselves tangent. Lifeboats and ventilators remain proxy meshes. Static gear tests are not dynamic crane operating sweeps. White paint on tangent hulls is a semantic pixel hint, so it is visible in the production hinted render. Small-hull separate rails use their own face colour.
