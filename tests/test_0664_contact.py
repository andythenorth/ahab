"""Owner-approved 0.6.63 Gen 2 tanker, liner and reefer contact study."""
from tests.raster_reference import assert_raster, assert_headings
from tests.vent_history import historical_vent_geometry
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.design_quality import contact_findings
from src.render_variants import task, DIRS
from ui.__main__ import overlay_options

CASES = json.loads((Path(__file__).with_name('fixtures')/'contact-0664-approved.json').read_text())

from src.house_design.material_profiles import historical_funnel_livery

class ApprovedFreightContact(unittest.TestCase):
    @historical_vent_geometry()
    @historical_funnel_livery()
    def test_approved_rasters(self):
        for case in CASES:
            with self.subTest(case=case['length'], seed=case['seed'], ordinal=case['ordinal']), TemporaryDirectory() as d:
                r=overlay_options(generate(2,case['family'],case['length'],'auto',case['seed'],case['ordinal'],1),
                                  {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                self.assertEqual(r['hull_id'],case['hull'])
                self.assertEqual(r['architecture'],case['architecture'])
                self.assertEqual(r['structure_shader']['funnel_contact'],'deep-monotone')
                r['_audit_design']=True
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                result=task((s,idx,[r],DIRS,d))
                self.assertEqual({rec['heading'] for rec in result['records']},set(DIRS))
                for rec in result['records']:
                    hd=rec['heading']
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:
                        assert_raster(self, im, case['hashes'][hd], [case['family'],case['length'],case['seed'],case['ordinal'],hd])
                        self.assertEqual(hashlib.sha256(bytes(im.getpalette())).hexdigest(),case['palette_sha256'])
                    self.assertFalse(any(f.status=='fail' for f in contact_findings(rec.get('design_contact'),hd)))
