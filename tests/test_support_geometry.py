import unittest
from src.house_design.support_geometry import end_surface, part_contact, plan_contact
from src.house_design.architecture_audit import inspect_support
from shapely.geometry import box


def rect(name, a, b, l, r, z0, z1):
    return dict(name=name,box=[a,b,l,r,z0,z1],ch=0)


class SupportGeometry(unittest.TestCase):
    def test_signed_offset_and_coverage(self):
        result=plan_contact(box(0,0,2,2),3,box(1,0,3,2),2.9)
        self.assertEqual(result.coverage,.5)
        self.assertAlmostEqual(result.offset,-.1)

    def test_swept_roof_not_bounding_box(self):
        parent=rect('parent',0,10,0,6,0,3)
        parent['sweep']=[[[0,0,0],[10,0,0],[10,6,0],[0,6,0]],[[0,0,3],[5,0,3],[5,6,3],[0,6,3]]]
        child=rect('child',4,6,1,4,3,6)
        self.assertEqual(part_contact(parent,child).coverage,.5)
        self.assertEqual(end_surface(parent,roof=True).plan.bounds,(0.,0.,5.,6.))

    def test_vertical_end_ring_recovers_actual_horizontal_roof(self):
        p=rect('swept',0,10,0,6,0,3)
        p['sweep']=[[[x,0,0],[x,6,0],[x,6,3],[x,0,3]] for x in (0,10)]
        self.assertEqual(end_surface(p,roof=True).plan.bounds,(0.,0.,10.,6.))
        self.assertEqual(part_contact(p,rect('child',1,4,1,4,3,6)).coverage,1.)
        self.assertEqual(end_surface(p,roof=False).level,0.)
        # A fully sloped roof must not be projected onto a flat support plane.
        p['sweep'][1][2][2]=p['sweep'][1][3][2]=4
        self.assertIsNone(end_surface(p,roof=True))

    def test_cylinder_actual_segments(self):
        p=dict(name='stack',cylinder=[4,4,3,1,5],segments=4,fixed=False)
        self.assertAlmostEqual(end_surface(p,roof=False).plan.area,2.)
        self.assertEqual(end_surface(p,roof=True).level,8.)

    def test_audit_does_not_measure_missing_or_hull(self):
        g=dict(version=1,kind='resolved-house',nodes=[dict(id='parent',on='hull'),dict(id='child',on='parent'),dict(id='missing',on='parent')],layout=dict(support=[['parent','child']]))
        parent=rect('parent',0,6,0,6,0,3);child=rect('child',1,5,1,5,3,6)
        report=inspect_support(g,[parent,child,rect('unmapped',0,2,0,2,0,1)])
        self.assertEqual([r['status'] for r in report['edges']],['unchecked','measured','unchecked'])
        self.assertTrue(report['edges'][1]['edge_in_layout'])
        self.assertEqual(report['edges'][1]['coverage'],1.)
        self.assertEqual(report['unmapped_parts'],['unmapped'])
        self.assertEqual(inspect_support(None,[])['status'],'unchecked')

    def test_audit_uses_rendered_parts(self):
        parent=rect('parent',0,2,0,2,0,3);child=rect('child',1,3,0,2,3,6)
        g=dict(version=1,kind='resolved-house',nodes=[dict(id='child',on='parent',part=rect('child',0,2,0,2,3,6))])
        self.assertEqual(inspect_support(g,[parent,child])['edges'][0]['coverage'],.5)
        self.assertEqual(inspect_support(g,[parent,child,child])['edges'][0]['status'],'unchecked')

    def test_coplanar_union_support_is_not_a_declared_parent(self):
        g=dict(version=1,kind='resolved-house',nodes=[dict(id='roof',on='port')])
        parts=[rect('port',0,6,0,2,0,3),rect('starboard',0,6,4,6,0,3),
               rect('wrong-level',0,6,2,4,0,2),rect('roof',0,6,0,6,2.9,4)]
        e=inspect_support(g,parts)['edges'][0]
        self.assertAlmostEqual(e['coverage'],1/3)
        self.assertEqual(e['coplanar_candidates'],['port','starboard'])
        self.assertAlmostEqual(e['coplanar_union_coverage'],2/3)
        self.assertEqual(e['parent'],'port')

    def test_explicit_hull_deck_evidence_does_not_certify_whole_hull(self):
        import numpy as np
        from types import SimpleNamespace
        from src.house_design.support_geometry import horizontal_deck_surfaces
        verts=np.array([[[0,0,2],[4,0,2],[4,4,2]],[[0,0,2],[4,4,2],[0,4,2]],
                        [[0,0,3],[4,0,3],[4,4,3]],[[0,0,4],[4,0,4],[4,4,5]]])
        m=SimpleNamespace(vertices=verts,normals=np.broadcast_to([0.,0.,1.],verts.shape),
                          component_ids=np.array([1,1,2,1]),component_names=('deck','bulwark-cap'))
        decks=horizontal_deck_surfaces(m,1)
        self.assertEqual(len(decks),1);self.assertEqual(decks[0].plan.area,16.)
        g=dict(version=1,kind='resolved-house',nodes=[dict(id='child',on='hull')])
        e=inspect_support(g,[rect('child',0,4,0,4,1.9,4)],hull_decks=decks)['edges'][0]
        self.assertEqual(e['status'],'unchecked')
        self.assertAlmostEqual(e['explicit_deck_planes'][0]['coverage'],1.)
        self.assertAlmostEqual(e['explicit_deck_planes'][0]['vertical_offset'],-.1)
