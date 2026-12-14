import unittest
from types import SimpleNamespace
from shapely.geometry import box
import numpy as np
from src.composer import HULLS,hull_input,generate
from src.mesh import mesh_load
from src.hull import SCALE
from src.house_design.hull_envelope_evidence import HullEnvelope
from src.house_design.support_geometry import PlanarSurface,horizontal_deck_surfaces
from src.house_design.architecture_audit import inspect_support
from src.house_design.native_house import checked_parts

class SteamHullEnvelope(unittest.TestCase):
    def test_actual_upper_surface_not_rail_or_deck_label(self):
        vertices=np.array([[[0,0,0],[2,0,0],[0,2,0]],[[0,0,1],[2,0,3],[0,2,1]],[[2,0,3],[2,2,3],[0,2,1]],[[0,0,9],[2,0,9],[0,2,9]]],dtype=float)
        m=SimpleNamespace(vertices=vertices,component_names=('hull','bulwark-cap'),component_ids=np.array([1,1,1,2]))
        surface=HullEnvelope.from_mesh(m,1,y_offset=-1)
        self.assertAlmostEqual(surface.height(.5,0),1.5);self.assertAlmostEqual(surface.height(1.5,0),2.5)
        self.assertIsNone(surface.height(3,0))
        evidence=surface.measure(PlanarSurface(box(.5,-.5,1.5,.5),3.))
        self.assertEqual(evidence['sample_count'],5);self.assertEqual(evidence['hit_count'],5)
        np.testing.assert_allclose(evidence['surface_height_range'],[1.75,2.25]);np.testing.assert_allclose(evidence['vertical_offset_range'],[.75,1.25])
        outside=surface.measure(PlanarSurface(box(3,3,4,4),0))
        self.assertEqual(outside['hit_count'],0);self.assertNotIn('surface_height_range',outside)

    def test_actual_frozen_t136_and_t140(self):
        count=0
        for h in HULLS:
            if h.get('study_family')!='T136-frozen' or h['length_px']!=80:continue
            count+=1;s,_=hull_input(h);m=mesh_load(s['_mesh'])
            self.assertFalse(horizontal_deck_surfaces(m,SCALE))
            self.assertNotIn('loft-deck',m.component_names)
            envelope=HullEnvelope.from_mesh(m,SCALE,y_offset=-s['beam']*SCALE/2)
            for family in ('trawler','deck-cargo'):
                if family not in h['families']:continue
                r=generate(2,family,80,h['id'],19,0);graph=r['house_graph']
                report=inspect_support(graph,checked_parts(graph),hull_envelope=envelope)
                found=[e for e in report['edges'] if 'hull_surface_samples' in e]
                self.assertTrue(found)
                for e in found:
                    self.assertEqual(e['status'],'unchecked');self.assertEqual(e['deck_evidence'],'no-labelled-plane')
                    d=e['hull_surface_samples'];self.assertGreater(d['hit_count'],0);self.assertLessEqual(d['hit_count'],d['sample_count'])
        self.assertEqual(count,2)
