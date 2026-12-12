"""Approved funnel-occlusion rail correction and extended same-policy samples."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.render_variants import task, DIRS
from ui.__main__ import overlay_options

CASES=json.loads((Path(__file__).with_name('fixtures')/'rails-0663.json').read_text())

class FunnelRailRegression(unittest.TestCase):
    def check_cases(self, reviewed):
        for case in CASES:
            if case['reviewed'] != reviewed: continue
            with self.subTest(case=case['family'],length=case['length'],seed=case['seed'],ordinal=case['ordinal']),TemporaryDirectory() as d:
                r=overlay_options(generate(2,case['family'],case['length'],'auto',case['seed'],case['ordinal'],1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                # Historical rail-only reference, before the separately approved contact pass.
                r.get('structure_shader', {}).pop('funnel_contact', None)
                self.assertEqual(r['hull_id'],case['hull'])
                self.assertEqual(r['architecture'],case['architecture'])
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                result=task((s,idx,[r],DIRS,d))
                self.assertEqual({rec['heading'] for rec in result['records']},set(DIRS))
                for rec in result['records']:
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:
                        self.assertEqual(hashlib.sha256(im.tobytes()).hexdigest(),case['hashes'][rec['heading']])
    def test_approved_rail_study(self): self.check_cases(True)
    def test_extended_rail_samples(self): self.check_cases(False)
