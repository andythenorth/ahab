"""Reproduce 0.6.27 weather-deck study: PYTHONPATH=. python tools/study_0627_pax.py OUTPUT"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input,SIZES
from src.house_design.steam_pax import generate_parts
from src.house_design.steam_weather import revise_foundation
from src.render_variants import task
from src.paths import APP_ROOT
CASES=[('Control',None,None),('1 / 1',1,1),('1 / 2',1,2),('2 / 1',2,1),('2 / 2',2,2),('Production',None,None)]
def run(job):
 n,out=job;out=Path(out)/str(n);out.mkdir(parents=True,exist_ok=True)
 h=next(h for h in HULLS if h['id']==f'pax-g2-{n}-white-g');s,idx=hull_input(h)
 base=json.loads((APP_ROOT/'vocabulary/hulls'/h['id']/'foundation.json').read_text());rs=[]
 for i,(name,drop,inset) in enumerate(CASES):
  b=base if i==0 else revise_foundation(base,n,reduction=drop,inset=inset)
  r=generate_parts(b,n,'J',42,1 if n<=64 else 2)
  r['id']=f'pax-{n}-{i}';r['house_graph']['candidate']=r['id'];r['overlays']['masts']=False;rs.append(r)
 (out/'recipes.json').write_text(json.dumps(rs,indent=2))
 result=task((s,idx,rs,['SW','S'],str(out)));print(n,len(result['records']),flush=True)
 return n
def review(out):
 out=Path(out);w=140;h=68;left=65;top=25
 im=Image.new('RGB',(left+w*len(CASES),top+h*len(SIZES)*2),(225,231,235));d=ImageDraw.Draw(im)
 for i,(label,_,_) in enumerate(CASES):d.text((left+i*w+5,4),label,fill='black')
 for j,n in enumerate(SIZES):
  for k,head in enumerate(('SW','S')):
   y=top+(j*2+k)*h;d.text((5,y+8),f'{n}px {head}',fill='black')
   for i in range(len(CASES)):
    p=out/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'pax-{n}-{i}-{n}-{head}.png'
    if not p.exists():continue
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+i*w+(w-a.width)//2,y+(h-a.height)//2),a)
 im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/'review.png')
if __name__=='__main__':
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=6) as pool:list(pool.map(run,[(n,str(out)) for n in SIZES]))
 review(out)
