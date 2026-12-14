"""Contract tests for opt-in design work; no production fixture replacements."""
import unittest
import numpy as np
from shapely.geometry import Polygon
from src.hull_study import PRESETS, build, probe, EPS, renderer_parts
from src.component_geometry import box_plan
from src.render_variants import mesh

class HullStudy(unittest.TestCase):
    def test_all_donors_have_evidenced_landings(self):
        for preset in PRESETS:
            with self.subTest(preset=preset):
                c=build(preset);ps,ev=probe(c);a,b,l,r,z,_=ps[0]['box'];d=c.deck()
                self.assertGreaterEqual(ev['coverage'],1-EPS)
                self.assertEqual(ev['offset'],0.)
                self.assertAlmostEqual(d.height_at((a+b)/2),z,places=6)
                self.assertGreaterEqual(d.usable_width((a+b)/2,z)+EPS,r-l)
                self.assertTrue(np.isfinite(mesh(ps,1).vertices).all())

    def test_invalid_options_rejected(self):
        for p,par in [('barge',{'bow_rake_ratio':.03}),('trawler',{'beam_scale':0}),
                      ('deck-cargo',{'rail_delta':float('nan')}),('raised-ends',{'poop_lift':1.25}),
                      ('collier',{'transition_delta':True})]:
            with self.subTest(p=p,par=par), self.assertRaises(ValueError):build(p,par)

    def test_width_fit_is_explicit(self):
        c=build('barge',{'beam_scale':.9});d=c.deck()
        with self.assertRaises(ValueError):d.place_box('test',54,67,12,3.5,margin=1)
        p,ev=d.place_box('test',54,67,12,3.5,margin=1,min_width=8)
        self.assertLess(ev['actual_width'],12);self.assertGreater(ev['actual_width'],8)
        self.assertEqual(p['box'][:2],[54,67]);self.assertGreaterEqual(ev['coverage'],1-EPS)
        with self.assertRaises(ValueError):d.place_box('test',54,67,12,3.5,margin=-1)

    def test_tapered_plan_retains_room_and_contact(self):
        d=build('barge').deck()
        p,ev=d.place_box('rect',70,77,12,3.5,margin=1,min_width=4)
        q,t=d.place_tapered('tapered',70,77,12,3.5,margin=1,min_width=4)
        self.assertGreater(Polygon(box_plan(q)).area,Polygon(box_plan(p)).area)
        self.assertEqual(q['box'][:2],[70,77]);self.assertGreaterEqual(t['coverage'],1-EPS)
        self.assertTrue(np.isfinite(mesh([q],1).vertices).all())

    def test_step_crossing_rejected(self):
        c=build('collier');d=c.deck()
        with self.assertRaises(ValueError):d.place_box('straddler',32,42,5,3,margin=.1)
        with self.assertRaises(ValueError):d.place_tapered('straddler',32,42,5,3,margin=.1,min_width=2)
        q=build('collier',{'transition_delta':4})
        self.assertEqual(q.profile['profile_z'],c.profile['profile_z'])
        self.assertAlmostEqual(q.profile['profile_x'][3]-c.profile['profile_x'][3],4.)

    def test_native_forecastle_and_raised_end_track_height(self):
        base=build('deck-cargo');low=build('deck-cargo',{'fore_h_delta':-1,'fore_end_delta':-4})
        self.assertAlmostEqual(probe(base)[1]['level']-probe(low)[1]['level'],1.)
        self.assertIsNone(base.deck().height_at(-1))
        lower=build('raised-ends');higher=build('raised-ends',{'bow_lift':1,'poop_lift':2})
        self.assertAlmostEqual(probe(higher)[1]['level']-probe(lower)[1]['level'],1/np.sqrt(.75),places=6)
        self.assertIsNone(lower.deck().height_at(6));self.assertIsNotNone(higher.deck().height_at(6))

    def test_remap_and_same_environment_replay(self):
        p={'bow_run_scale':.8,'stern_run_scale':1.2};a=build('trawler',p);b=build('trawler',p);c=build('trawler')
        for k in ('vertices','normals','materials','component_ids'):np.testing.assert_array_equal(getattr(a.mesh,k),getattr(b.mesh,k))
        self.assertFalse(np.array_equal(a.mesh.vertices,c.mesh.vertices))
        self.assertEqual(a.spec['stations'][0][0],0);self.assertEqual(a.spec['stations'][-1][0],1)
        self.assertTrue(np.all(np.diff(np.array(a.spec['stations'])[:,0])>0))
        self.assertEqual(probe(a),probe(b))

    def test_renderer_frame_translation_includes_tapered_polygon(self):
        c=build('barge');parts,_=probe(c,dict(a=70,b=77,width=12,min_width=4,assembly='house-only',style='tapered'))
        a=mesh(parts,1);b=mesh(renderer_parts(c,parts),1)
        expected=a.vertices.copy();expected[...,1]+=c.y_origin/64
        np.testing.assert_allclose(b.vertices,expected,rtol=0,atol=1e-12)
        np.testing.assert_array_equal(b.component_ids,a.component_ids)
        self.assertLess(min(p[1] for p in parts[0]['poly']),0)
