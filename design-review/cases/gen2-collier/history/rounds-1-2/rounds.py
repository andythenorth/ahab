import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,copy,hashlib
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
sys.path.insert(0,str(OUT.parent/'ahab_collier_study'));import study as old
SIZES=(44,64,80,96,112,128);BR=dict(zip(SIZES,('forward','flatiron','forward','dyna','flatiron','dyna')))
MODES={1:('narrow','medium','broad'),2:('compact','stepped','elongated')}
def recipe(h,s,n,roundnum,j):
 mode=MODES[roundnum][j];seed=(11,42,67)[j] if roundnum==2 else 42;rng=np.random.default_rng([n,seed]);branch=BR[n];r=old.candidate(h,s,n,branch);g=r['house_graph'];island,bridge,plant,stack=g['nodes'];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];width=rings[:,-1,1]-rings[:,0,1];B=s['beam']*SCALE;low=np.flatnonzero(abs(zs-s['deck_z']*SCALE)<.015);fore,aft=xs[low[[0,-1]]];a,b=island['span'];c=(a+b)/2;L=b-a
 k=j if roundnum==1 else {'forward':1,'dyna':0,'flatiron':2}[branch];L*=([.84,1.,1.16][k]);factor=rng.uniform(.9,1.12) if roundnum==2 else 1.;L*=factor
 c+=rng.uniform(-.045,.045)*n if roundnum==2 else 0
 a=float(np.clip(c-L/2,fore+.15,aft-L-5));b=a+L;bw=B*[.64,.78,.92][k]*(rng.uniform(.94,1.05) if roundnum==2 else 1.);bh=([3.5,2.7,1.8][k]+(n-44)*.010)*factor
 island.update(span=[a,b],width=bw,height=bh);depth=L*(rng.uniform(.65,.89) if roundnum==2 else .78);wa=a+(L-depth)*.4
 bridge.update(span=[wa,wa+depth],width=bw*(rng.uniform(.70,.94) if roundnum==2 else [.86,.78,.82][k]),height=([3.2,3.1,2.55][k]+(n-44)*.008)*factor)
 start,end=plant['span'];fw=stack['width']
 if roundnum==2:
  end=n-max(2.2,n*.027)*[1.2,.95,.72][j];start=max(aft+.35,end-(8.4+(n-44)*.066)*[.85,1.06,1.27][j]*rng.uniform(.94,1.07));plant.update(span=[start,end],width=B*rng.uniform(.69,.88),height=(2.2+(n-44)*.011)*rng.uniform(.88,1.12));mid=start+(end-start)*rng.uniform(.4,.6)
  if j==1 and end-start>=8:
   sa=start+.6;sb=start+(end-start)*.72;sw=plant['width']*.65
   if sb-sa>fw+.3 and sw>fw+.2:
    g['nodes'].insert(-1,dict(id='boiler-casing',on='aft-machinery',role='service',span=[sa,sb],width=sw,height=1.35+(n-44)*.006,decals={'roof':'deck','door':'side'}));stack['on']='boiler-casing';mid=(sa+sb)/2
  mid=float(np.clip(mid,start+fw/2+.1,end-fw/2-.1));stack['span']=[mid-fw/2-.03,mid+fw/2+.03];stack['height']*=rng.uniform(.94,1.10)
 parts=build_parts(s,g)
 for p in parts:
  if 'cylinder' in p:p['steam_funnel']=True
 holds=[]
 def add(l,u,count):
  if u-l<4:return
  gap=1.35
  if (u-l-gap*(count-1))/count<5:count=1
  avail=u-l-gap*(count-1);ws=[1.] if count==1 else ([.45,.55] if roundnum==1 else rng.choice([[.38,.62],[.5,.5],[.62,.38]]))
  for w in ws:
   e=l+w*avail;ww=min(B*(.85 if branch=='flatiron' else .82),float(np.min(np.interp(np.linspace(l,e,24),xs,width)))-.8)
   if ww>=4:holds.append([float(l),float(e),float(ww)])
   l=e+gap
 add(fore+.4,a-.75,1);add(b+.75,aft-.5,2 if n>=80 and branch!='flatiron' or n>=112 else 1)
 if n>=112 and not(roundnum==2 and j==2):
  hi=np.flatnonzero((xs>aft)&(abs(zs-zs.max())<.03));l=float(xs[hi[0]])+.5 if len(hi) else start;add(l,start-.85,1)
 assert holds and all(e<=p['box'][0] or l>=p['box'][1] for l,e,w in holds for p in parts if 'box' in p)
 r.update(id=f'r{roundnum}-{mode}-{seed}',seed=seed,preview_parts=parts,collier_holds=holds,overlays=dict(hatches=True,gear=True,masts=True),study=dict(branch=branch,mode=mode,bridge_fraction=(a+b)/2/n,mast_height=(7+n*.065)*(.65 if branch=='flatiron' else 1)*factor));return r

def equipment(s,r,parts):
 e=old.equipment(s,r,parts);n=s['length_px'];yc=s['beam']*SCALE/2;rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];base=next(p['box'] for p in parts if p['name']=='bridge-island');aft=next(p['box'] for p in parts if p['name']=='aft-machinery');H=r['study']['mast_height'];x=min(n*.14,base[0]-2);deck=lambda x:float(np.interp(x,xs,zs));z=deck(x);e['mast_lines'].append(([x,yc,z-.08],[x,yc,z+H],1,65));xw=x-1.5;zw=deck(xw);e['gear_solids'].append(deck_gear.rect('anchor-winch',xw-.5,xw+.5,yc-.8,yc+.8,zw-.1,zw+.8))
 if n>=96 and r['study']['branch']!='flatiron' and n-aft[1]>1.6:
  x=(n+aft[1])/2;z=deck(x);e['mast_lines'].append(([x,yc,z-.08],[x,yc,z+H*.40],1,65))
 return e

def run(pair):
 n,rnd=pair;deck_gear.make=equipment;deck_gear.HOLD=[2,3,4,5];h=next(x for x in HULLS if x['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);root=OUT/f'round{rnd}'/str(n);root.mkdir(parents=True,exist_ok=True);rs=[recipe(h,s,n,rnd,j) for j in range(3)];(root/'recipes.json').write_text(json.dumps(rs,indent=2));(root/'hull-identity.json').write_text(json.dumps({'hull_id':h['id'],'mesh_sha256':hashlib.sha256(Path(s['_mesh']).read_bytes()).hexdigest()}));res=task((s,idx,rs,['SW','S'],root/'native'));print(rnd,n,len(res['records']),flush=True)

def sheets(rnd):
 root=OUT/f'round{rnd}';names=('Narrow / tall','Intermediate','Broad / low') if rnd==1 else ('Compact / seed 11','Stepped / seed 42','Long / seed 67')
 for heading in ('SW','S'):
  w=148;hh=66;left=65;top=25;im=Image.new('RGB',(left+w*3,top+hh*6),(213,220,224));d=ImageDraw.Draw(im)
  for j,b in enumerate(names):d.text((left+j*w+7,5),b,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,top+i*hh+14),f'{n}px',fill='black');d.text((5,top+i*hh+29),BR[n],fill='black');rs=json.loads((root/str(n)/'recipes.json').read_text())
   for j,r in enumerate(rs):
    p=root/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=w and a.height<=hh;im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
  im.save(root/f'{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(root/f'{heading}-2x.png')
if __name__=='__main__':
 rnd=int(sys.argv[1]);
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,[(n,rnd) for n in SIZES]))
 sheets(rnd)
