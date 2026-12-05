"""Regression for nearly coincident house span and hull station endpoints."""
import unittest
import numpy as np
from src.composer import generate
from src.render_variants import mesh

class HouseStationBoundary(unittest.TestCase):
    def test_reported_gcv_seed(self):
        recipe=generate(3,'gcv',80,'auto',0,0)
        for part in recipe['preview_parts']:
            if 'poly' in part:
                p=np.asarray(part['poly'])
                self.assertTrue(np.all(np.linalg.norm(p-np.roll(p,1,axis=0),axis=1)>1e-7))
        self.assertGreater(len(mesh(recipe['preview_parts'],1).vertices),0)
