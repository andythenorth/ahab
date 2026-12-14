import unittest
import numpy as np
from shapely.geometry import box
from src.house_design.rail_ownership import roof_contacts,removal_mask,MODES,funnel_occlusion_rim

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

    def test_funnel_hole_is_not_rail(self):
        rr,cc=np.indices((9,9));world=np.stack((cc,rr,np.zeros_like(rr)),axis=-1).astype(float)
        roof=(rr>=1)&(rr<=7)&(cc>=1)&(cc<=7);hits=roof.astype(int);hits[4,4]=2;roof[4,4]=False
        from src.house_design.aperture_layout import interior4
        parts=[{'name':'deck','box':[.5,7.5,.5,7.5,-1,0]}, {'name':'funnel','cylinder':[4,4,0,1,4]}]
        rim=roof&~interior4(roof)
        filtered=funnel_occlusion_rim(roof,rim,hits,world,parts[0],parts)
        self.assertEqual(int((rim&~filtered).sum()),4)
        self.assertEqual(int(filtered.sum()),24)
        self.assertFalse(filtered[4,3])
        self.assertTrue(filtered[1,4])
    def test_funnel_touching_real_edge_preserves_edge(self):
        rr,cc=np.indices((9,9));world=np.stack((cc,rr,np.zeros_like(rr)),axis=-1).astype(float)
        roof=(rr>=1)&(rr<=7)&(cc>=1)&(cc<=7);hits=roof.astype(int);hits[2,4]=2;roof[2,4]=False
        from src.house_design.aperture_layout import interior4
        parts=[{'name':'deck','box':[.5,7.5,.5,7.5,-1,0]}, {'name':'funnel','cylinder':[4,2,0,1,4]}]
        rim=roof&~interior4(roof)
        filtered=funnel_occlusion_rim(roof,rim,hits,world,parts[0],parts)
        self.assertTrue(filtered[1,4]);self.assertFalse(filtered[3,4])
        self.assertEqual(int((rim&~filtered).sum()),3)
    def test_degenerate_projection_preserves_legacy(self):
        roof=np.array([[True,False,True]]);hits=np.array([[1,2,1]]);world=np.zeros((1,3,3))
        parts=[{'name':'deck','box':[0,3,0,1,-1,0]}, {'name':'funnel','cylinder':[1,0,0,1,4]}]
        self.assertTrue(np.array_equal(funnel_occlusion_rim(roof,roof,hits,world,parts[0],parts),roof))

    def test_non_affine_projection_is_unchecked(self):
        from src.house_design.structure_shader import projected_roof_perimeter,physical_roof_edges
        rr,cc=np.indices((7,7));world=np.stack((cc,rr,np.zeros_like(rr)),axis=-1).astype(float)
        roof=np.ones((7,7),bool);roof[3,3]=False;hits=roof.astype(int);hits[3,3]=2
        parts=[{'name':'deck','box':[-.5,6.5,-.5,6.5,-1,0]}, {'name':'funnel','cylinder':[3,3,0,1,4]}]
        from src.house_design.aperture_layout import interior4
        rim=roof&~interior4(roof);world[2,2,0]+=1
        self.assertIsNone(projected_roof_perimeter(roof,rim,world,parts[0]))
        self.assertFalse(physical_roof_edges(roof,rim,world,parts[0]).any())
        np.testing.assert_array_equal(funnel_occlusion_rim(roof,rim,hits,world,parts[0],parts),rim)

    def test_full_perimeter_filters_occlusion_not_physical_edge(self):
        from src.house_design.rail_ownership import physical_perimeter_rim
        from src.house_design.aperture_layout import interior4
        rr,cc=np.indices((9,9));world=np.stack((cc,rr,np.zeros_like(rr)),axis=-1).astype(float)
        roof=(rr>=1)&(rr<=7)&(cc>=1)&(cc<=7);roof[4,4]=False
        rim=roof&~interior4(roof)
        part={'name':'deck','box':[.5,7.5,.5,7.5,-1,0]}
        filtered=physical_perimeter_rim(roof,rim,world,part)
        self.assertEqual(int(filtered.sum()),24)
        self.assertFalse(filtered[4,3]);self.assertTrue(filtered[1,4])
        thin=roof[:1];self.assertTrue(np.array_equal(physical_perimeter_rim(thin,thin,world[:1],part),thin))
