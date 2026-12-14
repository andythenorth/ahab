"""Approved Gen 4 P033 trial, exact indexed rasters and bounded generation."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.composer import HULLS, generate, hull_input
from src.render_variants import design
from src.vessels import gen4_cargo
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

SIZES=(44,64,80,96,112,128)

class Gen4Helm(unittest.TestCase):
    def test_approved_rasters(self):
        refs=json.loads((Path(__file__).with_name('fixtures')/'helm-0680-approved.json').read_text())
        for key,modes in refs.items():
            f,n=key.split('-')
            for mode,expected in modes.items():
                with self.subTest(f=f,n=n,mode=mode), TemporaryDirectory() as d:
                    with patch.object(gen4_cargo,'helm_mode',return_value=mode), patch.object(gen4_cargo,'weatherdeck_finish',return_value={}), patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',None):
                        r=generate(4,f,int(n),'auto',19,0,1)
                    r=overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                    got=go(r,Path(d),False)
                    assert_headings(self, got, expected, [key,mode])
    def test_all_arrangement_pairs_and_hatch_rerolls(self):
        for f in ('gcv','bulker'):
            for n in SIZES:
                for seed in (19,23,1,99):
                    pairs=set()
                    for i in range(9):
                        r=generate(4,f,n,'auto',seed,i,1);pairs.add((r['architecture'],r['primitive_ids']['helm']))
                        self.assertEqual(r,generate(4,f,n,'auto',seed,i,1))
                        s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                        r['overlays']=dict(hatches=True,gear=True,masts=True);ps=design(s,r)
                        for hs in (0,1,37,93):
                            r['hatch_seed']=hs;self.assertTrue(gen4_cargo.equipment(s,r,ps)['hatches'])
                    self.assertEqual(len(pairs),9)
    def test_reference_strength(self):
        for n in SIZES:
            for f in ('gcv','bulker'):
                r=generate(4,f,n,'auto',19,0,0)
                self.assertEqual(r['primitive_ids']['helm'],'reference')
                self.assertEqual(r['architecture'],'anchor')
