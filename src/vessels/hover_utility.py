"""Reviewed utility hoverzellepin architecture and face paint (0.6.22).
Six bounded topologies, shared footprint/support/clearance builder. Native sprite-space units.
Doors are closed face decals; ramps are fixed stowed proxies; optional low deck-cargo proxy retained.
"""
from src.composition.decals import paint_glazing, paint_access
import json, random
from src.house_design.material_profiles import checkerboard
import numpy as np
from shapely.geometry import Polygon, box
from shapely.affinity import translate, scale as reflect_poly
from .. import sprites, pixel_hints
from ..paths import APP_ROOT as ROOT
from . import hover_reviewed as hr, hovercraft as hc, hover_shader as hs, hover_geometry as hg

def recipe(suffix,mode,seed):
 hid='hover-g3-'+suffix;r=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())['hover_base'].copy();L,B=r['L'],r['B'];parts=[];nodes=[];fans=[];zones=[];ramps=[];doors=[]
 def pick(k,v):return random.Random(f'{seed}:{k}').choice(v)
 deck=Polygon(hg.outline(L-5,B-4,max(.2,B*r['corner']-.7))+[L/2,0]);z=.25
 count=1 if L==44 and B<=20 else 2;D=round(min(B*(.52 if count==1 else .35),L*(.21 if count==1 else .16),15)*pick('diameter',[.94,1]),2);aft=L*.83
 for y in ([0] if count==1 else [-B*.27,B*.27]):fans.append(dict(x=aft,y=y,D=D,mode='duct',mount=.2))
 start=max(5,round(L*.13));end=round(aft-(.87*D+1)/.78,2);avail=end-start
 def add(n,a,b,w,h,fr=1.2,rr=.8,bottom=.25,parent='deck',cy=0):
  assert b-a>=2.8 and w>=2.7,(n,'size');half=w/2;f=min(fr,(b-a)*.32,half*.83);g=min(rr,(b-a)*.28,half*.78);poly=Polygon([(b,half-g),(b-g,half),(a+f,half),(a,half-f),(a,-half+f),(a+f,-half),(b-g,-half),(b,-half+g)])
  poly=translate(poly,yoff=cy)
  if parent=='deck':assert deck.buffer(.03).covers(poly),(n,'deck')
  else:
   p=next(p for p in nodes if p['name']==parent);assert p['poly'].buffer(.03).covers(poly) and abs(p['top']-bottom)<1e-6,(n,'support')
  for p in nodes:
   if min(p['top'],bottom+h)-max(p['bottom'],bottom)>1e-6:assert p['poly'].intersection(poly).area<1e-6,(n,'collision')
  parts.append([n,a/L,b/L,cy/B,w/B,bottom,h,fr,rr,0]);nodes.append(dict(name=n,parent=parent,poly=poly,bottom=bottom,top=bottom+h))
 def zone(role,a,b,w):
  if b-a>=3.5:
   p=box(a,-w/2,b,w/2);assert deck.buffer(.05).covers(p);assert all(p.intersection(q['poly']).area<1e-6 for q in nodes);zones.append(dict(role=role,box=[a,b,0,w]))
 w=min(B-7,B*pick('width',[.47,.54,.60]));h=pick('cabin-height',[4.3,5,5.7]);cl=min(avail*.65,max(7,round(L*pick('cablen',[.13,.16,.19]))))
 def add_ramp(name,a,b,cy,rw):
  p=box(a,cy-rw/2,b,cy+rw/2);assert deck.buffer(.04).covers(p),(name,'fit');assert all(p.intersection(q['poly']).area<1e-6 for q in nodes),(name,'overlap');ramps.append(dict(name=name,box=[a,b,cy,rw]))
 def bow_ramp(b,rw):
  a=3.
  while a<b-1 and not deck.buffer(.04).covers(box(a,-rw/2,b,rw/2)):a+=.25
  assert b-a>=1.5,('ramp length',L);add_ramp('ramp-bow',a,b,0,rw)
 if mode=='patrol':
  a=start;b=a+cl;add('pilot',a,b,w,h+1.5,2.7,.05);tail=min(end-b-1,max(0,avail*pick('crew-length',[.27,.38,.48])))
  if tail>=3.1:add('cabin-crew',b,b+tail,w*.94,h,.05,1.4);b+=tail
  zone('service',b+.7,end,min(B*.66,B-7))
 elif mode=='response':
  bl=min(avail*.70,max(8,round(L*pick('body-length',[.19,.24,.29]))));a=end-bl;b=end;bh=pick('base-height',[3.5,4.2,4.9]);add('cabin-crew',a,b,w,bh,1.5,1.2)
  if bl>=7.5:
   pl=min(bl-2.2,max(4.2,cl*.83));add('pilot',a+1.1,a+1.1+pl,w*.80,pick('bridge-height',[3.1,3.8,4.5]),1.1,.65,z+bh,'cabin-crew')
  zone('work',start,a-.75,min(B*.70,B-7))
 elif mode=='survey':
  bl=min(avail-1,max(9,avail*pick('room-length',[.56,.64,.72])));a=start+(avail-bl)*.34;b=a+bl;bh=pick('base-height',[4.3,5,5.7]);add('cabin-crew',a,b,w,bh,2,1.4)
  pl=0
  if bl>=7.5:
   pl=min(bl-2.4,max(4.2,cl*.84));add('pilot',a+1.2,a+1.2+pl,w*.80,pick('bridge-height',[3,3.7,4.3]),1.2,.65,z+bh,'cabin-crew')
  if L>=96 and bl>22:
   aa=b-min(11,bl*.27);bb=b-1.5
   if aa>a+1.2+pl+1 and bb-aa>=3.2:add('machine-house',aa,bb,w*.70,1.9,.65,.65,z+bh,'cabin-crew')
  zone('work',start,a-.6,min(B*.65,B-7));zone('service',b+.6,end,min(B*.65,B-7))
 elif mode=='split':
  lane=round(max(6.5,B*pick('lane',[.30,.35,.39])),1);outer=min(B/2-3,B*.39);inner=lane/2+.65;pw=outer-inner;assert pw>=3.4,('pod breadth',pw)
  cy=(inner+outer)/2;pa=start+1;pb=pa+min(avail*.32,max(7,L*pick('pod-length',[.10,.13,.15])));ha=pb;hb=min(end-1,ha+max(8,avail*pick('house-length',[.42,.50,.57])));assert hb-ha>=6
  h=pick('house-height',[4.3,5.0,5.7]);w=min(B-6,max(w,2*outer-1));ph=h+pick('pod-height',[1.8,2.5,3.1])
  for name,y in [('pilot-port',-cy),('pilot-starboard',cy)]:add(name,pa,pb,pw,ph,1.4,.05,cy=y)
  add('cabin-crew',ha,hb,w,h,.45,1.4);zone('loading',start,ha-.05,lane);bow_ramp(start+.5,lane-.8);doors.append(dict(face='bow',center=0,width=min(lane-1,w-2),height=min(4.1,h-.7)));zone('service',hb+.7,end,min(B*.60,B-7))
 elif mode=='bow':
  ha=start+min(avail*.36,max(3.5,L*pick('loading-length',[.075,.105,.14])));hb=min(end-1,ha+max(8,avail*pick('house-length',[.50,.61,.68])));assert hb-ha>=6
  w=min(B-7,B*.66);add('cabin-crew',ha,hb,w,h,.7,1.3);pl=min(hb-ha-2.2,max(4.2,L*.13));add('pilot',ha+1.1,ha+1.1+pl,w*.82,pick('bridge-height',[3.2,3.9,4.6]),1.2,.7,z+h,'cabin-crew');rw=min(w-1.6,B*.52);zone('loading',start,ha-.05,rw);bow_ramp(start+.5,rw-.6);doors.append(dict(face='bow',center=0,width=rw-.65,height=min(4.3,h-.65)));zone('service',hb+.7,end,min(B*.60,B-7))
 else:
  w=min(B-9,B*pick('side-width',[.46,.51,.56]));ha=start+avail*.16;hb=min(end-1,ha+avail*pick('house-length',[.58,.64,.70]));add('cabin-crew',ha,hb,w,h,1.5,1.1);pl=min(hb-ha-2.4,max(4.2,L*.13));add('pilot',ha+1.2,ha+1.2+pl,w*.82,pick('bridge-height',[3.1,3.8,4.5]),1.3,.65,z+h,'cabin-crew');cx=ha+(hb-ha)*pick('door-x',[.55,.65,.72]);dw=min(max(4,L*.075),hb-ha-4);rw=dw+.6
  for sign,side in [(-1,'port'),(1,'starboard')]:
   outer=B/2-2.1
   while outer>w/2+1.5 and not deck.buffer(.04).covers(box(cx-rw/2,min(sign*w/2,sign*outer),cx+rw/2,max(sign*w/2,sign*outer))):outer-=.25
   assert outer-w/2>=1.5;add_ramp('ramp-'+side,cx-rw/2,cx+rw/2,sign*(outer+w/2)/2,outer-w/2);doors.append(dict(face=side,center=cx,width=dw,height=min(4.2,h-.65)))
  zone('work',start,ha-.6,min(B*.62,B-7));zone('service',hb+.6,end,min(B*.62,B-7))
 for f in fans:
  x,y,D=f['x'],f['y'],f['D'];assert deck.buffer(.1).covers(box(x-.69*D,y-.275*D,x+.35*D,y+.275*D)),('pylon fit',hid)
  for sc in [1,.78]:
   fb=box(x-.87*D/sc-.2,y-D/2-.25,x+.47*D/sc+.2,y+D/2+.25);assert all(p['poly'].intersection(fb).area<1e-6 for p in nodes),('fan clearance',hid)
 # Validate mirrored resolved footprints and vertical supports.
 for p in nodes:
  partner=p['name'].replace('port','starboard') if 'port' in p['name'] else p['name'].replace('starboard','port') if 'starboard' in p['name'] else p['name']
  q=next(q for q in nodes if q['name']==partner)
  assert reflect_poly(p['poly'],xfact=1,yfact=-1,origin=(0,0)).symmetric_difference(q['poly']).area<1e-6 and p['bottom']==q['bottom'] and p['top']==q['top'],('symmetry',p['name'])
 for f in fans:
  for sc in (1,.78):
   x,y,D=f['x'],f['y'],f['D']; fb=box(x-.87*D/sc-.2,y-D/2-.25,x+.47*D/sc+.2,y+D/2+.25)
   for area in zones+ramps:
    a,b,cy,w=area['box'];assert box(a,cy-w/2,b,cy+w/2).intersection(fb).area<1e-6,('working zone/fan',area)
 # Retain the legacy optional low cargo proxy, confined to a work/service zone.
 # Loading thresholds are never covered. The reviewed permanent mesh is unchanged.
 usable=[q['box'] for q in zones if q['role']!='loading' and q['box'][1]-q['box'][0]>=4.5]
 payload=[];cargo=None
 if usable:
  a,b,cy,cw=max(usable,key=lambda v:(v[1]-v[0])*v[3]);cargo=[a,b,cy,cw]
  length=min(b-a-1.2,12);center=(a+b)/2
  payload=[[center-length/2,center+length/2,cy,min(cw-1.2,8),.9]]
 r.update(id=f'U-{mode}-{suffix}-{seed}',family='hover-utility',hull_id=hid,architecture=mode,assembly=parts,fan_specs=fans,fan_positions=[(f['x'],f['y']) for f in fans],fans=count,D=D,fan_depth=5.8,window_style=pick('glazing',['divided','small-panes','wraparound']),cargo_zone=cargo,payload=payload,ramp=None,work_zones=zones,ramps=ramps,doors=doors,seed=seed,support_graph=[dict(name=p['name'],parent=p['parent'],bottom=p['bottom'],top=p['top'],polygon=list(p['poly'].exterior.coords)) for p in nodes]);return r
def paint(r,m,d,style=2,*,audit=None):
 p,ids,vents,windows,loc,ln,light=hs.shade(r,m,d,hc.scale(d),paint=hr.REVIEW_PAINT,surface_data=True);dec=np.where(windows!=0,windows,vents).astype(np.uint8);hint=np.zeros_like(p);sc=hc.scale(d);x,y,z=loc.transpose(2,0,1);parity=checkerboard(p.shape)
 for i,n in enumerate(m.component_names,1):
  mask=ids==i
  if not mask.any():continue
  k=n.split('-')[-1] if n.startswith('fan') else n
  if k=='duct':hint[mask&(ln[...,2]>.55)]=14;hint[mask&(ln[...,2]<-.35)]=7
  if k=='inner':hint[mask&(ln[...,2]<.15)]=2
  if k=='blade':hint[mask]=np.where(light[mask]>.78,6,2)
  if k=='deck':
   flat=mask&(ln[...,2]>.9);hint[flat]=10
   for q in r['work_zones']:
    a,b,cy,w=q['box'];area=flat&(x>=a)&(x<=b)&(abs(y-cy)<=w/2);hint[area]=np.where(parity[area],8,9)
    if style==2 and r['L']>=80:dec[area&((abs(y-cy)>w/2-.65)|(x<a+.65))]=7
  if n.startswith('ramp-'):
   flat=mask&(ln[...,2]>.90);dec[mask]=0
   vv=m.vertices[m.component_ids==i].reshape(-1,3)*sprites.S;lo=vv.min(0);hi=vv.max(0);edge=np.minimum.reduce([x-lo[0],hi[0]-x,y-lo[1],hi[1]-y]);hint[flat]=np.where(parity[flat],7,8);dec[flat&(edge<.75)]=5
   threshold=flat&((x>hi[0]-.85) if n=='ramp-bow' else (abs(y)<min(abs(lo[1]),abs(hi[1]))+.85));dec[threshold]=12
   continue
  if not (n.startswith(('pilot','cabin')) or 'machine-house' in n):continue
  vv=m.vertices[m.component_ids==i].reshape(-1,3)*sprites.S;lo=vv.min(0);hi=vv.max(0);h=hi[2]-lo[2];u=(x-lo[0])*sc;span=(hi[0]-lo[0])*sc;uy=y-lo[1];width=hi[1]-lo[1];edge=np.minimum.reduce([x-lo[0],hi[0]-x,y-lo[1],hi[1]-y]);side=mask&(abs(ln[...,1])>.88)&(abs(ln[...,2])<.2);front=mask&(ln[...,0]<-.42)&(abs(ln[...,2])<.2);flat=mask&(ln[...,2]>.94);roof=mask&(ln[...,2]>.66);pilot=n.startswith('pilot');machine='machine-house' in n
  dec[mask]=0;hint[flat]=11 if pilot else 10;sel=roof&(edge<1);hint[sel]=np.where(light[sel]>.65,12,8)
  if pilot:
   face=mask&(abs(ln[...,2])<.2);win=face&((front&(uy>.55)&(uy<width-.55))|(side&(u<span*.59)&(u>.65)))&(z>hi[2]-min(3.4,h-.55))&(z<hi[2]-.65)
   if style==2:win&=(~front)|((abs(uy-width/2)>.5)|(width<7))
   glazing=r.get('utility_glazing','reviewed')
   if glazing=='small-panes':win&=np.where(front,((uy-.55)%2.8<1.8),((u-.65)%2.8<1.8))
   elif glazing=='wraparound':
    win=face&((front&(uy>.55)&(uy<width-.55))|(side&(u<span*.73)&(u>.65)))&(z>hi[2]-min(3.4,h-.55))&(z<hi[2]-.65)
   paint_glazing(dec,win,ln,heading=d)
   if span>=5:dec[side&(u>span-2.3)&(u<span-.65)&(z>lo[2]+.4)&(z<hi[2]-.75)]=7
  elif machine:dec[side&(u>1)&(u<span-1)&(z>lo[2]+.5)&(z<hi[2]-.5)]=5
  else:
   win=side&(u>1)&(u<min(span*.58,span-3))&((u-1)%4.4<2.4)&(z>hi[2]-2.6)&(z<hi[2]-.8);paint_glazing(dec,win,ln,heading=d);paint_access(dec,side&(u>span-3.4)&(u<span-1)&(z>lo[2]+.45)&(z<hi[2]-.6),legacy_low=7)
   if style==2 and span>=13:
    dec[side&(u>span*.60)&(u<span-4.2)&(z>lo[2]+.8)&(z<hi[2]-1)]=5;dec[flat&(edge>1.3)&(u>span*.60)&(u<span-1.5)]=8
  if style==2:
   band=side&(z>lo[2]+.18)&(z<lo[2]+.95)&(dec==0);dec[band]=np.where(light[band]>.55,184,182)
  if n=='cabin-crew':
   for door in r.get('doors',[]):
    if door['face']=='bow':face=mask&(ln[...,0]<-.85)&(abs(ln[...,2])<.15);q=y-door['center'];half=door['width']/2
    else:face=mask&(ln[...,1]*(1 if door['face']=='starboard' else -1)>.88)&(abs(ln[...,2])<.15);q=(x-door['center'])*sc;half=door['width']/2*sc
    low=lo[2]+.15;high=low+door['height'];sel=face&(abs(q)<half)&(z>=low)&(z<high);dec[sel]=np.where(light[sel]>.55,5,3);panel=sel&(abs(q)<half-.75)&(z>low+.55)&(z<high-.65);dec[panel]=np.where(light[panel]>.55,9,7);dec[panel&(abs(q)<.45)]=4
 hint[dec!=0]=0;comp=np.where(dec!=0,dec,p).astype(np.uint8);final=pixel_hints.apply_overlay(comp,hint);assert np.array_equal(final,np.where(hint!=0,hint,np.where(dec!=0,dec,p)))
 if audit is not None:audit.update(ids=ids,names=m.component_names)
 return p,dec,comp,hint,final

LABELS={'patrol':'Forward control / patrol','survey':'Central survey house','response':'Rear-house response','split':'Split-bridge forward well','bow':'Bow-loading utility','side':'Side-loading utility'}

def eligible(L,B):
    modes=['patrol','survey','bow']
    if L<=80:modes.append('response')
    if L>=64 and B>=25:modes.append('side')
    if L>=64 and B>=28:modes.append('split')
    return modes

def compose(h,seed,index,strength,selection):
    hid=h['id']; suffix=hid.removeprefix('hover-g3-'); L=h['length_px']
    base=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())['hover_base']
    modes=eligible(L,base['B']);offset=random.Random(f'{seed}:{hid}:utility-layout').randrange(len(modes)); ordinal=index if strength else 0
    last=None
    for i in range(len(modes)):
        mode=modes[(offset+ordinal+i)%len(modes)]
        for attempt in range(20):
            key=f'{seed}:{hid}:{ordinal}:{mode}:{attempt}'
            try:r=recipe(suffix,mode,key)
            except (AssertionError,ValueError) as exc:last=exc;continue
            r.update(id=f'g3-hover-utility-{L}-{index:04d}',generation=3,length_px=L,hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=8,reviewed_hover=True,hover=True,recipe_seed=key,label=LABELS[mode]+' / '+str(r['fans'])+' ducts',primitive_ids={'architecture':mode,'propulsion':r['fans']},cargo_zone_units='px',utility_glazing={'divided':'reviewed','small-panes':'small-panes','wraparound':'wraparound'}[r['window_style']])
            return r
    raise ValueError(f'No feasible utility assembly for {hid}: {last}')
