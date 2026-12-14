"""Shared allocation, preserved frozen controls and explicit derived profile replay."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import HULLS,hull_input
from src.house_design.cargo_space import equal_hold_capacity,plan_linked_run
from src.hull_profile import move_profile_transition,resolve_profile_attachment
from src.render_variants import task,DIRS

class LinkedCargoRun(unittest.TestCase):
    def test_general_linked_run(self):
        q=plan_linked_run(10,68,[1,2,1],[[],[2],[]],[(1,4,1),(2,6,2)])
        self.assertAlmostEqual(q['length'],10)
        self.assertEqual(q['structures'],[[21,25],[50,56]])
        spans=[[b[0][0],b[-1][1]] for b in q['banks']]
        self.assertEqual(equal_hold_capacity(spans,[[],[2],[]],[1,2,1]),q['length'])
        self.assertEqual(q['banks'][-1][-1][-1],68)
        with self.assertRaises(ValueError):plan_linked_run(10,20,[1,2],[[],[2]],[(1,4,1)])
        with self.assertRaises(ValueError):plan_linked_run(10,68,[1,2],[[],[-2]],[(1,4,1)])
        with self.assertRaises(ValueError):equal_hold_capacity([(3,2)],[[]],[1])

    def test_transition_rejects_invalid_and_retains_base(self):
        base=dict(profile_x=[0,5,7,15,17,30],profile_z=[4,4,2,2,4,4],rectangular_deck_limits=[4,25],breaks=[[5,7],[15,17]])
        orig=deepcopy(base);q=move_profile_transition(base,3,3)
        self.assertEqual(q['profile_x'],[0,5,7,18,20,30]);self.assertEqual(q['breaks'],[[5,7],[18,20]])
        self.assertEqual(base,orig);self.assertEqual(q['profile_z'],base['profile_z'])
        for dx in (-10,10,float('nan')):
            with self.assertRaises(ValueError):move_profile_transition(base,3,dx)

    def test_mixed_native_replay(self):
        fixture=json.loads((Path(__file__).parent/'fixtures/collier-linked-run-0684.json').read_text())
        for hid in sorted({x['hull'] for x in fixture}):
            rows=[x for x in fixture if x['hull']==hid];s,idx=hull_input(next(h for h in HULLS if h['id']==hid));recipes=[]
            for row in rows:
                r=deepcopy(row['recipe']);r['id']=row['policy'];recipes.append(r)
            duplicate=deepcopy(recipes[-1]);duplicate['id']='same-profile';recipes.append(duplicate)
            legacy=deepcopy(recipes[0]);legacy['id']='unmarked';legacy['house_graph'].pop('hull_profile');recipes.append(legacy)
            before=deepcopy(recipes)
            with TemporaryDirectory() as tmp:
                root=Path(tmp);data=task((s,idx,recipes,DIRS,root));self.assertEqual(recipes,before)
                self.assertEqual(len(data['records']),32)
                self.assertEqual(len(list((root/'derived-hulls').iterdir())),1)
                self.assertIsNone(data['hulls_by_recipe']['reference']['profile'])
                self.assertIsNone(data['hulls_by_recipe']['unmarked']['profile'])
                self.assertEqual(data['hulls_by_recipe']['balanced'],data['hulls_by_recipe']['same-profile'])
                folder=root/data['hulls_by_recipe']['balanced']['derived_asset_dir']
                for f in ('mesh.npz','surface_ids.npy','profile.json','spec.json','headings.json',*(d+'.png' for d in DIRS)):
                    self.assertTrue((folder/f).is_file())
                expected={row['policy']:row['hashes'] for row in rows};expected.update({'same-profile':expected['balanced'],'unmarked':expected['reference']})
                for rec in data['records']:
                    with Image.open(root/rec['pixel_hint_applied']) as im:
                        assert_raster(self,im,expected[rec['cls']][rec['heading']],[hid,rec['cls'],rec['heading']])

    def test_unknown_policy_rejected(self):
        fixture=json.loads((Path(__file__).parent/'fixtures/collier-linked-run-0684.json').read_text())[0]
        s,_=hull_input(next(h for h in HULLS if h['id']==fixture['hull']));r=fixture['recipe'];base=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
        r['house_graph']['hull_profile']['index']=1
        with self.assertRaises(ValueError):resolve_profile_attachment(s,r,base)
