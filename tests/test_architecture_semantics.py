import copy
import unittest
from src.house_design.semantics import component_role, semantic_report
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import translate_assembly, transform
from src.house_design.support_graph import attached_forest
from src.house_design.support_geometry import part_contact
from tests.test_support_graph import example, graph, node


class ArchitectureSemantics(unittest.TestCase):
    def test_role_sources(self):
        self.assertEqual(component_role(dict(id='bridge',role='bridge')).value,'wheelhouse')
        self.assertEqual(component_role(dict(id='unusual',part={'house_decals':{'role':'stack'}})).value,'funnel')
        self.assertEqual(component_role(dict(id='wheelhouse-visor',part={'ferry_decal':{'role':'visor'}})).value,'bridge-visor')
        self.assertIsNone(component_role(dict(id='wheelhouse-maybe')).value)
        self.assertEqual(component_role(dict(id='wheelhouse',semantic_role='service')).value,'service')

    def test_storeys_explicit_not_inferred(self):
        nodes=example();n=nodes[-1];n['semantic_role']='wheelhouse';n['storeys']=[dict(id='deck-1',z=[4,7])]
        original=copy.deepcopy(nodes)
        self.assertEqual(build_resolved_parts(graph(nodes)),[x['part'] for x in nodes])
        r=semantic_report(graph(nodes));self.assertEqual(r['wheelhouses'],['bridge'])
        self.assertEqual(r['components'][0]['storey_status'],'unchecked')
        self.assertEqual(r['components'][-1]['storey_status'],'authored')
        self.assertEqual(nodes,original)
        for bad in ([dict(id='one',z=[3,6])],[dict(id='one',z=[4,6]),dict(id='two',z=[5,7])],[],[dict(id='one',z=[4,float('nan')])]):
            n['storeys']=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):build_resolved_parts(graph(nodes))
        n['storeys']=original[-1]['storeys'];n['semantic_role']='imaginary'
        with self.assertRaises(ValueError):build_resolved_parts(graph(nodes))

    def test_multi_root_sweep_and_storey_translation(self):
        nodes=example();roof=nodes[2]['part'];roof['sweep']=[[[0,0,z],[6,0,z],[6,6,z],[0,6,z]] for z in (2.9,4)]
        nodes[-1]['storeys']=[dict(id='bridge',z=[4,7])];nodes.append(node('unrelated','hull',[8,10,0,2,0,3]))
        original=copy.deepcopy(nodes);identity=roof;before=part_contact(nodes[0]['part'],roof)
        ids=translate_assembly(nodes,['port','starboard'],dz=2)
        self.assertEqual(ids,('port','starboard','roof','bridge'));self.assertIs(roof,identity)
        self.assertEqual(roof['box'][4:],[4.9,6]);self.assertEqual(roof['sweep'][0][0],[0,0,4.9]);self.assertEqual(nodes[-2]['storeys'][0]['z'],[6,9]);self.assertEqual(nodes[-1],original[-1])
        after=part_contact(nodes[0]['part'],roof);self.assertAlmostEqual(before.offset,after.offset);self.assertEqual(before.coverage,after.coverage)

    def test_atomic_failures(self):
        for roots,dz in [(['port'],2),(['starboard'],2),(['port','starboard'],float('nan')),([],2)]:
            nodes=example();before=copy.deepcopy(nodes)
            with self.assertRaises(ValueError):translate_assembly(nodes,roots,dz=dz)
            self.assertEqual(nodes,before)
        nodes=example();nodes[2]['part']['sweep']=[[[0,0,0]]];before=copy.deepcopy(nodes)
        with self.assertRaises(ValueError):translate_assembly(nodes,['port','starboard'],dz=2)
        self.assertEqual(nodes,before)
        nodes=example();nodes[-1]['part']['house_decals']={'centred_storey':[[1,4],[2,4]]};before=copy.deepcopy(nodes)
        with self.assertRaisesRegex(ValueError,'absolute decal'):translate_assembly(nodes,['port','starboard'],dz=2)
        self.assertEqual(nodes,before)
        nodes=example();nodes[-1]['storeys']=[dict(id='bridge',z=[4,7])];before=copy.deepcopy(nodes)
        with self.assertRaisesRegex(ValueError,'storey-aware'):transform(nodes,'bridge',[1,3,1,5,3.9,7],[1,4,1,5,3.9,7])
        self.assertEqual(nodes,before)

    def test_production_ferry_rigid_assembly(self):
        from src.composer import generate
        r=generate(3,'roro',96,'auto',19,0,1);nodes=r['house_graph']['nodes'];before=copy.deepcopy(nodes)
        roof=next(n for n in nodes if n['id']=='vehicle-roof');parents=[roof['on'],*roof['also_on']]
        selected=attached_forest(nodes,parents);ids=translate_assembly(nodes,parents,dz=1)
        self.assertEqual(ids,tuple(n['id'] for n in selected))
        old={n['id']:n['part'] for n in before};new={n['id']:n['part'] for n in nodes}
        for a,b in zip(before,nodes):
            if b['id'] not in ids:self.assertEqual(a,b)
            else:
                for p in (b['on'],*b.get('also_on',[])):
                    if p not in ids:continue
                    c0=part_contact(old[p],a['part']);c1=part_contact(new[p],b['part'])
                    self.assertAlmostEqual(c0.offset,c1.offset);self.assertAlmostEqual(c0.coverage,c1.coverage)
        build_resolved_parts(graph(nodes))
