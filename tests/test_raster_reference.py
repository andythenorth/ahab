"""Negative controls for test-only raster capture."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import numpy as np
from PIL import Image
from tests.raster_reference import assert_raster, digest, image_of


class RasterReferenceContract(unittest.TestCase):
    def test_strict_by_default_and_capture_is_explicit(self):
        original = image_of(np.array([[0, 11], [12, 13]], dtype=np.uint8))
        changed = image_of(np.array([[0, 11], [12, 14]], dtype=np.uint8))
        expected = digest(original, 'indexed')
        with patch.dict(os.environ, {'AHAB_RASTER_CAPTURE': ''}):
            assert_raster(self, original, expected, 'case', 'indexed')
            with self.assertRaises(AssertionError):
                assert_raster(self, changed, expected, 'case', 'indexed')
        with TemporaryDirectory() as d, patch.dict(os.environ, {'AHAB_RASTER_CAPTURE': d}):
            with self.assertRaises(AssertionError):
                assert_raster(self, changed, expected, 'case', 'indexed')
            (Path(d)/'capture-authorized').touch()
            assert_raster(self, changed, expected, 'case', 'indexed')
            [record] = list(Path(d).glob('records/*/record.json'))
            row = json.loads(record.read_text())
            self.assertEqual(row['expected'], expected)
            self.assertEqual(row['actual'], digest(changed, 'indexed'))
            with Image.open(record.parent/'raster.png') as im:
                self.assertEqual(digest(im, 'indexed'), row['actual'])
            with self.assertRaises(FileExistsError):
                assert_raster(self, changed, expected, 'case', 'indexed')

    def test_reference_replacement_is_case_and_environment_bound(self):
        from tests.raster_reference import canonical, environment
        original = image_of(np.array([[0, 11], [12, 13]], dtype=np.uint8))
        replacement = image_of(np.array([[0, 11], [12, 14]], dtype=np.uint8))
        expected = digest(original, 'pixels')
        key = [self.id().removeprefix('tests.'), 'case', 'pixels']
        signature = dict(environment(), system='approved-test-environment')
        row = dict(key=key, expected=expected, actual=digest(replacement, 'pixels'),
                   indexed_sha256=digest(replacement, 'indexed'), size=list(replacement.size),
                   image_mode='P', measurements={'red': 36, 'owned': 36},
                   expected_measurements={'red': 39, 'owned': 39})
        index = {canonical(signature): {canonical(key): row}}
        counts = dict(measurements=row['measurements'], expected_measurements=row['expected_measurements'])
        with patch('tests.raster_reference.baselines', return_value=({}, index)), \
             patch.dict(os.environ, {'AHAB_RASTER_CAPTURE': ''}):
            with patch('tests.raster_reference.environment', return_value=signature):
                assert_raster(self, replacement, expected, 'case', **counts)
                # A new output, an old output, or a palette-only change cannot
                # silently pass on the exact approved environment.
                with self.assertRaises(AssertionError):
                    assert_raster(self, original, expected, 'case', **counts)
                different = replacement.copy()
                pal = different.getpalette(); pal[14*3] ^= 1; different.putpalette(pal)
                with self.assertRaises(AssertionError):
                    assert_raster(self, different, expected, 'case', **counts)
                with self.assertRaises(AssertionError):
                    assert_raster(self, replacement, 'different-historical-hash', 'case', **counts)
                with self.assertRaises(AssertionError):
                    assert_raster(self, replacement, expected, 'other-case', **counts)
                with self.assertRaises(AssertionError):
                    assert_raster(self, replacement, expected, 'case', measurements={'red': 35, 'owned': 35}, expected_measurements=row['expected_measurements'])
            # Unknown platform/library version: historical expectation remains active.
            with patch('tests.raster_reference.environment', return_value=dict(signature, numpy='other')):
                assert_raster(self, original, expected, 'case')
                with self.assertRaises(AssertionError):
                    assert_raster(self, replacement, expected, 'case')
