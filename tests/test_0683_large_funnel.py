"""Owner-approved large funnel setback and first-storey support trim."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src.composer import generate,HULLS,hull_input
from src.render_variants import design
from src.vessels import gen4_cargo
from src.house_design.support_geometry import part_contact
from src.house_design.funnel_placement import supported_lower_front
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

class LargeFunnel(unittest.TestCase):
    def test_trim(self):
        self.assertEqual(supported_lower_front(10.,11.,12.),11.)
        self.assertEqual(supported_lower_front(10.,12.,11.),11.)
        self.assertEqual(supported_lower_front(10.,12.,9.),10.)
        with self.assertRaises(ValueError):supported_lower_front(11.,10.,12.)
    @patch.object(gen4_cargo,'massing',gen4_cargo.reference_massing)
    def test_approved_rasters(self):
        refs=json.loads((Path(__file__).with_name('fixtures')/'funnel-setback-0683-approved.json').read_text())
        for key,expected in refs.items():
            f,n,i=key.split('-')
            with self.subTest(case=key),tempfile.TemporaryDirectory() as d:
                r=overlay_options(generate(4,f,int(n),'auto',19,int(i),1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                assert_headings(self, go(r,Path(d),False), expected, key)
    @patch.object(gen4_cargo,'massing',gen4_cargo.reference_massing)
    def test_geometry_and_cargo(self):
        for f in ('gcv','bulker'):
            for n in (44,64,80,96,112,128):
                for seed in (19,23,1,99):
                    for i,strength in [(i,1) for i in range(9)]+[(0,0)]:
                        r=generate(4,f,n,'auto',seed,i,strength)
                        with patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',2.):ref=generate(4,f,n,'auto',seed,i,strength)
                        s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                        ps=design(s,r);p={x['name']:x for x in ps};stack=p['funnel-exhaust'];x,_,_,rad,_=stack['cylinder'];owner=next(node['on'] for node in r['house_graph']['nodes'] if node['role']=='funnel')
                        self.assertGreaterEqual(p[owner]['box'][1]-x-rad,(3 if n>=80 else 2)-1e-7)
                        self.assertGreaterEqual(x-rad-p['wheelhouse']['box'][1],.4-1e-7)
                        self.assertAlmostEqual(part_contact(p[owner],stack).coverage,1.)
                        if n>=80:self.assertAlmostEqual(part_contact(p['poop-accommodation'],p['upper-accommodation']).coverage,1.)
                        self.assertGreaterEqual(r['cargo_envelope']['end'],ref['cargo_envelope']['end']-1e-7)
                        if n<=64:self.assertEqual(r,ref)
                        r['overlays']=dict(hatches=True,gear=True,masts=True)
                        for hs in (0,1,37,93):self.assertTrue(gen4_cargo.equipment(s,dict(r,hatch_seed=hs),ps)['hatches'])
