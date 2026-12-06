import unittest

from src import deck_gear
from src.composer import HULLS, generate, hull_input
from src.house_design.resolved import build_resolved_parts


class TankerGrammarTest(unittest.TestCase):
    def test_collier_derived_split_houses(self):
        from src.house_design.tanker_g2 import check
        for length in (44,64,80,96,112,128):
            for seed in range(8):
                recipe=generate(2,'tanker',length,'auto',seed,0)
                self.assertTrue(recipe['tanker_g2'])
                parts=build_resolved_parts(recipe['house_graph'])
                self.assertEqual(parts,recipe['preview_parts'])
                spec,_=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
                self.assertTrue(check(spec,recipe))
                eq=deck_gear.make(spec,recipe,parts)
                self.assertFalse(eq['gear_lines'] or eq['gear_solids'] or eq['hatches'])
                self.assertIn(recipe['tank_deck'],('standard','parcel'))

    def test_gen3_deck_layouts_keep_the_house_aft(self):
        for ordinal, style in enumerate(('standard', 'parcel')):
            recipe = generate(3, 'tanker', 112, 'auto', 1024, ordinal)
            self.assertEqual(recipe['architecture'], 'aft house')
            self.assertEqual(recipe['tank_deck'], style)
            bridge = next(part for part in recipe['preview_parts'] if part['name'] == 'wheelhouse')
            self.assertGreater(bridge['box'][0], 112 * .6)
            spec, _ = hull_input(next(h for h in HULLS if h['id'] == recipe['hull_id']))
            recipe['overlays'] = dict(hatches=True, gear=True)
            lines = deck_gear.make(spec, recipe, recipe['preview_parts'])['gear_lines']
            self.assertTrue(lines)
            self.assertEqual(any(a[0] == b[0] for a, b, _, _ in lines), style == 'parcel')

    def test_44_uses_exact_gcv_house_without_freight_gear(self):
        from src.house_design import gcv_g2
        for seed in range(12):
            r=generate(2,'tanker',44,'auto',seed,0)
            h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
            donor=gcv_g2.compose(h,r['tanker_trial'],0,1,'auto')
            self.assertEqual(r['preview_parts'],donor['preview_parts'])
            self.assertEqual(r['architecture'],'GCV aft')
            eq=deck_gear.make(s,r,r['preview_parts'])
            self.assertFalse(eq['gear_lines'] or eq['gear_solids'] or eq['hatches'])
            self.assertTrue(all(a[:2]==b[:2] for a,b,_,_ in eq['mast_lines']))

    def test_proportions_and_mast_clearance(self):
        from src.house_design.tanker_g2 import check
        for length in (64,80,96,112,128):
            for seed in range(16):
                r=generate(2,'tanker',length,'auto',seed,0);h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                check(s,r);layout=r['tanker_layout'];a,b=layout['forward_span'];c,d=layout['aft_span'];self.assertGreaterEqual(c-b,max(8,length*.24))
                if layout['branch']=='N':self.assertLess(a,layout['shoulder']);self.assertGreater(b,layout['shoulder'])
                eq=deck_gear.make(s,r,r['preview_parts']);self.assertFalse(eq['gear_lines'] or eq['gear_solids'] or eq['hatches'])
                self.assertTrue(all(p[:2]==q[:2] for p,q,_,_ in eq['mast_lines']))
