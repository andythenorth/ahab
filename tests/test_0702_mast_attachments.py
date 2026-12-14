import unittest
from copy import deepcopy
from src.composer import generate,compatible
from src.house_design.equipment_attachments import resolve
from src.house_design.resolved import recipe_graph_parts
from src.freight_layout.arrangements import layout

class PlanMastAttachments(unittest.TestCase):
    def check(self,r,key):
        r['geometry_source']='house_graph';before=deepcopy(r)
        parts=recipe_graph_parts(r);self.assertEqual(resolve(r,r[key],parts),r[key])
        groups=[g for g in r['house_graph']['equipment_attachments'] if 'roof_xy' in g]
        self.assertTrue(groups)
        for group in groups:
            q=deepcopy(parts);p=next(p for p in q if p['name']==group['owner']);dx,dy,dz=2.,-.5,.75
            for i,d in enumerate((dx,dx,dy,dy,dz,dz)):p['box'][i]+=d
            # Floating point centre subtraction may differ from nominal
            # translation by a few ULPs; check the actual resolved offsets.
            a,b,l,u,_,top=p['box']
            offsets=((a+b)/2-group['roof_xy'][0],(l+u)/2-group['roof_xy'][1],top-group['roof_z'])
            for got,want in zip(offsets,(dx,dy,dz)):self.assertAlmostEqual(got,want)
            dx,dy,dz=offsets
            expected=deepcopy(r[key]);actual=resolve(r,r[key],q)
            for k,indices in group['records'].items():
                for i in indices:
                    if k=='gear_solids':
                        for j,d in enumerate((dx,dx,dy,dy,dz,dz)):expected[k][i]['box'][j]+=d
                    else:
                        for point in expected[k][i][:2]:
                            for j,d in enumerate((dx,dy,dz)):point[j]+=d
            self.assertEqual(actual,expected)
        self.assertEqual(r,before)
    def test_mail(self):
        for n in (44,64,80,96,112,128):
            h=next(h for h in compatible(2,'mail',n) if h.get('mail_packet'))
            self.check(generate(2,'mail',n,h['id'],19,0),'mail_packet_equipment')
    def test_liner_reefer(self):
        for kind in ('liner','reefer'):
            for n in (80,96,112,128):
                _,_,r=layout(n,0,kind,'enclosed',0);self.check(r,'frozen_freight_gear')
    def test_legacy_and_invalid(self):
        r=generate(2,'mail',96,'auto',19,0);eq=r['mail_packet_equipment'];parts=recipe_graph_parts(r);g=r['house_graph']['equipment_attachments'][0];g.pop('roof_xy')
        p=next(p for p in parts if p['name']==g['owner']);p['box'][0]+=2;p['box'][1]+=2
        self.assertEqual(resolve(r,eq,parts),eq)
        g['roof_xy']=[float('nan'),0]
        with self.assertRaises(ValueError):resolve(r,eq,parts)
        g['roof_xy']=[0,0];g['records']['gear_lines']=[]
        with self.assertRaises(ValueError):resolve(r,eq,parts)
