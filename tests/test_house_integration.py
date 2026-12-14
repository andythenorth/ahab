"""Production routes for the reviewed house design studies."""
from tests.raster_reference import assert_raster, assert_headings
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

from src.house_design.material_profiles import historical_funnel_livery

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
        refs=json.loads((FIXTURES/'gen3-ferry-0686-graphs.json').read_text())
        keys=lambda row:(row['family'],row['size'],row['seed'])
        by_key={keys(row):row['graph'] for row in refs}
        self.assertEqual(len(refs),len(by_key))
        self.assertEqual(set(by_key),{keys(row) for row in rows})
        for row in rows:
            with self.subTest(row=row):
                r=generate(3,row['family'],row['size'],'auto',row['seed'],0)
                g=r['house_graph'].copy();g.pop('candidate')
                # Independent pre-consolidation reference: preserve all graph
                # fields (including authored roles and storeys) without tolerance.
                self.assertEqual(g,by_key[keys(row)])
                # Keep the original exact hashes where they remain reproducible.
                # The 12 passenger rows use the full 0.6.86 reference instead;
                # their earlier hashes are retained as historical provenance.
                g['nodes']=[q.copy() for q in g['nodes']]
                for q in g['nodes']:
                    # New authored metadata is tested separately; retain the old geometry hash.
                    self.assertIn('semantic_role',q)
                    q.pop('semantic_role')
                    q.pop('storeys',None)
                    if q['id']=='vehicle-roof':
                        self.assertEqual(q.pop('also_on'), ['vehicle-side-starboard']+(['vehicle-forward-bulkhead'] if row['family']=='roro' else []))
                    else:
                        self.assertNotIn('also_on',q)
                if row['family']!='pax':
                    self.assertEqual(sha(json.dumps(g,sort_keys=True,separators=(',',':')).encode()),row['graph'])
    @historical_funnel_livery()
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
                        with Image.open(Path(d)/rec[key]) as im:assert_raster(self,im,row[mode][rec['heading']],[f,n,seed,mode,rec['heading']])
