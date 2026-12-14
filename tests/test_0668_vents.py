"""Approved 0.6.67 swept bell-vent study, reproduced by production."""
from tests.raster_reference import assert_raster, assert_headings
import json, hashlib, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.house_design.support_geometry import part_contact
from src.render_variants import task, DIRS
from src.palette import load_palette
from ui.__main__ import overlay_options

CASES = json.loads((Path(__file__).with_name('fixtures')/'vents-0668-approved.json').read_text())

class ApprovedVentGeometry(unittest.TestCase):
    def test_contacts_and_graph(self):
        for case in CASES:
            with self.subTest(case=case):
                r=generate(2,case['family'],case['length'],'auto',case['seed'],case['ordinal'],1)
                self.assertEqual(r['freight_layout']['profile'],case['profile'])
                parts={p['name']:p for p in r['preview_parts']}
                nodes={p['id']:p['part'] for p in r['house_graph']['nodes']}
                vents=[p for p in parts.values() if p['name'].startswith('bell-vent-')]
                self.assertTrue(vents)
                for p in vents:
                    self.assertEqual(p,nodes[p['name']])
                    contact=part_contact(parts['after-store'],p)
                    self.assertIsNotNone(contact)
                    self.assertAlmostEqual(contact.offset,-.08)
                    self.assertAlmostEqual(contact.coverage,1.)
    def test_approved_rasters(self):
        for case in CASES:
            with self.subTest(case=case),TemporaryDirectory() as d:
                r=overlay_options(generate(2,case['family'],case['length'],'auto',case['seed'],case['ordinal'],1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                self.assertEqual(r['hull_id'],case['hull'])
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                result=task((s,idx,[r],DIRS,d))
                self.assertEqual({rec['heading'] for rec in result['records']},set(DIRS))
                for rec in result['records']:
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:
                        self.assertEqual(im.mode,'P')
                        self.assertEqual(im.getpalette()[:768],load_palette())
                        self.assertEqual(im.info.get('transparency'),0)
                        assert_raster(self, im, case['hashes'][rec['heading']], [case['family'],case['length'],case['profile'],case['seed'],case['ordinal'],rec['heading']])
