"""Gen 2 passenger foundations and procedural generation."""
import json, unittest, hashlib
from pathlib import Path
from src.composer import HULLS, SIZES, generate, hull_input
from src.house_design.steam_pax import generate_parts
from src.house_design.resolved import build_resolved_parts
from src import deck_gear

class SteamPax026(unittest.TestCase):
    def test_all_foundations(self):
        for n in SIZES:
            for tag in 'GH':
                h=next(h for h in HULLS if h['id']==f'pax-g2-{n}-white-{tag.lower()}')
                s,_=hull_input(h)
                self.assertEqual(set(h['families']), {'pax', 'mail'})
                base=json.loads((Path(s['_hull_dir'])/'foundation.json').read_text())
                for mode in ('IJ' if tag=='G' else 'KL'):
                    count=1 if n<=64 or mode in 'IK' else 2
                    r=generate_parts(base,n,mode,42,count)
                    parts=build_resolved_parts(r['house_graph'])
                    self.assertEqual(sum('cylinder' in p for p in parts),count)
                    self.assertEqual([p for p in parts if p['name']=='lower-house' or p['name'].startswith('bulwark')],[p for p in base['preview_parts'] if p['name']=='lower-house' or p['name'].startswith('bulwark')])
                    r['overlays']=dict(hatches=True,gear=True,masts=True)
                    equipment=deck_gear.make(s,r,parts)
                    self.assertFalse(equipment['hatches'] or equipment['gear_lines'] or equipment['gear_solids'])
    def test_automatic_selection(self):
        for n in SIZES:
            r=generate(2,'pax',n,'auto',1024,0)
            self.assertTrue(r['steam_pax'])
            self.assertEqual(r['length_px'],n)
