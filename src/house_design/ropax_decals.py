"""Surface-native RoPax glazing, rail ownership, roof and funnel hint shaders."""
import math
import numpy as np
from shapely.geometry import Polygon, box
from ..render_variants import rect, mesh
from . import decals as dec, ropax_surfaces as r
from .steam_glazing import row
from .ropax import basic_paint
from .navigation_lights import face_mask, running_lights
Q=math.sqrt(.75)
ROOFS={'tan':(109,110),'gcv':(71,72),'neutral':(8,9)}
RAMP={'grey':[(4,5),(5,6),(7,8),(8,9)],'green':[(96,97),(97,98),(98,99),(99,100)]}
MODES={'independent':None,'coplanar':(.001,.001),'subpixel':(.80,.12)}

def base_hullpaint(ds,val,mode,rails):
 cfg=val['config'];p=r.apply(ds,val['minor'],val['major']);ids=ds['ids'];x,y,z=ds['loc'].transpose(2,0,1);par=np.indices(ids.shape).sum(0)%2;rr=ids==6
 k=np.minimum(3,np.floor(np.clip((x-cfg['START']*cfg['N'])/(11*cfg['N']/128),0,1)*4).astype(int));p[rr]=np.array(RAMP[mode],np.uint8)[k[rr],par[rr]];p[ids==7]=137;p[ids==8]=142
 if rails:
  p[ids==5]=13;fore=(ids==2)&(z<cfg['TOP']-.3)&(x<cfg['FORE']*cfg['N']+.05);p[fore]=np.array([8,9] if rails=='neutral' else [109,110],np.uint8)[par[fore]];p[(ids==4)&(x<cfg['FORE']*cfg['N']+.05)]=11
 assert np.array_equal(p[ids==1],r.apply(ds,val['minor'],val['major'])[ids==1]);assert np.array_equal(p!=0,ids!=0)
 return p

def hullpaint(ds,val,ramp,deck):
 p=base_hullpaint(ds,val,ramp,'neutral');ids=ds['ids'];x,y,z=ds['loc'].transpose(2,0,1);cfg=val['config'];par=np.indices(ids.shape).sum(0)%2;fore=(ids==2)&(z<cfg['TOP']-.3)&(x<cfg['FORE']*cfg['N']+.05);p[fore]=np.array(ROOFS[deck],np.uint8)[par[fore]]
 if ramp.startswith('green'):assert set(np.unique(p[ids==6])).issubset(set(range(96,104)))
 return p

def available(p):
 rings=np.array(p['sweep']);return max(rings[0,:,0].min(),rings[-1,:,0].min())+.85,min(rings[0,:,0].max(),rings[-1,:,0].max())-.85

def door_bay(p,door,sign,ordinal):
 a,b=available(p);z0,zt=p['box'][4:]
 if door=='none' or b-a<7.5 or zt-z0<2.85:return None
 forward=door=='fore' or (door=='alternate' and (ordinal+(sign>0))%2==0)
 return (a+1.15 if forward else b-1.15,forward)

def module_plan(p,i,faces,door):
 role=p['house_decals']['role'];z0,zt=p['box'][4:];lo,hi=available(p);choices={'shoulder':[(2,2,1),(1,2,1)],'service':[(1,3,1)],'saloon':[(3,2,2),(2,2,2),(2,2,1),(1,2,1)]}[role];result={}
 for sign in [-1,1]:
  regions=[]
  for hd in ['SW','NE']:
   ids,norm,loc,vis=faces[hd];x,y,z=loc.transpose(2,0,1);mask=vis&(ids==i)&(norm[...,1]*sign>.85)&(abs(norm[...,2])<.22)
   if mask.any():
    yy,xx=np.where(mask);ys=slice(yy.min(),yy.max()+1);xs=slice(xx.min(),xx.max()+1);regions.append((hd,x[ys,xs],z[ys,xs],mask[ys,xs]))
  l,u=lo,hi;bay=door_bay(p,door,sign,i) if role=='saloon' else None
  if bay:
   dx,fwd=bay
   if fwd:l=dx+1.65
   else:u=dx-1.65
  best=None
  for pref,(w,gap,hh) in enumerate(choices):
   maxcount=max(0,int((u-l+gap)//(w+gap)))
   for count in range(maxcount,max(0,maxcount-2),-1):
    span=count*w+(count-1)*gap;target=(l+u-span)/2
    for start in np.unique(np.r_[np.arange(l,u-span+.001,.5),target]):
     for cz in np.arange(z0+(zt-z0)*.48-.4,z0+(zt-z0)*.48+.401,.2):
      zh=hh/(2*Q)
      if cz-zh<z0+.16 or cz+zh>zt-.2:continue
      defect=0;measured={}
      for hd,x,z,mask in regions:
       rr=[r.rect_info(mask&(x>=start+j*(w+gap))&(x<start+j*(w+gap)+w)&(z>=cz-zh)&(z<cz+zh)) for j in range(count)];measured[hd]=rr
       defect+=sum(abs(q[0]-w*hh)+abs(q[1]-w)+abs(q[2]-hh) for q in rr)
       if all(q[0] for q in rr):defect+=sum(abs(q[3]-rr[0][3]) for q in rr)+sum(abs(abs(b[4]-a[4])-(w+gap)) for a,b in zip(rr,rr[1:]))
      score=(defect,pref,maxcount-count,abs(start-target),abs(cz-(z0+zt)/2))
      if best is None or score<best[0]:best=(score,dict(start=float(start),width=w,gap=gap,count=count,z0=float(cz-zh),z1=float(cz+zh),defect=int(defect),raster=measured))
  result[sign]={'windows':best[1] if best else None,'door':bay}
 return result

def plan_all(rec,m,faces,door):
 by={p['name']:p for p in rec['preview_parts']};return {name:module_plan(by[name],i,faces,door) for i,name in enumerate(m.component_names,1) if by[name]['house_decals']['role'] in ('saloon','service','shoulder')}

def paint(rec,m,face,plan,deck,outline,glazing,roof_mode='selected'):
 ids,norm,loc,vis=face;x,y,z=loc.transpose(2,0,1);par=np.indices(ids.shape).sum(0)%2;pix,_=basic_paint(rec,m,ids,norm,loc,vis,'navigation');sh=np.clip(np.floor((norm[...,0]*.65+norm[...,1]*.35+1)*1.5),0,2).astype(int);white=np.array([11,13,14],np.uint8)[sh];by={p['name']:p for p in rec['preview_parts']};stats={}
 eligible=[p for p in rec['preview_parts'] if p['house_decals']['role']=='saloon' and p['box'][1]-p['box'][0]>=8 and p['box'][3]-p['box'][2]>=5];weather={'forward-shoulder'};eligible.sort(key=lambda p:(p['box'][1]-p['box'][0])*(p['box'][3]-p['box'][2]),reverse=True);weather.update(p['name'] for p in eligible[:(2 if roof_mode=='extended' else 1)])
 if roof_mode=='fore-only':weather=set()
 for i,name in enumerate(m.component_names,1):
  p=by[name];a,b,l,rr,z0,zt=p['box'];role=p['house_decals']['role'];v=vis&(ids==i);roof=v&(norm[...,2]>.88);side=v&(abs(norm[...,1])>.85)&(abs(norm[...,2])<.22);front=v&(norm[...,0]<-.64)&(abs(norm[...,2])<.22)
  if role=='stack':
   pix[v]=np.array([42,44,46],np.uint8)[sh[v]];pix[v&((z>zt-max(1.15,min(1.9,(zt-z0)*.20)))|roof)]=4;continue
  palette=ROOFS[deck] if name in weather else (8,9)
  if outline:
   inside=roof&dec._interior((ids==i)&(norm[...,2]>.88));pix[roof]=13 if inside.any() else 10;pix[inside]=np.array(palette,np.uint8)[par[inside]]
  else:pix[roof]=np.array(palette,np.uint8)[par[roof]]
  if role=='bridge':
   pix[v&~roof]=white[v&~roof]
   if glazing=='period':
    pp=dict(p,house_decals={'facade':'wheelhouse','lights':False});mask=dec.paint_faces(pix,np.where(v,1,0),norm,loc,[pp],np.zeros_like(vis))
   else:
    pitch,width=(2.75,2.05) if glazing=='wide' else (3.,2.4);mask=((front&row(y,l,rr,pitch,width,.50))|(side&row(x,a,b,pitch,width,.55)))&(z>zt-(3.2 if glazing=='wide' else 3.45))&(z<zt-.4);pix[mask]=np.where(z[mask]>zt-1.7,18 if glazing=='wide' else 17,16)
   stats[name]=int(mask.sum());continue
  pix[side]=white[side]
  if name not in plan:continue
  for sign in [-1,1]:
   face=side&(norm[...,1]*sign>.85);q=plan[name][sign];w=q['windows'];mask=np.zeros_like(face)
   if w:
    for j in range(w['count']):
     start=w['start']+j*(w['width']+w['gap']);mask|=face&(x>=start)&(x<start+w['width'])&(z>=w['z0'])&(z<w['z1'])
    pix[mask]=3 if role=='saloon' else 5
   stats[f'{name}:{sign}:window']=int(mask.sum())
   if q['door']:
    dx,_=q['door'];frame=face&(abs(x-dx)<1.25)&(z>z0+.1)&(z<min(zt-.35,z0+3.05));opening=frame&(abs(x-dx)<.85)&(z<min(zt-.55,z0+2.7));assert not (frame&mask).any();pix[frame]=12;pix[opening]=np.where(z[opening]<z0+.8,70,40);stats[f'{name}:{sign}:door']=int(opening.sum())
 return pix,stats

def gearpaint(bg,gt,ds,dep,parts,gm):
 dd,gi,gn,gl=gt;gv=(gi!=0)&(dd<np.minimum(ds['depth'],dep));assert not (gv&(ds['ids']==6)).any();by={p['name']:p for p in parts};sh=np.where(gn[...,2]>.85,3,np.clip(np.floor((gn[...,0]*.65+gn[...,1]*.35+1)*1.45),0,2)).astype(int);stats={}
 for i,name in enumerate(gm.component_names,1):
  v=gv&(gi==i);role=by[name]['detail_role'];pal={'hatch':[8,10,11,12],'capstan':[61,63,65,66],'vent':[8,10,12,14],'raft':[9,11,13,15],'cowl':[6,8,10,13],'canister':[9,11,13,15]}[role];bg[v]=np.array(pal,np.uint8)[sh[v]];a,b,l,rr,z0,zt=by[name]['box'];x,y,z=gl.transpose(2,0,1)
  if role in ('raft','canister'):bg[v&(gn[...,2]>.85)&(x>b-.75)]=65
  if role=='vent':bg[v&(gn[...,2]>.85)]=9
  stats[name]=int(v.sum())
 return stats

def paint_sheer(ds,val,meta,ramp="green",deck="gcv"):
 cfg=val['config'];x,y,z=ds['loc'].transpose(2,0,1);normal=ds['normlocal'];lift=np.interp(x,meta['stations'],meta['lift'],left=0,right=0);local=(ds['ids']==1)&(lift>1e-8);top=cfg['TOP'];bh=1.9+(cfg['N']-64)*.4/64;floor=top-cfg['RECESS'];zref=np.where(z>floor, floor+(z-floor)/(1+lift/cfg['RECESS']),z);white=local&(zref>=top-bh)&(zref<=top+.01)&(abs(normal[...,2])<.75);sh=np.clip(np.floor((normal[...,0]*.65+normal[...,1]*.35+1)*1.5),0,2).astype(int);ds['band'][local]=ds['base'][local];ds['band'][white]=np.array([11,13,14],np.uint8)[sh[white]]
 return hullpaint(ds,val,ramp,deck)

def shift(a,dy,dx):
 out=np.zeros_like(a);H,W=a.shape;out[max(0,-dy):min(H,H-dy),max(0,-dx):min(W,W-dx)]=a[max(0,dy):min(H,H+dy),max(0,dx):min(W,W+dx)];return out

def contacts(rec,m,max_step,max_gap):
 by={p['name']:p for p in rec['preview_parts']};roofs={}
 for i,name in enumerate(m.component_names,1):
  p=by[name]
  if p['house_decals']['role']=='stack':continue
  top=np.asarray(p['sweep'])[-1];assert np.ptp(top[:,2])<1e-6;roofs[i]=(name,float(top[0,2]),Polygon(top[:,:2]))
 pairs={};records=[]
 for i,(name,z,p) in roofs.items():
  for j,(name2,z2,q) in roofs.items():
   if i>=j:continue
   step=abs(z-z2)*Q;gap=p.distance(q)
   if step>max_step+1e-8 or gap>max_gap+1e-8 or p.intersection(q).area>1e-6:continue
   common=p.boundary.intersection(q.boundary.buffer(max_gap+1e-7)).length
   if common<1.2:continue
   owner=i if (z>z2+1e-6 or (abs(z-z2)<=1e-6 and (p.centroid.x,name)<(q.centroid.x,name2))) else j
   pairs[(i,j)]=owner;records.append(dict(a=name,b=name2,owner=roofs[owner][0],step_px=step,gap=gap,contact_length=common))
 return pairs,records

def shared_rails(pix,flat,ids,norm,vis,m,rec,mode):
 if mode=='independent':return pix.copy(),{},np.zeros_like(vis),[]
 pairs,records=contacts(rec,m,*MODES[mode]);by={p['name']:p for p in rec['preview_parts']};eligible=np.array([0]+[i if by[n]['house_decals']['role']!='stack' else 0 for i,n in enumerate(m.component_names,1)])
 roof=vis&(norm[...,2]>.88)&(eligible[ids]!=0);rid=np.where(roof,ids,0);rail=roof&np.isin(pix,[10,13]);allowed=np.ones_like(roof);adjacent=np.zeros_like(roof);owner_neighbor=np.zeros_like(roof);ns=[]
 # Only remove pixels surrounded by their own roof or the owning adjoining roof.
 # Exterior boundaries, corners, visible vertical risers and real gaps are protected.
 for dy,dx in [(0,-1),(0,1),(-1,0),(1,0)]:
  other=shift(rid,dy,dx);orail=shift(rail,dy,dx);same=(other==rid)&roof;owns=np.zeros_like(roof)
  for (i,j),owner in pairs.items():
   loser=j if owner==i else i;owns|=(rid==loser)&(other==owner)&orail
  allowed&=same|owns;adjacent|=owns;ns.append((owns,dy,dx))
 remove=rail&allowed&adjacent
 for owns,dy,dx in ns:owner_neighbor|=shift(remove&owns,-dy,-dx)
 remove&=~owner_neighbor
 for i in np.unique(rid[remove]):
  if (rail&(rid==i)&~remove).sum()<2:remove&=rid!=i
 out=pix.copy();out[remove]=flat[remove];assert np.array_equal(out[~remove],pix[~remove]);assert np.all(roof[remove]);assert np.all(np.isin(out[remove],[8,9,71,72,109,110]));assert not np.any(remove&~allowed)
 counts={m.component_names[int(i)-1]:int((remove&(rid==i)).sum()) for i in np.unique(rid[remove])}
 return out,counts,remove,records


def window_masks(face,i,axis,sign,q):
 mask=face_mask(face,i,axis,sign);loc=face[2];u=loc[...,1-axis];z=loc[...,2]
 return [mask&(u>=q['start']+j*3)&(u<q['start']+j*3+2)&(z>=q['z0'])&(z<q['z1']) for j in range(q['count'])]

def fit_bridge(p,i,faces,axis,sign,heads):
 a,b,l,rr,z0,zt=p['box'];lo,hi=(l,rr) if axis==0 else (a,b);maxcount=int((hi-lo+1)//3);regions=[]
 for hd in heads:
  face=faces[hd];mask=face_mask(face,i,axis,sign);yy,xx=np.where(mask);
  if not len(xx):continue
  sl=np.s_[yy.min():yy.max()+1,xx.min():xx.max()+1];regions.append((hd,face[2][sl][...,1-axis],face[2][sl][...,2],mask[sl]))
 best=None
 for count in range(maxcount,0,-1):
  span=3*count-1;target=(lo+hi-span)/2
  for st in np.unique(np.r_[np.arange(lo+.25,hi-.25-span+.0001,.10),target]):
   if st<lo or st+span>hi:continue
   for top in np.arange(zt-.25,zt-.99,-.075):
    bottom=top-2/Q
    if bottom<z0+.65:continue
    defect=0
    for hd,u,z,mask in regions:
     rs=[r.rect_info(mask&(u>=st+j*3)&(u<st+j*3+2)&(z>=bottom)&(z<top)) for j in range(count)]
     defect+=sum(abs(q[0]-4)+abs(q[1]-2)+abs(q[2]-2) for q in rs)
     if all(q[0] for q in rs):defect+=sum(abs(q[3]-rs[0][3]) for q in rs)+sum(abs(abs(a0[4]-b0[4])-3) for a0,b0 in zip(rs,rs[1:]))
    score=(defect,-count,abs(st-target),abs(top-(zt-.6)))
    if best is None or score<best[0]:best=(score,dict(start=float(st),z0=float(bottom),z1=float(top),count=count,width=2,gap=1,height=2,defect=int(defect)))
  if best and best[0][0]==0:break
 return best[1] if best and best[0][0]==0 else dict(start=0.,z0=0.,z1=0.,count=0,width=2,gap=1,height=2,defect=0)

def bridge_plan(p,i,faces):
 both={}
 for hd in ['SW','NE']:
  ids,norm,loc,vis=faces[hd];nn=norm.copy();nn[...,1]=abs(nn[...,1]);both[hd]=(ids,nn,loc,vis)
 return {'side':fit_bridge(p,i,both,1,1,['SW','NE']),'front':fit_bridge(p,i,faces,0,-1,['SE'])}


def hint_roof(pix,face,i,mode):
 if mode=='old':return np.zeros_like(pix,bool)
 ids,norm,loc,vis=face;roof=vis&(ids==i)&(norm[...,2]>.88);inside=roof&~np.isin(pix,[10,13]);par=np.indices(ids.shape).sum(0)%2
 if mode=='marker':pix[inside]=np.where(par[inside]==0,42,43)
 else:
  far=inside&~shift(inside,-1,0);near=inside&~shift(inside,1,0)&~far;middle=inside&~(far|near)
  pix[far]=6+par[far];pix[near]=9+par[near];pix[middle]=8+par[middle]
 return inside

def make_mast(p,n,mode):
 top=np.asarray(p['sweep'])[-1];roof=Polygon(top[:,:2]);x,y=roof.centroid.coords[0];z=float(top[0,2]);height=(4.0 if n<=96 else 4.8) if mode=='short' else (5.1 if n<=96 else 6.0)
 parts=[]
 def add(name,a,b,l,rr,lo,hi,role):
  part=rect(name,a,b,l,rr,lo,hi,0);part['mast_role']=role;parts.append(part)
 add('mast-foot',x-.95,x+.95,y-.95,y+.95,z-.035,z+.65,'foot');add('mast-shaft',x-.63,x+.63,y-.63,y+.63,z+.62,z+height,'shaft')
 if mode=='radar':add('mast-crossbar',x-.72,x+.72,y-1.8,y+1.8,z+height-1.35,z+height-.25,'crossbar')
 add('mast-head',x-.67,x+.67,y-.67,y+.67,z+height-.35,z+height+.25,'head')
 assert roof.buffer(-.3).covers(box(x-.95,y-.95,x+.95,y+.95))
 return parts,mesh(parts,1)

def mastpaint(im,trace,parts,m,ds,house_dep,gear_dep):
 dep,ids,norm,loc=trace;vis=(ids!=0)&(dep<np.minimum(np.minimum(ds['depth'],house_dep),gear_dep));sh=np.where(norm[...,2]>.85,3,np.clip(np.floor((norm[...,0]*.65+norm[...,1]*.35+1)*1.45),0,2)).astype(int);by={p['name']:p['mast_role'] for p in parts}
 for i,name in enumerate(m.component_names,1):
  pal={'foot':[8,10,11,12],'shaft':[64,65,66,67],'crossbar':[3,4,5,7],'head':[2,3,4,5]}[by[name]];mask=vis&(ids==i);im[mask]=np.array(pal,np.uint8)[sh[mask]]
 return int(vis.sum())

def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)

def shader(part,norm,loc,hd,scale,style):
 rings=np.asarray(part['sweep']);lo,hi=rings[0],rings[-1];z0,zt=lo[0,2],hi[0,2];height=zt-z0;z=loc[...,2];f=np.clip((z-z0)/height,0,1)
 # interpolate actual swept section's centre and extent at each surface hit
 c0=(lo[:,:2].min(0)+lo[:,:2].max(0))/2;c1=(hi[:,:2].min(0)+hi[:,:2].max(0))/2;w0=np.ptp(lo[:,:2],axis=0)/2;w1=np.ptp(hi[:,:2],axis=0)/2
 centre=c0+f[...,None]*(c1-c0);half=w0+f[...,None]*(w1-w0);uv=(loc[...,:2]-centre)/half
 a=math.radians(r.HEADING_DEGREES[hd]);c,s=math.cos(a),math.sin(a);rot=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
 normal=norm.copy();normal[...,0]/=scale;normal=unit(normal@rot.T)
 # Ahab's screen-relative lighting convention, with a horizontal component
 # from the viewer's left; rounded treatment blends section coordinates and real normals.
 rad=unit(np.dstack([uv[...,0]/scale,uv[...,1],np.zeros_like(z)])@rot.T)
 nn=normal if style=='directional' else unit(normal*.27+rad*.73)
 light=unit(np.array([-.20,-.98,0.]))
 lit=np.clip((nn@light+1)*.5,0,1)
 # Body remains in dedicated purple range; no reserved bridge roof indices.
 body=np.clip(np.floor(170.5+(4.6 if style=='dark-rim' else 6.0)*lit),170,176).astype(np.uint8)
 roof=norm[...,2]>.88;cap=(z>=zt-max(2.5,height*.31))|roof
 black=np.clip(np.floor(1+3.1*lit),1,4).astype(np.uint8)
 if style in ('rounded-rim','dark-rim'):
  # Narrow base shadow and black-cap lip. All dimensions are local geometry units.
  body=np.maximum(170,body.astype(int)-((z-z0)<.9).astype(int)).astype(np.uint8)
  black=np.minimum(4,black+((z>zt-.65)&~roof).astype(np.uint8))
 # Dark top centre and contrasting rim, only on actual top surface. No fake cutout.
 if style in ('rounded-rim','dark-rim'):
  edge=np.max(abs(uv),axis=-1)>.62
  top=np.where(edge,np.where((rad@light)>.0,4,3),1).astype(np.uint8)
 else:top=np.full(z.shape,2 if style=='directional' else 3,np.uint8)
 return np.where(roof,top,np.where(cap,black,body)).astype(np.uint8),cap,roof
