"""R20 deck-profile routing and geometry, without changing R19 paint sweeps."""
from tests.raster_reference import assert_raster, assert_headings
import copy,json,unittest
from pathlib import Path
import numpy as np
from src.composer import generate,HULLS,hull_input
from src.house_design.collier_donors import donor_arrangements
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.collier_r23 import FROZEN_MODES
from src.house_design.collier_g2 import check,holds,profile
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import footprint
from src import deck_gear
from src.paths import APP_ROOT
PLANS={80:{'B':2,'E':2},96:{'A':3,'E':2},112:{'A':3,'E':2},128:{'A':3}}
from src.house_design.material_profiles import historical_funnel_livery

class CollierR20(unittest.TestCase):
    def test_geometry_and_routing(self):
        for n,plans in PLANS.items():
            count=sum(len(r20_arrangements(n,lab)) for lab in plans)
            seen=set()
            for i in range(count):
                r=generate(2,'bulker',n,'auto',42,i);self.assertEqual(r,generate(2,'bulker',n,'auto',42,i));seen.add(r['reviewed_arrangement']);lab=r['collier_layout_variant'];h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                self.assertEqual(h['paint_sweep_id'],f'collier-g2-{n}-r19')
                original=APP_ROOT/'vocabulary/hulls'/h['paint_sweep_id'];self.assertEqual({k:v for k,v in s.items() if not k.startswith('_')},json.loads((original/'spec.json').read_text()))
                meta=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());old=json.loads((original/'profile.json').read_text());self.assertEqual(meta['profile_z'],old['profile_z']);self.assertLess(meta['breaks'][0][0],old['breaks'][0][0]);self.assertEqual(r['house_graph']['hull_id'],h['id']);self.assertTrue(check(s,r));self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
                hs=holds(s,r);self.assertEqual(len(hs),plans[lab]);self.assertEqual(len({round(b-a,7) for a,b,_,_ in hs}),1);self.assertAlmostEqual(hs[0][0]-meta['breaks'][0][1],.04)
                x,z,w=profile(s)
                for a,b,ww,_ in hs:self.assertLessEqual(ww,np.min(np.interp(np.r_[a,x[(x>a)&(x<b)],b],x,w))-.25)
                e=deck_gear.make(s,r,r['preview_parts']);self.assertEqual(len(e['hatches']),5*plans[lab]);self.assertEqual(e['r19']['colour'],150);self.assertEqual(e['r19']['thickness'],1.20);self.assertEqual(e['hold_finish'],'r22-unified')
                stack=next(p for p in r['preview_parts'] if p['name']=='funnel-stack');self.assertEqual(stack['funnel_finish'],'r21-h');self.assertIn(r['r23_mode'],FROZEN_MODES[n])
                old=next(p for p in donor_arrangements(n)[0]['preview_parts'] if p['name']=='funnel-stack');self.assertAlmostEqual(stack['cylinder'][3],old['cylinder'][3]*1.45)
                from src.house_design.operations import top
                self.assertAlmostEqual(top(stack),max(top(p) for p in r['preview_parts'] if p['name'] in ('wheelhouse','crown-bridge'))+2)
                for layer,keys in [('hatches',('hatches',)),('gear',('gear_solids','gear_lines')),('masts',('mast_solids','mast_lines'))]:
                    q=copy.deepcopy(r);q['overlays'][layer]=False;g=deck_gear.make(s,q,q['preview_parts'])
                    for k in ('hatches','gear_solids','gear_lines','mast_solids','mast_lines'):
                        expected=[] if k in keys else e[k]
                        if layer=='masts' and k=='gear_solids':expected=[p for p in expected if p.get('r23_role')!='foot']
                        self.assertEqual(g[k],expected)
                if n==112:
                    expected='G-low-cabin' if r['reviewed_arrangement'].endswith('/112-B4') else 'H-open-poop'
                    self.assertEqual(r['r25_mode'],expected)
                    by25={p['name']:p for p in r['preview_parts']}
                    self.assertEqual(by25['aft-machinery']['r25_finish'],'timber')
                    self.assertIn('r25-deck-skylight',by25)
                    self.assertEqual('aft-service-cabin' in by25,expected=='G-low-cabin')
                    self.assertEqual('r25-aft-locker' in by25,expected=='H-open-poop')
                else:self.assertNotIn('r25_mode',r)
                if lab=='E':
                    by={p['name']:p for p in r['preview_parts']}
                    if n==112:
                        casing=by['boiler-casing'];self.assertAlmostEqual(casing['box'][0],stack['cylinder'][0]-stack['cylinder'][3]-1.05)
                        for side in ('port','starboard'):self.assertLess(footprint(casing).intersection(footprint(by[f'aft-rail-{side}-0'])).area,1e-8)
                    for side in ('port','starboard'):
                        rail=by[f'aft-rail-{side}-0'];self.assertAlmostEqual(footprint(rail).bounds[0],by['aft-machinery']['box'][0]+.08)
            self.assertEqual(len(seen),count)
            self.assertEqual({generate(2,'bulker',n,'auto',17,i)['collier_layout_variant'] for i in range(4)},set(plans))
            self.assertEqual(generate(2,'bulker',n,'auto',0,0,0)['grammar_version'],20)
            for lab in plans:
                q=generate(2,'bulker',n,f'collier-g2-{n}-r20-{lab.lower()}',42,0,0);self.assertEqual(q['collier_layout_variant'],lab)
            self.assertEqual(generate(2,'bulker',n,f'collier-g2-{n}-r19',0,0,0)['grammar_version'],19)
        for n in (44,64):self.assertFalse(generate(2,'bulker',n,'auto',42,0).get('collier_layout_variant'))

    @historical_funnel_livery()
    def test_reference_pixels(self):
        from tempfile import TemporaryDirectory
        from PIL import Image
        import hashlib
        from src.render_variants import task,DIRS
        ref={(v['hull'],v['heading']):v['sha256'] for v in json.loads((APP_ROOT/'tests/fixtures/collier-r25.json').read_text())}
        for h in HULLS:
            if not h.get('collier_layout_variant'):continue
            with self.subTest(hull=h['id']),TemporaryDirectory() as d:
                r=next(v['recipe'] for v in json.loads((APP_ROOT/'tests/fixtures/collier-reference-0686.json').read_text()) if v['hull']==h['id'] and v['strength']==0);s,idx=hull_input(h)
                # R25 reference fixture predates R26; remove only its opt-in metadata.
                r.pop('r26_mode')
                for part in r['preview_parts']+[node['part'] for node in r['house_graph']['nodes']]:
                    part.pop('r26_mode',None);part.pop('r26_label',None)
                result=task((s,idx,[r],DIRS,d))
                for rec in result['records']:
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:assert_raster(self,im,ref[h['id'],rec['heading']],[h['id'],rec['heading']])
