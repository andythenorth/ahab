"""Approved Gen 3 barge sheets through the normal production route."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from src.composer import HULLS, generate, hull_input
from src.render_variants import DIRS, task
from src.sheets import write_sheet


EXPECTED = {
    44: '530f2b126b8ebe80e4b27d118457f8db726190d341e8d79af286b35c97be59fa',
    64: 'e1c137b938f83e15cd0e748d7303f5fbb480888596cfa5e3eb722162cbf75863',
    80: '8fed9e8c0c5a8153d5090ace72efca8dd22d37cc5a8dc07794c3797ad3b2bf7f',
    96: '4573b372fb2bf0e05162b11febd8dd4dad3576064d7c88d7f81de29161ce5626',
    112: 'c50dc7e7cb923597d8df3221818df52f35eb7b23287e1df499a680aea0d8d933',
    128: '9c7e603a7a068d7d518b29fe54628bf51bb0041f765709a485ca22b00c44ffd6',
}


from src.house_design.material_profiles import historical_funnel_livery

class ReviewedBarges(unittest.TestCase):
    @historical_funnel_livery()
    def test_default_hinted_sheets_match_review(self):
        with TemporaryDirectory() as directory:
            for size, digest in EXPECTED.items():
                with self.subTest(size=size):
                    recipe = generate(3, 'barge', size, 'auto', 631, 0)
                    hull_id = f'barge-reviewed-g3-{size}-v1'
                    self.assertEqual(recipe['hull_id'], hull_id)
                    spec, headings = hull_input(next(h for h in HULLS if h['id'] == hull_id))
                    folder = Path(directory) / str(size)
                    result = task((spec, headings, [recipe], DIRS, folder))
                    sprites = {
                        rec['heading']: folder / rec['pixel_hint_applied']
                        for rec in result['records']
                    }
                    sheet = folder / 'sheet.png'
                    self.assertEqual(write_sheet(sprites, sheet), (900, 109))
                    with Image.open(sheet) as image:
                        assert_raster(self, image, digest, size)
