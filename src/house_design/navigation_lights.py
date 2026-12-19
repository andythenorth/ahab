"""Face-native port/starboard running lights on visible wheelhouse ray hits."""
import numpy as np
from .aperture_layout import clearance4, clearance8
from ..composition.decals import get as decal, paint_fitted

def face_mask(face,i,axis,sign):
 ids,norm,loc,vis=face
 return vis&(ids==i)&(norm[...,axis]*sign>.88)&(abs(norm[...,2])<.2)

def housed_centres(available):
    """A centre is eligible only if the full 3×1 stencil fits."""
    centres=np.zeros_like(available,dtype=bool)
    centres[:,1:-1]=available[:,:-2]&available[:,1:-1]&available[:,2:]
    return centres


def paint_lamp(pixels,row,col,index,face,*,mast=False):
    """Paint the complete atlas stencil atomically on the actual owner."""
    name={183:'light.port',94:'light.starboard'}[index]
    if not mast:name+='-housed'
    return paint_fitted(decal(name),pixels,row,col if mast else col-1,face=face)

def running_lights(p,i,face,pix,windows,strict=False, *, mount='lower-edge'):
 if mount=='upper-storey':
  return upper_storey_lights(p,i,face,pix,windows,strict=strict)
 if mount!='lower-edge':raise ValueError('Unknown running light mounting profile')
 # Existing Ahab wheelhouse rule: 183 port, 94 starboard, 1 backing.
 a,b,l,rr,z0,zt=p['box'];x,y,z=face[2].transpose(2,0,1);out={}
 for sign in [-1,1]:
  lateral=face_mask(face,i,1,sign);eligible=lateral&~clearance4(windows);centres=housed_centres(eligible)
  light=centres&(abs(x-a-1)<1.45)&(abs(z-z0-.68)<.73)
  if not light.any():light=centres&(x<a+min(4.5,(b-a)*.75))&(z<z0+1.7)
  if not light.any():continue
  row,col=np.unravel_index(np.where(light,(x-a-1)**2+(z-z0-.68)**2,np.inf).argmin(),light.shape)
  index=183 if sign<0 else 94
  paint_lamp(pix,int(row),int(col),index,eligible)
  out[str(sign)]=dict(light=[int(row),int(col)],backing=[int(row),int(col)-1],backings=[[int(row),int(col)-1],[int(row),int(col)+1]],palette=index)
 return out



def upper_storey_lights(p,i,face,pix,blocked,*,strict=False):
    """Use the upper side wall of supporting accommodation, clear of access.

    The requested forward/high location is a preference, not a reason to
    delete an existing door or stair. No wheelhouse or roof pixels are eligible.
    Like the legacy local painter, fit each heading to actual face ownership.
    """
    a,b,l,r,z0,zt=p['box'];x,y,z=face[2].transpose(2,0,1)
    result={}
    for sign,colour in ((-1,183),(1,94)):
        side=face_mask(face,i,1,sign)
        margin=side&(x>a+.28)&(x<b-.28)&(z>max(z0+.25,zt-3.3))&(z<zt-.12)
        targetx=a+1.2;targetz=zt-.85
        cost=(x-targetx)**2+2*(z-targetz)**2
        # Prefer full separation from every marking. In compact oblique
        # views a white stair rail may abut the light, but neither the light
        # nor its backing may clip or abut a door/window (P017).
        apertures=blocked&np.isin(pix,[2,3,16,17,18,19,70,71])
        for forbidden in (clearance8(blocked),clearance4(blocked),blocked|clearance4(apertures)):
            eligible=margin&~forbidden
            rr,cc=np.where(housed_centres(eligible))
            for k in np.argsort(cost[rr,cc],kind='stable'):
                row,col=int(rr[k]),int(cc[k])
                paint_lamp(pix,row,col,colour,eligible)
                result[str(sign)]=dict(light=[row,col],backing=[row,col-1],backings=[[row,col-1],[row,col+1]],palette=colour)
                break
            if str(sign) in result:break
    return result


def plan_pair(parts, faces, blocked, reference_x, *, tolerance=1.75, anchor_bounds=None, require_both=False, required_core=0, preferred_z=None, blocked_is_forbidden=False, full_span=False):
    """Choose a symmetric physical (x,z) light pair on one eligible component.

    parts: ordered (id, part) candidates. Each candidate must have real lateral
    face ownership. faces and blocked contain all canonical heading evidence.
    Snap to nearest compliant pixel within the physical tolerance on the same face.
    Backing must belong to the same lateral face and clear apertures.
    Visibility after later equipment is checked separately. Optional merchant
    constraints require all six lateral headings, use caller-protected masks,
    and extend the search aft.
    Every painted wall mount requires the complete housed stencil.
    """
    best=None
    for preference,(i,p) in enumerate(parts):
        a,b,l,r,z0,zt=p['box'];end=min(b-.15,max(a+4.5,reference_x+5.0))
        start=a+.15
        if full_span:end=b-.15
        if anchor_bounds is not None:
            start=max(start,anchor_bounds[0]);end=min(b-.15,anchor_bounds[1])
        xs=np.arange(start,end+.001,.20);zs=np.arange(z0+.15,zt-.14,.20)
        if not len(xs) or not len(zs):continue
        targets=np.array([(x,z) for x in xs for z in zs]);count=np.zeros(len(targets),int);core=np.zeros(len(targets),int);cost=np.zeros(len(targets));sides={sign:np.zeros(len(targets),int) for sign in (-1,1)};by={}
        for hd in sorted(faces):
            face=faces[hd]
            forbidden=blocked[hd] if blocked_is_forbidden else clearance4(blocked[hd])
            for sign in (-1,1):
                lateral=face_mask(face,i,1,sign)
                available=lateral&~forbidden
                left_map=np.zeros_like(available);left_map[:,1:]=available[:,:-1]
                right_map=np.zeros_like(available);right_map[:,:-1]=available[:,1:]
                nb_map=left_map.astype(int)+right_map.astype(int)
                required_backing=2  # the complete housed decal must fit in every painted view
                rr,cc=np.where(available&(nb_map>=required_backing))
                if not len(rr):continue
                coords=face[2][rr,cc][:,[0,2]]
                distances=((targets[:,None,:]-coords[None,:,:])**2).sum(2)
                nearest=distances.argmin(1);d=distances[np.arange(len(targets)),nearest]
                rows,cols=rr[nearest],cc[nearest];ok=d<=tolerance**2
                left=left_map[rows,cols];right=right_map[rows,cols];nb=nb_map[rows,cols]
                count+=ok;sides[sign]+=ok;cost+=np.where(ok,d,0)
                if (hd in ("NE","N","E") and sign>0) or (hd in ("SW","S","W") and sign<0):core+=ok
                by[(hd,sign)]=(rows,cols,ok,left,right)
        for k,(x,z) in enumerate(targets):
            if core[k]<required_core or not count[k] or (require_both and not all(sides[sign][k] for sign in (-1,1))):continue
            # Maximise visible compliant headings, then prefer more suitable
            # architectural roles, then keep the point near the bridge front.
            score=(-int(core[k]),preference,-int(count[k]),abs(x-reference_x)+.25*abs(z-((z0+zt)/2 if preferred_z is None else preferred_z)),float(cost[k]),float(x),float(z))
            if best is None or score<best[0]:
                locations={}
                for (hd,sign),(rows,cols,ok,left,right) in by.items():
                    if ok[k]:
                        row,col=int(rows[k]),int(cols[k])
                        backs=[col+d for d,valid in ((-1,left[k]),(1,right[k])) if valid]
                        locations.setdefault(hd,[]).append([row,col,183 if sign<0 else 94,backs])
                best=(score,dict(component=p['name'],component_id=i,x=float(x),z=float(z),locations=locations))
    return best[1] if best else None


def paint_pair(pixels,face,plan,heading):
    """Paint a planned location only on its actual current visible owner."""
    placed=[]
    if not plan or heading not in plan['locations']:return placed
    ids,_,_,vis=face
    for row,col,index,backs in plan['locations'][heading]:
        lateral=face_mask(face,plan['component_id'],1,-1 if index==183 else 1)
        if housed_centres(lateral)[row,col] and set(backs)=={col-1,col+1}:
            paint_lamp(pixels,row,col,index,lateral)
            placed.append((row,col,index,[col-1,col+1]))
    return placed
