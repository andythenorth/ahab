"""Passenger-mail equipment authority retains reviewed fixed and moving bays."""
import unittest,json
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
from src.composer import generate, HULLS,hull_input,SIZES
from src.deck_gear import make
from src.house_design.resolved import recipe_graph_parts
from src.house_design.passenger_mail_cargo import resolve

class PassengerMailCargo(unittest.TestCase):
    def test_reference(self):
        out={}
        for n in SIZES:
            for i in range(4):
                r=generate(2,'mail',n,'passenger-mail',19,i);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));r['overlays'].update(hatches=True,gear=True,masts=True)
                ps=recipe_graph_parts(r);g=make(s,r,ps)
                out[f'{n}/{i}']=sha256(json.dumps([ps,g],sort_keys=True).encode()).hexdigest()
        self.assertEqual(out,json.loads((Path(__file__).parent/'fixtures/passenger-mail-0702.json').read_text()))
    def test_edit_replay(self):
        r=generate(2,'mail',96,'passenger-mail',19,1);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));r['overlays'].update(hatches=True,gear=True,masts=True)
        self.assertEqual(r['mail_form'],'G');parts=recipe_graph_parts(r);before=make(s,r,parts)
        old=deepcopy(r);old['house_graph'].pop('passenger_mail_cargo');self.assertEqual(make(s,old,parts),before)
        r.pop('mail_holds');r.pop('preview_parts');self.assertEqual(make(s,r,parts),before)
        rows=r['house_graph']['passenger_mail_cargo'];edited=deepcopy(parts)
        p=next(p for p in edited if p['name']=='lower-house');p['box'][1]-=.2
        # Trim the existing terminal sweep ring by the same amount, not a stale envelope.
        if 'poly' in p:
            end=parts[0]['box'][1]
            for pt in p['poly']:
                if abs(pt[0]-end)<1e-7:pt[0]-=.2
        if 'sweep' in p:
            for pt in p['sweep'][-1]:pt[0]-=.2
        holds=resolve(rows,edited,s)
        self.assertEqual(holds[0],rows[0]['hold'])
        self.assertAlmostEqual(holds[1]['crane'],rows[1]['hold']['crane']-.2)
        after=make(s,r,edited);self.assertEqual(after['hatches'][0],before['hatches'][0])
        self.assertAlmostEqual(after['hatches'][1]['box'][0],before['hatches'][1]['box'][0]-.2)
        p['box'][1]+=100
        with self.assertRaises(ValueError):make(s,r,edited)
