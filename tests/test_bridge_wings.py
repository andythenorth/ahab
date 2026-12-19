"""Discrete merchant wing selection and independent library/placement contracts."""
import json
import unittest
from unittest.mock import patch
from urllib.request import urlopen
from threading import Thread
import numpy as np
from src.composer import generate,HULLS,hull_input
from src.composition import bridge_wings, mesh_geometry
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.resolved import build_resolved_parts
from src.house_design.collier_g2 import check
from src.hull_profile import resolve_profile_attachment
from tempfile import TemporaryDirectory
from pathlib import Path


class BridgeWings(unittest.TestCase):
    def recipe(self,mode,*,n=128,seed=42,i=0,strength=1):
        return generate(2,'bulker',n,'auto',seed,i,strength,wing_policy=mode)

    def test_discrete_library_and_deck_ownership(self):
        mesh=mesh_geometry.get('wing.merchant-panelled')
        self.assertEqual(mesh.parameters['enabled'],list(bridge_wings.OPTIONS))
        recipes={mode:self.recipe(mode) for mode in bridge_wings.OPTIONS}
        parts={mode:{p['name']:p for p in r['preview_parts']} for mode,r in recipes.items()}
        self.assertEqual(parts[True]['wheelhouse'],parts[False]['wheelhouse'])
        for mode,r in recipes.items():
            by=parts[mode];deck=by['bridge-island']['box'];cab=by['wheelhouse']
            self.assertEqual(r['wing_configuration'],mode)
            self.assertEqual(r['wing_mesh'],mesh.id)
            self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
            actual=[q for q in r['house_graph']['nodes'] if q['id'].startswith(('bridge-wing-','deck-rail-'))]
            self.assertTrue(all(q['on']=='bridge-island' for q in actual))
            self.assertTrue(all(child in {q['id'] for q in r['house_graph']['nodes']} for _,child in r['house_graph']['layout']['support']))
            expected={p['name']:p['box'] for p in mesh.instantiate(cab=cab,deck=deck,enabled=mode)}
            self.assertEqual(set(expected),{q['id'] for q in actual})
            for q in actual:np.testing.assert_allclose(q['part']['box'],expected[q['id']],rtol=0,atol=1e-12)
            self.assertEqual(by['bridge-island']['light_mount'],'lower-house' if not mode else 'wing')
            self.assertEqual(r['study_equal_holds'],recipes[True]['study_equal_holds'])
        on,off=parts[True],parts[False]
        self.assertEqual(on['bridge-island']['box'],off['bridge-island']['box'])
        self.assertEqual(on['bridge-island']['r13_stair'],off['bridge-island']['r13_stair'])
        self.assertNotIn('bridge-wing-port',off)
        self.assertTrue(off['bridge-island']['open_bridge_deck'])
        self.assertTrue(on['bridge-island']['open_bridge_deck'])
        for name in ('deck-rail-port','deck-rail-starboard'):
            self.assertAlmostEqual(on[name]['box'][5]-on['bridge-island']['box'][5],bridge_wings.OPEN_RAIL_HEIGHT)
            self.assertAlmostEqual(on[name]['box'][3]-on[name]['box'][2],bridge_wings.OPEN_RAIL_WIDTH)
        for name in ('bridge-wing-port','bridge-wing-starboard','deck-rail-fore-port','deck-rail-fore-starboard'):
            self.assertAlmostEqual(on[name]['box'][5]-on['bridge-island']['box'][5],bridge_wings.HIGH-bridge_wings.SEAT)
        for part in off.values():
            if part['name'].startswith('deck-rail-'):
                self.assertAlmostEqual(part['box'][5]-off['bridge-island']['box'][5],bridge_wings.OPEN_RAIL_HEIGHT)
                self.assertAlmostEqual(min(part['box'][1]-part['box'][0],part['box'][3]-part['box'][2]),bridge_wings.OPEN_RAIL_WIDTH)
        for parts in (on,off):
            deck=parts['bridge-island']['box'];cab=parts['wheelhouse']['box']
            for side,inner,outer in [('port',3,2),('starboard',2,3)]:
                rail=parts['deck-rail-aft-'+side]['box']
                self.assertAlmostEqual(rail[1],deck[1]-bridge_wings.EDGE)
                self.assertEqual(rail[inner],cab[2 if side=='port' else 3])
                self.assertAlmostEqual(rail[outer],parts['deck-rail-'+side]['box'][inner])
                self.assertAlmostEqual(rail[5]-deck[5],bridge_wings.OPEN_RAIL_HEIGHT)
                self.assertAlmostEqual(rail[1]-rail[0],bridge_wings.OPEN_RAIL_WIDTH)
        self.assertIn('bridge-wing-port',on)
        self.assertEqual(len(recipes[True]['preview_parts'])-len(recipes[False]['preview_parts']),2)
        deck=on['bridge-island']['box'];cab=on['wheelhouse']
        # Both options stay inside the supporting-storey envelope.
        for enabled in bridge_wings.OPTIONS:
            for p in mesh.instantiate(cab=cab,deck=deck,enabled=enabled):
                self.assertGreaterEqual(p['box'][2],deck[2])
                self.assertLessEqual(p['box'][3],deck[3])
        # No second dimensional axis or string aliases.
        for invalid in ('broad','narrow','none',1,None):
            with self.assertRaises(ValueError):mesh.instantiate(enabled=invalid,cab=cab,deck=deck)
        tight=dict(cab,box=list(cab['box']));tight['box'][2]=deck[2]+bridge_wings.EDGE+bridge_wings.RAIL_WIDTH+.1
        self.assertFalse(bridge_wings.compatible(tight,deck))
        with self.assertRaises(ValueError):mesh.instantiate(cab=tight,deck=deck,enabled=True)
        self.assertTrue(mesh.instantiate(cab=tight,deck=deck,enabled=False))

    def test_seeded_selection_and_legacy_replay(self):
        for n in (80,96,112,128):
            mixed=[self.recipe('mixed',n=n,i=i) for i in range(12)]
            self.assertEqual(mixed,[self.recipe('mixed',n=n,i=i) for i in range(12)])
            self.assertEqual({True,False},{r['wing_configuration'] for r in mixed})
            self.assertEqual(self.recipe('mixed',n=n,strength=0)['wing_configuration'],True)
            for i,r in enumerate(mixed):
                old=self.recipe('reviewed',n=n,i=i)
                self.assertNotIn('wing_configuration',old)
                self.assertEqual(old['hull_id'],r['hull_id'])
                self.assertEqual(old['reviewed_arrangement'],r['reviewed_arrangement'])
                self.assertEqual(old['r23_mode'],r['r23_mode'])
                self.assertEqual(old['study_equal_holds'],r['study_equal_holds'])
                self.assertEqual(next(p for p in old['preview_parts'] if p['name']=='wheelhouse'),next(p for p in r['preview_parts'] if p['name']=='wheelhouse'))
                if r['wing_configuration'] is True:
                    # Existing endpoint evidence plus the two new cross rails.
                    from copy import deepcopy
                    revised=deepcopy([p for p in r['preview_parts'] if not p['name'].startswith('deck-rail-aft-')])
                    historical={p['name']:p for p in old['preview_parts']}
                    for p in revised:
                        if p['name']=='bridge-island':self.assertTrue(p.pop('open_bridge_deck'))
                        elif p['name'] in ('deck-rail-port','deck-rail-starboard'):
                            original=historical[p['name']]['box']
                            self.assertEqual(p['box'][:2],original[:2])
                            self.assertEqual(p['box'][4],original[4])
                            self.assertLess(p['box'][5],original[5])
                            p['box']=original
                    self.assertEqual(old['preview_parts'],revised)
        self.assertNotEqual([self.recipe('mixed',seed=42,i=i)['wing_configuration'] for i in range(12)],[self.recipe('mixed',seed=43,i=i)['wing_configuration'] for i in range(12)])
        with self.assertRaises(ValueError):self.recipe('narrow',n=128)
        with self.assertRaises(ValueError):self.recipe('broad')
        with self.assertRaises(ValueError):self.recipe('none')
        with self.assertRaises(ValueError):self.recipe('made-up')
        # Legacy/non-reviewed vessels not migrated.
        self.assertEqual(generate(2,'bulker',64,'auto',42,0),generate(2,'bulker',64,'auto',42,0,wing_policy='mixed'))

    def test_sampled_hulls_fit(self):
        count=0
        for h in HULLS:
            if not h.get('collier_layout_variant'):continue
            n=h['length_px'];s,_=hull_input(h)
            original=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
            for seed in (19,42,43):
                for i in range(len(r20_arrangements(n,h['collier_layout_variant']))):
                    r=generate(2,'bulker',n,h['id'],seed,i,1,wing_policy='mixed')
                    derived,q=resolve_profile_attachment(s,r,original)
                    with TemporaryDirectory() as d:
                        ss=s
                        if derived is not None:
                            (Path(d)/'profile.json').write_text(json.dumps(derived));ss=dict(s,_hull_dir=d)
                        self.assertTrue(check(ss,q))
                    count+=1
        self.assertEqual(count,120)

    def test_lower_light_owns_visible_face_and_protects_details(self):
        from src.house_design.collier_reviewed_decals import paint_lower_navigation
        # Two distinct owned lateral faces, a blocked aperture and an ineligible neighbouring part.
        p={'name':'bridge-island','box':[0,9,0,10,0,5],'light_mount':'lower-house'}
        ids=np.ones((5,10),int);ids[:,0]=2
        norm=np.zeros((5,10,3));norm[...,1]=-1
        yy,xx=np.indices(ids.shape);world=np.stack((xx,yy*0,4.5-yy),axis=2)
        blocked=np.zeros(ids.shape,bool);blocked[:2,1:4]=True
        pixels=np.full(ids.shape,11,np.uint8);pixels[blocked]=16;original=pixels.copy();protected=blocked.copy()
        result=paint_lower_navigation(pixels,ids,norm,world,[p,{'name':'wheelhouse'}],blocked)
        self.assertEqual(set(result),{'-1'})
        pos=tuple(result['-1']['light']);self.assertEqual(pixels[pos],183);self.assertEqual(ids[pos],1)
        self.assertTrue(np.array_equal(pixels[protected],original[protected]))
        self.assertTrue(np.array_equal(pixels[:,0],original[:,0]))
        self.assertFalse(np.any(pixels==94))
        self.assertEqual(paint_lower_navigation(pixels,ids,norm,world,[p,{'name':'bridge-wing-port'}],blocked),{})
        all_blocked=np.ones_like(blocked);before=pixels.copy()
        self.assertEqual(paint_lower_navigation(pixels,ids,norm,world,[p],all_blocked),{})
        np.testing.assert_array_equal(pixels,before)

    def test_studio_generation_and_rerolls_use_mixed(self):
        from ui import __main__ as studio
        calls=[];old=self.recipe('reviewed')
        def job(recipes,headings,*args,**kwargs):calls.append(recipes);return 'test-job'
        with patch.object(studio,'start_job',side_effect=job),patch.object(studio,'read_recipe',return_value=old):
            with studio.ThreadingHTTPServer(('127.0.0.1',0),studio.Handler) as server:
                t=Thread(target=server.serve_forever,daemon=True);t.start()
                try:
                    base=f'http://127.0.0.1:{server.server_port}'
                    def post(path,data):
                        with urlopen(base+path,json.dumps(data).encode(),timeout=10) as response:
                            self.assertEqual(json.load(response)['job'],'test-job')
                    post('/api/generate',dict(generation=2,family='bulker',size=128,count=2,seed=42,strength=1))
                    post('/api/reroll',dict(run='old',id=old['id'],seed=43))
                    post('/api/reroll-batch',dict(items=[dict(run='old',id=old['id'])],seed=44))
                finally:server.shutdown();t.join()
        self.assertEqual({r['wing_configuration'] for r in calls[0]},set(bridge_wings.OPTIONS))
        self.assertTrue(all(r['wing_policy']=='mixed' for group in calls for r in group))

    def test_native_wingless_navigation(self):
        from PIL import Image
        from src.render_variants import task, DIRS
        from ui.__main__ import overlay_options
        r=overlay_options(self.recipe(False,n=112),{'overlays':dict(hatches=True,gear=True,masts=True),'pixel_hints':'semantic','deck_colour':'warm'})
        s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        with TemporaryDirectory() as d:
            result=task((s,idx,[r],DIRS,Path(d)))
            for rec in result['records']:
                with Image.open(Path(d)/rec['pixel_hint_applied']) as im:a=np.asarray(im)
                heading=rec['heading']
                self.assertEqual(int((a==183).sum()),int(heading in ('SW','S','W')),heading)
                self.assertEqual(int((a==94).sum()),int(heading in ('NE','N','E')),heading)

    def test_open_deck_rim_ownership(self):
        from src.house_design.rail_ownership import exposed_deck_wall_rim
        from src.house_design.collier_reviewed_decals import paint_open_bridge_deck
        ids=np.ones((5,10),int);ids[0]=0;ids[2,0]=2;ids[1,0]=2
        ids[3,0]=3;ids[4,0]=4  # tall rail and unrelated wheelhouse
        norm=np.zeros((5,10,3));norm[...,1]=-1;norm[1,:,1]=0;norm[1,:,2]=1
        yy,xx=np.indices(ids.shape);world=np.stack((xx,yy*0,6-yy),axis=2)
        p=dict(name='bridge-island',box=[0,10,0,8,0,5],r3='brown',open_bridge_deck=True)
        rail=dict(name='deck-rail-port',box=[0,10,0,.45,4.92,5.45])
        tall=dict(name='deck-rail-fore-port',box=[0,10,0,.45,4.92,7])
        cab=dict(name='wheelhouse',box=[0,10,1,7,5,8])
        parts=[p,rail,tall,cab]
        blocked=np.zeros(ids.shape,bool);blocked[2,5]=True;blocked[2,0]=True
        expected=np.zeros(ids.shape,bool);expected[2,2:]=True;expected[2,5]=False
        np.testing.assert_array_equal(exposed_deck_wall_rim(ids,norm,world,1,p,[(2,rail)],blocked),expected)
        pixels=np.full(ids.shape,11,np.uint8)
        pixels[2,5]=183;pixels[2,0]=16;pixels[3,0]=9;pixels[4,0]=19
        before=pixels.copy()
        roof,rim=paint_open_bridge_deck(pixels,ids,norm,world,parts,blocked)
        self.assertTrue(np.all(np.isin(pixels[roof],[71,72])))
        np.testing.assert_array_equal(rim,expected)
        # Physical rails own their own finish; allow only the unprotected
        # low-rail sample. Its top should be the light wall tone.
        rail_hits=(ids==2)&~blocked
        self.assertEqual(int(rail_hits.sum()),1)
        self.assertEqual(pixels[1,0],14)
        self.assertNotEqual(pixels[1,0],before[1,0])
        self.assertTrue(np.all(np.isin(pixels[rim],[11,14])))
        np.testing.assert_array_equal(pixels[~(roof|rim|rail_hits)],before[~(roof|rim|rail_hits)])
        np.testing.assert_array_equal(pixels[blocked],before[blocked])
        # Beamwise aft rail owns the rear-facing wall, never the forward face.
        aft=dict(name='deck-rail-aft-port',box=[9.49,9.94,0,3,4.92,5.45])
        rear_norm=norm.copy();rear_norm[...,1]=0;rear_norm[...,0]=1
        rear_norm[1,:,0]=0
        rear_world=world.copy();rear_world[...,0]=10;rear_world[...,1]=xx
        rear=exposed_deck_wall_rim(ids,rear_norm,rear_world,1,p,[(2,aft)],blocked)
        rear_expected=np.zeros_like(blocked);rear_expected[2,2:4]=True
        np.testing.assert_array_equal(rear,rear_expected)
        rear_norm[...,0]*=-1
        self.assertFalse(exposed_deck_wall_rim(ids,rear_norm,rear_world,1,p,[(2,aft)],blocked).any())
        old=dict(p);old.pop('open_bridge_deck');pixels=before.copy()
        roof,rim=paint_open_bridge_deck(pixels,ids,norm,world,[old,rail,tall,cab],blocked)
        self.assertFalse((roof|rim).any());np.testing.assert_array_equal(pixels,before)

    def test_native_open_bridge_deck(self):
        from PIL import Image
        from src.render_variants import task
        from ui.__main__ import overlay_options
        from src.house_design import collier_reviewed_decals as painter
        real=painter.paint_open_bridge_deck
        for n,enabled in ((n,enabled) for n in (80,96,112,128) for enabled in (False,True)):
            h=next(h for h in HULLS if h['length_px']==n and h.get('collier_layout_variant'))
            r=overlay_options(generate(2,'bulker',n,h['id'],42,1 if n==128 else 0,1,wing_policy=enabled),{'overlays':dict(hatches=True,gear=True,masts=True),'pixel_hints':'semantic','deck_colour':'warm'})
            spec,idx=hull_input(h);masks=[]
            def capture(pix,hits,norm,world,parts,windows,heading=None):
                before=pix.copy();roof,rim=real(pix,hits,norm,world,parts,windows,heading)
                self.assertGreaterEqual(int(roof.sum()),1,(n,enabled,heading))
                if enabled:
                    split=max(p['box'][1] for p in parts if p['name'].startswith('bridge-wing-'))
                    self.assertTrue(np.all(world[...,0][roof]>=split-1e-8))
                    self.assertTrue(np.all(world[...,0][rim]>=split-1e-8))
                self.assertTrue(np.all(np.isin(pix[roof],[71,72])),n)
                # Visible low rail geometry is an independent owner. High
                # wing panels, wheelhouse, and protected hits remain untouched.
                deck=next(p for p in parts if p['name']=='bridge-island')
                rail_ids=[j for j,p in enumerate(parts,1)
                          if p['name'].startswith('deck-rail-')
                          and p['box'][5]<=deck['box'][5]+bridge_wings.OPEN_RAIL_HEIGHT+1e-8]
                rail_hits=np.isin(hits,rail_ids)&~windows
                self.assertFalse(np.any((roof|rim|rail_hits)&windows),n)
                self.assertTrue(np.all(np.isin(pix[rim|rail_hits],[11,14])),n)
                np.testing.assert_array_equal(pix[~(roof|rim|rail_hits)],before[~(roof|rim|rail_hits)])
                masks.append(roof.copy())
                return roof,rim
            with TemporaryDirectory() as d,patch.object(painter,'paint_open_bridge_deck',side_effect=capture):
                result=task((spec,idx,[r],('SW','NE'),Path(d)))
                self.assertEqual(len(result['records']),2)
                self.assertGreaterEqual(len(masks),2)
                for rec in result['records']:
                    with Image.open(Path(d)/rec['pixel_hint_applied']) as im:a=np.asarray(im)
                    self.assertTrue(any(np.any(np.isin(a[mask],[71,72])) for mask in masks),n)
