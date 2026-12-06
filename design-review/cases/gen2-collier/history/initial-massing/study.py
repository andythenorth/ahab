"""Native Ahab 0.6.30 collier study, run with PYTHONPATH=. from checkout."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.hull import hull_rings,SCALE
from src.house_design.graph import build_parts
from src.render_variants import task
from src import deck_gear
OUT=Path(__file__).resolve().parent
SIZES=(44,64,80,96,112,128)
BRANCHES=('forward','dyna','flatiron')
old_make=deck_gear.make

def candidate(h,s,n,branch):
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];width=rings[:,-1,1]-rings[:,0,1];B=s['beam']*SCALE;z=s['deck_z']*SCALE
 low=np.where(abs(zs-z)<.015)[0];fore=float(xs[low[0]]);aft=float(xs[low[-1]])
 span={'forward':5.0,'dyna':5.6,'flatiron':6.6}[branch]+(n-44)*.027
 if branch=='forward':a=fore-3.2
 elif branch=='dyna':a=max(fore+4.8,n*({44:.44,64:.37,80:.35,96:.36,112:.35,128:.34}[n])-span/2)
 else:a=(fore+aft-span)/2
 b=a+span;end=n-max(2.5,n*.029);start=max(aft+.15,end-(8.4+(n-44)*.055));start=max(aft+.5,end-17.0) if branch=='forward' and n>=96 else start;mid=(start+end)/2
 fw=(2.4+(n-44)*.013)*(1.12 if branch=='flatiron' else 1);fh=(5.5+(n-44)*.025) if branch=='flatiron' else (7.1+(n-44)*.045)
 bw=B*({'forward':.53,'dyna':.51,'flatiron':.72}[branch]);basew=B*({'forward':.78,'dyna':.85,'flatiron':.92}[branch]);baseheight={'forward':2.15,'dyna':2.65,'flatiron':1.8}[branch]+(n-44)*.011;whheight={'forward':3.0,'dyna':3.4,'flatiron':2.45}[branch]+(n-44)*.008
 cabin={'glazing':'cabin','door':'side','roof':'deck'};bridge={'facade':'wheelhouse','roof':'bridge-marker','lights':False}
 nodes=[dict(id='bridge-island',on='hull',role='base',span=[a,b],width=basew,height=baseheight,decals=cabin),dict(id='bridge',on='bridge-island',role='bridge',span=[a+.55,b-.55],width=bw,height=whheight,decals=bridge),dict(id='aft-machinery',on='hull',role='service',span=[start,end],width=B*.79,height=2.25+(n-44)*.009,fit_stern=True,decals=cabin),dict(id='stack',on='aft-machinery',role='funnel',span=[mid-fw/2-.03,mid+fw/2+.03],width=fw,height=fh)]
 g=dict(version=1,archetype='collier-'+branch,family='bulker',hull_id=h['id'],nodes=nodes);parts=build_parts(s,g)
 for p in parts:
  if 'cylinder' in p:p['steam_funnel']=True
 wells=[(fore+.4,a-.7),(max(fore+.4,b+.75),aft-.5)];holds=[]
 for j,(l,r) in enumerate(wells):
  if r-l<3.5:continue
  count=1
  if j==1:
   if branch=='forward' and n>=80:count=2+(n>=128)
   elif branch=='dyna' and n>=96:count=2
   elif branch=='flatiron' and n>=112:count=2
  gap=1.35;length=(r-l-(count-1)*gap)/count
  if length<4:count=1;length=r-l
  for k in range(count):
   L=l+k*(length+gap);R=L+length;w=min(B*(.85 if branch=='flatiron' else .80),float(np.min(np.interp(np.linspace(L,R,20),xs,width)))-.8)
   if w>=4:holds.append([L,R,w])
 # A distinct raised quarterdeck hold is viable where the frozen hull permits it.
 if n>=96 and branch in ('dyna','flatiron'):
  high=float(zs.max());hi=np.flatnonzero((xs>aft)&(abs(zs-high)<.03));L=float(xs[hi[0]])+.5 if len(hi) else start;R=start-.85
  if R-L>=5.0:
   w=min(B*.78,float(np.min(np.interp(np.linspace(L,R,20),xs,width)))-.8)
   holds.append([L,R,w])
 assert holds,(n,branch)
 return dict(id='collier-'+branch,hull_id=h['id'],family='bulker',generation=2,length_px=n,seed=42,ordinal=0,grammar_version=2,preview_parts=parts,overlays=dict(hatches=True,gear=False,masts=False),collier_holds=holds,deck_colour='warm',pixel_hints='semantic',house_graph=g)

def equipment(s,r,parts):
 if 'collier_holds' not in r:return old_make(s,r,parts)
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];yc=s['beam']*SCALE/2;h=[]
 for i,(a,b,w) in enumerate(r['collier_holds']):
  t=.85;decks=np.interp(np.r_[a,xs[(xs>a)&(xs<b)],b],xs,zs);bottom=float(decks.min())-.12;floor=float(decks.max())+.12;top=floor+1.6;y0=yc-w/2;y1=yc+w/2;R=deck_gear.rect
  h.extend([R('hold-'+str(i),a+t,b-t,y0+t,y1-t,bottom,floor),R(f'coaming-{i}-port',a,b,y0,y0+t,bottom,top),R(f'coaming-{i}-starboard',a,b,y1-t,y1,bottom,top),R(f'coaming-{i}-fore',a,a+t,y0+t,y1-t,bottom,top),R(f'coaming-{i}-aft',b-t,b,y0+t,y1-t,bottom,top)])
 return dict(hatches=h,gear_solids=[],gear_lines=[],mast_lines=[],styles=['open'],coaming_ramp=[42,43,44,45])

def run(n):
 deck_gear.make=equipment;deck_gear.HOLD=[2,3,4,5]
 h=next(x for x in HULLS if x['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);root=OUT/str(n);root.mkdir(exist_ok=True);rs=[candidate(h,s,n,b) for b in BRANCHES]
 (root/'recipes.json').write_text(json.dumps(rs,indent=2));(root/'hull-identity.json').write_text(json.dumps({'hull_id':h['id'],'mesh_sha256':hashlib.sha256(Path(s['_mesh']).read_bytes()).hexdigest()},indent=2))
 result=task((s,idx,rs,['SW','S'],root/'native'));print(n,len(result['records']),flush=True)

def sheets():
 for heading in ('SW','S'):
  w=148;hh=65;left=58;top=25;im=Image.new('RGB',(left+w*3,top+hh*6),(213,220,224));d=ImageDraw.Draw(im)
  for j,b in enumerate(BRANCHES):d.text((left+j*w+6,6),b,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,top+i*hh+20),f'{n}px',fill='black')
   for j,b in enumerate(BRANCHES):
    p=OUT/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'collier-{b}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=w and a.height<=hh
    im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
  im.save(OUT/f'colliers-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'colliers-{heading}-2x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES))
 sheets()
