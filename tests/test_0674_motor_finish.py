"""Owner-approved physical rail and contact treatment on Gen 3 freight."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from unittest.mock import patch
from src.composer import generate,HULLS
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

class MotorFinish(unittest.TestCase):
    def test_production_policy(self):
        for g,f,n in sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families'] if h['generation']==3 and f in ('gcv','bulker','tanker','packet')}):
            for strength in (0,1):
                r=generate(g,f,n,'auto',19,0,strength)
                self.assertEqual(r['structure_shader'],dict(physical_funnel_rails=True,funnel_contact='deep-monotone'))
    @patch('src.house_design.conventional_navigation.applies',return_value=False)
    def test_approved_native_rasters(self,_historical_navigation):
        rows=json.loads((Path(__file__).with_name('fixtures')/'motor-finish-0674-approved.json').read_text())
        for row in rows:
            with self.subTest(case=(row['family'],row['length'],row['seed'],row['ordinal'])), TemporaryDirectory() as d:
                r=overlay_options(generate(3,row['family'],row['length'],'auto',row['seed'],row['ordinal'],1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                got=go(r,Path(d),False)
                assert_headings(self, got, row['hashes'], [row[k] for k in ('family','length','seed','ordinal')])
                for _,final,mask in got.values():
                    self.assertFalse((np.isin(final,(180,181,182,184))&~mask).any())
