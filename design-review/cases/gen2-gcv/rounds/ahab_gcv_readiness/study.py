import sys, json, copy, traceback, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=['/mnt/data/ahab_gcv_aft','/mnt/data/ahab_gcv_frozen','/mnt/data/ahab_gcv_deck_finish']
from aft import candidate
from adapt import adapt
from seeded import seeded, eq, rng, HULLS, hull_input, hull_rings, SCALE, build_resolved_parts, graph_from_parts, deck_gear, render_variants, task, DIRS, np, top, bottom, footprint, Point, Image, ImageDraw, ProcessPoolExecutor
import runpy
paint_faces=runpy.run_path('/mnt/data/ahab_gcv_deck_finish/study.py')['paint_faces']
SIZES=(44,64,80,96,112,128)
IDEAL=Path('/mnt/data/ahab_gcv_ideal')

from functools import lru_cache
@lru_cache(None)
def inputs(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h)
 old=json.loads((IDEAL/str(n)/'final-recipe.json').read_text());oldspec=json.loads((IDEAL/str(n)/'spec.json').read_text());return h,s,idx,old,oldspec

def make(n,seed):
 h,s,idx,old,oldspec=inputs(n)
 r=adapt(s,h,seeded(oldspec,old,n,seed));mode='standard'
 if n>=96:
  mode=rng(seed,'gcv',n,'aft-branch').choices(['shift','truncate','short-terrace'],weights=[4,4,2] if n==96 else [2,5,3])[0]
  r=candidate(s,r,mode)
 return r,mode

def sweep():
 results=[]
 for n in SIZES:
  for seed in range(8):
   try:r,mode=make(n,seed);results.append(dict(n=n,seed=seed,ok=True,mode=mode))
   except Exception as e:results.append(dict(n=n,seed=seed,ok=False,error=str(e),stage=traceback.extract_tb(e.__traceback__)[-1].line))
 (ROOT/'sweep-before.json').write_text(json.dumps(results,indent=2));print('sweep',sum(x['ok'] for x in results),'/',len(results),flush=True)
 from collections import Counter
 print(Counter((x['n'],x.get('stage')) for x in results if not x['ok']),flush=True)
if __name__=='__main__':sweep()

def gear_reroll(r,n,seed):
 e=r['study_equipment']; holds=e['holds'];lo,hi=e['spans'][0];slots=[]
 for x0,x1,targets,role in [(lo,holds[0][0],[0],'F')]+[(holds[i][1],holds[i+1][0],[i,i+1],'C') for i in range(len(holds)-1)]+[(holds[-1][1],hi,[len(holds)-1],'A')]:
  if x1-x0>=2.0:slots.append(((x0+x1)/2,targets,role))
 assert slots
 gr=rng(seed,'gcv',n,'independent-gear');prefer={'F':3,'C':1,'A':1} if n<=64 else {'F':1,'C':4,'A':1} if n in (80,112) else {'F':3,'C':1,'A':3}
 count=1 if n<=64 else min(len(slots),gr.choices([1,2],[3,1] if n==80 else [1,3])[0]);chosen=[]
 for _ in range(count):
  weights=[prefer[t[2]] for t in slots];q=gr.choices(slots,weights)[0];slots.remove(q);chosen.append(q)
 f=next(p for p in r['preview_parts'] if p['name']=='funnel-1');z=r['house_graph']['layout']['bridge_roof'];# bridge_roof is above base deck
 h0=max(m['height'] for m in e['masts']);h0=max(h0, r['house_graph']['layout']['bridge_roof']+3)
 ms=[]
 for i,(x,targets,role) in enumerate(sorted(chosen)):
  height=h0*gr.uniform(.94,1.12)*(1 if i==0 else gr.uniform(.85,1.0));booms=[]
  if len(targets)>1 and gr.random()<.35:targets=[gr.choice(targets)]
  for j in targets:
   a,b=holds[j];reach=x+((a+b)/2-x)*gr.uniform(.72,1.05);booms.append([reach,height*gr.uniform(.57,.84)])
  ms.append(dict(x=x,height=height,booms=booms,thickness=1 if n<=64 else gr.choices([1,2],[1,3] if n<=96 else [1,5])[0],role=role))
 e['masts']=ms;e['layout']=''.join(m['role'] for m in ms)
 r['house_graph']['layout']['mast_layout']=e['layout']
 return r

def eq2(s,r,parts):
 q=eq(s,r,parts);m=r['study_equipment']['masts'];q['mast_lines']=[(a,b,d.get('thickness',w),c) for (a,b,w,c),d in zip(q['mast_lines'],m)];return q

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
  if pa!='hull':assert footprint(by[pa]).buffer(.04).covers(footprint(by[ch])) and abs(top(by[pa])-bottom(by[ch]))<.16
 return True

def run_size(n):
 root=ROOT/str(n);root.mkdir(exist_ok=True);h,s,idx,_,_=inputs(n);rs=[];stats=[]
 for seed in (0,3,7,19):
  try:
   r,mode=make(n,seed);before=copy.deepcopy(r['study_equipment']['holds']);r=styled(gear_reroll(r,n,seed),n,seed);r['id']=f'production-study-{seed}';check(n,r);assert before==r['study_equipment']['holds'];rs.append(r);stats.append(dict(n=n,seed=seed,mode=mode,style=r['decal_study'],holds=len(before),masts=len(r['study_equipment']['masts']),ok=True))
  except Exception as ex:stats.append(dict(n=n,seed=seed,ok=False,error=str(ex),stage=traceback.extract_tb(ex.__traceback__)[-1].line))
 assert rs
 # Two full-heading candidates; other seeds are checked as recipes.
 chosen=rs[:2];no=copy.deepcopy(chosen[0]);no['id']+='-no-hatch';no['overlays']['hatches']=False;no['house_graph']['candidate']=no['id'];chosen.append(no)
 (root/'recipes.json').write_text(json.dumps(rs,indent=2));(root/'checks.json').write_text(json.dumps(stats,indent=2));print(n,stats,flush=True)
 deck_gear.make=eq2;render_variants.paint_faces=paint_faces;task((s,idx,chosen,DIRS,root/'native'));print(n,'rendered',flush=True)

if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as pool:list(pool.map(run_size,SIZES))
