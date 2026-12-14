"""Multi-parent dependency contracts, retaining ordered mesh parts."""
import copy
import unittest
from src.house_design.resolved import build_resolved_parts, graph_from_parts
from src.house_design.operations import transform, descendants
from src.house_design.support_graph import support_index
from src.house_design.architecture_audit import inspect_support


def node(name, parent, bounds, extra=()):
    n=dict(id=name,on=parent,part=dict(name=name,box=list(bounds),ch=0))
    if extra:
        n['also_on']=list(extra)
    return n


def example():
    return [node('port','hull',[0,6,0,2,0,3]),node('starboard','hull',[0,6,4,6,0,3]),
            node('roof','port',[0,6,0,6,2.9,4],['starboard']),node('bridge','roof',[1,3,1,5,3.9,7])]


def graph(nodes):
    return dict(version=1,kind='resolved-house',nodes=nodes)


class SupportGraphTests(unittest.TestCase):
    def test_multisupport_roundtrip_and_order(self):
        nodes=example()[::-1]
        self.assertEqual(support_index(nodes)['roof'],('port','starboard'))
        self.assertEqual(build_resolved_parts(graph(nodes)),[q['part'] for q in nodes])
        r=dict(hull_id='example',family='roro',id='test')
        g=graph_from_parts(r,[q['part'] for q in nodes],dict(support=[['hull','port'],['hull','starboard'],['starboard','roof'],['port','roof'],['roof','bridge']]))
        self.assertEqual(g['nodes'][1]['also_on'],['starboard'])
        self.assertEqual(build_resolved_parts(g),[q['part'] for q in nodes])

    def test_invalid_secondary_support(self):
        for bad in ('missing','roof','bridge','port'):
            nodes=example();nodes[2]['also_on']=[bad]
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                build_resolved_parts(graph(nodes))

    def test_reject_partial_transform_without_mutation(self):
        for root in ('port','starboard','roof'):
            nodes=example();original=copy.deepcopy(nodes)
            with self.subTest(root=root),self.assertRaisesRegex(ValueError,'partial transformation'):
                transform(nodes,root,[0,6,0,2,0,3],[0,7,0,2,0,3])
            self.assertEqual(nodes,original)
        nodes=example();before=copy.deepcopy(nodes)
        transform(nodes,'bridge',[1,3,1,5,3.9,7],[1,4,1,5,3.9,7])
        self.assertEqual(nodes[:3],before[:3])
        self.assertEqual(nodes[3]['part']['box'],[1,4,1,5,3.9,7])

    def test_non_topological_attachment_order(self):
        nodes=example();nodes[2].pop('also_on')
        self.assertEqual([q['id'] for q in descendants(nodes[::-1],'port')],['bridge','roof','port'])

    def test_reject_unsupported_sweep_transform(self):
        nodes=example();nodes[3]['part']['sweep']=[];original=copy.deepcopy(nodes)
        with self.assertRaisesRegex(ValueError,'sweep-aware'):
            transform(nodes,'bridge',[1,3,1,5,3.9,7],[1,4,1,5,3.9,7])
        self.assertEqual(nodes,original)

    def test_declared_union(self):
        nodes=example();parts=[q['part'] for q in nodes]
        result=inspect_support(graph(nodes),parts)['edges'][2]['declared_support_union']
        self.assertEqual(result['parents'],['port','starboard'])
        self.assertEqual(result['contacting_parents'],['port','starboard'])
        self.assertAlmostEqual(result['coverage'],2/3)
        self.assertAlmostEqual(result['vertical_offset'],-.1)
        parts[1]['box'][5]=2.5
        self.assertEqual(inspect_support(graph(nodes),parts)['edges'][2]['declared_support_union']['status'],'unchecked')

    def test_production_ferry_supports(self):
        from src.composer import generate
        for family,length in [('roro',80),('roro',128),('bidi',96),('bidi',128)]:
            for seed,ordinal in [(19,0),(23,1)]:
                r=generate(3,family,length,'auto',seed,ordinal,1);g=r['house_graph'];parts=build_resolved_parts(g)
                roof=next(q for q in g['nodes'] if q['id']=='vehicle-roof')
                self.assertEqual(roof['also_on'],['vehicle-side-starboard']+(['vehicle-forward-bulkhead'] if family=='roro' else []))
                row=next(x for x in inspect_support(g,parts)['edges'] if x['component']=='vehicle-roof')
                u=row['declared_support_union']
                self.assertEqual(u['status'],'measured');self.assertEqual(u['parents'],u['contacting_parents'])
                self.assertGreater(u['coverage'],row['coverage'])
                self.assertAlmostEqual(u['vertical_offset'],-.1)
