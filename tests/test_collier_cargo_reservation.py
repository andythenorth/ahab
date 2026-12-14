"""Graph-owned equal-length R20 hold banks, including cargo mast placement."""
from copy import deepcopy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.render_variants import task
from src.composer import generate,HULLS,hull_input
from src.render_variants import design
from src.house_design.collier_reviewed import r20_arrangements,resolved_cargo
from src.house_design.cargo_space import resolve_equal_banks
from src import deck_gear

class CollierCargo(unittest.TestCase):
    def test_reviewed_reference_and_visibility(self):
        for h in HULLS:
            layout=h.get('collier_layout_variant')
            if not layout:continue
            n=h['length_px'];s,_=hull_input(h)
            for i in range(3*len(r20_arrangements(n,layout))):
                r=generate(2,'bulker',n,h['id'],19,i,1);p=design(s,r)
                legacy=deepcopy(r);legacy['house_graph'].pop('equal_hold_reservation')
                self.assertEqual(resolved_cargo(s,r,p)['study_equal_holds'],r['study_equal_holds'])
                self.assertEqual(deck_gear.make(s,r,p),deck_gear.make(s,legacy,p))
                r['study_equal_holds']=[]
                if 'r23_cargo_x' in r:r['r23_cargo_x']=-100
                self.assertEqual(deck_gear.make(s,r,p),deck_gear.make(s,legacy,p))
    def test_edited_banks(self):
        for n in (96,112,128):
            r=generate(2,'bulker',n,f'collier-g2-{n}-r20-a',19,0,1);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
            p=design(s,r);old=resolved_cargo(s,r,p)['study_equal_holds'];edited=deepcopy(r);edited.pop('preview_parts')
            island=next(x['part'] for x in edited['house_graph']['nodes'] if x['id']=='bridge-island');island['box'][1]+=1
            q=design(s,edited)
            new=resolved_cargo(s,r,q)['study_equal_holds']
            self.assertEqual(len(new),len(old));self.assertEqual(new[0][0],old[0][0]);self.assertAlmostEqual(new[1][0]-old[1][0],1)
            self.assertEqual(len({round(b-a,7) for a,b,*_ in new}),1)
            self.assertAlmostEqual(new[2][0]-new[1][1],old[2][0]-old[1][1])
            r['overlays']=edited['overlays']=dict(hatches=True,gear=True,masts=True)
            self.assertNotEqual(deck_gear.make(s,r,p)['hatches'],deck_gear.make(s,edited,q)['hatches'])
            new_cargo=resolved_cargo(s,edited,q)
            if 'r23_cargo_x' in r:
                self.assertNotEqual(new_cargo['r23_cargo_x'],r['r23_cargo_x'])
                self.assertTrue(all(new_cargo['r23_cargo_x']+.85<a or new_cargo['r23_cargo_x']-.85>b for a,b,*_ in new))
            island['box'][1]+=100
            with self.assertRaises(ValueError):resolve_equal_banks(r['house_graph']['equal_hold_reservation'],design(s,edited))

    def test_native_hatches_and_gear_consume_graph(self):
        r=generate(2,'bulker',112,'collier-g2-112-r20-a',19,0,1)
        s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        r.update(overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic')
        edited=deepcopy(r);edited.pop('preview_parts')
        next(x['part'] for x in edited['house_graph']['nodes'] if x['id']=='bridge-island')['box'][1]+=1
        with TemporaryDirectory() as d:
            def render(recipe,label):
                root=Path(d)/label;res=task((s,idx,[recipe],['SW','W'],root));return [np.array(Image.open(root/rec['layer_dir']/'hatches.png')) for rec in res['records']],res['deck_equipment']
            a,gear=render(r,'before');b,new=render(edited,'after')
            self.assertTrue(any(not np.array_equal(x,y) for x,y in zip(a,b)))
            self.assertNotEqual(gear,new)

    def test_aft_mast_follows_machinery_even_with_unchanged_hold_capacity(self):
        r=generate(2,'bulker',112,'collier-g2-112-r20-e',19,0,1)
        s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        p=design(s,r);old=resolved_cargo(s,r,p)
        q=deepcopy(p);next(x for x in q if x['name']=='aft-machinery')['box'][0]+=1
        new=resolved_cargo(s,r,q)
        self.assertAlmostEqual(new['r23_cargo_x']-old['r23_cargo_x'],.5)
        self.assertEqual(len(new['study_equal_holds']),len(old['study_equal_holds']))
