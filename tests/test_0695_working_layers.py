"""Native layer and exported mesh parity against independent 0.6.94 fixtures."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image
from src.composer import generate
from src.render_variants import DIRS
from src.vessels import deck_cargo, fishing
from src.native_layers import composite
from ui.__main__ import overlay_options

FIXTURES = Path(__file__).with_name('fixtures')
FLOAT_BUFFERS = {'vertices', 'normals'}
MESH_ATOL = 1e-12


def reference_rows():
    return json.loads((FIXTURES / 'working-layers-0695.json').read_text())


def buffer_hashes(mesh):
    return {k: hashlib.sha256(mesh[k].tobytes()).hexdigest() for k in mesh.files}


def compare_mesh(actual, reference, expected_hashes):
    """Authenticate historical data, then compare ordered continuous/discrete buffers."""
    if buffer_hashes(reference) != expected_hashes:
        raise AssertionError('Historical mesh reference does not match retained hashes')
    if set(actual.files) != set(reference.files):
        raise AssertionError('Mesh buffer names differ')
    for k in reference.files:
        a, b = actual[k], reference[k]
        if a.shape != b.shape or a.dtype != b.dtype:
            raise AssertionError(f'{k}: mesh buffer shape or dtype differs')
        if k in FLOAT_BUFFERS:
            if not np.isfinite(a).all() or not np.isfinite(b).all():
                raise AssertionError(f'{k}: non-finite mesh values')
            np.testing.assert_allclose(a, b, atol=MESH_ATOL, rtol=0, equal_nan=False, err_msg=k)
        else:
            np.testing.assert_array_equal(a, b, err_msg=k)


def render_case(row, dest, headings=DIRS):
    g, f, n, choice, seed, i, on = row['case']
    r = overlay_options(generate(g, f, n, choice, seed, i, 1),
                        {'overlays': dict(hatches=on, gear=on, masts=on),
                         'deck_colour': 'warm' if on else 'grey'})
    r['_audit_design'] = True
    fn = deck_cargo.render if r.get('deck_cargo') else fishing.render
    fn(r, headings, dest)


class WorkingLayers(unittest.TestCase):
    def test_indexed_composite(self):
        base = np.array([[1, 2], [3, 4]], np.uint8)
        a = np.array([[5, 0], [0, 6]], np.uint8)
        b = np.array([[0, 7], [0, 8]], np.uint8)
        np.testing.assert_array_equal(composite(base, [a, b]), [[5, 7], [3, 8]])
        np.testing.assert_array_equal(base, [[1, 2], [3, 4]])

    def test_native_layers(self):
        # Preserve every historical indexed raster assertion.
        for row in reference_rows():
            with self.subTest(case=row['case']), TemporaryDirectory() as d:
                render_case(row, d)
                p = Path(d)
                self.assertEqual({q.name for q in p.glob('*.png')}, set(row['hashes']))
                for name, digest in row['hashes'].items():
                    with Image.open(p / name) as im:
                        assert_raster(self, im, digest, [row['case'],name], 'indexed')

    def test_exported_meshes(self):
        # Meshes are heading-independent. SW/S exports the same ordered buffers
        # as the original eight-heading test (verified against retained hashes).
        with ZipFile(FIXTURES / 'working-mesh-0695-reference.zip') as archive:
            rows = reference_rows()
            self.assertEqual(set(archive.namelist()),
                             {f'{i}/{name}' for i, row in enumerate(rows) for name in row['meshes']})
            for i, row in enumerate(rows):
                with self.subTest(case=row['case']), TemporaryDirectory() as d:
                    render_case(row, d, ('SW', 'S'))
                    p = Path(d)
                    self.assertEqual({q.name for q in p.glob('*.npz')}, set(row['meshes']))
                    for name, hashes in row['meshes'].items():
                        with np.load(p / name, allow_pickle=False) as actual, \
                             np.load(io.BytesIO(archive.read(f'{i}/{name}')), allow_pickle=False) as ref:
                            compare_mesh(actual, ref, hashes)

    def test_mesh_comparison_contract(self):
        arrays = dict(vertices=np.array([[[0., 1., 2.]]]),
                      normals=np.array([[0., 0., 1.]]),
                      materials=np.array([1], np.uint8),
                      component_ids=np.array([0], np.int32),
                      component_names=np.array(['hull']))
        def pack(values):
            b = io.BytesIO()
            np.savez(b, **values)
            b.seek(0)
            return np.load(b, allow_pickle=False)
        with pack(arrays) as ref:
            hashes = buffer_hashes(ref)
            with pack(dict(arrays, vertices=arrays['vertices'] + 1e-15)) as actual:
                compare_mesh(actual, ref, hashes)
            for change in (dict(vertices=arrays['vertices'] + 1e-8),
                           dict(normals=arrays['normals'] + 1e-8),
                           dict(vertices=np.full_like(arrays['vertices'], np.nan)),
                           dict(vertices=arrays['vertices'].astype(np.float32)),
                           dict(vertices=arrays['vertices'].reshape(3)),
                           dict(materials=np.array([2], np.uint8)),
                           dict(component_ids=np.array([1], np.int32)),
                           dict(component_names=np.array(['deck']))):
                with self.subTest(change=list(change)), pack(dict(arrays, **change)) as actual:
                    with self.assertRaises(AssertionError):
                        compare_mesh(actual, ref, hashes)
            with pack(arrays) as actual, self.assertRaises(AssertionError):
                compare_mesh(actual, ref, dict(hashes, vertices='wrong'))
