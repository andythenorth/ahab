"""Gen 2 workboats: native graph authority and legacy replay."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image
from src.composer import generate, HULLS
from src.house_design import native_house
from src.house_design.operations import translate_assembly
from src.house_design.support_graph import attached_subtree
from src.house_design.resolved import recipe_graph_parts
from src.vessels import fishing, steam_working as sw


def move_x(r, name, dx):
    for node in attached_subtree(r['house_graph']['nodes'], name):
        p=node['part'];p['box'][0]+=dx;p['box'][1]+=dx
        for ring in p['sweep']:
            for v in ring:v[0]+=dx


def same_faces(a,b):
    return len(a)==len(b) and all(x.part==y.part and np.array_equal(x.xyz,y.xyz) and np.array_equal(x.normals,y.normals) for x,y in zip(a,b))


class UtilityGraph(unittest.TestCase):
    def test_all_frozen_hulls_and_seeded_modes(self):
        for hull in HULLS:
            if hull['generation']!=2 or 'deck-cargo' not in hull['families']:continue
            for seed,i,strength in ((19,0,0),(19,0,1),(23,1,1),(91,2,1),(1024,3,1)):
                r=generate(2,'deck-cargo',hull['length_px'],hull['id'],seed,i,strength)
                self.assertEqual(r['geometry_source'],'house_graph')
                g=r['house_graph'];self.assertTrue(all('semantic_role' in node for node in g['nodes']))
                self.assertEqual(g['coordinate_frame'],'centred-native')
                expected=r.pop('preview_parts');r=json.loads(json.dumps(r))
                self.assertEqual(expected,recipe_graph_parts(r));self.assertEqual(expected,native_house.checked_parts(r['house_graph']))
                native_house.geometry_report(r)
        self.assertEqual(generate(2,'trawler',96,'auto',19,0).get('geometry_source'),'house_graph')

    def test_equipment_responds_to_graph(self):
        for n in (44,64,80,96,112):
            r=generate(2,'deck-cargo',n,'auto',19,0)
            r['overlays']=dict(hatches=True,gear=True,masts=True)
            g,p=native_house.resolve(r,sw.author_utility_house)
            start,end=native_house.resolve_work(g,p,n)
            body,hold,gear,mast=sw.build_parts(r)
            moved=deepcopy(r);move_x(moved,'accommodation',.5)
            g2,p2=native_house.resolve(moved,sw.author_utility_house)
            self.assertEqual(native_house.resolve_work(g2,p2,n),(start,end+.5))
            body2,hold2,gear2,mast2=sw.build_parts(moved)
            self.assertFalse(same_faces(body,body2));self.assertFalse(same_faces(hold,hold2));self.assertFalse(same_faces(gear,gear2))
            # The stern mast follows its declared owner, without moving the hold.
            aft=deepcopy(r);owner=g['stern_mast_reference']['owner'];move_x(aft,owner,-2.)
            _,_,_,m3=sw.build_parts(aft)
            self.assertFalse(same_faces(mast,m3))
            # Roof is physically attached to the wheelhouse.
            raised=deepcopy(r);translate_assembly(raised['house_graph']['nodes'],['wheelhouse'],dz=.5)
            rb={p['name']:p for p in recipe_graph_parts(raised)};ob={part['name']:part for part in p}
            for ident in ('wheelhouse','wheelhouse-roof'):
                self.assertAlmostEqual(rb[ident]['box'][5]-ob[ident]['box'][5],.5)

    def test_invalid_graph_fails_closed(self):
        r=generate(2,'deck-cargo',80,'auto',19,0)
        for key in ('missing','wrong-hull','bad-envelope','wrong-frame','bad-reserve','bad-mast'):
            q=deepcopy(r)
            if key=='missing':q.pop('house_graph')
            elif key=='wrong-hull':q['house_graph']['hull_id']='invalid'
            elif key=='wrong-frame':q['house_graph']['coordinate_frame']='invalid'
            elif key=='bad-envelope':q['house_graph']['nodes'][0]['part']['box'][0]-=1
            elif key=='bad-reserve':q['house_graph']['work_reservation']['attached']['owner']='invalid'
            elif key=='bad-mast':q['house_graph']['stern_mast_reference']['owner']='invalid'
            with self.subTest(key=key),self.assertRaises(ValueError):sw.build_parts(q)

    def test_native_graph_replay_and_legacy(self):
        for n in (44,80,112):
            r=generate(2,'deck-cargo',n,'auto',19,0)
            r['overlays']=dict(hatches=True,gear=True,masts=True)
            stale=deepcopy(r);stale.pop('preview_parts')
            for k in ('house','helm','stack','work','gear'):stale.pop(k)
            legacy=deepcopy(r)
            for k in ('house_graph','geometry_source','preview_parts'):legacy.pop(k)
            edited=deepcopy(r);move_x(edited,'accommodation',.7)
            with TemporaryDirectory() as tmp:
                roots=[Path(tmp)/k for k in ('base','stale','legacy','edited')]
                results=[fishing.render(q,['SW','S'],d) for q,d in zip((r,stale,legacy,edited),roots)]
                self.assertEqual(results[0]['geometry'],results[1]['geometry'])
                self.assertNotEqual(results[0]['geometry']['working_span'],results[3]['geometry']['working_span'])
                for path in roots[0].glob('*.png'):
                    with Image.open(path) as a,Image.open(roots[1]/path.name) as b,Image.open(roots[2]/path.name) as c:
                        np.testing.assert_array_equal(np.asarray(a),np.asarray(b));np.testing.assert_array_equal(np.asarray(a),np.asarray(c))
                with Image.open(roots[0]/'SW-composite.png') as a,Image.open(roots[3]/'SW-composite.png') as b:
                    self.assertFalse(np.array_equal(np.asarray(a),np.asarray(b)))
