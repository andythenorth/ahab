"""Gen 2 steam working craft on the T136 hull family.

Production adaptation of F061–F085 and U014–U025: native geometry,
face-local shading and seeded selection of bounded arrangements. No study
monkeypatches; all coordinates are world-pixel units, bow x=0, centre y=0.
"""
from src.composition.decals import paint_glazing, paint_access, paint_recess
import copy, json, random
from functools import lru_cache
from dataclasses import replace
import numpy as np
from ..house_design.material_profiles import funnel_ramp
from ..house_design import native_house
from ..house_design.cargo_space import edge_reference, resolve_edge
from ..house_design.structure_shader import working_craft_light, paint_indexed_ramp
from ..primitives import box, cyl, beam, sweep, beam_sections
from ..sprites import HEAD
from ..paths import APP_ROOT as ROOT
from . import fishing_geometry as fg

TRAWLER_RAMPS = {'bridge-base': [72, 73, 74, 75], 'casing': [4, 5, 7, 8], 'vent': [4, 6, 8, 10], 'machine': [3, 5, 7, 9], 'gallows': [5, 7, 9, 11], 'mast': [5, 7, 9, 11], 'boom': [5, 7, 9, 11], 'rigging': [5, 6, 7, 8], 'boat': [8, 10, 12, 14], 'bridge-apron': [7, 9, 11, 13], 'bridge-platform': [7, 9, 11, 13], 'aft-cabin': [72, 73, 74, 75], 'aft-roof': [5, 7, 9, 10], 'bridge-rail': [8, 10, 12, 14], 'aft-skylight': [5, 7, 9, 11]}

def trawl_equipment(r):
 L,B,z=r['L'],r['B'],2.2+r['free'];s=L/80;v=1.0;body=[];holds=[];gear=[];masts=[]
 a,b,w,h=r['house'];p,q,pw,ph=r['helm'];sx,sd,sh=r['stack'];ca,cb,ch=r['case']
 def bx(f,role,a,b,w,z,h,y=0,front=.5,rear=.5):box(f,role,a,b,w,z,h,y,front*v,rear*v)
 def rod(f,role,a,b,width):
  tmp=[];beam(tmp,a,b,width);f.extend(replace(x,part=role) for x in tmp)
 for hx,hl in ([(.32,.075)] if L==44 else [(.32,.075)] if L==64 else [(.30,.060),(.37,.045)]):
  lo,hi=L*(hx-hl/2),L*(hx+hl/2)
  if r.get('geometry_source')=='house_graph':
   original=r['house_graph']['trawler_reference']['work'];current=r['work']
   if list(original)!=list(current):
    f=(current[1]-current[0])/(original[1]-original[0]);lo,hi=(current[0]+(x-original[0])*f for x in (lo,hi))
  bx(holds,'hold',lo,hi,min(B*.5,5.8),z-.02,.62*v,front=.25,rear=.25)
 wx=r.get('_trawl_winch_x',a-2.5*v);dr=1.05;ww=min(B*.43,4.8)
 bx(gear,'machine',wx-1.65*v,wx+1.65*v,ww+.4*v,z-.04,.55*v)
 cyl(gear,'drum',(wx,-ww/2,z+dr+.48*v),dr,ww,1)
 for yy in (-ww/2,ww/2-.40*v):cyl(gear,'machine',(wx,yy,z+dr+.48*v),dr+.26*v,.40*v,1)
 # Paired independent side gallows, not cross-deck gantries.
 for fx in (.18*L,.795*L):
  for sign in (-1,1):
   y=sign*B*.44;topz=z+5*v;half=1.35;th=1.05
   if r['gallows']=='tall':topz+=1.3*v;half=1.5*v
   if r['gallows']=='angled':path=[(fx-half,y,z+.10),(fx+.15*v,y,topz),(fx+half,y,z+.10)]
   else:path=[(fx-half,y,z+.10),(fx-half*.88,y,topz-1.1*v),(fx-half*.35,y,topz),(fx+half*.35,y,topz),(fx+half*.88,y,topz-1.1*v),(fx+half,y,z+.10)]
   for u,t in zip(path,path[1:]):rod(gear,'gallows',u,t,th)
   if L>=64:rod(gear,'machine',(fx,y,topz-.05),(fx,y,topz-1.2*v),.85*v)
 fx=.25*L;ax=.805*L;fore=(fx+.6*v,0,z+r['mast_h']);aft=(ax+.75*v,0,z+r['aft_h'])
 for x,t in ((fx,fore),(ax,aft)):
  rod(masts,'mast',(x,0,z-.06),t,1.20*v)
  if L>=64:rod(masts,'mast',(t[0],-1.25*v,t[2]-2*v),(t[0],1.25*v,t[2]-2*v),.8*v)
 if r['rig']!='plain':
  tip=(ax-(6.5 if L==44 else 9 if L==64 else 12),0,z+8.5);rod(masts,'boom',(ax,0,z+2*v),tip,1.15*v);rod(masts,'rigging',aft,tip,.60*v)
 if r['rig']=='fore-derrick':
  tip=(fx+9*s,0,z+8.5*v);rod(masts,'boom',(fx,0,z+1.8*v),tip,1.1*v);rod(masts,'rigging',fore,tip,.62*v)
 if r['stays']:
  rod(masts,'rigging',fore,aft,.83*v);rod(masts,'rigging',fore,(.055*L,0,z+2.5*v),.83*v);rod(masts,'rigging',aft,(.95*L,0,z+1.25*v),.83*v)
 if L>=64 and not r.get('omit_boat',False):
  x0=L-10;x1=L-3;mid=(x0+x1)/2;bw=4.;zz=z+1.3
  poly=np.array([[x0,0],[x0+(x1-x0)*.23,-bw/2],[x1-(x1-x0)*.20,-bw/2],[x1,0],[x1-(x1-x0)*.20,bw/2],[x0+(x1-x0)*.23,bw/2]])
  low=(poly-[mid,0])*[.82,.52]+[mid,0];sweep(gear,'boat',[np.c_[low,np.full(6,zz)],np.c_[poly,np.full(6,zz+1.45*v)]])
  for x in (x0+.24*(x1-x0),x0+.76*(x1-x0)):bx(gear,'machine',x-.45*v,x+.45*v,bw*.82,z-.03,1.4*v,front=.12,rear=.12)
 return body,holds,gear,masts

def author_trawler_house(r):
 L,z=r['L'],2.2+r['free'];a,b,w,h=r['house'];p,q,pw,ph=r['helm'];sx,sd,sh=r['stack'];ca,cb,ch=r['case'];ah,al,inset=r['aft_module'];cw=r['case_width'];raised=r['raised_bridge'];front=r['helm_front']
 house=native_house.NativeHouse(r,archetype='steam-side-trawler')
 def bx(identity,paint,parent,role,a,b,w,zz,hh,front=.5,rear=.5):
  return house.box(identity,paint,parent,role,a,b,w,zz,hh,front=front,rear=rear)
 def bridgebox(identity,paint,parent,role,aa,bb,ww,zz,hh,rad,rear=.5):
  if raised and r.get('refined'):
   ang=np.linspace(-np.pi/2,np.pi/2,9);pts=np.c_[aa+rad*(1-np.cos(ang)),ww/2*np.sin(ang)];pts=np.r_[pts,[[bb-.5,ww/2],[bb,ww/2-.5],[bb,-ww/2+.5],[bb-.5,-ww/2]]]
   return house.add(identity,paint,parent,role,[np.c_[pts,np.full(len(pts),t)] for t in (zz,zz+hh)])
  return bx(identity,paint,parent,role,aa,bb,ww,zz,hh,rad,rear)
 bh=4 if raised else h
 base=bx('bridge-base','bridge-base','hull','accommodation',a,b,w,z-.06,bh+.06,.8,.4)
 support='bridge-base'
 if raised:
  bridgebox('bridge-apron','bridge-apron',support,'foundation',p-.4,q+.4,pw+.8,z+bh-.06,h-bh+.06,front+.4,.7);support='bridge-apron'
 bridgebox('wheelhouse','helm',support,'wheelhouse',p,q,pw,z+h-.06,ph+.06,front,.45)
 bridgebox('wheelhouse-roof','roof','wheelhouse','wheelhouse-roof',p-.32,q+.32,pw+.64,z+h+ph,.55,front+.15,.65)
 bx('machinery-casing','casing','hull','casing',ca,cb,cw,z-.06,ch+.06,.45,.85)
 if ah and al>0:
  aw=cw-(1.8 if inset else .4);aa=cb-al
  bx('aft-cabin','aft-cabin','machinery-casing','accommodation',aa,cb-.15,aw,z+ch-.05,max(.8,ah-ch)+.05,.45,.7)
  bx('aft-roof','aft-roof','aft-cabin','weather-deck',aa-.15,cb-.05,aw+.3,z+max(ah,ch+.8),.32,.5,.7)
 if raised:bridgebox('bridge-platform','bridge-platform',support,'weather-deck',p-.55,q+.55,pw+1.4,z+h-.45,.40,front+.4,.65)
 if r.get('refined'):
  if ah and al>=4:bx('aft-skylight','aft-skylight','aft-roof','skylight',cb-al+1,cb-1,min(3.4,cw*.45),z+max(ah,ch+.8)+.29,.7,.25,.25)
  if raised:
   rz=z+h+ph+.55;rail_y=pw/2-.45;count=0
   def rail(a,b):
    nonlocal count
    count+=1;house.add(f'bridge-rail-{count}','bridge-rail','wheelhouse-roof','rail',beam_sections(a,b,.70))
   for y in (-rail_y,rail_y):
    for xx in (p+front+.6,q-.65):rail((xx,y,rz-.08),(xx,y,rz+1.35))
    rail((p+front+.6,y,rz+1.35),(q-.65,y,rz+1.35))
   rail((q-.65,-rail_y,rz+1.35),(q-.65,rail_y,rz+1.35))
 basez=z+ch
 house.cyl('funnel','stack','machinery-casing','funnel',(sx,0,basez-.06),sd/2,sh+.06)
 house.cyl('funnel-cap','cap','funnel','exhaust',(sx,0,basez+sh*.75),sd/2+.06,sh*.25+.04)
 if L>=64:
  for i,yy in enumerate((-cw*.32,cw*.32)):
   x=sx-1.7;zz=basez+3.2;name=f'vent-{i}'
   house.cyl(name,'vent','machinery-casing','vent',(x,yy,basez-.04),.48,3.25)
   house.add(name+'-head','vent',name,'vent',beam_sections((x,yy,zz),(x-.7,yy,zz),.92))
 native_house.work_reservation(house.graph,base,*r['work'],direction='fore')
 house.graph['winch_reference']=edge_reference(base,0,a-2.5)
 # Keep exact reviewed facade/station references (rounded sweeps may have
 # bounds differing from the nominal dimensions). Edits resolve deltas from
 # the original physical envelopes, never from recipe preview dimensions.
 house.graph['trawler_reference']={k:copy.deepcopy(r[k]) for k in ('house','helm','stack','case','aft_module','case_width','work','raised_bridge','refined') if k in r}
 house.graph['trawler_reference']['boxes']={n['id']:n['part']['box'][:] for n in house.graph['nodes']}
 return house.graph


def trawler_dimensions(r, graph=None, parts=None):
 if graph is None:graph,parts=native_house.resolve(r,author_trawler_house)
 ref=graph['trawler_reference'];by={p['name']:p['box'] for p in parts};old=ref['boxes']
 def delta(name,index):return by[name][index]-old[name][index]
 def dim(name,i,j):return delta(name,j)-delta(name,i)
 a,b,w,h=ref['house'];p,q,pw,ph=ref['helm'];sx,sd,sh=ref['stack'];ca,cb,ch=ref['case'];ah,al,inset=ref['aft_module']
 top=delta('wheelhouse',4)
 if 'aft-cabin' in by:
  ah+=delta('aft-cabin',5);al-=delta('aft-cabin',0)-delta('machinery-casing',1)
 return dict(house=[a+delta('bridge-base',0),b+delta('bridge-base',1),w+dim('bridge-base',2,3),h+top],
  helm=[p+delta('wheelhouse',0),q+delta('wheelhouse',1),pw+dim('wheelhouse',2,3),ph+dim('wheelhouse',4,5)],
  stack=[sx+(delta('funnel',0)+delta('funnel',1))/2,sd+dim('funnel',0,1),sh+dim('funnel',4,5)],
  case=[ca+delta('machinery-casing',0),cb+delta('machinery-casing',1),ch+delta('machinery-casing',5)],
  case_width=ref['case_width']+dim('machinery-casing',2,3),aft_module=[ah,al,inset],
  work=list(native_house.resolve_work(graph,parts,r['L'])),_trawl_winch_x=resolve_edge(graph['winch_reference'],parts),
  raised_bridge=ref['raised_bridge'],refined=ref.get('refined',False),gear=r['study_gear'])


def trawler_parts(r):
 graph,parts=native_house.resolve(r,author_trawler_house)
 projected={**r,**trawler_dimensions(r,graph,parts)}
 _,holds,gear,masts=trawl_equipment(projected)
 return native_house.faces(parts),holds,gear,masts

def author_utility_house(r):
 """Author the reviewed tender solids after the frozen hull support fit.

 Stable graph identities are independent of the legacy grouped paint names.
 The low casings and overlapping funnel collar are machinery, not storeys.
 """
 L,z=r['L'],2.2+r['free'];layout=r['study_layout'];s=L/80;v=max(.72,min(1.16,s**.48));a,b,w,h=r['house'];p,q,pw,ph=r['helm'];sx,sd,sh=r['stack']
 house=native_house.NativeHouse(r,archetype='steam-utility-working-house')
 mode=r.get('study_massing','continuous')
 main='accommodation';rear=main;stack_support=main
 if mode=='split':
  bb=q+1.4*v
  base=house.box(main,'house','hull','accommodation',a,bb,w,z-.08,h+.08,front=min(1.25,w*.14),rear=.6*v)
  rear='machinery-casing';house.box(rear,'house','hull','casing',bb-.12,b,w*.79,z-.08,h*.61+.08,front=.55*v,rear=.8*v)
  stack_support='funnel-foundation';house.box(stack_support,'house',rear,'foundation',sx-sd*.9,sx+sd*.9,min(w*.60,sd*1.6),z+h*.61-.06,h*.39+.06,front=.45*v,rear=.45*v)
 elif mode=='compact':
  base=house.box(main,'house','hull','accommodation',a,q+1.5*v,w,z-.08,h+.08,front=.75*v,rear=.45*v)
  rear='machinery-casing';house.box(rear,'house','hull','casing',q+1.3*v,b,w*.65,z-.08,h*.8+.08,front=.4*v,rear=.7*v)
  stack_support='funnel-foundation';house.box(stack_support,'house',rear,'foundation',sx-sd*.7,sx+sd*.7,sd*1.25,z+h*.8-.03,h*.2+.03,front=.35*v,rear=.35*v)
 else:
  base=house.box(main,'house','hull','accommodation',a,b,w,z-.08,h+.08,front=min(1.25,w*.14),rear=min(1.8,w*.18))
 house.box('wheelhouse','helm',main,'wheelhouse',p,q,pw,z+h-.06,ph+.06,front=r['helm_front'],rear=.55*v)
 house.box('wheelhouse-roof','roof','wheelhouse','wheelhouse-roof',p-.35*v,q+.35*v,pw+.65*v,z+h+ph,.65*v,front=r['helm_front'],rear=.65*v)
 cw=min(w*.64,sd*1.55);ca=max(q+.45*v,sx-sd*.9);cb=min(b-.25,sx+sd*.9)
 if cb-ca>1.2:house.box('funnel-collar','house',stack_support,'casing',ca,cb,cw,z+h-.05,1.35*v,front=.45*v,rear=.45*v)
 from ..composition.funnel_meshes import steam_segment_sections
 def stackseg(name,paint,parent,role,lo,hi,rad):
  return house.add(name,paint,parent,role,steam_segment_sections(sx,z+h,lo,hi,rad))
 stackseg('funnel','stack',stack_support,'funnel',-.05,sh,sd/2);stackseg('funnel-cap','cap','funnel','exhaust',sh-1.45*v,sh+.05,sd/2+.12)
 if layout in ('F-b','F-f','U-d','U-f') and b<L*.9:
  house.box('aft-service-room','house','hull','service',b-.1,min(L*.91,b+5*s),w*.62,z-.04,1.8*v,front=.4,rear=.7)
 if mode=='shelter':
  house.box('aft-shelter','house','hull','service',b-.1,min(L*.925,b+4*s),w*.61,z-.04,2.1*v,front=.35,rear=.6)
 if layout in ('F-d','U-f'):house.box('forward-service-room','house','hull','service',a-3.8*s,a+.12,w*.58,z-.04,1.65*v,front=.55,rear=.3)
 native_house.work_reservation(house.graph,base,L*.20,a-2.4*v,direction='fore')
 aft=next(n['part'] for n in house.graph['nodes'] if n['id']==rear)
 house.graph['stern_mast_reference']=edge_reference(aft,1,b+3*s)
 return house.graph


@lru_cache(maxsize=16)
def utility_hull_frame(hull_id):
 """Frozen hull landing datum and beam, in native world-pixel units."""
 spec=json.loads((ROOT/'vocabulary/hulls'/hull_id/'spec.json').read_text())
 return spec['beam']*fg.S,spec['deck_z']*fg.S


def utility_dimensions(r):
 """Compatibility geometry summary derived from the edited authoritative graph."""
 graph,parts=native_house.resolve(r,author_utility_house)
 by={p['name']:p['box'] for p in parts}
 a,_,lo,hi,floor,top=by['accommodation']
 b=by.get('machinery-casing',by['accommodation'])[1]
 p,q,pl,pr,pz,pt=by['wheelhouse'];fa,fb,_,_,fz,ft=by['funnel']
 return dict(house=[a,b,hi-lo,top-(floor+.08)],helm=[p,q,pr-pl,pt-pz-.06],
             stack=[(fa+fb)/2,fb-fa,ft-fz-.05],gear=r['study_gear'],
             work=list(native_house.resolve_work(graph,parts,r['L'])))


def utility_parts(r):
 L,B,z=r['L'],r['B'],2.2+r['free'];g=r['study_gear'];s=L/80;v=max(.72,min(1.16,s**.48))
 graph,parts=native_house.resolve(r,author_utility_house)
 if r.get('geometry_source')=='house_graph':
  B,deck=utility_hull_frame(r['hull_id']);z=2.2+(deck-2.2)
 body=native_house.faces(parts);holds=[];gear=[];masts=[]
 start,end=native_house.resolve_work(graph,parts,L);span=end-start
 hx=start+span*.28;hw=min(2.4*v,span*.16)
 box(holds,'hold',hx-hw,hx+hw,B*.32,z-.02,.66*v,front=.35,rear=.35)
 wx=end-2.3*v;dr=1.05*v
 box(gear,'gear',wx-1.7*v,wx+1.7*v,B*.32,z-.04,.66*v,front=.35,rear=.35)
 cyl(gear,'drum',(wx,-B*.13,z+dr+.6*v),dr,B*.26,1)
 for y in (-B*.16,B*.13):cyl(gear,'gear',(wx,y,z+dr+.6*v),dr+.30*v,B*.035,1)
 def rod(dst,u,w,width):beam(dst,tuple(u),tuple(w),width)
 def mast(x,y=0,height=17,diam=1.25):
  top=(x+.5*v,y,z+height*v);rod(gear,(x,y,z-.05),top,diam*v);return top
 def boom(x,y,top,tx,ty,raise_px=8):
  pivot=(x,y,z+2.5*v);tip=(tx,ty,z+raise_px*v)
  rod(gear,pivot,tip,1.25*v);rod(gear,top,tip,(1.0 if r.get('study_finish') else .72)*v);rod(gear,tip,(tx,ty,z+max(2.8,raise_px-4)*v),(.9 if r.get('study_finish') else .65)*v)
 if g.startswith('trawl'):
  x=start+span*.56;top=mast(x,height=16 if g!='trawl-tall' else 20,diam=1.4)
  if g=='trawl-derrick':boom(x,0,top,start+.08*span,0,8)
  else:
   for fx in ([start+span*.80] if g=='trawl-single' else [start+span*.08,start+span*.79]):
    for sign in (-1,1):
     y=sign*B*.30;outer=sign*B*.36;topz=z+6.1*v
     rod(gear,(fx-1.1*v,y,z-.03),(fx+.1*v,outer,topz),1.15*v);rod(gear,(fx+1.45*v,y,z-.03),(fx+.1*v,outer,topz),1.05*v)
   if g in ('trawl-tall','trawl-double'):boom(x,0,top,start+.05*span,0,8)
 elif g.startswith('derrick'):
  x=end-1.2*v;top=mast(x,height={'derrick':19,'derrick-long':22,'derrick-low':15,'derrick-swing':19}[g],diam=1.55)
  tx=start+(.05 if g=='derrick-long' else .22)*span
  boom(x,0,top,tx,B*.24 if g=='derrick-swing' else 0,7.5 if g=='derrick-low' else 10.2)
  box(gear,'gear',x-1.4*v,x+1.4*v,B*.20,z-.04,1.1*v,front=.3,rear=.3)
 elif g in ('twin-post','goalpost','twin-derrick'):
  x=end-1.4*v;yy=B*.24;top1=mast(x,-yy,17,1.45);top2=mast(x,yy,17,1.45)
  if g!='twin-derrick':rod(gear,top1,top2,1.3*v)
  if g=='goalpost':
   # Central heel support is physically tied to crossbar by a short post.
   top=(x+.5*v,0,top1[2]);rod(gear,(x,0,z-.05),top,1.05*v);boom(x,0,top,start+.14*span,0,9.5)
  else:
   for y,t in [(-yy,top1),(yy,top2)]:boom(x,y,t,start+.12*span,y*.4,9)
 else:raise ValueError(g)
 mx=min(L*.91,resolve_edge(graph['stern_mast_reference'],parts));rod(masts,(mx,0,z-.04),(mx+.4*v,0,z+(11 if g.startswith('trawl') else 12)*v),1.05*v)
 return body,holds,gear,masts

def trawler_base_paint(r,m,d,*,surface_data=False,with_surface_data=False,frozen=None):
 if surface_data:return fg.paint(r,m,d,surface_data=True,frozen=frozen)
 pix,win,data=fg.paint(r,m,d,with_surface_data=True,frozen=frozen,extra_ramps=TRAWLER_RAMPS);ids,n,loc,names=data;tone=working_craft_light(n)
 from src.sprites import HEAD
 a=np.radians(HEAD[d]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
 ln=n@rot
 def shade(mask,ramp):
  paint_indexed_ramp(pix,mask,tone,ramp)
 for i,name in enumerate(names,1):
  if i<=frozen['count']:continue
  mask=ids==i
  if name=='stack':shade(mask,funnel_ramp([3,5,7,8] if r['study_finish']=='black' else [35,36,37,38]))
  elif name=='cap':shade(mask,[1,2,3,4])
  elif name=='helm':shade(mask,[73,74,75,76] if r['study_finish']=='timber' else [7,9,11,13])
  elif name=='roof':shade(mask,[5,7,9,10])
  elif name in ('mast','boom','gallows'):shade(mask,[2,3,4,5])
  elif name=='rigging':shade(mask,[3,4,5,6])
  elif name in ('hold','drum'):shade(mask,[4,5,7,9])
  elif name=='boat':shade(mask&(ln[...,2]>.8),[33,34,35,36])
  elif name=='bridge-base' and r['study_finish']!='timber':shade(mask,[5,7,9,11])
 return (pix,win,data) if with_surface_data else (pix,win)

def trawler_paint(r,m,d,*,surface_data=False,with_surface_data=False,frozen=None):
 if r.get('geometry_source')=='house_graph' and '_trawl_winch_x' not in r:r={**r,**trawler_dimensions(r)}
 if surface_data:return trawler_base_paint(r,m,d,surface_data=True,frozen=frozen)
 pix,win,data=trawler_base_paint(r,m,d,with_surface_data=True,frozen=frozen);ids,n,loc,names=data;x,y,z=loc.transpose(2,0,1);zz=2.2+r['free'];ang=np.radians(HEAD[d]);rot=np.array([[np.cos(ang),-np.sin(ang),0],[np.sin(ang),np.cos(ang),0],[0,0,1.]]);ln=n@rot;tone=working_craft_light(n)
 def shade(mask,ramp):
  paint_indexed_ramp(pix,mask,tone,ramp)
 ca,cb,ch=r['case'];ah,al,_=r['aft_module']
 for i,name in enumerate(names,1):
  if i<=frozen['count']:continue
  mask=ids==i
  if name=='helm' and r['raised_bridge'] and r.get('refined'):
   # Timber glazing strip over an ivory lower bridge face, following the actual mesh.
   zh=zz+r['house'][3]+r['helm'][3];shade(mask&(z<zh-2.65),[7,9,11,13])
  if name=='casing':
   shade(mask,[72,73,74,75]);shade(mask&(ln[...,2]>.85),[5,7,9,10]);sel=mask&(abs(ln[...,1])>.9)&(x>ca+1.3)&(x<cb-1.3)&(abs(z-(zz+ch-1.15))<.55)&(((x-ca-1.3)%4.4)<1.1)&(ch>=2.4);paint_glazing(win,sel,ln,heading=d)
  elif name=='aft-cabin':
   sel=mask&(abs(ln[...,1])>.9)&(x>cb-al+1)&(x<cb-1)&(abs(z-(zz+max(ah,ch+.8)-.8))<.52)&(((x-(cb-al)-1)%3.4)<1);paint_glazing(win,sel,ln,heading=d)
  elif name=='bridge-base':
   a,b,_,_=r['house'];sel=mask&(abs(ln[...,1])>.9)&(x>a+1)&(x<b-1)&(abs(z-(zz+2.55))<.55)&(((x-a-1)%3.8)<1.1);paint_glazing(win,sel,ln,heading=d)
 return (pix,win,data) if with_surface_data else (pix,win)

def utility_paint(r,m,d,*,surface_data=False,with_surface_data=False,frozen=None):
 if not r.get('study_finish') or surface_data:
  return fg.paint(r,m,d,surface_data=surface_data,with_surface_data=with_surface_data,frozen=frozen)
 pix,win,data=fg.paint(r,m,d,with_surface_data=True,frozen=frozen)
 ids,n,loc,names=data;z=2.2+r['free'];x,y,h=loc.transpose(2,0,1);tone=working_craft_light(n)
 from src.sprites import HEAD
 a=np.radians(HEAD[d]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]]);ln=n@rot
 def shade(mask,ramp):
  paint_indexed_ramp(pix,mask,tone,ramp)
 for i,name in enumerate(names,1):
  if i<=frozen['count']:continue
  mask=ids==i
  if name=='stack':shade(mask,funnel_ramp([3,4,5,7] if r['study_finish']=='black' else [62,63,64,65]))
  elif name=='cap':shade(mask,[1,2,3,4])
  elif name=='roof':shade(mask,[71,72,73,74] if r['study_finish']=='buff' else [5,7,9,11])
  elif name=='house':
   # Flat casing roof tone, small side glazing on vertically facing lower-house walls.
   shade(mask&(ln[...,2]>.8),[7,8,9,10])
   if r.get('geometry_source')=='house_graph':
    by={n['id']:n['part']['box'] for n in r['house_graph']['nodes']}
    aa,_,_,_,floor,top=by['accommodation'];bb=by.get('machinery-casing',by['accommodation'])[1]
    floor+=.08;hh=top-floor
   else:aa,bb,ww,hh=r['house'];floor=z
   sel=mask&(abs(ln[...,1])>.90)&(abs(ln[...,2])<.15)&(x>aa+1.7)&(x<bb-1.7)&(h>floor+hh*.43)&(h<floor+hh*.77)&((x-aa-1.7)%4.7<1.25)
   paint_glazing(win,sel,ln,heading=d)
  elif name=='hold':shade(mask,[5,7,8,9])
  elif name=='drum':shade(mask,[3,5,7,9])
  elif name=='gear':shade(mask&(h<z+2.2),[4,6,8,9])
 return (pix,win,data) if with_surface_data else (pix,win)

@lru_cache(maxsize=1)
def templates():
    return json.loads((ROOT/'vocabulary/steam-working.json').read_text())


def compose(h, family, seed, index, strength, selection):
    """Cycle reviewed candidate forms; F083 is a regular 96px branch.

    The notch is selected by the hull selector alone, never by architecture.
    Utility sizes outside 80px use the size-specific tender as their donor,
    with bounded alternate derrick/massing classes (not stretched sprites).
    """
    L=h['length_px'];hid=h['id'];ordinal=index if strength else 0
    rng=random.Random(f'{seed}:{family}:{L}:steam-working')
    utility=family=='deck-cargo';pool=[r for r in templates()['utility' if utility else 'trawler'] if r['L']==L]
    if not pool:raise ValueError(f'No steam working arrangement for {family}/{L}')
    if not utility and L==96:
        standard=[r for r in pool if not r['raised_bridge']]
        raised=[r for r in pool if r['raised_bridge'] and r['id']!='F083']
        phase=rng.randrange(4) if strength else 0
        slot=(ordinal+phase)%4
        if slot==0:donor=next(r for r in pool if r['id']=='F083')
        elif slot==3 and (ordinal//4+rng.randrange(2))%2:
            donor=raised[(rng.randrange(len(raised))+ordinal//4)%len(raised)]
        else:donor=standard[(rng.randrange(len(standard))+ordinal-(ordinal+phase)//4)%len(standard)]
    elif utility and L==80:
        # Both notched and unnotched layouts are available on either hull.
        pool=[r for r in pool if r['id']!='U025']
        donor=pool[(rng.randrange(len(pool))+ordinal)%len(pool)]
    else:donor=pool[(rng.randrange(len(pool))+ordinal)%len(pool)]
    r=copy.deepcopy(donor);serial=r.pop('id')
    if not utility and L==44 and serial=='F056':
        r['study_layout']='single-storey / low casing'
    if utility and L!=80:
        # Small and large tenders only had a single size-study candidate.
        # Keep its hull/house footprint, vary machinery topology and derrick.
        mode=(rng.randrange(4)+ordinal)%4
        if mode==1:r.update(study_gear='derrick',study_massing='compact',study_finish='black')
        elif mode==2:r.update(study_gear='derrick-low',study_massing='continuous')
        elif mode==3:r.update(study_gear='derrick-swing' if L>=64 else 'derrick-low',study_massing='split',study_finish='black')
        r['gear']=r['study_gear']
    # Hull assets provide the actual beam and deck landing height.
    spec=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())
    r.update(hull_id=hid,hull_serial=spec['hull_serial'],notch=hid.endswith('-notch'),
             id=f'g2-{family}-{L}-{index:04d}',generation=2,family=family,length_px=L,
             hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',
             grammar_version=2,fishing=True,steam_working=True,study_serial=serial,rake=0.,
             architecture=r['study_layout']+' / '+r['study_gear'],
             label=serial+' / '+r['study_layout']+' / '+r['study_massing']+' / '+r['study_gear'],
             primitive_ids={'house':serial,'gear':r['study_gear']},
             overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm',pixel_hints='semantic')
    return r


def build_parts(r):
    body,holds,gear,masts=(utility_parts(r) if r['family']=='deck-cargo' else trawler_parts(r))
    opts=r.get('overlays',{})
    # Trawler masts and their derricks are working gear, not optional navigation
    # masts; default Studio gear includes them. Tender stern mast is optional.
    if r['family']=='trawler':gear.extend(masts);masts=[]
    return body, holds if opts.get('hatches') else [], gear if opts.get('gear') else [], masts if opts.get('masts') else []


def paint(r,m,d,**kwargs):
    return (utility_paint if r['family']=='deck-cargo' else trawler_paint)(r,m,d,**kwargs)
