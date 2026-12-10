"""Mail packet semantic coating; no colour-key or image-space silhouette edits."""
import numpy as np
def bulwarks(paint,ids,normals,mode):
 out=paint.copy();light=normals[...,0]*.72-normals[...,1]*.33
 outer=ids==3;inner=ids==4;cap=ids==5
 if mode=='white':
  shade=np.clip(np.floor(1.5+light*1.65),0,2).astype(int)
  out[outer]=np.array([10,12,14],np.uint8)[shade[outer]]
  out[inner]=np.array([8,10,12],np.uint8)[shade[inner]]
 out[cap]=14 if mode=='white' else 13
 return out
