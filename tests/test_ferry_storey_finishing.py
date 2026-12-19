"""Production consumers of authored storeys and helm roles, not just metadata."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from PIL import Image
from src.composer import generate, compatible, hull_input
from src.render_variants import design, mesh, task
from src.house_design.decals import paint_ferry_faces
from src import deck_gear


class FerryStoreyFinishing(unittest.TestCase):
    def test_two_occupied_levels_and_blank_gap(self):
        # Synthetic face samples exercise the procedural rule independently of
        # raster projection. Native renderer consumption is tested below.
        x,z=np.meshgrid(np.arange(0,24,.25),np.arange(0,10,.25))
        world=np.stack((x,np.zeros_like(x),z),axis=-1)
        hits=np.ones(x.shape,int);normals=np.zeros_like(world);normals[...,1]=1
        part=dict(name='saloon',box=[0,24,0,5,0,10],ferry_decal={'role':'saloon'})
        def paint(levels):
            p=np.full(x.shape,9,np.uint8);w=np.zeros(x.shape,bool)
            paint_ferry_faces(p,hits,normals,world,[part],w,storeys_by_part=levels)
            return p,w
        base,base_w=paint(None)
        one,one_w=paint({'saloon':((0,10),)})
        np.testing.assert_array_equal(base,one);np.testing.assert_array_equal(base_w,one_w)
        multi,multi_w=paint({'saloon':((0,4),(6,10))})
        self.assertTrue(multi_w[z<4].any());self.assertTrue(multi_w[z>6].any())
        # All actual pane pixels must use the dedicated window colours, and
        # no other pixels may be mistaken for glazing, including doors.
        for raster,mask in ((base,base_w),(one,one_w),(multi,multi_w)):
            np.testing.assert_array_equal(np.isin(raster,(16,17,18,19)),mask)
        gap=(z>=4)&(z<=6)
        self.assertFalse(multi_w[gap].any())
        self.assertTrue(np.all(multi[gap]==9))

    def test_storey_graph_edit_changes_only_paint(self):
        r=generate(3,'roro',96,'auto',19,0,0)
        h=next(h for h in compatible(3,'roro',96) if h['id']==r['hull_id']);s,idx=hull_input(h)
        r.update(pixel_hints='semantic',deck_colour='grey',overlays=dict(hatches=False,gear=False,masts=False))
        changed=copy.deepcopy(r)
        node=next(q for q in changed['house_graph']['nodes'] if q['semantic_role']=='saloon')
        lo,hi=node['storeys'][0]['z'];node['storeys'][0]['z']=[lo,hi-1.25]
        self.assertEqual(r['preview_parts'],changed['preview_parts'])
        self.assertEqual(design(s,r),design(s,changed))
        with TemporaryDirectory() as tmp:
            def render(recipe,label):
                root=Path(tmp)/label;rec=task((s,idx,[recipe],['SW'],root))['records'][0]
                with Image.open(root/rec['pixel_hint_applied']) as im:return np.array(im)
            a=render(r,'baseline');b=render(changed,'changed')
            self.assertFalse(np.array_equal(a,b));np.testing.assert_array_equal(a!=0,b!=0)

    def test_mast_attachment_uses_semantic_helm_identity(self):
        r=generate(3,'pax',96,'auto',19,0,0)
        h=next(h for h in compatible(3,'pax',96) if h['id']==r['hull_id']);s,_=hull_input(h)
        r['overlays']=dict(hatches=False,gear=False,masts=True)
        original=deck_gear.make(s,r,design(s,r));self.assertTrue(original['mast_lines'])
        changed=copy.deepcopy(r);nodes=changed['house_graph']['nodes']
        helm=next(q for q in nodes if q['semantic_role']=='wheelhouse');old=helm['id'];helm['id']=helm['part']['name']='navigation-cabin'
        for node in nodes:
            if node['on']==old:node['on']=helm['id']
            if 'also_on' in node:node['also_on']=[helm['id'] if x==old else x for x in node['also_on']]
        self.assertEqual(original,deck_gear.make(s,changed,design(s,changed)))
        # A graph-only edit to the occupied roof moves the attached mast.
        from src.house_design.operations import translate_assembly
        translate_assembly(nodes,[helm['id']],dz=1)
        moved=deck_gear.make(s,changed,design(s,changed))
        self.assertAlmostEqual(moved['mast_lines'][0][0][2]-original['mast_lines'][0][0][2],1)
