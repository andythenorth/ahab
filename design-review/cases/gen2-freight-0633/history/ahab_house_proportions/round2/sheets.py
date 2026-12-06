from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,statistics
D=Path(__file__).parent;P=D.parent;bg=(211,218,221);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for f in ('gcv','bulker'):
 for head in ('SW','S'):
  w=410;hh=155 if head=='SW' else 220;left=100;top=42;im=Image.new('RGB',(left+w*3,top+hh*6),bg);dr=ImageDraw.Draw(im)
  for j,l in enumerate(('0.6.32 control','Round 1','Round 2')):dr.text((left+j*w+15,12),l,font=font,fill='black')
  for i,(n,seed) in enumerate([(n,s) for n in (96,112,128) for s in (42,67)]):
   dr.text((10,top+i*hh+hh//2-14),f'{n}px / {seed}',font=font,fill='black')
   for j,(base,kind) in enumerate(((P,'control'),(P,'revised'),(D,'revised'))):
    path=base/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{f}-{seed}-{kind}-{n}-{head}.png';a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());a=a.resize((a.width*3,a.height*3),Image.Resampling.NEAREST);assert a.width<=w and a.height<=hh;im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
  im.save(D/f'{f}-{head}-3x.png')
for n in (96,112,128):
 a=json.load(open(D/str(n)/'dimensions.json'));print(n)
 for f,ps in [('gcv',['accommodation','wheelhouse','aft-casing','service-room']),('bulker',['bridge-island','wheelhouse','aft-machinery','boiler-casing'])]:
  for p in ps:
   pairs=[(x,y) for x,y in zip(a[::2],a[1::2]) if x['family']==f and p in x['dimensions'] and p in y['dimensions']];ds=[tuple(v-u for u,v in zip(x['dimensions'][p],y['dimensions'][p])) for x,y in pairs];print(f,p,tuple(round(statistics.mean(t),2) for t in zip(*ds)) if ds else '-',len(ds))
 print('holds',[(x['family'],x['seed'],x['holds'],y['holds']) for x,y in zip(a[::2],a[1::2]) if x['holds']!=y['holds']]);print('fallback',[(x['family'],x['seed'],x['retries']) for x in a if x['retries']])
