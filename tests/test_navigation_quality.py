"""Native-pixel clearance and backing evidence; no palette-wide inference."""
import unittest
import numpy as np
from src.house_design.aperture_layout import clearance4, clearance8
from src.house_design.structure_shader import working_craft_light,paint_indexed_ramp
from src.design_quality import navigation_evidence,navigation_detail_findings,report

class NavigationQuality(unittest.TestCase):
    def test_clearance_is_four_neighbour_and_no_wrap(self):
        m=np.zeros((4,4),bool);m[0,0]=True
        result=clearance4(m)
        self.assertEqual(np.argwhere(result).tolist(),[[0,0],[0,1],[1,0]])

    def test_clearance8_matches_legacy(self):
        from src.pixel_hints import _shift
        rng=np.random.default_rng(60)
        for shape in ((1,1),(1,7),(7,1),(15,21)):
            m=rng.random(shape)>.8
            expected=m.copy()
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    expected|=_shift(m,dy,dx)
            np.testing.assert_array_equal(clearance8(m),expected)

    def test_backing_preferred_but_one_suffices(self):
        p=np.full((5,9),13,np.uint8);p[2,4]=183;p[2,3]=p[2,5]=1
        visible=np.ones_like(p,bool);a=np.zeros_like(visible)
        for backs in ([3,5],):
            e=navigation_evidence(p,visible,a,[(2,4,183,backs)])
            f=navigation_detail_findings(e,'SW')
            self.assertEqual([x.status for x in f],['pass']*3)
        e=navigation_evidence(p,visible,a,[(2,4,183,[3])])
        self.assertTrue(report(navigation_detail_findings(e),validation='strict')['blocked'])
        e=navigation_evidence(p,visible,a,[(2,4,183,[])])
        self.assertTrue(report(navigation_detail_findings(e),validation='strict')['blocked'])
        e=navigation_evidence(p,visible,a,[(2,4,183,[])],mount='mast')
        self.assertEqual([x.status for x in navigation_detail_findings(e)],['pass','pass','unchecked'])

    def test_backing_clearance_not_colour_clearance(self):
        p=np.full((5,9),13,np.uint8);p[2,4]=183;p[2,3]=p[2,5]=1
        visible=np.ones_like(p,bool);a=np.zeros_like(visible);a[2,6]=True
        e=navigation_evidence(p,visible,a,[(2,4,183,[3,5])]);f=navigation_detail_findings(e)
        self.assertEqual([x.status for x in f],['pass','pass','fail'])
        visible[2,4]=False
        self.assertEqual([x.status for x in navigation_detail_findings(navigation_evidence(p,visible,a,[(2,4,183,[5])]))],['unchecked']*3)

    def test_indexed_working_craft_profile(self):
        rng=np.random.default_rng(19)
        for dtype in [np.float32,np.float64]:
            n=rng.uniform(-1,1,(25,25,3)).astype(dtype)
            t=np.clip((n[...,0]*.56+n[...,1]*.35+n[...,2]*.8+1)/1.9,0,.999)
            np.testing.assert_array_equal(working_craft_light(n),t)
            ramp=np.array([3,5,7,8],np.uint8);mask=t>.4
            p=np.zeros_like(t,dtype=np.uint8);paint_indexed_ramp(p,mask,t,ramp)
            np.testing.assert_array_equal(p[mask],ramp[(t[mask]*len(ramp)).astype(int)])
            self.assertFalse(p[~mask].any())
