import numpy as np
from src import pixel_hints as ph
from src.hull import HEADING_DEGREES
from src.house_design.barge_reviewed_decals import distpoly
from .materials import SERVICE

def corrections(m,r,parts,heading,base,rounds,audit):
 b=rounds['R104'];out=b.copy();hits=m['hits'];n=m['normals'];x,y,z=m['world'].transpose(2,0,1);safe=~m['equipment'];actual=np.linalg.norm(n,axis=-1)>.5;yy,xx=np.indices(b.shape);par=(xx+yy)%2;reefer=r['r89_kind']=='reefer';a=np.deg2rad(HEADING_DEGREES[heading]);co,si=np.cos(a),np.sin(a);shade=np.digitize((n[...,0]*co-n[...,1]*si)*.65+(n[...,0]*si+n[...,1]*co)*.35,[-.25,.35]);names={p['name']:(i,p) for i,p in enumerate(parts,1)}
 def mask(i):return (hits==i)&actual&safe
 def body(i,p):
  wall=mask(i)&(abs(n[...,2])<.25);out[wall]=np.array([9,11,13])[shade[wall]];foot=wall&(z<p['box'][4]+.65);out[foot]=np.maximum(7,out[foot].astype(int)-1);return wall
 # R105: distinctive, bounded roof fields. Reefer stays achromatic.
 roofs=[]
 for i,p in enumerate(parts,1):
  if p['name'] not in SERVICE or 'box' not in p:continue
  lo,hi,l,rr,z0,z1=p['box'];roof=mask(i)&(n[...,2]>.88);d=distpoly(x,y,p.get('poly',[[lo,l],[hi,l],[hi,rr],[lo,rr]]));out[roof]=np.asarray([7,8] if reefer else [42,43])[par[roof]];out[roof&(d<.65)]=11;roofs.append([p['name'],int(roof.sum())])
 rounds['R105']=out.copy();audit['R105']={'roofs':roofs}
 # R106: one actual command deck; upper crown is command deck where present.
 crown='crown-bridge' in names;active='crown-bridge' if crown else 'wheelhouse';ap=[];glazing=np.zeros_like(safe)
 for name in ('wheelhouse','crown-bridge'):
  if name not in names:continue
  i,p=names[name];wall=body(i,p);lo,hi,l,rr,z0,z1=p['box'];h=z1-z0
  isbridge=name==active
  for ax in (0,1):
   for sign in (-1,1):
    if ax==0 and sign>0:continue # no invented aft bridge band
    face=wall&(n[...,ax]*sign>.83);u=y if ax==0 else x;start,end=(l,rr) if ax==0 else (lo,hi)
    if not face.any():continue
    usable=face&(u>start+.75)&(u<end-.75)&(z>z0+.42)&(z<z1-.50)
    broad=np.ptp(xx[face])>=.85*np.ptp(u[face]);dims=([(2,2),(1,2),(2,1),(1,1)] if broad else [(1,2),(1,1)]) if isbridge else [(1,1)]
    pitch=3.0 if isbridge else 4.4;count=max(1,int((end-start-1.8)/pitch));stations=(start+end)/2+(np.arange(count)-(count-1)/2)*pitch
    if not isbridge and ax==0:stations=stations[::2]
    best=(-1e9,[])
    for w,hh in dims:
     free=usable.copy();placed=[];costsum=0
     for t in stations:
      valid=free.copy()
      for dy in range(hh):
       for dx in range(w):valid &= ph._shift(free,dy,dx)
      targetz=z1-min(1.35,h*.44)+.25*(hh-1) if isbridge else z0+h*.48
      cost=(u-t)**2+1.8*(z-targetz)**2;valid &= abs(u-t)<1.4
      if not valid.any():continue
      row,col=np.unravel_index(np.where(valid,cost,np.inf).argmin(),cost.shape)
      if not free[row:row+hh,col:col+w].all():continue
      placed.append((row,col,w,hh));costsum+=float(cost[row,col]);free[max(0,row-1):row+hh+1,max(0,col-1):col+w+1]=False
     score=3*len(placed)+sum(w*hh for _,_,w,hh in placed)-.3*costsum
     if score>best[0]:best=(score,placed)
    for row,col,w,hh in best[1]:
     assert usable[row:row+hh,col:col+w].all();out[row:row+hh,col:col+w]=17 if isbridge else 7
     if hh==2:out[row+1,col:col+w]=16
     glazing[row:row+hh,col:col+w]=True;ap.append([name,ax,sign,int(row),int(col),w,hh])
 # remove pre-existing lights on all structure hits, including wing, before new mounts
 for i,p in enumerate(parts,1):
  if 'box' not in p or p['name'] not in ('wheelhouse','crown-bridge','bridge-wing','accommodation'):continue
  wall=mask(i)&(abs(n[...,2])<.25);old=wall&np.isin(out,[94,183]);out[old]=np.array([9,11,13])[shade[old]]
 rounds['R106']=out.copy();audit['R106']={'active_bridge':active,'apertures':ap}
 # R107: use physical wing edge or directly underlying accommodation upper wall.
 # Never use glazing wall. Reserve full 8-neighbour clearance to all existing windows.
 lights=[];window=glazing|((hits>0)&np.isin(out,[16,17,18,19]));blocked=window.copy()
 for dy in (-1,0,1):
  for dx in (-1,0,1):blocked|=ph._shift(window,dy,dx)
 if 'bridge-wing' in names:
  wi,wp=names['bridge-wing'];a0,b0,l0,r0,z0,z1=wp['box']
  for sign in (-1,1):
   placed=False
   for name in ('bridge-wing','accommodation'):
    if name not in names:continue
    i,p=names[name];lo,hi,l,rr,zz,zt=p['box'];edge=l if sign<0 else rr;wingedge=l0 if sign<0 else r0
    if abs(edge-wingedge)>1.0:continue
    wall=mask(i)&(n[...,1]*sign>.83)&(abs(n[...,2])<.25);targetx=a0+1.15;targetz=(z0+z1)/2 if name=='bridge-wing' else zt-.72
    avail=wall&~blocked&(abs(x-targetx)<1.9)&(abs(z-targetz)<(.6 if name=='bridge-wing' else .8))&(x>a0+.35)&(x<b0-.5)
    if not avail.any():continue
    score=(x-targetx)**2+2*(z-targetz)**2;row,col=np.unravel_index(np.where(avail,score,np.inf).argmin(),score.shape)
    # Single luminous pixel; no black backing where it would erase structural edge or glazing.
    out[row,col]=183 if sign<0 else 94;lights.append([name,sign,int(row),int(col)]);placed=True;break
 rounds['R107']=out.copy();audit['R107']={'lights':lights,'window_adjacent':int((np.isin(out,[94,183])&(hits>0)&blocked&~np.isin(base,[94,183])).sum())}
 for key in ('R105','R106','R107'):
  assert np.array_equal(rounds[key]!=0,base!=0);assert np.array_equal(rounds[key][m['equipment']],base[m['equipment']])
 return rounds,audit
