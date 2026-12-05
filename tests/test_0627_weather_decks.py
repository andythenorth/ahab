"""Revised steam passenger foundations and retired family-study switch."""
import json, unittest
from pathlib import Path
from src.composer import HULLS, SIZES, generate, hull_input
from src.house_design.steam_pax import generate_parts, validate
from src.house_design.steam_weather import revise_foundation, REDUCTION, INSET
from src.house_design.operations import top, bottom
from src.house_design.resolved import build_resolved_parts
from src import deck_gear

class WeatherDecks(unittest.TestCase):
    def test_all_foundations(self):
        for n in SIZES:
            for tag in 'GH':
                h=next(h for h in HULLS if h['id']==f'pax-g2-{n}-white-{tag.lower()}')
                s,_=hull_input(h)
                base=json.loads((Path(s['_hull_dir'])/'foundation.json').read_text())
                old=next(p for p in base['preview_parts'] if p['name']=='lower-house')
                for mode in ('IJ' if tag=='G' else 'KL'):
                    count=1 if n<=64 or mode in 'IK' else 2
                    r=generate_parts(revise_foundation(base,n),n,mode,42,count)
                    ps=build_resolved_parts(r['house_graph']);validate(r)
                    low=next(p for p in ps if p['name']=='lower-house')
                    self.assertAlmostEqual(top(old)-top(low),REDUCTION[n])
                    self.assertEqual(low['poly'],old['poly'])
                    self.assertIn('centred_storey',low['house_decals'])
                    decks=[p for p in ps if p['name'].startswith('weather-deck-')]
                    self.assertEqual(len(decks),2)
                    for p in decks:
                        self.assertLess(top(p),top(low)-.12)
                        self.assertEqual(p['house_decals']['edge_inset'],INSET[n])
                    r['overlays']=dict(hatches=True,gear=True,masts=True)
                    eq=deck_gear.make(s,r,ps)
                    self.assertFalse(eq['hatches'] or eq['gear_lines'] or eq['gear_solids'])
                    self.assertTrue(eq['mast_lines'])
    def test_automatic_seeded(self):
        for n in SIZES:
            for seed in (0,42,1024):
                r=generate(2,'pax',n,'auto',seed,1)
                self.assertEqual(r['weather_deck_revision'],dict(reduction=REDUCTION[n],inset=INSET[n]))
                validate(r)
    def test_former_study_rules(self):
        for g,f,n in ((2,'mail',96),(3,'mail',96),(3,'pax',96),(3,'packet',112),(3,'deck-cargo',112),(4,'deck-cargo',96)):
            r=generate(g,f,n,'auto',1024,0)
            self.assertTrue(r['family_grammar'])
            if f in ('mail','pax'):self.assertEqual(r['decal_style'],'grouped-bays')
            if f=='mail':self.assertEqual(r['gear_style_override'],'derrick' if g==2 else 'crane')
            if f=='deck-cargo':self.assertTrue(r['study_service_marks'])
        self.assertNotIn('familystudy',(Path(__file__).resolve().parents[1]/'ui/index.html').read_text())
