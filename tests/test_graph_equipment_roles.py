"""Equipment consumes the authoritative graph's role-to-part mapping."""
import copy, unittest
from src.composer import generate, HULLS, hull_input
from src.render_variants import design
from src.house_design.resolved import parts_for_role
from src import deck_gear

class GraphEquipmentRoles(unittest.TestCase):
    def test_motor_freight_mast_follows_graph(self):
        for family in ('gcv','bulker','packet','tanker'):
            with self.subTest(family=family):
                r=generate(3,family,96,'auto',19,0,1)
                h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                r['overlays']=dict(hatches=False,gear=False,masts=True)
                parts=design(s,r);helm=parts_for_role(r,parts,'wheelhouse')
                self.assertEqual(len(helm),1)
                old=deck_gear.make(s,r,parts)['mast_lines'];self.assertTrue(old)
                # Graph node identity and emitted mesh identity are different.
                edited=copy.deepcopy(r)
                node=next(q for q in edited['house_graph']['nodes'] if q['role']=='bridge')
                node['id']='primary-helm';node['height']+=1
                self.assertEqual(edited['preview_parts'],r['preview_parts'])
                parts=design(s,edited)
                self.assertEqual(parts_for_role(edited,parts,'wheelhouse')[0]['name'],'wheelhouse')
                new=deck_gear.make(s,edited,parts)['mast_lines']
                self.assertAlmostEqual(new[0][0][2]-old[0][0][2],1)
                # Role lookup must not attach to unrelated name-like geometry.
                dummy=dict(helm[0],name='wheelhouse-decoy')
                self.assertEqual(deck_gear.make(s,edited,[dummy]+parts)['mast_lines'],new)
