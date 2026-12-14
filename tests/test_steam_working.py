"""Regression contracts for the integrated steam working grammar."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from src.composer import compatible, generate, hull_input
from src.paths import APP_ROOT as ROOT
from src.sheets import ORDER, PAIR
from src.vessels import fishing


from src.house_design.material_profiles import historical_funnel_livery

class SteamWorking(unittest.TestCase):
    def test_catalogue_and_seeded_selection(self):
        ranges = {'trawler': (44, 64, 80, 96),
                  'deck-cargo': (44, 64, 80, 96, 112)}
        for family, lengths in ranges.items():
            self.assertEqual(tuple(n for n in (44,64,80,96,112,128)
                                   if compatible(2, family, n)), lengths)
            for n in lengths:
                for seed in (19, 91, 1024):
                    rs = [generate(2, family, n, 'auto', seed, i) for i in range(4)]
                    self.assertTrue(all(r['steam_working'] and r['family']==family
                                        and r['rake']==0 and not r['notch'] for r in rs))
                    self.assertEqual(rs, [generate(2, family, n, 'auto', seed, i)
                                          for i in range(4)])
                    if family=='trawler' and n==96:
                        self.assertEqual(sum(r['study_serial']=='F083' for r in rs), 1)
        for h in compatible(2, 'deck-cargo', 80):
            hull_input(h)
        hid = 'fishing-g2-80a-side-fishing-notch'
        self.assertTrue(generate(2,'deck-cargo',80,hid,19,0)['notch'])
        for seed in range(12):
            self.assertFalse(generate(2,'deck-cargo',80,'archetype:fishing-round',seed,0)['notch'])
        self.assertFalse(generate(3,'trawler',80,'auto',19,0).get('steam_working'))
        self.assertFalse(generate(3,'deck-cargo',80,'auto',19,0).get('steam_working'))

    @historical_funnel_livery()
    def test_f083_production_reference_and_layers(self):
        r=generate(2,'trawler',96,'auto',1024,0,strength=0)
        self.assertEqual(r['study_serial'],'F083')
        r['overlays']['masts']=False  # Studio navigation-mast default
        expected=json.loads((Path(__file__).parent/'fixtures/steam-working-f083.json').read_text())
        with TemporaryDirectory() as temp:
            dest=Path(temp);fishing.render(r,ORDER,dest)
            for d in ORDER:
                a=np.array(Image.open(dest/f'{d}-composite.png'))
                b=np.array(Image.open(dest/f'{d}-pixel-hinted.png'))
                self.assertEqual(hashlib.sha256(a.tobytes()).hexdigest(),expected[d])
                np.testing.assert_array_equal(a,b)
                np.testing.assert_array_equal(np.array(Image.open(dest/f'{d}-base.png')),
                    np.array(Image.open(ROOT/'vocabulary/hulls'/r['hull_id']/f'{d}.png')))

    def test_tender_preview_layers(self):
        with TemporaryDirectory() as temp:
            for n in (44,64,80,96,112):
                r=generate(2,'deck-cargo',n,'auto',1024,0)
                dest=Path(temp)/str(n);res=fishing.render(r,PAIR,dest)
                self.assertEqual(len(res['records']),2)
                for d in PAIR:
                    a=np.array(Image.open(dest/f'{d}-base.png'))
                    b=np.array(Image.open(ROOT/'vocabulary/hulls'/r['hull_id']/f'{d}.png'))
                    np.testing.assert_array_equal(a,b)
