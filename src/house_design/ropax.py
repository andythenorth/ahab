"""Bridge-led Gen 3 RoPax grammar. Coordinates are native sprite geometry units."""
import math, random, copy, json
import numpy as np
from .structure_shader import legacy_house_tones
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from ..hull import SCALE
from ..mesh import mesh_load
from ..paths import APP_ROOT
from ..render_variants import mesh, rect
from .passenger import graph_from_parts
from .resolved import build_resolved_parts
Q=math.sqrt(.75)

OPTIONS={80:{'Jura':(.19,6.3,3.5,.47,'forward',.65,.73,.97,2.8,6.7,5.5,False),'Compact':(.22,6.4,3.7,.34,'joined',.66,.74,.98,3.,6.5,5.6,False),'Island':(.28,6.1,3.5,.43,'split',.69,.75,.79,2.8,6.6,5.4,False)},96:{'Liner':(.23,7,4.1,.37,'split',.68,.75,.95,3.2,7.4,7,False),'Forward':(.19,6.8,4.4,.46,'forward',.64,.75,.98,3.1,7.8,7,False),'Inset':(.21,7,4.4,.31,'joined',.55,.75,.99,3.2,8.3,7.2,False)},112:{'Arran-light':(.19,7.8,4.8,.28,'arran',.52,.77,.99,3.4,9.4,9,True),'Long-house':(.19,7.6,4.2,.48,'forward',.67,.76,.97,3.5,8.7,8.5,False),'Island':(.27,7.4,4.8,.40,'split',.64,.76,.85,3.6,9,8,False)},128:{'Arran':(.19,8.4,4.9,.275,'arran',.515,.78,.995,3.5,10,10.5,True),'Long-house':(.17,8.4,4.6,.43,'joined',.67,.78,.98,4.,9.2,9.5,True),'Cargo-lineage':(.25,8.,5.1,.36,'split',.65,.76,.94,3.3,9.8,10,False)}}
OPTIONS[80]['Coastal']=(.20,6.4,0.,.32,'low',.66,.72,.98,2.9,5.8,5.6,False)
OPTIONS[96]['Low-coastal']=(.24,7.4,0.,.34,'low',.62,.76,.97,3.2,6.7,6.6,False)
KEYS='bridge_station bridge_length shoulder_height shoulder_roof_end mode funnel_station aft_house_end shoulder_width saloon_height funnel_height funnel_length paired'.split()
def choose(n,seed,branch=None):
 if n not in OPTIONS:raise ValueError('RoPax restricted to 80–128')
 branch=branch or random.Random(f'ropax:{n}:{seed}').choice(list(OPTIONS[n]));return branch,dict(zip(KEYS,OPTIONS[n][branch]))

def make(n,branch,c,hm,s,cfg):
 bx,bl,sh,ex,mode,fx,ae,sw,ah,fh,fl,pair=[c[k] for k in KEYS];B=s['beam']*SCALE;cy=B/2;Z=cfg['TOP'];v=hm.vertices*SCALE
 tri=v[(hm.component_ids==list(hm.component_names).index('deck')+1)&(np.max(abs(v[:,:,2]-Z),axis=1)<1e-5)]
 deck=unary_union([Polygon(t[:,:2]) for t in tri if Polygon(t[:,:2]).area>1e-8]).buffer(0);reserved=cfg['TUNNEL']*n
 parts=[];edges=[];surfs={};checks=[]
 def half(x):return deck.intersection(LineString([(x,-1),(x,B+1)])).length/2
 ba=bx*n;bb=ba+bl;bh=4.15 if n<=96 else 4.35;bw=min(B*.77,2*min(half(ba),half(bb))-.6)
 anchor=dict(x=ba,end=bb,base=Z+sh,height=bh,width=bw)
 a=max(cfg['FORE']*n+.12,ba-.05*n);e=max(ex*n,bb+1.05);rake=sh*Q;foot=e+rake
 def outline(a,b,hw,y,ch=0):
  t=min(ch,(b-a)*.2,hw*.35)
  if not t:return [[a,y-hw],[b,y-hw],[b,y+hw],[a,y+hw]]
  return [[a+t,y-hw],[b-t,y-hw],[b,y-hw+t],[b,y+hw-t],[b-t,y+hw],[a+t,y+hw],[a,y+hw-t],[a,y-hw+t]]
 def add(name,role,bp,tp,z0,z1,parent='hull'):
  bot,roof=Polygon(bp),Polygon(tp);assert bot.is_valid and roof.is_valid and bot.area>0 and roof.area>0
  bp=np.array(bp);tp=np.array(tp);allp=np.vstack([bp,tp]);p=dict(name=name,box=[float(allp[:,0].min()),float(allp[:,0].max()),float(allp[:,1].min()),float(allp[:,1].max()),float(z0),float(z1)],poly=bp.tolist(),ch=0,window=False,sweep=[np.c_[bp,np.full(len(bp),z0)].tolist(),np.c_[tp,np.full(len(tp),z1)].tolist()],house_decals=dict(role=role))
  parts.append(p);edges.append([parent,name]);surfs[name]=(bot,roof,z0,z1,bp,tp);return name
 def room(name,role,a,b,w,z,height,parent='hull',y=cy,ch=.2,topa=None):
  if b-a<1:return None
  return add(name,role,outline(a,b,w/2,y,ch),outline(a if topa is None else topa,b,w/2,y,ch),z-.025,z+height,parent)
 # shoulder rear slope is exactly 45 degrees in broadside projection
 wa=min(half(a),half(a+.45))*sw-.09;we=half(foot)*sw-.09;wr=half(e)*sw-.09
 def shp(a,b,wa,wb):return [[a+.45,cy-wa],[b,cy-wb],[b,cy+wb],[a+.45,cy+wa],[a,cy+wa-.45],[a,cy-wa+.45]]
 shoulder=add('forward-shoulder','shoulder',shp(a,foot,wa,we),shp(a,e,wa,wr),Z-.025,Z+sh) if sh else 'hull'
 room('wheelhouse','bridge',ba,bb,bw,Z+sh,bh,shoulder,ch=.55)
 fx=fx*n;fa=fx-fl/2;fb=fx+fl/2;ae=min(ae*n,reserved-.45)
 def join(name,b,w,height):
  ta=foot-rake*(height+.025)/(sh+.025);return room(name,'saloon',foot,b,w,Z,height,ch=0,topa=ta)
 def service(a,b,w,parent,hh):return room('helm-service','service',a,b,w,Z+sh,hh,parent,ch=.15)
 if mode=='low':
  # Single upper storey with compact taller helm, stepped saloon and aft service.
  mid=bb+(fa-bb)*.68;room('forward-saloon','saloon',bb,mid,B*.72,Z,ah,ch=0);room('saloon-return','saloon',mid,fa-.10,B*.57,Z,ah*.78,ch=0)
  if ae-fb>2:room('aft-service','service',fb+.10,ae,B*.50,Z,ah*.70)
 elif mode=='arran':
  spine_end=.403*n;spine=join('inset-forward-spine',spine_end,B*.67,sh)
  if e-bb>1.05:service(bb+.06,e-.02,bw*.78,shoulder,bh*.72)
  room('after-bridge-service','service',e+.03,spine_end-.18,B*.48,Z+sh,bh*.63,spine,ch=.16)
  room('forward-saloon','saloon',spine_end,fa,B*.62,Z,ah,ch=0)
  room('machinery-centre','service',fa,fb,B*.31,Z,ah*.88,ch=0)
  mid=fb+(ae-fb)*.74;room('aft-saloon','saloon',fb,mid,B*.64,Z,ah,ch=0);room('aft-return','service',mid,ae,B*.51,Z,ah*.76,ch=0)
 elif mode=='forward':
  if e-bb>3:
   cut=bb+(e-bb)*.64;room('upper-forward-saloon','saloon',bb+.06,cut,B*.62,Z+sh,min(ah,bh-.55),shoulder,ch=.2);room('upper-service','service',cut+.06,e-.10,B*.50,Z+sh,min(ah*.75,bh-.9),shoulder,ch=.18)
  if fa-foot>3:join('inset-lower-saloon',fa-.12,B*.60,ah*.9)
  if ae-fb>2.2:room('aft-service','service',fb+.10,ae,B*.51,Z,ah*.70)
 else:
  if e-bb>2:service(bb+.10,e-.10,bw*.62,shoulder,bh*.68)
  se=fa-(2 if mode=='split' else .10);span=se-foot
  if span>11:
   mid=foot+span*.60;join('inset-forward-saloon',mid,B*.67,ah);room('inset-after-saloon','saloon',mid,se,B*.55,Z,ah*.82,ch=0)
  elif span>2.4:join('inset-forward-saloon',se,B*.65,ah)
  if pair:room('machinery-centre','service',fa,fb,B*.30,Z,ah*.8,ch=0)
  if ae-fb>2.2:room('aft-saloon','saloon',fb+.08,ae,B*.60,Z,ah*.87)
 fz=Z;fparent='hull';fy=[cy-B*.31,cy+B*.31] if pair else [cy];fw=B*(.20 if pair else .28)
 if mode=='split':
  fparent=room('aft-machinery-casing','service',fa-.75,fb+.05,B*.57,Z,ah*.62,ch=.12);fz=Z+ah*.62
 for j,y in enumerate(fy):
  add(f'funnel-{j+1}','stack',outline(fa,fb,fw/2,y,.55),outline(fa+fl*.16,fb-fl*.06,fw*.40,y,.45),fz-.025,Z+fh,fparent)
 def at(name,z):
  _,_,z0,z1,p,q=surfs[name];t=(z-z0)/(z1-z0);return Polygon(p*(1-t)+q*t)
 for parent,name in edges:
  bot,roof,z0,z1,*_=surfs[name];support=deck if parent=='hull' else surfs[parent][1];datum=Z if parent=='hull' else surfs[parent][3];ratio=support.intersection(bot).area/bot.area
  assert ratio>.995,(n,branch,name,parent,ratio);assert abs(z0-datum)<.04;assert max(bot.bounds[2],roof.bounds[2])<reserved,(n,branch,name,'tunnel')
  checks.append(dict(part=name,parent=parent,coverage=ratio,datum=datum,base=z0))
 for i,p in enumerate(parts):
  x=p['name'];_,_,z0,z1,*_=surfs[x]
  for q in parts[:i]:
   y=q['name'];_,_,w0,w1,*_=surfs[y];lo=max(z0,w0);hi=min(z1,w1)
   if hi-lo>.08:
    overlap=max(at(x,z).intersection(at(y,z)).area for z in np.linspace(lo+.001,hi-.001,11));assert overlap<.06,(n,branch,x,y,overlap)
 rec=dict(id=f'{n}-{branch}',generation=3,family='ropax',length_px=n,hull_id=s['name'],architecture='ropax-bridge-first',preview_parts=parts)
 layout=dict(topology=mode,branch=branch,bridge_anchor=anchor,support=edges,loading_deck_reserved_from=reserved,options=c,decision_order=['hull','bridge anchor','shoulder','inset accommodation','service cuboids','funnel arrangement','aft return','decals'])
 graph=graph_from_parts(rec,parts,layout);assert build_resolved_parts(graph)==parts
 return rec,graph,checks,mesh(parts,1)

def basic_paint(rec,m,ids,normal,loc,visible,style,apertures=None):
 x,y,z=loc.transpose(2,0,1);sh=legacy_house_tones(normal);white=np.array([11,13,14],np.uint8)[sh];pix=np.zeros(ids.shape,np.uint8);parity=np.indices(ids.shape).sum(axis=0)%2;by={p['name']:p for p in rec['preview_parts']};stats={}
 for i,name in enumerate(m.component_names,1):
  p=by[name];role=p['house_decals']['role'];a,b,l,rr,z0,zt=p['box'];vis=(ids==i)&visible;roof=vis&(normal[...,2]>.86);side=vis&(abs(normal[...,1])>.70)&(abs(normal[...,2])<.28);front=vis&(normal[...,0]<-.63)&(abs(normal[...,2])<.28)
  pix[vis]=white[vis];pix[roof]=(8+parity[roof] if style=='navigation' else 12) if role=='bridge' else (10+parity[roof]);mask=np.zeros_like(vis)
  if role=='stack':pix[vis]=np.array([42,44,46],np.uint8)[sh[vis]];pix[vis&((z>zt-1.65)|roof)]=4;continue
  if style=='mass':continue
  if role=='bridge':
   mask=((side&(np.mod(x-a-.50,2.6)<1.9))|(front&(np.mod(y-l-.45,2.65)<1.95)))&(z>=zt-(3.35 if style=='navigation' else 3.2))&(z<zt-(.30 if style=='navigation' else .52));pix[mask]=3;stats[name]=int(mask.sum())
   if apertures is not None:apertures|=mask
   continue
  if role=='service':w,g,hh=1,4,1
  elif role=='shoulder':w,g,hh=2,2,1
  else:w,g,hh=(3,2,2) if style in ('open','navigation') else (2,2,1)
  rings=np.asarray(p['sweep']);lo=max(rings[0,:,0].min(),rings[1,:,0].min())+.85;hi=min(rings[0,:,0].max(),rings[1,:,0].max())-.85
  count=max(0,int((hi-lo+g)//(w+g)));span=count*w+max(0,count-1)*g;start=(lo+hi-span)/2
  if count:
   cz=zt-(zt-z0)*.48;dz=min(hh/Q,(zt-z0)-.8);mask=side&(x>=start)&(x<start+span)&(np.mod(x-start,w+g)<w)&(z>=cz-dz/2)&(z<cz+dz/2);pix[mask]=3 if role=='saloon' and style in ('open','navigation') else 5
  if apertures is not None:apertures|=mask
  stats[name]=int(mask.sum())
 return pix,stats
def equipment(n,s,cfg,hm,rec,density):
 vs=hm.vertices*SCALE;names=list(hm.component_names);deck=vs[(hm.component_ids==names.index('deck')+1)&(np.ptp(vs[:,:,2],axis=1)<1e-6)];surfaces=[];pmap={p['name']:p for p in rec['preview_parts']}
 for zz in sorted(set(np.round(deck[:,0,2],5))):
  tris=deck[abs(deck[:,0,2]-zz)<1e-4];poly=unary_union([Polygon(t[:,:2]) for t in tris if Polygon(t[:,:2]).area>1e-8]);surfaces.append(('hull',float(zz),poly))
 for p in rec['preview_parts']:
  if p['house_decals']['role'] in ('shoulder','saloon','service'):
   t=np.asarray(p['sweep'])[-1];surfaces.append((p['name'],float(t[0,2]),Polygon(t[:,:2])))
 parts=[];meta=[];cy=s['beam']*SCALE/2;reserved=cfg['TUNNEL']*n
 def place(parent,zz,poly,x,y,dx,dy,height,role):
  fp=box(x-dx/2,y-dy/2,x+dx/2,y+dy/2)
  if fp.bounds[2]>=reserved-.3 or not poly.buffer(-.40).covers(fp):return False
  for p in rec['preview_parts']:
   if p['name']==parent:continue
   a,b,l,rr,z0,zt=p['box']
   if zt>zz+.04 and z0<zz+height+.1 and fp.buffer(.28).intersects(Polygon(p['poly'])):return False
  for q in parts:
   a,b,l,rr,z0,zt=q['box']
   if abs(z0-zz)<.1 and fp.buffer(.5).intersects(box(a,l,b,rr)):return False
  name=f'{role}-{len(parts)}';p=rect(name,x-dx/2,x+dx/2,y-dy/2,y+dy/2,zz-.025,zz+height,min(.24,dx*.15,dy*.15));p['detail_role']=role;parts.append(p);meta.append(dict(name=name,parent=parent,elevation=zz,footprint=list(fp.bounds),role=role));return True
 for parent,zz,poly in surfaces:
  if parent=='hull' and zz<cfg['TOP']-.2:
   for role,target,dx,dy,ht in [('hatch',.105,2.7,2.8,.65),('capstan',.058,1.25,1.25,1.25)]:
    for x in np.arange(target*n,target*n+3,.5):
     if place(parent,zz,poly,x,cy,dx,dy,ht,role):break
  elif parent=='hull':
   stations=[(.43*n,cy+s['beam']*SCALE*.34),(.43*n,cy-s['beam']*SCALE*.34),(.72*n,cy+s['beam']*SCALE*.34),(.72*n,cy-s['beam']*SCALE*.34)]
   for j,(x,y) in enumerate(stations):
    if density=='light' and j>=2:continue
    for xx in [x,x-2,x+2]:
     if place(parent,zz,poly,xx,y,1.35,1.35,1.25,'vent'):break
  else:
   a,l,b,rr=poly.bounds;role=pmap[parent]['house_decals']['role']
   if role=='saloon' and b-a>=9 and rr-l>=5 and not any(p['detail_role']=='raft' for p in parts):
    for sign in [-1,1]:
     for x in [(a+b)/2,a+2.5,b-2.5]:
      if place(parent,zz,poly,x,(l+rr)/2+sign*(rr-l)*.29,3.2,1.65,.85,'raft'):break
   elif role=='shoulder' and density=='full':
    for x in [a+2,b-3]:
     if place(parent,zz,poly,x,cy,1.45,1.45,1.45,'vent'):break
 return parts,meta

def funnel_variant(rec,shape):
 rec=copy.deepcopy(rec)
 if shape=='original':return rec
 for p in rec['preview_parts']:
  if p['house_decals']['role']!='stack':continue
  rings=np.array(p['sweep']);base=rings[0].copy();roof=rings[-1].copy();c=(base[:,:2].min(0)+base[:,:2].max(0))/2;span=np.ptp(base[:,:2],axis=0);height=roof[0,2]-base[0,2];bound=Polygon(base[:,:2])
  if shape=='rounded':
   th=np.arange(12)*2*np.pi/12;xy=c+np.c_[np.cos(th),np.sin(th)]*span*.46
   while not bound.buffer(1e-7).covers(Polygon(xy)):xy=c+(xy-c)*.95
   base=np.c_[xy,np.full(12,base[0,2])];top=c+(xy-c)*[.78,.85]+[span[0]*.045,0];roof=np.c_[top,np.full(12,base[0,2]+height*1.04)]
  elif shape=='raked':
   top=c+(base[:,:2]-c)*[.64,.78]+[span[0]*.13,0];roof=np.c_[top,np.full(len(base),base[0,2]+height*1.06)]
  else:
   top=c+(base[:,:2]-c)*[.94,.92]+[span[0]*.015,0];roof=np.c_[top,np.full(len(base),base[0,2]+height*.82)]
  assert bound.buffer(1e-7).covers(Polygon(base[:,:2])) and bound.buffer(1e-7).covers(Polygon(roof[:,:2]))
  p['sweep']=[base.tolist(),roof.tolist()];p['poly']=base[:,:2].tolist();allp=np.r_[base,roof];p['box']=[float(allp[:,0].min()),float(allp[:,0].max()),float(allp[:,1].min()),float(allp[:,1].max()),float(allp[:,2].min()),float(allp[:,2].max())]
 return rec

def make_gear(n,s,cfg,hm,rec,density):
 parts,meta=equipment(n,s,cfg,hm,rec,'light' if density=='light' else 'full')
 if density=='cowl':
  for p,m in zip(parts,meta):
   if p['detail_role'] not in ('vent','raft'):continue
   role='cowl' if p['detail_role']=='vent' else 'canister';p['detail_role']=role;m['role']=role;a,b,l,rr,z0,zt=p['box'];cx=(a+b)/2;cy=(l+rr)/2;th=np.arange(8)*math.pi/4;xy=np.c_[cx+(b-a)*.48*np.cos(th),cy+(rr-l)*.48*np.sin(th)];top=np.c_[cx+(xy[:,0]-cx)*.83,cy+(xy[:,1]-cy)*.83];p['poly']=xy.tolist();p['sweep']=[np.c_[xy,np.full(8,z0)].tolist(),np.c_[top,np.full(8,zt)].tolist()]
 return parts,meta,mesh(parts,1) if parts else None

# Branch choice is cycled by ordinal, so a normal gallery exposes all branches.
# Strength zero selects nominal dimensions; other settings perturb parameters,
# retrying only against the same branch's actual frozen deck.
REFERENCE_BRANCH={80:'Jura',96:'Liner',112:'Arran-light',128:'Arran'}
PERTURBATIONS=(('bridge_station',.018),('bridge_length',.65),('shoulder_height',.35),('shoulder_roof_end',.022),('funnel_station',.028),('aft_house_end',.012),('saloon_height',.32),('funnel_height',.6),('funnel_length',.55))

def compose(hull,seed,index,strength=1,hull_choice='auto',*,branch=None,reference=False):
    from ..composer import hull_input
    s,_=hull_input(hull);n=s['length_px'];folder=APP_ROOT/'vocabulary/hulls'/hull['id'];cfg=json.loads((folder/'decals.json').read_text())['config'];hm=mesh_load(folder/'mesh.npz')
    rng=random.Random(f'ropax:{n}:{seed}:{index}');names=list(OPTIONS[n])
    offset=random.Random(f'ropax-branch:{n}:{seed}').randrange(len(names))
    branch=branch or (REFERENCE_BRANCH[n] if reference else names[(offset+index)%len(names)])
    base=dict(zip(KEYS,OPTIONS[n][branch]))
    for attempt in range(25):
        q=copy.deepcopy(base)
        if strength and not reference and attempt<24:
            for k,delta in PERTURBATIONS:
                if k=='shoulder_height' and not base[k]:continue
                q[k]=round(base[k]+rng.uniform(-delta,delta)*min(float(strength),1.5),4)
        try:
            rec,graph,checks,_=make(n,branch,q,hm,s,cfg)
        except (AssertionError,ValueError):continue
        break
    else:raise ValueError(f'No valid RoPax support arrangement: {n}/{branch}')
    opts=dict(ramp='green',deck='gcv',door='aft',gear='full',funnel='original',mast='radar',roof='selected') if reference else dict(ramp=rng.choice(['green','green','grey']),deck=rng.choice(['gcv','gcv','tan','neutral']),door=rng.choice(['aft','fore','alternate','none']),gear=rng.choice(['full','full','cowl','light']),funnel=rng.choice(['original','raked','rounded']+(['squat'] if n>=112 and not q['paired'] else [])),mast=rng.choice(['short','radar']),roof=rng.choice(['selected','extended','fore-only']))
    rec=funnel_variant(rec,opts['funnel']);mesh(rec['preview_parts'],1)
    rec.update(id=f'g3-ropax-{n}-{index:04d}',hull_id=hull['id'],family='ropax',hull_selection=hull_choice,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=3,architecture=branch,architecture_family='ropax',label=branch,ropax=True,ropax_options=opts,pixel_hints='semantic',deck_colour='warm',overlays=dict(hatches=True,gear=True,masts=True))
    graph['layout'].update(attempt=attempt+1,detail_options=opts)
    rec['house_graph']=graph_from_parts(rec,rec['preview_parts'],graph['layout']);rec['support_checks']=checks
    return rec
