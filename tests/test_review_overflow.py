"""Review rows must not reject tall native collier sprites or crop layers."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.palette import load_palette
from src.sheets import ORDER, PAIR, review_layout, write_sheet, write_layer_sheets
from src.composer import HULLS, generate, hull_input
from src.render_variants import task, DIRS

class ReviewOverflow(unittest.TestCase):
    def test_layout_overflow_and_ordinary_dimensions(self):
        with TemporaryDirectory() as d:
            root=Path(d); paths={}; pal=load_palette()
            for h in ORDER:
                im=Image.new('P',(128,128));im.putpalette(pal)
                im.paste(13,(54,35,74,90) if h not in ('NE','SW') else (20,48,108,88));p=root/f'{h}.png';im.save(p);paths[h]=p
            self.assertEqual(write_sheet(paths,root/'ordinary.png'),(900,109))
            self.assertEqual(write_sheet({h:paths[h] for h in PAIR},root/'pair.png'),(273,86))
            im=Image.new('P',(128,128));im.putpalette(pal);im.paste(13,(54,20,74,110));im.save(paths['NW'])
            plan=review_layout(paths);self.assertEqual(plan[0],(900,110))
            write_sheet(paths,root/'overflow.png',layout=plan)
            with Image.open(root/'overflow.png') as row:
                self.assertEqual(np.count_nonzero(np.asarray(row)==13),sum(np.count_nonzero(np.asarray(Image.open(p))==13) for p in paths.values()))
    def test_reported_collier(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            r=generate(2,'bulker',128,'collier-g2-128-r19',42,6)
            self.assertEqual(r['reviewed_arrangement'],'D2-ochre-grey/128-B4')
            s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
            records=task((s,idx,[r],DIRS,root))['records']
            paths={v['heading']:root/v['file'] for v in records}
            hinted={v['heading']:root/v['pixel_hint_applied'] for v in records}
            with Image.open(paths['NW']) as im:
                l,t,rr,b=im.getbbox();self.assertEqual((rr-l,b-t),(20,90))
            plan=review_layout(paths,hinted)
            self.assertGreaterEqual(plan[0][1],110)
            self.assertEqual(write_sheet(paths,root/'base.png',layout=plan),plan[0])
            self.assertEqual(write_sheet(hinted,root/'hinted.png',layout=plan),plan[0])
            layers=write_layer_sheets(records,root,root/'layers',layout=plan)
            overlay={v['heading']:root/v['pixel_hint_overlay'] for v in records}
            write_sheet(overlay,root/'hint.png',aligned_to=hinted,layout=plan)
            with Image.open(root/'base.png') as b,Image.open(root/'hinted.png') as h,Image.open(root/'hint.png') as o,Image.open(layers['composite']) as c:
                self.assertTrue(np.array_equal(np.asarray(b),np.asarray(c)))
                a=np.asarray(o);self.assertTrue(np.array_equal(np.where(a!=0,a,np.asarray(b)),np.asarray(h)))
                for heading,x,crop in plan[1]:
                    with Image.open(paths[heading]) as original:
                        l,t,rr,bb=original.getbbox();cx,cy,cr,cb=crop
                        self.assertTrue(cx<=l and cy<=t and cr>=rr and cb>=bb)
                        self.assertTrue(np.array_equal(np.asarray(b)[10:10+cb-cy,x:x+cr-cx],np.asarray(original.crop(crop))))
