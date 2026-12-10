"""Shared optional R56 raised ends; independent of the superstructure grammar."""
import unittest
import numpy as np
from src.composer import HULLS, hull_input
from src.hull import base_ship_faces, ship_faces, hull_rings
from src.raised_ends import build, with_raised_ends, normalize_ends
from src.pixel_hints import classify_hull_faces
from src.mesh import compile_faces

class RaisedEnds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec,_=hull_input(next(h for h in HULLS if h['id']=='pax-g2-128-white-g'))
        cls.base=base_ship_faces(cls.spec)

    def test_options(self):
        for ends in ((),('bow',),('poop',),('bow','poop')):
            with self.subTest(ends=ends):
                fs,stats=build(self.spec,self.base,ends)
                self.assertEqual(set(stats['decks']),set(ends))
                self.assertEqual(len(fs),{():0,('bow',):654,('poop',):686,('bow','poop'):1340}[ends])
                if not ends:continue
                self.assertEqual(stats['wall']['nonmanifold_edges'],0)
                self.assertLess(stats['wall']['maximum_seam_normal_error_deg'],1e-5)
                for d in stats['decks'].values():self.assertAlmostEqual(d['step_projected_px'],1.)
                ids=classify_hull_faces(self.spec,fs,hull_rings)
                for f,i in zip(fs,ids):
                    self.assertEqual(i,{'bulwark-outer':3,'bulwark-inner':4,'bulwark-cap':5,'loft-deck':2,'loft-bulkhead':4}[f.part])
                derived=with_raised_ends(self.spec,ends)
                self.assertNotIn('_mesh',derived)
                self.assertTrue(derived['new_hull'])
                self.assertIn('_mesh',self.spec)
                m=compile_faces(ship_faces(derived));base=compile_faces(self.base)
                np.testing.assert_array_equal(m.vertices[:len(base.vertices)],base.vertices)

    def test_validation(self):
        self.assertEqual(normalize_ends(('poop','bow')),('bow','poop'))
        for ends in [('bow','bow'),('stern',)]:
            with self.assertRaises(ValueError):normalize_ends(ends)
        with self.assertRaises(ValueError):build(dict(self.spec,length_px=96),self.base,['bow'])
