# 0.5.1 verification

All tests below passed in the build environment. Symmetry is measured in canonical geometry, not shaded pixels. The conventional-ship assembly checks are sampled, not exhaustive over seeds. No in-game validation.

## Symmetry regression

```text
{'asset hashes': 1294, 'hull meshes': 116, 'ship assemblies': 582, 'hover recipes': 1536, 'hover geometry assemblies': 48, 'forced asymmetry negative tests': 4}
Architectures: [('hover-freight', 'covered freight'), ('hover-freight', 'flatdeck carrier'), ('hover-freight', 'side machinery platform'), ('hover-pax', 'integrated saloon'), ('hover-pax', 'raised cockpit'), ('hover-pax', 'split saloon'), ('hover-pax', 'vehicle ferry'), ('hover-utility', 'aft working deck'), ('hover-utility', 'central cabin'), ('hover-utility', 'forward working deck')]
PASS
```

## Review renders

```text
PASS 54
112 complete 8
64 complete 8
64 complete 8
64 complete 8
112 complete 8
112 complete 8
PASS 16 quad and 48 barge heading renders
```

## API regression

```text
PASS full range hover-pax
PASS full range hover-utility
PASS full range hover-freight
PASS inspect, window reroll, fixed hull reroll, wide export
PASS conventional freight regression
```

Frozen assets: 1,276 unchanged asset checksums; 18 inland accommodation JSON files intentionally updated to centre exhausts. All 116 hull meshes are unchanged. Earlier versioned review directories are historical.
