import unittest
import numpy as np
from shapely.geometry import box
from src.house_design.rail_ownership import roof_contacts,removal_mask,MODES

class RailOwnership(unittest.TestCase):
    def test_contact_and_gap(self):
        roofs={1:('fore',0.,box(0,0,4,5)),2:('aft',0.,box(4,0,8,5)),3:('remote',0.,box(9,0,13,5))}
        pairs,records=roof_contacts(roofs,*MODES['subpixel'])
        self.assertEqual(pairs,{(1,2):1});self.assertEqual(records[0]['owner'],'fore')
        roofs[2]=('aft',.5,box(4,0,8,5))
        self.assertEqual(roof_contacts(roofs,*MODES['subpixel'])[0],{(1,2):2})
    def test_remove_only_loser_interior(self):
        rid=np.ones((7,8),int);rid[:,4:]=2
        rail=np.zeros_like(rid,bool);rail[[0,-1],:]=True;rail[:,[0,3,4,7]]=True
        removed=removal_mask(rid,rail,{(1,2):1})
        self.assertTrue(removed[1:-1,4].all());self.assertEqual(removed.sum(),5)
        self.assertFalse(removal_mask(rid,rail,{}).any())
        rid[3,3]=0
        self.assertFalse(removal_mask(rid,rail,{(1,2):1})[3,4])
