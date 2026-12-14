"""Native steam side-trawler geometry, attachment and replay contracts."""
from copy import deepcopy
import json, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import HULLS, generate
from src.house_design import native_house
from src.house_design.operations import translate_assembly
from src.house_design.resolved import recipe_graph_parts
from src.house_design.support_graph import attached_subtree
from src.vessels import fishing, steam_working as sw


def vertices(faces):
    return np.asarray([f.xyz for f in faces])


class TrawlerGraph(unittest.TestCase):
    def test_all_steam_hulls(self):
        for h in HULLS:
            if h['generation']!=2 or 'trawler' not in h['families']:continue
            for i in range(4):
                r=generate(2,'trawler',h['length_px'],h['id'],19,i)
                if not r.get('steam_working'):
                    self.assertNotEqual(r.get('geometry_source'),'house_graph')
                    continue
                self.assertEqual(r['geometry_source'],'house_graph')
                self.assertTrue(all('semantic_role' in n for n in r['house_graph']['nodes']))
                preview=r.pop('preview_parts')
                self.assertEqual(preview,recipe_graph_parts(json.loads(json.dumps(r))))
                native_house.geometry_report(r)

    def test_edit_dependencies(self):
        for n in (44,64,80,96):
            r=generate(2,'trawler',n,'auto',1024,0,0)
            a=sw.build_parts(r);q=deepcopy(r)
            for node in attached_subtree(q['house_graph']['nodes'],'bridge-base'):
                part=node['part'];part['box'][0]+=.5;part['box'][1]+=.5
                for ring in part['sweep']:
                    for v in ring:v[0]+=.5
            b=sw.build_parts(q)
            self.assertFalse(np.array_equal(vertices(a[0]),vertices(b[0])))
            self.assertFalse(np.array_equal(vertices(a[1]),vertices(b[1])))
            self.assertFalse(np.array_equal(vertices(a[2]),vertices(b[2])))
            self.assertEqual(sw.trawler_dimensions(q)['_trawl_winch_x']-sw.trawler_dimensions(r)['_trawl_winch_x'],.5)
            # Fixed gallows/masts/rigging remain on the hull, not the house.
            for role in ('gallows','mast','boom','rigging'):
                np.testing.assert_array_equal(vertices([f for f in a[2] if f.part==role]),vertices([f for f in b[2] if f.part==role]))
            q=deepcopy(r);translate_assembly(q['house_graph']['nodes'],['machinery-casing'],dz=.5)
            p0={p['name']:p['box'] for p in recipe_graph_parts(r)};p1={p['name']:p['box'] for p in recipe_graph_parts(q)}
            self.assertAlmostEqual(p1['funnel'][4]-p0['funnel'][4],.5)

    def test_graph_only_and_legacy_native_replay(self):
        for n in (44,80,96):
            r=generate(2,'trawler',n,'auto',1024,0,0)
            q=deepcopy(r);q.pop('preview_parts')
            for k in ('house','helm','stack','case','case_width','aft_module','work','gear','raised_bridge','refined'):q.pop(k,None)
            legacy=deepcopy(r)
            for k in ('house_graph','geometry_source','preview_parts'):legacy.pop(k)
            with TemporaryDirectory() as d:
                roots=[Path(d)/k for k in ('base','graph','legacy')]
                for z,p in zip((r,q,legacy),roots):fishing.render(z,['SW','S'],p)
                for path in roots[0].glob('*.png'):
                    with Image.open(path) as a,Image.open(roots[1]/path.name) as b,Image.open(roots[2]/path.name) as c:
                        np.testing.assert_array_equal(np.asarray(a),np.asarray(b));np.testing.assert_array_equal(np.asarray(a),np.asarray(c))

    def test_invalid_graph(self):
        r=generate(2,'trawler',96,'auto',1024,0,0)
        for k in ('missing','wrong-hull','bad-box','bad-winch','bad-reserve'):
            q=deepcopy(r)
            if k=='missing':q.pop('house_graph')
            elif k=='wrong-hull':q['house_graph']['hull_id']='invalid'
            elif k=='bad-box':q['house_graph']['nodes'][0]['part']['box'][0]-=1
            elif k=='bad-winch':q['house_graph']['winch_reference']['owner']='invalid'
            else:q['house_graph']['work_reservation']['attached']['owner']='invalid'
            with self.subTest(k=k),self.assertRaises(ValueError):sw.build_parts(q)
