"""Shared native fitting contract, independent of vessel geometry."""
import unittest
import numpy as np
from src.house_design.aperture_layout import native_group

class NativeApertures(unittest.TestCase):
    def test_containment_and_spacing(self):
        z,u=np.indices((7,12));m=np.zeros_like(u,bool);m[1:6,1:11]=True;m[2:4,5]=False
        before=m.copy();fits=native_group(m,u,[2,5,8],2,2,tolerance=1.5,cost=lambda t:(u-t)**2+(z-2)**2)
        self.assertTrue(fits)
        occ=np.zeros_like(m)
        for y,x,w,h,_ in fits:
            self.assertTrue(m[y:y+h,x:x+w].all())
            self.assertFalse(occ[y:y+h,x:x+w].any())
            occ[max(0,y-1):y+h+1,max(0,x-1):x+w+1]=True
        np.testing.assert_array_equal(m,before)

    def test_native_edge_and_tie_order(self):
        z,u=np.indices((4,4));m=np.ones_like(u,bool)
        fit=native_group(m,u,[1],2,2,tolerance=4,cost=lambda t:np.zeros_like(u))
        self.assertEqual(fit[0][:4],(0,0,2,2))
        m[:]=False;m[-1,-1]=True
        self.assertEqual(native_group(m,u,[3],2,2,tolerance=1,cost=lambda t:(u-t)**2),[])

    def test_unsupported_dimensions(self):
        m=np.ones((4,4),bool)
        with self.assertRaises(ValueError):native_group(m,m,[1],3,2,tolerance=1,cost=lambda t:m)

if __name__=='__main__':unittest.main()
