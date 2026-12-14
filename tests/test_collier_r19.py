"""Reviewed collier geometry, production routing and indexed raster regression."""
from tests.raster_reference import assert_raster, assert_headings
import copy,hashlib,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.house_design.collier_donors import donor_arrangements

from src.house_design.collier_g2 import check,holds
from src.house_design.resolved import build_resolved_parts
from src import deck_gear
from src.render_variants import task,DIRS
SIZES=(80,96,112,128)
from src.house_design.material_profiles import historical_funnel_livery

class ReviewedColliers(unittest.TestCase):
    def test_geometry_and_equipment(self):
        for n in SIZES:
            variants=donor_arrangements(n);seen=set()
            for i in range(len(variants)):
                r=generate(2,'bulker',n,f'collier-g2-{n}-r19',42,i)
                self.assertEqual(r,generate(2,'bulker',n,f'collier-g2-{n}-r19',42,i));seen.add(r['reviewed_arrangement'])
                self.assertEqual(r['hull_id'],f'collier-g2-{n}-r19')
                s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                self.assertTrue(check(s,r));self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
                hs=holds(s,r);self.assertEqual(len(hs),3);self.assertEqual(len({round(b-a,7) for a,b,_,_ in hs}),1)
                e=deck_gear.make(s,r,r['preview_parts']);self.assertEqual(len(e['hatches']),15);self.assertEqual(e['r19']['colour'],150)
                for layer,keys in [('hatches',('hatches',)),('gear',('gear_solids','gear_lines')),('masts',('mast_solids','mast_lines'))]:
                    a=copy.deepcopy(r);a['overlays'][layer]=False;g=deck_gear.make(s,a,a['preview_parts'])
                    for k in ('hatches','gear_solids','gear_lines','mast_solids','mast_lines'):
                        self.assertEqual(g[k],[] if k in keys else e[k])
            self.assertEqual(len(seen),len(variants))
    @historical_funnel_livery()
    def test_reference_pixels(self):
        ref={(r['size'],r['heading']):r['sha256'] for r in json.loads((Path(__file__).parent/'fixtures/collier-r19-e4.json').read_text())}
        for n in SIZES:
            with self.subTest(size=n),TemporaryDirectory() as d:
                r=generate(2,'bulker',n,f'collier-g2-{n}-r19',0,0,0);s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                result=task((s,idx,[r],DIRS,d))
                for rec in result['records']:
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:assert_raster(self,im,ref[n,rec['heading']],[n,rec['heading']])
