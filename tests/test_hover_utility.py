"""Production utility grammar regression against both approved studies."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,copy,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src import sprites
from src.composer import HULLS,generate
from src.mesh import combine,mesh_load
from src.vessels import hover_utility as u,hovercraft as hc

FIXTURES=json.loads((Path(__file__).parent/'fixtures/hover-utility-hashes.json').read_text())

class ReviewedUtility(unittest.TestCase):
    def test_reviewed_pixels(self):
        for name,q in FIXTURES.items():
            with self.subTest(name=name):
                r=u.recipe(q['hull_id'].removeprefix('hover-g3-'),q['architecture'],q['seed'])
                r.update(reviewed_hover=True,overlays={'hatches':False})
                body,fans,_=hc.build_parts(r);m=combine(mesh_load(u.ROOT/'vocabulary/hulls'/r['hull_id']/'mesh.npz'),body+fans)
                for d in sprites.HEAD:assert_raster(self,u.paint(r,m,d)[4],q['hashes'][d],[name,d])

    def test_seeded_generation(self):
        modes=set()
        for h in HULLS:
            if 'hover-utility' not in h['families']:continue
            for seed in (0,17,211):
                for i in range(12):
                    r=generate(3,'hover-utility',h['length_px'],h['id'],seed,i,1)
                    self.assertTrue(r['reviewed_hover']);self.assertEqual(r['grammar_version'],8);modes.add(r['architecture']);hc.build_parts(r)
                    self.assertIn(r['architecture'],u.eligible(r['L'],r['B']))
                    self.assertEqual(r,generate(3,'hover-utility',h['length_px'],h['id'],seed,i,1))
        self.assertEqual(modes,set(u.LABELS))

    def test_layers(self):
        for n in (44,64,80,96,112,128):
            r=generate(3,'hover-utility',n,'auto',17,0,1);r.update(pixel_hints='semantic',overlays={'hatches':True})
            off=copy.deepcopy(r);off['overlays']['hatches']=False
            with TemporaryDirectory() as tmp:
                on,empty=Path(tmp)/'loaded',Path(tmp)/'empty';hc.render(r,list(sprites.HEAD),on);hc.render(off,list(sprites.HEAD),empty)
                np.testing.assert_array_equal(mesh_load(on/'permanent-mesh.npz').vertices,mesh_load(empty/'mesh.npz').vertices)
                for d in sprites.HEAD:
                    a=np.array(Image.open(on/f'{d}-unloaded-hinted.png'));b=np.array(Image.open(empty/f'{d}-pixel-hinted.png'));np.testing.assert_array_equal(a,b)
                    ov=np.array(Image.open(on/f'{d}-cargo-overlay.png'));loaded=np.array(Image.open(on/f'{d}-pixel-hinted.png'));np.testing.assert_array_equal(np.where(ov!=0,ov,a),loaded)
