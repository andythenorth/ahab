"""Cover the ordinary Packet route and the exposed-roof hint layer."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from src.composer import HULLS, SIZES, generate, hull_input
from src.pixel_hints import apply_overlay
from src.render_variants import task


class PacketAndTerraces(unittest.TestCase):
    def test_packet_house_is_forward_by_default(self):
        for size in SIZES:
            for strength in (0, 1):
                for index in range(4):
                    recipe = generate(3, 'packet', size, 'auto', 1024, index, strength)
                    bridge = next(p for p in recipe['preview_parts'] if p['name']=='wheelhouse')
                    self.assertLess(bridge['box'][1], size/2)
                    self.assertTrue(recipe['house_graph']['archetype'].endswith('-forward'))

    def test_terrace_hint_preserves_base_and_reconstructs_preview(self):
        for generation, family in ((2, 'pax'), (2, 'mail'), (3, 'mail')):
            with self.subTest(generation=generation, family=family), TemporaryDirectory() as dest:
                recipe = generate(generation, family, 96, 'auto', 1024, 0)
                recipe['pixel_hints'] = 'semantic'
                spec, index = hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
                result = task((spec,index,[recipe],['SW','S'],dest))
                visible_paint = 0
                for record in result['records']:
                    def read(path):
                        with Image.open(Path(dest)/path) as im:
                            return np.asarray(im).copy()
                    base = read(record['file'])
                    terrace = read(record['pixel_hint_details']['terrace-roof'])
                    painted = terrace != 0
                    visible_paint += np.count_nonzero(painted)
                    self.assertTrue(np.all(base[painted] != 0))
                    self.assertTrue(np.all(np.isin(terrace[painted], [71, 72])))
                    np.testing.assert_array_equal(
                        apply_overlay(base, read(record['pixel_hint_overlay'])),
                        read(record['pixel_hint_applied']),
                    )
                self.assertGreater(visible_paint, 0)
