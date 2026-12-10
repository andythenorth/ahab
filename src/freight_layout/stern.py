import numpy as np
from src.hull import hull_rings,SCALE,HEADING_DEGREES
from src.house_design.decals import _interior
TARGETS={80:(.40,.53),96:(.36,.50),112:(.37,.51),128:(.35,.49)}
def stern(r,s,mode):
 n=r['length_px'];cab=next(p for p in r['preview_parts'] if p['name']=='aft-promenade-house');rings=np.asarray(hull_rings(s))*SCALE;rx=rings[:,0,0];rz=rings[:,0,2];left=rings[:,0,1];right=rings[:,-1,1];cy=s['beam']*SCALE/2
 deck=lambda x:float(np.interp(x,rx,rz));half=lambda x:float((np.interp(x,rx,right)-np.interp(x,rx,left))/2)
 lo,hi=cab['box'][:2];g=r['frozen_freight_gear'];bb=cab['box'];height={80:2.2,96:2.4,112:2.55,128:2.7}[n]
 w=min(min(half(x)-1.2 for x in np.linspace(lo,hi,17)),s['beam']*SCALE*.31);bb[2:4]=[cy-w,cy+w];bb[4]=min(deck(x) for x in [lo,hi])-.12;bb[5]=bb[4]+height;cab['ch']=.2
 if mode=='flat':return r
 knots=np.unique(np.r_[lo,rx[(rx>lo)&(rx<n)],n]);top=deck(n)+height;sweep=[]
 for x in knots:
  l=float(np.interp(x,rx,left));rr=float(np.interp(x,rx,right));z=deck(x)-.35;sweep.append([[x,l,z],[x,rr,z],[x,rr,top],[x,l,top]])
 arr=np.asarray(sweep);cab.update(name='enclosed-poop',sweep=arr.tolist(),box=[lo,n,float(arr[...,1].min()),float(arr[...,1].max()),float(arr[...,2].min()),top],ch=0,window=False);cab.pop('poly',None)
 foot=next((q for q in g['gear_solids'] if q['name']=='stern-mast-foot'),None)
 if foot:
  mx=sum(foot['box'][:2])/2;dz=top-deck(mx);foot['box'][4]+=dz;foot['box'][5]+=dz
  for line in g['mast_lines']+g['gear_lines']:
   if abs(line[0][0]-mx)<.08 and abs(line[1][0]-mx)<.08:
    for pt in line[:2]:pt[2]+=dz
 vx=lo+1.8
 for sign in (-1,1):
  vy=cy+sign*min(half(vx)-1.4,2.3);r['preview_parts'].append(dict(name=f'poop-vent-{sign}',cylinder=[vx,vy,top-.08,.62,1.65],segments=12,fixed=False,smooth=True))
 r['study_poop']={'front':lo,'top':top,'height':height,'outline_knots':len(knots)};return r

def poop_finish(m,r,ps,h,pix):
 ids=m['hits'];norm=m['normals'];x,y,z=m['world'].transpose(2,0,1);safe=~m['equipment'];par=np.indices(pix.shape).sum(0)%2;reefer=r['r89_kind']=='reefer';port=0;roofcount=0
 for i,p in enumerate(ps,1):
  v=(ids==i)&safe&(np.linalg.norm(norm,axis=-1)>.5)
  if p['name']=='enclosed-poop':
   lo,hi,l,rr,z0,top=p['box'];roof=v&(norm[...,2]>.88);wall=v&(abs(norm[...,2])<.25);a=np.deg2rad(HEADING_DEGREES[h]);co,si=np.cos(a),np.sin(a);q=np.digitize((norm[...,0]*co-norm[...,1]*si)*.65+(norm[...,0]*si+norm[...,1]*co)*.35,[-.25,.35]);pix[wall]=np.array([10,12,14])[q[wall]];pix[roof]=np.array([5,6] if reefer else [41,42])[par[roof]];pix[roof&~_interior(roof)]=13;roofcount=int(roof.sum());placed=[]
   for sign in (-1,1):
    face=wall&(norm[...,1]*sign>.50)&(x>lo+.8)&(x<hi-1.0)&(z>top-r['study_poop']['height']-.2)&(z<top-.65)
    for t in np.arange(lo+1.65,hi-1.1,3.2):
     avail=face&(abs(x-t)<1.15);cost=(x-t)**2+2*(z-(top-1.55))**2
     if not avail.any():continue
     row,col=np.unravel_index(np.where(avail,cost,np.inf).argmin(),cost.shape)
     if any(max(abs(row-u),abs(col-v))<2 for u,v in placed):continue
     pix[row,col]=6;placed.append((row,col));port+=1
  elif p['name'].startswith('poop-vent-'):
   pix[v&(norm[...,2]>.7)]=7;pix[v&(norm[...,2]<=.7)]=11
 return pix,{'ports':port,'roof_pixels':roofcount}
