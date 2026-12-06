"""Face-native port/starboard running lights on visible wheelhouse ray hits."""
import numpy as np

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

