import numpy as np
from src import pixel_hints as ph
from src.hull import HEADING_DEGREES
from src.house_design.barge_reviewed_decals import distpoly
from src.house_design.decals import _interior
from src.house_design.navigation_lights import running_lights
HOUSE={'accommodation','aft-casing','wheelhouse','crown-bridge','after-store','after-store-low','aft-promenade-house','aft-promenade-access','fore-cold-store-crane-house','bow-service-locker','fore-crane-plinth','aft-crane-plinth','bridge-wing'}
SERVICE=HOUSE-{'wheelhouse','crown-bridge','fore-crane-plinth','aft-crane-plinth','bridge-wing'}
def stages(m,r,parts,heading,base):
 hits=m['hits'];n=m['normals'];x,y,z=m['world'].transpose(2,0,1);safe=~m['equipment'];actual=np.linalg.norm(n,axis=-1)>.5;yy,xx=np.indices(base.shape);par=(xx+yy)%2
 a=np.deg2rad(HEADING_DEGREES[heading]);co,si=np.cos(a),np.sin(a);light=(n[...,0]*co-n[...,1]*si)*.65+(n[...,0]*si+n[...,1]*co)*.35;shade=np.digitize(light,[-.25,.35]);out=base.copy();masks={};audit={};reefer=r['r89_kind']=='reefer'
 for i,p in enumerate(parts,1):
  name=p['name'];v=(hits==i)&actual&safe;wall=v&(abs(n[...,2])<.25);roof=v&(n[...,2]>.88)
  if name in HOUSE and 'box' in p:
   lo,hi,l,rr,z0,z1=p['box'];d=distpoly(x,y,p.get('poly',[[lo,l],[hi,l],[hi,rr],[lo,rr]]));glass=wall&np.isin(base,[16,17,18,19]);body=wall&~glass
   out[body]=np.array([8,10,12] if 'plinth' in name else [9,11,13])[shade[body]]
   if name=='bridge-wing':out[roof]=12
   elif name in ('wheelhouse','crown-bridge'):out[roof]=np.where(d[roof]<.70,6,8+par[roof])
   elif 'plinth' in name:out[roof]=np.where(d[roof]<.65,11,8+par[roof])
   else:out[roof]=np.asarray((6,7) if reefer else (42,43))[par[roof]];out[roof&(d<.70)]=12
   foot=body&(z<z0+.85);out[foot]=np.maximum(7,out[foot].astype(int)-1);masks[i]=(wall,roof,glass)
  elif name.startswith('funnel') and 'cylinder' in p:
   cx,cy,z0,rad,h=p['cylinder'];side=v&(abs(n[...,2])<.6);top=v&(n[...,2]>.7);dx=x-cx;dy=y-cy;t=(dx*(co+si)+dy*(co-si))/np.sqrt(2)/np.maximum(np.hypot(dx,dy),1e-6);q=np.digitize(t,[-.60,-.12,.55]);cap=side&(z>=z0+h-min(2.6,max(1.8,h*.25)));body=side&~cap;out[body]=np.array([61,63,65,62])[q[body]];out[cap]=np.array([2,3,5,3])[q[cap]];out[top]=3;out[side&(z>z0+h-.65)]=2
 deck=(hits==0)&m['eligible']&safe&np.isin(m['hids'],[2,6])&(m['hnormals'][...,2]>.85)&np.isin(base,[4,5,6,7,40,41,42,43,44,45,106,108,109,110]);out[deck]=np.asarray([5,6] if reefer else [41,42])[par[deck]]
 audit['R101']={'changed':int((out!=base).sum())};r101=out.copy();dec=np.zeros_like(safe);aps=[];faces=[]
 for i,p in enumerate(parts,1):
  if i not in masks:continue
  wall,roof,glass=masks[i];name=p['name'];lo,hi,l,rr,z0,z1=p['box'];height=z1-z0;bridge=name=='wheelhouse'
  if not bridge and name not in SERVICE:continue
  if bridge:out[glass]=np.array([9,11,13])[shade[glass]]
  for ax in (0,1):
   if not bridge and ax==0:continue
   for sign in (-1,1):
    if bridge and ax==0 and sign>0:continue
    face=wall&(n[...,ax]*sign>.83);u=y if ax==0 else x;start,end=(l,rr) if ax==0 else (lo,hi);interior=_interior(face);pitch=3.0 if bridge else 4.5
    if not bridge and name in {'fore-cold-store-crane-house','bow-service-locker'}:continue
    if not interior.any():continue
    broad=np.ptp(xx[face])>=.85*np.ptp(u[face]);dims=[(2,2),(1,2),(1,1)] if bridge and broad else [(1,2),(1,1)] if bridge else [(1,1)];count=max(1,int((end-start-1.6)/pitch));stations=(start+end)/2+(np.arange(count)-(count-1)/2)*pitch;chosen=[]
    for w,h in dims:
     avail=interior.copy();placed=[]
     for target in stations:
      valid=avail.copy()
      for dy in range(h):
       for dx in range(w):valid &= ph._shift(avail,dy,dx)
      cost=(u-target)**2+(z-(z0+height*.55+.25*(h-1)))**2;valid &= abs(u-target)<1.5
      if not valid.any():continue
      row,col=np.unravel_index(np.where(valid,cost,np.inf).argmin(),cost.shape)
      if not avail[row:row+h,col:col+w].all():continue
      placed.append((row,col,w,h));avail[max(0,row-1):row+h+1,max(0,col-1):col+w+1]=False
     if placed:chosen=placed;break
    for row,col,w,h in chosen:
     out[row:row+h,col:col+w]=17
     if h==2:out[row+1,col:col+w]=16
     dec[row:row+h,col:col+w]=True;assert interior[row:row+h,col:col+w].all();aps.append([name,ax,sign,int(row),int(col),w,h])
    if bridge:faces.append([ax,sign,len(chosen),[chosen[0][2],chosen[0][3]] if chosen else None])
 audit['R102']={'changed':int((out!=r101).sum()),'apertures':aps,'bridge_faces':faces};r102=out.copy();detail=np.zeros_like(safe)
 for i,p in enumerate(parts,1):
  if i not in masks:continue
  wall,roof,glass=masks[i];name=p['name'];lo,hi,l,rr,z0,z1=p['box'];height=z1-z0
  if name in SERVICE:
   for sign in (-1,1):
    face=wall&(n[...,1]*sign>.83);free=_interior(face)&~dec&~ph._near4(dec)
    if name=='fore-cold-store-crane-house' or (reefer and name.startswith('after-store')):
     vent=free&(abs(z-(z0+height*.55))<.7)&(abs(x-(lo+hi)/2)<min(1.8,(hi-lo)*.25));out[vent]=6;detail|=vent
    elif height>=3.0:
     valid=free&ph._shift(free,1,0)&(x<lo+min(3.0,(hi-lo)*.45))
     if valid.any():
      cost=(x-lo-1.7)**2+(z-z0-1.7)**2;row,col=np.unravel_index(np.where(valid,cost,np.inf).argmin(),cost.shape);out[row:row+2,col]=5;detail[row:row+2,col]=True
  if name=='wheelhouse':
   before=out.copy();running_lights(p,i,(hits,n,m['world'],wall),out,dec|~safe,strict=True);detail|=out!=before
 contact=deck&ph._near4((hits>0)|m['equipment']);out[contact]=np.maximum(1,out[contact].astype(int)-1);audit['R103']={'changed':int((out!=r102).sum()),'detail_pixels':int(detail.sum()),'contact_pixels':int(contact.sum())}
 for s in (r101,r102,out):assert np.array_equal(s!=0,base!=0);assert np.array_equal(s[m['equipment']],base[m['equipment']])
 return {'R101':r101,'R102':r102,'R103':out},audit

# Alternate last round: maintain geometry margins rather than discarding all
# shallow-storey windows on diagonals. Keep a separate output for review.
def refined(m,r,parts,heading,base,rounds,audit):
 b=rounds['R103'];out=b.copy();hits=m['hits'];n=m['normals'];x,y,z=m['world'].transpose(2,0,1);hx,hy,hz=m['loc'].transpose(2,0,1);actual=np.linalg.norm(n,axis=-1)>.5;safe=~m['equipment'];yy,xx=np.indices(b.shape);par=(xx+yy)%2;reefer=r['r89_kind']=='reefer';a=np.deg2rad(HEADING_DEGREES[heading]);co,si=np.cos(a),np.sin(a);shade=np.digitize((n[...,0]*co-n[...,1]*si)*.65+(n[...,0]*si+n[...,1]*co)*.35,[-.25,.35]);ap=[]; lights=[]
 for i,p in enumerate(parts,1):
  name=p['name'];v=(hits==i)&actual&safe;wall=v&(abs(n[...,2])<.25);roof=v&(n[...,2]>.88)
  if name in SERVICE and 'box' in p and name not in {'accommodation','aft-casing'}:
   # Utility roofs are sheet metal, not uniformly rose-coloured weather decks.
   lo,hi,l,rr,z0,z1=p['box'];d=distpoly(x,y,p.get('poly',[[lo,l],[hi,l],[hi,rr],[lo,rr]]));out[roof]=7+par[roof];out[roof&(d<.65)]=11
  if name!='wheelhouse':continue
  lo,hi,l,rr,z0,z1=p['box'];h=z1-z0;out[wall]=np.array([9,11,13])[shade[wall]];out[wall&(z<z0+.65)]=np.maximum(7,out[wall&(z<z0+.65)].astype(int)-1)
  occ=np.zeros_like(safe)
  for ax in (0,1):
   for sign in (-1,1):
    face=wall&(n[...,ax]*sign>.83);u=y if ax==0 else x;start,end=(l,rr) if ax==0 else (lo,hi)
    if not face.any():continue
    # Positive physical margin on every side; no window pixel can occupy a roof,
    # an adjacent face, the silhouette exterior, or an equipment hit.
    usable=face&(u>start+.75)&(u<end-.75)&(z>z0+.42)&(z<z1-.55)
    broad=np.ptp(xx[face])>=.85*np.ptp(u[face]);dims=[(2,2),(1,2),(2,1),(1,1)] if broad else [(1,2),(1,1)]
    pitch=3.;count=max(1,int((end-start-1.8)/pitch));stations=(start+end)/2+(np.arange(count)-(count-1)/2)*pitch
    # Short aft face gets a modest pair of windows, not a full forward bridge band.
    if ax==0 and sign>0:stations=stations[::2]
    best=None
    for w,hh in dims:
     free=usable.copy();placed=[];costsum=0
     for t in stations:
      valid=free.copy()
      for dy in range(hh):
       for dx in range(w):valid &= ph._shift(free,dy,dx)
      cost=(u-t)**2+(z-(z0+h*.55+.30*(hh-1)))**2;valid &= abs(u-t)<1.4
      if not valid.any():continue
      row,col=np.unravel_index(np.where(valid,cost,np.inf).argmin(),cost.shape)
      if not free[row:row+hh,col:col+w].all():continue
      placed.append((row,col,w,hh));costsum+=float(cost[row,col]);free[max(0,row-1):row+hh+1,max(0,col-1):col+w+1]=False
     # Reward visible glazing and repeated modules; do not favour a single 2x2 over a full row.
     score=3*len(placed)+sum(w*hh for _,_,w,hh in placed)-.25*costsum
     if best is None or score>best[0]:best=(score,placed)
    for row,col,w,hh in best[1]:
     assert usable[row:row+hh,col:col+w].all();out[row:row+hh,col:col+w]=17
     if hh==2:out[row+1,col:col+w]=16
     occ[row:row+hh,col:col+w]=True;ap.append([ax,sign,int(row),int(col),w,hh])
  lights.extend(running_lights(p,i,(hits,n,m['world'],wall),out,occ|~safe,strict=True).values())
 # A low-contrast, short physical plating line on straight shell sections only.
 # No dither on otherwise uniform white vertical plating; retain waterline and cap.
 island=next(p for p in parts if p['name']=='island');level=min(z for x,z in island['loft_profile'])-2.65;length=r['length_px'];hn=m['hnormals'];shell=(hits==0)&safe&m['eligible']&(m['hids']==1)&(abs(hn[...,1])>.72)&(abs(hn[...,2])<.32)
 shell &= (hx>length*.20)&(hx<length*.80)&(abs(hz-level)<.42)
 shell &= np.isin(b,[9,10,11,12] if reefer else [137,138,139,140,141]);shell &= ~ph._near4((m['hids']!=1)|~safe|(hits>0))
 out[shell]=b[shell]-1
 assert np.array_equal(out!=0,base!=0);assert np.array_equal(out[m['equipment']],base[m['equipment']]);rounds['R104']=out;audit['R104']={'changed':int((out!=b).sum()),'bridge_apertures':ap,'lights':lights,'plating_pixels':int(shell.sum())}
 return rounds,audit
