"""Gen 2 mail, reviewed F/G/I/J sectional accommodation, shared Pax hulls.
Native-unit hull-following geometry, independent role streams, cargo reservations.
"""
import copy
import numpy as np
from shapely.geometry import Polygon, box, Point
from ..composition.funnel_meshes import cylinder_part
from ..hull import SCALE, hull_rings, native_deck_profile
from ..component_geometry import shell, span_stations
from .resolved import graph_from_parts
from .operations import footprint, top, bottom, rng
from ..render_variants import mesh, rect
from .resolved import build_resolved_parts
from . import steam_glazing as sg

STYLES={
 'D1':dict(lower_pitch=5.2,lower_width=1.25,lower_half=.65,upper_pitch=3.5,upper_width=1.85,upper_half=.98,split=False,promenade=False),
 'D2':dict(lower_pitch=5.6,lower_width=1.35,lower_half=.66,upper_pitch=3.8,upper_width=1.85,upper_half=1.0,split=True,promenade=True),
 'D3':dict(lower_pitch=4.25,lower_width=1.55,lower_half=.76,upper_pitch=3.25,upper_width=1.95,upper_half=1.05,split=True,promenade=False),
}
STYLES['D4']=dict(STYLES['D2'])
def finish(pixels,visible,normals,world,part):
 """Wall/roof/companionway finishing, not a glazing decal."""
 d=part["house_decals"];sty=d.get("steam_glazing");role=d.get("facade")
 if role=="wheelhouse" and sty in ("C1","C2","D4"):
  from ..composition.materials import get
  get("house.timber").apply(pixels,visible&(abs(normals[...,2])<.2),normals=normals)
  get("roof.wheelhouse-tonal").apply(pixels,visible&(normals[...,2]>.9),world=world,bounds=part["box"])
 elif role=="companionway" and sty in ("C1","C2"):
  side=visible&(abs(normals[...,1])>.82)&(abs(normals[...,2])<.2)
  pixels[side]=np.where(pixels[side]<8,5,np.where(pixels[side]<11,7,9))

def mail_paint(pixels,visible,normals,world,part,*,heading=None):
 from ..composition.decals import paint_glazing
 d=part['house_decals'];name=d.get('steam_glazing')
 if name not in STYLES:raise ValueError(name)
 style=STYLES[name];role=d['facade'];a,b,l,r,z0,z1=part['box'];x,y,z=world.transpose(2,0,1)
 side=visible&(abs(normals[...,1])>.83)&(abs(normals[...,2])<.2);span=b-a
 if role=='wheelhouse' and name=='D4':
  wall=visible&(abs(normals[...,2])<.2);roof=visible&(normals[...,2]>.9)
  front=wall&(normals[...,0]<-.68)
  panes=(front&sg.row(y,l,r,2.65,1.65,.55)|side&sg.row(x,a,b,2.8,1.7,.6))&(abs(z-(z0+z1)/2)<min(1.02,(z1-z0)*.37))
  paint_glazing(pixels,panes,normals,heading=heading,highlight=z>(z0+z1)/2)
  return panes
 if d.get('centred_storey'):
  profile=np.asarray(d['centred_storey']);z0=np.interp(x,profile[:,0],profile[:,1])
 centre=(z0+z1)/2;h=z1-z0
 def row(a,b,pitch,width,margin):return sg.row(x,a,b,pitch,width,margin)
 if role=='lower-mail':
  if style['split'] and span>=17:
   split=a+span*.46
   bay=row(a,split,style['lower_pitch'],style['lower_width'],1.6)|row(split+.5,b,style['lower_pitch'],style['lower_width'],1.6)
  else:bay=row(a,b,style['lower_pitch'],style['lower_width'],1.55)
  panes=side&bay&(abs(z-centre)<np.minimum(style['lower_half'],h*.28))
  if style['promenade'] and span>=18:
   aft=a+span*.57;panes &= x<aft
   # Aft passenger section: taller grouped lights, not a continuous black line.
   panes|=side&row(aft,b,3.15,1.9,1.1)&(abs(z-centre)<np.minimum(1.04,h*.32))
 else:
  if style['split'] and span>=16:
   mid=a+span*.58;bay=row(a,mid,style['upper_pitch'],style['upper_width'],1.1)|row(mid+.65,b,style['upper_pitch'],style['upper_width'],1.1)
  else:bay=row(a,b,style['upper_pitch'],style['upper_width'],1.05)
  panes=side&bay&(abs(z-centre)<np.minimum(style['upper_half'],h*.36))
 paint_glazing(pixels,panes,normals,heading=heading,highlight=(z>centre) if role!='lower-mail' else False)
 return panes

def paint(pixels,visible,normals,world,part,*,heading=None):
 from ..composition.decals import paint_glazing
 d=part['house_decals'];sty=d.get('steam_glazing');role=d.get('facade')
 if sty not in ('C1','C2'):return mail_paint(pixels,visible,normals,world,part,heading=heading)
 if role in ('wheelhouse','saloon','lower-mail'):
  q=copy.deepcopy(part);q['house_decals']['steam_glazing']='D4' if role=='wheelhouse' else ('D2' if sty=='C1' else 'D3');return mail_paint(pixels,visible,normals,world,q,heading=heading)
 a,b,l,r,z0,z1=part['box'];x,y,z=world.transpose(2,0,1)
 if d.get('centred_storey'):
  prof=np.asarray(d['centred_storey']);z0=np.interp(x,prof[:,0],prof[:,1])
 side=visible&(abs(normals[...,1])>.82)&(abs(normals[...,2])<.2);h=z1-z0;ctr=(z0+z1)/2
 if role=='companionway':
  panes=side&sg.row(x,a,b,4.0 if sty=='C1' else 4.7,2.2 if sty=='C1' else 2.9,.7)&(abs(z-ctr)<np.minimum(1.12,h*.40))
 else:panes=side&sg.row(x,a,b,3.7 if sty=='C1' else 3.0,1.85,1.1)&(abs(z-ctr)<np.minimum(1.,h*.33))
 paint_glazing(pixels,panes,normals,heading=heading,highlight=z>ctr);return panes

def _base_recipe(s,h,mode,seed,style='D1'):
 n=s['length_px'];xs,zs,width=native_deck_profile(s);hw=width/2;B=s['beam']*SCALE;cy=B/2
 def pick(role,vs):return rng(seed,'mail-noninset',n,role).choice(vs)
 def z(x):return float(np.interp(x,xs,zs))
 def w(x):return float(np.interp(x,xs,hw))
 deck=Polygon([(x,cy-v) for x,v in zip(xs,hw)]+[(x,cy+v) for x,v in zip(xs[::-1],hw[::-1])]);parts=[];edges=[];holds=[]
 def knots(a,b):
  return span_stations(xs,a,b,1e-5)
 def add(p,parent='hull'):
  parts.append(p);edges.append([parent,p['name']]);return p
 def low(name,a,b,height):
  xx=knots(a,b);ww=np.interp(xx,xs,hw)-.10;zz=np.interp(xx,xs,zs);assert min(ww)>1.2
  # True hull-side envelope: local bottom follows the sheer; flat roof provides a support datum.
  high=float(max(zz)+height);p=shell(name,xx,ww,cy,float(min(zz)-.15),high)
  p['sweep']=[[[float(x),cy-v,float(t-.13)],[float(x),cy+v,float(t-.13)],[float(x),cy+v,high],[float(x),cy-v,high]] for x,v,t in zip(xx,ww,zz)]
  p['house_decals']=dict(facade='lower-mail',roof='steam-deck',centred_storey=[[float(x),float(t)] for x,t in zip(xx,zz)],steam_glazing=style)
  return add(p)
 def upper(name,parent,a,b,width,height,facade,corner=.65):
  # Fit polygon, not merely its bounding box. Use broad, bluff end planes.
  fp=footprint(parent);zt=top(parent)
  assert b-a>=2.8
  while width>=2.4:
   c=min(corner,(b-a)*.17,width*.20);p=shell(name,[a,a+c,b-c,b],np.array([width/2-c*.4,width/2,width/2,width/2-c*.4]),cy,zt-.08,zt+height)
   p['house_decals']=dict(facade=facade,roof='steam-roof',lights=False)
   if facade=='saloon':p['house_decals']['steam_glazing']=style
   if fp.buffer(.015).covers(footprint(p)):return add(p,parent['name'])
   width-=.2
  raise ValueError(('upper fit',name,a,b))
 def reserve(a,b):
  # Reserve fore/aft cargo apertures before resolving the solids.
  l=a+1.7;r=min(b-.6,l+min(n*.115,11.8));assert r-l>=2.6,(mode,n,a,b)
  width=min(B*.60,2*min(w(x) for x in knots(l,r))-.8);assert width>=2.8
  holds.append(dict(span=[l,r],width=width,crane=a+.2,reach=min(r-.2,a+8.5)))
 # Three genuinely different topologies, scaled by LOA. Avoid divided houses at 44/64.
 shift=pick('house-shift',[-.006,0,.006])*n
 if mode=='A': # single forward hold, long aft accommodation
  spans=[(n*.28+shift,n*.91)];reserve(max(n*.065,2.5),spans[0][0]-1.0)
 elif mode=='B': # two end bays on large craft; shorter single-hold version at small sizes
  spans=[(n*.29+shift,n*(.77 if n>=80 else .86))];reserve(max(n*.065,2.5),spans[0][0]-1.0)
  if n>=80:reserve(spans[0][1]+1.0,n*.95)
 elif mode=='C' and n>=80: # two full-breadth islands and a central cargo break
  spans=[(n*.25+shift,n*.51+shift),(n*.66+shift,n*.925)]
  reserve(max(n*.065,2.5),spans[0][0]-1.0);reserve(spans[0][1]+.85,spans[1][0]-.75)
 elif mode=='C': # compact small craft, cargo aft, fore control and cabin
  spans=[(n*.18+shift,n*.68+shift)];reserve(spans[0][1]+.85,n*.91)
 else:raise ValueError(mode)
 h1=(2.65 if n==44 else 3.05 if n<=64 else 3.55 if n<=96 else 3.85)*pick('lower-height',[.94,1,1.06])
 bases=[low('lower-house' if i==0 else 'aft-lower-house',a,b,h1*(1 if i==0 else .94)) for i,(a,b) in enumerate(spans)]
 main=bases[0];a,b,l,r,_,zt=main['box'];span=b-a;W=r-l
 bh=(2.55 if n<=64 else 3.35)*pick('bridge-height',[.94,1,1.07]);uh=(1.9 if n<=64 else 2.9)*pick('upper-height',[.92,1,1.08])
 ba=a+.75;bb=ba+min(9.3 if n>=96 else 7.4 if n>=64 else 4.7,span*.26)
 if mode=='B' and n>=80:
  # Raised bridge on a shorter but substantial upper saloon, leaving an aft terrace.
  ua=a+1.0;ub=a+span*.73
  up=upper('upper-saloon',main,ua,ub,W*.86,uh,'saloon',.8)
  bridge=upper('wheelhouse',up,ua+.45,ua+.45+min((ub-ua)*.32,8.5),W*.72,bh*.77,'wheelhouse')
 else:
  # Bridge and upper passenger deck share the first-storey roof. No tiny perched bridge.
  bridge=upper('wheelhouse',main,ba,bb,W*pick('bridge-width',[.80,.86,.91]),bh,'wheelhouse')
  up=None;ua=bb+.8;ub=b-max(1.25,span*(.14 if mode=='A' else .22))
  if ub-ua>=4.5 and n>=64:
   up=upper('upper-saloon',main,ua,ub,W*pick('saloon-width',[.80,.86,.91]),uh,'saloon',.8)
 if len(bases)>1:
  aft=bases[1];aa,ab,al,ar,_,_=aft['box'];aw=ar-al
  if ab-aa>13:upper('aft-saloon',aft,aa+1.2,ab-1.8,aw*.79,uh*.80,'saloon',.8)
 # Select supported funnel slots, after bridge and upper saloon are resolved.
 rad=(1.25 if n==44 else 1.45 if n<=64 else 1.65 if n<=96 else 1.9)*pick('funnel-radius',[.95,1,1.05]);fh=(6.1 if n==44 else 7.0 if n<=64 else 8.25 if n<=96 else 9.0)*pick('funnel-height',[.95,1,1.05]);slots=[]
 for parent in ([up] if up else [])+[main]:
  fp=footprint(parent); block=[footprint(q) for q in parts if q is not parent and top(q)>top(parent)+.15]
  for x in np.arange(max(bridge['box'][1]+rad+.6,parent['box'][0]+rad+.35),parent['box'][1]-rad-.3,.25):
   disk=Point(x,cy).buffer(rad,quad_segs=12)
   if fp.buffer(.015).covers(disk) and all(v.distance(disk)>.45 for v in block):slots.append((abs(x-(a+span*.63))+(1.8 if parent is main else 0),float(x),parent))
 if not slots:raise ValueError('funnel roof unavailable')
 _,x,parent=min(slots,key=lambda t:t[0]);add(cylinder_part('funnel-1',(x,cy,top(parent)-.08),rad,fh,steam_funnel=True),parent['name'])
 # Hull-coloured bulwarks only on exposed working decks; no purple strip across the white accommodation.
 edge=xs[(hw>1.0)&(xs>.3)&(xs<n-.3)];start,end=float(edge[0]),float(edge[-1]);gaps=[];cursor=start
 for aa,bb in spans:
  if aa-cursor>.5:gaps.append((cursor,aa))
  cursor=bb
 if end-cursor>.5:gaps.append((cursor,end))
 railh=1.25 if n<=64 else 1.6
 for i,(aa,bb) in enumerate(gaps):
  xx=knots(aa,bb)
  for sign in (-1,1):
   sections=[];coords=[]
   for t in xx:
    outer=cy+sign*(w(t)-.11);inner=outer-sign*.54;zz=z(t)
    sections.append([[float(t),outer,zz-.15],[float(t),inner,zz-.15],[float(t),inner,zz+railh],[float(t),outer,zz+railh]]);coords.append((float(t),outer))
   poly=coords+[(float(t),cy+sign*(w(t)-.65)) for t in xx[::-1]]
   add(dict(name=f'bulwark-{i}-{sign}',box=[float(xx[0]),float(xx[-1]),min(y for x,y in poly),max(y for x,y in poly),min(z(t) for t in xx)-.15,max(z(t) for t in xx)+railh],poly=poly,ch=0,window=False,sweep=sections,rail_colour='hull'))
 for tag,aa,bb in [('bow',start,start+.4),('stern',end-.4,end)]:
  ww=min(w(aa),w(bb))-.12;p=rect('bulwark-'+tag,aa,bb,cy-ww,cy+ww,min(z(aa),z(bb))-.15,max(z(aa),z(bb))+railh);p['rail_colour']='hull';add(p)
 # Validate deck footprint, support, solid overlap and hold reservations.
 by={p['name']:p for p in parts};solids=[p for p in parts if not p['name'].startswith('bulwark')]
 for parent,child in edges:
  p=by[child];fp=footprint(p);assert fp.is_valid and fp.area>0,(child,'footprint')
  if p['name'].startswith('bulwark'):continue
  if parent=='hull':assert deck.buffer(.015).covers(fp),(child,'deck')
  else:assert abs(bottom(p)-top(by[parent]))<.15 and footprint(by[parent]).buffer(.025).covers(fp),(child,'support')
 for i,p in enumerate(solids):
  for q in solids[:i]:
   if min(top(p),top(q))-max(bottom(p),bottom(q))>.15:assert footprint(p).intersection(footprint(q)).area<.001,(p['name'],q['name'],'overlap')
 for hold in holds:
  aa,bb=hold['span'];fp=box(aa,cy-hold['width']/2,bb,cy+hold['width']/2);assert deck.covers(fp) and all(fp.intersection(footprint(p)).area<.001 for p in solids),'hold clearance'
 mesh(parts,1)
 topology={'A':'long continuous aft saloon','B':'compact raised bridge / end bays','C':'divided houses / central bay' if n>=80 else 'compact forward house / aft bay'}[mode]
 r=dict(id=f'mail-{n}-{mode}-{style}',generation=2,family='mail',length_px=n,hull_id=h['id'],seed=seed,ordinal=0,architecture=topology,architecture_family='mail',grammar_version=2,preview_parts=parts,steam_study=True,steam_iteration=True,mail_holds=holds,overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays',study_style=style)
 layout=dict(topology=topology,support=edges,hold_reservations=holds,lower_spans=spans);r['house_graph']=graph_from_parts(r,parts,layout);return r

def generate(s,h,mode,seed=42,style='C1'):
 n=s['length_px'];
 if mode not in eligible_modes(n):raise ValueError(('mail topology',mode,n))
 B=s['beam']*SCALE;cy=B/2
 xs,zz,width=native_deck_profile(s);hw=width/2
 def pick(role,vs):return rng(seed,'mail-companionway',n,role).choice(vs)
 def z(x):return float(np.interp(x,xs,zz))
 def w(x):return float(np.interp(x,xs,hw))
 def knots(a,b):return span_stations(xs,a,b,1e-5)
 old=_base_recipe(s,h,'C' if mode in ('G','J') and n>=80 else 'A',seed,'D4');parts=[];edges=[];sections=[]
 def add(p,parent='hull'):
  parts.append(p);edges.append([parent,p['name']]);return p
 def body(name,a,b,zt,inset,role):
  xx=knots(a,b);ww=np.interp(xx,xs,hw)-.10-inset;zs=np.interp(xx,xs,zz)
  assert min(ww)>1.2 and min(zt-zs)>1.1,(name,'body fit')
  p=shell(name,xx,ww,cy,float(min(zs)-.14),zt)
  p['sweep']=[[[float(x),cy-v,float(t-.13)],[float(x),cy+v,float(t-.13)],[float(x),cy+v,zt],[float(x),cy-v,zt]] for x,v,t in zip(xx,ww,zs)]
  p['house_decals']=dict(facade=role,roof='steam-deck',centred_storey=[[float(x),float(t)] for x,t in zip(xx,zs)],steam_glazing=style)
  return add(p)
 def rail(name,a,b,sign):
  xx=knots(a,b);poly=[];sweep=[]
  for x in xx:
   v=cy+sign*(w(x)-.11);u=v-sign*.52;t=z(x)
   sweep.append([[float(x),v,t-.13],[float(x),u,t-.13],[float(x),u,t+.95],[float(x),v,t+.95]]);poly.append([float(x),v])
  poly += [[float(t),cy+sign*(w(t)-.63)] for t in xx[::-1]]
  return add(dict(name=name,box=[a,b,min(y for x,y in poly),max(y for x,y in poly),min(z(x) for x in xx)-.13,max(z(x) for x in xx)+.95],poly=poly,ch=0,window=False,sweep=sweep,rail_colour='hull'))
 def covered(name,a,b,zt,inset,pillars):
  p=body(name+'-inset',a,b,zt-.57,inset,'companionway');xx=knots(a,b);ww=np.interp(xx,xs,hw)-.10
  q=shell(name+'-weather-deck',xx,ww,cy,zt-.65,zt)
  q['house_decals']=dict(roof='weather-deck',side_outline=[[float(x),float(cy-v),float(cy+v)] for x,v in zip(xx,ww)],edge_inset=.65 if n<=64 else .85)
  if mode in ('I','J'):q['house_decals']=dict(roof='steam-deck')
  add(q,p['name'])
  for sign in (-1,1):
   rail(name+f'-rail-{sign}',a,b,sign)
   if pillars:
    for i,x in enumerate(np.linspace(a+1.6,b-1.6,max(2,int((b-a-3)/9)+1))):
     ww=min(w(x-.40),w(x+.40));y=cy+sign*(ww-.90)
     add(rect(name+f'-post-{sign}-{i}',float(x-.38),float(x+.38),float(y-.36),float(y+.36),z(x)-.06,zt-.60,0))
  sections.append(dict(kind='covered',span=[a,b],inset=inset,roof=q['name'],posts=pillars));return q
 def flush(name,a,b,zt):
  p=body(name,a,b,zt,0,'lower-mail');sections.append(dict(kind='flush',span=[a,b],roof=name));return p
 def cabin(name,parent,a,b,height,fraction,role):
  fp=footprint(parent);width=min(B*fraction,2*min(w(x) for x in knots(a,b))-.65)
  while width>=2.6:
   ch=min(.8,(b-a)*.18,width*.12)
   p=shell(name,[a,a+ch,b-ch,b],np.array([width/2-ch*.48,width/2,width/2,width/2-ch*.48]),cy,top(parent)-.07,top(parent)+height)
   p['house_decals']=dict(facade=role,roof='steam-roof',steam_glazing=style,lights=False)
   if fp.buffer(.02).covers(footprint(p)):return add(p,parent['name'])
   width-=.2
  raise ValueError(('cabin fit',name))
 oldlow=[p for p in old['preview_parts'] if p['name'] in ('lower-house','aft-lower-house')];main=oldlow[0];a,b,_,_,_,zt=main['box'];span=b-a
 for p in old['preview_parts']:
  if p['name'].startswith('bulwark'):add(copy.deepcopy(p))
 inset=min(2.2 if n<=64 else 2.65,B*.20)*pick('inset',[.90,1,1.08]);posts=n>=80
 if mode=='I':
  split=a+span*.43;rear=a+span*.72
  central=flush('lower-house',a,split,zt+.6)
  mid=body('aft-passenger-house',split,rear,zt,0,'aft-passenger');sections.append(dict(kind='flush-passenger',span=[split,rear],roof=mid['name']))
  aftdeck=covered('aft-companionway',rear,b,zt,inset,True)
 elif mode=='J':
  central=flush('lower-house',a,b,zt+.65);p=oldlow[1];aa,bb,_,_,_,t=p['box'];cut=aa+(bb-aa)*.53
  mid=body('aft-passenger-house',aa,cut,t,0,'aft-passenger');sections.append(dict(kind='flush-passenger',span=[aa,cut],roof=mid['name']))
  aftdeck=covered('aft-companionway',cut,bb,t,inset,True)
 elif mode=='G' and n>=80:
  central=flush('lower-house',a,b,zt);p=oldlow[1];aa,bb,_,_,_,t=p['box'];aftdeck=covered('aft-companionway',aa,bb,t,inset,posts)
 else:
  frac=pick('split',[.53,.57,.61]) if mode=='F' else pick('split',[.61,.65,.69]) if mode=='G' else pick('split',[.51,.55,.59]);split=a+span*frac
  central=flush('lower-house',a,split,zt)
  if mode=='H' and n>=80:
   cut=split+(b-split)*.37;body('open-companionway-inset',split,cut,zt-.40,inset,'companionway')
   for sign in (-1,1):rail(f'open-rail-{sign}',split,cut,sign)
   sections.append(dict(kind='open',span=[split,cut],inset=inset));aftdeck=covered('aft-companionway',cut,b,zt,inset,posts)
  elif mode=='H':
   aftdeck=body('aft-inset-house',split,b,zt-.35,inset,'aft-passenger')
   for sign in (-1,1):rail(f'aft-open-rail-{sign}',split,b,sign)
   sections.append(dict(kind='open',span=[split,b],inset=inset))
  else:aftdeck=covered('aft-companionway',split,b,zt,inset,posts and mode=='F')
 ca,cb=central['box'][:2];cw=cb-ca
 oldbridge=next(p for p in old['preview_parts'] if p['name']=='wheelhouse');bh=top(oldbridge)-bottom(oldbridge)
 rad,fh=next(p['cylinder'][3:] for p in old['preview_parts'] if p['name'].startswith('funnel'))
 ba=ca+.65;be=min(ca+cw*.56,cb-2*rad-1.65,ba+(4.8 if n==44 else 7.4 if n<=80 else 9.5));be=max(ba+3.,be)
 cabin('wheelhouse',central,ba,be,bh*(1.22 if mode in ('I','J') else 1.03 if mode!='H' else .89),.92 if mode in ('I','J') else .91 if mode=='G' else .84,'wheelhouse')
 lo=be+rad+.6;hi=cb-rad-.4;assert hi>lo,(mode,n,'funnel slot',lo,hi)
 x=lo+(hi-lo)*.54
 assert footprint(central).buffer(.025).covers(Point(x,cy).buffer(rad,quad_segs=12)),('funnel support',mode,n)
 add(cylinder_part('funnel-1',(x,cy,top(central)-.08),rad,fh+(1.1 if mode in ('I','J') else 0),steam_funnel=True),central['name'])
 if mode in ('I','J'):
  aa,bb=mid['box'][:2];length=(bb-aa)*.65
  if length>=4.:cabin('aft-saloon',mid,aa+.75,aa+.75+length,2.15 if n<=80 else 2.6,.78,'saloon')
 if n>=64 and mode in ('G','H'):
  aa,bb=aftdeck['box'][:2];length=(bb-aa)*(.52 if mode=='G' else .42)
  if length>=4.:cabin('aft-saloon',aftdeck,aa+.9,aa+.9+length,1.85 if n<=80 else 2.55,.65 if mode=='G' else .58,'saloon')
 by={p['name']:p for p in parts};deck=Polygon([(x,cy-v) for x,v in zip(xs,hw)]+[(x,cy+v) for x,v in zip(xs[::-1],hw[::-1])]);holds=old['mail_holds']
 for parent,child in edges:
  p=by[child];fp=footprint(p);assert fp.is_valid and fp.area>0,(child,'footprint')
  if p['name'].startswith('bulwark'):continue
  assert deck.buffer(.025).covers(fp),(child,'deck')
  if parent!='hull':
   q=by[parent];assert abs(bottom(p)-top(q))<.15,(child,'level')
   if child.endswith('-weather-deck'):assert fp.buffer(.02).covers(footprint(q)),(child,'roof overhang')
   else:assert footprint(q).buffer(.025).covers(fp),(child,'support')
 for hold in holds:
  aa,bb=hold['span'];fp=box(aa,cy-hold['width']/2,bb,cy+hold['width']/2)
  assert all(fp.intersection(footprint(p)).area<.001 for p in parts if not p['name'].startswith('bulwark')),'hold overlap'
 mesh(parts,1)
 r=copy.deepcopy(old);r.update(id=f'mail-{n}-{mode}-{style}',preview_parts=parts,study_style=style,architecture={'F':'continuous flush + covered aft','G':'divided / covered aft saloon','H':'flush + open side deck / covered return','I':'continuous stepped flush saloon / covered stern','J':'divided central and flush aft saloon / covered stern'}[mode]);r['house_graph']=graph_from_parts(r,parts,dict(topology=r['architecture'],support=edges,hold_reservations=holds,sections=sections));return r


PRODUCTION_STYLES=('C1','C2')
def eligible_modes(n):
 return 'FG' if n<=64 else 'FGIJ'

def set_style(r,style):
 if style not in PRODUCTION_STYLES:raise ValueError(style)
 def apply(parts):
  for p in parts:
   d=p.get('house_decals',{})
   if d.get('steam_glazing') in PRODUCTION_STYLES:d['steam_glazing']=style
 if r.get('geometry_source')=='house_graph':
  from .resolved import edit_resolved_decoration
  edit_resolved_decoration(r,apply)
 else:
  apply(r['preview_parts'])
  r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout'])
 r['study_style']=style;r['window_style']=style
 r['house_graph']['decal_style']='grouped-bays'
 return r

def reroll(r,seed):
 return set_style(r,next(s for s in PRODUCTION_STYLES if s!=r.get('window_style')))

def compose(h,seed,index,strength,selection):
 from ..composer import hull_input
 n=h['length_px'];s,_=hull_input(h)
 modes=eligible_modes(n);offset=rng(seed,'mail',n,'topology').randrange(len(modes))
 stream=rng(f'{seed}:{index if strength else 0}','mail',n,'components')
 style=rng(f'{seed}:{index if strength else 0}','mail',n,'glazing').choice(PRODUCTION_STYLES) if strength else 'C1'
 for i in range(len(modes)):
  mode=modes[(offset+(index if strength else 0)+i)%len(modes)]
  for attempt in range(16):
   component_seed=stream.randrange(2**31) if strength else 42+attempt
   try:
    r=generate(s,h,mode,component_seed,style)
    build_resolved_parts(r['house_graph'])
    break
   except (AssertionError,ValueError):continue
  else:continue
  break
 else:raise ValueError(f'No supported Gen 2 mail arrangement for {h["id"]}')
 r.update(id=f'g2-mail-{n}-{index:04d}',seed=seed,ordinal=index,strength=strength,hull_selection=selection,variant='generated',steam_mail=True,mail_lineage='passenger-mail',component_seed=component_seed,grammar_version=3,mail_form=mode,window_style=style,primitive_ids=dict(form=mode,foundation=h['foundation']),label=f'{mode} / '+r['architecture'])
 r['house_graph']['candidate']=r['id']
 r['geometry_source']='house_graph'
 from .steam_roles import mail
 mail(r['house_graph'])
 from .passenger_mail_cargo import author
 r['house_graph']['passenger_mail_cargo']=author(r)
 return r
