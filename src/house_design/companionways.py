"""Face-native companionway planning, retaining reviewed collier projection profiles."""
import numpy as np

def stair_plan(face,x,z,box,direction):
 rr,cc=np.where(face)
 if len(rr)<9 or np.ptp(cc)<3:return None
 a,b,l,r,z0,z1=box;step=(1 if np.cov(cc,x[face])[0,1]>0 else -1)*direction;choices=[]
 for k in range(2,min(5,int(np.ptp(rr))+2)):
  for row in range(int(rr.min()),int(rr.max())-k+2):
   for col in range(int(cc.min()),int(cc.max())+1):
    path=[(row+j,col+step*j) for j in range(k)];toes=[(i,j+step) for i,j in path];pts=path+toes
    if not all(0<=j<face.shape[1] and face[i,j] for i,j in pts):continue
    if abs(z[path[0]]-z1)>1.65 or abs(z[path[-1]]-z0)>1.65:continue
    doors=[]
    for dc in range(int(cc.min())+1,int(cc.max())):
     rows=np.where(face[:,dc])[0]
     if len(rows)<2:continue
     for dh in (3,2):
      dp=[(int(rows.max())-j,dc) for j in range(dh)]
      if min(i for i,j in dp)<0:continue
      if not all(face[i,j] and face[i,j-1] and face[i,j+1] for i,j in dp):continue
      if any(abs(i-u)<=1 and abs(j-v)<=1 for i,j in dp for u,v in pts):continue
      if z[dp[-1]]>z1-.55:continue
      doors.append((abs(x[dp[0]]-(a+1.6 if direction>0 else b-1.6))-.12*dh,dp))
    door=min(doors,key=lambda v:v[0])[1] if doors else []
    cost=abs(z[path[0]]-z1)+abs(z[path[-1]]-z0)+.20*abs(x[path[-1]]-(b-1.4 if direction>0 else a+1.4))-.18*k+(0 if door else 3.5)
    choices.append((cost,path,toes,door))
 return min(choices,key=lambda v:v[0])[1:] if choices else None

def projected_stair(face,x,z,box,direction,other_door=False):
 """Adapt the same longitudinal stair to a foreshortened visible side face."""
 rr,cc=np.where(face)
 if len(rr)<7 or np.ptp(cc)<2:return None
 a,b,l,r,z0,z1=box;h=z1-z0
 # Fit the local affine face projection from ray hits, not a screen-space bbox.
 mat=np.c_[x[face],z[face],np.ones(len(rr))];coef=np.linalg.lstsq(mat,np.c_[rr,cc],rcond=None)[0]
 if abs(coef[0,0])<.12: return stair_plan(face,x,z,box,direction)
 step=(1 if coef[0,1]>0 else -1)*direction
 tops=list(zip(*np.where(face&(z>z1-1.9))));bottoms=list(zip(*np.where(face&(z<z0+1.9))));choices=[]
 for first in tops:
  for last in bottoms:
   dx=direction*(x[last]-x[first]);dz=z[first]-z[last]
   if not .40*h<dx<1.55*h or dz<.36*h:continue
   dy=last[0]-first[0];dc=last[1]-first[1];k=max(abs(dy),abs(dc))+1
   if k<3 or k>9 or dc*step<1:continue
   path=list(dict.fromkeys(zip(np.rint(np.linspace(first[0],last[0],k)).astype(int),np.rint(np.linspace(first[1],last[1],k)).astype(int))))
   toes=list(dict.fromkeys((i,j+step) for i,j in path if (i,j+step) not in path and 0<=j+step<face.shape[1] and face[i,j+step]));pts=path+toes
   if not all(0<=j<face.shape[1] and face[i,j] for i,j in pts):continue
   doors=[]
   for c in range(int(cc.min())+1,int(cc.max())):
    rows=np.where(face[:,c])[0]
    if len(rows)<2:continue
    for dh in (3,2):
     dp=[(int(rows.max())-j,c) for j in range(dh)]
     if min(i for i,j in dp)<0 or not all(face[i,j] and face[i,j-1] and face[i,j+1] for i,j in dp):continue
     if z[dp[-1]]>z1-.55 or any(abs(i-u)<=1 and abs(j-v)<=1 for i,j in dp for u,v in pts):continue
     doors.append((abs(x[dp[0]]-(a+1.6 if direction>0 else b-1.6))-.12*dh,dp))
   if not doors and not other_door:continue
   door=min(doors,key=lambda v:v[0])[1] if doors else [];cost=abs(z[first]-z1)+abs(z[last]-z0)+.5*abs(dx-dz*.866)+.15*abs(x[last]-(b-1.4 if direction>0 else a+1.4))
   choices.append((cost,path,toes,door))
 return min(choices,key=lambda v:v[0])[1:] if choices else None


def staircase(face,x,z,bounds):
 a,b,l,rr,z0,z1=bounds
 rows,cols=np.where(face)
 if len(rows)<9:return None
 # On broadside insist on exact one-column/one-row steps. On other headings
 # use the existing face-projected collier algorithm.
 coef=np.linalg.lstsq(np.c_[x[face],z[face],np.ones(len(rows))],np.c_[rows,cols],rcond=None)[0]
 if abs(coef[0,0])>=.12:return projected_stair(face,x,z,bounds,1,True)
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
