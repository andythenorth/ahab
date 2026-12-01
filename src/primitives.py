"""Shared solids in native sprite coordinates."""
import numpy as np

from .hull import SCALE as S
from .mesh import _face, sweep_rings

def sweep(f,name,rs):f.extend(sweep_rings([np.array(r)/S for r in rs],'metal',name))
def box(f,name,a,b,w,z,h,y=0,front=1.1,rear=1.1):
    v=w/2;front=min(front,v*.9,(b-a)*.4);rear=min(rear,v*.9,(b-a)*.4);p=np.array([[a,-v+front],[a+front,-v],[b-rear,-v],[b,-v+rear],[b,v-rear],[b-rear,v],[a+front,v],[a,v-front]])+[0,y];sweep(f,name,[np.c_[p,np.full(len(p),zz)] for zz in (z,z+h)])
def cyl(f,name,c,r,h,axis=2):
    a=np.arange(16)*2*np.pi/16;rs=[]
    for t in (0,h):
        p=np.zeros((16,3));p[:,axis]=t;o=[i for i in range(3) if i!=axis];p[:,o[0]]=r*np.cos(a);p[:,o[1]]=r*np.sin(a);rs.append(p+np.array(c))
    sweep(f,name,rs)
def quad(f,name,a,b,c,d,out):
    for tri in ((a,b,c),(a,c,d)):
        q=_face(*(np.array(tri)/S),'metal',name,outward=out)
        if q is not None:f.append(q)
def beam(f,a,b,w):
    a,b=np.array(a),np.array(b);v=b-a;v=v/np.linalg.norm(v);u=np.array([0.,1,0]) if abs(v[1])<.9 else np.array([1.,0,0]);u-=v*(u@v);u/=np.linalg.norm(u);t=np.cross(v,u);p=np.array([u+t,u-t,-u-t,-u+t])*w/2;sweep(f,'gear',[a+p,b+p])
