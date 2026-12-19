"""Semantic ray hits for the authored, render-clipped RoPax hulls."""
import math
from types import SimpleNamespace
from src.house_design.material_profiles import checkerboard
from ..composition import materials
import numpy as np
from .structure_shader import legacy_house_tones
from ..hull import SCALE, W, H, HEADING_DEGREES
from ..mesh import trace
from .. import pixel_hints, hull_surface_cache
CAM=np.array([math.sqrt(.75)/math.sqrt(2),-math.sqrt(.75)/math.sqrt(2),.5]);RIGHT=np.array([1.,1.,0.])/math.sqrt(2);UP=np.cross(CAM,RIGHT)
xx,yy=np.meshgrid((np.arange(W)+.5-W/2)/SCALE,(H/2-np.arange(H)-.5)/SCALE)
SEM={'hull':1,'deck':2,'bulwark-inner':4,'bulwark-cap':5,'ramp-deck':6,'ramp-inner':7,'ramp-cap':8,'tunnel-ceiling':9,'tunnel-back':10,'tunnel-lip':11}

def ray_hits(s,m,idx,hd,semantic=False):
 n=s['length_px'];centre=np.array([n/(2*SCALE),s['beam']/2,0.]);orig=np.array([*centre[:2],.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
 scale=next(v['scale'] for v in idx['sprites'] if v['heading']==hd);a=math.radians(HEADING_DEGREES[hd]);c,b=math.cos(a),math.sin(a);rot=np.array([[c,-b,0],[b,c,0],[0,0,1.]])
 v=m.vertices.copy();v[:,:,0]=centre[0]+(v[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True)
 sid=np.array([SEM[m.component_names[i-1]] for i in m.component_ids]) if semantic else m.component_ids;tm=SimpleNamespace(vertices=(v-centre)@rot.T+centre,normals=nn@rot.T,materials=m.materials,component_ids=sid)
 depth,norm,_,ids=trace(tm,orig,-CAM,affine_grid=True);hit=orig-np.where(ids!=0,depth,0)[...,None]*CAM;loc=(hit-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*SCALE;x,y,z=loc.transpose(2,0,1);normlocal=norm@rot
 return depth,ids,norm,normlocal,loc

def trace_heading(s,m,idx,cfg,hd,cache_key=None):
 n=s["length_px"]
 depth,ids,norm,normlocal,loc=hull_surface_cache.maps(cache_key,hd,lambda:ray_hits(s,m,idx,hd,True))
 x,y,z=loc.transpose(2,0,1)
 translated=np.choose(ids.clip(0,11),[0,1,2,3,4,5,2,4,5,4,4,4]);base=pixel_hints.paint(translated,norm,loc,s['draft']*SCALE,cfg['TOP'],grey=True,heading=hd,generation=3)
 parity=checkerboard(ids.shape);deck=ids==6;shadow=np.clip((x-cfg['START']*n)/(11*n/128),0,1);base[deck]=(3+np.floor(shadow[deck]*3).astype(int)+parity[deck]);base[ids==7]=4;base[ids==8]=9;base[np.isin(ids,[9,10,11])]=3
 raw=np.zeros(ids.shape,np.uint8);raw[ids!=0]=np.clip(np.floor(7+3*(norm[ids!=0]@np.array([.4,-.3,.8]))),4,12).astype(np.uint8)
 bh=3.3+(n-64)*.9/64;forebh=1.9+(n-64)*.4/64
 bottom=cfg['TOP']-(forebh+(bh-forebh)*np.clip((x/n-.265)/.025,0,1));white=(ids==1)&(z>=bottom)&(z<=cfg['TOP']+.01)&(x<=cfg['START']*n+.01)&(abs(normlocal[...,2])<.75)
 sh=legacy_house_tones(normlocal);band=base.copy();materials.get("house.white").apply(band,white,normals=normlocal)
 side=white&(abs(normlocal[...,1])>.65)&(abs(normlocal[...,2])<.55)
 return dict(loc=loc,normlocal=normlocal,depth=depth,ids=ids,x=x,z=z,side=side,base=base,raw=raw,band=band)

def module_mask(d,start,w,g,count,z0,z1):
 return [d['side']&(d['x']>=start+j*(w+g))&(d['x']<start+j*(w+g)+w)&(d['z']>=z0)&(d['z']<z1) for j in range(count)]

def rect_info(mask):
 y,x=np.where(mask)
 if not len(x):return [0,0,0,None,None]
 return [int(len(x)),int(x.max()-x.min()+1),int(y.max()-y.min()+1),int(y.min()),int(x.min())]

def apply(d,minor,major):
 p=d['band'].copy();allowed=np.zeros(p.shape,bool)
 for mod in (minor,major):
  if mod is None:continue
  for mask in module_mask(d,mod['start'],mod['width'],mod['gap'],mod['count'],mod['z0'],mod['z1']):p[mask]=4 if mod is minor else 3;allowed|=mask
 assert np.array_equal(p!=0,d['ids']!=0);assert np.array_equal(p[d['ids']!=1],d['base'][d['ids']!=1]);assert np.array_equal(p[~allowed],d['band'][~allowed]);return p

def trace_house(s,m,idx,hd):
    depth,ids,_,local,loc=ray_hits(s,m,idx,hd)
    return depth,ids,local,loc
