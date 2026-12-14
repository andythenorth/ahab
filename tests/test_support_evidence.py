import unittest
from copy import deepcopy
from src.composer import generate, hull_input, HULLS
from src.render_variants import design
from src.house_design.architecture_audit import inspect_support, inspect_roles
from src.house_design.support_geometry import PlanarSurface
from shapely.geometry import box


class SupportEvidence(unittest.TestCase):
    def test_render_identity(self):
        for generation, family in [(3,'tanker'), (4,'bulker'), (2,'packet')]:
            r = generate(generation, family, 44, 'auto', 19, 0)
            s, _ = hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
            parts = design(s, r)
            g = r['house_graph']
            before = deepcopy(g)
            result = inspect_support(g, parts)
            self.assertEqual(g, before)
            self.assertFalse(result['unmapped_parts'])
            self.assertTrue(any(e['rendered_name']=='wheelhouse' for e in result['edges']))
            for e in result['edges']:
                if e['parent'] != 'hull':
                    self.assertEqual(e['status'], 'measured')
            bridge = next(p for p in parts if p['name']=='wheelhouse')
            ambiguous = inspect_support(g, parts+[bridge])
            self.assertIn('wheelhouse', ambiguous['unmapped_parts'])

    def test_deck_classification(self):
        g = dict(version=1,kind='resolved-house',nodes=[dict(id='a',on='hull')])
        parts = [dict(name='a',box=[0,4,0,4,2,3],ch=0)]
        def check(planes, expected):
            e = inspect_support(g,parts,hull_decks=planes)['edges'][0]
            self.assertEqual(e['status'],'unchecked')
            self.assertEqual(e['deck_evidence'],expected)
            return e
        check([], 'no-labelled-plane')
        check([PlanarSurface(box(5,5,6,6),2)],'no-overlap')
        low = PlanarSurface(box(0,0,2,4),1)
        high = PlanarSurface(box(0,0,4,4),2)
        check([low],'partial-footprint')
        check([high],'full-footprint')
        e = check([low,high],'multiple-levels')
        self.assertEqual([p['relation'] for p in e['explicit_deck_planes']],['above','flush'])

    def test_lateral_attachment(self):
        r = generate(2,'barge',44,'auto',19,0)
        g = r['house_graph']
        parts = deepcopy(r['preview_parts'])
        def boom():
            return next(e for e in inspect_support(g,parts)['edges'] if e['component']=='cargo-boom')
        self.assertEqual(boom()['relation'],'lateral-intersection')
        next(p for p in parts if p['name']=='foremast')['box'][1] = 4
        self.assertEqual(boom()['status'],'unchecked')

    def test_projection_scope(self):
        r = generate(2,'bulker',96,'auto',19,0)
        next(n for n in r['house_graph']['nodes'] if n['id']=='bridge-island').pop('semantic_role', None)
        before = deepcopy(r)
        def role():
            return next(e for e in inspect_roles(r)['components'] if e['component']=='bridge-island')
        self.assertEqual(role()['role'],'island')
        self.assertEqual(r,before)
        r['generation'] = 3
        self.assertIsNone(role()['role'])
