import copy,json,inspect
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from src.composer import HULLS,hull_input,generate
from src.house_design import collier_g2 as C,gcv_g2 as G
from src.render_variants import task
from src import deck_gear
OUT=Path(__file__).parent; SIZES=(96,112,128)
COL={44:(0,0,0,0,0,0),64:(.15,.15,.20,.20,.15,.20),80:(.45,.35,.35,.60,.35,.40),96:(.75,.55,.55,1.1,.55,.65),112:(.95,.70,.80,1.4,.75,.85),128:(1.,.75,.85,1.6,.80,.95)}
GCV={44:(0,0,0,0),64:(.1,.15,.15,.1),80:(.35,.35,.30,.35),96:(.6,.55,.55,.55),112:(.8,.75,.75,.75),128:(.9,.85,.80,.80)}
csrc=inspect.getsource(C.candidate).replace('depth=br.uniform(4.6,5.5)+1.4*size','dd,di,dh,dl,dp,phplus=COL[n]; depth=br.uniform(4.6,5.5)+1.4*size+dd').replace('w=iw*br.uniform(.68,.87);bh=br.uniform(3.0,3.65)+size*.4','iw=min(B*.96,iw+di); ih+=dh; w=min(iw*.92,iw*br.uniform(.68,.87)+di*.5);bh=br.uniform(3.0,3.65)+size*.4+dh*.45').replace('length=(9.8+size*11.2)*','length=dl+(9.8+size*11.2)*').replace('pw=B*pr.uniform(.72,.90);ph=pr.uniform(2.65,3.3)+size*.75','pw=min(B*.94,B*pr.uniform(.72,.90)+dp);ph=pr.uniform(2.65,3.3)+size*.75+phplus')
gsrc=inspect.getsource(G.seeded).replace("wl=(oldwh['box'][1]-oldwh['box'][0])*br.uniform(.84,1.0)","dd,dw,dh,db=GCV[n];wl=(oldwh['box'][1]-oldwh['box'][0])*br.uniform(.84,1.0)+dd").replace("hr.uniform(-.2,.3),hr.uniform(.74,.92),'base');ww=B*br.uniform(.43,.61);h=top(oldwh)-bottom(oldwh)","hr.uniform(-.2,.3)+db,min(.96,hr.uniform(.74,.92)+dw/B),'base');ww=B*br.uniform(.43,.61)+dw;h=top(oldwh)-bottom(oldwh)+dh").replace("hr.uniform(1.6,2.7),hr.uniform(.58,.78),'casing'","hr.uniform(1.6,2.7)+db*.65,min(.92,hr.uniform(.58,.78)+dw/B),'casing'")
# Further lift the forward island, maintaining the flatiron distinction.
csrc=csrc.replace('ih+=dh;', 'ih+=dh+(0.9 if n==96 else 1.3 if n>=112 else 0)*(0.80 if flat else 1);')
csrc=csrc.replace('size*.4+dh*.45','size*.4+dh*.45+(0.35 if n>=96 else 0)')
# Preserve the forward hold at the threshold, by growing the island aft instead of fore.
csrc=csrc.replace('a=float(np.clip(centre*n-length/2,fore+.12,aft-length-6.0));b=a+length','a=float(np.clip(centre*n-length/2,fore+.12,aft-length-6.0));a=min(aft-length-6.0,a+dd/2) if n>=96 and a-fore<5.5<=a-fore+dd/2 else a;b=a+length')
# Retain the longitudinal footprint, increase the GCV bridge and lower house just a little more.
gsrc=gsrc.replace('+db,min(.96','+db+.35,min(.96').replace('bottom(oldwh)+dh','bottom(oldwh)+dh+.35')
assert 'dd,di,dh' in csrc and 'dd,dw,dh' in gsrc and '+db+.35,min' in gsrc
C.COL=COL;G.GCV=GCV
oldc=C.candidate;oldg=G.seeded
exec(csrc,C.__dict__);newc=C.candidate;C.candidate=oldc
exec(gsrc,G.__dict__);newg=G.seeded;G.seeded=oldg

def activate(revised):
 C.candidate=newc if revised else oldc;G.seeded=newg if revised else oldg

def dims(r):
 return {p['name']:[round(p['box'][1]-p['box'][0],3),round(p['box'][3]-p['box'][2],3),round(p['box'][5]-p['box'][4],3)] for p in r['preview_parts'] if 'box' in p}

def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);d=OUT/str(n);d.mkdir(exist_ok=True);rs=[];rows=[]
 for f in ('gcv','bulker'):
  for seed in (11,42,67):
   pair=[]
   for rev in (False,True):
    activate(rev);r=generate(2,f,n,'auto',seed,0);r['id']=f'{f}-{seed}-'+('revised' if rev else 'control');r['house_graph']['candidate']=r['id'];(G.check(n,r) if f=='gcv' else C.check(s,r));eq=deck_gear.make(s,r,r['preview_parts']);q=copy.deepcopy(r);q['overlays']['hatches']=False;no=deck_gear.make(s,q,q['preview_parts']);assert not no['hatches'] and eq['mast_lines']==no['mast_lines'];q=copy.deepcopy(r);q['overlays']['masts']=False;no=deck_gear.make(s,q,q['preview_parts']);assert not no['mast_lines'] and eq['hatches']==no['hatches'];pair.append(r);rows.append(dict(family=f,seed=seed,revised=rev,dimensions=dims(r),retries=r.get('gcv_retries',r.get('collier_retries')),trial=r.get('gcv_trial',r.get('collier_trial')),holds=len(eq['hatches'])//5))
   if seed==42 or (seed==67 and n>=96):rs.extend(pair)
 (d/'recipes.json').write_text(json.dumps(rs,indent=2));(d/'dimensions.json').write_text(json.dumps(rows,indent=2));print(n,'geometry ready',flush=True)
 result=task((s,idx,rs,['SW','S'],d/'native'))
 for heading in ('SW','S'):
  for r in rs:
   p=d/'native/layers/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}';read=lambda path:np.array(Image.open(path));a=read(p/'hull.png');assert np.array_equal(a,read(d/'native/layers/g2/P-adaptive'/f'{rs[0]["id"]}-{n}-{heading}'/'hull.png'))
   for layer in ('house','funnel','hatches','gear','masts'):
    b=read(p/(layer+'.png'));a=np.where(b!=0,b,a)
   assert np.array_equal(a,read(d/'native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}.png'))
 print(n,'verified',len(result['records']),flush=True);return n,len(result['records'])
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex: print(list(ex.map(run,SIZES)),flush=True)
