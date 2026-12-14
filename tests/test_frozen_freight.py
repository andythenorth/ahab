import unittest
import json
import numpy as np
from src.frozen_freight import ROOT,load,verify,select,equipment
from src.render_variants import mesh
from src.hull import ship_faces
from src.mesh import compile_faces
from src.house_design.resolved import build_resolved_parts

class FrozenFreight(unittest.TestCase):
    def test_geometry(self):
        c=verify();self.assertEqual(len(c['arrangements']),12)
        for row in c['arrangements']:
            n,key=row['size'],row['variant'];s,_,r=load(n,key,'liner');_,_,q=load(n,key,'reefer');self.assertEqual(r['preview_parts'],q['preview_parts']);self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
            for path,m in ((ROOT/row['directory']/'house-mesh.npz',mesh(r['preview_parts'],1)),(ROOT/str(n)/'hull-mesh.npz',compile_faces(ship_faces(s)))):
                with np.load(path,allow_pickle=False) as f:
                    self.assertEqual(f['vertices'].shape,m.vertices.shape)
                    np.testing.assert_allclose(f['vertices'],m.vertices,atol=1e-12,rtol=0,equal_nan=False)
                    for k in ('materials','component_ids'):np.testing.assert_array_equal(f[k],getattr(m,k))
                    # Unit normals are numerical quantities, not discrete mesh identities.
                    self.assertEqual(f['normals'].shape,m.normals.shape)
                    np.testing.assert_allclose(f['normals'],m.normals,atol=1e-12,rtol=0,equal_nan=False)
            for rec in (r,q):
                g=equipment(rec);self.assertEqual(g,rec['frozen_freight_gear']);rec['overlays']['hatches']=False;self.assertEqual(equipment(rec)['hatches'],[]);self.assertEqual(equipment(rec)['mast_lines'],g['mast_lines'])
                for layer in ('hatches','gear_solids'):
                    if g[layer]:
                        with np.load(ROOT/row['directory']/f'{rec["r89_kind"]}-{layer}.npz',allow_pickle=False) as f:
                            np.testing.assert_array_equal(f['vertices'],mesh(g[layer],1).vertices)
    def test_selection(self):
        for n in (80,96,112,128):
            for i in range(3):
                a=select(n,'liner',41,i)[2];b=select(n,'reefer',41,i)[2];self.assertEqual(a['preview_parts'],b['preview_parts'])
                if n==80:self.assertNotIn('/B/',a['frozen_freight'])
                if n==112:self.assertNotIn('/C/',a['frozen_freight'])
