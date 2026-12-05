"""Gen 3 aft-only motor freight and retired deck-cargo hulls."""
import unittest, json
from unittest.mock import patch
from src.house_design import freight
from pathlib import Path
from src.composer import HULLS,SIZES,compatible,generate
from src.paths import APP_ROOT as ROOT
from src.vessels import deck_cargo,deck_cargo_geometry

class MotorFreight024(unittest.TestCase):
    def test_seeded_shared_houses(self):
        # Verify each frozen hull once; the recipe tests do not mutate it.
        original=freight.hull_input
        cache={}
        def cached(h):
            if h['id'] not in cache: cache[h['id']]=original(h)
            return cache[h['id']]
        with patch.object(freight,'hull_input',cached):
            self.check_shared_houses()
    def check_shared_houses(self):
        for n in SIZES:
            unique=set()
            for seed in (0,17,53,1024):
                for ordinal in range(4):
                    r=generate(3,'gcv',n,'auto',seed,ordinal)
                    p=r['preview_parts']; graph=r['house_graph']; nodes=graph['nodes']
                    self.assertEqual(r['primitive_ids']['plan'],'aft')
                    self.assertGreater(nodes[0]['span'][0],n*.55)
                    self.assertNotIn(r['primitive_ids']['envelope'],('extended',))
                    self.assertNotEqual(r['primitive_ids']['bridge'],'inset')
                    tiers=r['primitive_ids']['storeys']
                    self.assertEqual(tiers, len([x for x in nodes if x['role']!='funnel']))
                    if n>=96:self.assertEqual(tiers,3)
                    if n<=64:self.assertEqual(tiers,2)
                    bridge=next(q for q in p if q['name']=='wheelhouse')
                    stack=next(q['cylinder'] for q in p if 'cylinder' in q)
                    self.assertGreaterEqual(stack[0]-stack[3],bridge['box'][1])
                    for f in ('bulker','tanker'):
                        other=generate(3,f,n,r['hull_id'],seed,ordinal)
                        self.assertEqual(other['preview_parts'],p)
                    unique.add(json.dumps(p,sort_keys=True))
            self.assertGreater(len(unique),8)
    def test_retired_hulls(self):
        retired={'deck-cargo-g3-96-deck-carrier','deck-cargo-g4-112-module'}
        self.assertFalse(retired & {h['id'] for h in HULLS})
        for h in retired:
            self.assertFalse((ROOT/'vocabulary/hulls'/h).exists())
            self.assertNotIn(h,(ROOT/'ui/hulls.html').read_text())
        self.assertEqual([h['id'] for h in compatible(3,'deck-cargo',96)],['deck-cargo-g3-96-offshore'])
        self.assertEqual([h['id'] for h in compatible(4,'deck-cargo',112)],['deck-cargo-g4-112-offshore-service'])
        labels=json.loads((ROOT/'vocabulary/deck-cargo.json').read_text())['labels']
        self.assertEqual(set(labels),set(deck_cargo.LABELS))
        self.assertEqual(set(labels),{r['id'] for r in deck_cargo_geometry.RECIPES})
