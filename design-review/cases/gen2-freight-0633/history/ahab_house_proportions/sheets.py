from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import zipfile,io,json,numpy as np
D=Path(__file__).parent;z=zipfile.ZipFile('/mnt/data/unsinkable-sam(1).zip');S=(44,64,80,96,112,128)
F=['matson','gelenbeek','eagle','akraberg','thesiger','longstone'];B=['rockton','hellevik','saltlick','lotsberget','gravelly','alligator'];bg=(211,218,221);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
def sam(name):
 p=next(p for p in z.namelist() if '/docs/html/static/img/' in p and p.endswith('_'+name+'.png'));im=Image.open(io.BytesIO(z.read(p))).convert('RGBA');a=np.asarray(im);assert np.all(a==np.repeat(np.repeat(a[::4,::4],4,axis=0),4,axis=1));return im.resize((im.width//4,im.height//4),Image.Resampling.NEAREST)
def ahab(n,f,seed,mode,head):
 p=D/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{f}-{seed}-{mode}-{n}-{head}.png';im=Image.open(p).convert('RGBA');return im.crop(im.getbbox())
def sheet(f,head,seed=42):
 sizes=S if seed==42 else S[3:];hasref=head=='SW' and seed==42;cols=3 if hasref else 2;scale=3;w=420;hh=220 if head=="S" else 122;left=75;top=44;im=Image.new('RGB',(left+w*cols,top+hh*len(sizes)),bg);dr=ImageDraw.Draw(im)
 labels=(['Sam Gen 3 (reference)','0.6.32 control','Revised Gen 2'] if hasref else ['0.6.32 control','Revised Gen 2']);
 for j,l in enumerate(labels):dr.text((left+j*w+10,12),l,font=font,fill='black')
 for i,n in enumerate(sizes):
  dr.text((8,top+i*hh+42),f'{n}px',font=font,fill='black');imgs=[ahab(n,f,seed,m,head) for m in ('control','revised')]
  if hasref:imgs.insert(0,sam((F if f=='gcv' else B)[S.index(n)]))
  for j,a in enumerate(imgs):
   a=a.crop(a.getbbox());a=a.resize((a.width*scale,a.height*scale),Image.Resampling.NEAREST);assert a.width<=w and a.height<=hh;im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
 im.save(D/f'{f}-{head}-{seed}-3x.png')
for f in ('gcv','bulker'):
 for head in ('SW','S'):
  for seed in (42,67):sheet(f,head,seed)
# Same native length as Dyna: 112. Show close side comparison with both seeds.
imgs=[sam('dyna')]+[ahab(112,'bulker',s,m,'SW') for s in (42,67) for m in ('control','revised')];w=600;hh=220;im=Image.new('RGB',(w,hh*5),bg);dr=ImageDraw.Draw(im)
for i,(a,l) in enumerate(zip(imgs,['Sam Dyna — production','Seed 42 — control','Seed 42 — revised','Seed 67 — control','Seed 67 — revised'])):
 a=a.crop(a.getbbox());a=a.resize((a.width*5,a.height*5),Image.Resampling.NEAREST);assert a.width<=w and a.height<=hh-25;dr.text((10,hh*i+5),l,font=font,fill='black');im.paste(a,((w-a.width)//2,i*hh+25+(hh-25-a.height)//2),a)
im.save(D/'dyna-112-comparison-5x.png')
