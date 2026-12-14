"""Native graph geometry and dependent working-deck/mast authority."""
from copy import deepcopy
import json, unittest
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from pathlib import Path
from src.composer import HULLS, generate
from src.house_design import native_house
from src.house_design.operations import translate_assembly
from src.house_design.support_graph import attached_subtree
from src.house_design.resolved import recipe_graph_parts
from src.vessels import deck_cargo, fishing, deck_cargo_geometry as dg, fishing_geometry as fg
from ui.__main__ import overlay_options

class WorkingGraph(unittest.TestCase):
    def cases(self):
        for g,f,n in ((3,'deck-cargo',96),(4,'deck-cargo',128),(3,'trawler',80)):
            yield overlay_options(generate(g,f,n,'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    def test_all_modern_hulls(self):
        for h in HULLS:
            for f in h['families']:
                g=h['generation']
                if not (f=='deck-cargo' and h.get('deck_cargo') or f=='trawler' and g==3 and h.get('fishing')):continue
                for seed,i,strength in ((19,0,0),(19,0,1),(23,1,1),(1,2,1)):
                    r=generate(g,f,h['length_px'],h['id'],seed,i,strength)
                    if not(r.get('deck_cargo') or r.get('fishing')):continue
                    self.assertEqual(r['geometry_source'],'house_graph')
                    expected=r.pop('preview_parts');r=json.loads(json.dumps(r))
                    self.assertEqual(expected,native_house.checked_parts(r['house_graph']))
                    self.assertEqual(expected,recipe_graph_parts(r))
                    native_house.geometry_report(r)
    def test_graph_edits(self):
        for r in self.cases():
            is_deck=r.get('deck_cargo');author=dg.author_house if is_deck else fg.author_house
            graph,parts=native_house.resolve(r,author);old=native_house.resolve_work(graph,parts,r['L'])
            moved=deepcopy(r);moved.pop('preview_parts');nodes=moved['house_graph']['nodes']
            for node in attached_subtree(nodes,'accommodation'):
                p=node['part'];p['box'][0]+=1;p['box'][1]+=1
                for ring in p['sweep']:
                    for v in ring:v[0]+=1
            graph,parts=native_house.resolve(moved,author);new=native_house.resolve_work(graph,parts,r['L'])
            self.assertEqual(new,(old[0]+1,old[1]) if graph['work_reservation']['direction']=='aft' else (old[0],old[1]+1))
            if is_deck:
                oldgear=deck_cargo.parts(r)[1];newgear=deck_cargo.parts(moved)[1]
            else:
                oldgear=fishing.build_parts(r)[2];newgear=fishing.build_parts(moved)[2]
            self.assertTrue(oldgear and newgear)
            self.assertFalse(np.array_equal(oldgear[0].xyz,newgear[0].xyz))
            if not is_deck:
                raised=deepcopy(r);translate_assembly(raised['house_graph']['nodes'],['wheelhouse'],dz=1)
                m0=fishing.build_parts(r)[3];m1=fishing.build_parts(raised)[3]
                np.testing.assert_allclose(m1[0].xyz-m0[0].xyz,np.broadcast_to([0,0,1/64],m0[0].xyz.shape))
            for key in ('missing','wrong-hull','bad-envelope','wrong-frame'):
                invalid=deepcopy(r)
                if key=='missing':invalid.pop('house_graph')
                elif key=='wrong-hull':invalid['house_graph']['hull_id']='invalid'
                elif key=='wrong-frame':invalid['house_graph']['coordinate_frame']='invalid'
                else:invalid['house_graph']['nodes'][0]['part']['box'][0]-=1
                with self.assertRaises(ValueError):native_house.resolve(invalid,author)
    def test_native_replay(self):
        for r in self.cases():
            fn=deck_cargo.render if r.get('deck_cargo') else fishing.render
            changed=deepcopy(r);changed.pop('preview_parts');changed['house']=[0]*4;changed['helm']=[0]*4
            with TemporaryDirectory() as d:
                a=Path(d)/'a';b=Path(d)/'b';a.mkdir();b.mkdir()
                ra=fn(r,['SW','S'],a);rb=fn(changed,['SW','S'],b)
                self.assertEqual(ra['geometry']['native_parts'],rb['geometry']['native_parts'])
                self.assertEqual(ra['geometry']['working_span'],rb['geometry']['working_span'])
                for path in a.glob('*.png'):
                    with Image.open(path) as p, Image.open(b/path.name) as q:
                        np.testing.assert_array_equal(np.asarray(p),np.asarray(q))
