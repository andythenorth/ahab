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
        # The same reserved index on a stack and on a hull is a leak, not
        # evidence that both pixels are owned by the funnel.
        pixels=np.array([[162,162,8,0]],np.uint8);ids=np.array([[1,2,3,0]])
        r=observe(pixels,ids,['stack','hull','cap'],funnel=True)
        summary=combine_roles([r['design_funnel_roles']])
        self.assertEqual(summary['body_shared'],[162])
        self.assertEqual(summary['reserved_outside_funnel'],[162])
        self.assertEqual(summary['body_outside_reserved'],[])
        self.assertEqual(summary['counts']['body'],{162:1})
        self.assertEqual(summary['counts']['cap'],{8:1})
        self.assertEqual(summary['counts']['other'],{162:1})
        self.assertEqual(r['design_specialist']['aperture_status'],'unchecked')
        # 180 is no longer a funnel-reserved index. Actual ownership is
        # unchanged when the hull pixel uses a non-reserved colour.
        pixels[0,1]=180
        clean=combine_roles([observe(pixels,ids,['stack','hull','cap'],funnel=True)['design_funnel_roles']])
        self.assertEqual(clean['counts']['body'],{162:1})
        self.assertEqual(clean['counts']['other'],{180:1})
        self.assertEqual(clean['body_shared'],[])
        self.assertEqual(clean['reserved_outside_funnel'],[])
        self.assertTrue(clean['complete'])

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
