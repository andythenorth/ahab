import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.hull import hull_rings,SCALE
from src import deck_gear
from src.render_variants import task
OUT=Path(__file__).resolve().parent/'round2'
INPUT=OUT.parent.parent/'ahab_collier_study';sys.path.insert(0,str(INPUT));import study as prev
SIZES=(44,64,80,96,112,128); BRANCH=dict(zip(SIZES,('forward','flatiron','forward','dyna','flatiron','dyna'))); MODES=('fore','pair','bridge','working')
def equipment(s,r,parts):
 e=prev.equipment(s,r,parts);n=s['length_px'];mode=r['mast_mode'];B=s['beam']*SCALE;yc=B/2; rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];wh=next(p['box'] for p in parts if p['name']=='wheelhouse');base=next(p['box'] for p in parts if p['name']=='bridge-island');aft=next(p['box'] for p in parts if p['name']=='aft-machinery');stack=next(p['cylinder'] for p in parts if p['name']=='funnel-stack');flat=BRANCH[n]=='flatiron';h=(7+n*.075)*(.65 if flat else 1);fore=max(4,min(base[0]-2.1,n*.18))
 def deck(x):return float(np.interp(x,xs,zs))
 def mast(x,z,height,cross=False):
  e['mast_lines'].append(([x,yc,z-.08],[x,yc,z+height],1,65))
  if cross:e['mast_lines'].append(([x,yc-1.1,z+height*.75],[x,yc+1.1,z+height*.75],1,65))
 if mode in ('fore','pair','working'):mast(fore,deck(fore),h,not flat and n>=80)
 if mode in ('pair','bridge'):
  x=n-max(1.4,n*.013)
  if x>aft[1]+.6 and abs(rings[:, -1,1]-rings[:,0,1]).max()>2 and (mode=='pair' or n>=96):mast(x,deck(x),h*.85)
 if mode=='bridge':mast((wh[0]+wh[1])/2,wh[5],h*.78,not flat and n>=80)
 if mode=='working':
  a,b,w=max(r['collier_holds'],key=lambda q:q[1]-q[0]);x=a-.45
  def clear(x):return all(not(p['box'][0]-.25<=x<=p['box'][1]+.25) for p in parts if 'box' in p) and all(not(q[0]-.25<=x<=q[1]+.25) for q in r['collier_holds'])
  if not clear(x):x=b+.45
  if clear(x):
   z=deck(x);H=8+n*.05;reach=x+float(np.clip((a+b)/2-x,-11,11));e['gear_lines'].extend([([x,yc,z],[x,yc,z+H],1 if n<96 else 2,66),([x,yc,z+2],[reach,yc,z+H*.73],1,65)])
 if mode!='bare':
  x=fore-1.5;z=deck(x);e['gear_solids'].append(deck_gear.rect('anchor-winch',x-.55,x+.55,yc-1,yc+1,z-.12,z+.9))
  if n>=80:
   x=stack[0]+stack[3]+.5
   for k,y in enumerate((yc-3,yc+3)):e['gear_solids'].append(deck_gear.rect(f'ventilator-{k}',x-.42,x+.42,y-.42,y+.42,aft[5]-.08,aft[5]+1.6))
 e['styles']=[mode];return e
def run(n):
 deck_gear.make=equipment;deck_gear.HOLD=[2,3,4,5]
 h=next(x for x in HULLS if x['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);root=OUT/str(n);root.mkdir(exist_ok=True)
 original=next(q for q in json.loads((INPUT/str(n)/'recipes.json').read_text()) if q['id']=='collier-'+BRANCH[n]);rs=[]
 for mode in MODES:
  r=copy.deepcopy(original);r['id']+='-'+mode;r['mast_mode']=mode;r['overlays'].update(gear=mode!='bare',masts=mode!='bare');rs.append(r)
 (root/'recipes.json').write_text(json.dumps(rs,indent=2));result=task((s,idx,rs,['SW','S'],root/'native'));print(n,len(result['records']),flush=True)
def sheets():
 for heading in ('SW','S'):
  w=144;hh=65;left=55;top=24;im=Image.new('RGB',(left+w*len(MODES),top+hh*6),(213,220,224));d=ImageDraw.Draw(im)
  for j,b in enumerate(MODES):d.text((left+j*w+8,5),b,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,top+i*hh+14),f'{n}px',fill='black');d.text((5,top+i*hh+28),BRANCH[n],fill='black')
   for j,b in enumerate(MODES):
    p=OUT/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'collier-{BRANCH[n]}-{b}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=w and a.height<=hh
    im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
  im.save(OUT/f'masts-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'masts-{heading}-2x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES))
 sheets()
