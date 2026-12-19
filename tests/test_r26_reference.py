"""Experimental component extraction contracts; no new approved raster fixtures."""
import copy
import unittest
import numpy as np
from src.composer import HULLS, generate
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.resolved import recipe_graph_parts
from src.composition import components, mesh_geometry, reference_wheelhouse as rw
from src.composition.specimens import trace_scene
from src.house_design import collier_reference_adapter as adapter
from src.hull import HEADING_DEGREES


class R26Reference(unittest.TestCase):
    def test_graph_substitution(self):
        shapes=set(); configs=set(); count=0
        for hull in HULLS:
            if not hull.get('collier_layout_variant'):continue
            n=hull['length_px']
            for seed in (42,43,44):
                for i in range(len(r20_arrangements(n,hull['collier_layout_variant']))):
                    r=generate(2,'bulker',n,hull['id'],seed,i,1)
                    old=copy.deepcopy(r);q=adapter.substitute(r);d=adapter.from_recipe(r)
                    self.assertEqual(r,old)
                    p=next(p for p in recipe_graph_parts(q) if p['name']=='wheelhouse')
                    self.assertEqual(rw.selected(p),d)
                    orig=next(p for p in recipe_graph_parts(r) if p['name']=='wheelhouse')
                    self.assertEqual(rw.selected(orig),d) # Normal production selects the component.
                    self.assertEqual(orig['box'],p['box'])
                    self.assertEqual(q,r) # Substitution is idempotent.
                    np.testing.assert_allclose(p['box'],orig['box'],rtol=0,atol=1e-8)
                    self.assertEqual(p['box'][5],orig['box'][5])
                    self.assertEqual([x for x in recipe_graph_parts(q) if x['name']!='wheelhouse'],[x for x in recipe_graph_parts(r) if x['name']!='wheelhouse'])
                    self.assertEqual([x['on'] for x in q['house_graph']['nodes']],[x['on'] for x in r['house_graph']['nodes']])
                    shapes.add(d.geometry);configs.add(d);count+=1
        self.assertEqual(shapes,set(mesh_geometry.R26_ENCLOSURES));self.assertEqual(count,120)
        family=components.get('wheelhouse.r26-reference')
        self.assertEqual(family.status,'experimental')
        self.assertEqual(set(rw.presets().values()),configs)
        self.assertEqual(len(family.parameters['preset']),11)
        self.assertFalse('grey_roof' in family.parameters)

    def test_independent_geometry_finish_and_controls(self):
        d=adapter.from_recipe(generate(2,'bulker',112,'collier-g2-112-r20-a',42,0,1))
        for origin in ((0,0,0),(12,5,8)):
            p=d.instantiate(origin);self.assertEqual(rw.selected(p),d)
            eq=d.equipment(p);self.assertEqual(len(eq['mast_solids']),3)
            self.assertEqual(len(eq['gear_solids']),4)
            for heading in HEADING_DEGREES:
                h=trace_scene([p],heading);a=np.zeros(h.ids.shape,np.uint8);w=np.zeros_like(h.visible)
                d.paint_roof(a,h.visible&(h.normals[...,2]>.88),h.world,p)
                d.paint_walls(a,w,part=p,visible=h.visible,normals=h.normals,world=h.world,heading=heading)
                self.assertTrue(np.all(a[h.visible]!=0));self.assertFalse(a[~h.visible].any())
                self.assertFalse(np.any(w&~(h.visible&(abs(h.normals[...,2])<.25))))
        p=d.instantiate((0,0,0));p['box'][1]+=1
        with self.assertRaises(ValueError):rw.selected(p)
        with self.assertRaises(ValueError):rw.ReferenceWheelhouse('unknown','house.white','C',11.8)
        with self.assertRaises(ValueError):rw.ReferenceWheelhouse('112-broad','house.white','C',11.8)
