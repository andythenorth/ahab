"""Historical RoPax silhouettes and approved 0.6.60 navigation fixtures."""
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from src.composer import compatible, generate, hull_input
from src.house_design.ropax import OPTIONS, compose
from src.house_design.resolved import build_resolved_parts
from src.render_variants import task, DIRS
from src.sheets import write_layer_sheets, write_sheet
from src.pixel_hints import apply_overlay
from src.design_quality import navigation_detail_findings

FIXTURES = Path(__file__).with_name('fixtures')


from src.house_design.material_profiles import historical_funnel_livery

class RoPax0634(unittest.TestCase):
    def test_eligibility_and_branch_reachability(self):
        for g in (2, 3, 4):
            for n in (44, 64, 80, 96, 112, 128):
                self.assertEqual(bool(compatible(g, 'ropax', n)), g == 3 and n >= 80)
        for n, branches in OPTIONS.items():
            recipes = [generate(3, 'ropax', n, 'auto', 1024, i) for i in range(len(branches))]
            self.assertEqual({r['architecture'] for r in recipes}, set(branches))
            for i, r in enumerate(recipes):
                self.assertEqual(r, generate(3, 'ropax', n, 'auto', 1024, i))
                self.assertEqual(r['preview_parts'], build_resolved_parts(r['house_graph']))
                self.assertEqual(r['house_graph']['layout']['decision_order'][1], 'bridge anchor')

    @historical_funnel_livery()
    def test_reference_sprites_and_layer_contracts(self):
        hashes = json.loads((FIXTURES/'ropax-0660-navigation-hashes.json').read_text())
        for n in OPTIONS:
            with self.subTest(length=n), TemporaryDirectory() as d:
                folder = Path(d)
                h = compatible(3, 'ropax', n)[0]
                spec, headings = hull_input(h)
                recipe = compose(h, 1, 0, reference=True)
                recipe['_audit_design'] = True
                result = task((spec, headings, [recipe], DIRS, d))
                records = result['records']
                self.assertEqual(len(records), 8)
                for record in records:
                    hd = record['heading']
                    load = lambda p: np.asarray(Image.open(p))
                    actual = load(folder/record['pixel_hint_applied'])
                    name = f'ropax-0634-{n}-{hd}.png'
                    # Keep original fixtures as historical geometry evidence.
                    np.testing.assert_array_equal(actual != 0, load(FIXTURES/name) != 0)
                    self.assertEqual(hashlib.sha256(actual.tobytes()).hexdigest(), hashes[name])
                    findings = navigation_detail_findings(record['design_navigation'], hd)
                    self.assertFalse(any(f.status == 'fail' for f in findings))
                    if hd in ('NE','N','E','SW','S','W'):
                        visible = [q for q in record['design_navigation'] if q['visible']]
                        self.assertEqual(len(visible), 1)
                        self.assertGreaterEqual(len(visible[0]['backing']), 1)
                    np.testing.assert_array_equal(actual, apply_overlay(load(folder/record['file']), load(folder/record['pixel_hint_overlay'])))
                write_sheet({r['heading']:folder/r['pixel_hint_applied'] for r in records}, folder/'production.png')
                write_layer_sheets(records, folder, folder/'rows')
                bridge = result['validation'][recipe['id']]['bridge']
                self.assertTrue(bridge['side']['count'] >= 1 and bridge['front']['count'] >= 1)
                self.assertEqual(bridge['side']['defect'], 0)
                self.assertEqual(bridge['front']['defect'], 0)

    def test_hint_off_and_legacy_family(self):
        n=80;h=compatible(3,'ropax',n)[0];s,idx=hull_input(h)
        recipe=generate(3,'ropax',n,'auto',71,0)
        recipe.update(pixel_hints='off',overlays=dict(hatches=False,gear=False,masts=False))
        with TemporaryDirectory() as d:
            result=task((s,idx,[recipe],['SW','S'],d))
            self.assertTrue(all('pixel_hint_applied' not in row for row in result['records']))
            self.assertTrue(all(row['hatch_pixels']==row['gear_pixels']==row['mast_pixels']==0 for row in result['records']))
        self.assertFalse(generate(3,'roro',80,'auto',71,0).get('ropax'))
