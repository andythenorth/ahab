"""M11–M22 production mail packets and retained passenger lineage."""
import copy,unittest
import numpy as np
from shapely.geometry import Point,box
from src.composer import generate,compatible,hull_input,SIZES
from src.house_design.mail_packet import arrangements,PRIMARY
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import footprint,top,bottom
from src.house_design.steam_mail import reroll
from src.hull import hull_rings,SCALE,base_ship_faces
from src.raised_ends import build
from src.render_variants import mesh
from src import deck_gear

class MailPacket042(unittest.TestCase):
 def test_catalog_and_tangent(self):
  for n in SIZES:
   h,= [h for h in compatible(2,'mail',n) if h.get('mail_packet')];s,_=hull_input(h)
   self.assertNotIn(h,compatible(2,'pax',n));self.assertNotIn(h,compatible(2,'packet',n))
   self.assertEqual(len(arrangements(h)),10 if n<=64 else 12)
   if n>=80:
    _,audit=build(s,base_ship_faces(s),['bow']);self.assertEqual(audit['wall']['nonmanifold_edges'],0);self.assertLess(audit['wall']['maximum_seam_normal_error_deg'],1e-4)
 def test_selection(self):
  for n in SIZES:
   h,=[h for h in compatible(2,'mail',n) if h.get('mail_packet')];count=len(arrangements(h))
   rs=[generate(2,'mail',n,h['id'],1024,i) for i in range(count)]
   self.assertEqual(len({r['mail_form'] for r in rs}),count)
   self.assertEqual({r['mail_bulwark_colour'] for r in rs},{'white','hull'})
   self.assertEqual({r['window_style'] for r in rs},{'C1','C2'})
   mixed=[generate(2,'mail',n,'auto',1024,i) for i in range(4)]
   self.assertEqual([r['mail_lineage'] for r in mixed],['geared-packet']*3+['passenger-mail'])
   self.assertEqual(generate(2,'mail',n,'auto',1024,2,0)['mail_form'],PRIMARY[n])
   self.assertTrue(generate(2,'mail',n,'passenger-mail',1024,0)['steam_mail'])
   self.assertEqual(rs[0],generate(2,'mail',n,h['id'],1024,0))
 def test_geometry_and_equipment(self):
  for n in SIZES:
   h,=[h for h in compatible(2,'mail',n) if h.get('mail_packet')];s,_=hull_input(h);cy=s['beam']*SCALE/2
   for i in range(len(arrangements(h))):
    r=generate(2,'mail',n,h['id'],1024,i);ps=r['preview_parts'];self.assertEqual(ps,build_resolved_parts(r['house_graph']));mesh(ps,1)
    solid=[p for p in ps if not p['name'].startswith('bulwark')]
    for hold in r['mail_holds']:
     a,b=hold['span'];w=hold['width'];self.assertGreaterEqual(b-a+1e-7,3.4 if n==44 else 5 if n==64 else 6.5)
     fp=box(a,cy-w/2,b,cy+w/2);self.assertTrue(all(fp.intersection(footprint(p)).area<.001 for p in solid))
    eq=deck_gear.make(s,r,ps)
    prisms=[(p,bottom(p),top(p),footprint(p)) for p in solid+eq['hatches']]
    for A,C,_,_ in eq['gear_lines']+eq['mast_lines']:
     for pt in np.linspace(A,C,91)[1:]:
      for p,lo,hi,fp in prisms:
       self.assertFalse(lo+.09<pt[2]<hi-.09 and fp.contains(Point(*pt[:2])),(n,r['mail_form'],p['name']))
    for layer in ('hatches','gear','masts'):
     q=copy.deepcopy(r);q['overlays'][layer]=False;e=deck_gear.make(s,q,ps)
     if layer=='hatches':self.assertFalse(e['hatches']);self.assertEqual(e['gear_lines'],eq['gear_lines']);self.assertEqual(e['mast_lines'],eq['mast_lines'])
     if layer=='gear':self.assertFalse(e['gear_lines'] or e['gear_solids']);self.assertEqual(e['hatches'],eq['hatches']);self.assertEqual(e['mast_lines'],eq['mast_lines'][2*len(r['mail_holds']):])
     if layer=='masts':self.assertEqual(e['mast_lines'],eq['mast_lines'][:2*len(r['mail_holds'])]);self.assertEqual(e['gear_lines'],eq['gear_lines'])
    q=copy.deepcopy(r);reroll(q,19);self.assertNotEqual(r['window_style'],q['window_style']);np.testing.assert_array_equal(mesh(ps,1).vertices,mesh(q['preview_parts'],1).vertices)
    self.assertEqual(q['preview_parts'],build_resolved_parts(q['house_graph']))
