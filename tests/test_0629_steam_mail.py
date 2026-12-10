"""Reviewed sectional mail topology, shared hulls and independent glazing."""
import unittest
import numpy as np
from src.composer import compatible,generate,SIZES,hull_input
from src.house_design.steam_mail import eligible_modes,reroll
from src.house_design.resolved import build_resolved_parts
from src.render_variants import mesh

class SteamMail029(unittest.TestCase):
 def test_shared_hulls(self):
  for n in SIZES:
   pax={h['id'] for h in compatible(2,'pax',n) if h.get('steam_pax')}
   self.assertEqual({h['id'] for h in compatible(2,'mail',n) if h.get('steam_pax')},pax)
   self.assertEqual(len(pax),2)
   for h in compatible(2,'mail',n):hull_input(h)
 def test_production_grammar(self):
  for n in SIZES:
   for h in compatible(2,'mail',n):
    if not h.get('steam_pax'):continue
    modes=set()
    for i in range(len(eligible_modes(n))):
     r=generate(2,'mail',n,h['id'],1024,i)
     self.assertTrue(r['steam_mail']);modes.add(r['mail_form'])
     self.assertIn(len(r['mail_holds']),(1,2))
     self.assertEqual(r['preview_parts'],build_resolved_parts(r['house_graph']))
     before=mesh(r['preview_parts'],1);style=r['window_style'];reroll(r,3)
     self.assertNotEqual(style,r['window_style'])
     np.testing.assert_array_equal(before.vertices,mesh(r['preview_parts'],1).vertices)
     self.assertEqual(r['preview_parts'],build_resolved_parts(r['house_graph']))
    self.assertEqual(modes,set(eligible_modes(n)))
