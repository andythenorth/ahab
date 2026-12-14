"""The production ferry route must consume the authored architectural graph."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import numpy as np
from src.composer import generate, compatible, hull_input
from src.house_design.ferry import reroll_glazing
from src.house_design.ferry_anchors import roro_longitudinal_plan
from src.house_design.resolved import build_resolved_parts
from src.house_design.semantics import component_role
from src.house_design.operations import translate_assembly
from src.render_variants import design, task


class FerryGraphAuthority(unittest.TestCase):
    def test_authored_roles_and_storeys_all_ferry_sizes(self):
        for family in ('pax','roro','bidi'):
            for n in (44,64,80,96,112,128):
                for strength,seed,ordinal in ((0,19,0),(1,19,0),(1,23,1)):
                    with self.subTest(family=family,n=n,strength=strength,seed=seed):
                        r=generate(3,family,n,'auto',seed,ordinal,strength)
                        self.assertEqual(r['geometry_source'],'house_graph')
                        self.assertEqual(design(None,r),r['preview_parts'])
                        nodes=r['house_graph']['nodes']
                        self.assertTrue(any(q['semantic_role']=='wheelhouse' for q in nodes))
                        for q in nodes:
                            role=component_role(q)
                            self.assertEqual(role.source,'semantic_role')
                            if role.value in ('saloon','wheelhouse'):
                                self.assertEqual(q['storeys'],[dict(id='occupied-level',z=q['part']['box'][4:6])])
                            else:self.assertNotIn('storeys',q)
                        self.assertEqual(design(None,json.loads(json.dumps(r))),json.loads(json.dumps(r['preview_parts'])))

    def test_roro_planned_helm_is_used_in_both_anchor_types(self):
        for n in (44,64,80,96,112,128):
            r=generate(3,'roro',n,'auto',19,0,0)
            plan=roro_longitudinal_plan(n)
            parts={p['name']:p for p in design(None,r)}
            self.assertEqual(tuple(parts['wheelhouse']['box'][:2]),plan['helm_span'])
            self.assertEqual(parts['funnel-main']['cylinder'][0],plan['funnel_x'])
            saloon='forward-saloon' if n<=64 else 'passenger-saloon'
            self.assertEqual(tuple(parts[saloon]['box'][:2]),plan['saloon_span'])

    def test_graph_overrides_stale_or_missing_snapshot(self):
        r=generate(3,'roro',96,'auto',19,0,1)
        expected=design(None,r)
        stale=copy.deepcopy(r);stale['preview_parts']=[]
        self.assertEqual(design(None,stale),expected)
        del stale['preview_parts'];self.assertEqual(design(None,stale),expected)
        old=copy.deepcopy(r);old.pop('geometry_source');old['preview_parts']=[]
        self.assertEqual(design(None,old),[]) # legacy route stays legacy
        for field in ('house_graph','hull_id','family'):
            invalid=copy.deepcopy(r)
            if field=='house_graph':invalid.pop(field)
            else:invalid[field]='not-this-vessel'
            with self.assertRaises(ValueError):design(None,invalid)
        invalid=copy.deepcopy(r);invalid['house_graph']['nodes'][0]['on']='missing'
        with self.assertRaises(ValueError):design(None,invalid)

    def test_native_render_consumes_edited_graph(self):
        r=generate(3,'roro',96,'auto',19,0,0)
        h=next(h for h in compatible(3,'roro',96) if h['id']==r['hull_id'])
        s,idx=hull_input(h)
        r.update(pixel_hints='semantic',deck_colour='grey',overlays=dict(hatches=False,gear=False,masts=False))
        # Test-only edit (not a production massing change): the graph moves
        # the helm, while the retained compatibility snapshot stays untouched.
        edited=copy.deepcopy(r);translate_assembly(edited['house_graph']['nodes'],['wheelhouse'],dz=2)
        self.assertEqual(edited['preview_parts'],r['preview_parts'])
        self.assertNotEqual(design(s,edited),design(s,r))
        no_snapshot=copy.deepcopy(r);del no_snapshot['preview_parts']
        with TemporaryDirectory() as tmp:
            def render(recipe,label):
                root=Path(tmp)/label
                result=task((s,idx,[recipe],['SW'],root))
                rec=result['records'][0]
                with Image.open(root/rec['pixel_hint_applied']) as im:return np.array(im)
            baseline=render(r,'baseline')
            np.testing.assert_array_equal(baseline,render(no_snapshot,'no-snapshot'))
            self.assertFalse(np.array_equal(baseline,render(edited,'edited')))

    def test_window_reroll_edits_graph_not_geometry(self):
        r=generate(3,'roro',96,'auto',19,0,1);before=copy.deepcopy(r)
        reroll_glazing(r,23)
        self.assertEqual(r['preview_parts'],build_resolved_parts(r['house_graph']))
        self.assertEqual(design(None,r),r['preview_parts'])
        for a,b in zip(before['house_graph']['nodes'],r['house_graph']['nodes']):
            self.assertEqual({k:v for k,v in a.items() if k!='part'},{k:v for k,v in b.items() if k!='part'})
            self.assertEqual({k:v for k,v in a['part'].items() if k!='ferry_decal'},{k:v for k,v in b['part'].items() if k!='ferry_decal'})
        self.assertNotEqual(before['house_graph']['layout']['components']['glazing'],r['window_style'])
