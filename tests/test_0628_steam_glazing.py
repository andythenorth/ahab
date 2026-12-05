"""Geometry E and independent native-face glazing regression."""
import json,unittest,copy
from pathlib import Path
from src.composer import HULLS,SIZES,generate,hull_input
from src.house_design.steam_pax import validate
from src.house_design.steam_glazing import reroll,PRODUCTION_STYLES
from src.render_variants import mesh
from src.hull import SCALE
import numpy as np

class SteamGlazing028(unittest.TestCase):
 def test_frozen_geometry(self):
  for n in SIZES:
   for tag in 'gh':
    h=next(h for h in HULLS if h['id']==f'pax-g2-{n}-white-{tag}')
    s,_=hull_input(h)
    self.assertEqual(h['steam_geometry'],'E')
    self.assertAlmostEqual(s['beam']*SCALE/h['steam_beam_ratio']-s['beam']*SCALE,2.)
    self.assertAlmostEqual(s['bow_rake_ratio']*n,.5)
 def test_seeded_geometry_and_glazing(self):
  for n in SIZES:
   for tag in 'gh':
    for seed in (0,42,1024):
     r=generate(2,'pax',n,f'pax-g2-{n}-white-{tag}',seed,1)
     validate(r);self.assertIn(r['window_style'],PRODUCTION_STYLES)
     self.assertEqual(r['preview_parts'],[x['part'] for x in r['house_graph']['nodes']])
     before=mesh(r['preview_parts'],1);old=r['window_style'];reroll(r,seed)
     self.assertNotEqual(old,r['window_style']);after=mesh(r['preview_parts'],1)
     np.testing.assert_array_equal(before.vertices,after.vertices)
     self.assertEqual(r['preview_parts'],[x['part'] for x in r['house_graph']['nodes']])
