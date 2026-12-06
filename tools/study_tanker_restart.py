"""Native 0.6.34 collier-to-tanker comparison; run PYTHONPATH=. python tools/study_tanker_restart.py."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input,generate
from src.house_design import tanker_g2 as T
from src.house_design.resolved import build_resolved_parts
from src import deck_gear
from src.render_variants import task
SIZES=(44,64,80,96,112,128);HEADINGS=['SW','S','NE','N'];OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-tanker/restart'
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);counts=Counter();rs=[];by={}
 for seed in range(32):
  for ordinal in (0,1):
   r=generate(2,'tanker',n,'auto',seed,ordinal);T.check(s,r);assert r==generate(2,'tanker',n,'auto',seed,ordinal);assert build_resolved_parts(r['house_graph'])==r['preview_parts'];eq=deck_gear.make(s,r,r['preview_parts']);assert not any(eq[k] for k in ('hatches','gear_solids','gear_lines'));counts[r['architecture']]+=1;by.setdefault(r['architecture'],r)
 wanted={44:['N/A','N/D','Q/B','Q/C'],64:['N/B','J/A','Q/C','Q/D'],80:['N/A','J/B','J/C','Q/C'],96:['N/B','J/A','J/C','Q/B'],112:['N/A','N/B','J/A','J/C'],128:['N/A','N/C','J/B','J/C']}[n]
 for i,key in enumerate(wanted):
  r=by[key];r['id']=f'tanker-{i}';r['house_graph']['candidate']=r['id'];rs.append(r)
 for f in ('bulker','gcv'):
  r=generate(2,f,n,'auto',42,0);r['id']=f+'-control';r['house_graph']['candidate']=r['id'];rs.append(r)
 d=OUT/str(n);d.mkdir(parents=True,exist_ok=True);(d/'recipes.json').write_text(json.dumps(rs,indent=2));result=task((s,idx,rs,HEADINGS,d/'native'));return dict(size=n,seed_cases=64,branches=counts,renders=len(result['records']))
def sheets():
 for hd in HEADINGS:
  for mode in ('hinted','mesh'):
   ids=['bulker-control','gcv-control']+[f'tanker-{i}' for i in range(4)];w,hh,left,top=145,70,47,24;im=Image.new('RGB',(left+w*len(ids),top+hh*6),(168,169,164));dr=ImageDraw.Draw(im)
   for i,label in enumerate(['Collier','GCV','Tanker 1','Tanker 2','Tanker 3','Tanker 4']):dr.text((left+i*w+8,5),label,fill='black')
   for i,n in enumerate(SIZES):
    rs={r['id']:r for r in json.loads((OUT/str(n)/'recipes.json').read_text())};dr.text((4,top+i*hh+18),f'{n}px',fill='black')
    for j,r in enumerate(ids):
     dest=OUT/str(n)/'native';p=dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r}-{n}-{hd}.png' if mode=='hinted' else dest/'layers/g2/P-adaptive'/f'{r}-{n}-{hd}'/'mesh-only.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-12-a.height)//2),a);label=rs[r].get('architecture','').replace('compact steam coaster / ','');dr.text((left+j*w+8,top+(i+1)*hh-13),f'{label} / {rs[r]["seed"]}',fill='black')
   im.save(OUT/f'review-{mode}-{hd}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'review-{mode}-{hd}-2x.png')
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=6) as ex:rows=list(ex.map(run,SIZES))
 (OUT/'results.json').write_text(json.dumps(rows,indent=2));sheets();print(rows,flush=True)
