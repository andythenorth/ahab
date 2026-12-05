"""Shared motor-tanker architecture and retirement of the low deck lighter."""
import json
from pathlib import Path
import unittest
from src.composer import HULLS, SIZES, compatible, generate, hull_input
from src.deck_gear import make
from src.render_variants import mesh
from src.paths import APP_ROOT as ROOT
from src.vessels import deck_cargo, deck_cargo_geometry

class Cargo023(unittest.TestCase):
    def test_shared_houses_and_tanker_equipment(self):
        for length in SIZES:
            ids = lambda f: {h['id'] for h in compatible(3,f,length)}
            self.assertEqual(ids('tanker'), ids('bulker'))
            self.assertEqual(ids('tanker'), ids('gcv'))
            for seed in (0,19,1024,2026):
                for ordinal in range(4):
                    for strength in (0,1):
                        t=generate(3,'tanker',length,'auto',seed,ordinal,strength)
                        b=generate(3,'bulker',length,t['hull_id'],seed,ordinal,strength)
                        self.assertEqual(t['preview_parts'],b['preview_parts'])
                        self.assertEqual(t['primitive_ids'],b['primitive_ids'])
                        self.assertEqual(t['family'],'tanker')
                        mesh(t['preview_parts'],1)
                        spec,_=hull_input(next(h for h in HULLS if h['id']==t['hull_id']))
                        t['overlays']=dict(hatches=True,gear=True)
                        gear=make(spec,t,t['preview_parts'])
                        self.assertTrue(all(p['name'].startswith('tank-access') for p in gear['hatches']))
    def test_lighter_removed(self):
        retired='deck-cargo-g3-80-deck-lighter'
        self.assertNotIn(retired,{h['id'] for h in HULLS})
        self.assertFalse((ROOT/'vocabulary/hulls'/retired).exists())
        self.assertEqual({h['id'] for h in compatible(3,'deck-cargo',80)}, {'deck-cargo-g3-80-northsea'})
        for seed in range(20):
            self.assertEqual(generate(3,'deck-cargo',80,'auto',seed,0)['architecture'],'North Sea supply vessel')
        with self.assertRaises(ValueError):
            generate(3,'deck-cargo',80,retired,19,0)
        j=json.loads((ROOT/'vocabulary/deck-cargo.json').read_text())
        self.assertEqual(deck_cargo.LABELS,j['labels'])
        self.assertEqual({r['id'] for r in deck_cargo_geometry.RECIPES},set(j['labels']))
        self.assertNotIn(retired,(ROOT/'ui/hulls.html').read_text())
