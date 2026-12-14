"""Production R20 against the owner's independently approved native targets."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import numpy as np
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.hull_profile import resolve_profile_attachment
from src.house_design.collier_reviewed import validate_derived_profile,r20_arrangements
from src.render_variants import task,DIRS
from src import deck_gear
from ui.__main__ import overlay_options

TARGET=json.loads((Path(__file__).parent/'fixtures/collier-balanced-0687.json').read_text())


def recipe(row):
    h=next(h for h in HULLS if h['id']==row['hull'])
    r=overlay_options(generate(2,'bulker',h['length_px'],h['id'],19,row['ordinal'],1),
                      dict(overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm',pixel_hints='semantic'))
    return h,r

class LinkedProduction(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(len(TARGET['geometry']),120)
        for row in TARGET['geometry']:
            with self.subTest(hull=row['hull'],ordinal=row['ordinal']),TemporaryDirectory() as tmp:
                h,r=recipe(row);s,_=hull_input(h)
                before=deepcopy(r)
                base=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
                derived,q=resolve_profile_attachment(s,r,base)
                self.assertEqual(r,before)
                self.assertEqual(q['preview_parts'],r['preview_parts'])
                self.assertEqual(derived is None,row['delta']==0)
                if derived is not None:
                    (Path(tmp)/'profile.json').write_text(json.dumps(derived));ss=dict(s,_hull_dir=tmp)
                else:ss=s
                parts=q['preview_parts'];by={p['name']:p for p in parts}
                self.assertEqual(by['bridge-island']['box'][0],row['bridge_x'])
                self.assertEqual(q['study_equal_holds'],row['holds'])
                cargo=validate_derived_profile(ss,q,parts)
                self.assertEqual(cargo['study_equal_holds'],row['holds'])
                deck_gear.make(ss,q,parts)
                self.assertEqual(resolve_profile_attachment(s,q,base),(derived,q))
                original=next(v for v in r20_arrangements(h['length_px'],h['collier_layout_variant']) if v['reviewed_arrangement']==q['reviewed_arrangement'])
                old=next(p for p in original['preview_parts'] if p['name']=='aft-machinery')
                self.assertEqual(by['aft-machinery']['box'],old['box'])
                x=np.linspace(base['profile_x'][3],base['profile_x'][4],65)
                current=derived or base
                self.assertTrue(np.allclose(np.interp(x,base['profile_x'],base['profile_z']),np.interp(x+row['delta'],current['profile_x'],current['profile_z']),rtol=0,atol=1e-8))

    def test_native_targets(self):
        for row in TARGET['rasters']:
            with self.subTest(hull=row['hull']),TemporaryDirectory() as tmp:
                h,r=recipe(row);s,idx=hull_input(h)
                result=task((s,idx,[r],DIRS,Path(tmp)))
                self.assertEqual(len(result['records']),8)
                for rec in result['records']:
                    target=row['hashes'][rec['heading']]
                    with Image.open(Path(tmp)/rec['pixel_hint_applied']) as im:
                        self.assertEqual(im.mode,'P')
                        self.assertEqual(list(im.size),target['size'])
                        self.assertEqual(im.info.get('transparency'),target['transparency'])
                        self.assertEqual(hashlib.sha256(bytes(im.getpalette())).hexdigest(),target['palette'])
                        assert_raster(self, im, target['pixels'], [row['hull'],row['ordinal'],rec['heading']])

    def test_layout_policy_precedence(self):
        from unittest.mock import patch
        from src.house_design.collier_linked import BY_LAYOUT
        def station(layout):
            r=generate(2,'bulker',112,f'collier-g2-112-r20-{layout.lower()}',19,0,1)
            return next(p['box'][0] for p in r['preview_parts'] if p['name']=='bridge-island')
        a,e=station('A'),station('E')
        with patch.dict(BY_LAYOUT,{(112,'E'):dict(fore=.85)}):
            self.assertEqual(station('A'),a)
            self.assertAlmostEqual(station('E')-e,.1)
        self.assertEqual(station('E'),e)
