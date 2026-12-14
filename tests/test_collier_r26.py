"""Check production activation and approved R26 raster fixtures, without study mutation."""
import hashlib,json,unittest
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.resolved import build_resolved_parts
from src.house_design.collier_r26 import FROZEN_MODES
from src.paths import APP_ROOT
from src.render_variants import task

from src.house_design.material_profiles import historical_funnel_livery

class CollierR26(unittest.TestCase):
    def test_production_activation(self):
        for n,mode in FROZEN_MODES.items():
            hulls=[h for h in HULLS if h['length_px']==n and h.get('collier_layout_variant')]
            cases=[('auto',sum(len(r20_arrangements(n,h['collier_layout_variant'])) for h in hulls))]+[(h['id'],len(r20_arrangements(n,h['collier_layout_variant']))) for h in hulls]
            for hid,count in cases:
                for i in range(count):
                    r=generate(2,'bulker',n,hid,42,i,1)
                    self.assertEqual(r['r26_mode'],mode)
                    p=next(p for p in r['preview_parts'] if p['name']=='wheelhouse')
                    self.assertEqual(p['r26_mode'],mode)
                    self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
            legacy=generate(2,'bulker',n,f'collier-g2-{n}-r19',0,0,0)
            self.assertNotIn('r26_mode',legacy)
        for n in (44,64):self.assertNotIn('r26_mode',generate(2,'bulker',n,'auto',0,0))

    @historical_funnel_livery()
    def test_approved_rasters(self):
        groups=defaultdict(dict)
        for q in json.loads((APP_ROOT/'tests/fixtures/collier-r26.json').read_text()):
            groups[q['hull'],q['seed'],q['ordinal'],q['strength']][q['heading']]=q['sha256']
        for (hid,seed,ordinal,strength),refs in groups.items():
            with self.subTest(hull=hid),TemporaryDirectory() as d:
                h=next(h for h in HULLS if h['id']==hid);s,idx=hull_input(h)
                r=next(v['recipe'] for v in json.loads((APP_ROOT/'tests/fixtures/collier-reference-0686.json').read_text()) if (v['hull'],v['seed'],v['ordinal'],v['strength'])==(hid,seed,ordinal,strength))
                result=task((s,idx,[r],list(refs),Path(d)))
                self.assertEqual({q['heading'] for q in result['records']},set(refs))
                for q in result['records']:
                    a=np.asarray(Image.open(Path(d)/q['pixel_hint_applied']))
                    self.assertEqual(hashlib.sha256(a.tobytes()).hexdigest(),refs[q['heading']])

if __name__=='__main__':unittest.main()
