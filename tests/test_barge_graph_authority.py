"""Reviewed barges consume graph-owned structures and gear in production."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image
from src.composer import HULLS, generate, hull_input
from src.house_design.operations import translate_assembly
from src.house_design.resolved import recipe_graph_parts
from src.render_variants import design, task


class BargeGraphAuthority(unittest.TestCase):
    def test_all_reviewed_assemblies_and_overlay_combinations(self):
        for g,n in product((2,3),(44,64,80,96,112,128)):
            r=generate(g,'barge',n,'auto',19,0,1)
            self.assertEqual(r['geometry_source'],'house_graph')
            self.assertEqual(r['preview_parts'],recipe_graph_parts(r))
            old=deepcopy(r);old.pop('geometry_source');old.pop('house_graph')
            r.pop('preview_parts')
            r=json.loads(json.dumps(r))
            for flags in product((False,True),repeat=3):
                with self.subTest(g=g,n=n,flags=flags):
                    r['overlays']=old['overlays']=dict(zip(('hatches','gear','masts'),flags))
                    self.assertEqual(design(None,r),design(None,old))
            nodes={q['id']:q for q in r['house_graph']['nodes']}
            self.assertEqual(nodes['wheelhouse']['on'],'bridge-plinth' if g==2 and n>=80 else 'aft-living-cabin')
            self.assertEqual(nodes['wheelhouse-roof']['on'],'wheelhouse')
            self.assertEqual(nodes['exhaust']['on'],'aft-living-cabin')
            self.assertEqual(nodes['exhaust']['semantic_role'],'exhaust')

    def test_mast_and_boom_follow_attachment(self):
        r=generate(2,'barge',44,'auto',19,0,1)
        old={p['name']:p for p in recipe_graph_parts(r)}
        self.assertEqual(translate_assembly(r['house_graph']['nodes'],['foremast'],dz=2),('foremast','cargo-boom'))
        new={p['name']:p for p in recipe_graph_parts(r)}
        self.assertEqual(new['foremast']['box'][4:],[z+2 for z in old['foremast']['box'][4:]])
        expected=np.array(old['cargo-boom']['sweep']);expected[...,2]+=2
        np.testing.assert_array_equal(new['cargo-boom']['sweep'],expected)
        self.assertNotIn('box',new['cargo-boom'])
        for name in old.keys()-{'foremast','cargo-boom'}:self.assertEqual(old[name],new[name])

    def test_native_graph_authority_and_attached_roof(self):
        r=generate(3,'barge',44,'auto',19,0,1)
        s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        edited=deepcopy(r)
        self.assertEqual(translate_assembly(edited['house_graph']['nodes'],['wheelhouse'],dz=2),('wheelhouse','wheelhouse-roof','aft-flagstaff'))
        no_snapshot=deepcopy(r);no_snapshot.pop('preview_parts')
        with TemporaryDirectory() as tmp:
            def render(recipe,label):
                root=Path(tmp)/label
                rec=task((s,idx,[recipe],['SW'],root))['records'][0]
                with Image.open(root/rec['pixel_hint_applied']) as im:return np.array(im)
            before=render(r,'before')
            np.testing.assert_array_equal(before,render(no_snapshot,'no-snapshot'))
            self.assertFalse(np.array_equal(before,render(edited,'edited')))

    def test_reject_invalid_sweep_and_overlay_group(self):
        r=generate(2,'barge',44,'auto',19,0,1)
        for field,value in [('sweep',[[[0,0,0]]]),('sweep',[[[0,0,0],[1,0,0],[0,1,float('nan')]]]*2)]:
            broken=deepcopy(r);node=next(q for q in broken['house_graph']['nodes'] if q['id']=='cargo-boom');node['part'][field]=value
            with self.assertRaises(ValueError):design(None,broken)
        broken=deepcopy(r);broken['house_graph']['nodes'][0]['overlay_group']='invalid'
        with self.assertRaises(ValueError):design(None,broken)
