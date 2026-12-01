"""Targeted review of original vs continuous deck and stern-reaching arrangements."""
from composer import *
from render_variants import task,design,mesh,DIRS
from ui.sheets import write_sheet
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np

def main():
 out=ROOT/'review'/'stern-study';out.mkdir(parents=True,exist_ok=True);jobs=[];rows=[];records=[]
 for h in HULLS:
  g,n=h['generation'],h['length_px'];s,idx=hull_input(h);continuous=h.get('deck_profile')=='continuous';rng=random.Random(f'stern-review-{g}-{n}');band='44-64' if n<=64 else '80-128';layouts=GRAMMARS[f'{g}-pax'][band];rs=[]
  # Identical recipes on both hulls, with exact placement and component choices.
  for i,layout in enumerate([x for x in layouts if x.get('stern_reach')][:2]):
   for attempt in range(200):
    try:r=compose(g,'pax',n,rng,layout,i,1);break
    except ValueError:continue
   else:raise ValueError((g,n,layout['name']))
   r.update(id=f'g{g}-pax-{n}-stern-{i}',generation=g,family='pax',length_px=n,hull_id=h['id'],grammar_version=2)
   ps=design(s,r);m=mesh(ps,1.0);assert len(m.vertices)>0;assert ps[0]['box'][1]==n-1 and 'poly' in ps[0]
   rs.append(r);records.append(r)
  # Include a mail candidate on the continuous deck.
  if continuous:
   r=generate(g,'mail',n,h['id'],1024,0);rs.append(r);records.append(r)
  dest=out/'raw'/h['id'];dest.mkdir(parents=True,exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
  rows.append((h,rs))
 with ProcessPoolExecutor(max_workers=6) as pool:results=list(pool.map(task,jobs))
 for (h,rs),job,result in zip(rows,jobs,results):
  dest=Path(job[-1]);paths={}
  for r in result['records']:paths.setdefault(r['cls'],{})[r['heading']]=dest/r['file']
  for r in rs:
   write_sheet(paths[r['id']],out/'sheets'/h['id']/(r['id']+'.png'))
 # Each row a 1x PNG pair. Use actual sheet cells for comparisons, no resampling.
 for g in (2,3):
  im=Image.new('RGB',(850,6*3*88+26),'white');d=ImageDraw.Draw(im);d.text((10,5),f'Gen {g} — original deck / continuous deck / continuous deck mail',fill='black')
  for j,n in enumerate(SIZES):
   for k in range(3):
    y=26+(j*3+k)*88;d.text((4,y+8),f'{n} px',fill='black')
    d.text((4,y+25),('Aft saloon','Stepped aft','Mail')[k],fill='black')
    for col,cont in enumerate((False,True)):
     if k==2 and not cont:continue
     hid=f'coastal-g{g}-{n}-'+('continuous-v1' if cont else 'v1');rid=f'g{g}-pax-{n}-stern-{k}' if k<2 else f'g{g}-mail-{n}-0000';p=out/'sheets'/hid/(rid+'.png');src=Image.open(p).convert('RGB')
     # SW and S in correct order. Native pixel crop of full row.
     x=100+col*350;im.paste(src.crop((630,10,758,58)),(x,y+10));im.paste(src.crop((500,10,613,76)),(x+140,y))
  im.save(out/f'gen{g}-comparison-1x.png')
  # Hull-only comparison of both deck types.
  sheet=Image.new('RGB',(850,6*88+24),'white');dd=ImageDraw.Draw(sheet);dd.text((10,4),f'Gen {g} — original vs continuous deck',fill='black')
  for j,n in enumerate(SIZES):
   y=24+j*88;dd.text((4,y+12),f'{n} px',fill='black')
   for col,cont in enumerate((False,True)):
    hid=f'coastal-g{g}-{n}-'+('continuous-v1' if cont else 'v1');hdir=ROOT/'vocabulary/hulls'/hid;p=out/'hulls'/(hid+'.png');write_sheet({heading:hdir/(heading+'.png') for heading in DIRS},p);src=Image.open(p).convert('RGB');x=100+col*350;sheet.paste(src.crop((630,10,758,58)),(x,y+10));sheet.paste(src.crop((500,10,613,76)),(x+140,y))
  sheet.save(out/f'gen{g}-hulls-1x.png')
 (out/'recipes.json').write_text(json.dumps(records,indent=2));print('review candidates',len(records),'all headings',len(records)*8)
if __name__=='__main__':main()
