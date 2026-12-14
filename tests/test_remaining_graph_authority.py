"""The final existing graph-backed paths resolve geometry, not snapshots."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from src.composer import HULLS, generate, hull_input
from src.house_design.resolved import recipe_graph_parts
from src.render_variants import design, task
from src import deck_gear


def eligible(h, f):
    g, n = h['generation'], h['length_px']
    return (g == 4 and f in ('gcv', 'bulker') or g == 3 and f == 'mail'
            or g == 2 and f == 'packet' and n <= 64)


class RemainingGraphAuthority(unittest.TestCase):
    def test_all_hulls_and_variants(self):
        for h in HULLS:
            for f in h['families']:
                if not eligible(h, f):
                    continue
                for seed, ordinal, strength in ((19,0,0),(19,0,1),(23,1,1),(1,2,1)):
                    with self.subTest(hull=h['id'], family=f, ordinal=ordinal, strength=strength):
                        r = generate(h['generation'], f, h['length_px'], h['id'], seed, ordinal, strength)
                        self.assertEqual(r['geometry_source'], 'house_graph')
                        expected = r.pop('preview_parts')
                        self.assertEqual(design(None, r), expected)
                        self.assertEqual(json.loads(json.dumps(design(None, json.loads(json.dumps(r))))), json.loads(json.dumps(expected)))
                        r['preview_parts'] = []
                        self.assertEqual(recipe_graph_parts(r), expected)

    def test_bridge_wing_policy(self):
        r = generate(4, 'gcv', 96, 'auto', 19, 0, 1)
        base = design(None, r)
        node = next(n for n in r['house_graph']['nodes'] if n['role'] == 'bridge')
        wing = next(p for p in base if p['name'] == 'wheelhouse')
        self.assertEqual(node['bridge_wing_bounds'], [.07,.93])
        del node['bridge_wing_bounds']
        core = next(p for p in design(None,r) if p['name'] == 'wheelhouse')
        self.assertGreater(core['box'][2], wing['box'][2])
        self.assertLess(core['box'][3], wing['box'][3])
        self.assertEqual(core['ch'], wing['ch'])
        for bounds in ([.07,.92], [-.1,1.1], [.49,.51], [float('nan'),.93]):
            node['bridge_wing_bounds'] = bounds
            with self.assertRaises(ValueError):
                design(None,r)

    def test_native_render_and_mast_attachment(self):
        for g,f,n in ((4,'gcv',96),(3,'mail',96),(2,'packet',64)):
            with self.subTest(g=g,f=f,n=n):
                r=generate(g,f,n,'auto',19,0,1)
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                r.update(overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic')
                edited=deepcopy(r)
                nodes=edited['house_graph']['nodes']
                if edited['house_graph']['kind']=='parametric-house':
                    node=next(q for q in nodes if q['role']=='funnel');node['height']+=2
                else:
                    node=next(q for q in nodes if q['id'].startswith('funnel') and 'cylinder' in q['part']);node['part']['cylinder'][4]+=2
                no_snapshot=deepcopy(r); del no_snapshot['preview_parts']
                with TemporaryDirectory() as tmp:
                    def render(recipe,label):
                        root=Path(tmp)/label
                        record=task((s,idx,[recipe],['SW'],root))['records'][0]
                        with Image.open(root/record['pixel_hint_applied']) as im:
                            return np.array(im)
                    baseline=render(r,'baseline')
                    np.testing.assert_array_equal(baseline,render(no_snapshot,'no-snapshot'))
                    self.assertFalse(np.array_equal(baseline,render(edited,'edited')))
                self.assertEqual(deck_gear.make(s,r,design(s,r)), deck_gear.make(s,no_snapshot,design(s,no_snapshot)))
                # A graph-only helm height change must carry its roof mast.
                raised=deepcopy(r)
                nodes=raised['house_graph']['nodes']
                if raised['house_graph']['kind']=='parametric-house':
                    next(q for q in nodes if q['role']=='bridge')['height']+=1
                else:
                    from src.house_design.resolved import parts_for_role
                    part=parts_for_role(r,design(s,r),'wheelhouse')[0]
                    node=next(q for q in nodes if q['id']==part['name'])
                    node['part']['box'][5]+=1
                before=deck_gear.make(s,r,design(s,r))['mast_lines']
                after=deck_gear.make(s,raised,design(s,raised))['mast_lines']
                self.assertTrue(before)
                self.assertEqual(len(before),len(after))
                # Gen4 has a fixed foremast before the attached roof mast.
                k=1 if g==4 else 0
                self.assertAlmostEqual(after[k][0][2]-before[k][0][2],1)

