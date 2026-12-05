"""Render decal matrix on saved E recipes. PYTHONPATH: 0.6.28 source.
Usage: python study.py E-study-dir output-dir [workers]."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import sys,json,copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from src.house_design.steam_glazing import apply_style
from src.house_design.passenger import graph_from_parts
from src.render_variants import task
from PIL import Image,ImageDraw
BASE=Path(sys.argv[1]);OUT=Path(sys.argv[2]);SIZES=(44,64,80,96,112,128)
STUDY=[('A',None),('B','period-regular'),('C','period-grouped'),('D','period-open')]
def run(n):
 d=BASE/str(n)/'E';dest=OUT/str(n);dest.mkdir(exist_ok=True,parents=True)
 s=json.loads((d/'hull-spec.json').read_text());s['new_hull']=True;idx=json.loads((d/'headings.json').read_text());r=json.loads((d/'recipe.json').read_text());rs=[]
 for k,style in STUDY:
  q=copy.deepcopy(r);q['id']=f'pax-{n}-E-{k}'
  if style:apply_style(q['preview_parts'],style)
  q['house_graph']=graph_from_parts(q,q['preview_parts'],q['house_graph']['layout']);rs.append(q)
 (dest/'recipes.json').write_text(json.dumps(rs,indent=2));task((s,idx,rs,['SW','S'],str(dest)));return n

def sheet():
 cw=143;ch=55;left=70;top=28
 im=Image.new('RGB',(left+cw*4,top+ch*12),(226,232,236));d=ImageDraw.Draw(im)
 for j,(tag,title) in enumerate(STUDY):d.text((left+j*cw+4,7),f'{tag} {title or "0.6.27 paint"}',fill='black')
 for i,n in enumerate(SIZES):
  for k,heading in enumerate(('SW','S')):
   y=top+(i*2+k)*ch;d.text((4,y+5),f'{n}px {heading}',fill='black')
   for j,(tag,_) in enumerate(STUDY):
    p=OUT/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'pax-{n}-E-{tag}-{n}-{heading}.png';pic=Image.open(p).convert('RGBA');pic=pic.crop(pic.getbbox());im.paste(pic,(left+j*cw+(cw-pic.width)//2,y+(ch-pic.height)//2),pic)
 im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/'review.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=int(sys.argv[3]) if len(sys.argv)>3 else 4) as pool:
  for n in pool.map(run,SIZES):print('finished',n,flush=True)
 sheet()
