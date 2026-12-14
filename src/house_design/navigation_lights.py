"""Face-native port/starboard running lights on visible wheelhouse ray hits."""
import numpy as np
from .aperture_layout import clearance4

def face_mask(face,i,axis,sign):
 ids,norm,loc,vis=face
 return vis&(ids==i)&(norm[...,axis]*sign>.88)&(abs(norm[...,2])<.2)

def running_lights(p,i,face,pix,windows,strict=False):
 # Existing Ahab wheelhouse rule: 183 port, 94 starboard, 1 backing.
 a,b,l,rr,z0,zt=p['box'];x,y,z=face[2].transpose(2,0,1);out={}
 for sign in [-1,1]:
  lateral=face_mask(face,i,1,sign);eligible=lateral&~windows;light=eligible&(abs(x-a-1)<1.45)&(abs(z-z0-.68)<.73)
  if not strict and not light.any():light=eligible&(x<a+min(2.7,(b-a)*.45))&(z<z0+1.7)
  if not light.any():continue
  yy,xx=np.where(light);order=np.argsort((x[yy,xx]-a-1)**2+(z[yy,xx]-z0-.68)**2)
  for k in order:
   j,c=int(yy[k]),int(xx[k]);neighbors=[c0 for c0 in [c-1,c+1] if 0<=c0<pix.shape[1] and eligible[j,c0]]
   if not neighbors:continue
   back=min(neighbors,key=lambda c0:abs(x[j,c0]-(a+2)))
   pix[j,c]=183 if sign<0 else 94;pix[j,back]=1;out[str(sign)]=dict(light=[j,c],backing=[j,back],palette=183 if sign<0 else 94);break
  if not strict and str(sign) not in out:
   k=order[0];j,c=int(yy[k]),int(xx[k]);pix[j,c]=183 if sign<0 else 94;out[str(sign)]=dict(light=[j,c],backing=None,palette=183 if sign<0 else 94)
 return out



def plan_pair(parts, faces, blocked, reference_x, *, tolerance=1.75, min_backing=1, preferred_backing=2, anchor_bounds=None, require_both=False):
    """Choose a symmetric physical (x,z) light pair on one eligible component.

    parts: ordered (id, part) candidates. Each candidate must have real lateral
    face ownership. faces and blocked contain all canonical heading evidence.
    Snap to nearest compliant pixel within the physical tolerance on the same face.
    Backing must belong to the same lateral face and clear apertures.
    Visibility after later equipment is checked separately.
    """
    if not 0 <= min_backing <= preferred_backing <= 2:
        raise ValueError("Invalid backing requirements")
    best=None
    for preference,(i,p) in enumerate(parts):
        a,b,l,r,z0,zt=p['box'];end=min(b-.15,max(a+4.5,reference_x+5.0))
        start=a+.15
        if anchor_bounds is not None:
            start=max(start,anchor_bounds[0]);end=min(b-.15,anchor_bounds[1])
        xs=np.arange(start,end+.001,.20);zs=np.arange(z0+.15,zt-.14,.20)
        if not len(xs) or not len(zs):continue
        targets=np.array([(x,z) for x in xs for z in zs]);count=np.zeros(len(targets),int);core=np.zeros(len(targets),int);cost=np.zeros(len(targets));backing_score=np.zeros(len(targets),int);sides={sign:np.zeros(len(targets),int) for sign in (-1,1)};by={}
        for hd in sorted(faces):
            face=faces[hd]
            forbidden=clearance4(blocked[hd])
            for sign in (-1,1):
                lateral=face_mask(face,i,1,sign)
                available=lateral&~forbidden
                left_map=np.zeros_like(available);left_map[:,1:]=available[:,:-1]
                right_map=np.zeros_like(available);right_map[:,:-1]=available[:,1:]
                nb_map=left_map.astype(int)+right_map.astype(int)
                rr,cc=np.where(available&(nb_map>=min_backing))
                if not len(rr):continue
                coords=face[2][rr,cc][:,[0,2]]
                distances=((targets[:,None,:]-coords[None,:,:])**2).sum(2)
                nearest=distances.argmin(1);d=distances[np.arange(len(targets)),nearest]
                rows,cols=rr[nearest],cc[nearest];ok=d<=tolerance**2
                left=left_map[rows,cols];right=right_map[rows,cols];nb=nb_map[rows,cols]
                count+=ok;sides[sign]+=ok;cost+=np.where(ok,d,0)
                backing_score+=np.where(ok,np.minimum(nb,preferred_backing),0)
                if (hd in ("NE","N","E") and sign>0) or (hd in ("SW","S","W") and sign<0):core+=ok
                by[(hd,sign)]=(rows,cols,ok,left,right)
        for k,(x,z) in enumerate(targets):
            if not count[k] or (require_both and not all(sides[sign][k] for sign in (-1,1))):continue
            # Maximise visible compliant headings, then prefer more suitable
            # architectural roles, then keep the point near the bridge front.
            score=(-int(core[k]),preference,-int(count[k]),-int(backing_score[k]),abs(x-reference_x)+.25*abs(z-(z0+zt)/2),float(cost[k]),float(x),float(z))
            if best is None or score<best[0]:
                locations={}
                for (hd,sign),(rows,cols,ok,left,right) in by.items():
                    if ok[k]:
                        row,col=int(rows[k]),int(cols[k])
                        backs=[col+d for d,valid in ((-1,left[k]),(1,right[k])) if valid]
                        locations.setdefault(hd,[]).append([row,col,183 if sign<0 else 94,backs[:preferred_backing]])
                best=(score,dict(component=p['name'],component_id=i,x=float(x),z=float(z),locations=locations))
    return best[1] if best else None


def paint_pair(pixels,face,plan,heading):
    """Paint a planned location only on its actual current visible owner."""
    placed=[]
    if not plan or heading not in plan['locations']:return placed
    ids,_,_,vis=face
    for row,col,index,backs in plan['locations'][heading]:
        lateral=face_mask(face,plan['component_id'],1,-1 if index==183 else 1)
        if lateral[row,col]:
            actual=[back for back in backs if lateral[row,back]]
            for back in actual:pixels[row,back]=1
            pixels[row,col]=index
            placed.append((row,col,index,actual))
    return placed
