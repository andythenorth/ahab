"""Release checks for size-calibrated Gen 2 freight houses and collier foundations."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import copy,json
import numpy as np
from src.composer import HULLS,hull_input,generate
from src.house_design import collier_g2 as C,gcv_g2 as G
from src import deck_gear
from src.render_variants import task,DIRS
OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-freight-0633/validation'
SIZES=(44,64,80,96,112,128)
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);rows=[];rs=[]
 for f in ('bulker','gcv'):
  for seed in (0,1,7,11,42,67):
   for ordinal in (0,1):
    r=generate(2,f,n,'auto',seed,ordinal);assert r==generate(2,f,n,'auto',seed,ordinal);(C.check(s,r) if f=='bulker' else G.check(n,r));a=deck_gear.make(s,r,r['preview_parts'])
    for layer,keys in [('hatches',['hatches']),('masts',['mast_lines'])]:
     q=copy.deepcopy(r);q['overlays'][layer]=False;b=deck_gear.make(s,q,q['preview_parts']);assert all(b[k]==([] if k in keys else a[k]) for k in ('hatches','mast_lines','gear_lines','gear_solids'))
    rows.append(dict(family=f,seed=seed,ordinal=ordinal,retries=r.get('collier_retries',r.get('gcv_retries')),foundation=r.get('foundation_join',False)))
    if seed==42 and ordinal==0:
     r['id']=f'{f}-42';r['house_graph']['candidate']=r['id'];rs.append(r)
 d=OUT/str(n);d.mkdir(parents=True,exist_ok=True);(d/'recipes.json').write_text(json.dumps(rs,indent=2));(d/'geometry-checks.json').write_text(json.dumps(rows,indent=2));print(n,'geometry',len(rows),flush=True)
 result=task((s,idx,rs,DIRS,d/'native'));checks=[]
 for hd in DIRS:
  ref=None
  for r in rs:
   p=d/'native/layers/g2/P-adaptive'/f'{r["id"]}-{n}-{hd}';read=lambda p:np.asarray(Image.open(p));a=read(p/'hull.png');assert ref is None or np.array_equal(a,ref);ref=a.copy()
   for k in ('house','funnel','hatches','gear','masts'):
    b=read(p/(k+'.png'));a=np.where(b!=0,b,a)
   assert np.array_equal(a,read(d/'native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{hd}.png'));b=read(p/'pixel-hints'/f'{hd}.png');assert np.array_equal(np.where(b,b,a),read(d/'native/sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{hd}.png'));checks.append((r['id'],hd))
 print(n,'render checks',len(checks),flush=True);(d/'render-checks.json').write_text(json.dumps(checks));return dict(n=n,geometry=len(rows),renders=len(checks),max_retries=max(r['retries'] for r in rows))
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:rows=list(ex.map(run,SIZES))
 (OUT/'results.json').write_text(json.dumps(rows,indent=2));print(rows,flush=True)
