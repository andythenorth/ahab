"""Reviewed Gen 2 collier face-local finish, extracted from R3–R16.
All decals use ray-hit ownership. No study workspace dependencies.
"""
from .navigation_lights import housed_centres, paint_lamp
from ..composition.decals import paint_access as stamp_access
import itertools
from src.house_design.material_profiles import HOUSE_FINISHES
import numpy as np
from ..composition.decals import paint_window, paint_projected_rectangle, paint_glazing as shade_glazing
from .aperture_layout import clearance8
from .. import pixel_hints as PH
from .. import pixel_hints as ph
from .structure_shader import legacy_or_view_tones
from .collier_reviewed_base import paint_faces as legacy
from .companionways import projected_stair
from .aperture_layout import panes, native_group
def paint_bridge(pixels,hits,normals,world,parts,landing,**kw):
    win=legacy(pixels,hits,normals,world,parts,landing,**kw)
    x,y,z=world.transpose(2,0,1); yy,xx=np.indices(hits.shape); par=(xx+yy)%2
    shade=legacy_or_view_tones(normals,kw.get('lighting_heading')); names={p['name']:(i,p) for i,p in enumerate(parts,1)}
    if not any(p.get('r3') for p in parts):return win
    active='crown-bridge' if 'crown-bridge' in names else 'wheelhouse'
    for i,p in enumerate(parts,1):
        if 'box' not in p:continue
        name=p['name']; a,b,l,r,z0,z1=p['box'];v=hits==i; roof=v&(normals[...,2]>.88); wall=v&(abs(normals[...,2])<.25)
        finish=p.get('r3')
        if not finish:continue
        # Deliberately no painted perimeter rail. Wing is a physical deck slab.
        if name=='aft-machinery':
            if finish=='grey':pixels[roof]=8
            elif finish=='split':pixels[roof]=np.where(x[roof]<a+(b-a)*.70,8,71)
            elif finish=='red':pixels[roof]=42
            else:pixels[roof]=71
        elif name=='boiler-casing':pixels[roof]=6 if finish!='brown' else 71
        elif name=='bridge-island':pixels[roof]=8 if finish!='brown' else 71
        elif name=='bridge-wing':
            pixels[roof]=8;pixels[wall]=np.array([9,11,13])[shade[wall]];win[v]=False
        elif name in ('wheelhouse','crown-bridge'):
            pixels[roof]=6 if finish!='red' else 42
            pixels[wall]=np.array([9,12,14])[shade[wall]];win[v]=False
            for ax in (0,1):
                for sign in (-1,1):
                    if ax==0 and sign>0:continue
                    face=wall&(normals[...,ax]*sign>.83);u=y if ax==0 else x;lo,hi=(l,r) if ax==0 else (a,b)
                    if not face.any():continue
                    usable=face&(u>lo+.65)&(u<hi-.65)&(z>z0+.40)&(z<z1-.48)
                    # Reserve a one-pixel surround from face ownership, including roof and corners.
                    
                    if p.get('r9_door') and ax==1:usable &= abs(x-(a+(b-a)*p.get('r9_door_fraction',.83)))>1.9
                    safe=usable.copy()
                    for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):safe &= ph._shift(face,dy,dx)
                    isbridge=name==active; pitch=3.15 if isbridge else 4.5
                    count=max(1,int((hi-lo-1.5)/pitch)); stations=(lo+hi)/2+(np.arange(count)-(count-1)/2)*pitch
                    dims=[(2,2),(2,1),(1,2),(1,1)] if isbridge else [(1,1)]
                    best=(-1e9,[])
                    for w,h in dims:
                        target=z0+(z1-z0)*.56+.3*(h-1)
                        fitted=native_group(safe,u,stations,w,h,tolerance=1.7,cost=lambda t:(u-t)**2+1.5*(z-target)**2)
                        placed=[];costsum=0.
                        for row,col,ww,hh,cost in fitted:
                            placed.append((row,col,ww,hh));costsum+=cost
                        score=3*len(placed)+sum(w*h for _,_,w,h in placed)-.3*costsum
                        if score>best[0]:best=(score,placed)
                    for row,col,w,h in best[1]:
                        assert safe[row:row+h,col:col+w].all()
                        paint_window(pixels,row,col,w,h,face=safe,normals=normals,heading=kw.get("decal_heading"))
                        win[row:row+h,col:col+w]=True
    # R107-style lights: actual wing or lower-house side wall, never bridge glazing.
    if kw.get('navigation') is not None:return win
    blocked=clearance8(win)
    for sign in (-1,1):
        order=(('bridge-wing-port' if sign<0 else 'bridge-wing-starboard'),)
        for name in order:
            if name not in names:continue
            i,p=names[name];a,b,l,r,z0,z1=p['box'];targetx=a+1.2;targetz=(z0+z1)/2 if name=='bridge-wing' else z1-.75
            owner=(hits==i)&(normals[...,1]*sign>.83)&(abs(normals[...,2])<.25)&~blocked; avail=housed_centres(owner)&(x>a+.45)&(x<b-.5)&(abs(x-targetx)<2.9)&(abs(z-targetz)<.85)
            if not avail.any():continue
            cost=(x-targetx)**2+2*(z-targetz)**2;row,col=np.unravel_index(np.where(avail,cost,np.inf).argmin(),cost.shape)
            win|=paint_lamp(pixels,int(row),int(col),183 if sign<0 else 94,owner);break
    return win

def paint_access(pix,hits,norm,world,parts,landing,**kw):
 if not any(p.get('r9_door') for p in parts):return paint_bridge(pix,hits,norm,world,parts,landing,**kw)
 w=paint_bridge(pix,hits,norm,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(norm[...,2]>.88);a,b,l,u,z0,z1=p.get('box',[0]*6)
  if p.get('r9_deck'):pix[roof]=71
  if p.get('r9_access'):
   wall=v&(abs(norm[...,1])>.83)&(abs(norm[...,2])<.25)
   # Recessed wall doors/portholes, only on the physical accommodation wall.
   access=wall&(abs(x-(a+(b-a)*.72))<.8)&(z>z0+.12)&(z<z1-.55)
   port=wall&(abs(x-(a+(b-a)*.30))<.65)&(abs(z-(z0+z1)*.5)<.65)
   stamp_access(pix,access);shade_glazing(pix,port,norm,heading=kw.get("decal_heading"));w[access|port]=True
  if not p.get('r9_door'):continue
  # World-local roof edge and centre tones, no checkerboard or painted wall band.
  edge=np.minimum.reduce([x-a,b-x,y-l,u-y]); far=(y>(l+u)/2); ramp=(5,7,8) if p['r9_roof']=='grey' else (40,42,43)
  pix[roof]=ramp[1];pix[roof&far]=ramp[2];pix[roof&(edge<.85)]=ramp[0]
  for sign in (-1,1):
   face=v&(norm[...,1]*sign>.83)&(abs(norm[...,2])<.25)
   # physical aft access bay, clipping only by native visibility and adjacent face ownership
   safe=face&PH._shift(face,0,1)&PH._shift(face,0,-1)&~w
   sel=safe&(abs(x-(a+(b-a)*p.get('r9_door_fraction',.83)))<.80)&(z>=z0+.12)&(z<z0+3.5)&(z<z1-.65)
   glass=w&v&np.isin(pix,[16,17,18,19]);sel &= ~PH._near4(glass)
   stamp_access(pix,sel);w[sel]=True
 return w

def paint_compact(pix,hits,norm,world,parts,landing,**kw):
 w=paint_access(pix,hits,norm,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'))
 cab=next(p for p in parts if p['name']=='wheelhouse');ci=parts.index(cab)+1
 if cab.get('r11_glazing')=='compact':
  a,b,l,u,z0,z1=cab['box'];v=hits==ci;wall=v&(abs(norm[...,2])<.25);glass=wall&w&np.isin(pix,[16,17,18,19]);pix[glass]=np.array([9,12,14])[tone[glass]];w[glass]=False
  for axis,sign in ((0,-1),(1,-1),(1,1)):
   face=wall&(norm[...,axis]*sign>.83);coord=y if axis==0 else x;lo,hi=(l,u) if axis==0 else (a,b);occupied=w.copy()
   if axis==1:occupied|=face&(abs(x-(a+(b-a)*cab.get('r9_door_fraction',.83)))<1.2)&(z<z0+3.8)
   occupied|=PH._near4(occupied)
   for rr,cc,ww,hh,_ in panes(face,coord,z,lo,hi,z0+.65,z1-.35,True,occupied,refined=True):
    paint_window(pix,rr,cc,ww,hh,face=face,normals=norm,heading=kw.get("decal_heading"))
    w[rr:rr+hh,cc:cc+ww]=True
 stair=[(i,p) for i,p in enumerate(parts,1) if p.get('r11_stair')]
 if stair:
  end,floor,top,start,stop=stair[0][1]['r11_stair'];rise=top-floor
  face=np.isin(hits,[i for i,p in stair])&(norm[...,0]>.85)&(abs(norm[...,2])<.25)&(abs(x-end)<.08)
  t=np.clip((z-floor)/rise,0,1);target=stop+(start-stop)*t;dist=y-target
  rail=face&(z>=floor-.02)&(z<=top+.04)&(abs(dist)<.65);tread=face&(z>=floor-.02)&(z<=top+.04)&(dist>=.65)&(dist<1.55)
  pix[tread]=7;pix[rail]=14;w[rail|tread]=True
  support=face&~rail&~tread&~PH._near4(rail|tread);door=support&(abs(y-13.1)<.82)&(z>=floor+.15)&(z<min(floor+3.25,top-.65));stamp_access(pix,door);w[door]=True
 return w

def paint_glazing(pix,hits,norm,world,parts,landing,**kw):
 w=paint_compact(pix,hits,norm,world,parts,landing,**kw);cab=next(p for p in parts if p['name']=='wheelhouse');n=cab.get('r12_panes');
 if not n:return w
 x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'));a,b,l,u,z0,z1=cab['box'];cy=(l+u)/2;v=hits==parts.index(cab)+1;wall=v&(abs(norm[...,2])<.25)
 # Face-local window band, symmetric mullions; unchanged roof shader and side door.
 for sign in (-1,1):
  face=wall&(norm[...,0]*sign>.85);pix[face]=np.array([9,12,14])[tone[face]];w[face]=False
  if sign<0:
   left,right=l+.55,u-.55;count=n;lower=z0+.80;upper=z1-.65;bar=.85
  else:
   left,right=l+1.75,u-1.75;count=2;lower=z0+(z1-z0)*.40;upper=z1-.85;bar=1.35
  glass=face&(y>=left)&(y<=right)&(z>=lower)&(z<=upper)
  for k in range(1,count):glass &= abs(y-(left+(right-left)*k/count))>bar/2
  shade_glazing(pix,glass,norm,heading=kw.get("decal_heading"),highlight=z>(lower+upper)/2);w[glass]=True
 if cab.get('r12_side'):
  # A single world-height glazing band with reserved access bay; no staggered individual targets.
  doorx=a+(b-a)*cab.get('r9_door_fraction',.83)
  for sign in (-1,1):
   face=wall&(norm[...,1]*sign>.85);door=face&w&np.isin(pix,[70,71]);old=face&w&np.isin(pix,[16,17,18,19]);pix[old]=np.array([9,12,14])[tone[old]];w[old]=False
   lower=z1-2.65;upper=z1-.65;safe=face&(z>=lower)&(z<=upper)&(x>=a+.60)&(x<=b-.60)&(abs(x-doorx)>1.15)&~door&~PH._near4(door)
   # Split the forward span in two only where the door lies aft; central door separates the two bays.
   if cab.get('r9_door_fraction',.83)>.7:
    mid=(a+.60+doorx-1.15)/2;safe &= abs(x-mid)>.48
   shade_glazing(pix,safe,norm,heading=kw.get("decal_heading"),highlight=z>(lower+upper)/2);w[safe]=True
 # Symmetric rear-wall access. Both flights rise outward to the side decks.
 stair=[(i,p) for i,p in enumerate(parts,1) if 'r12_stair' in p]
 end,floor,zt,_,_=stair[0][1]['r12_stair'];rise=zt-floor;face=np.isin(hits,[i for i,p in stair])&(norm[...,0]>.85)&(abs(norm[...,2])<.25)&(abs(x-end)<.08)
 t=np.clip((z-floor)/rise,0,1);target=1.85+rise*.866*t;dist=abs(y-cy)-target
 rail=face&(z>=floor-.02)&(z<=zt+.04)&(abs(dist)<.60);tread=face&(z>=floor-.02)&(z<=zt+.04)&(dist>=.60)&(dist<1.45)
 pix[tread]=7;pix[rail]=14;w[rail|tread]=True
 door=face&~rail&~tread&~PH._near4(rail|tread)&(abs(y-cy)<.82)&(z>=floor+.15)&(z<min(floor+3.25,zt-.65));stamp_access(pix,door);w[door]=True
 return w

def paint_glazing_no_stair(pix,hits,norm,world,parts,landing,**kw):
 w=paint_compact(pix,hits,norm,world,parts,landing,**kw);cab=next(p for p in parts if p['name']=='wheelhouse');n=cab.get('r12_panes');
 if not n:return w
 x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'));a,b,l,u,z0,z1=cab['box'];cy=(l+u)/2;v=hits==parts.index(cab)+1;wall=v&(abs(norm[...,2])<.25)
 # Face-local window band, symmetric mullions; unchanged roof shader and side door.
 for sign in (-1,1):
  face=wall&(norm[...,0]*sign>.85);pix[face]=np.array([9,12,14])[tone[face]];w[face]=False
  if sign<0:
   left,right=l+.55,u-.55;count=n;lower=z0+.80;upper=z1-.65;bar=.85
  else:
   left,right=l+1.75,u-1.75;count=2;lower=z0+(z1-z0)*.40;upper=z1-.85;bar=1.35
  glass=face&(y>=left)&(y<=right)&(z>=lower)&(z<=upper)
  for k in range(1,count):glass &= abs(y-(left+(right-left)*k/count))>bar/2
  shade_glazing(pix,glass,norm,heading=kw.get("decal_heading"),highlight=z>(lower+upper)/2);w[glass]=True
 if cab.get('r12_side'):
  # A single world-height glazing band with reserved access bay; no staggered individual targets.
  doorx=a+(b-a)*cab.get('r9_door_fraction',.83)
  for sign in (-1,1):
   face=wall&(norm[...,1]*sign>.85);door=face&w&np.isin(pix,[70,71]);old=face&w&np.isin(pix,[16,17,18,19]);pix[old]=np.array([9,12,14])[tone[old]];w[old]=False
   lower=z1-2.65;upper=z1-.65;safe=face&(z>=lower)&(z<=upper)&(x>=a+.60)&(x<=b-.60)&(abs(x-doorx)>1.15)&~door&~PH._near4(door)
   # Split the forward span in two only where the door lies aft; central door separates the two bays.
   if cab.get('r9_door_fraction',.83)>.7:
    mid=(a+.60+doorx-1.15)/2;safe &= abs(x-mid)>.48
   shade_glazing(pix,safe,norm,heading=kw.get("decal_heading"),highlight=z>(lower+upper)/2);w[safe]=True

 return w

def paint_architecture(pix,hits,norm,world,parts,landing,**kw):
 if not any(p.get('r13_service') or p.get('r13_stair') for p in parts):return paint_glazing(pix,hits,norm,world,parts,landing,**kw)
 w=paint_glazing_no_stair(pix,hits,norm,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'))
 for i,p in enumerate(parts,1):
  if not p.get('r13_service'):continue
  a,b,l,u,z0,z1=p['box'];v=hits==i;wall=v&(abs(norm[...,2])<.25);roof=v&(norm[...,2]>.88);pix[wall]=np.array([9,11,13])[tone[wall]];w[wall]=False
  ramp=(40,42,43) if p.get('r13_roof')=='red' else (5,7,8);edge=np.minimum.reduce([x-a,b-x,y-l,u-y]);pix[roof]=ramp[1];pix[roof&(y>(l+u)/2)]=ramp[2];pix[roof&(edge<.85)]=ramp[0]
  for ax,sign in ((0,1),(0,-1),(1,-1),(1,1)):
   face=wall&(norm[...,ax]*sign>.83);coord=y if ax==0 else x;low,high=(l,u) if ax==0 else (a,b);safe=face&(coord>low+.65)&(coord<high-.65)
   if high-low>3:
    for t in (low+high)/2+(np.arange(max(1,int((high-low-1.3)/3.7)))-(max(1,int((high-low-1.3)/3.7))-1)/2)*3.7:
     ok=safe&(abs(coord-t)<.65)&(abs(z-(z0+z1)/2)<.70);shade_glazing(pix,ok,norm,heading=kw.get("decal_heading"));w[ok]=True
   if p['name']=='service-stack-lower' and ax==0 and sign==1:
    door=safe&(abs(y-(l+u)/2)<.85)&(z>z0+.05)&(z<min(z0+3.4,z1-.5));stamp_access(pix,door);w[door]=True
 stairs=[(i,p) for i,p in enumerate(parts,1) if p.get('r13_stair')]
 if stairs:
  box=stairs[0][1]['r13_stair'];a,b,l,u,z0,z1=box
  for sign in (-1,1):
   face=np.isin(hits,[i for i,p in stairs])&(norm[...,1]*sign>.83)&(abs(norm[...,2])<.25)&(z>=z0-.03)
   # Broadside: allow the existing 45-degree stair idiom to span a taller wall.
   rr,cc=np.where(face);result=None
   if len(rr)>=7:
    mat=np.c_[x[face],z[face],np.ones(len(rr))];coef=np.linalg.lstsq(mat,np.c_[rr,cc],rcond=None)[0]
    if abs(coef[0,0])<.12:
     step=1 if np.cov(cc,x[face])[0,1]>0 else -1;choices=[]
     for r0,c0 in zip(rr,cc):
      if abs(z[r0,c0]-z1)>1.75 or x[r0,c0]>a+3.1:continue
      for n in range(3,10):
       path=[(r0+j,c0+step*j) for j in range(n)];toes=[(i,j+step) for i,j in path]
       if not all(0<=i<face.shape[0] and 0<=j<face.shape[1] and face[i,j] for i,j in path+toes):continue
       if abs(z[path[-1]]-z0)>1.6:continue
       score=abs(z[path[0]]-z1)+abs(z[path[-1]]-z0)+.25*abs(x[path[0]]-a-1.8)
       choices.append((score,path,toes,[]))
     if choices:result=min(choices,key=lambda v:v[0])[1:]
    else:result=projected_stair(face,x,z,box,1,True)
   if result:
    path,toes,door=result
    if len(path)>=3:
     used=np.zeros_like(face)
     for rr,cc in path+toes:used[rr,cc]=True
     clear=face&PH._near4(used)&w;pix[clear]=np.array([9,11,13])[tone[clear]];w[clear]=False
     for rr,cc in path:pix[rr,cc]=14;w[rr,cc]=True
     for rr,cc in toes:pix[rr,cc]=7;w[rr,cc]=True
     for rr,cc in door:pix[rr,cc]=3;w[rr,cc]=True
 return w

def front_panes(face,y,z,box,count):
 a,b,l,u,z0,z1=box; h=z1-z0
 safe=face.copy()
 for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):safe &= PH._shift(face,dy,dx)
 targets=l+(u-l)*(np.arange(count)+.5)/count
 best=None
 for ww,hh in ((2,2),(1,2),(2,1),(1,1)):
  free=safe.copy();placed=[];costsum=0.
  for t in targets:
   candidates=[]
   for rr,cc in zip(*np.where(free)):
    if rr+hh>face.shape[0] or cc+ww>face.shape[1] or not free[rr:rr+hh,cc:cc+ww].all():continue
    cy=y[rr:rr+hh,cc:cc+ww].mean();cz=z[rr:rr+hh,cc:cc+ww].mean()
    if abs(cy-t)>(u-l)/count*.6:continue
    cost=(cy-t)**2+1.3*(cz-(z0+.56*h))**2
    candidates.append((cost,int(rr),int(cc)))
   if not candidates:continue
   cost,rr,cc=min(candidates);placed.append((rr,cc,ww,hh));costsum+=cost
   free[max(0,rr-1):rr+hh+1,max(0,cc-1):cc+ww+1]=False
  score=len(placed)*8+len(placed)*ww*hh*1.1+len(placed)*hh*.7-.38*costsum
  if best is None or score>best[0]:best=(score,placed)
 return best[1] if best else []

def paint_timber(pix,hits,norm,world,parts,landing,**kw):
 w=paint_architecture(pix,hits,norm,world,parts,landing,**kw);cab=next(p for p in parts if p['name']=='wheelhouse');mode=cab.get('r15_finish');count=cab.get('r15_front')
 if not mode:return w
 x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'));a,b,l,u,z0,z1=cab['box'];v=hits==parts.index(cab)+1;wall=v&(abs(norm[...,2])<.25);roof=v&(norm[...,2]>.88)
 ramp=HOUSE_FINISHES[mode];glass=wall&w&np.isin(pix,[16,17,18,19]);door=wall&w&np.isin(pix,[70,71]);body=wall&~glass&~door;pix[body]=np.array(ramp)[tone[body]]
 if mode!='white':
  edge=np.minimum.reduce([x-a,b-x,y-l,u-y]);rr=(105,107,109) if mode=='ochre' else (107,109,111);pix[roof]=rr[1];pix[roof&(y>(l+u)/2)]=rr[2];pix[roof&(edge<.85)]=rr[0]
 if count:
  face=wall&(norm[...,0]<-.85);pix[face]=np.array(ramp)[tone[face]];w[face]=False
  pp=front_panes(face,y,z,cab['box'],count)
  for row,col,ww,hh in pp:
   paint_projected_rectangle(pix,row,col,ww,hh,face=face,normals=norm,heading=kw.get("decal_heading"))
   w[row:row+hh,col:col+ww]=True
 return w

def broad(face,y,z,box,count):
 a,b,l,u,z0,z1=box;h=z1-z0;safe=face.copy()
 for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):safe &= PH._shift(face,dy,dx)
 targets=l+(u-l)*(np.arange(count)+.5)/count
 # Pick native rectangle candidates; preserve a one-pixel mullion, symmetrical pane widths and common world height.
 if count==3: patterns=[(3,2,3),(2,3,2),(2,2,2),(1,2,1),(1,1,1)]
 else: patterns=[(4,4),(3,3),(2,2),(1,1)]
 best=None
 for widths in patterns:
  for hh in (2,1):
   groups=[]
   for t,ww in zip(targets,widths):
    choices=[]
    for rr,cc in zip(*np.where(safe)):
     if rr+hh>face.shape[0] or cc+ww>face.shape[1] or not safe[rr:rr+hh,cc:cc+ww].all():continue
     cy=y[rr:rr+hh,cc:cc+ww].mean();cz=z[rr:rr+hh,cc:cc+ww].mean();cost=(cy-t)**2+1.8*(cz-(z0+.56*h))**2
     if abs(cy-t)>(u-l)/count*.64:continue
     choices.append((cost,int(rr),int(cc),ww,hh,float(cy),float(cz)))
    groups.append(sorted(choices)[:12])
   if not all(groups):continue
   for comb in itertools.product(*groups):
    # pane separation in the native raster, no overlaps or touching edges
    if any(not (p[2]+p[3]<q[2] or q[2]+q[3]<p[2]) for p,q in itertools.combinations(comb,2)):continue
    area=sum(p[3]*p[4] for p in comb);cost=sum(p[0] for p in comb)+2*np.var([p[6] for p in comb]);score=area*3-.6*cost
    if best is None or score>best[0]:best=(score,[(p[1],p[2],p[3],p[4]) for p in comb])
 return best[1] if best else front_panes(face,y,z,box,count)

def paint_wide(pix,hits,norm,world,parts,landing,**kw):
 w=paint_timber(pix,hits,norm,world,parts,landing,**kw);cab=next(p for p in parts if p['name']=='wheelhouse');lab=cab.get('r15_id','');mode=cab.get('r15_finish');
 if not lab.startswith('D'):return w
 x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'));a,b,l,u,z0,z1=cab['box'];v=hits==parts.index(cab)+1;wall=v&(abs(norm[...,2])<.25);roof=v&(norm[...,2]>.88)
 ramp=HOUSE_FINISHES[mode];face=wall&(norm[...,0]<-.85);pix[face]=np.array(ramp)[tone[face]];w[face]=False
 pp=broad(face,y,z,cab['box'],cab['r15_front'])
 for row,col,ww,hh in pp:
  paint_projected_rectangle(pix,row,col,ww,hh,face=face,normals=norm,heading=kw.get("decal_heading"))
  w[row:row+hh,col:col+ww]=True
 edge=np.minimum.reduce([x-a,b-x,y-l,u-y]);rr=(5,7,8) if 'grey' in lab else (40,42,43);pix[roof]=rr[1];pix[roof&(y>(l+u)/2)]=rr[2];pix[roof&(edge<.85)]=rr[0]
 return w

def shallow(face,y,z,box,count):
 a,b,l,u,z0,z1=box;safe=face&PH._shift(face,0,-1)&PH._shift(face,0,1)&(z>z0+.22)&(z<z1-.48);targets=l+(u-l)*(np.arange(count)+.5)/count;best=None
 patterns=[(3,3),(2,2),(1,1)] if count==2 else [(3,2,3),(2,2,2),(1,1,1)]
 for widths in patterns:
  for ht in (2,1):
   groups=[]
   for t,wd in zip(targets,widths):
    choices=[]
    for rr,cc in zip(*np.where(safe)):
     if not safe[rr:rr+ht,cc:cc+wd].shape==(ht,wd) or not safe[rr:rr+ht,cc:cc+wd].all():continue
     yy=y[rr:rr+ht,cc:cc+wd].mean();zz=z[rr:rr+ht,cc:cc+wd].mean();cost=(yy-t)**2+1.6*(zz-(z0+.57*(z1-z0)))**2
     if abs(yy-t)<(u-l)/count*.55:choices.append((cost,int(rr),int(cc),wd,ht,float(zz)))
    groups.append(sorted(choices)[:10])
   if not all(groups):continue
   for comb in itertools.product(*groups):
    if any(not(p[2]+p[3]<q[2] or q[2]+q[3]<p[2]) for p,q in itertools.combinations(comb,2)):continue
    score=sum(q[3]*q[4] for q in comb)*4-sum(q[0] for q in comb)*.65-4*np.var([q[5] for q in comb])
    if best is None or score>best[0]:best=(score,comb)
 return [p[1:5] for p in best[1]] if best else broad(face,y,z,box,count)

def _paint_faces_r22(pix,hits,norm,world,parts,landing,**kw):
 cab=next(p for p in parts if p['name']=='wheelhouse');mode=cab.get('r16_refine');micro=cab.get('r16_micro');
 w=(paint_access if micro=='wing' else legacy if micro else paint_wide)(pix,hits,norm,world,parts,landing,**kw)
 if not mode:return w
 x,y,z=world.transpose(2,0,1);a,b,l,u,z0,z1=cab['box'];v=hits==parts.index(cab)+1;wall=v&(abs(norm[...,2])<.25);roof=v&(norm[...,2]>.88);tone=legacy_or_view_tones(norm,kw.get('lighting_heading'));ramp=np.array(HOUSE_FINISHES[cab['r15_finish']]);door=wall&w&np.isin(pix,[70,71]);glass=wall&w&np.isin(pix,[16,17,18,19]);pix[wall&~glass&~door]=ramp[tone[wall&~glass&~door]]
 edge=np.minimum.reduce([x-a,b-x,y-l,u-y]);rr=(5,7,8) if cab.get('r9_roof')=='grey' else (40,42,43);pix[roof]=rr[1];pix[roof&(y>(l+u)/2)]=rr[2];pix[roof&(edge<.85)]=rr[0]
 for sign in (-1,1):
  face=wall&(norm[...,0]*sign>.85);pix[face]=ramp[tone[face]];w[face]=False
  for row,col,ww,hh in shallow(face,y,z,cab['box'],cab['r15_front'] if sign<0 else 2):
   paint_projected_rectangle(pix,row,col,ww,hh,face=face,normals=norm,heading=kw.get("decal_heading"))
   w[row:row+hh,col:col+ww]=True
 if mode=='barge' or micro:
  for sign in (-1,1):
   face=wall&(norm[...,1]*sign>.85);old=face&w&~door;pix[old]=ramp[tone[old]];w[old]=False
   if micro and not (door&face).any():
    safe=face&PH._shift(face,0,-1)&PH._shift(face,0,1)&(abs(x-(a+(b-a)*.79))<.9)&(z>z0+.10)&(z<z1-.65);pix[safe]=70;w[safe]=True;door|=safe
   occ=w.copy()|PH._near4(door)
   for row,col,ww,hh,_ in panes(face,x,z,a,b,z0+.28,z1-.3,True,occ,refined=True):
    paint_projected_rectangle(pix,row,col,ww,hh,face=face,normals=norm,heading=kw.get("decal_heading"))
    w[row:row+hh,col:col+ww]=True
 return w


def paint_faces(pix,hits,norm,world,parts,landing,**kw):
 w=_paint_faces_r22(pix,hits,norm,world,parts,landing,**kw)
 from .collier_r23 import roof_paint
 roof_paint(pix,hits,norm,world,parts)
 from .collier_r25 import paint
 paint(pix,hits,norm,world,parts,kw.get("lighting_heading"))
 from .collier_r26 import paint as paint_r26
 paint_r26(pix,hits,norm,world,parts,w,kw.get("lighting_heading"))
 if kw.get('navigation') is None:paint_lower_navigation(pix,hits,norm,world,parts,w)
 roof,rim=paint_open_bridge_deck(pix,hits,norm,world,parts,w,kw.get("lighting_heading"))
 if kw.get('navigation') is not None and 'capture_protected' in kw['navigation']:
  kw['navigation']['capture_protected'][:]=w|rim
 return w


def paint_lower_navigation(pix,hits,norm,world,parts,windows):
    """Wingless composition uses the lower storey, never wheelhouse glazing."""
    if any(p['name'].startswith('bridge-wing-') for p in parts):return {}
    for i,p in enumerate(parts,1):
        if p['name']!='bridge-island' or p.get('light_mount')!='lower-house':continue
        from .navigation_lights import running_lights
        result=running_lights(p,i,
            (hits,norm,world,hits!=0),pix,windows,mount='upper-storey')
        for placement in result.values():
            windows[tuple(placement['light'])]=True
            for back in placement.get('backings',[]):windows[tuple(back)]=True
        return result
    return {}


def paint_open_bridge_deck(pix,hits,norm,world,parts,windows,heading=None):
    """Finish the storey's visible deck, not the intrinsic wheelhouse.

    New experimental recipes opt in; old saved graphs retain their original paint.
    On winged bridges only the unpanelled aft span receives this finish.
    Real rail hits remain untouched, and apertures/stairs/lights are protected.
    """
    from ..composition import materials, bridge_wings
    from .rail_ownership import exposed_deck_wall_rim
    for i,p in enumerate(parts,1):
        if p['name']!='bridge-island' or not p.get('open_bridge_deck'):continue
        roof=(hits==i)&(norm[...,2]>.88)&~windows
        wings=[q for q in parts if q['name'].startswith('bridge-wing-')]
        if wings:
            roof &= world[...,0]>=max(q['box'][1] for q in wings)-1e-8
        # Fore panels retain their historical names, but are solid wing walls.
        rails=[(j,q) for j,q in enumerate(parts,1) if q['name'].startswith('deck-rail-')
               and q['box'][5]<=p['box'][5]+bridge_wings.OPEN_RAIL_HEIGHT+1e-8]
        materials.get('deck.brown' if p.get('r3')=='brown' else 'deck.neutral').apply(pix,roof)
        rim=exposed_deck_wall_rim(hits,norm,world,i,p,rails,windows)
        tones=legacy_or_view_tones(norm,heading)
        ramp=materials.get("house.white").palette
        pix[rim]=np.asarray([ramp[0],ramp[-1],ramp[-1]])[tones[rim]]
        for j,q in rails:
            rail=(hits==j)&~windows
            pix[rail]=np.asarray([ramp[0],ramp[-1],ramp[-1]])[tones[rail]]
        return roof,rim
    return np.zeros_like(windows),np.zeros_like(windows)
