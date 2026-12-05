import unittest

from src import deck_gear
from src.composer import HULLS, generate, hull_input
from src.house_design.resolved import build_resolved_parts


class TankerGrammarTest(unittest.TestCase):
    def test_flush_bridge_islands_leave_pipe_runs_clear(self):
        for length in (96, 112, 128):
            for ordinal, placement in enumerate(('midships', 'forward')):
                recipe = generate(2, 'tanker', length, 'auto', 1024, ordinal)
                self.assertEqual(recipe['architecture'], f'{placement} bridge island')
                parts = build_resolved_parts(recipe['house_graph'])
                self.assertEqual(parts, recipe['preview_parts'])
                island = next(part for part in parts if part['name'] == 'bridge-island')
                start, end = island['box'][:2]
                self.assertEqual(island['hull_side_run'], [start, end])
                spec, _ = hull_input(next(h for h in HULLS if h['id'] == recipe['hull_id']))
                recipe['overlays'] = dict(hatches=True, gear=True)
                lines = deck_gear.make(spec, recipe, parts)['gear_lines']
                self.assertTrue(lines)
                self.assertTrue(all(a[0] <= b[0] and (b[0] < start or a[0] > end)
                                    for a, b, _, _ in lines))

    def test_gen3_deck_layouts_keep_the_house_aft(self):
        for ordinal, style in enumerate(('standard', 'parcel')):
            recipe = generate(3, 'tanker', 112, 'auto', 1024, ordinal)
            self.assertEqual(recipe['architecture'], 'aft house')
            self.assertEqual(recipe['tank_deck'], style)
            bridge = next(part for part in recipe['preview_parts'] if part['name'] == 'wheelhouse')
            self.assertGreater(bridge['box'][0], 112 * .6)
            spec, _ = hull_input(next(h for h in HULLS if h['id'] == recipe['hull_id']))
            recipe['overlays'] = dict(hatches=True, gear=True)
            lines = deck_gear.make(spec, recipe, recipe['preview_parts'])['gear_lines']
            self.assertTrue(lines)
            self.assertEqual(any(a[0] == b[0] for a, b, _, _ in lines), style == 'parcel')
