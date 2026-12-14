"""Single-source collier geometry and isolated allocation controls."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from src.paths import APP_ROOT
from src.house_design.collier_donors import donor_arrangements

from src.house_design.collier_r23 import FROZEN_MODES, MODES
from src.house_design.resolved import build_resolved_parts
from tools.freeze_collier_r20 import freeze_arrangement
from tools import study_collier_linked_run as study


class CollierStorage(unittest.TestCase):
    def test_stored_parts_have_one_owner(self):
        for path in (APP_ROOT/'vocabulary/collier-g2').glob('*.json'):
            for recipe in json.loads(path.read_text()):
                self.assertNotIn('preview_parts', recipe)
                parts = build_resolved_parts(recipe['house_graph'])
                if recipe.get('collier_layout_variant'):
                    stack = next(p for p in parts if p['name']=='funnel-stack')
                    self.assertEqual(stack['funnel_finish'], 'r21-h')
                    with self.assertRaises(ValueError):
                        freeze_arrangement(dict(recipe,preview_parts=parts))

    def test_freeze_and_load_do_not_alias(self):
        donor = donor_arrangements(96)[0]
        before = deepcopy(donor)
        stored = freeze_arrangement(donor)
        self.assertEqual(before, donor)
        self.assertNotIn('preview_parts', stored)
        self.assertEqual({mode for modes in FROZEN_MODES.values() for mode in modes},set(MODES))
        for p,node in zip(donor['preview_parts'],donor['house_graph']['nodes']):
            self.assertIsNot(p,node['part'])

    def test_controls_and_layout_override(self):
        recipes = {r['collier_layout_variant']:r for r in json.loads((APP_ROOT/'tests/fixtures/collier-study-controls-0686.json').read_text())}
        original = deepcopy(recipes)
        a,e = recipes['A'],recipes['E']
        self.assertNotIn('r23_trim', e)
        self.assertEqual(study.plan(e,'reference'), (0,None))
        baseline = study.plan(a,'balanced')
        # Exact station matters: an ULP change alters the SE raster.
        self.assertEqual(baseline[1][0][1], 35.42857427216585)
        self.assertAlmostEqual(study.plan(e,'balanced')[0], -1.075)
        with patch.dict(study.BY_LAYOUT,{(112,'E'):dict(fore=.85)}):
            self.assertEqual(study.plan(a,'balanced'),baseline)
            self.assertAlmostEqual(study.plan(e,'balanced')[0], -.975)
        self.assertEqual(original,recipes)
        with self.assertRaises(ValueError):
            study.plan(e,'unknown')
