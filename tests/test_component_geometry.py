"""Contracts for common native component geometry and indexed profiles."""
import unittest
import numpy as np
from shapely.geometry import box, Polygon
from shapely.ops import unary_union
from src.component_geometry import chamfered_plan, box_plan, box_rings, coaming_walls, hold_sections
from src.house_design.operations import footprint
from src.house_design.structure_shader import roof_polygon
from src.freight_layout.roof_rails import roof_sweep
from src.house_design.material_profiles import HOUSE_FINISHES, DECK_BROWN, DECK_TAN, DECK_NEUTRAL, DECK_BROWN_CONTRAST, HOUSE_ROOF_RESERVED, FUNNEL_RESERVED, FUNNEL_LIVERY, checkerboard
from src.render_variants import mesh, coaming_parts
from src.hull import SCALE


class ComponentGeometry(unittest.TestCase):
    def test_outline_order(self):
        self.assertEqual(chamfered_plan(1,9,2,6),[(1,2),(9,2),(9,6),(1,6)])
        self.assertEqual(chamfered_plan(1,9,2,6,.5),[(1.5,2),(8.5,2),(9,2.5),(9,5.5),(8.5,6),(1.5,6),(1,5.5),(1,2.5)])

    def test_mesh_and_surface_share_plan(self):
        p=dict(name='cab',box=[1,9,2,6,3,7],ch=.5)
        for plan in (None,[(1,3),(3,2),(9,2),(9,6),(3,6),(1,5)]):
            if plan is not None:p['poly']=plan
            expected=box_plan(p)
            self.assertEqual(list(footprint(p).exterior.coords)[:-1],expected)
            np.testing.assert_array_equal(roof_polygon(p),expected)
            np.testing.assert_array_equal(roof_sweep(p),box_rings(p))
            m=mesh([p],1)
            np.testing.assert_array_equal(np.unique(m.vertices.reshape(-1,3),axis=0),np.unique(np.asarray(box_rings(p,SCALE)).reshape(-1,3),axis=0))

    def test_sweep_precedence(self):
        p=dict(name='raked',box=[1,9,2,6,3,7],ch=0,
               sweep=[[(1,2,3),(9,2,3),(9,6,3),(1,6,3)],[(2,2,7),(9,2,7),(9,6,7),(2,6,7)]])
        np.testing.assert_array_equal(roof_sweep(p),p['sweep'])
        m=mesh([p],1)
        np.testing.assert_array_equal(np.unique(m.vertices.reshape(-1,3),axis=0),np.unique(np.asarray(p['sweep']).reshape(-1,3)/SCALE,axis=0))

    def test_coaming_sections_are_ordered_and_seated(self):
        sections=hold_sections(2,12,3,9,4,4.2,6,1)
        self.assertEqual([role for role,_ in sections],['floor','port','starboard','fore','aft'])
        polys=[]
        for role,(a,b,l,r,z0,z1) in sections:
            self.assertEqual(z0,4)
            self.assertEqual(z1,4.2 if role=='floor' else 6)
            polys.append(box(a,l,b,r))
        self.assertEqual(unary_union(polys).area,60)
        self.assertEqual(sum(q.area for q in polys),60)
        self.assertEqual(sections[1:],coaming_walls(2,12,3,9,4,6,1))
        ps=coaming_parts(2,12,6,6,4,2,1)
        self.assertEqual([p['name'] for p in ps],['cargo-coaming-'+role for role,_ in sections[1:]])
        self.assertEqual([p['box'] for p in ps],[list(q) for _,q in sections[1:]])

    def test_material_profiles_and_native_phase(self):
        # Current canonical materials; retained historical names are aliases,
        # not independent ramps. Assert literal palette contracts.
        self.assertEqual(HOUSE_FINISHES,{'white':(11,13,14),'timber':(107,109,111),'ochre':(107,109,111)})
        self.assertEqual((DECK_BROWN,DECK_TAN,DECK_NEUTRAL,DECK_BROWN_CONTRAST),((71,72),(71,72),(8,9),(71,72)))
        self.assertEqual(HOUSE_ROOF_RESERVED,tuple(range(40,48)))
        self.assertEqual(FUNNEL_RESERVED,tuple(range(162,170)))
        self.assertEqual(FUNNEL_LIVERY,(162,163,164,165))
        self.assertNotIn(183,FUNNEL_RESERVED)
        for shape in ((0,3),(1,1),(5,7),(128,128)):
            np.testing.assert_array_equal(checkerboard(shape),np.indices(shape).sum(0)%2)

    def test_rigid_translation_and_exact_sweep_envelope(self):
        from src.component_geometry import translate_vertical, sweep_bounds
        p=dict(name='vent',box=[1,4,2,6,3,7],sweep=[[[1,2,3],[4,2,3],[4,6,3],[1,6,3]],[[2,3,7],[3,3,7],[3,5,7],[2,5,7]]])
        before=np.array(p['sweep'])
        translate_vertical(p,-.85)
        np.testing.assert_array_equal(np.array(p['sweep'])[...,:2],before[...,:2])
        np.testing.assert_allclose(np.array(p['sweep'])[...,2],before[...,2]-.85)
        self.assertEqual(p['box'],sweep_bounds(p['sweep']))
        cylinder=dict(cylinder=[2,3,4,1,5]);translate_vertical(cylinder,2)
        self.assertEqual(cylinder['cylinder'],[2,3,6,1,5])
