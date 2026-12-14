import json
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from math import isfinite
from zipfile import ZipFile
import unittest

from src.freight_layout.arrangements import layout
from src.house_design.resolved import recipe_graph_parts
from src.deck_gear import make

def assert_geometry(test, actual, reference, path=''):
    """Compare discrete layout exactly, allowing only floating-point roundoff."""
    test.assertIs(type(actual),type(reference),path)
    if isinstance(reference,dict):
        test.assertEqual(actual.keys(),reference.keys(),path)
        for k in reference:assert_geometry(test,actual[k],reference[k],f'{path}/{k}')
    elif isinstance(reference,list):
        test.assertEqual(len(actual),len(reference),path)
        for i,(a,b) in enumerate(zip(actual,reference)):assert_geometry(test,a,b,f'{path}/{i}')
    elif isinstance(reference,float):
        test.assertTrue(isfinite(actual) and isfinite(reference),path)
        test.assertLessEqual(abs(actual-reference),1e-12,path)
    else:test.assertEqual(actual,reference,path)

class FreightCargoAuthority(unittest.TestCase):
    def test_reference_geometry_and_equipment(self):
        expected=json.loads((Path(__file__).parent/'fixtures/r124-0702-cargo.json').read_text())
        seen=set()
        with ZipFile(Path(__file__).parent/'fixtures/regression-0708-reference.zip') as refs:
            for n,slot,kind,mode,profile in product((80,96,112,128),range(4),('liner','reefer'),('flat','enclosed'),range(3)):
                s,_,r=layout(n,slot,kind,mode,profile);r['geometry_source']='house_graph';r['overlays']=dict(hatches=True,gear=True,masts=True)
                ps=recipe_graph_parts(r);g=make(s,r,ps)
                key=r['id'];self.assertNotIn(key,seen);seen.add(key)
                raw=refs.read('geometry/'+key+'.json')
                self.assertEqual(sha256(raw).hexdigest(),expected[key],key)
                assert_geometry(self,json.loads(json.dumps([ps,g])),json.loads(raw),key)
        self.assertEqual(seen,set(expected))

    def test_roundoff_not_discrete_change(self):
        reference={'parts':[{'name':'hold','box':[1.0,2.0]}],'ids':[1,2]}
        actual=deepcopy(reference);actual['parts'][0]['box'][0]+=1e-15
        assert_geometry(self,actual,reference)
        for bad in (1.000001,float('nan'),1):
            actual=deepcopy(reference);actual['parts'][0]['box'][0]=bad
            with self.assertRaises(AssertionError):assert_geometry(self,actual,reference)
        actual=deepcopy(reference);actual['ids'].reverse()
        with self.assertRaises(AssertionError):assert_geometry(self,actual,reference)

    def test_graph_edit_retargets_hatch_and_boom(self):
        for kind in ('liner','reefer'):
            s,_,r=layout(128,0,kind,'enclosed',0);r['geometry_source']='house_graph';r['overlays']=dict(hatches=True,gear=True,masts=True)
            r.pop('preview_parts');r.pop('study_equipment')
            ps=recipe_graph_parts(r);before=make(s,r,ps);decl=r['house_graph']['freight_cargo']
            # Extend one hatch into a larger bank by moving its island edge.
            island=next(p for p in ps if p['name']=='island');island['box'][0]+=.25
            after=make(s,r,ps)
            self.assertNotEqual(before['hatches'],after['hatches'])
            self.assertEqual(before['mast_lines'],after['mast_lines'])
            self.assertEqual(before['gear_solids'],after['gear_solids'])
            for station in decl['stations']:
                for i,j in station['links']:
                    a,b=decl['holds'][j]['span']
                    expected=.125 if decl['holds'][j]['end']['owner']=='island' and decl['holds'][j]['end']['edge']==0 else 0
                    self.assertAlmostEqual(after['gear_lines'][i][1][0]-before['gear_lines'][i][1][0],expected)
                    self.assertEqual(after['gear_lines'][i][0],before['gear_lines'][i][0])
            # A rigid plan edit of one pad moves the roots and fixed fittings,
            # but leaves each distal tip attached to its served hatch centre.
            ps=recipe_graph_parts(r);station=decl['stations'][0];pad=next(p for p in ps if p['name']==station['owner']);pad['box'][0]+=.1;pad['box'][1]+=.1
            after=make(s,r,ps)
            for i,j in station['links']:
                self.assertAlmostEqual(after['gear_lines'][i][0][0]-before['gear_lines'][i][0][0],.1)
                self.assertAlmostEqual(after['gear_lines'][i][1][0]-before['gear_lines'][i][1][0],.05)
            # Hidden hatches must not alter the boom allocation.
            r['overlays']['hatches']=False;hidden=make(s,r,ps)
            self.assertFalse(hidden['hatches']);self.assertEqual(hidden['gear_lines'],after['gear_lines'])

    def test_invalid_edit_and_legacy_replay(self):
        s,_,r=layout(96,0,'liner','flat',0);r['geometry_source']='house_graph';r['overlays']=dict(hatches=True,gear=True,masts=True)
        ps=recipe_graph_parts(r);old=deepcopy(r);old['house_graph'].pop('freight_cargo');self.assertEqual(make(s,r,ps),make(s,old,ps))
        island=next(p for p in ps if p['name']=='island');island['box'][0]-=8
        with self.assertRaises(ValueError):make(s,r,ps)
        ps=recipe_graph_parts(r);pad=next(p for p in ps if 'crane-plinth' in p['name']);pad['box'][0]-=.25
        with self.assertRaises(ValueError):make(s,r,ps)
