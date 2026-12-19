"""Reviewed Gen 3 ferry anchor massing; no renderer or process side effects."""
import numpy as np
from ..composition.funnel_meshes import cylinder_part
from ..composer import HULLS,hull_input
from ..hull import SCALE,hull_rings, native_deck_profile
from ..render_variants import rect
from ..component_geometry import shell, span_stations
from .resolved import build_resolved_parts
from .semantics import ROLE_MAP
from types import SimpleNamespace
rv=SimpleNamespace(rect=rect)
SIZES=(44,64,80,96,112,128)
D={44:(3.6,2.9,3.1,3.9),64:(4.1,3.25,3.4,4.4),80:(4.5,3.45,3.5,4.8),96:(4.65,3.6,3.7,5),112:(4.8,3.7,3.8,5.3),128:(5,3.8,3.9,5.6)}
def roro_longitudinal_plan(n, alt=False):
 """Reserve the reviewed forward helm before constructing supporting masses.

 The access envelope and hull clearance retain the reviewed RoRo policy.
 The aft funnel reservation on covered ferries is relative to the helm.
 This is the anchor stage only: seeded envelope transforms remain separate.
 """
 if n<=64 and not alt:
  a=n*.14;ua=a+.6;ba=ua;be=ua+min(n*.15,7.5)
  b=n*.45
  return dict(deck_span=(a,b),saloon_span=(a,b),helm_span=(ba,be),funnel_x=b-1.6,funnel_radius=1)
 a=n*.135;ua=a+1.2;ba=ua+.2;be=ua+min(9,n*.115)
 b=n*(.81 if not alt else .73);ub=a+(b-a)*(.71 if not alt else .80)
 r=1.65 if n<=80 else 2.0;fx=min(ub-r-.4,max(be+r+.7,ua+(ub-ua)*.73))
 return dict(deck_span=(a,b),saloon_span=(ua,ub),helm_span=(ba,be),funnel_x=fx,funnel_radius=r)

def make(n,f,alt=False,hull=None):
 hid=f'coastal-g3-{n}-continuous-v2' if f=='pax' else f'{f}-g3-{n}-v1';h=hull or next(h for h in HULLS if h['id']==hid);hid=h['id'];s,idx=hull_input(h)
 xs,zs,width=native_deck_profile(s);half=width/2;cy=s['beam']*SCALE/2;B=2*cy;hl,hu,hbr,hclear=D[n];parts=[];nodes=[];name=f'{f.upper()}-{n}'+('-B' if alt else '-A')
 def deck(a,b):
  xx=span_stations(xs,a,b);zz=np.interp(xx,xs,zs);return float(zz.min()),float(zz.max())
 def fit(a,b):return float(np.interp(span_stations(xs,a,b),xs,half).min())
 def add(p,parent='hull',role=None,roof=None,semantic_role=None,**extra):
  if role:p['ferry_decal']=dict(role=role,roof=roof,**extra);p['house_decals']={'study':True,**({'roof':'study'} if roof else {})}
  nodes.append(dict(id=p['name'],on=parent,part=p,semantic_role=semantic_role or ROLE_MAP[role]));parts.append(p);return p
 def box(nm,a,b,hw,z0,z1,parent='hull',role=None,roof=None,y=None,ch=.38,**ex):
  y=cy if y is None else y;return add(rv.rect(nm,a,b,y-hw,y+hw,z0,z1,min(ch,hw*.25,(b-a)*.15)),parent,role,roof,**ex)
 def shaped(nm,a,b,hw,z0,z1,parent='hull',role='saloon',roof='warm',fore=.78,aft=.82):
  c=min(2,(b-a)*.12);ss=[a,a+c,b-c,b];ww=np.minimum(np.interp(ss,xs,half)-.35,hw)*[fore,1,1,aft];return add(shell(nm,ss,ww,cy,z0,z1),parent,role,roof)
 def funnel(nm,x,y,z,r,h,parent):return add(cylinder_part('funnel-'+nm,(x,y,z-.08),r,h,window=False),parent,semantic_role='funnel')
 def bridge(nm,a,b,hw,z,parent,double=False,y=None):return box(nm,a,b,hw,z-.08,z+hbr,parent,'bridge','grey',y=y,ch=.65,double=double)
 lane=None
 roro_plan=roro_longitudinal_plan(n,alt) if f=='roro' else None
 if f=='pax':
  a=n*(.21 if not alt else .16);b=n*(.88 if n<80 else .90);lo,hi=deck(a,b);z=hi+hl;hw=cy*.89;shaped('main-saloon',a,b,hw,lo-.20,z,fore=.72,aft=.70)
  if n>=80 or alt:
   ua=a+max(1,n*.025);ub=a+(b-a)*(.62 if not alt else .78);uz=z+hu;uw=min(hw*.77,fit(ua,ub)*.85);shaped('upper-saloon',ua,ub,uw,z-.08,uz,'main-saloon',fore=.82,aft=.77);be=ua+min(9.5,n*.14);bridge('wheelhouse',ua+.25,be,min(hw*.92,fit(ua,be)*.9),uz,'upper-saloon');r=1.5 if n<=80 else 1.95;fx=max(be+r+.75,ub-r-1.1);funnel('main',fx,cy,uz,r,4.4 if n<=80 else 5.3,'upper-saloon')
  else:
   ua=a+1;be=ua+min(7.4,n*.16);bridge('wheelhouse',ua,be,min(hw*.84,fit(ua,be)*.9),z,'main-saloon');r=1.25 if n==44 else 1.5;fx=be+max(r+1.2,(b-be)*.36);funnel('main',fx,cy,z,r,3.4 if n==44 else 4,'main-saloon')
  layout='Island passenger ferry; aft promenade and forward wheelhouse'
 elif f=='roro' and n<=64 and not alt:
  a,b=roro_plan['saloon_span'];ba,be=roro_plan['helm_span'];lo,hi=deck(a,b);z=hi+hl;hw=min(cy*.87,fit(a,b)*.91);shaped('forward-saloon',a,b,hw,lo-.15,z,fore=.77,aft=.90);bridge('wheelhouse',ba,be,hw*.9,z,'forward-saloon');funnel('main',roro_plan['funnel_x'],cy,z,roro_plan['funnel_radius'],3.6,'forward-saloon');lane=dict(span=[b,n],clear_width=round(B*.67,2),open=True);layout='Open stern-loader with forward passenger house'
 elif f=='bidi' and n<=80 and not alt:
  a=n*.22;b=n-a;lo,hi=deck(a,b);outer=min(cy*.94,fit(a,b)-.25);wh=max(1.4,outer*.34);y=cy+outer-wh;z=hi+hl;box('side-saloon',a,b,wh,lo-.15,z,role='saloon',roof='warm',y=y,ch=.5);bl=min(9,n*.18);bridge('wheelhouse',n/2-bl/2,n/2+bl/2,wh+.25,z,'side-saloon',double=True,y=y);r=.85 if n<=64 else 1.05
  for j,fx in enumerate([a+1.9,b-1.9]):funnel(str(j),fx,y,z,r,2.8 if n<=64 else 3.3,'side-saloon')
  box('opposite-rail',a,b,.36,lo-.12,hi+1.1,y=cy-outer+.36,ch=.1,semantic_role='rail');lane=dict(span=[0,n],clear_width=round(2*outer-2*wh-.72,2),open_ends=['bow','stern'],open=True);layout='Open double-ended deck; side saloon and side helm'
 else:
  if roro_plan:a,b=roro_plan['deck_span']
  else:a=n*(.21 if not alt else .16);b=n-a
  lo,hi=deck(a,b);hw=min(cy*.95,fit(a,b)-.28);wall=1.35 if n<=80 else 1.55;roof=hi+hclear+.9
  for side,y in [('port',cy-hw+wall/2),('starboard',cy+hw-wall/2)]:box('vehicle-side-'+side,a,b,wall/2,lo-.12,roof-.75,role='vehicle',y=y,ch=0)
  if f=='roro':box('vehicle-forward-bulkhead',a,a+1.05,hw-wall,lo-.12,roof-.75,ch=0,semantic_role='vehicle-bulkhead')
  box('vehicle-roof',a,b,hw,roof-.85,roof,'vehicle-side-port','deck','warm',ch=.25)
  nodes[-1]['also_on']=['vehicle-side-starboard']+(['vehicle-forward-bulkhead'] if f=='roro' else [])
  if roro_plan:
   ua,ub=roro_plan['saloon_span'];ba,be=roro_plan['helm_span']
  else:ua=a+1.2;ub=b-1.2
  uz=roof+hu
  shaped('passenger-saloon',ua,ub,hw*.79,roof-.08,uz,'vehicle-roof',fore=.82,aft=.82)
  if f=='roro':
   bridge('wheelhouse',ba,be,hw*.91,uz,'passenger-saloon');funnel('main',roro_plan['funnel_x'],cy,uz,roro_plan['funnel_radius'],4.5 if n<=80 else 5.3,'passenger-saloon')
  elif alt or n>=112:
   bl=min(8.4,n*.10);bridge('wheelhouse-fore',ua,ua+bl,hw*.89,uz,'passenger-saloon',double=True);bridge('wheelhouse-aft',ub-bl,ub,hw*.89,uz,'passenger-saloon',double=True);funnel('central',n/2,cy,uz,1.5 if n<=96 else 1.8,4.2,'passenger-saloon')
  else:
   bl=min(9,n*.115);bridge('wheelhouse',n/2-bl/2,n/2+bl/2,hw*.91,uz,'passenger-saloon',double=True)
   for j,x in enumerate([ua+2.4,ub-2.4]):funnel(str(j),x,cy,uz,1.5,4.2,'passenger-saloon')
  lane=dict(span=[a+1.05,n] if f=='roro' else [0,n],covered_span=[a+1.05 if f=='roro' else a,b],clear_width=round(2*(hw-wall),2),clear_height=round(roof-.85-hi,2),open_ends=['stern'] if f=='roro' else ['bow','stern']);layout='Covered stern-loader' if f=='roro' else 'Covered double-ended ferry with symmetric upperworks'
 graph=dict(version=1,kind='resolved-house',hull_id=hid,family=f,candidate=name,layout=dict(description=layout,vehicle_lane=lane),nodes=nodes);build_resolved_parts(graph)
 if lane:assert lane['clear_width']>2 and lane.get('clear_height',5)>3
 r=dict(id=name,family=f,generation=3,length_px=n,hull_id=hid,preview_parts=parts,grammar_version=2,pixel_hints='semantic',deck_colour='grey');return s,idx,r,graph
