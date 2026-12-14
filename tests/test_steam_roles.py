import unittest
import numpy as np
from src.composer import HULLS, generate
from src.house_design.resolved import build_resolved_parts
from src.house_design.aperture_evidence import inspect_aperture_mask


class SteamRoles(unittest.TestCase):
    def test_authoritative_roles(self):
        for f in ('bulker','pax','mail'):
            for n in sorted({h['length_px'] for h in HULLS if h['generation']==2 and f in h['families']}):
                for ordinal in range(4):
                    with self.subTest(f=f,n=n,ordinal=ordinal):
                        r=generate(2,f,n,'auto',19,ordinal,1)
                        g=r['house_graph'];parts=build_resolved_parts(g)
                        self.assertEqual(parts,[node['part'] for node in g['nodes']])
                        for node in g['nodes']:
                            role=node['semantic_role']
                            if 'storeys' in node:
                                self.assertIn(role,('island','wheelhouse','service','saloon','accommodation'))
                            if role=='wheelhouse': self.assertEqual(len(node['storeys']),1)
                            if role in ('rail','funnel','casing','machinery','saloon-wall','structural-post'):
                                self.assertNotIn('storeys',node)

    def test_observation_not_certification(self):
        recipe=dict(geometry_source='house_graph',house_graph=dict(nodes=[dict(id='a',storeys=[dict(z=[1,4])])]))
        parts=[dict(name='a',house_decals=dict(centred_storey=[[0,2],[4,2]]))]
        hits=np.ones((1,4),int);norm=np.array([[[0,1,0],[0,1,0],[0,0,1],[0,1,0]]]);world=np.array([[[1,0,1.5],[1,0,3],[1,0,4],[1,0,4.5]]]);mask=np.ones((1,4),bool)
        result=inspect_aperture_mask(recipe,parts,hits,norm,world,mask)
        row=result['components'][0]
        self.assertEqual(row['wall_pixels_outside_envelope'],2)
        self.assertEqual(row['nonwall_pixels'],1)
        self.assertEqual(result['door_window_separation'],'unchecked')
