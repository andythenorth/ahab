"""Reviewed cargo language: geometry, optional layers, and native pixel parity."""
from tests.raster_reference import assert_raster, assert_headings
import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from src.vessels import gen4_cargo

import numpy as np
from PIL import Image

from src.composer import generate, hull_input, HULLS
from src.render_variants import task, DIRS
from src.sheets import write_layer_sheets
from src.vessels.gen4_cargo import equipment

REFS = json.loads(Path(__file__).with_name('fixtures').joinpath('gen4-cargo-anchor-hashes.json').read_text())


from src.house_design.material_profiles import historical_funnel_livery

class CargoLanguage(unittest.TestCase):
    def test_all_sizes_and_procedural_arrangements(self):
        for family in ('gcv', 'bulker'):
            for n in (44, 64, 80, 96, 112, 128):
                recipes = [generate(4, family, n, 'auto', 19, i, 1) for i in range(3)]
                self.assertEqual({r['architecture'] for r in recipes}, {'anchor','extended','tall'})
                for r in recipes:
                    s, _ = hull_input(next(h for h in HULLS if h['id'] == r['hull_id']))
                    r['overlays'] = dict(hatches=True, gear=False, masts=True)
                    on = equipment(s,r,r['preview_parts'])
                    self.assertTrue(on['hatches'])
                    r['overlays']['hatches'] = False
                    off = equipment(s,r,r['preview_parts'])
                    self.assertEqual(off['hatches'], [])
                    self.assertEqual(off['mast_lines'], on['mast_lines'])
                    self.assertFalse(any(p['name'].startswith(('cover','coaming')) for p in r['preview_parts']))

    @historical_funnel_livery()
    def test_reviewed_native_pixels_and_cargo_toggle(self):
        for family in ('gcv','bulker'):
            for n in (44,64,80,96,112,128):
                with patch.object(gen4_cargo,'weatherdeck_finish',return_value={}), patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',None):
                    r = generate(4,family,n,'auto',19,0,0)
                s,idx = hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                r.update(id='anchor', overlays=dict(hatches=True,gear=False,masts=True), deck_colour='grey',pixel_hints='semantic')
                off=copy.deepcopy(r);off['id']='off';off['overlays']['hatches']=False
                with TemporaryDirectory() as tmp:
                    root=Path(tmp);result=task((s,idx,[r,off],DIRS,tmp))
                    for record in result['records']:
                        d=record['heading'];layer=root/record['layer_dir']
                        if record['cls']=='anchor':
                            for kind,key in [('base','file'),('hint','pixel_hint_applied')]:
                                with Image.open(root/record[key]) as im:
                                    assert_raster(self,im,REFS[f'{family}-{n}'][d][kind],[family,n,d,kind])
                        else:
                            anchor=root/'layers/g4/P-adaptive'/f'anchor-{n}-{d}'
                            self.assertFalse(np.array(Image.open(layer/'hatches.png')).any())
                            for file in ('hull.png','house.png','funnel.png','base.png','masts.png'):
                                np.testing.assert_array_equal(np.array(Image.open(layer/file)),np.array(Image.open(anchor/file)))
                    for cid in ('anchor','off'):
                        write_layer_sheets([x for x in result['records'] if x['cls']==cid],root,root/'sheets'/cid)
