"""Check native pixel metrics independently of the Studio server."""
import unittest
import numpy as np
from tests.compare_visual import measure, cluster, classify_case, contact_difference, summarize_systematic


class VisualMetrics(unittest.TestCase):
    def setUp(self):
        self.palette=np.repeat(np.arange(256,dtype=np.uint8),3).tobytes()
        self.a=np.zeros((32,32),dtype=np.uint8)
        self.a[4:24,4:24]=100

    def test_exact(self):
        self.assertEqual(measure(self.a,self.a.copy(),self.palette)['status'],'exact')

    def test_approved_small_change(self):
        b=self.a.copy(); b[8,8]=101
        self.assertEqual(measure(self.a,b,self.palette,[[100,101]])['status'],'minor')
        self.assertEqual(measure(self.a,b,self.palette)['status'],'review')

    def test_single_silhouette_change_requires_review(self):
        b=self.a.copy(); b[8,8]=0
        m=measure(self.a,b,self.palette)
        self.assertEqual((m['status'],m['silhouette']),('review',1))

    def test_contiguous_change(self):
        b=self.a.copy(); b[8,8:17]=101
        self.assertEqual(measure(self.a,b,self.palette,[[100,101]])['status'],'regression')

    def test_high_contrast_change(self):
        b=self.a.copy(); b[8,8:13]=250
        self.assertEqual(measure(self.a,b,self.palette)['status'],'regression')

    def test_diagonal_connection(self):
        self.assertEqual(cluster(np.eye(5,dtype=bool)),5)

    def test_canvas_change(self):
        with self.assertRaises(ValueError): measure(self.a,self.a[:16],self.palette)

    def test_repeated_minor_changes_trigger_review(self):
        b=self.a.copy();b[8,8]=101
        m=measure(self.a,b,self.palette,[[100,101]])
        entry={'headings':[dict(heading=h,**m) for h in ('N','SW')]}
        self.assertEqual(classify_case(entry),'review')
        self.assertEqual(entry['systematic_transitions'][0]['headings'],['N','SW'])

    def test_different_transitions_do_not_imply_recurrence(self):
        b=self.a.copy();b[8,8]=101;c=self.a.copy();c[8,8]=99
        entry={'headings':[dict(heading=h,**measure(self.a,im,self.palette,[[99,100,101]])) for h,im in [('N',b),('SW',c)]]}
        self.assertEqual(classify_case(entry),'minor')

    def test_contact_lightening_and_missing_evidence(self):
        a=self.a.copy();a[8,8]=70;b=a.copy();b[8,8]=100
        old=np.zeros_like(a);old[8,8]=70;new=np.zeros_like(a)
        m=contact_difference(a,b,old,new,self.palette)
        self.assertEqual((m['status'],m['lightened'],m['lost_overlay']),('review',1,1))
        self.assertEqual(contact_difference(a,b,old,None,self.palette)['status'],'unchecked')
        self.assertEqual(contact_difference(a,b,new,new,self.palette)['status'],'unchecked')

    def test_contact_overlay_not_production(self):
        old=np.zeros_like(self.a);old[8,8]=70
        self.assertEqual(contact_difference(self.a,self.a,old,old,self.palette)['status'],'unchecked')

    def test_cross_case_recurrence(self):
        b=self.a.copy();b[8,8]=101;m=measure(self.a,b,self.palette)
        cases=[dict(case=str(i),request=dict(generation=2,family='gcv'),headings=[dict(heading='N',**m)]) for i in range(2)]
        result=summarize_systematic(cases)
        self.assertEqual(result[0]['repeated_transitions'][0]['cases'],['0','1'])
        cases[1]['request']['family']='pax'
        self.assertEqual(summarize_systematic(cases),[])

if __name__=='__main__': unittest.main()
