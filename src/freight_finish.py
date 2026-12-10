"""R99 working cargo liner / reefer face and deck finish.
Ported from the validated study chain, retaining semantic face selection and
native indexed colours. No archived sprite input or study runtime dependencies.
"""
import numpy as np
from . import pixel_hints as PH, deck_gear as DG
from .house_design import collier_g2_decals as C, gcv_g2_decals as G
from .house_design.barge_reviewed_decals import distpoly
from .hull import HEADING_DEGREES
from . import hull_edge_finish as EDGE

def paint_recovery(pixels,hits,normals,world,parts,landing,**kw):
 style=next((p.get('recovery_finish') for p in parts if p.get('recovery_finish')),None)
 if not style:return G.paint_faces(pixels,hits,normals,world,parts,landing,**kw)
 w=G.paint_faces(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int);par=(xx+yy)%2
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.88);wall=v&~roof
  if 'cylinder' in p:
   _,_,lo,rad,h=p['cylinder'];ss=np.clip(np.floor((normals[...,0]*.78+normals[...,1]*.47+1)*1.9),0,3).astype(int);cap=wall&(z>lo+h*.72);body=wall&~cap;pixels[body]=np.array([62,63,64,65])[ss[body]];pixels[cap]=np.array([2,3,4,5])[ss[cap]];pixels[roof]=2
   continue
  a,b,l,r,z0,z1=p['box'];name=p['name']
  if name=='island':
   pixels[wall]=np.array([137,138,140])[shade[wall]];pixels[roof]=141;inside=roof&(PH.footprint(x,y,p)==0)&(x>a+.7)&(x<b-.7)&(y>l+.9)&(y<r-.9);pixels[inside]=108+par[inside]
  elif name=='wheelhouse':
   pixels[roof]=4 if p.get('dense') else (4 if p.get('workhorse') else 6)+par[roof] # dark roof, not a dominant light square
  elif name in ('accommodation','aft-casing','bridge-wing','boat-deck'):
   w[v]=False;industrial=p.get('workhorse') and name=='aft-casing';pixels[wall]=np.array([137,138,140] if industrial else [7,9,11])[shade[wall]];pixels[roof]=108+par[roof]
   rim=roof&((x<a+.6)|(x>b-.6)|(y<l+.55)|(y>r-.55));pixels[rim]=11
   # One painted pale strip, not a new mesh or a pax saloon.
   if name in ('accommodation','aft-casing'):
    band=wall&(z>z1-.82);pixels[band]=np.array([11,13,14] if p.get('dense') else [9,11,13])[shade[band]]
    for sign in (-1,1):
     face=wall&(normals[...,1]*sign>.83);safe=C.inner(face)&(x>a+.85)&(x<b-.85)&(z<z1-.95)
     pitch=4.0 if p.get('workhorse') else 3.3;dots=safe&(abs(z-(z0+z1)*.5)<.65)&(abs((x-a-1.8+pitch/2)%pitch-pitch/2)<.55);
     if industrial:dots&=((x<a+6.5)|(x>b-4.5))
     pixels[dots]=3;w|=dots
   elif name=='bridge-wing':pixels[wall]=np.array([9,11,13])[shade[wall]]
  elif p.get('packet_boat'):pixels[wall]=np.array([7,10,12])[shade[wall]];pixels[roof]=5+par[roof]
  elif p.get('fitting_style'):
   ochre=p['fitting_style']=='ochre';pixels[wall]=np.array([62,64,65] if ochre else [9,11,13] if p['fitting_style']=='white' else [5,7,9])[shade[wall]];pixels[roof]=66 if ochre else 10
 return w


def paint_stance(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_recovery(pixels,hits,normals,world,parts,landing,**kw)
 x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.88);wall=v&~roof;role=p.get('stance_role');
  if role=='shoulder':
   pixels[wall]=np.array([7,9,11])[shade[wall]];pixels[roof]=108+(xx[roof]+yy[roof])%2
   a,b,l,rr,z0,z1=p['box'];rim=roof&((x<a+.5)|(x>b-.5)|(y<l+.5)|(y>rr-.5));pixels[rim]=13
  elif role=='lower':
   pixels[wall]=np.array([137,138,140])[shade[wall]];pixels[roof]=108+(xx[roof]+yy[roof])%2
  elif role=='platform':
   pixels[wall]=np.array([137,138,140])[shade[wall]];pixels[roof]=108+(xx[roof]+yy[roof])%2
   # Lip on actual roof border only, not extra geometry.
   pixels[roof&PH._near4(~roof)]=141
 return w


def paint_loft(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_stance(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  if not p.get('loft_role'):continue
  v=hits==i;roof=v&(normals[...,2]>.37);wall=v&~roof;pixels[wall]=np.asarray([137,138,140])[shade[wall]]
  pixels[roof]=108+(xx[roof]+yy[roof])%2;pixels[roof&PH._near4(~roof)]=141
 return w


def staircase(face,x,z,bounds):
 a,b,l,rr,z0,z1=bounds
 rows,cols=np.where(face)
 if len(rows)<9:return None
 # On broadside insist on exact one-column/one-row steps. On other headings
 # use the existing face-projected collier algorithm.
 coef=np.linalg.lstsq(np.c_[x[face],z[face],np.ones(len(rows))],np.c_[rows,cols],rcond=None)[0]
 if abs(coef[0,0])>=.12:return C.projected_stair(face,x,z,bounds,1,True)
 step=1 if coef[0,1]>0 else -1
 candidates=[]
 for k in (4,3,2):
  for row,col in zip(rows,cols):
   path=[(row+j,col+step*j) for j in range(k)];toes=[(u,v+step) for u,v in path]
   if not all(0<=u<face.shape[0] and 0<=v<face.shape[1] and face[u,v] for u,v in path+toes):continue
   if not all(a+.40<x[u,v]<b-.35 for u,v in path+toes):continue
   if z[path[0]]<z1-1.55 or z[path[-1]]>z0+1.55:continue
   cost=abs(z[path[0]]-z1)+abs(z[path[-1]]-z0)+.15*abs(x[path[-1]]-(b-1.25))-.35*k
   candidates.append((cost,path,toes,[]))
 return min(candidates,key=lambda p:p[0])[1:] if candidates else None


def paint_shoulder(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_loft(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  if not p.get('working_shoulder'):continue
  a,b,l,rr,z0,z1=p['box'];v=hits==i;wall=v&(abs(normals[...,2])<.2);roof=v&(normals[...,2]>.9);w[v]=False
  pixels[wall]=np.array([8,10,12])[shade[wall]];pixels[wall&(z>z1-.65)]=np.array([11,13,14])[shade[wall&(z>z1-.65)]]
  # Pale perimeter, dark warm deck field. Retain window pixels only in safe wall interior.
  pixels[roof]=13;inside=roof&(x>a+.65)&(x<b-.65)&(y>l+.65)&(y<rr-.65);pixels[inside]=108+(xx[inside]+yy[inside])%2
  for sign in [-1,1]:
   face=wall&(normals[...,1]*sign>.83);safe=C.inner(face);dots=safe&(x<a+5.8)&(abs(z-(z0+z1)/2)<.63)&(abs((x-a-1.8+1.6)%3.2-1.6)<.6);pixels[dots]=3;w|=dots
   if p.get('stair_finish'):
    # Reserved rear half of the shoulder, not the wheelhouse or glazing.
    avail=face&(x>a+4.8)&(x<b-.25);plan=staircase(avail,x,z,p['box'])
    if plan:
     path,toes,_=plan
     for u,vv in toes:pixels[u,vv]=5;w[u,vv]=False
     for u,vv in path:pixels[u,vv]=14;w[u,vv]=False
     assert all(face[u,vv] for u,vv in path+toes)
 return w


def paint_details(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_shoulder(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof
  if p.get('end_finish'):
   hull=p['end_finish']=='hull';pixels[wall]=np.array([137,138,140] if hull else [62,64,65])[shade[wall]];pixels[roof]=141 if hull else 66;w[v]=False
  if p.get('crown_finish'):
   pixels[wall]=np.array([9,11,13])[shade[wall]];pixels[roof]=5;w[v]=False;a,b,l,rr,z0,z1=p['box']
   for ax in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,ax]*sign>.83);safe=C.inner(face);band=safe&(abs(z-(z0+z1)/2)<.9);cols=np.flatnonzero(band.any(axis=0));
     if len(cols):
      for c in cols[::2]:
       rows=np.flatnonzero(band[:,c]);j=min(rows,key=lambda j:abs(z[j,c]-(z0+z1)/2));pixels[j,c]=17;w[j,c]=True
 return w


def rose_apply(pixels, deck_mask):
    """Replace warm deck shades only, preserving all non-deck palette indices."""
    src = pixels.copy()
    for old, new in DECK_RAMP.items():
        pixels[deck_mask & (src == old)] = new
    return pixels


def rose_fittings(previous, recipe, paint, ids, loc, normals, eligible, centre_y, deck_z):
    """Compose with the existing Ahab fitting/deck overlay, not an RGB remap."""
    out = previous(recipe, paint, ids, loc, normals, eligible, centre_y, deck_z)
    deck = (ids == 2) & eligible
    # Existing fitting pixels take precedence; fall back to the semantic deck shade.
    source = np.where(out != 0, out, paint)
    for old, new in DECK_RAMP.items():
        out[deck & (source == old)] = new
    return out


def rose_weather_decks(pixels, hits, normals, parts):
    """Include exposed working-island decks; leave enclosed roofs and gear alone."""
    names = {'island', 'accommodation', 'aft-casing', 'bridge-wing', 'boat-deck',
             'low-after-casing', 'forecastle-loft', 'forecastle', 'poop'}
    mask = np.zeros_like(hits, dtype=bool)
    for i, p in enumerate(parts, 1):
        if p['name'] in names:
            mask |= (hits == i) & (normals[..., 2] > (.37 if p.get('loft_role') else .88))
    return rose_apply(pixels, mask)


DECK_RAMP = {70:40,71:41,72:42,73:43,106:40,108:41,109:42,110:43}

def paint_rose(pixels,hits,normals,world,parts,landing,**kw):
    w=paint_details(pixels,hits,normals,world,parts,landing,**kw)
    rose_weather_decks(pixels,hits,normals,parts)
    return w


def paint_crown(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_rose(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  if 'box' not in p:continue
  a,b,l,rr,z0,z1=p['box'];v=hits==i;roof=v&(normals[...,2]>.88);wall=v&(abs(normals[...,2])<.2);side=wall&(abs(normals[...,1])>.83)
  if p.get('study_crown'):
   pixels[roof]=42+(xx[roof]+yy[roof])%2;pixels[wall]=np.array([8,10,12])[shade[wall]];w[v]=False
   for ax in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,ax]*sign>.83);band=C.inner(face)&(abs(z-(z0+z1)/2)<.85)
     for c in np.flatnonzero(band.any(axis=0))[::2]:
      rows=np.flatnonzero(band[:,c]);j=min(rows,key=lambda j:abs(z[j,c]-(z0+z1)/2));pixels[j,c]=17;w[j,c]=True
  if not p.get('study_detail'):continue
  if p['name']=='island':
   q=next(q for q in parts if q['name']=='accommodation');end=min(b-.6,q['box'][1]+2.7);edge=z1-np.clip(x-(end-3.2),0,3.2)*.8;panel=side&(x>a+.55)&(x<end)&(z<edge+.08)&(z>z0+.45)&~w;pixels[panel]=np.array([8,10,13])[shade[panel]];dots=C.inner(panel)&(abs(z-(z0+z1)/2)<.65)&(abs((x-a-2.2+1.6)%3.2-1.6)<.48);pixels[dots]=3;w|=dots
  if p['name'] in ('aft-casing','stern-steering-locker','bow-service-locker'):
   run=min(3.,(b-a)*.65);edge=z1-np.clip(x-(b-run),0,run)*.65;band=side&(x>a+.22)&(x<b-.12)&(z<edge+.12)&(z>edge-1.25)&(z>z0+.08)&~w;pixels[band]=np.array([9,11,13])[shade[band]]
  if p['name']=='service-room':pixels[wall]=np.array([7,9,11])[shade[wall]];pixels[roof]=42+(xx[roof]+yy[roof])%2
 return w


def paint_roles(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_crown(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  role=p.get('new_role');v=hits==i
  if not role:continue
  roof=v&(normals[...,2]>(.37 if role=='raised-end' else .88));wall=v&~roof;w[v]=False
  if role=='vent':pixels[wall]=np.array([62,64,65])[shade[wall]];pixels[roof]=66;continue
  pixels[wall]=np.array([137,138,140] if role=='raised-end' else [7,9,11] if role=='store' else [137,138,140])[shade[wall]]
  pixels[roof]=42+(xx[roof]+yy[roof])%2
  if role=='raised-end':pixels[roof&PH._near4(~roof)]=141
 return w


def paint_fillet(pixels,hits,normals,world,parts,landing,**kw):
 original=[]
 for p in parts:
  if 'forward_fillet' in p:p=dict(p,box=[p['forward_fillet'],*p['box'][1:]])
  original.append(p)
 w=paint_roles(pixels,hits,normals,world,original,landing,**kw);x,y,z=world.transpose(2,0,1);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  if 'forward_fillet' not in p:continue
  v=(hits==i)&(x<p['forward_fillet']);pixels[v]=np.asarray([137,138,140])[shade[v]];w[v]=False
  sloped=v&(normals[...,2]>.35);pixels[sloped&PH._near4(~sloped)]=141
 return w


def paint_promenade(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_fillet(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  mask=hits==i
  if p['name']=='island':
   profile=np.array(p['loft_profile']);height=np.interp(x,profile[:,0],profile[:,1]);rings=np.array(p['sweep']);cx=rings[:,0,0]
   # A loft's side may be hidden by the underlying hull, so use actual visible
   # roof OR wall hits nearest the authored lateral top edge. One pixel per
   # projected column, per rail. Never paint over another component.
   for sign,idx in [(-1,0),(1,1)]:
    edge=np.interp(x,cx,rings[:,idx,1]);dist=np.hypot(y-edge,z-height)
    candidates=mask&(dist<1.45)
    for col in np.flatnonzero(candidates.any(axis=0)):
     rows=np.flatnonzero(candidates[:,col]);row=rows[np.argmin(dist[rows,col])];pixels[row,col]=14;w[row,col]=False
  if p.get('promenade_role'):
   role=p['promenade_role'];roof=mask&(normals[...,2]>.85);wall=mask&~roof;w[mask]=False
   if role=='house':
    pixels[wall]=np.where(normals[...,1][wall]>.2,10,12);pixels[roof]=42+(xx[roof]+yy[roof])%2
    a,b,l,rr,z0,z1=p['box'];sel=wall&(abs(normals[...,1])>.8)&(z>z0+.4)&(z<z1-.45)&(x>a+.65)&(x<b-.65)&(((x-a)%3)<1.4)&~PH._near4(~wall);pixels[sel]=3;w[sel]=True
   elif role=='rail':pixels[mask]=13
   else:pixels[wall]=8;pixels[roof]=43
 return w


def paint_plinths(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_promenade(pixels,hits,normals,world,parts,landing,**kw);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  if not (p.get('r67_plinth') or p.get('r66_plinth')):continue
  m=hits==i;roof=m&(normals[...,2]>.85);wall=m&~roof;pixels[wall]=np.where(normals[...,1][wall]>.2,10,12);pixels[roof]=10+(xx[roof]+yy[roof])%2;w[m]=False
 return w


def paint_service(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_plinths(pixels,hits,normals,world,parts,landing,**kw);yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  style=p.get('r70_finish')
  if not style:continue
  m=hits==i;roof=m&(normals[...,2]>.85);wall=m&~roof
  pixels[wall]=np.where(normals[...,1][wall]>.2,10,12);pixels[roof]=np.where((xx[roof]+yy[roof])%2==0,8,9);w[m]=False
  if style=='sill':pixels[roof]=10+(xx[roof]+yy[roof])%2;continue
  a,b,l,rr,z0,z1=p['box'];window=wall&(abs(normals[...,1])>.75)&(z>z0+.5)&(z<z1-.55)&(x>a+.8)&(x<b-.8)&(((x-a-.3)%2.8)<1.1)&~PH._near4(~wall);pixels[window]=3;w[window]=True
 return w


def paint_deckhouses(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_service(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  m=hits==i;roof=m&(normals[...,2]>.75)
  if p.get('r91_bell'):
   pixels[m]=np.where(normals[...,1][m]<-.15,10,7);pixels[roof]=8 if p['box'][1]-p['box'][0]>2.4 else 4;w[m]=False
  if p.get('r91_deckhouse'):
   wall=m&~roof;pixels[wall]=np.where(normals[...,1][wall]<-.15,11,8);pixels[roof]=41;w[m]=False
   a,b,l,h,z0,z1=p['box'];windows=wall&(abs(normals[...,1])>.8)&(z>z0+1)&(z<z1-.55)&(((x-a)%2.8)>.7)&(((x-a)%2.8)<1.65)&~PH._near4(~wall);pixels[windows]=3;w[windows]=True
 return w


def paint_bells(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_deckhouses(pixels,hits,normals,world,parts,landing,**kw)
 for i,p in enumerate(parts,1):
  m=hits==i;roof=m&(normals[...,2]>.75)
  if p.get('r91_bell'):
   # Cylinder side normals give a directional ramp; mouth top is dark and bounded.
   v=normals[...,1];pixels[m]=np.where(v[m]<-.5,12,np.where(v[m]>.4,7,9));pixels[roof]=5;w[m]=False
 return w


def paint_coldstore(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_bells(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  if not p.get('r94_store'):continue
  a,b,l,h,z0,zt=p['box'];m=hits==i;roof=m&(normals[...,2]>.85);wall=m&(abs(normals[...,2])<.25);side=wall&(abs(normals[...,1])>.75)
  # Pale walls and a dark rose roof bounded by a light edge; louvre marks sit on actual side faces.
  pixels[wall]=np.where(normals[...,1][wall]<-.15,10,8);pixels[roof]=41+(xx[roof]+yy[roof])%2
  poly=p.get('poly',[[a,l],[b,l],[b,h],[a,h]]);rim=roof&(distpoly(x,y,poly)<.8);pixels[rim]=12
  w[m]=False;dec=side&(x>a+.45)&(x<b-.45)&(z>z0+.45)&(z<zt-.45)&~PH._near4(~side)&(((x-a)%2.2)<1.)
  pixels[dec]=5;w[dec]=True
 return w


def paint_faces(pixels,hits,normals,world,parts,landing,**kw):
 w=paint_coldstore(pixels,hits,normals,world,parts,landing,**kw)
 for i,p in enumerate(parts,1):
  if not p.get('r97_window_module'):continue
  x,y,z=world.transpose(2,0,1);n=normals;a,b,l,h,z0,z1=p['box'];wall=(hits==i)&(abs(n[...,2])<.2)
  shade=np.clip(np.floor((n[...,0]*.65+n[...,1]*.35+1)*1.45),0,2).astype(int)
  pixels[wall]=np.array([10,12,13])[shade[wall]];w[wall]=False
  for ax in (0,1):
   for sign in (-1,1):
    face=wall&(n[...,ax]*sign>.83);safe=face&~PH._near4(~face)
    u=y if ax==0 else x;lo,hi=(l,h) if ax==0 else (a,b)
    rr,cc=np.where(safe)
    if not len(rr):continue
    # Fixed 2x2 native side window blocks, separated by a 1px mullion.
    # Use world coordinates to determine whether the longitudinal face is broadside.
    broad=ax==1 and len(cc)>1 and np.ptp(x[safe])/(np.ptp(cc)+1e-9)<1.15 and np.ptp(x[safe])/(np.ptp(cc)+1e-9)>.85
    if broad:
     candidates=[]
     for row in sorted(set(rr)):
      for col in sorted(set(cc)):
       if row+1<128 and col+1<128 and safe[row:row+2,col:col+2].all():candidates.append((row,col))
     if candidates:
      best=None
      for row,col in candidates:
       cols=[col];j=col+3
       while (row,j) in candidates:cols.append(j);j+=3
       cost=(-len(cols),abs((cols[0]+cols[-1]+1)/2-(cc.min()+cc.max())/2),abs(float(z[row:row+2,col:col+2].mean())-(z0+z1)/2))
       if best is None or cost<best[0]:best=(cost,row,cols)
      _,row,cols=best
      for col in cols:pixels[row,col:col+2]=17;pixels[row+1,col:col+2]=16;w[row:row+2,col:col+2]=True
      continue
    # Foreshortened faces: same physical 2-unit pane, 3-unit pitch,
    # clipped to a true face interior. Never stretch a pane to fill a face.
    from src.house_design.steam_glazing import row as pane_row
    sel=safe&pane_row(u,lo,hi,3.,2.,.8)&(abs(z-(z0+z1)/2)<1.15)
    pixels[sel]=np.where(z[sel]>(z0+z1)/2,17,16);w[sel]=True
 return w


def fittings_recovery(recipe,paint,ids,loc,local_normals,eligible,centre_y,deck_z):
 out=PH.fitting_paint(dict(recipe,family="packet"),paint,ids,loc,local_normals,eligible,centre_y,deck_z)
 if not recipe.get('recovery_finish'):return out
 x,y,z=loc.transpose(2,0,1);n=recipe['length_px'];deck=(ids==2)&eligible
 # Warm deck shader on actual visible hull deck; retain highlight and contact rhythm.
 for old,new in [(70,106),(71,108),(72,109),(73,110)]:out[deck&(paint==old)&(out==0)]=new
 # Paint local bow/after rail pixels only, no extra geometry; hull side highlight remains elsewhere.
 rail=eligible&np.isin(ids,[1,3,5])&np.isin(paint,[141,142]);end=rail&(((x>n*.035)&(x<n*.10))|((x>n*.90)&(x<n*.965)));out[end]=np.where(paint[end]==142,13,11)
 if recipe.get('dense'):
  # Select the actual upper hull face adjacent to the deck, including dark-side lip pixels.
  lip=eligible&(ids==1)&PH._near4(ids==2)&(abs(local_normals[...,1])>.30)
  ends=lip&(((x>n*.025)&(x<n*.115))|((x>n*.895)&(x<n*.97)));out[ends]=np.where(paint[ends]>=140,13,10)
 return out


def rail_rows(mask):
 out=np.zeros_like(mask)
 for c in np.flatnonzero(mask.any(axis=0)):out[np.flatnonzero(mask[:,c])[0],c]=True
 return out


def fittings_raised(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
 out=rose_fittings(fittings_recovery,recipe,paint,ids,loc,normals,eligible,centre_y,deck_z);x,y,z=loc.transpose(2,0,1)
 old=eligible&np.isin(ids,[1,3,4,5])&((x<19)|(x>112))&np.isin(out,[10,11,12,13,14]);out[old]=0
 # Preserve the curve but suppress the distracting old base-hull highlight.
 seam=eligible&(ids==1)&(x>115)&(paint>=141)&PH._near4(np.isin(ids,[3,4,5]));out[seam]=140
 for label,zone in [('bow',x<19),('poop',x>112)]:
  if label=='poop' and recipe['r64_mode']!='A-white-rail':continue
  cap=zone&(ids==5);side=zone&(ids==3);inner=zone&(ids==4)&PH._near4(ids==5)
  for sign in (-1,1):
   sel=rail_rows((cap|side|inner)&((y-centre_y)*sign>=0))&eligible;out[sel]=14
 return out


def fittings_bow(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
    out=fittings_raised(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z)
    x,y,z=loc.transpose(2,0,1)
    candidates=(x<19)&((ids==5)|(ids==3)|((ids==4)&PH._near4(ids==5)))
    before=np.zeros_like(eligible);after=before.copy()
    for sign in (-1,1):
        side=candidates&((y-centre_y)*sign>=0)
        before|=rail_rows(side)&eligible
        picked=rail_rows(side&eligible)
        # The taper may become sub-pixel before its geometric toe. Use the
        # exposed base-deck lip, never a blocked or unrelated deck pixel.
        toe=recipe['r65_toe']
        seam=(ids==2)&PH._near4(ids==1)&eligible&((y-centre_y)*sign>0)&(x>=toe-1.25)&(x<=toe)
        seam &= ~side.any(axis=0)[None,:]
        picked|=rail_rows(seam)
        after|=picked
    assert not np.any(after&~eligible)
    out[after]=14
    return out


def fittings_wall(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
 out=fittings_bow(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z)
 if not recipe['r65_finish']:return out
 x,y,z=loc.transpose(2,0,1)
 zone=((x>recipe['r65_toe']+.15)&(x<recipe['fillet_study']['toe_x']))|(x>recipe['r65_island_end'])
 side=(ids==1)&eligible&zone
 out[side&np.isin(out,[10,11,12,13,14])]=0
 far=(ids==2)&eligible&zone&np.isin(paint,[141,142]);out[far]=41
 lip=side&PH._near4(ids==2)&(paint>=136)&(paint<=142);out[lip]=140
 return out


def fittings_edge(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
    out=fittings_wall(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z)
    before=out.copy();x,y,z=loc.transpose(2,0,1)
    lip=(ids==1)&PH._near4(ids==2)&(paint>=136)&(paint<=142)
    island_a=recipe['fillet_study']['toe_x'];island_b=recipe['r65_island_end'];toe=recipe['r65_toe']
    ordinary=(x>=toe-.1)&((x<island_a)|(x>island_b))
    for sign in (-1,1):
        physical=rail_rows(lip&ordinary&((y-centre_y)*sign>0))
        # If the geometric lip is covered by a hatch, allow the first
        # exposed side pixel one raster row below it, on the same side.
        side=(ids==1)&ordinary&((y-centre_y)*sign>0)&(paint>=136)&(paint<=142)
        nearby=physical|PH._shift(physical,-1,0)
        sel=rail_rows(side&nearby&eligible)&(out!=14)
        out[sel]=142
    rail=out==14;toe_zone=(x>=toe-2.0)&(x<=toe+.65)
    for sign in (-1,1):
        for dx in (-1,1):
            target=eligible&((y-centre_y)*sign>0)&toe_zone&PH._shift(rail,-1,dx)&lip
            # Move a seam rail down, rather than adding a vertical branch.
            previous=PH._shift(target,1,0)&rail&(ids==2)&eligible
            out[previous]=paint[previous]
            out[target]=14
    aft=x>island_b+.1
    rim=(ids==2)&aft&eligible&(normals[...,2]>.8)&PH._near4((ids==1)|(ids==0))
    rim&=(out!=14);out[rim]=140
    assert np.all(eligible[out!=before])
    return out


def fittings_aft(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
    
    out=fittings_edge(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z)
    x,y,z=loc.transpose(2,0,1); aft=x>recipe['r65_island_end']+.1
    out[(ids==2)&aft&(out==140)]=0
    full=ids==2; far=np.zeros_like(full); near=far.copy(); widths=[]
    for c in np.flatnonzero(full.any(axis=0)):
        rows=np.flatnonzero(full[:,c]); runs=np.split(rows,np.flatnonzero(np.diff(rows)>1)+1)
        for run in runs:
            f,n=int(run[0]),int(run[-1])
            if aft[f,c] and (f==0 or ids[f-1,c] in (0,1)):far[f,c]=True
            if not aft[n,c]:continue
            rr=n+1 if n+1<ids.shape[0] and ids[n+1,c]==1 and aft[n+1,c] else n
            near[rr,c]=True
            if far[f,c] and rr>f:widths.append(rr-f-1)
    end=full&aft&((PH._shift(ids,0,-1)==0)|(PH._shift(ids,0,1)==0))
    far|=end
    far &= eligible; near &= eligible
    out[far&(out!=14)]=139;out[near&(out!=14)]=142
    assert np.all(eligible[out!=0]);return out


def fittings(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z):
    out=fittings_aft(recipe,paint,ids,loc,normals,eligible,centre_y,deck_z)
    out[np.isin(out,[139,140,141,142])&np.isin(ids,[1,2])]=0
    out[(ids==2)&(out==41)]=0
    return out


def surface_rails(hinted,recipe,parts,hits,world,heading,hids,eligible,hatches,gear_mast,far_mask):
    out=hinted.copy(); x,y,z=world.transpose(2,0,1)
    angle=np.deg2rad(HEADING_DEGREES[heading]); side=-np.sin(angle)-np.cos(angle)
    if far_mask is not None:
        # At the exact physical rail location only, a coaming border may
        # serve as the shared contact pixel. Never recolour hatch panels.
        contact=far_mask & (hatches==43) & (hinted==hatches) & ~gear_mast & (hits==0) & (PH._shift(hatches,-1,0)==0)
        out[contact]=139
    if abs(side)<1e-6:return out
    for i,p in enumerate(parts,1):
        if p['name']!='island':continue
        rings=np.asarray(p['sweep']);profile=np.asarray(p['loft_profile']);xx=rings[:,0,0]
        edge=np.interp(x,xx,rings[:,1 if side>0 else 0,1]);height=np.interp(x,profile[:,0],profile[:,1])
        cand=(hits==i)&(hinted==14)&(np.hypot(y-edge,z-height)<1.5)
        target=(hinted>=136)&(hinted<=142)&((hits==i)|((hids==1)&eligible))
        move=cand&PH._shift(target,1,0)
        rr,cc=np.where(move);out[rr,cc]=hinted[rr+1,cc];out[rr+1,cc]=14
    return out

def draw_legacy(spec,base,depth,trans,tr,mesh,scale,origins,cam,right,up,centre,rot):
 # Texture cover faces at native resolution while retaining the separate hatch layer.
 ha,ge,ma=DG.draw(spec,base,depth,trans,tr,mesh,scale,origins,cam,right,up,centre,rot)
 style=spec.get('recovery_texture')
 if style:
  yy,xx=np.indices(ha.shape);top=ha==spec['hatch_ramp'][3];safe=top&~PH._near4(~top)
  tones={'steel':(8,9),'canvas':(109,110),'green':(99,100)}[style]
  ha[safe]=np.asarray(tones)[(xx[safe]+yy[safe])%2]
 return ha,ge,ma

def draw(spec,*args):
 if not spec.get('rose_texture'):return draw_legacy(spec,*args)
 ha,ge,ma=DG.draw(spec,*args);yy,xx=np.indices(ha.shape);topmask=ha==45;safe=topmask&~PH._near4(~topmask);ha[safe]=44+(xx[safe]+yy[safe])%2
 return ha,ge,ma


