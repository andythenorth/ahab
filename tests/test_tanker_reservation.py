"""Graph-owned tanker deck clearances and actual fitting decal consumption."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
import numpy as np
from PIL import Image
from src.composer import HULLS,generate,hull_input
from src.house_design.tanker_g2 import tank_deck_bounds,station_coordinates,equipment
from src.render_variants import design,task,DIRS
from ui.__main__ import overlay_options

class TankerReservation(unittest.TestCase):
    def test_exact_reference_and_legacy(self):
        for n in (44,64,80,96,112,128):
            for seed in (1,19,23,99):
                for i in (0,1):
                    r=generate(2,'tanker',n,'auto',seed,i,1);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));parts=design(s,r)
                    old=deepcopy(r);old['house_graph'].pop('tank_deck_reservation')
                    self.assertEqual(tank_deck_bounds(r,parts),tank_deck_bounds(old,parts))
                    self.assertEqual(station_coordinates(s,r,parts),r['tanker_stations'])
                    for ms in (0,1,37):
                        r['mast_seed']=old['mast_seed']=ms
                        self.assertEqual(equipment(s,r,parts),equipment(s,old,parts))
                    r.pop('tanker_layout');r.pop('tanker_stations')
                    self.assertEqual(station_coordinates(s,r,parts),old['tanker_stations'])
                    self.assertEqual(equipment(s,r,parts),equipment(s,old,parts))

    def test_changed_edges_drive_real_decal_and_mast_placement(self):
        n=96;r=overlay_options(generate(2,'tanker',n,'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'});s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        r['mast_study']='deck';q=deepcopy(r)
        # Coherently move aft assembly parts forwards by 2 native units. This
        # is a test edit of the authored graph, not a general edit API.
        nodes=q['house_graph']['nodes'];moving={'aft-machinery','stern-room'}
        for node in nodes:
            if node['on'] in moving:moving.add(node['id'])
            if node['id'] not in moving:continue
            p=node['part']
            if 'box' in p:
                p['box'][:2]=[x-2 for x in p['box'][:2]]
                if 'poly' in p:p['poly']=[[x-2,y] for x,y in p['poly']]
                if 'sweep' in p:p['sweep']=[[[x-2,y,z] for x,y,z in ring] for ring in p['sweep']]
            elif 'cylinder' in p:p['cylinder'][0]-=2
        ps=design(s,q);before=tank_deck_bounds(r,design(s,r));after=tank_deck_bounds(q,ps)
        self.assertEqual(after[:2],before[:2]);self.assertAlmostEqual(after[2],before[2]-2)
        self.assertNotEqual(station_coordinates(s,q,ps),r['tanker_stations'])
        self.assertNotEqual(equipment(s,r,design(s,r))['mast_lines'],equipment(s,q,ps)['mast_lines'])
        stale=deepcopy(q);stale['house_graph'].pop('tank_deck_reservation')
        # Same edited geometry, equipment hidden, only deck fitting placement differs.
        for v in (q,stale):v['overlays']['masts']=False
        with TemporaryDirectory() as d:
            def render(recipe,label):
                root=Path(d)/label;result=task((s,idx,[recipe],DIRS,root));out={}
                for rec in result['records']:
                    with Image.open(root/rec['pixel_hint_details']['fittings']) as im:out[rec['heading']]=np.array(im)
                return out
            a,b=render(q,'owned'),render(stale,'fixed');self.assertTrue(any(not np.array_equal(a[k],b[k]) for k in a))
