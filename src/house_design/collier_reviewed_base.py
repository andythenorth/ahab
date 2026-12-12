"""Face-local collier markings. No screen-space edits or cargo geometry."""
import numpy as np
from .structure_shader import legacy_or_view_tones, funnel_rail_exclusion
from .decals import paint_faces as native_paint
from . import steam_glazing as sg

def _base_paint(pixels,hits,normals,world,parts,landing,**kw):
    windows=native_paint(pixels,hits,normals,world,parts,landing,**{k:v for k,v in kw.items() if k not in ('lighting_heading',)});x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=legacy_or_view_tones(normals,kw.get('lighting_heading'));rail=np.asarray([8,11,13])
    clear=funnel_rail_exclusion(hits,normals,world,parts,casing=kw.get('funnel_rail_clearance') in ('casing','strict'),strict=kw.get('funnel_rail_clearance')=='strict') if kw.get('funnel_rail_clearance') else np.zeros_like(hits,dtype=bool)
    for i,p in enumerate(parts,1):
        v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof
        if 'cylinder' in p:
            _,_,lo,_,h=p['cylinder'];body=wall&(z<lo+h-min(1.8,h*.23));style=p.get('collier_stack','ochre');colors={'black':[3,4,6],'ochre':[62,63,64],'red':[42,43,44]}[style];pixels[body]=np.asarray(colors)[shade[body]];band=body&(z>lo+h*.54)&(z<lo+h*.68);pixels[band]=np.asarray([10,12,13])[shade[band]];continue
        if not p.get('collier_finish'):continue
        a,b,l,r,z0,z1=p['box'];span=b-a
        if p.get('industrial_stern'):
            pixels[roof]=71 if p['collier_finish']=='deck' else 109
            pixels[wall]=np.asarray([9,11,13])[shade[wall]]
            windows[v]=False
            for sign in (-1,1):
                face=wall&(normals[...,1]*sign>.65)
                safe=inner(face)
                for target in np.arange(a+2.5,b-1.5,4.0):
                    cost=abs(x-target)+2*abs(z-(z0+z1)*.5)
                    eligible=safe&(abs(x-target)<1.65)
                    if not eligible.any():
                        # Low walls may have only one projected row: preserve side-face ownership.
                        pad=np.pad(face,1);along=face&pad[1:-1,:-2]&pad[1:-1,2:]
                        eligible=along&(abs(x-target)<1.65)
                    if not eligible.any():continue
                    rr,cc=np.unravel_index(np.where(eligible,cost,np.inf).argmin(),v.shape)
                    if windows[max(0,rr-1):rr+2,max(0,cc-1):cc+2].any():continue
                    pixels[rr,cc]=16;windows[rr,cc]=True
            continue
        if p['name']=='wheelhouse':
            pixels[wall&~windows]=np.asarray([11,13,14])[shade[wall&~windows]];pixels[windows&v]=2;pixels[roof]=8 if p.get('collier_roof')=='grey' else 42;continue
        side=wall&(abs(normals[...,1])>.76);front=wall&(normals[...,0]<-.76);service=p['name'] in ('aft-machinery','boiler-casing','bridge-island')
        if 'poly' in p:
            poly=np.asarray(p['poly']);half=len(poly)//2;edge=np.minimum(y-np.interp(x,poly[:half,0],poly[:half,1]),np.interp(x,poly[half:,0][::-1],poly[half:,1][::-1])-y)
        else:edge=np.minimum(y-l,r-y)
        inset=.88 if service else .72;inside=roof&(edge>inset)&(x>a+.6)&(x<b-.6);
        inside |= roof & clear
        if service:
            pixels[roof & ~clear]=rail[shade[roof & ~clear]]
        else:
            pixels[roof & ~clear]=13
        colors=[71,72] if p['collier_finish']=='deck' else [109,110];pixels[inside]=np.asarray(colors)[(xx[inside]+yy[inside])%2]
        pixels[wall]=np.asarray([9,11,13])[shade[wall]];windows[wall]=False
        crown=wall&(z>z1-.55)
        pixels[crown]=rail[shade[crown]] if service else 13
        profile=np.asarray(p['collier_profile']);floor=np.interp(x,profile[:,0],profile[:,1]);floor=np.maximum(floor,z0+.08);dz=z-floor;h=z1-floor;avail=wall&(h>2.1)&(dz>.04)&(z<z1-.55)
        door=side&avail&(abs(x-(a+min(1.9,span*.28)))<.95)&(dz<np.minimum(3.4,h-.55));door|=front&avail&(abs(y-(l+r)/2)<.95)&(dz<np.minimum(3.4,h-.55));pixels[door]=3
        bay=np.zeros_like(v)
        if p['collier_style']=='bays' and span>10:
            begin=a+4;end=b-1.5;count=max(1,min(3,int((end-begin)/3.6)));pitch=(end-begin)/count;bay=side&avail&(x>begin)&(x<end)&(abs((x-begin)%pitch-pitch/2)<min(1.25,pitch*.30))&(dz<np.minimum(3.4,h-.55))&~door;pixels[bay]=2
        port=side&avail&sg.row(x,a+3.3,b-1,5.2,1.1,.7)&(abs(dz-np.minimum(h*.65,2.55))<.6)&~door&~bay;pixels[port]=16;windows|=door|bay|port
    return windows

def _foundation_paint(pixels,hits,normals,world,parts,landing,**kw):
 w=_base_paint(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  if p['name']=='wheelhouse' and p.get('inset_glazing'):
   v=hits==i; wall=v&(abs(normals[...,2])<.2);a,b,l,r,z0,z1=p['box'];shade=legacy_or_view_tones(normals,kw.get('lighting_heading'))
   pixels[wall]=np.asarray([11,13,14])[shade[wall]];w[wall]=False
   for axis in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,axis]*sign>.83);pad=np.pad(face,1);inner=face&pad[:-2,1:-1]&pad[2:,1:-1]&pad[1:-1,:-2]&pad[1:-1,2:]
     u=y if axis==0 else x;lo,hi=(l,r) if axis==0 else (a,b)
     # Native face-local bays; enforce a projected one-pixel wall surround.
     panes=inner&sg.row(u,lo,hi,3.1,1.6,1.1)&(abs(z-(z0+z1)/2)<1.30)
     pixels[panes]=np.where(z[panes]>(z0+z1)/2,17,16);w|=panes
   continue
  if not p.get('island_foundation'):continue
  v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof;a,b,l,r,z0,z1=p['box'];poly=np.asarray(p['poly']);half=len(poly)//2
  edge=np.minimum(y-np.interp(x,poly[:half,0],poly[:half,1]),np.interp(x,poly[half:,0][::-1],poly[half:,1][::-1])-y)
  shade=legacy_or_view_tones(normals)
  pixels[wall]=np.asarray([138,139,140])[shade[wall]];pixels[wall&(z>z1-.38)]=141;pixels[roof]=141
  inner=roof&(edge>.68)&(x>a+.55)&(x<b-.55);pixels[inner]=np.asarray([71,72])[(xx[inner]+yy[inner])%2];w[v]=False
 return w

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

def paint_faces(pixels,hits,normals,world,parts,landing,**kw):
 w=_foundation_paint(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);shade=legacy_or_view_tones(normals,kw.get('lighting_heading'))
 for i,p in enumerate(parts,1):
  style=p.get('study_finish');v=hits==i;wall=v&(abs(normals[...,2])<.2)
  if not style or 'box' not in p or p.get('industrial_stern'):continue
  a,b,l,r,z0,z1=p['box']
  if p['name']=='wheelhouse':
   pixels[wall]=np.asarray([11,13,14])[shade[wall]];w[v]=False
   for ax in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,ax]*sign>.83);safe=inner(face);u=y if ax==0 else x;lo,hi=(l,r) if ax==0 else (a,b)
     panes=safe&sg.row(u,lo,hi,3.1,1.65,1.2)&(abs(z-(z0+z1)/2)<1.45)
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
   if style.endswith('2') and (len(path)<3 or (not door and not (style=='projected2' and other_door))):
    continue
   old=w&face;pixels[old]=np.asarray([9,11,13])[shade[old]];w[old]=False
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

