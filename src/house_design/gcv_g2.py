"""Gen 2 GCV seeded steam-coaster grammar, derived from the reviewed native studies."""
import copy, json, hashlib
from functools import lru_cache
from itertools import combinations
from ..component_geometry import hold_sections, shell, span_stations
import numpy as np
from shapely.geometry import Point
from ..paths import APP_ROOT
from ..composer import HULLS, hull_input
from ..hull import hull_rings, SCALE
from .. import deck_gear
from .operations import rng, footprint, top, bottom, supported_on
from .resolved import graph_from_parts, build_resolved_parts
from .cargo_space import forward_reservation, resolve_forward, remap_held_cargo
SIZES=(44,64,80,96,112,128)
TEMPLATES=APP_ROOT/'vocabulary/gcv-g2'
GCV={44: (0, 0, 0, 0), 64: (0.1, 0.15, 0.15, 0.1), 80: (0.35, 0.35, 0.3, 0.35), 96: (0.6, 0.55, 0.55, 0.55), 112: (0.8, 0.75, 0.75, 0.75), 128: (0.9, 0.85, 0.8, 0.8)}

def seeded(s,old,n,seed):
 r=copy.deepcopy(old);r.update(id=f'gcv-seed-{seed}',seed=seed,overlays=dict(hatches=True,gear=True,masts=True));l=r['house_graph']['layout'];p={v['name']:v for v in r['preview_parts']};poop=p['poop'];cy=s['beam']*SCALE/2;z=s['deck_z']*SCALE;B=2*cy
 hr,br,er,gr,sr=[rng(seed,'gcv',n,role) for role in ('lower-house','bridge','holds','gear','service')];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2
 oldbase=p['accommodation'];oldwh=p['wheelhouse'];f=p['funnel-1'];rad=f['cylinder'][3];a=oldbase['box'][0]+hr.uniform(0,.9);end=max(v['box'][1] for v in p.values() if v['name'] in ('accommodation','aft-casing'))-hr.uniform(0,.65);span=end-a;dd,dw,dh,db=GCV[n];wl=(oldwh['box'][1]-oldwh['box'][0])*br.uniform(.84,1.0)+dd;whend=a+.35+wl;service=sr.random()<.65 and n>=80
 minlen=wl+2*rad+2.0+(2.9 if service else 0);split=hr.random()<.65 and span-minlen>3.4;be=min(end-3.4,a+max(span*hr.uniform(.65,.82),minlen)) if split else end
 def loft(name,a,b,z0,z1,w,kind):
  xx=np.unique(span_stations(xs,a,b));ww=np.maximum(np.interp(xx,xs,hw)*w-.15,.02);q=shell(name,xx,ww,cy,z0,z1);q.update(finish='Ivory',house_decals={'roof':'steam-deck'},gcv_paint=dict(kind=kind,outline=np.c_[xx,cy-ww,cy+ww].tolist(),inset=.65,style='W'));return q
 base=loft('accommodation',a,be,top(poop)-.07,top(oldbase)+hr.uniform(-.2,.3)+db+(.35 if n>=96 else 0),min(.96,hr.uniform(.74,.92)+dw/B),'base');ww=B*br.uniform(.43,.61)+dw;h=top(oldwh)-bottom(oldwh)+dh+(.35 if n>=96 else 0)
 while ww>2.5:
  c=.45;wh=shell('wheelhouse',[a+.35,a+.35+c,whend-c,whend],[ww/2-.2,ww/2,ww/2,ww/2-.2],cy,top(base)-.07,top(base)+h-.07);wh.update(finish='Ivory',house_decals=dict(facade='wheelhouse',roof='steam-roof',lights=False))
  if footprint(base).buffer(.025).covers(footprint(wh)):break
  ww-=.15
 else:raise ValueError('bridge fit')
 for want in ([True,False] if service else [False]):
  for rr in (rad,rad*.9,rad*.8):
   slots=[float(x) for x in np.arange(whend+rr+.3+(2.9 if want else 0),be-rr-.1,.12) if footprint(base).buffer(.025).covers(Point(x,cy).buffer(rr,quad_segs=12))]
   if slots:break
  if slots:break
 else:raise ValueError(('stack fit',n,seed))
 fx=slots[0];f['cylinder']=[fx,cy,top(base)-.07,rr,h+gr.uniform(4.5,6.3)];parts=[p['forecastle'],poop,base,wh];edges=[['hull','forecastle'],['hull','poop'],['poop','accommodation'],['accommodation','wheelhouse']]
 if split:parts.append(loft('aft-casing',be+.12,end,top(poop)-.07,top(poop)+hr.uniform(1.6,2.7)+db*.65,min(.92,hr.uniform(.58,.78)+dw/B),'casing'));edges.append(['poop','aft-casing'])
 if want:
  sw=ww*.67;svc=deck_gear.rect('service-room',whend+.2,fx-rr-.2,cy-sw/2,cy+sw/2,top(base)-.07,top(base)+h*.57,.15);svc.update(finish='Ivory',house_decals={'roof':'steam-deck'})
  if footprint(base).buffer(.025).covers(footprint(svc)):parts.append(svc);edges.append(['accommodation','service-room'])
 parts.append(f);edges.append(['accommodation','funnel-1']);by={q['name']:q for q in parts}
 for pa,ch in edges:
  if pa!='hull':assert supported_on(by[pa],by[ch],plan_tolerance=.04,vertical_tolerance=.16),(n,seed,ch)
 assert span<=l['gen3_house_length']+3.1
 a,b=r['study_equipment']['spans'][0];cnt=er.choice({44:[1],64:[1,1,2],80:[2,2,2,2,1],96:[2],112:[2,2,3],128:[2,3,3]}[n]);mode=gr.choice({1:['F','A','F'],2:['C','FA','FC'],3:['CC','FC','CA']}[cnt]);mode='F' if n==44 else mode
 if n==96:mode=gr.choice(['FA','FA','C'])
 weights=[1.] if cnt==1 else er.choice([[.5,.5],[.382,.618],[.618,.382]]) if cnt==2 else er.choice([[.3,.4,.3],[.27,.38,.35],[.33,.33,.34]])
 left=3.2 if 'F' in mode else .5;right=3.2 if 'A' in mode else .5;gap=3.2 if 'C' in mode else 1.8;avail=b-a-left-right-(cnt-1)*gap
 if avail*min(weights)<4:weights=[1/cnt]*cnt
 assert avail*min(weights)>3,(n,seed,cnt,avail);holds=[];pos=a+left
 for w in weights:holds.append([pos,pos+avail*w]);pos+=avail*w+gap
 slots=[]
 if 'F' in mode:slots.append((a+1.1,[0]))
 if 'C' in mode:
  for j in (range(cnt-1) if mode=='CC' else [gr.randrange(cnt-1)]):slots.append(((holds[j][1]+holds[j+1][0])/2,[j,j+1]))
 if 'A' in mode:slots.append((b-1.1,[cnt-1]))
 masts=[];height=max(top(f)-z+1,r['study_equipment']['mast_height'])
 for i,(x,targets) in enumerate(slots):
  mh=height*gr.uniform(.91,1.10)*(1 if i==0 else gr.uniform(.8,.97));targets=targets if len(targets)==1 or gr.random()<.8 else [gr.choice(targets)];booms=[]
  for j in targets:
   if gr.random()<.1:continue
   L,R=holds[j];booms.append([x+((L+R)/2-x)*gr.uniform(.78,1.08),mh*gr.uniform(.56,.82)])
  masts.append(dict(x=x,height=mh,booms=booms))
 r['preview_parts']=parts;r['study_equipment'].update(holds=holds,masts=masts,count=cnt,layout=mode,width=er.uniform(.68,.78),coaming=er.uniform(1.1,1.5));l.update(support=edges,enclosed_house_length=span,house_length=span,bridge_length=wl,bridge_floor=bottom(wh)-z,bridge_roof=top(wh)-z,funnel_above_bridge=top(f)-top(wh),first_storey_count=1+int(split),bridge_width=ww,service_room='service-room' in by,hold_count=cnt,mast_layout=mode);r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph']);return r

def adapt(s,h,old):
 r=copy.deepcopy(old);n=s['length_px'];z=s['deck_z']*SCALE
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2]
 def span_deck(a,b):return np.r_[np.interp(a,xs,zs),zs[(xs>a)&(xs<b)],np.interp(b,xs,zs)]
 parts=[p for p in r['preview_parts'] if p['name'] not in ('forecastle','poop')];by={p['name']:p for p in parts};oldtop=top(next(p for p in r['preview_parts'] if p['name']=='poop'))
 base=by['accommodation'];a,b=base['box'][:2];ds=span_deck(a,b)
 target=max(top(base)+(float(ds.max())-oldtop)*.55,float(ds.max())+2.85)
 shift=target-top(base);base['box'][4]=float(ds.min())-.10;base['box'][5]=target
 for p in parts:
  if p['name'] in ('wheelhouse','service-room'):p['box'][4]+=shift;p['box'][5]+=shift
  elif p['name']=='funnel-1':p['cylinder'][2]+=shift
  elif p['name']=='aft-casing':
   d=span_deck(*p['box'][:2]);height=max(1.45,top(p)-oldtop);p['box'][4]=float(d.min())-.1;p['box'][5]=float(d.max())+height
 low=np.where(abs(zs-z)<.015)[0];fore=float(xs[low[0]]);aft=float(xs[low[-1]])
 e=r['study_equipment'];oa,ob=e['spans'][0];lo=max(oa,fore+.45);hi=min(ob,a-.8,aft-.25)
 oldholds=e['holds'];oldlengths=[v-u for u,v in oldholds];weights=np.asarray(oldlengths)/sum(oldlengths);left=oldholds[0][0]-oa;right=ob-oldholds[-1][1];gaps=[oldholds[i+1][0]-oldholds[i][1] for i in range(len(oldholds)-1)];avail=hi-lo-left-right-sum(gaps)
 if avail*min(weights)<3.4:
  left=max(.5,left-.7);right=max(.5,right-.7);gaps=[max(1.8,g-.5) for g in gaps];avail=hi-lo-left-right-sum(gaps)
 if avail*min(weights)<3.4:weights=np.ones(len(weights))/len(weights)
 assert avail*min(weights)>3.0,(n,r['seed'],lo,hi,avail,weights)
 new=[];pos=lo+left
 for j,w in enumerate(weights):
  new.append([pos,pos+avail*w]);pos=new[-1][1]+(gaps[j] if j<len(gaps) else 0)
 xold=[oa]+[v for hold in oldholds for v in hold]+[ob];xnew=[lo]+[v for hold in new for v in hold]+[hi]
 for m in e['masts']:
  m['x']=float(np.interp(m['x'],xold,xnew));m['booms']=[[float(np.interp(x,xold,xnew)),hh] for x,hh in m['booms']]
  assert all(not u<m['x']<v for u,v in new)
  assert all(abs(m['x']-v)>.5 for pair in new for v in pair),(n,r['seed'],m,new)
 e.update(spans=[[lo,hi]],holds=new)
 l=r['house_graph']['layout'];edges=[['hull' if pa=='poop' else pa,ch] for pa,ch in l['support'] if ch not in ('forecastle','poop')]
 l.update(support=edges,cargo_reserve=[lo,hi],bridge_floor=bottom(by['wheelhouse'])-z,bridge_roof=top(by['wheelhouse'])-z,forecastle_break=fore,poop_break=aft,base_deck_range=[float(ds.min()),float(ds.max())],frozen_hull=True)
 r.update(hull_id=h['id'],preview_parts=parts,deck_colour='warm');r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph'])
 for parent,ch in edges:
  if parent!='hull':assert supported_on(by[parent],by[ch],plan_tolerance=.04,vertical_tolerance=.16)
 return r

def aft_candidate(s,old,mode):
 r=copy.deepcopy(old);n=s['length_px'];seed=r['seed'];rng_a=rng(seed,'gcv',n,'aft-placement');jitter=rng_a.uniform(-.35,.35)
 p={q['name']:q for q in r['preview_parts']};base=p['accommodation'];a=base['box'][0];e=max(q['box'][1] for q in p.values() if q['name'] in ('accommodation','aft-casing'))
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];hw=(rings[:,-1,1]-rings[:,0,1])/2;cy=s['beam']*SCALE/2;z=s['deck_z']*SCALE
 if mode=='shift':
  dx=min(2.7+(n-96)*.072+jitter,n-3.8-e);ne=e+dx;na=a+dx
 elif mode=='truncate':
  dx=5.0+(n-96)*.10+jitter;na=a+dx;ne=min(e+1.4+jitter,n-4.3)
 else:
  ne=n-(2.7+jitter);dx=ne-e;na=a+dx
 assert dx>1.5 and ne>na
 # Keep upper parts and their spacing unchanged. Shorten the trailing casing/house only.
 upper=[q for q in r['preview_parts'] if q['name'] not in ('accommodation','aft-casing')]
 for q in upper:
  if 'box' in q:
   q['box'][0]+=dx;q['box'][1]+=dx
   if 'poly' in q:q['poly']=[[x+dx,y] for x,y in q['poly']]
  else:q['cylinder'][0]+=dx
 def aft_extent(q):return q['box'][1] if 'box' in q else q['cylinder'][0]+q['cylinder'][3]
 min_end=max(map(aft_extent,upper))+.65
 orig_end=base['box'][1]
 if 'aft-casing' in p:
  be=max(min_end,na+(orig_end-a)/(e-a)*(ne-na));be=min(be,ne)
  if ne-be<2.6:be=ne
 else:be=ne
 assert be>=min_end,(n,seed,mode,be,min_end)
 def fit(oldpart,start,end,isbase):
  oa,ob,_,_,oz,ot=oldpart['box'];outline=np.array(oldpart['gcv_paint']['outline']);xx=np.unique(span_stations(xs,start,end,1e-7));query=oa+(xx-start)/(end-start)*(ob-oa);ww=np.minimum(np.interp(query,outline[:,0],(outline[:,2]-outline[:,1])/2),np.interp(xx,xs,hw)-.50)
  ds=np.interp(xx,xs,zs);target=max(ot,float(ds.max())+(2.85 if isbase else 1.45));q=shell(oldpart['name'],xx,ww,cy,float(ds.min())-.10,target);q.update({k:copy.deepcopy(v) for k,v in oldpart.items() if k not in ('box','poly','ch','window','name')});q['gcv_paint']['outline']=np.c_[xx,cy-ww,cy+ww].tolist();return q
 nb=fit(base,na,be,True);shift=top(nb)-top(base)
 for q in upper:
  if 'box' in q:q['box'][4]+=shift;q['box'][5]+=shift
  else:q['cylinder'][2]+=shift
 parts=[nb]+upper
 if 'aft-casing' in p and be<ne:parts.insert(2,fit(p['aft-casing'],be+.12,ne,False))
 by={q['name']:q for q in parts};edges=[edge for edge in r['house_graph']['layout']['support'] if edge[1] in by]
 for pa,ch in edges:
  if pa!='hull':assert supported_on(by[pa],by[ch],plan_tolerance=.04,vertical_tolerance=.16),(n,seed,mode,ch)
 for q in parts:
  if 'box' not in q:continue
  for x,y in list(footprint(q).exterior.coords):assert abs(y-cy)<=np.interp(x,xs,hw)+.03,(n,seed,mode,q['name'],x,y)
 # Preserve hold count, relative division and equipment clearance; expand into recovered level deck.
 eqp=r['study_equipment'];lo,hi=eqp['spans'][0];newhi=min(na-.8,r['house_graph']['layout']['poop_break']-.25);assert newhi>=hi
 holds=eqp['holds'];lengths=np.array([b-a for a,b in holds]);weights=lengths/lengths.sum();gaps=[holds[i+1][0]-holds[i][1] for i in range(len(holds)-1)];left=holds[0][0]-lo;right=hi-holds[-1][1];avail=newhi-lo-left-right-sum(gaps);nh=[];pos=lo+left
 for i,w in enumerate(weights):nh.append([pos,pos+avail*w]);pos=nh[-1][1]+(gaps[i] if i<len(gaps) else 0)
 ox=[lo]+[v for h in holds for v in h]+[hi];nx=[lo]+[v for h in nh for v in h]+[newhi]
 for m in eqp['masts']:
  m['x']=float(np.interp(m['x'],ox,nx));m['booms']=[[float(np.interp(x,ox,nx)),height] for x,height in m['booms']];assert all(not u<m['x']<v for u,v in nh);assert all(abs(m['x']-v)>.5 for pair in nh for v in pair)
 eqp.update(spans=[[lo,newhi]],holds=nh)
 l=r['house_graph']['layout'];l.update(support=edges,cargo_reserve=[lo,newhi],cargo_length=newhi-lo,house_length=ne-na,enclosed_house_length=ne-na,bridge_floor=bottom(by['wheelhouse'])-z,bridge_roof=top(by['wheelhouse'])-z,first_storey_count=1+int('aft-casing' in by),aft_mode=mode,house_start=na,house_end=ne,stern_terrace=n-ne,house_shift=dx,base_deck_range=[float(np.interp(na,xs,zs)),float(np.interp(be,xs,zs))]);r.update(id=f'gcv-aft-{seed}-{mode}',preview_parts=parts);r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph']);return r

@lru_cache(None)
def inputs(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h)
 old=json.loads((TEMPLATES/str(n)/'final-recipe.json').read_text());oldspec=json.loads((TEMPLATES/str(n)/'spec.json').read_text());return h,s,idx,old,oldspec

def make_candidate(n,seed):
 h,s,idx,old,oldspec=inputs(n)
 r=adapt(s,h,seeded(oldspec,old,n,seed));mode='standard'
 if n>=96:
  mode=rng(seed,'gcv',n,'aft-branch').choices(['shift','truncate','short-terrace'],weights=[4,4,2] if n==96 else [2,5,3])[0]
  r=aft_candidate(s,r,mode)
 return r,mode

def styled(r,n,seed):
 gr=rng(seed,'gcv',n,'decal-finish');styles=['doors','bays'] if n<112 else ['doors','bays','gallery'];style=gr.choices(styles,[4,1] if n<=64 else [2,3] if n<112 else [3,5,2])[0];finish=gr.choices(['deck','warm'],[4,1])[0];h,s,idx,_,_=inputs(n);profile=(np.asarray(hull_rings(s))*SCALE)[:,0,[0,2]].tolist()
 for p in r['preview_parts']:
  if p['name'] in ('accommodation','aft-casing'):p.update(cargo_decals=style,weather_finish=finish,decal_deck_profile=profile)
 r['decal_study']=style+'-'+finish;r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout']);build_resolved_parts(r['house_graph']);return r

def check(n,r):
 e=r['study_equipment'];lo,hi=e['spans'][0];holds=e['holds'];assert all(lo<=a<b<=hi+1e-6 and b-a>3 for a,b in holds);assert all(a[1]<=b[0] for a,b in zip(holds,holds[1:]));assert all(all(not a-.5<m['x']<b+.5 for a,b in holds) for m in e['masts']);assert all(all(lo<=x<=hi and 0<h<m['height'] for x,h in m['booms']) for m in e['masts']);assert r['house_graph']['layout']['enclosed_house_length']<=r['house_graph']['layout']['gen3_house_length']+3.1
 by={p['name']:p for p in r['preview_parts']};h,s,idx,_,_=inputs(n);rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2;cy=s['beam']*SCALE/2
 for p in by.values():
  for x,y in footprint(p).exterior.coords:assert abs(y-cy)<=np.interp(x,xs,hw)+.04,(n,p['name'],x,y)
 for pa,ch in r['house_graph']['layout']['support']:
  if pa!='hull':assert supported_on(by[pa],by[ch],plan_tolerance=.04,vertical_tolerance=.16)
 return True

def reserve(r,n,seed):
 e=r['study_equipment'];lo,hi=e['spans'][0];holds=e['holds'];cnt=len(holds);rg=rng(seed,'gcv',n,'deck-allocation');weights=np.array([b-a for a,b in holds]);weights/=weights.sum()
 # Size-dependent reserved working spaces, independent of gear rerolls.
 if n<=80: margin=[2.2,2.2];gaps=[2.2]*(cnt-1)
 elif n==96: margin=[2.8,2.8];gaps=[2.6]*(cnt-1)
 elif n==112: margin=([2.8,1.1] if cnt==3 else [2.8,2.8]);gaps=[2.8]*(cnt-1)
 else: margin=[2.8,2.8];gaps=[3.0]*(cnt-1)
 avail=hi-lo-sum(margin)-sum(gaps)
 if min(weights)*avail<3.5:weights=np.ones(cnt)/cnt
 assert min(weights)*avail>3.0
 pos=lo+margin[0];new=[]
 for i,w in enumerate(weights):
  new.append([pos,pos+w*avail]);pos=new[-1][1]+(gaps[i] if i<cnt-1 else 0)
 e['holds']=new;e['working_gaps']=dict(margins=margin,between=gaps);return r

def covered_gear(r,n,seed):
 e=r['study_equipment'];holds=e['holds'];lo,hi=e['spans'][0];cnt=len(holds);slots=[]
 for x0,x1,targets,role in [(lo,holds[0][0],[0],'F')]+[(holds[i][1],holds[i+1][0],[i,i+1],'C') for i in range(cnt-1)]+[(holds[-1][1],hi,[cnt-1],'A')]:
  if x1-x0>=2.0:slots.append(((x0+x1)/2,targets,role))
 gr=rng(seed,'gcv',n,'covered-gear');options=[];weights=[]
 for k in range(1,min(1 if n==44 else 2,len(slots))+1):
  for choice in combinations(slots,k):
   if set().union(*(set(t[1]) for t in choice))!=set(range(cnt)):continue
   if n>=128 and len(slots)>=2 and k<2:continue
   # 96 favors end-masts, 112 favors central pairs, 128 favors spaced equipment.
   pat=''.join(t[2] for t in choice);w=({'FA':5,'C':3,'FC':2,'CA':1} if n==96 else {'CC':6,'FC':4,'CA':3,'C':4,'FA':1} if n==112 else {'CC':4,'FC':4,'CA':4,'FA':2}).get(pat,1)
   options.append(choice);weights.append(w)
 assert options,(n,cnt,slots)
 chosen=gr.choices(options,weights)[0];height0=max(m['height'] for m in e['masts']);height0=max(height0,r['house_graph']['layout']['bridge_roof']+3);ms=[];covered=set()
 for i,(x,targets,role) in enumerate(chosen):
  h=height0*gr.uniform(.93,1.09)*(1 if i==0 else gr.uniform(.86,1.0));booms=[]
  # One boom per adjacent hold. If two masts share a hold, either may serve it,
  # but always retain at least one boom on each selected mast.
  for j in targets:
   if j in covered and len(targets)>1 and gr.random()<.65:continue
   a,b=holds[j];reach=x+((a+b)/2-x)*gr.uniform(.75,1.05);booms.append([reach,h*gr.uniform(.57,.82)]);covered.add(j)
  if not booms:
   j=targets[0];a,b=holds[j];booms.append([(a+b)/2,h*.68]);covered.add(j)
  ms.append(dict(x=x,height=h,booms=booms,thickness=1 if n<=64 else gr.choices([1,2],[1,5])[0],role=role))
 assert covered==set(range(cnt));e['masts']=ms;e['layout']=''.join(m['role'] for m in ms);r['house_graph']['layout']['mast_layout']=e['layout'];return r

def equipment_base(s,r,parts):
 e=r['study_equipment'];n=s['length_px'];z=s['deck_z']*SCALE;B=s['beam']*SCALE;cy=B/2;o=r['overlays'];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];ww=rings[:,-1,1]-rings[:,0,1];hs=[];sol=[];lines=[];masts=[];R=deck_gear.rect
 for j,(a,b) in enumerate(e['holds']):
  w=min(B*e['width'],min(np.interp(np.linspace(a,b,24),xs,ww))-.9);c=cy-w/2;d=cy+w/2;t=z+e['coaming'];rim=.65;assert w>3
  if o['hatches']:hs.extend(R(f'cover-{j}' if role=='floor' else f'coaming-{j}-{role[0]}',*bounds,.12 if role=='floor' else 0) for role,bounds in hold_sections(a,b,c,d,z-.08,t-.12,t+.04,rim))
 for i,m in enumerate(e['masts']):
  x=m['x'];h=m['height']
  if o['masts']:masts.append(([x,cy,z],[x,cy,z+h],1 if n<=64 else 2,65))
  if o['gear']:
   sol.append(R(f'mast-step-{i}',x-.65,x+.65,cy-.6,cy+.6,z-.08,z+.65,.15))
   for reach,hh in m['booms']:lines.append(([x,cy,z+h*.25],[reach,cy,z+hh],1,66))
 return dict(hatches=hs,gear_solids=sol,gear_lines=lines,mast_lines=masts,styles=[e['layout']],hatch_ramp=[105,107,108,109],coaming_ramp=[5,6,8,10])


def compose(h, seed, index, strength, selection):
    n=h['length_px']
    token=seed if index==0 else f'{seed}:{index}'
    failures=[]
    for attempt in range(24):
        trial=token if attempt==0 else f'{token}:retry:{attempt}'
        try:
            r,mode=make_candidate(n,trial)
            r=styled(reserve(r,n,trial),n,trial)
            r=covered_gear(r,n,trial)
            check(n,r)
            break
        except (AssertionError, ValueError) as exc:
            failures.append(str(exc))
    else:
        raise ValueError(f'No feasible Gen 2 GCV for {n}/{seed}/{index}: {failures[-1]}')
    rid=f'g2-gcv-{n}-{index:04d}'
    r.update(id=rid, seed=seed, ordinal=index, strength=strength, hull_selection=selection,
             gcv_g2=True, freight_house=True, variant='generated', grammar_version=4,
             architecture_family='gcv', architecture=f'compact steam coaster / {mode}',
             label=f'compact steam coaster / {mode} / {r["decal_study"]}',
             gcv_trial=trial, gcv_retries=attempt, primitive_ids=dict(plan='aft', envelope=mode))
    r['house_graph']['candidate']=rid
    # P007: owner-approved contact-only treatment (0.6.61 study).
    r.setdefault('structure_shader',{})['funnel_contact']='deep'
    r['geometry_source']='house_graph'
    lo,hi=r['study_equipment']['spans'][0]
    base=next(p for p in r['preview_parts'] if p['name']=='accommodation')
    r['house_graph']['cargo_reservation']=forward_reservation('accommodation',base,lo,hi,end_limit=r['house_graph']['layout']['poop_break']-.25)
    return r


def equipment(s,r,parts):
    q=copy.deepcopy(r);n=s['length_px'];trial=r.get('gcv_trial',r['seed'])
    declaration=r.get('house_graph',{}).get('cargo_reservation') if r.get('geometry_source')=='house_graph' else None
    if declaration is not None:
        if tuple(q['study_equipment']['spans'][0]) != (declaration['start'],declaration['end']):
            raise ValueError('Reviewed hold reference does not match graph cargo reservation')
        q['study_equipment']=remap_held_cargo(q['study_equipment'],resolve_forward(declaration,parts,n))
    # The UI can reroll gear without touching house or hold placement.
    hs=r.get('hatch_seed',0);gs=r.get('gear_seed',0);ms=r.get('mast_seed',0)
    if hs:
        e=q['study_equipment'];holds=e['holds'];margins=e['working_gaps']['margins'];gaps=e['working_gaps']['between'];lo,hi=e['spans'][0]
        rg=rng(f'{trial}:{hs}','gcv',n,'hatch-reroll');weights=np.array([rg.uniform(.75,1.25)*(b-a) for a,b in holds]);weights/=weights.sum();avail=hi-lo-sum(margins)-sum(gaps)
        if min(weights)*avail<3.5:weights=np.ones(len(holds))/len(holds)
        pos=lo+margins[0];new=[]
        for i,w in enumerate(weights):
            new.append([pos,pos+w*avail]);pos=new[-1][1]+(gaps[i] if i<len(gaps) else 0)
        e['holds']=new
    if hs or gs:
        q=covered_gear(q,n,f'{trial}:{gs}')
    if ms:
        rg=rng(f'{trial}:{ms}','gcv',n,'mast-reroll')
        for m in q['study_equipment']['masts']:
            factor=rg.uniform(.94,1.08);m['height']*=factor;m['booms']=[[x,h*factor] for x,h in m['booms']];m['thickness']=1 if n<=64 else rg.choice([1,2,2])
    result=equipment_base(s,q,parts)
    if result['mast_lines']:
        result['mast_lines']=[(a,b,d.get('thickness',w),c) for (a,b,w,c),d in zip(result['mast_lines'],q['study_equipment']['masts'])]
    return result
