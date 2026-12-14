"""Graph-owned cargo space drives the actual equipment and native hatch layer."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from src.composer import generate, HULLS, hull_input
from src import deck_gear
from src.house_design.cargo_space import resolve_forward, remap_held_cargo
from src.render_variants import design, task

SIZES=(44,64,80,96,112,128)
FAMILIES=((2,'gcv'),(4,'gcv'),(4,'bulker'))


def recipe(g,f,n,seed=23,i=1):
    r=generate(g,f,n,'auto',seed,i,1)
    r.update(overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm')
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    return r,s,idx


def move_house(r,dx):
    """Test-only coherent longitudinal edit, not a general transform API."""
    for node in r['house_graph']['nodes']:
        if 'span' in node:
            node['span']=[x+dx for x in node['span']]
        else:
            p=node['part']
            if 'box' in p:
                p['box'][:2]=[x+dx for x in p['box'][:2]]
                if 'poly' in p:p['poly']=[[x+dx,y] for x,y in p['poly']]
                if 'gcv_paint' in p:p['gcv_paint']['outline']=[[x+dx,y,z] for x,y,z in p['gcv_paint']['outline']]
            else:p['cylinder'][0]+=dx


class CargoReservations(unittest.TestCase):
    def test_reference_equivalence_and_rerolls(self):
        # Three arrangements per size, including nonzero independent rerolls.
        for g,f in FAMILIES:
            for n in SIZES:
                for i in range(3):
                    r,s,_=recipe(g,f,n,i=i)
                    legacy=deepcopy(r);legacy['house_graph'].pop('cargo_reservation')
                    for seeds in ({},dict(hatch_seed=37,gear_seed=93,mast_seed=2)):
                        for q in (r,legacy):q.update(seeds)
                        a=deck_gear.make(s,r,design(s,r));b=deck_gear.make(s,legacy,design(s,legacy))
                        self.assertEqual(a,b,(g,f,n,i,seeds))
                    roundtrip=json.loads(json.dumps(r));del roundtrip['preview_parts']
                    self.assertEqual(deck_gear.make(s,r,design(s,r)),deck_gear.make(s,roundtrip,design(s,roundtrip)))

    def test_gen4_envelope_is_authoritative(self):
        for f in ('gcv','bulker'):
            r,s,_=recipe(4,f,96);old=deck_gear.make(s,r,design(s,r))
            del r['cargo_envelope'];del r['preview_parts']
            self.assertEqual(old,deck_gear.make(s,r,design(s,r)))
            for delta in (-1,1):
                q=deepcopy(r);move_house(q,delta)
                new=deck_gear.make(s,q,design(s,q));a=[p for p in old['hatches'] if p['name'].startswith('coaming')];b=[p for p in new['hatches'] if p['name'].startswith('coaming')]
                self.assertEqual(len(a),len(b));self.assertEqual(a[0]['box'][0],b[0]['box'][0]);self.assertAlmostEqual(b[-1]['box'][1]-a[-1]['box'][1],delta)
                self.assertEqual(new['gear_solids'],old['gear_solids'])
                q['overlays']['hatches']=False
                hidden=deck_gear.make(s,q,design(s,q));self.assertFalse(hidden['hatches']);self.assertEqual(hidden['gear_lines'],new['gear_lines']);self.assertEqual(hidden['mast_lines'],new['mast_lines'])

    def test_gcv_preserves_hold_gaps_and_remaps_gear(self):
        r,s,_=recipe(2,'gcv',96);e=r['study_equipment'];d=r['house_graph']['cargo_reservation']
        parts=design(s,r);old=resolve_forward(d,parts,96)
        self.assertIs(remap_held_cargo(e,old),e)
        q=deepcopy(r);move_house(q,-1);ps=design(s,q);new=resolve_forward(d,ps,96);mapped=remap_held_cargo(e,new)
        self.assertAlmostEqual(new[1],old[1]-1);self.assertEqual(new[0],old[0])
        self.assertEqual(len(e['holds']),len(mapped['holds']))
        for i in range(len(e['holds'])-1):self.assertAlmostEqual(e['holds'][i+1][0]-e['holds'][i][1],mapped['holds'][i+1][0]-mapped['holds'][i][1])
        self.assertAlmostEqual(e['holds'][0][0],mapped['holds'][0][0]);self.assertAlmostEqual(e['holds'][-1][1]-1,mapped['holds'][-1][1])
        self.assertEqual([m['height'] for m in e['masts']],[m['height'] for m in mapped['masts']])
        for m in mapped['masts']:
            self.assertTrue(all(not a-.5<m['x']<b+.5 for a,b in mapped['holds']))
        self.assertNotEqual(deck_gear.make(s,r,parts)['hatches'],deck_gear.make(s,q,ps)['hatches'])
        self.assertNotEqual(deck_gear.make(s,r,parts)['gear_lines'],deck_gear.make(s,q,ps)['gear_lines'])

    def test_invalid_reserve_fails(self):
        r,s,_=recipe(4,'gcv',96);ps=design(s,r);d=r['house_graph']['cargo_reservation']
        for change in (dict(owner='missing'),dict(reference_x=float('nan')),dict(start=80),dict(end_limit=1)):
            with self.assertRaises(ValueError):resolve_forward(dict(d,**change),ps,96)
        e=recipe(2,'gcv',96)[0]['study_equipment']
        with self.assertRaises(ValueError):remap_held_cargo(e,(e['spans'][0][0],e['spans'][0][0]+2))

    def test_native_hatch_layer_consumes_graph(self):
        for g,f in FAMILIES:
            r,s,idx=recipe(g,f,96);q=deepcopy(r);move_house(q,-2);q.pop('preview_parts')
            with TemporaryDirectory() as tmp:
                def render(r,label):
                    root=Path(tmp)/label;rec=task((s,idx,[r],['SW','W'],root))['records']
                    return {v['heading']:np.array(Image.open(root/v['layer_dir']/'hatches.png')) for v in rec}
                a,b=render(r,'a'),render(q,'b')
                self.assertTrue(any(not np.array_equal(a[k],b[k]) for k in a),(g,f))
