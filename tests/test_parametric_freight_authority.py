"""Gen 3 freight production uses the already-authored parametric graph."""
import copy,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.render_variants import design, task

class ParametricFreightAuthority(unittest.TestCase):
    def test_all_migrated_catalogue_cases(self):
        cases=sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families'] if h['generation']==3 and f in ('gcv','bulker','packet','tanker')})
        self.assertTrue(cases)
        for g,f,n in cases:
            for strength,seed,ordinal in ((0,19,0),(1,19,0),(1,23,1)):
                with self.subTest(f=f,n=n,seed=seed,strength=strength):
                    r=generate(g,f,n,'auto',seed,ordinal,strength)
                    self.assertEqual(r['geometry_source'],'house_graph')
                    self.assertEqual(r['house_graph']['kind'],'parametric-house')
                    expected=r.pop('preview_parts')
                    self.assertEqual(expected,design(None,r))
                    self.assertEqual(json.loads(json.dumps(expected)),json.loads(json.dumps(design(None,json.loads(json.dumps(r))))))
                    invalid=copy.deepcopy(r);invalid['house_graph']['nodes'][0]['width']=-1
                    with self.assertRaises(ValueError):design(None,invalid)
    def test_graph_drives_native_render(self):
        r=generate(3,'gcv',96,'auto',19,0,1)
        h=next(h for h in HULLS if h['id']==r['hull_id']);s,idx=hull_input(h)
        r.update(overlays=dict(hatches=False,gear=False,masts=False),pixel_hints='semantic')
        edited=copy.deepcopy(r);bridge=next(q for q in edited['house_graph']['nodes'] if q['role']=='bridge');bridge['height']+=1.5
        self.assertEqual(edited['preview_parts'],r['preview_parts'])
        self.assertNotEqual(design(s,r),design(s,edited))
        without=copy.deepcopy(r);del without['preview_parts']
        with TemporaryDirectory() as tmp:
            def render(recipe,label):
                root=Path(tmp)/label;rec=task((s,idx,[recipe],['SW'],root))['records'][0]
                with Image.open(root/rec['pixel_hint_applied']) as im:return np.array(im)
            baseline=render(r,'base');np.testing.assert_array_equal(baseline,render(without,'no-snapshot'))
            self.assertFalse(np.array_equal(baseline,render(edited,'edited')))
