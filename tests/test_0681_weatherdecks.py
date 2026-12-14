"""Approved Gen 4 grey weatherdeck finish; actual indexed renderer output."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src.composer import generate,HULLS,hull_input
from src.render_variants import design,mesh
from src.vessels import gen4_cargo
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options
import numpy as np

class Gen4Weatherdecks(unittest.TestCase):
    def test_approved_native_rasters(self):
        refs=json.loads(Path(__file__).with_name('fixtures').joinpath('weatherdecks-0681-approved.json').read_text())
        for key,expected in refs.items():
            f,n=key.split('-')
            with self.subTest(f=f,n=n), tempfile.TemporaryDirectory() as d:
                with patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',None):
                    r=overlay_options(generate(4,f,int(n),'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                got=go(r,Path(d),False)
                assert_headings(self, got, expected, key)
    def test_geometry_and_equipment_unchanged(self):
        for f in ('gcv','bulker'):
            for n in (44,64,80,96,112,128):
                for i in range(9):
                    r=generate(4,f,n,'auto',19,i,1)
                    with patch.object(gen4_cargo,'weatherdeck_finish',return_value={}):
                        old=generate(4,f,n,'auto',19,i,1)
                    s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                    p,q=design(s,r),design(s,old)
                    for k in ('vertices','normals','component_ids','materials'):
                        np.testing.assert_array_equal(getattr(mesh(p,1),k),getattr(mesh(q,1),k))
                    for rr in (r,old):rr['overlays']=dict(hatches=True,gear=True,masts=True)
                    self.assertEqual(gen4_cargo.equipment(s,r,p),gen4_cargo.equipment(s,old,q))
