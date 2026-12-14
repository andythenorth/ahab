"""Approved 2-unit setback, physical support and original indexed rasters."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from src.composer import generate,HULLS,hull_input
from src.render_variants import design
from src.vessels import gen4_cargo
from src.house_design.support_geometry import part_contact
from src.house_design.funnel_placement import plan_aft_clearance
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

class FunnelSetback(unittest.TestCase):
    def test_shared_planner(self):
        # A 2-unit diameter in a 2.3-unit authored span has a 0.4-unit
        # physical aft gap, not the 0.25-unit nominal graph margin.
        delta,helm=plan_aft_clearance((39.45,41.75),2.,42.,37.,target=2.)
        self.assertAlmostEqual(delta,1.6);self.assertAlmostEqual(helm,0.)
        delta,helm=plan_aft_clearance((39.45,41.75),2.,42.,39.05,target=2.)
        self.assertAlmostEqual(delta,1.6);self.assertAlmostEqual(helm,1.6)
        self.assertEqual(plan_aft_clearance((35.,38.),2.,42.,33.,target=2.),(0.,0.))
        for target in (-1.,float('nan')):
            with self.assertRaises(ValueError):plan_aft_clearance((39.45,41.75),2.,42.,37.,target=target)

    def test_strength_zero_geometry(self):
        for f in ('gcv','bulker'):
            for n in (44,64,80,96,112,128):
                r=generate(4,f,n,'auto',19,0,0)
                s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                ps=design(s,r);p={x['name']:x for x in ps};x,_,_,rad,_=p['funnel-exhaust']['cylinder'];owner=next(node['on'] for node in r['house_graph']['nodes'] if node['role']=='funnel')
                self.assertGreaterEqual(p[owner]['box'][1]-x-rad,2.-1e-7)
                r['overlays']=dict(hatches=True,gear=True,masts=True)
                self.assertTrue(gen4_cargo.equipment(s,r,ps)['hatches'])

    def test_approved_rasters(self):
        refs=json.loads((Path(__file__).with_name('fixtures')/'funnel-setback-0682-approved.json').read_text())
        for key,expected in refs.items():
            f,n,i=key.split('-')
            with self.subTest(case=key),tempfile.TemporaryDirectory() as d,patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',2.):
                r=overlay_options(generate(4,f,int(n),'auto',19,int(i),1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                assert_headings(self, go(r,Path(d),False), expected, key)
    def test_seeded_geometry(self):
        for f in ('gcv','bulker'):
            for n in (44,64,80,96,112,128):
                for seed in (19,23,1,99):
                    for i in range(9):
                        r=generate(4,f,n,'auto',seed,i,1)
                        s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                        parts=design(s,r);by_name={p['name']:p for p in parts}
                        stack=next(x for x in r['house_graph']['nodes'] if x['role']=='funnel')
                        fn=by_name['funnel-exhaust'];support=by_name[stack['on']];bridge=by_name['wheelhouse']
                        x,_,_,radius,_=fn['cylinder'];self.assertGreaterEqual(support['box'][1]-x-radius,2-1e-7)
                        self.assertGreaterEqual(x-radius-bridge['box'][1],.4-1e-7)
                        contact=part_contact(support,fn);self.assertAlmostEqual(contact.offset,-.08);self.assertAlmostEqual(contact.coverage,1)
                        r['overlays']=dict(hatches=True,gear=True,masts=True)
                        for hs in (0,1,37,93):
                            r['hatch_seed']=hs;self.assertTrue(gen4_cargo.equipment(s,r,parts)['hatches'])
