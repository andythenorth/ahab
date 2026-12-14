import unittest
import numpy as np
from src.house_design.rail_ownership import generic_roofs,roof_contacts,MODES,paint_coplanar_joins
from src.house_design.decals import ROOF


class CoplanarRails(unittest.TestCase):
    def test_geometry_and_native_owner_mask(self):
        parts=[dict(name='fore',box=[0,4,0,7,0,2],house_decals=dict(roof='warm')),
               dict(name='aft',box=[4,8,0,7,0,2],house_decals=dict(roof='deck'))]
        roofs=generic_roofs(parts)
        self.assertEqual(roof_contacts(roofs,*MODES['coplanar'])[0],{(1,2):1})
        hits=np.ones((7,8),int);hits[:,4:]=2
        normals=np.zeros((7,8,3));normals[...,2]=1
        pixels=np.full((7,8),8,np.uint8);pixels[[0,-1],:]=13;pixels[:,[0,3,4,7]]=13
        windows=np.zeros_like(hits,bool);windows[3,4]=True
        before=pixels.copy();removed=paint_coplanar_joins(pixels,hits,normals,parts,windows)
        self.assertEqual(removed.sum(),4)
        np.testing.assert_array_equal(pixels[~removed],before[~removed])
        rr,cc=np.where(removed);np.testing.assert_array_equal(pixels[removed],np.asarray(ROOF['deck'])[(rr+cc)%2])
        for offset in (.1,1):
            parts[1]['box'][5]=2+offset
            pixels=before.copy();self.assertFalse(paint_coplanar_joins(pixels,hits,normals,parts,windows).any())
            np.testing.assert_array_equal(pixels,before)
        parts[1]['box'][5]=2;parts[1]['box'][0]=4.1
        self.assertFalse(paint_coplanar_joins(pixels,hits,normals,parts,windows).any())
