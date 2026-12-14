import unittest
from types import SimpleNamespace
import numpy as np
from src.composer import HULLS,hull_input
from src.hull import ship_faces,SCALE
from src.mesh import compile_faces
from src.house_design.support_geometry import horizontal_deck_surfaces,reconstructed_deck_surfaces

class HullProvenance(unittest.TestCase):
    def test_exact_reconstruction(self):
        h=next(h for h in HULLS if h.get('collier_reviewed'))
        s,_=hull_input(h)
        m=compile_faces(ship_faces(s))
        planes=reconstructed_deck_surfaces(s,m,SCALE)
        self.assertTrue(planes)
        self.assertTrue(all(p.provenance=='exact-reconstruction' for p in planes))
        v=m.vertices.copy();v[0,0,0]+=1e-5
        wrong=SimpleNamespace(vertices=v,normals=m.normals,materials=m.materials)
        self.assertEqual(reconstructed_deck_surfaces(s,wrong,SCALE),[])

    def test_surface_labels_not_normals_alone(self):
        v=np.array([[[0,0,2],[1,0,2],[0,1,2]],[[0,0,4],[1,0,4],[0,1,4]]],float)
        m=SimpleNamespace(vertices=v,normals=np.tile([0,0,1.],(2,3,1)))
        self.assertFalse(horizontal_deck_surfaces(m,1))
        planes=horizontal_deck_surfaces(m,1,surface_ids=np.array([2,1]),provenance='fixture')
        self.assertEqual(len(planes),1);self.assertEqual(planes[0].level,2);self.assertEqual(planes[0].provenance,'fixture')
        with self.assertRaises(ValueError):horizontal_deck_surfaces(m,1,surface_ids=np.array([2]))
