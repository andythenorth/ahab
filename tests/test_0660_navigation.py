"""Owner-approved 0.6.59 navigation study, active since 0.6.60."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.design_quality import navigation_detail_findings
from src.render_variants import task, DIRS
from ui.__main__ import overlay_options

CASES = json.loads((Path(__file__).with_name('fixtures')/'ropax-0660-approved.json').read_text())

from src.house_design.material_profiles import historical_funnel_livery

class ApprovedNavigation(unittest.TestCase):
    @historical_funnel_livery()
    def test_approved_architectures(self):
        for case in CASES:
            with self.subTest(architecture=case['architecture'], length=case['length']), TemporaryDirectory() as d:
                r = overlay_options(generate(3,'ropax',case['length'],'auto',case['seed'],case['ordinal'],1),
                                    {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                self.assertEqual(r['hull_id'],case['hull'])
                self.assertEqual(r['architecture'],case['architecture'])
                r['_audit_design']=True
                # Verify cached trial masks against actual painting for two
                # representative layouts, with and without a forward shoulder.
                if case['architecture'] in ('Coastal','Low-coastal'):
                    r['_verify_navigation_masks']=True
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                result=task((s,idx,[r],DIRS,d))
                self.assertEqual(result['validation'][r['id']]['navigation'],case['plan'])
                for record in result['records']:
                    hd=record['heading']
                    with Image.open(Path(d)/record['pixel_hint_applied']) as im:
                        self.assertEqual(hashlib.sha256(im.tobytes()).hexdigest(),case['hashes'][hd])
                    evidence=record['design_navigation']
                    self.assertFalse(any(f.status=='fail' for f in navigation_detail_findings(evidence,hd)))
                    visible=[q for q in evidence if q['visible']]
                    self.assertEqual(len(visible),int(hd in ('NE','N','E','SW','S','W')))
                    self.assertTrue(all(len(q['backing'])==2 for q in visible))
