"""Specialist observations may never alter indexed production sprites."""
from tests.raster_reference import assert_raster, assert_headings
import json,hashlib,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import generate
from src.render_variants import DIRS
from src.house_design.specialist_evidence import observe,render
from src.house_design.palette_ownership import combine_roles
from ui.__main__ import overlay_options


class SpecialistEvidence(unittest.TestCase):
    def test_geometry_ownership_not_palette_inference(self):
        pixels=np.array([[180,180,8,0]],np.uint8);ids=np.array([[1,2,3,0]])
        r=observe(pixels,ids,['stack','hull','cap'],funnel=True)
        summary=combine_roles([r['design_funnel_roles']])
        self.assertEqual(summary['body_shared'],[180]);self.assertEqual(summary['reserved_outside_funnel'],[180])
        self.assertEqual(r['design_specialist']['aperture_status'],'unchecked')

    def test_native_controls(self):
        fixture=Path(__file__).parent/'fixtures/specialist-0693.json'
        for row in json.loads(fixture.read_text()):
            with self.subTest(case=row['case']),TemporaryDirectory() as d:
                g,f,n=row['case'].split(':');r=overlay_options(generate(int(g),f,int(n),'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                r['_audit_design']=True;data=render(r,DIRS,d)
                self.assertEqual(len(data['records']),8)
                for rec in data['records']:
                    self.assertEqual(rec['design_specialist']['unowned_visible'],0)
                    if not r.get('hover'):
                        self.assertIn('design_funnel_roles',rec)
                    if r.get('reviewed_hover'):
                        self.assertEqual(rec['design_specialist']['aperture_status'],'unchecked')
                for name,h in row['hashes'].items():
                    with Image.open(Path(d)/(name+'.png')) as im:
                        assert_raster(self, im, h, [row['case'],name], 'indexed')
