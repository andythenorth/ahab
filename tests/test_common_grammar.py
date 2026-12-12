"""Behaviour contracts for the shared legacy grammar primitives."""
import unittest
import numpy as np
from src.house_design.aperture_layout import interior4, panes
from src.house_design.structure_shader import legacy_or_view_tones
from src.house_design.companionways import stair_plan, projected_stair, staircase
from src.house_design.surface_geometry import distpoly

class CommonGrammar(unittest.TestCase):
    def test_legacy_lighting_preserved(self):
        rng=np.random.default_rng(19)
        for dtype in (np.float32,np.float64):
            n=rng.uniform(-1,1,(30,40,3)).astype(dtype)
            expected=np.clip(np.floor((n[...,0]*.65+n[...,1]*.35+1)*1.45),0,2).astype(int)
            np.testing.assert_array_equal(legacy_or_view_tones(n),expected)

    def test_interior_not_diagonal_erosion(self):
        m=np.ones((3,3),bool);m[0,0]=False
        expected=np.zeros_like(m);expected[1,1]=True
        np.testing.assert_array_equal(interior4(m),expected)

    def test_panes_are_contained_separated_and_deterministic(self):
        z,u=np.indices((8,16));m=np.ones_like(z,bool);occ=np.zeros_like(m);occ[3:5,7:9]=True
        for refined in (False,True):
            placements=panes(m,u,z,0,15,0,7,True,occ,refined)
            self.assertTrue(placements)
            self.assertEqual(placements,panes(m,u,z,0,15,0,7,True,occ,refined))
            reserved=occ.copy()
            for y,x,w,h,_ in placements:
                self.assertTrue(interior4(m)[y:y+h,x:x+w].all())
                self.assertFalse(reserved[y:y+h,x:x+w].any())
                reserved[max(0,y-1):y+h+1,max(0,x-1):x+w+1]=True

    def test_shared_companionway_profiles(self):
        from src.house_design import collier_g2_decals,collier_reviewed_base
        from src import freight_finish
        self.assertIs(collier_g2_decals.stair_plan,stair_plan)
        self.assertIs(collier_reviewed_base.projected_stair,projected_stair)
        self.assertIs(freight_finish.staircase,staircase)
        z,x=np.indices((5,12));face=np.ones_like(z,bool);z=4-z
        plan=staircase(face,x,z,(0,11,0,3,0,4));self.assertIsNotNone(plan)
        path,toes,door=plan
        self.assertTrue(all(face[i,j] for i,j in path+toes))
        self.assertTrue(all((b[0]-a[0],abs(b[1]-a[1]))==(1,1) for a,b in zip(path,path[1:])))

    def test_plan_distance(self):
        x=np.array([2.,0.,5.]);y=np.array([2.,0.,2.]);poly=[(0,0),(4,0),(4,4),(0,4)]
        np.testing.assert_allclose(distpoly(x,y,poly),[2,0,1])
