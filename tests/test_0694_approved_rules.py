"""Independent 0.6.94 native study targets and navigation controls."""
from tests.raster_reference import assert_raster, assert_headings
import json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from src.composer import HULLS,generate,hull_input
from src.vessels import gen4_cargo as gc
from src.house_design.support_geometry import part_contact
from tests.test_0692_navigation import render,recipe
from ui.__main__ import overlay_options
from src.render_variants import DIRS
FIX=Path(__file__).with_name('fixtures')
class ApprovedRules(unittest.TestCase):
 def test_helm_study(self):
  for row in json.loads((FIX/'helm-0694-approved.json').read_text()):
   f,n,a,m=(row[k] for k in ('family','length','arrangement','mode'));expected=row['new']
   with self.subTest(f=f,n=n,a=a,m=m):
    h=next(h for h in HULLS if h.get('generation')==4 and h['length_px']==n and h['families']==[f]);s,_=hull_input(h)
    graph,parts,e=gc.massing(s,n,f,a,m);p={x['name']:x for x in parts};nodes={x['id']:x for x in graph['nodes']}
    self.assertAlmostEqual(p['wheelhouse']['box'][0],expected['helm']);self.assertAlmostEqual(e['end']-e['start'],expected['cargo']);self.assertEqual(nodes['exhaust']['span'],expected['funnel'])
    x,_,_,rad,_=p['funnel-exhaust']['cylinder'];support=p[nodes['exhaust']['on']]
    self.assertGreaterEqual(x-rad-p['wheelhouse']['box'][1],.4-1e-8)
    self.assertGreaterEqual(support['box'][1]-x-rad,(3 if n>=80 else 2)-1e-8)
    self.assertAlmostEqual(part_contact(support,p['funnel-exhaust']).coverage,1.)
    if n>=80:self.assertAlmostEqual(part_contact(p['poop-accommodation'],p['upper-accommodation']).coverage,1.)
    if 'hashes' in expected:
     r=next(r for i in range(9) if (r:=generate(4,f,n,h['id'],19,i,1))['architecture']==a and r['primitive_ids']['helm']==m)
     r=overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
     with TemporaryDirectory() as d:
      images={};_,hashes=render(r,['SW','S'],d,images);self.assertEqual(set(hashes),set(expected['hashes']))
      for hd,digest in expected['hashes'].items():assert_raster(self,images[hd],digest,[f,n,a,m,hd])
 def test_strength_zero(self):
  for f in ('gcv','bulker'):
   for n in (44,64,80,96,112,128):
    r=generate(4,f,n,'auto',19,0,0);s,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    g,p,e=gc.reference_massing(s,n,f,'anchor');gc.weatherdeck_finish(g)
    self.assertEqual(r['preview_parts'],gc.build_parts(s,g));self.assertEqual(r['cargo_envelope'],e)
 def test_navigation_native(self):
  for row in json.loads((FIX/'navigation-0694-approved.json').read_text()):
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
