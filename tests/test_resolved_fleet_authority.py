"""Production resolved-graph authority for R124, steam passenger/mail and RoPax."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from src.composer import HULLS, generate, hull_input
from src.house_design.resolved import recipe_graph_parts, edit_resolved_decoration
from src.house_design import steam_glazing, steam_mail
from src.render_variants import design, mesh, task


def eligible(h, family):
    return (h['generation'] == 2 and (h.get('frozen_freight') or h.get('steam_pax') or h.get('mail_packet')) or
            h['generation'] == 3 and family == 'ropax')


def recipes():
    for h in HULLS:
        for f in h['families']:
            if eligible(h, f):
                yield h, f


class ResolvedFleetAuthority(unittest.TestCase):
    def test_all_eligible_hulls_and_seeded_variants(self):
        for h, f in recipes():
            for seed, ordinal, strength in ((19,0,1),(23,1,1),(1,2,1),(19,0,0)):
                with self.subTest(hull=h['id'], family=f, seed=seed, ordinal=ordinal, strength=strength):
                    r = generate(h['generation'],f,h['length_px'],h['id'],seed,ordinal,strength)
                    self.assertEqual(r['geometry_source'],'house_graph')
                    expected = r.pop('preview_parts')
                    self.assertEqual(recipe_graph_parts(r),expected)
                    self.assertEqual(design(None,r),expected)
                    self.assertEqual(design(None,json.loads(json.dumps(r))),json.loads(json.dumps(expected)))
                    r['preview_parts'] = []
                    self.assertEqual(design(None,r),expected)

    def test_graph_owned_glazing_rerolls(self):
        selected = [(h,f) for h,f in recipes() if h['length_px']==96 and (h.get('steam_pax') or h.get('mail_packet'))]
        for h,f in selected:
            with self.subTest(hull=h['id'],family=f):
                r=generate(2,f,96,h['id'],19,0,1)
                before=deepcopy(r)
                # Change only graph geometry, leave the legacy snapshot stale.
                stack=next(p['part'] for p in r['house_graph']['nodes'] if 'cylinder' in p['part'] and p['id'].startswith('funnel'))
                stack['cylinder'][4] += .25
                original_mesh=mesh(recipe_graph_parts(r),1)
                # A metadata-only annotation must not disappear during reroll.
                node=r['house_graph']['nodes'][0]
                node['study_annotation']='test-only metadata'
                r.pop('preview_parts')
                (steam_glazing.reroll if f=='pax' else steam_mail.reroll)(r,23)
                self.assertNotEqual(r['window_style'],before['window_style'])
                self.assertEqual(r['house_graph']['nodes'][0]['study_annotation'],'test-only metadata')
                self.assertEqual(r['preview_parts'],recipe_graph_parts(r))
                np.testing.assert_array_equal(original_mesh.vertices,mesh(r['preview_parts'],1).vertices)
                self.assertEqual([(n['id'],n['on'],n.get('also_on')) for n in before['house_graph']['nodes']],[(n['id'],n['on'],n.get('also_on')) for n in r['house_graph']['nodes']])
                # A rejected decoration edit leaves both representations untouched.
                snapshot=deepcopy(r)
                with self.assertRaises(ValueError):
                    edit_resolved_decoration(r,lambda p:p.clear())
                self.assertEqual(snapshot,r)

    def test_native_renderer_graph_authority(self):
        cases=[(2,'packet',96,'auto'),(2,'reefer',96,'auto'),(2,'pax',96,'auto'),(2,'mail',96,'passenger-mail'),(2,'mail',96,next(h['id'] for h in HULLS if h.get('mail_packet') and h['length_px']==96)),(3,'ropax',96,'auto')]
        for g,f,n,choice in cases:
            with self.subTest(generation=g,family=f,choice=choice), TemporaryDirectory() as d:
                r=generate(g,f,n,choice,19,0,1)
                r.update(pixel_hints='semantic',overlays=dict(hatches=True,gear=True,masts=True))
                s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                def render(recipe,label):
                    root=Path(d)/label
                    result=task((s,idx,[recipe],['SW'],root))
                    row=result['records'][0]
                    with Image.open(root/row['pixel_hint_applied']) as im:
                        return np.array(im),result['deck_equipment']
                original,gear=render(r,'original')
                stale=deepcopy(r);stale['preview_parts']=[]
                actual,equipment=render(stale,'stale')
                np.testing.assert_array_equal(actual,original);self.assertEqual(equipment,gear)
                stale.pop('preview_parts');actual,equipment=render(stale,'missing')
                np.testing.assert_array_equal(actual,original);self.assertEqual(equipment,gear)
                edited=deepcopy(r)
                stack=next(p['part'] for p in edited['house_graph']['nodes'] if p['id'].startswith('funnel'))
                if 'cylinder' in stack:stack['cylinder'][4]+=2
                else:
                    z0,zt=stack['box'][4:6]
                    for ring in stack['sweep']:
                        for v in ring:v[2]+=2*(v[2]-z0)/(zt-z0)
                    stack['box'][5]+=2
                self.assertEqual(edited['preview_parts'],r['preview_parts'])
                self.assertFalse(np.array_equal(original,render(edited,'edited')[0]))
