"""Owner-approved GCV and mail navigation, native replay and partial views."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from src.house_design.conventional_navigation import applies,mail_bays
from ui.__main__ import overlay_options

FIXTURES=json.loads(Path(__file__).with_name('fixtures').joinpath('conventional-navigation-0692.json').read_text())

def recipe(f,n,i):
    return overlay_options(generate(3,f,n,'auto',19,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})

def render(r,headings,d,images=None):
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    out=task((s,idx,[r],headings,d))
    hashes={}
    for rec in out['records']:
        with Image.open(Path(d)/rec['pixel_hint_applied']) as im:
            hashes[rec['heading']]=hashlib.sha256(im.tobytes()).hexdigest()
            if images is not None: images[rec['heading']]=im.copy()
    return out,hashes

class ConventionalNavigation(unittest.TestCase):
    def test_scope_and_bay_cadence(self):
        for g in (2,3,4):
            for f in ('gcv','mail','bulker','tanker','pax','ropax'):
                self.assertEqual(applies(dict(generation=g,family=f)),g==3 and f in ('gcv','mail','bulker','tanker'))
        bays=mail_bays({'box':[10,38,0,5,0,4]})
        self.assertGreaterEqual(len(bays),2)
        for a,b in bays:self.assertAlmostEqual(b-a,3.45)

    def test_native_fixtures(self):
        for row in FIXTURES:
            _,f,n,i=row['case'].split('-')
            with self.subTest(case=row['case']), TemporaryDirectory() as d:
                r=recipe(f,int(n),int(i));images={};out,hashes=render(dict(r,_audit_design=True),DIRS,d,images)
                self.assertEqual(set(hashes),set(row['headings']))
                for hd,v in row['headings'].items():assert_raster(self,images[hd],v['after'],[row['case'],hd])
                self.assertEqual(out['records'][0]['design_navigation_plan'],row['plan'])
                for rec in out['records']:
                    visible=[p for p in rec['design_generic_navigation'] if p['visible']]
                    self.assertEqual([p['palette'] for p in visible],row['headings'][rec['heading']]['visible'])
                    self.assertTrue(all(p['backing'] and not p['light_conflict'] and not p['backing_conflicts'] for p in visible))

    def test_partial_preview_matches_full_and_audit_is_nonmutating(self):
        for f,n,i in [('gcv',44,0),('gcv',96,0),('mail',96,0),('mail',112,2)]:
            with self.subTest(f=f,n=n,i=i),TemporaryDirectory() as d:
                r=recipe(f,n,i);images={};_,hashes=render(r,['SW','S'],d,images)
                expected=next(x for x in FIXTURES if x['case']==f'3-{f}-{n}-{i}')
                self.assertEqual(set(hashes),{'SW','S'})
                for hd in ('SW','S'):assert_raster(self,images[hd],expected['headings'][hd]['after'],[f,n,i,hd])
