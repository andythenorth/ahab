"""Production routes for the reviewed house design studies."""
import hashlib, json, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import numpy as np
from src.composer import generate, compatible, hull_input
from src.render_variants import task
from src.house_design import build_parts
from src.house_design.resolved import build_resolved_parts

SIZES=(44,64,80,96,112,128)
FIXTURES=Path(__file__).with_name('fixtures')

def sha(value):return hashlib.sha256(value).hexdigest()

class HouseGeneration(unittest.TestCase):
    def test_routes_and_seed_reproduction(self):
        for g,f in [(g,f) for g in (2,3) for f in ('gcv','bulker','packet','mail','pax')]+[(3,'roro'),(3,'bidi'),(4,'gcv'),(4,'bulker')]:
            for n in SIZES:
                with self.subTest(g=g,f=f,n=n):
                    r=generate(g,f,n,'auto',42,0)
                    self.assertIn('house_graph',r)
                    self.assertEqual(r,generate(g,f,n,'auto',42,0))
                    if r['house_graph'].get('kind')=='resolved-house':
                        self.assertEqual(r['preview_parts'],build_resolved_parts(r['house_graph']))
                    elif g!=4:
                        s,_=hull_input(next(h for h in compatible(g,f,n) if h['id']==r['hull_id']))
                        self.assertEqual(r['preview_parts'],build_parts(s,r['house_graph']))
    def test_reviewed_ferry_graphs(self):
        rows=json.loads((FIXTURES/'gen3-ferry-rounds-4-5.json').read_text())
        for row in rows:
            with self.subTest(row=row):
                r=generate(3,row['family'],row['size'],'auto',row['seed'],0)
                g=r['house_graph'].copy();g.pop('candidate')
                self.assertEqual(sha(json.dumps(g,sort_keys=True,separators=(',',':')).encode()),row['graph'])
    def test_reviewed_ferry_pixels(self):
        rows=json.loads((FIXTURES/'gen3-ferry-rounds-4-5.json').read_text())
        for row in [next(x for x in rows if x['family']==f and x['size']==n) for f,n in [('pax',112),('roro',96),('bidi',64)]]:
            with self.subTest(row=row),TemporaryDirectory() as d:
                f,n,seed=row['family'],row['size'],row['seed'];r=generate(3,f,n,'auto',seed,0)
                r.update(pixel_hints='semantic',deck_colour='grey',overlays=dict(hatches=False,gear=False,masts=False))
                s,idx=hull_input(next(h for h in compatible(3,f,n) if h['id']==r['hull_id']))
                result=task((s,idx,[r],['SW','S'],d))
                for rec in result['records']:
                    for mode,key in [('base','file'),('hint','pixel_hint_applied')]:
                        self.assertEqual(sha(np.asarray(Image.open(Path(d)/rec[key])).tobytes()),row[mode][rec['heading']])
