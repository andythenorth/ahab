"""Independent M11-M22 reference and graph-only cargo relocation tests."""
import json, unittest
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from src.composer import generate,compatible,hull_input,SIZES
from src.house_design.mail_packet import arrangements
from src.house_design.resolved import recipe_graph_parts
from src.house_design.equipment_attachments import translate_mast_foot
from src.deck_gear import make

class GearedMailCargo(unittest.TestCase):
    def test_reference(self):
        actual={}
        for n in SIZES:
            h=next(h for h in compatible(2,'mail',n) if h.get('mail_packet'));s,_=hull_input(h)
            for i in range(len(arrangements(h))):
                r=generate(2,'mail',n,h['id'],19,i);r['overlays'].update(hatches=True,gear=True,masts=True)
                ps=recipe_graph_parts(r);g=make(s,r,ps)
                actual[f'{n}/{r["mail_form"]}']=sha256(json.dumps([ps,g],sort_keys=True).encode()).hexdigest()
        self.assertEqual(actual,json.loads((Path(__file__).parent/'fixtures/mail-0702-cargo.json').read_text()))

    def test_graph_move_and_replay(self):
        h=next(h for h in compatible(2,'mail',96) if h.get('mail_packet'));s,_=hull_input(h)
        r=next(r for i in range(len(arrangements(h))) if (r:=generate(2,'mail',96,h['id'],19,i))['mail_form']=='M22')
        r['overlays'].update(hatches=True,gear=True,masts=True);g=make(s,r,recipe_graph_parts(r))
        legacy=deepcopy(r);legacy['house_graph'].pop('mail_cargo');self.assertEqual(make(s,legacy,recipe_graph_parts(legacy)),g)
        q=deepcopy(r);q.pop('mail_holds');q.pop('preview_parts')
        self.assertEqual(make(s,q,recipe_graph_parts(q)),g)
        p=next(n['part'] for n in q['house_graph']['nodes'] if n['id']=='forecastle-house')
        translate_mast_foot(p,.5,0);e=make(s,q,recipe_graph_parts(q));row=q['house_graph']['mail_cargo'][0]
        for key in ('hatches','gear_solids'):
            for i in row['records'][key]:
                for j in (0,1):self.assertAlmostEqual(e[key][i]['box'][j],g[key][i]['box'][j]+.5)
        for key in ('gear_lines','mast_lines'):
            for i in row['records'][key]:
                for j in (0,1):self.assertAlmostEqual(e[key][i][j][0],g[key][i][j][0]+.5)
        self.assertEqual(e['mast_lines'][2:],g['mast_lines'][2:])
        translate_mast_foot(p,40,0)
        with self.assertRaises(ValueError):make(s,q,recipe_graph_parts(q))
