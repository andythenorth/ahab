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

    def test_default_production_hints_and_cache(self):
        config = dict(generation=3, family='gcv', size=96, count=1, seed=19,
                      hull='auto', overlays=dict(hatches=True, gear=True))
        first = self.studio.job('generate', config)
        item = first['items'][0]
        self.assertEqual(item['recipe']['pixel_hints'], 'semantic')
        self.assertEqual(item['production_sheet'], item['pixel_hints']['hinted_sheet'])
        self.assertEqual(item['production_images'], item['pixel_hints']['hinted_files'])
        cache = self.studio.root/'.ahab-cache'/'hull-surfaces'
        files = {p: p.stat().st_mtime_ns for p in cache.rglob('*.npz')}
        self.assertTrue(files)
        second = self.studio.job('generate', config)['items'][0]
        self.assertEqual(files, {p: p.stat().st_mtime_ns for p in cache.rglob('*.npz')})
        for d in ('SW', 'S'):
            base = self.png(item['images'][d])
            hinted = self.png(item['production_images'][d])
            np.testing.assert_array_equal(apply_overlay(base, self.png(item['pixel_hints']['overlay_files'][d])), hinted)
            np.testing.assert_array_equal(hinted, self.png(second['production_images'][d]))
        ref = self.studio.reference(first)
        reroll = self.studio.job('reroll', dict(ref,seed=42))['items'][0]
        self.assertTrue(reroll['pixel_hints']['included'])
        inspection = self.studio.job('inspect', ref)['items'][0]
        self.assertEqual(set(inspection['production_images']), HEADINGS)
        disabled = self.studio.job('generate', dict(config,pixel_hints=False))
        off = disabled['items'][0]
        self.assertNotIn('pixel_hints', off)
        self.assertEqual(off['production_images'], off['images'])
        off_reroll = self.studio.job('reroll', dict(self.studio.reference(disabled),seed=42))['items'][0]
        self.assertNotIn('pixel_hints', off_reroll)
        export = self.studio.job('export', {'items':[ref,self.studio.reference(disabled)]})
        with ZipFile(io.BytesIO(self.studio.get(export['download']))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertFalse(any('.ahab-cache' in name for name in archive.namelist()))
            for candidate in export['items']:
                name = candidate['recipe']['id']
                for d in HEADINGS:
                    self.assertEqual(archive.read(f'production/{name}/{d}.png'), self.studio.get(candidate['production_images'][d]))
            self.assertEqual(sum('pixel_hints' in item for item in export['items']),1)

    def test_split_batch_workflow(self):
        config = dict(generation=3, family='gcv', size=80, count=4, seed=42,
                      hull='auto', overlays=dict(hatches=True, gear=True, masts=True))
        state = self.studio.job('generate', config)
        self.assertEqual(state['done'], 4)
        self.assertEqual(len({i['recipe']['id'] for i in state['items']}), 4)
        refs = [dict(run=state['id'], id=i['recipe']['id']) for i in state['items']]
        for item, ref in zip(state['items'], refs):
            for url in item['production_images'].values():
                self.assertTrue(self.studio.get(url))
            import json
            sheet = json.loads(self.studio.get('/api/preview-sheet', ref))
            self.assertTrue(self.studio.get(sheet['sheet']))
        reroll = self.studio.job('reroll-batch', dict(items=refs, seed=43))
        self.assertEqual(reroll['done'], 4)
        export = self.studio.job('export', {'items': refs[:3]})
        with ZipFile(io.BytesIO(self.studio.get(export['download']))) as archive:
            self.assertIsNone(archive.testzip())
            for candidate in export['items']:
                name = candidate['recipe']['id']
                for d in HEADINGS:
                    self.assertEqual(archive.read(f'production/{name}/{d}.png'),
                                     self.studio.get(candidate['production_images'][d]))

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

    def test_gen4_cargo_studio_workflow(self):
        state = self.studio.job('generate', dict(generation=4, family='gcv', size='all', count=1, seed=19,
            strength=0, hull='auto', deck_colour='grey', overlays=dict(hatches=True,gear=False,masts=True),all_headings=True))
        self.assertEqual({i['recipe']['length_px'] for i in state['items']}, {44,64,80,96,112,128})
        self.assertTrue(all(i['recipe']['gen4_cargo'] for i in state['items']))
        item=next(i for i in state['items'] if i['recipe']['length_px']==112)
        ref={'run':state['id'],'id':item['recipe']['id']}
        hint=self.studio.job('pixel-hints',ref)['items'][0]
        for d in HEADINGS:
            np.testing.assert_array_equal(apply_overlay(self.png(hint['images'][d]),self.png(hint['pixel_hints']['overlay_files'][d])),self.png(hint['pixel_hints']['hinted_files'][d]))
        reroll=self.studio.job('reroll-overlay',dict(ref,layer='hatches',seed=19,all_headings=True))['items'][0]
        self.assertEqual(item['recipe']['preview_parts'],reroll['recipe']['preview_parts'])
        export=self.studio.job('export',{'items':[dict(ref,pixel_hints=True)]})
        with ZipFile(io.BytesIO(self.studio.get(export['download']))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn('frozen-hulls/gcv-g4-112-arklow/mesh.npz',archive.namelist())
            self.assertTrue(any(name.endswith('/hatches.png') for name in archive.namelist()))

    def test_freighter_station_boundary_workflow(self):
        state = self.studio.job('generate', dict(generation=3, family='gcv', size=80, count=4, seed=0,
            strength=1, hull='auto', deck_colour='warm', overlays=dict(hatches=False,gear=True,masts=True),all_headings=True))
        self.assertEqual(len(state['items']),4)
        self.assertTrue(all(len(item['images'])==8 for item in state['items']))

    def test_house_studio_workflow(self):
        state = self.studio.job('generate', dict(generation=3, family='pax', size=112, count=1, seed=4100,
            strength=1, hull='auto', deck_colour='grey', overlays=dict(hatches=False,gear=False,masts=False),all_headings=True))
        item=state['items'][0];ref={'run':state['id'],'id':item['recipe']['id']}
        self.assertTrue(item['recipe']['ferry_house'])
        self.assertIn('house-decals',item['layer_sheets'])
        self.assertIn('mesh-only',item['layer_sheets'])
        reroll=self.studio.job('reroll-overlay',dict(ref,layer='windows',seed=19,all_headings=True))['items'][0]
        def geometry(recipe):
            return [{k:v for k,v in p.items() if k not in ('ferry_decal','house_decals')} for p in recipe['preview_parts']]
        self.assertEqual(geometry(item['recipe']),geometry(reroll['recipe']))
        freighter=self.studio.job('generate',dict(generation=2,family='gcv',size=80,count=1,seed=42,hull='auto',overlays=dict(hatches=True,gear=True,masts=True)))
        freight=freighter['items'][0];self.assertTrue(freight['recipe']['freight_house'])
        export=self.studio.job('export',{'items':[dict(ref,pixel_hints=True),dict(run=freighter['id'],id=freight['recipe']['id'],pixel_hints=True)]})
        with ZipFile(io.BytesIO(self.studio.get(export['download']))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(sum(name.endswith('/house-mesh.npz') for name in archive.namelist()),2)
            self.assertEqual(sum(name.endswith('/house-geometry/'+item['recipe']['id']+'-export00/graph.json') for name in archive.namelist()),1)
            self.assertTrue(any(name.endswith('/house-decals.png') for name in archive.namelist()))

    def test_reviewed_hover_studio_workflow(self):
        refs=[]
        for family in ('hover-pax','hover-freight'):
            state=self.studio.job('generate',dict(generation=3,family=family,size=112,count=2,seed=1904,hull='auto',pixel_hints=True,overlays=dict(hatches=True)))
            item=state['items'][0]
            self.assertTrue(item['recipe']['reviewed_hover'])
            self.assertTrue(item['pixel_hints']['included'])
            self.assertEqual(item['production_images'],item['pixel_hints']['hinted_files'])
            ref=dict(run=state['id'],id=item['recipe']['id']);refs.append(ref)
            inspected=self.studio.job('inspect',ref)['items'][0]
            self.assertEqual(set(inspected['production_images']),HEADINGS)
            for d in HEADINGS:
                np.testing.assert_array_equal(apply_overlay(self.png(inspected['images'][d]),self.png(inspected['pixel_hints']['overlay_files'][d])),self.png(inspected['production_images'][d]))
            reroll=self.studio.job('reroll-overlay',dict(ref,layer='windows',seed=392))['items'][0]
            self.assertEqual(reroll['recipe']['assembly'],item['recipe']['assembly'])
            self.assertNotEqual(reroll['recipe']['window_style'],item['recipe']['window_style'])
        exported=self.studio.job('export',dict(items=refs))
        with ZipFile(io.BytesIO(self.studio.get(exported['download']))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(sum(n.endswith('/permanent-mesh.npz') for n in archive.namelist()),2)
            self.assertEqual(sum(n.endswith('/cargo-mesh.npz') for n in archive.namelist()),1)
