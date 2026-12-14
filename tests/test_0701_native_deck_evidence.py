import unittest
from types import SimpleNamespace
import numpy as np
from src.composer import HULLS,hull_input
from src.mesh import mesh_load
from src.hull import SCALE
from src.house_design.support_geometry import reconstructed_native_deck_surfaces

class NativeDeckEvidence(unittest.TestCase):
    def test_catalogue_caps(self):
        count=0
        for h in HULLS:
            if not (h.get('fishing') or h.get('deck_cargo')):continue
            s,_=hull_input(h)
            if s.get('hull_serial'):continue
            count+=1;m=mesh_load(s['_mesh'])
            planes=reconstructed_native_deck_surfaces(s,m,SCALE)
            base=s.get('fishing_base') or s['deck_cargo_base']
            expected=[2.2+base['free']] if 'fishing_base' in s else [base['deck']]+([base['deck']+base['fore_h']] if base['fore_end'] else [])
            self.assertEqual(len(planes),len(expected),h['id'])
            np.testing.assert_allclose([p.level for p in planes],expected,atol=1e-7,rtol=0)
            self.assertTrue(all(p.provenance=='reconstructed-native-deck-caps' for p in planes))
        self.assertEqual(count,20)
    def test_mismatch_not_provenance(self):
        h=next(h for h in HULLS if h['id']=='deck-cargo-g3-64-supply');s,_=hull_input(h);m=mesh_load(s['_mesh'])
        for key in ('vertices','normals','materials','component_ids'):
            a=vars(m).copy();v=a[key].copy();v.flat[0]+=1;a[key]=v
            self.assertFalse(reconstructed_native_deck_surfaces(s,SimpleNamespace(**a),SCALE),key)
        a=vars(m).copy();a['component_names']=tuple(reversed(a['component_names']))
        self.assertFalse(reconstructed_native_deck_surfaces(s,SimpleNamespace(**a),SCALE))

    def test_roundoff_only(self):
        h=next(h for h in HULLS if h['id']=='deck-cargo-g3-44-gulf');s,_=hull_input(h);m=mesh_load(s['_mesh'])
        expected=reconstructed_native_deck_surfaces(s,m,SCALE)
        self.assertTrue(expected)
        a=vars(m).copy();v=a['vertices'].copy();v.flat[0]+=1e-15;a['vertices']=v
        self.assertFalse(np.array_equal(v,m.vertices))
        self.assertEqual([p.level for p in reconstructed_native_deck_surfaces(s,SimpleNamespace(**a),SCALE)], [p.level for p in expected])
        for delta in (1e-9,float('nan')):
            a=vars(m).copy();v=a['vertices'].copy();v.flat[0]+=delta;a['vertices']=v
            self.assertFalse(reconstructed_native_deck_surfaces(s,SimpleNamespace(**a),SCALE))
