import unittest
import numpy as np
from src.house_design.palette_ownership import evidence,combine,remap_owned
from src.design_quality import funnel_palette_findings,report
from src.palette import load_palette
from src.house_design.structure_shader import legacy_stack_tones

class PaletteOwnership(unittest.TestCase):
    def test_cross_heading_collision(self):
        owner=np.array([[True,False]])
        a=np.array([[42,10]],np.uint8);b=np.array([[43,42]],np.uint8)
        self.assertEqual(combine([evidence(a,owner)],load_palette())['shared_chromatic'],[])
        summary=combine([evidence(a,owner),evidence(b,owner)],load_palette())
        self.assertEqual(summary['shared_chromatic'],[42])
        findings=funnel_palette_findings(summary)
        self.assertEqual([f.status for f in findings],['fail','unchecked'])
        self.assertTrue(report(findings,validation='strict')['blocked'])
    def test_no_evidence_or_neutral_only(self):
        self.assertEqual(funnel_palette_findings()[0].status,'unchecked')
        a=np.array([[2,2]],np.uint8);owner=np.array([[True,False]])
        f=funnel_palette_findings(combine([evidence(a,owner)],load_palette()))
        self.assertEqual([x.status for x in f],['unchecked','unchecked'])
    def test_remap_is_simultaneous_and_owned(self):
        a=np.array([[42,43,42,0]],np.uint8);owner=np.array([[True,True,False,False]])
        out=remap_owned(a,owner,{42:43,43:44})
        np.testing.assert_array_equal(out,[[43,44,42,0]])
        with self.assertRaises(ValueError):remap_owned(a,owner,{42:0})
    def test_legacy_tone_order(self):
        for dtype in (np.float32,np.float64):
            n=np.random.default_rng(65).uniform(-1,1,(40,50,3)).astype(dtype)
            expected=np.clip(np.floor((n[...,0]*.78+n[...,1]*.47+1)*1.9),0,3).astype(int)
            np.testing.assert_array_equal(legacy_stack_tones(n),expected)
