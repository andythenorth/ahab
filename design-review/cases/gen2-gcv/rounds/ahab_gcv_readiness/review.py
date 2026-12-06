from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).parent
HEADS=('NE','N','SE','E','SW','S','NW','W')
SIZES=(44,64,80,96,112,128)
def read(p):return np.array(Image.open(p))
def validate(root,sizes,heads):
 records=[]
 for n in sizes:
  p=root/str(n);sp=p/'native/sprites/g2/P-adaptive';ld=p/'native/layers/g2/P-adaptive'
  for h in heads:
   hull=None
   for d in sorted(ld.glob(f'*-{n}-{h}')):
    stem=d.name;layers=[read(d/(q+'.png')) for q in ('base','hatches','gear','masts')];cmp=layers[0].copy()
    for l in layers[1:]:cmp=np.where(l!=0,l,cmp)
    assert np.array_equal(cmp,read(sp/(stem+'.png'))),stem
    hint=read(d/'pixel-hints'/(h+'.png'));assert np.array_equal(np.where(hint!=0,hint,cmp),read(sp/'pixel-hints'/(stem+'.png'))),stem
    assert (layers[1]!=0).any()==('no-hatch' not in stem);cur=read(d/'hull.png');assert hull is None or np.array_equal(cur,hull);hull=cur
    records.append(dict(n=n,heading=h,recipe=stem,exact=True,hull_match=True,hatch_pixels=int(np.count_nonzero(layers[1]))))
 return records

def sheet(root,rows,cols,heading,name,scale=2):
 cw,rh,lw=150,64,73;im=Image.new('RGB',(lw+cw*len(cols),26+rh*len(rows)),(211,219,222));d=ImageDraw.Draw(im)
 for j,(label,_) in enumerate(cols):d.text((lw+cw*j+4,5),label,fill='black')
 for i,(n,seed) in enumerate(rows):
  d.text((4,26+i*rh+18),f'{n}px'+(f' / {seed}' if seed is not None else ''),fill='black')
  for j,(_,fn) in enumerate(cols):
   p=root/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{fn(seed)}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=cw-6 and a.height<=rh-6
   im.paste(a,(lw+j*cw+(cw-a.width)//2,26+i*rh+(rh-a.height)//2),a)
 im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST).save(ROOT/name)

if __name__=='__main__':
 records=validate(ROOT,SIZES,HEADS);assert len(records)==144
 for h in ('SW','S'):
  sheet(ROOT,[(n,None) for n in SIZES],[('Seed 0',lambda s:'production-study-0'),('Seed 3',lambda s:'production-study-3'),('Seed 0 / no hatches',lambda s:'production-study-0-no-hatch')],h,f'full-{h}-2x.png')
 (ROOT/'validation.json').write_text(json.dumps(records,indent=2));print(len(records),'validated')
