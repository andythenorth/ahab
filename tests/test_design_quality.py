import unittest
import numpy as np
from src.design_quality import geometry_findings,navigation_findings,bridge_fit_findings,contact_evidence,contact_findings,report
from src.composer import generate,hull_input,HULLS
from src.render_variants import design
from src.vessels import steam_working,fishing

class DesignQuality(unittest.TestCase):
    def test_actual_cylinder(self):
        r=generate(2,'gcv',80,'auto',19,0);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        before=repr(r);f=geometry_findings(r,design(s,r));self.assertEqual(repr(r),before)
        self.assertTrue(any(x.status=='pass' for x in f))
    def test_actual_steam_stack(self):
        r=generate(2,'trawler',96,'auto',19,0);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        body,*_=steam_working.build_parts(fishing.fit_frozen(r,s));self.assertEqual(geometry_findings(r,steam_faces=body)[0].status,'pass')
    def test_unknown_not_pass(self):
        self.assertEqual(geometry_findings({},[{'name':'funnel','sweep':[]}])[0].status,'unchecked')
        self.assertEqual(navigation_findings()[0].status,'unchecked')
    def test_light_abutment_and_policy(self):
        a=np.zeros((4,4),bool);b=a.copy();a[1,1]=True;b[1,2]=True
        f=navigation_findings(a,b);self.assertTrue(report(f,validation='strict')['blocked']);self.assertFalse(report(f)['blocked'])
        with self.assertRaises(ValueError):report(f,suppress=[{'check':'P017.window_clearance','reason':'test'}])
        r=report(f,validation='strict',suppress=[{'check':'P017.window_clearance','reason':'test fixture only','reference':'unit test','authorization':'owner-approval'}]);self.assertFalse(r['blocked']);self.assertEqual(r['findings'][0]['original_status'],'fail')
        self.assertEqual(report(f,validation='off')['findings'],[])
    def test_contact_evidence_surface_and_brightness(self):
        palette=np.repeat(np.arange(256,dtype=np.uint8),3)
        before=np.full((3,4),100,dtype=np.uint8);after=before.copy();hits=np.ones_like(before);normals=np.zeros((*before.shape,3));normals[...,2]=1;protected=np.zeros_like(before,bool)
        after[1,1]=80
        f=contact_findings(contact_evidence(before,after,hits,normals,protected,palette),'SW')
        self.assertEqual([x.status for x in f],['pass','pass'])
        after[1,2]=120;normals[1,2,2]=0
        f=contact_findings(contact_evidence(before,after,hits,normals,protected,palette),'SW')
        self.assertEqual([x.status for x in f],['fail','warn']);self.assertTrue(report(f,validation='strict')['blocked'])
        self.assertEqual([x.status for x in contact_findings(contact_evidence(before,before,hits,normals,protected,palette))],['unchecked','unchecked'])
        self.assertEqual([x.status for x in contact_findings()],['unchecked','unchecked'])

    def test_fit_diagnostic(self):
        f=bridge_fit_findings({'side':{'count':2,'defect':1},'front':{'count':2,'defect':0}})
        self.assertEqual([x.status for x in f],['warn','pass'])
        self.assertFalse(report(f,validation='strict')['blocked'])
