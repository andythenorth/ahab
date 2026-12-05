"""Restored 96 px deck cargo slot, independent optional cargo."""
import hashlib,unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from PIL import Image
from src.composer import compatible,generate,hull_input
from src.paths import APP_ROOT as ROOT
from src.vessels import deck_cargo
from src import sprites

class Deck96(unittest.TestCase):
    def test_frozen_geometry_and_renders(self):
        h,=compatible(3,'deck-cargo',96)
        self.assertEqual(h['id'],'deck-cargo-g3-96-offshore')
        p=ROOT/'vocabulary/hulls'/h['id']
        for name,digest in h['sha256'].items():
            self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),digest)
        with TemporaryDirectory() as folder:
            for i in (0,1):
                r=generate(3,'deck-cargo',96,'auto',1024,i,1)
                r.update(pixel_hints='semantic',deck_colour='grey',overlays=dict(hatches=True,gear=True))
                d=Path(folder)/str(i);deck_cargo.render(r,list(sprites.HEAD),d)
                body,gear,cargo=deck_cargo.parts(r);self.assertTrue(cargo)
                r['overlays']['hatches']=False
                body2,gear2,cargo2=deck_cargo.parts(r);self.assertFalse(cargo2)
                self.assertEqual(len(body),len(body2));self.assertEqual(len(gear),len(gear2))
                for head in sprites.HEAD:
                    def a(name):return np.asarray(Image.open(d/f'{head}-{name}.png'))
                    base=a('composite');hint=a('pixel-hints')
                    np.testing.assert_array_equal(np.where(hint!=0,hint,base),a('pixel-hinted'))
