from pathlib import Path
from PIL import Image, ImageDraw
import json
P=Path(__file__).parent
rows=[(n,s) for n in (44,64,80,96,112,128) for s in ((42,67) if n>=96 else (42,))]
cols=['control','wider','raised','raised-high'];names=['Previous','Base extended aft','Raised foundation','Higher foundation']
for heading in ('SW','S'):
 w,h,left,top=144,76,68,24;im=Image.new('RGB',(left+len(cols)*w,top+len(rows)*h),(211,218,222));d=ImageDraw.Draw(im)
 for j,k in enumerate(names):d.text((left+j*w+5,5),k,fill='black')
 for i,(n,s) in enumerate(rows):
  d.text((4,top+i*h+20),f'{n} / {s}',fill='black')
  for j,k in enumerate(cols):
   p=P/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'bulker-{s}-{k}-{n}-{heading}.png'
   if not p.exists():continue
   a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=w and a.height<=h;im.paste(a,(left+j*w+(w-a.width)//2,top+i*h+(h-a.height)//2),a)
 im.save(P/f'{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(P/f'{heading}-2x.png')
 # 112 and 128, bridge detail at 6x, using actual component IDs to crop
 nrows=[(112,42),(112,67),(128,42),(128,67)]
 w,h,left,top=40,35,20,7;im=Image.new('RGB',(left+len(cols)*w,top+len(nrows)*h),(211,218,222));d=ImageDraw.Draw(im)
 for i,(n,s) in enumerate(nrows):
  for j,k in enumerate(cols):
   p=P/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'bulker-{s}-{k}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');r=next(r for r in json.loads((P/str(n)/'recipes.json').read_text()) if r['id']==f'bulker-{s}-{k}');ids=[i+1 for i,q in enumerate(r['preview_parts']) if q['name'] in ('bridge-island','wheelhouse','island-foundation')];c=Image.open(P/str(n)/'native/layers/g2/P-adaptive'/f'bulker-{s}-{k}-{n}-{heading}'/'components.png');import numpy as np;yy,xx=np.where(np.isin(np.array(c),ids));cx=int((xx.min()+xx.max())/2);cy=int((yy.min()+yy.max())/2);a=a.crop((cx-w//2,cy-h//2,cx+w//2,cy+h//2));im.paste(a,(left+j*w,top+i*h),a)
 # use bigger captions on scaled output
 im=im.resize((im.width*5,im.height*5),Image.Resampling.NEAREST);d=ImageDraw.Draw(im)
 for j,k in enumerate(names):d.text(((left+j*w)*5+6,9),k,fill='black')
 for i,(n,s) in enumerate(nrows):d.text((6,(top+i*h)*5+50),f'{n} / {s}',fill='black')
 im.save(P/f'{heading}-details-5x.png')
