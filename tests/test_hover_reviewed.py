"""Reviewed hoverzellepin generation and optional payload regressions."""
from tests.raster_reference import assert_raster, assert_headings
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from PIL import Image
from src.composer import generate,HULLS
from src.vessels import hover_reviewed as rv, hovercraft as hc
from src import sprites
from src.mesh import mesh_load,combine

FIXTURES=json.loads((Path(__file__).parent/'fixtures/hover-reviewed-hashes.json').read_text())

class ReviewedHover(unittest.TestCase):
    def test_reviewed_recipe_pixels(self):
        for name,q in FIXTURES.items():
            with self.subTest(name=name):
                r=rv.freight_recipe(q['hull_id'],q['architecture'],q['seed']) if q['family']=='hover-freight' else rv.passenger_recipe(q['hull_id'])
                r.update(id='regression',overlays={'hatches':False},reviewed_hover=True)
                body,fans,cargo=hc.build_parts(r)
                m=combine(mesh_load(rv.ROOT/'vocabulary/hulls'/r['hull_id']/'mesh.npz'),body+fans)
                paint=rv.paint_freight if q['family']=='hover-freight' else rv.paint_passenger
                for d in sprites.HEAD:
                    assert_raster(self,paint(r,m,d)[4],q['hashes'][d],[name,d])

    def test_procedural_composition(self):
        for h in HULLS:
            if not h['id'].startswith('hover-'):continue
            for f in ('hover-pax','hover-freight'):
                if f not in h['families']:continue
                for i in range(5):
                    r=generate(3,f,h['length_px'],h['id'],123,i,1)
                    hc.build_parts(r)
                    if f=='hover-freight':
                        self.assertTrue(r['reviewed_hover'])
                        self.assertGreaterEqual(r['cargo_zone'][1]-r['cargo_zone'][0],r['L']*.45)
                        self.assertEqual(r['cargo_zone'][2],0)
                        p=set((x,y) for x,y in r['fan_positions'])
                        self.assertEqual(p,{(x,-y) for x,y in p})
        for n in (44,64,80,96,112,128):
            rs=[generate(3,'hover-freight',n,'auto',19,i,1) for i in range(4)]
            self.assertTrue(all(r['hull_id'].endswith('-platform') for r in rs))
            self.assertGreater(len({json.dumps(r['assembly']) for r in rs}),1)

    def test_payload_layers_and_permanent_mesh(self):
        r=generate(3,'hover-freight',112,'auto',19,0,1)
        r.update(pixel_hints='semantic',overlays={'hatches':True})
        off=copy.deepcopy(r);off['overlays']['hatches']=False
        with TemporaryDirectory() as tmp:
            on,empty=Path(tmp)/'loaded',Path(tmp)/'empty'
            hc.render(r,list(sprites.HEAD),on);hc.render(off,list(sprites.HEAD),empty)
            np.testing.assert_array_equal(mesh_load(on/'permanent-mesh.npz').vertices,mesh_load(empty/'mesh.npz').vertices)
            self.assertTrue((on/'cargo-mesh.npz').is_file());self.assertFalse((empty/'cargo-mesh.npz').exists())
            for d in sprites.HEAD:
                a=np.array(Image.open(on/f'{d}-unloaded-hinted.png'));b=np.array(Image.open(empty/f'{d}-pixel-hinted.png'))
                np.testing.assert_array_equal(a,b)
                ov=np.array(Image.open(on/f'{d}-cargo-overlay.png'));loaded=np.array(Image.open(on/f'{d}-pixel-hinted.png'))
                np.testing.assert_array_equal(np.where(ov!=0,ov,a),loaded)
