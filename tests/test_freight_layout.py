"""Procedural freight: deterministic choices and native clearance."""
import unittest
import numpy as np
from src.composer import generate
from src.freight_layout.arrangements import layout, STATIONS, MIN_COVER, PROFILES
from src.house_design.resolved import build_resolved_parts
from src.render_variants import mesh
from src.frozen_freight import verify


def penetrates(a,b,box):
    """Static segment vs open bounding box; excludes subpixel contact."""
    a=np.asarray(a);d=np.asarray(b)-a;lo=0.;hi=1.
    for i in range(3):
        l,u=box[i*2:i*2+2];l+=.02;u-=.02
        if abs(d[i])<1e-9:
            if not l<a[i]<u:return False
        else:
            s,t=sorted([(l-a[i])/d[i],(u-a[i])/d[i]])
            lo=max(lo,s);hi=min(hi,t)
            if lo>=hi:return False
    return lo<hi


class FreightLayout(unittest.TestCase):
    def test_layouts_80(self): self.check_layouts(80)
    def test_layouts_96(self): self.check_layouts(96)
    def test_layouts_112(self): self.check_layouts(112)
    def test_layouts_128(self): self.check_layouts(128)
    def check_layouts(self, size):
        verify()
        for n in (size,):
            for slot in range(4):
                for mode in ('flat','enclosed'):
                    for profile in range(len(PROFILES)):
                        _,_,r=layout(n,slot,'liner',mode,profile)
                        _,_,q=layout(n,slot,'reefer',mode,profile)
                        core=lambda rec:[p for p in rec['preview_parts'] if not p.get('freight_role')]
                        self.assertEqual(core(r),core(q))
                        for rec in (r,q):
                            with self.subTest(id=rec['id']):
                                self.assertEqual(build_resolved_parts(rec['house_graph']),rec['preview_parts'])
                                mesh(rec['preview_parts'],1)
                                g=rec['frozen_freight_gear'];mesh(g['hatches'],1);mesh(g['gear_solids'],1)
                                e=rec['study_equipment'];holds=e['holds'];pads=e['pads']
                                self.assertTrue(all(b-a-1.3>=MIN_COVER[n]-1e-8 for a,b in holds))
                                for a,b in holds:
                                    self.assertTrue(any(x<=a<b<=y+1e-8 for x,y in e['spans']))
                                    self.assertFalse(any(min(b,y)-max(a,x)>1e-8 for x,y in pads))
                                for c in e['cranes']:
                                    self.assertTrue(c['targets'])
                                    self.assertTrue(all(any(a<t<b for a,b in holds) for t in c['targets']))
                                self.assertEqual(sum(p.get('freight_role')=='cold-store' for p in rec['preview_parts']),len(pads) if rec['r89_kind']=='reefer' else 0)
                                for p in rec['preview_parts']:
                                    if p['name']=='enclosed-poop':self.assertEqual(mode,'enclosed')
                                for a,b,*_ in g['gear_lines']:
                                    for p in rec['preview_parts']+g['hatches']:
                                        if 'box' in p:self.assertFalse(penetrates(a,b,p['box']),p['name'])
    def test_composer_routes(self):
        for n in STATIONS:
            for family in ('packet','reefer'):
                choices=[]
                for i in range(24):
                    r=generate(2,family,n,'auto',417,i,1)
                    f=r['freight_layout'];choices.append((f['slot'],f['stern'],f['profile']))
                    self.assertEqual(r['family'],family)
                    self.assertEqual(build_resolved_parts(r['house_graph']),r['preview_parts'])
                self.assertEqual(len(set(choices)),24)
                r=generate(2,family,n,'auto',417,0,0)
                self.assertEqual(r['freight_layout']['station'],STATIONS[n][0])
                self.assertEqual(r['freight_layout']['stern'],'flat')
                self.assertEqual(r['freight_layout']['profile'],'reference')
    def test_large_station_separation(self):
        self.assertGreater(min(STATIONS[112])-max(STATIONS[128]),.03)
        self.assertTrue(all('crown-bridge' not in {p['name'] for p in layout(128,i,'liner','flat',1)[2]['preview_parts']} for i in range(4)))
