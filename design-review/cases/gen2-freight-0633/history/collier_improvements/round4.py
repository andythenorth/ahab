import copy,json,importlib.util,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.house_design import collier_g2 as C,collier_g2_decals as D
from src.house_design.passenger import graph_from_parts
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import footprint
from src.render_variants import task
P=Path(__file__).resolve().parent;INPUT=P/'inputs'
sp=importlib.util.spec_from_file_location('foundation_ref',INPUT/'foundation_paint.py');ref=importlib.util.module_from_spec(sp);sp.loader.exec_module(ref)
original=D.paint_faces

def inner(face):
 p=np.pad(face,1);return face&p[:-2,1:-1]&p[2:,1:-1]&p[1:-1,:-2]&p[1:-1,2:]

def stair_plan(face,x,z,box,direction):
 rr,cc=np.where(face)
 if len(rr)<9 or np.ptp(cc)<3:return None
 a,b,l,r,z0,z1=box;step=(1 if np.cov(cc,x[face])[0,1]>0 else -1)*direction;choices=[]
 for k in range(2,min(5,int(np.ptp(rr))+2)):
  for row in range(int(rr.min()),int(rr.max())-k+2):
   for col in range(int(cc.min()),int(cc.max())+1):
    path=[(row+j,col+step*j) for j in range(k)];toes=[(i,j+step) for i,j in path];pts=path+toes
    if not all(0<=j<face.shape[1] and face[i,j] for i,j in pts):continue
    if abs(z[path[0]]-z1)>1.65 or abs(z[path[-1]]-z0)>1.65:continue
    doors=[]
    for dc in range(int(cc.min())+1,int(cc.max())):
     rows=np.where(face[:,dc])[0]
     if len(rows)<2:continue
     for dh in (3,2):
      dp=[(int(rows.max())-j,dc) for j in range(dh)]
      if min(i for i,j in dp)<0:continue
      if not all(face[i,j] and face[i,j-1] and face[i,j+1] for i,j in dp):continue
      if any(abs(i-u)<=1 and abs(j-v)<=1 for i,j in dp for u,v in pts):continue
      if z[dp[-1]]>z1-.55:continue
      doors.append((abs(x[dp[0]]-(a+1.6 if direction>0 else b-1.6))-.12*dh,dp))
    door=min(doors,key=lambda v:v[0])[1] if doors else []
    cost=abs(z[path[0]]-z1)+abs(z[path[-1]]-z0)+.20*abs(x[path[-1]]-(b-1.4 if direction>0 else a+1.4))-.18*k+(0 if door else 3.5)
    choices.append((cost,path,toes,door))
 return min(choices,key=lambda v:v[0])[1:] if choices else None

def projected_stair(face,x,z,box,direction,other_door=False):
 """Adapt the same longitudinal stair to a foreshortened visible side face."""
 rr,cc=np.where(face)
 if len(rr)<7 or np.ptp(cc)<2:return None
 a,b,l,r,z0,z1=box;h=z1-z0
 # Fit the local affine face projection from ray hits, not a screen-space bbox.
 mat=np.c_[x[face],z[face],np.ones(len(rr))];coef=np.linalg.lstsq(mat,np.c_[rr,cc],rcond=None)[0]
 if abs(coef[0,0])<.12: return stair_plan(face,x,z,box,direction)
 step=(1 if coef[0,1]>0 else -1)*direction
 tops=list(zip(*np.where(face&(z>z1-1.9))));bottoms=list(zip(*np.where(face&(z<z0+1.9))));choices=[]
 for first in tops:
  for last in bottoms:
   dx=direction*(x[last]-x[first]);dz=z[first]-z[last]
   if not .40*h<dx<1.55*h or dz<.36*h:continue
   dy=last[0]-first[0];dc=last[1]-first[1];k=max(abs(dy),abs(dc))+1
   if k<3 or k>9 or dc*step<1:continue
   path=list(dict.fromkeys(zip(np.rint(np.linspace(first[0],last[0],k)).astype(int),np.rint(np.linspace(first[1],last[1],k)).astype(int))))
   toes=list(dict.fromkeys((i,j+step) for i,j in path if (i,j+step) not in path and 0<=j+step<face.shape[1] and face[i,j+step]));pts=path+toes
   if not all(0<=j<face.shape[1] and face[i,j] for i,j in pts):continue
   doors=[]
   for c in range(int(cc.min())+1,int(cc.max())):
    rows=np.where(face[:,c])[0]
    if len(rows)<2:continue
    for dh in (3,2):
     dp=[(int(rows.max())-j,c) for j in range(dh)]
     if min(i for i,j in dp)<0 or not all(face[i,j] and face[i,j-1] and face[i,j+1] for i,j in dp):continue
     if z[dp[-1]]>z1-.55 or any(abs(i-u)<=1 and abs(j-v)<=1 for i,j in dp for u,v in pts):continue
     doors.append((abs(x[dp[0]]-(a+1.6 if direction>0 else b-1.6))-.12*dh,dp))
   if not doors and not other_door:continue
   door=min(doors,key=lambda v:v[0])[1] if doors else [];cost=abs(z[first]-z1)+abs(z[last]-z0)+.5*abs(dx-dz*.866)+.15*abs(x[last]-(b-1.4 if direction>0 else a+1.4))
   choices.append((cost,path,toes,door))
 return min(choices,key=lambda v:v[0])[1:] if choices else None

def paint(pixels,hits,normals,world,parts,landing,**kw):
 w=original(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  style=p.get('study_finish');v=hits==i;wall=v&(abs(normals[...,2])<.2)
  if not style or 'box' not in p:continue
  a,b,l,r,z0,z1=p['box']
  if p['name']=='wheelhouse':
   pixels[wall]=np.asarray([11,13,14])[shade[wall]];w[v]=False
   for ax in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,ax]*sign>.83);safe=inner(face);u=y if ax==0 else x;lo,hi=(l,r) if ax==0 else (a,b)
     panes=safe&D.sg.row(u,lo,hi,3.1,1.65,1.2)&(abs(z-(z0+z1)/2)<1.45)
     if style in ('contrast2','pale2','projected2'):
      # Reserve projected mullions. Fit one or two rows within each chosen column.
      panes=np.zeros_like(face);band=safe&(abs(z-(z0+z1)/2)<1.45);cols=np.where(band.any(axis=0))[0]
      if len(cols):
       mid=(cols[0]+cols[-1])/2;count=max(1,min(4,(cols[-1]-cols[0]+2)//2));best=None
       for start in cols:
        cs=start+np.arange(count)*2
        if all(c in cols for c in cs):
         cost=abs(cs.mean()-mid)
         if best is None or cost<best[0]:best=(cost,cs)
       if best is None:best=(0,[min(cols,key=lambda c:abs(c-mid))])
       for c in best[1]:
        rows=np.where(band[:,c])[0];r0=min(rows,key=lambda j:abs(z[j,c]-(z0+z1)/2));panes[r0,c]=True
        if z1-z0>=4.1:
         other=[j for j in rows if abs(j-r0)==1]
         if other:panes[min(other,key=lambda j:abs(z[j,c]-(z0+z1)/2)),c]=True
     if not panes.any() and safe.any():
      cost=abs(u-(lo+hi)/2)+abs(z-(z0+z1)/2);rr,cc=np.unravel_index(np.where(safe,cost,np.inf).argmin(),safe.shape);panes[rr,cc]=True
     pixels[panes]=np.where(z[panes]>(z0+z1)/2,19,17);w|=panes;assert not np.any(panes&~safe)
   continue
  if p['name'] not in ('bridge-island','aft-machinery','boiler-casing'):continue
  for sign in (-1,1):
   face=wall&(normals[...,1]*sign>.83);safe=inner(face);glass=face&np.isin(pixels,[16,17,18,19]);bad=glass&~safe;pixels[bad]=np.asarray([9,11,13])[shade[bad]];w[bad]=False
   if p['name']!='bridge-island' or not p.get('stair_dir'):continue
   other_door=bool(np.any(w&wall&~face&np.isin(pixels,[3])))
   stair=projected_stair(face,x,z,p['box'],p['stair_dir'],other_door) if style=='projected2' else stair_plan(face,x,z,p['box'],p['stair_dir'])
   if not stair:continue
   path,toes,door=stair
   if style.endswith('2') and (len(path)<3 or (not door and not (style=='projected2' and other_door))):continue;old=w&face;pixels[old]=np.asarray([9,11,13])[shade[old]];w[old]=False
   for row,col in toes:pixels[row,col]=7 if style.startswith(('contrast','projected')) else 10
   for row,col in path:pixels[row,col]=14 if style.startswith(('contrast','projected')) else 13
   for row,col in door:pixels[row,col]=3;w[row,col]=True
   used=np.zeros_like(face)
   for row,col in path+toes+door:used[row,col]=True
   q=np.pad(used,1);near=np.zeros_like(used)
   for dy in range(3):
    for dx in range(3):near|=q[dy:dy+used.shape[0],dx:dx+used.shape[1]]
   options=safe&~near&(abs(z-(z0+z1)/2)<.8)
   if options.any():
    cost=abs(x-(a+b)/2);rr,cc=np.unravel_index(np.where(options,cost,np.inf).argmin(),face.shape);pixels[rr,cc]=17;w[rr,cc]=True
 return w
D.paint_faces=paint

def lookup(n,seed):
 if seed==42 and n>=96:
  rs=json.loads((INPUT/f'connection-{n}.json').read_text());return next(r for r in rs if r['id']==('raised' if n==112 else 'joined'))
 rs=json.loads((INPUT/f'foundation-{n}.json').read_text());r=next(r for r in rs if r['id']==f'bulker-{seed}-raised-lift');delta=0 if n==80 else 1.85 if n==112 else 1.15
 for p in r['preview_parts']:
  if p['name']=='island-foundation':p['box'][5]+=delta
  elif p['name'] in ('bridge-island','wheelhouse'):p['box'][4]+=delta;p['box'][5]+=delta
 return r

def variant(src,tag,style=None,direction=0,depth=0):
 q=copy.deepcopy(src);q['id']=tag;ps=q['preview_parts'];by={p['name']:p for p in ps};island=by['bridge-island'];wh=by['wheelhouse']
 if depth:
  room=island['box'][1]-wh['box'][1]-.75;wh['box'][1]+=max(0,min(depth,room));assert footprint(island).buffer(.05).covers(footprint(wh))
 if style:
  for p in ps:p['study_finish']=style
  island['stair_dir']=direction
 q['house_graph']=graph_from_parts(q,ps,q['house_graph']['layout']);assert build_resolved_parts(q['house_graph'])==ps
 return q

def run(job):
 rnd,n,seed=job;h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);src=lookup(n,seed)
 tags=[('adaptive','projected2',1,.65)]
 rs=[variant(src,*t) for t in tags];d=P/f'round{rnd}'/f'{n}-{seed}';d.mkdir(parents=True,exist_ok=True)
 for r in rs:C.check(s,r);assert C.holds(s,r)==C.holds(s,rs[0])
 (d/'recipes.json').write_text(json.dumps(rs,indent=2));headings=['SW','S'] if rnd==1 else ['SW','S','NE','N'] if rnd==2 else ['NE','N','SE','E','SW','S','NW','W'];result=task((s,idx,rs,headings,d/'native'));checks=[]
 for hd in headings:
  for r in rs:
   root=d/'native/layers/g2/P-adaptive';p=root/f'{r["id"]}-{n}-{hd}';base=P/'round3'/f'{n}-{seed}'/'native/layers/g2/P-adaptive'/f'control-{n}-{hd}';load=lambda path:np.array(Image.open(path));a=load(p/'hull.png');assert np.array_equal(a,load(base/'hull.png'))
   for layer in ('house','funnel','hatches','gear','masts'):
    b=load(p/(layer+'.png'));a=np.where(b,b,a)
   assert np.array_equal(a,load(d/'native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{hd}.png'));b=load(p/'pixel-hints'/f'{hd}.png');assert np.array_equal(np.where(b,b,a),load(d/'native/sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{hd}.png'))
   checks.append(dict(id=r['id'],heading=hd,foundation_pixels=int(np.sum(load(p/'components.png')==1))))
 (d/'checks.json').write_text(json.dumps(checks,indent=2));print('verified',rnd,n,seed,len(checks),flush=True);return len(checks)

def sheets(rnd,jobs):
 tags=['control','aft','fore'] if rnd==1 else ['control','balanced','pale'] if rnd==2 else ['control','balanced','projected'];labels=['Accepted control','Stair down aft','Stair down forward'] if rnd==1 else ['Matched control','Deeper bridge / contrast','Deeper bridge / pale'] if rnd==2 else ['Accepted control','Round 2 stairs','Projected stairs']
 for hd in ('SW','S'):
  for detail in (False,True):
   w,hh,scale=(35,34,6) if detail else (142,76,3);left,top=25,12;im=Image.new('RGB',((left+w*3)*scale,(top+hh*len(jobs))*scale),(211,218,222));dr=ImageDraw.Draw(im)
   for j,label in enumerate(labels):dr.text(((left+j*w)*scale+5,8),label,fill='black')
   for i,(_,n,seed) in enumerate(jobs):
    d=P/f'round{rnd}'/f'{n}-{seed}'/'native';dr.text((5,(top+i*hh+hh//2)*scale),f'{n}px / {seed}',fill='black');comp=np.array(Image.open(d/'layers/g2/P-adaptive'/f'control-{n}-{hd}'/'components.png'));yy,xx=np.where(np.isin(comp,[1,2,3]));cx=(xx.min()+xx.max())//2;cy=(yy.min()+yy.max())//2
    for j,tag in enumerate(tags):
     a=Image.open(d/'sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA');a=a.crop((cx-w//2,cy-hh//2,cx-w//2+w,cy-hh//2+hh)) if detail else a.crop(a.getbbox());assert a.width<=w and a.height<=hh;a=a.resize((a.width*scale,a.height*scale),Image.Resampling.NEAREST);im.paste(a,((left+j*w)*scale+(w*scale-a.width)//2,(top+i*hh)*scale+(hh*scale-a.height)//2),a)
   im.save(P/f'round{rnd}-{hd}-{"details-6x" if detail else "3x"}.png')
if __name__=='__main__':
 jobs=[(4,n,42) for n in (96,112,128)]
 with ProcessPoolExecutor(max_workers=3) as ex:print('total',sum(ex.map(run,jobs)),flush=True)
 for hd in ('SW','S','N','NE'):
  w,hh,scale=34,30,6;left,top=18,7
  im=Image.new('RGB',((left+w*3)*scale,(top+hh*3)*scale),(211,218,222));dr=ImageDraw.Draw(im)
  for j,label in enumerate(('Accepted control','Round 2','Adaptive staircase')):dr.text(((left+j*w)*scale+4,8),label,fill='black')
  for i,(_,n,seed) in enumerate(jobs):
   d=P/'round3'/f'{n}-{seed}'/'native';dr.text((4,(top+i*hh+hh//2)*scale),f'{n}px',fill='black');comp=np.array(Image.open(d/'layers/g2/P-adaptive'/f'control-{n}-{hd}'/'components.png'));yy,xx=np.where(np.isin(comp,[1,2,3]));cx=(xx.min()+xx.max())//2;cy=(yy.min()+yy.max())//2
   for j,tag in enumerate(('control','balanced','adaptive')):
    root=d if j<2 else P/'round4'/f'{n}-{seed}'/'native';a=Image.open(root/'sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA').crop((cx-w//2,cy-hh//2,cx-w//2+w,cy-hh//2+hh));a=a.resize((a.width*scale,a.height*scale),Image.Resampling.NEAREST);im.paste(a,((left+j*w)*scale,(top+i*hh)*scale),a)
  im.save(P/f'round4-{hd}-details-6x.png')
