"""Shared resolved graph and station-plan compatibility contracts."""
import unittest
import numpy as np
from src.component_geometry import shell, station_plan, span_stations
from src.house_design.resolved import graph_from_parts, build_resolved_parts
from src.house_design import passenger

from src.house_design.material_profiles import historical_funnel_livery

class SharedSupport(unittest.TestCase):
    def test_station_order(self):
        xs=np.array([1.,3.,4.,7.]); left=np.array([2.,1.,1.,3.]);right=8-left
        expected=np.array([[1,2],[3,1],[4,1],[7,3],[7,5],[4,7],[3,7],[1,6]])
        np.testing.assert_array_equal(station_plan(xs,left,right),expected)
        p=shell('lower',xs,4-left,4,2,5)
        np.testing.assert_array_equal(p['poly'],expected)
        self.assertEqual(p['box'],[1.,7.,1.,7.,2.,5.])
        self.assertIs(shell,passenger.shell)
    def test_explicit_station_tolerance(self):
        xs=np.array([0.,1.,1.000001,2.,2.999999,3.,4.])
        np.testing.assert_array_equal(span_stations(xs,1.,3.),[1.,1.000001,2.,2.999999,3.])
        np.testing.assert_array_equal(span_stations(xs,1.,3.,1e-5),[1.,2.,3.])
    def test_resolved_graph_order_and_support(self):
        base=shell('base',[0,10],[3,3],3,0,3)
        bridge=shell('wheelhouse',[1,5],[2,2],3,2.95,6)
        stack=dict(name='funnel',cylinder=[7,3,2.95,1,4],segments=24)
        parts=[base,bridge,stack];layout={'support':[['hull','base'],['base','wheelhouse']]}
        recipe=dict(hull_id='sample',family='gcv',id='case')
        g=graph_from_parts(recipe,parts,layout)
        self.assertEqual([n['on'] for n in g['nodes']],['hull','base','base'])
        self.assertEqual(build_resolved_parts(g),parts)
        self.assertIs(graph_from_parts,passenger.graph_from_parts)
        g['nodes'][0]['part']['box'][0]=1
        self.assertEqual(parts[0]['box'][0],0)

    @historical_funnel_livery()
    def test_legacy_funnel_body_exact(self):
        from src.house_design.structure_shader import legacy_banded_body
        z=np.linspace(-2,12,150).reshape(10,15);shade=np.arange(150).reshape(10,15)%3
        wall=(shade!=1)|(z>2);p=np.full(z.shape,7,np.uint8)
        for body_ramp,band_ramp,limits in [((3,4,6),(10,12,13),(.54,.68)),((107,109,111),(40,41,43),(.58,.71))]:
            expected=p.copy();lo=2.;h=8.;body=wall&(z<lo+h-min(1.8,h*.23));expected[body]=np.asarray(body_ramp)[shade[body]]
            band=body&(z>lo+h*limits[0])&(z<lo+h*limits[1]);expected[band]=np.asarray(band_ramp)[shade[band]]
            actual=p.copy();legacy_banded_body(actual,wall,z,[0,0,lo,1,h],shade,body_ramp,band_ramp,limits)
            np.testing.assert_array_equal(actual,expected)

    def test_native_deck_profile(self):
        from src.hull import native_deck_profile,hull_rings,SCALE
        from src.composer import HULLS,hull_input
        h=next(h for h in HULLS if h['generation']==2 and h['length_px']==80 and 'gcv' in h['families'])
        spec,_=hull_input(h);rings=np.asarray(hull_rings(spec))*SCALE
        for got,want in zip(native_deck_profile(spec),(rings[:,0,0],rings[:,0,2],rings[:,-1,1]-rings[:,0,1])):
            np.testing.assert_array_equal(got,want)

    def test_supported_on(self):
        from src.house_design.operations import supported_on
        parent=dict(name='parent',box=[0,10,0,6,0,3])
        child=dict(name='child',box=[1,5,1,5,2.95,6])
        self.assertTrue(supported_on(parent,child,plan_tolerance=.04,vertical_tolerance=.16))
        child['box'][4]=3.2
        self.assertFalse(supported_on(parent,child,plan_tolerance=.04,vertical_tolerance=.16))
        child['box'][4]=2.95;child['box'][2]=-.2
        self.assertFalse(supported_on(parent,child,plan_tolerance=.04,vertical_tolerance=.16))
