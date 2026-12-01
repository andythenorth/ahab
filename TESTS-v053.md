# 0.5.3 — freight quad arrangement study

- Smoke check: generated deterministic auto-hull freight candidates across all six lengths; 96/112/128 px freight generation was exercised through 120 candidate ordinals with no generation exceptions after adding the new layouts.
- Verified the two new freight quad arrangements appear at all three quad-capable freight sizes: **side wheelhouses** and **elevated aft bridge**.
- Rendered six representative candidates (2 layouts × 3 sizes), all eight headings, with hatch proxy enabled. Outputs saved in `review/v053/` and mirrored to `review/v05/hover-freight-new-layouts-1x.png`.
- Ran `python test_http_v05.py` successfully: hover passenger, utility and freight full-range generation passed; inspect, reroll and export checks passed; one conventional freight regression also passed.
- Frozen hover hull assets were not rebuilt or altered. Passenger quad selection and utility family layouts were left structurally unchanged.
- Not rerun here: the broader historical `test_quad_working.py` review sheet generation, and no in-game validation or naval-architecture validation.
