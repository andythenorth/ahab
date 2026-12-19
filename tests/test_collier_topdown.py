"""Wheelhouse-first assembly, with the frozen hull as environment."""
import copy
import unittest
from unittest.mock import patch
from src.composer import HULLS, generate
from src.house_design import collier_topdown as td
from src.house_design.collier_linked import frozen_hull_record
from src.house_design.collier_reference_adapter import from_recipe
from src.composition.reference_wheelhouse import presets
from src.house_design.resolved import recipe_graph_parts


class CollierTopDown(unittest.TestCase):
    def environment(self):
        h = next(h for h in HULLS if h['id']=='collier-g2-112-r20-a')
        return h, frozen_hull_record(h,'spec.json'), frozen_hull_record(h,'profile.json')

    def test_deck_responds_to_enclosure(self):
        _,spec,profile = self.environment()
        # Both shapes already belong to the reviewed vocabulary. This control
        # constructs geometry independently, not new vessel combinations.
        d1=presets()['112-standard-timber-mast-11.8']
        d2=presets()['112-broad-timber-mast-11.8']
        c1,c2=[d.instantiate(td.wheelhouse_origin(d,spec,profile)) for d in (d1,d2)]
        s1,s2=[td.support_box(c,spec,profile) for c in (c1,c2)]
        self.assertEqual(s1,s2) # hull controls the same full-width lower storey
        r1,r2=[td.deck_edge_boxes(c,s) for c,s in ((c1,s1),(c2,s2))]
        for key in ('bridge-wing-port','bridge-wing-starboard','deck-rail-port','deck-rail-starboard'):
            self.assertEqual(r1[key],r2[key])
        for c,r in ((c1,r1),(c2,r2)):
            self.assertEqual(r['deck-rail-fore-port'][3],c['box'][2])
            self.assertEqual(r['deck-rail-fore-starboard'][2],c['box'][3])
            self.assertAlmostEqual(r['bridge-wing-port'][4],s1[5]-.08)
        self.assertGreater(r1['deck-rail-fore-port'][3],r2['deck-rail-fore-port'][3])
        self.assertLess(r1['deck-rail-fore-starboard'][2],r2['deck-rail-fore-starboard'][2])
        too_wide=copy.deepcopy(c1);too_wide['box'][2:4]=[.4,18.6]
        with self.assertRaises(ValueError):td.support_box(too_wide,spec,profile)
        misplaced=copy.deepcopy(c1);misplaced['box'][4]+=1
        with self.assertRaises(ValueError):td.deck_edge_boxes(misplaced,s1)
        too_long=copy.deepcopy(c1);too_long['box'][1]=113
        with self.assertRaises(ValueError):td.support_box(too_long,spec,profile)

    def test_normal_generation_uses_topdown_before_allocation(self):
        h,_,_=self.environment(); calls=[]
        real=td.compose_bridge
        from src.house_design import collier_linked
        real_allocate=collier_linked.allocate
        def bridge(r,s,p):
            calls.append('bridge')
            self.assertNotIn('reference_wheelhouse',next(q['part'] for q in r['house_graph']['nodes'] if q['id']=='wheelhouse'))
            return real(r,s,p)
        def allocate(h,r,m,**kw):
            calls.append('allocate')
            self.assertIn('reference_wheelhouse',next(q['part'] for q in r['house_graph']['nodes'] if q['id']=='wheelhouse'))
            return real_allocate(h,r,m,**kw)
        with patch.object(td,'compose_bridge',side_effect=bridge), patch.object(collier_linked,'allocate',side_effect=allocate):
            r=generate(2,'bulker',112,h['id'],42,0,1)
        self.assertEqual(calls,['bridge','allocate'])
        by={n['id']:n for n in r['house_graph']['nodes']}
        self.assertEqual(by['wheelhouse']['on'],'bridge-island')
        self.assertEqual(by['bridge-island']['on'],'hull')
        d=from_recipe(r);self.assertEqual(d.geometry,by['wheelhouse']['part']['reference_wheelhouse']['geometry'])
        for name,bounds in td.deck_edge_boxes(by['wheelhouse']['part'],by['bridge-island']['part']['box']).items():
            self.assertEqual(by[name]['on'],'bridge-island')
            for a,b in zip(bounds,by[name]['part']['box']):self.assertAlmostEqual(a,b,places=11)
        self.assertEqual(recipe_graph_parts(r),r['preview_parts'])

    def test_historical_endpoint_guard(self):
        self.assertEqual(td._reviewed_endpoints('cab',[1+.1+.1],[1.2]),[1.2])
        with self.assertRaises(ValueError):td._reviewed_endpoints('cab',[1.21],[1.2])
        with self.assertRaises(ValueError):td._reviewed_endpoints('cab',[float('nan')],[1.2])
