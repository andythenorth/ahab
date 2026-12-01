"""Regression contracts backed by small, indexed 1× examples."""

from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import unittest
from zipfile import ZipFile

import numpy as np
from PIL import Image

from src.composer import HULLS, generate, hull_input
from src.pixel_hints import apply_overlay
from tests.compare_releases import HEADINGS, Studio
from tools.build_dist import build

FIXTURES = Path(__file__).with_name('fixtures')
# Seed 19, Rhine 96 SW from 0.6.2. The grey render is valid for a grey request.
DECK_TONES = {'warm': (70, 71, 72, 73), 'grey': (5, 6, 7, 8)}


def fixture(name):
    with Image.open(FIXTURES/name) as image:
        return np.array(image)


def deck_matches(pixels, mask, colour):
    return bool(mask.any() and np.isin(pixels[mask], DECK_TONES[colour]).all())


def continuous_project_stripe(pixels):
    stripe = np.isin(pixels, (178, 179))
    if np.any(stripe.sum(axis=0) > 1):
        return False
    rows = np.where(stripe, np.arange(stripe.shape[0])[:, None], -1).max(axis=0)
    columns = np.flatnonzero(rows >= 0)
    gaps = (np.diff(columns) > 1) | (np.abs(np.diff(rows[columns])) > 1)
    runs = np.split(columns, np.flatnonzero(gaps) + 1)
    # Project 128, beam 24, S. The real broken case runs 9 pixels and the
    # repaired case 20. Leave margin for minor rasterisation changes.
    return max(map(len, runs)) >= 14


class ReferenceFixtures(unittest.TestCase):
    def test_warm_deck_distinguishes_the_grey_fixture(self):
        mask = fixture('rhine-visible-deck-SW.png').astype(bool)
        warm = fixture('rhine-warm-SW.png')
        grey = fixture('rhine-grey-SW.png')
        self.assertTrue(deck_matches(warm, mask, 'warm'))
        self.assertFalse(deck_matches(grey, mask, 'warm'))
        self.assertTrue(deck_matches(grey, mask, 'grey'))

    def test_project_stripe_distinguishes_the_historical_failure(self):
        self.assertTrue(continuous_project_stripe(fixture('project-repaired-S.png')))
        self.assertFalse(continuous_project_stripe(fixture('project-broken-S.png')))

    def test_overlay_reconstructs_and_rejects_paint_outside_the_silhouette(self):
        base = np.array([[0, 0, 0], [0, 71, 72], [0, 138, 139]], dtype=np.uint8)
        layer = np.array([[0, 0, 0], [0, 0, 73], [0, 0, 0]], dtype=np.uint8)
        expected = np.array([[0, 0, 0], [0, 71, 73], [0, 138, 139]], dtype=np.uint8)
        np.testing.assert_array_equal(apply_overlay(base, layer), expected)
        with self.assertRaisesRegex(ValueError, 'outside source silhouette'):
            apply_overlay(base, np.roll(layer, -1, axis=0))


class FrozenHullContracts(unittest.TestCase):
    def test_catalogue_assets_match_their_hashes(self):
        for hull in HULLS:
            with self.subTest(hull=hull['id']):
                hull_input(hull)

    def test_project_default_and_explicit_legacy_recipes(self):
        args = 3, 'deck-cargo', 128
        current = generate(*args, 'auto', 19, 0)
        legacy = generate(*args, 'deck-cargo-g3-128-project', 19, 0)
        self.assertEqual(current['B'], 24)
        self.assertEqual(legacy['B'], 28)
        self.assertEqual(current['window_style'], legacy['window_style'])
        self.assertEqual(current['form'], legacy['form'])


class PackagedStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        folder = Path(stack.enter_context(TemporaryDirectory(prefix='ahab-tests-')))
        path = folder/'studio.zip'
        build(path)
        with ZipFile(path) as archive:
            cls.members = [Path(name) for name in archive.namelist()]
            archive.extractall(folder)
        cls.studio = Studio(folder/'ahab-ui')
        cls.studio.start(stack)

    def generate(self, family, size, hull='auto', colour='warm'):
        state = self.studio.job('generate', dict(
            generation=3, family=family, size=size, count=1, seed=19,
            hull=hull, deck_colour=colour, overlays=dict(hatches=True, gear=True),
        ))
        return self.studio.reference(state)

    def png(self, url):
        with Image.open(io.BytesIO(self.studio.get(url))) as image:
            self.assertEqual(image.mode, 'P')
            self.assertEqual(image.info.get('transparency'), 0)
            return np.array(image)

    def test_runtime_archive_layout(self):
        self.assertEqual({path.parts[0] for path in self.members}, {'ahab-ui'})
        for path in self.members:
            self.assertTrue(
                {'Makefile', 'tests', 'tools', 'runs', '.venv', '__pycache__'}.isdisjoint(path.parts)
            )
            self.assertFalse(path.suffix == '.py' and len(path.parts) == 2, path)

    def test_hint_and_mixed_export_workflow(self):
        barge = self.generate('barge', 96, 'barge-rhine-g3-96-v3')
        project = self.generate('deck-cargo', 128)
        barge_item = self.studio.job('pixel-hints', barge)['items'][0]
        project_item = self.studio.job('pixel-hints', project)['items'][0]
        hints = barge_item['pixel_hints']
        self.assertEqual(set(hints['hinted_files']), HEADINGS)
        for direction in HEADINGS:
            base = self.png(barge_item['images'][direction])
            overlay = self.png(hints['overlay_files'][direction])
            hinted = self.png(hints['hinted_files'][direction])
            np.testing.assert_array_equal(apply_overlay(base, overlay), hinted)
        sw = self.png(hints['hinted_files']['SW'])
        self.assertTrue(deck_matches(sw, fixture('rhine-visible-deck-SW.png').astype(bool), 'warm'))
        self.assertTrue(continuous_project_stripe(
            self.png(project_item['pixel_hints']['hinted_files']['S'])))

        exported = self.studio.job('export', {'items': [
            dict(barge, pixel_hints=True), dict(project, pixel_hints=False),
        ]})
        self.assertEqual(sum('pixel_hints' in item for item in exported['items']), 1)
        with ZipFile(io.BytesIO(self.studio.get(exported['download']))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertTrue(any(name.endswith('/hint-roof-marker-row.png')
                                for name in archive.namelist()))
            self.assertIn('frozen-hulls/deck-cargo-g3-128-project-24/mesh.npz', archive.namelist())
