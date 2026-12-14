"""Cover the ordinary Packet route and the exposed-roof hint layer."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from src.house_design.decals import paint_faces, ROOF
from src.house_design.material_profiles import DECK_TAN, DECK_NEUTRAL

import numpy as np
from PIL import Image

from src.composer import HULLS, SIZES, generate, hull_input
from src.pixel_hints import apply_overlay
from src.render_variants import task


class PacketAndTerraces(unittest.TestCase):
    def test_packet_composes_final_grammar_once(self):
        from src.house_design import freight
        for size in SIZES:
            for strength in (0, 1):
                with self.subTest(size=size, strength=strength), patch.object(freight, 'compose', wraps=freight.compose) as compose:
                    recipe = generate(3, 'packet', size, 'auto', 19, 0, strength)
                    self.assertEqual(compose.call_count, 1)
                    self.assertTrue(compose.call_args.kwargs['study'])
                    self.assertTrue(recipe['family_grammar'])

    def test_packet_house_is_forward_by_default(self):
        for size in SIZES:
            for strength in (0, 1):
                for index in range(4):
                    recipe = generate(3, 'packet', size, 'auto', 1024, index, strength)
                    bridge = next(p for p in recipe['preview_parts'] if p['name']=='wheelhouse')
                    self.assertLess(bridge['box'][1], size/2)
                    self.assertTrue(recipe['house_graph']['archetype'].endswith('-forward'))

    def test_terrace_hint_preserves_base_and_reconstructs_preview(self):
        for generation, family in ((2, 'pax'), (2, 'mail'), (3, 'mail')):
            with self.subTest(generation=generation, family=family), TemporaryDirectory() as dest:
                recipe = generate(generation, family, 96, 'auto', 1024, 0)
                recipe['pixel_hints'] = 'semantic'
                spec, index = hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
                native_roof_paint = []
                def observe(pixels,hits,normals,world,parts,landing,**kwargs):
                    painted=paint_faces(pixels,hits,normals,world,parts,landing,**kwargs)
                    for i,p in enumerate(parts,1):
                        if p['name'] not in ('lower-house','upper-saloon','aft-return'):continue
                        roof=p.get('house_decals',{}).get('roof')
                        if roof not in ROOF and roof!='weather-deck':continue
                        ramp=ROOF.get(roof,DECK_TAN if kwargs.get('deck_colour','warm')=='warm' else DECK_NEUTRAL)
                        mask=(hits==i)&(normals[...,2]>.9)
                        native_roof_paint.append(np.count_nonzero(mask&np.isin(pixels,ramp)))
                    return painted
                with patch('src.render_variants.paint_faces',observe):
                    result = task((spec,index,[recipe],['SW','S'],dest))
                visible_paint = 0
                for record in result['records']:
                    def read(path):
                        with Image.open(Path(dest)/path) as im:
                            return np.asarray(im).copy()
                    base = read(record['file'])
                    terrace = read(record['pixel_hint_details']['terrace-roof'])
                    painted = terrace != 0
                    visible_paint += np.count_nonzero(painted)
                    self.assertTrue(np.all(base[painted] != 0))
                    self.assertTrue(np.all(np.isin(terrace[painted], [71, 72])))
                    np.testing.assert_array_equal(
                        apply_overlay(base, read(record['pixel_hint_overlay'])),
                        read(record['pixel_hint_applied']),
                    )
                if generation==2:
                    self.assertEqual(visible_paint,0) # explicit native roof ownership
                    self.assertGreater(sum(native_roof_paint),0)
                else:
                    self.assertGreater(visible_paint,0)
