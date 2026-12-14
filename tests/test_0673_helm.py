"""Production P033 longitudinal helm reservation, reviewed in 0.6.72."""
from tests.raster_reference import assert_raster, assert_headings
import json, hashlib, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from src.composer import generate
from src.house_design import freight
from src.render_variants import DIRS
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

class MotorHelm(unittest.TestCase):
    @patch('src.house_design.conventional_navigation.applies',return_value=False)
    def test_approved_rasters(self,_historical_navigation):
        rows=json.loads((Path(__file__).with_name('fixtures')/'helm-0673-approved.json').read_text())
        for row in rows:
            with self.subTest(row={k:v for k,v in row.items() if k!='hashes'}),TemporaryDirectory() as d:
                r=overlay_options(generate(3,row['family'],row['length'],'auto',row['seed'],row['ordinal'],1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                self.assertEqual(r['geometry_source'],'house_graph')
                r.pop('structure_shader', None)  # Historical helm-only approval, before 0.6.74 finishing.
                res=go(r,Path(d),False)
                self.assertEqual(set(res),set(DIRS))
                assert_headings(self, res, row['hashes'], [row[k] for k in ('family','length','seed','ordinal')])
    def test_helm_controls_support(self):
        class Fixed:
            def __init__(self,x):self.x=x
            def choice(self,_):return self.x
        orig=freight.rng
        def recipe(shift):
            def rng(*args):return Fixed(shift) if args[-1]=='helm-anchor-study' else orig(*args)
            with patch.object(freight,'rng',rng):return generate(3,'gcv',128,'auto',19,0,1)
        a,b=recipe(-.75),recipe(.75)
        aa,bb=({p['id']:p for p in x['house_graph']['nodes']} for x in (a,b))
        self.assertAlmostEqual(bb['bridge']['span'][0]-aa['bridge']['span'][0],1.5)
        for name in ('main-saloon','upper-accommodation'):
            self.assertAlmostEqual(bb[name]['span'][0]-aa[name]['span'][0],1.5)
            self.assertEqual(bb[name]['span'][1],aa[name]['span'][1])
    def test_feasible_projection(self):
        a,start,ba,bb=freight.plan_motor_helm(44,19,0,28,41,28,28.4,37.6,3.0,False)
        self.assertLessEqual(bb+3.0+.45,41+1e-9)
        self.assertAlmostEqual(bb-ba,37.6-28.4)
        self.assertGreater(a,44*.55)
    def test_reference_does_not_use_variation(self):
        with patch.object(freight,'plan_motor_helm',side_effect=AssertionError('reference moved')):
            r=generate(3,'gcv',96,'auto',19,0,0)
            self.assertEqual(r['strength'],0)
