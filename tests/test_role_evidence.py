import unittest
import numpy as np
from src.house_design.structure_shader import funnel,rounded_funnel,FunnelMaterial
from src.house_design.palette_ownership import role_evidence,combine_roles,evidence,combine

class RoleEvidence(unittest.TestCase):
    def test_actual_funnel_paint_masks(self):
        p=np.zeros((1,5),np.uint8);v=np.ones(p.shape,bool);z=np.array([[1.,6.,9.,10.,4.]])
        n=np.array([[[0,1,0],[0,1,0],[0,1,0],[0,0,1],[0,0,0.65]]])
        for shader,expected in ((funnel,[[1,3,2,2,0]]),(rounded_funnel,[[1,1,2,2,0]])):
            roles=np.zeros_like(p);q=p.copy();r=p.copy();m=FunnelMaterial((60,63,65,62),stripe=(7,8,10,9))
            shader(q,v,n,z,[0,0,0,1,10],'SW',m)
            shader(r,v,n,z,[0,0,0,1,10],'SW',m,roles=roles)
            np.testing.assert_array_equal(q,r);np.testing.assert_array_equal(roles,expected)
    def test_unknown_and_cap_not_body(self):
        p=np.array([[162,2,8,162,8]],np.uint8);owned=np.array([[1,1,1,0,0]],bool);r=np.array([[1,2,0,0,0]],np.uint8)
        summary=combine_roles([role_evidence(p,owned,r)])
        self.assertEqual(summary['body_shared'],[162]);self.assertFalse(summary['complete']);self.assertEqual(summary['counts']['unclassified'],{8:1})

    def test_scope_of_palette_finding(self):
        from src.design_quality import funnel_palette_findings
        from src.palette import load_palette
        p=np.array([[162,2,8,2,8]],np.uint8);owned=np.array([[1,1,1,0,0]],bool);roles=np.array([[1,2,3,0,0]],np.uint8)
        def observe():return combine([evidence(p,owned)],load_palette())
        self.assertEqual(observe()['shared_neutral'],[2,8])
        self.assertEqual(observe()['shared_chromatic'],[])
        summary=combine_roles([role_evidence(p,owned,roles)])
        # A complete body in the reserved range may share neutral cap/band
        # colours with neighbouring components.
        self.assertEqual(summary['cap_shared'],[2])
        self.assertEqual(summary['band_shared'],[8])
        self.assertEqual(summary['body_outside_reserved'],[])
        self.assertEqual(funnel_palette_findings(observe(),summary)[1].status,'pass')
        roles[0,2]=0
        self.assertEqual(funnel_palette_findings(observe(),combine_roles([role_evidence(p,owned,roles)]))[1].status,'unchecked')
        roles[0,2]=1
        self.assertEqual(funnel_palette_findings(observe(),combine_roles([role_evidence(p,owned,roles)]))[1].status,'fail')
        # The former body ramp is now invalid, even without colour overlap.
        roles[0,2]=3
        p[0,0]=180
        obsolete=combine_roles([role_evidence(p,owned,roles)])
        self.assertEqual(obsolete['body_outside_reserved'],[180])
        self.assertEqual(funnel_palette_findings(observe(),obsolete)[1].status,'fail')
        # A reserved colour on a non-funnel component is invalid even if
        # that particular index is not used by a visible funnel body.
        p[0,0]=162
        p[0,3]=169
        leakage=combine_roles([role_evidence(p,owned,roles)])
        self.assertEqual(leakage['body_shared'],[])
        self.assertEqual(leakage['reserved_outside_funnel'],[169])
        findings=funnel_palette_findings(observe(),leakage)
        self.assertEqual([f.status for f in findings],['pass','fail'])
