"""Paired native light mounting and fail-closed controls."""
import unittest
import numpy as np
from src.house_design import merchant_navigation as nav

class MerchantNavigation(unittest.TestCase):
    def evidence(self):
        parts=[dict(name='bridge-island',box=[0,8,0,10,0,4]),
               dict(name='bridge-wing-port',box=[0,8,0,1,4,8]),
               dict(name='bridge-wing-starboard',box=[0,8,9,10,4,8])]
        faces={};blocked={}
        for hd,index in nav.CORE.items():
            sign=-1 if index==183 else 1
            ids=np.ones((8,8),int);ids[:4]=2 if sign<0 else 3
            norm=np.zeros((8,8,3));norm[...,1]=sign
            yy,xx=np.indices(ids.shape);world=np.stack((xx+.5,np.full_like(xx,0 if sign<0 else 10),7.5-yy),axis=2)
            faces[hd]=(ids,norm,world,np.ones_like(ids,bool));blocked[hd]=np.zeros_like(ids,bool)
        return parts,faces,blocked

    def test_pair_preference_fallback_and_rejection(self):
        parts,faces,blocked=self.evidence()
        p=nav.choose(parts,faces,blocked);self.assertEqual(p['mount'],'wing')
        self.assertEqual(set(p['locations']),set(nav.CORE))
        # One invalid starboard heading rejects BOTH wings, not just one side.
        blocked['N'][:4]=True
        p=nav.choose(parts,faces,blocked);self.assertEqual(p['mount'],'support')
        for hd,index in nav.CORE.items():
            pix=np.full((8,8),13,np.uint8)
            placed=nav.paint(pix,faces[hd],p,hd,parts)
            self.assertEqual(len(placed),1);row,col,colour,backs=placed[0]
            self.assertEqual(colour,index);self.assertEqual(faces[hd][0][row,col],1)
            self.assertFalse(blocked[hd][row,col]);self.assertEqual(pix[row,col],index)
            self.assertEqual(backs,[col-1,col+1]);self.assertTrue(all(pix[row,b]==1 and not blocked[hd][row,b] for b in backs))
        blocked['W'][:]=True
        self.assertEqual(nav.choose(parts,faces,blocked)['status'],'unplaced')

    def test_mast_requires_existing_visible_crossbar_and_backing(self):
        p=dict(name='r23-bridge-mast-crossbar',r23_role='crossbar',box=[0,2,0,4,0,2])
        ids=np.ones((1,4),int);world=np.array([[[1,.3,1],[1,1.3,1],[1,2.7,1],[1,3.7,1]]])
        evidence={hd:dict(parts=[p],ids=ids,world=world,visible=np.ones_like(ids,bool)) for hd in nav.CORE}
        plan=nav.choose_mast(evidence);self.assertEqual(plan['mount'],'mast')
        for hd,index in nav.CORE.items():
            layer=np.full((1,4),3,np.uint8);nav.paint_mast(layer,plan,hd)
            self.assertEqual(int((layer==index).sum()),1);self.assertEqual(int((layer==1).sum()),0);self.assertEqual(len(plan['locations'][hd][0][3]),0)
        evidence['N']['visible'][:]=False
        self.assertIsNone(nav.choose_mast(evidence));self.assertIsNone(nav.choose_mast({}))

    def test_historical_recipes_do_not_opt_in(self):
        from src.composer import generate
        for n in (80,96,112,128):
            self.assertFalse(nav.applies(generate(2,'bulker',n,'auto',42,0)))
            for mode in (True,False):self.assertTrue(nav.applies(generate(2,'bulker',n,'auto',42,0,wing_policy=mode)))
