"""Reviewed Gen 2 freight graphs, not derived preview snapshots, supply meshes."""
import copy, json, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from src.composer import generate, HULLS, hull_input
from src.render_variants import design, task
from src import deck_gear
from PIL import Image
import numpy as np

class SteamFreightGraphAuthority(unittest.TestCase):
    def test_graph_equivalence(self):
        for g,f,n in sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families'] if h['generation']==2 and f in ('gcv','bulker','tanker')}):
            for seed,ordinal,strength in ((19,0,0),(19,0,1),(23,1,1),(1,2,1)):
                with self.subTest(f=f,n=n,seed=seed,strength=strength):
                    r=generate(g,f,n,'auto',seed,ordinal,strength)
                    self.assertEqual(r['geometry_source'],'house_graph')
                    h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                    legacy=r['preview_parts'];self.assertEqual(legacy,design(s,r))
                    r['overlays']=dict(hatches=True,gear=True,masts=True)
                    expected=deck_gear.make(s,r,legacy)
                    del r['preview_parts']
                    self.assertEqual(legacy,design(s,r))
                    self.assertEqual(expected,deck_gear.make(s,r,design(s,r)))
                    serialized=json.loads(json.dumps(r));self.assertEqual(json.loads(json.dumps(legacy)),design(s,serialized))
    def test_actual_renderer_consumes_graph(self):
        for family in ('gcv','bulker','tanker'):
            with self.subTest(family=family),TemporaryDirectory() as d:
                r=generate(2,family,96,'auto',19,0,1)
                h=next(h for h in HULLS if h['id']==r['hull_id']);s,idx=hull_input(h)
                r.update(overlays=dict(hatches=False,gear=False,masts=False),pixel_hints='semantic')
                edited=copy.deepcopy(r)
                stack=next(q['part'] for q in edited['house_graph']['nodes'] if q['part']['name'].startswith('funnel') and 'cylinder' in q['part'])
                stack['cylinder'][4]+=2
                self.assertEqual(edited['preview_parts'],r['preview_parts'])
                def render(recipe,label):
                    root=Path(d)/label;rec=task((s,idx,[recipe],['SW'],root))['records'][0]
                    with Image.open(root/rec['pixel_hint_applied']) as im:return np.array(im)
                baseline=render(r,'base');no_snapshot=copy.deepcopy(r);del no_snapshot['preview_parts']
                np.testing.assert_array_equal(baseline,render(no_snapshot,'no-snapshot'))
                self.assertFalse(np.array_equal(baseline,render(edited,'edited')))
