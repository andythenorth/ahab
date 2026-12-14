"""Production fixed gear follows authored roof heights, not stale snapshots."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image
from src.composer import generate, compatible, hull_input
from src.deck_gear import make
from src.freight_layout.arrangements import layout
from src.house_design.mail_packet import arrangements
from src.house_design.equipment_attachments import resolve
from src.house_design.operations import translate_assembly
from src.house_design.resolved import recipe_graph_parts
from src.render_variants import task


class EquipmentAttachments(unittest.TestCase):
    def test_all_mail_templates(self):
        for n in (44,64,80,96,112,128):
            h=next(h for h in compatible(2,'mail',n) if h.get('mail_packet'))
            for i in range(len(arrangements(h))):
                r=generate(2,'mail',n,h['id'],1024,i)
                self.check_group(r,'mail_packet_equipment',0)

    def test_all_freight_layouts(self):
        for n,slot,kind,mode,profile in product((80,96,112,128),range(4),('liner','reefer'),('flat','enclosed'),range(3)):
            _,_,r=layout(n,slot,kind,mode,profile)
            r['geometry_source']='house_graph'
            for i in range(len(r['house_graph']['equipment_attachments'])):
                self.check_group(r,'frozen_freight_gear',i)
            groups=r['house_graph']['equipment_attachments']
            self.assertEqual(sum('crane-plinth' in g['owner'] for g in groups),len(r['study_equipment']['cranes']))
            self.assertEqual(any(g['owner']=='enclosed-poop' for g in groups),mode=='enclosed')

    def check_group(self,r,key,i):
        original=deepcopy(r)
        groups=r['house_graph']['equipment_attachments'];group=groups[i]
        self.assertEqual(resolve(r,r[key]),r[key])
        edited=json.loads(json.dumps(r));edited.pop('preview_parts')
        node=next(q for q in edited['house_graph']['nodes'] if q['id']==group['owner'])
        # Test a roof-height change directly, including a swept horizontal roof.
        node['part']['box'][5]+=2
        if 'sweep' in node['part']:
            old=group['roof_z']
            for ring in node['part']['sweep']:
                for pt in ring:
                    if abs(pt[2]-old)<1e-7: pt[2]+=2
        result=resolve(edited,edited[key]);expected=deepcopy(edited[key])
        delta=node['part']['box'][5]-group['roof_z']
        for name,indices in group['records'].items():
            for j in indices:
                row=expected[name][j]
                if name=='gear_solids':row['box'][4]+=delta;row['box'][5]+=delta
                else:
                    for pt in row[:2]:pt[2]+=delta
        self.assertEqual(result,expected)
        self.assertEqual(r,original)

    def test_production_renderer_and_overlays(self):
        for family in ('mail','packet','reefer'):
            with self.subTest(family=family),TemporaryDirectory() as tmp:
                n=96;choice=next(h['id'] for h in compatible(2,family,n) if h.get('mail_packet')) if family=='mail' else 'auto'
                r=generate(2,family,n,choice,19,0,1)
                h=next(h for h in compatible(2,family,n) if h['id']==r['hull_id']);s,idx=hull_input(h)
                r.update(pixel_hints='semantic',overlays=dict(hatches=True,gear=True,masts=True))
                edited=deepcopy(r);edited.pop('preview_parts');group=r['house_graph']['equipment_attachments'][0]
                node=next(q for q in edited['house_graph']['nodes'] if q['id']==group['owner']);node['part']['box'][5]+=2
                for flags in product((False,True),repeat=3):
                    edited['overlays']=r['overlays']=dict(zip(('hatches','gear','masts'),flags))
                    legacy=deepcopy(r);legacy['house_graph'].pop('equipment_attachments');legacy['house_graph'].pop('freight_cargo',None)
                    self.assertEqual(make(s,r,recipe_graph_parts(r)),make(s,legacy,recipe_graph_parts(legacy)))
                    new=make(s,edited,recipe_graph_parts(edited))
                    if not flags[0]:self.assertFalse(new['hatches'])
                    if not flags[1]:self.assertFalse(new['gear_solids'] or new['gear_lines'])
                    if family!='mail' and not flags[2]:self.assertFalse(new['mast_lines'])
                def render(recipe,label):
                    root=Path(tmp)/label;res=task((s,idx,[recipe],['SW'],root));row=res['records'][0]
                    with Image.open(root/row['pixel_hint_applied']) as im:return np.array(im),res['deck_equipment']
                before,gear=render(r,'before');after,changed=render(edited,'after')
                self.assertNotEqual(gear,changed);self.assertFalse(np.array_equal(before,after))

    def test_bad_attachment_fails(self):
        r=generate(2,'mail',96,'auto',19,0,1);key='mail_packet_equipment'
        for change in ('missing','duplicate','index','height'):
            edited=deepcopy(r);groups=edited['house_graph']['equipment_attachments']
            if change=='missing':groups[0]['owner']='missing'
            if change=='duplicate':groups.append(deepcopy(groups[0]))
            if change=='index':groups[0]['records']['mast_lines']=[-1]
            if change=='height':groups[0]['roof_z']=float('nan')
            with self.assertRaises(ValueError):resolve(edited,edited[key])
