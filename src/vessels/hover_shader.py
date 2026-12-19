from src.composition.decals import paint_glazing
from types import SimpleNamespace

import numpy as np

from ..mesh import sweep_rings, trace
from ..sprites import CAM, HEAD, RIGHT, S, UP, xx, yy
from . import hover_geometry as old
from .hover_geometry import block, duct, loft

PAINT={'skirt':[1,2,3,4],'hull':[198,200,202,204],'deck':[32,33,34,35],'wall':[8,10,12,14],'roof':[18,20,22,23],'pilot-roof':[124,125,126,127],'glass':[128,130],'duct':[54,56,58,59],'inner':[88,89,90,91],'vent':[24,25,26],'pylon':[96,98,100,102],'nacelle':[96,98,100,102],'blade':[5,6,7],'hub':[5,6,7],'ramp':[70,72,74,75],'cargo':[97,99,101,103]}
# Strong plan-view facets, vertical window-bearing sides, deliberately few surfaces.
def cabin_shape(f,name,a,b,y,w,z,h,front,rear,shoulder=0):
    # Eight-vertex outline. Front is negative x. Corners are explicit, not tiny bevels.
    def ring(aa,bb,ww,zz):
        half=ww/2; ff=min(front,(bb-aa)*.32,half*.83); rr=min(rear,(bb-aa)*.28,half*.78)
        return np.array([[bb,half-rr,zz],[bb-rr,half,zz],[aa+ff,half,zz],[aa,half-ff,zz],[aa,-half+ff,zz],[aa+ff,-half,zz],[bb-rr,-half,zz],[bb,-half+rr,zz]])/S+np.array([0,y/S,0])
    # Narrow roof shoulder only on high structures; glazing remains on vertical faces.
    rings=[ring(a,b,w,z),ring(a,b,w,z+h-shoulder)] if shoulder else [ring(a,b,w,z),ring(a,b,w,z+h)]
    if shoulder:rings.append(ring(a+.65,b-.45,w-1.1,z+h))
    f.extend(sweep_rings(rings,'metal',name))

def nacelle(f,name,x,y,z,D):
    # Longitudinal pod: substantial broadside silhouette and direct support under the duct.
    ang=np.arange(12)*2*np.pi/12
    rings=[]
    for t,w,h in [(-.87,.35,.30),(-.62,.85,.78),(-.18,1.,1.),(.30,.86,.84),(.47,.52,.5)]:
        rings.append(np.c_[np.full(12,x+t*D),y+D*.33*w*np.cos(ang),z+D*.25*h*np.sin(ang)]/S)
    f.extend(sweep_rings(rings,'metal',name+'-nacelle'))

# Individual designs, not scaled duplicates. Cockpit is a distinct shaped volume.
ARCH={
 '44A-single':[('pilot',.12,.34,0,.62,.25,5.6,2.4,1.0,0),('cabin',.31,.72,0,.76,.25,4.2,1.1,2.0,0)],
 '44B-twin':[('pilot',.12,.40,0,.72,.25,5.2,3.1,1.0,0),('cabin-tail',.37,.65,0,.64,.25,3.8,1.0,2.0,0)],
 '64A-passenger':[('pilot',.10,.29,0,.68,.25,6.3,3.5,1.1,.65),('cabin',.25,.72,0,.78,.25,4.8,1.4,3.1,.65)],
 '64B-utility':[('pilot',.13,.36,0,.64,.25,6.2,3.4,1.1,.65),('cabin-tail',.33,.50,0,.72,.25,3.7,1.0,2.2,0)],
 '80A-island':[('cabin',.14,.70,0,.79,.25,4.9,2.8,3.3,.65),('pilot',.14,.32,0,.58,5.0,3.1,3.2,1.5,0),('cabin-tail',.68,.77,0,.60,.25,3.5,1.0,2.2,0)],
 '80B-vehicle':[('vehicle-port',.16,.77,-.30,.22,.25,6.0,1.1,1.1,0),('vehicle-starboard',.16,.77,.30,.22,.25,6.0,1.1,1.1,0),('vehicle-roof',.16,.77,0,.82,6.15,1.5,2.1,2.1,0),('pilot',.22,.41,0,.60,7.6,3.2,3.1,1.4,0)],
 '96A-channel':[('vehicle-port',.13,.86,-.205,.21,.25,6.2,1.1,1.1,0),('vehicle-starboard',.13,.86,.205,.21,.25,6.2,1.1,1.1,0),('vehicle-roof',.13,.86,0,.62,6.35,1.6,2.3,2.3,0),('cabin',.22,.70,0,.53,7.9,3.5,2.2,3.5,.65),('pilot',.17,.32,0,.54,7.9,5.0,3.0,1.6,.65)],
 '96B-coastal':[('pilot',.10,.27,0,.67,.25,6.6,4.1,1.0,.65),('cabin',.25,.62,0,.76,.25,5.0,2.0,2.8,.65),('cabin-tail',.60,.76,0,.60,.25,3.7,1.1,2.8,0)]}
ASSEMBLIES=ARCH

def build(r):
 L,B=r['L'],r['B'];z=(4.5 if L<64 else 5.2 if L<96 else 6)+2.5
 base=old.build(r)[0];f=base.copy()
 for name,a,b,y,w,dz,h,fr,rr,sh in ARCH[r['id']]:cabin_shape(f,name,L*a,L*b,B*y,B*w,z+dz,h,fr,rr,sh)
 if 'vehicle' in r['id'] or 'channel' in r['id']:
  block(f,'ramp',2.6,L*(.30 if 'vehicle' in r['id'] else .24),0,B*(.37 if 'vehicle' in r['id'] else .19),z+.24,.65,.45)
 body=f.copy();D=r['D'];count=r['fans'];fy=B*(.35 if count==4 else .25)
 coords=[(L*.84,0)] if count==1 else [(L*(.83 if count==4 else .84),-fy),(L*(.83 if count==4 else .84),fy)]
 if count==4:coords += [(L*.42,-fy),(L*.42,fy)]
 for i,(x,y) in enumerate(coords):
  radius=D/2;top=z+r['fh'];name=f'fan{i}'
  # Broad tapered machinery root supports the pod rather than a thin pedestal.
  loft(f,name+'-pylon',[(D*1.08,D*.56,1.15,z+.16),(D*.79,D*.48,.9,top-radius+.8)],x-D*.17,y)
  nacelle(f,name,x,y,top-radius*.58,D)
  duct(f,name,x,y,top,radius,1.25 if D<10 else 1.6,6.4 if D<10 else 7.4)
 return base,body,f

def shade(r,m,heading,scale,*,paint=None,surface_data=False):
 paint=PAINT if paint is None else paint
 L=r['L'];c=np.array([L/2/S,0,0]);a=np.radians(HEAD[heading]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
 v=m.vertices.copy();n=m.normals.copy();v[:,:,0]=c[0]+(v[:,:,0]-c[0])*scale;n[:,:,0]/=scale
 for i,name in enumerate(m.component_names,1):
  if name.startswith('fan'):
   mask=m.component_ids==i;x=(r['fan_positions'][int(name[3])][0] if 'fan_positions' in r else L*(.42 if int(name[3])>=2 else .83 if r['fans']==4 else .84))/S
   v[mask,:,0]=c[0]+(x-c[0])*scale+(m.vertices[mask,:,0]-x);n[mask]=m.normals[mask]
 v=(v-c)@rot.T+c;n/=np.linalg.norm(n,axis=2,keepdims=True);n=n@rot.T;orig=np.array([c[0],0,.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
 dep,n,_,ids=trace(SimpleNamespace(vertices=v,normals=n,materials=m.materials,component_ids=m.component_ids),orig,-CAM,affine_grid=True)
 vis=np.isfinite(dep);loc=(orig-np.where(vis,dep,0)[...,None]*CAM-c)@rot;loc[...,0]/=scale;loc=(loc+c)*S;ln=n@rot
 light=np.clip((n[...,0]*.5+n[...,1]*.25+n[...,2]*.85+.85)/1.85,0,1);p=np.zeros(ids.shape,np.uint8);windows=np.zeros_like(p);vents=np.zeros_like(p)
 def apply(mask,kind,tone=light):
  ramp=np.array(paint[kind],np.uint8);q=np.clip(np.floor(tone*len(ramp)),0,len(ramp)-1).astype(int);p[mask]=ramp[q[mask]]
 for i,name in enumerate(m.component_names,1):
  mask=ids==i;kind=name.split('-')[-1] if name.startswith('fan') else name
  if not np.any(mask):continue
  if kind=='skirt':
   h=4.5 if L<64 else 5.2 if L<96 else 6;zt=loc[...,2]/h;soft=np.clip(1-abs(zt-.57)*1.7,0,1)
   apply(mask,'skirt',np.clip(light*.43+soft*.57,0,1));p[mask&(zt<.14)]=1
  elif kind in paint:
   apply(mask,kind)
   if kind=='inner':
    apply(mask,kind,light*.65)
   if kind=='pylon':
    anchor=r['fan_positions'][int(name[3])][0] if 'fan_positions' in r else L*(.42 if int(name[3])>=2 else .83 if r['fans']==4 else .84)
    local_x=anchor+(loc[...,0]-anchor)*scale
    vv=m.vertices[m.component_ids==i].reshape(-1,3)*S
    lo=vv.min(axis=0);hi=vv.max(axis=0)
    # A single substantial side grille, no tiny slats or geometric vents.
    sel=mask&(abs(ln[...,1])>.80)&(local_x>lo[0]+1.3)&(local_x<hi[0]-1.4)&(loc[...,2]>lo[2]+.75)&(loc[...,2]<min(hi[2]-.45,lo[2]+2.55))
    vents[sel]=np.where(light[sel]>.48,26,24)
   if kind in ('deck','ramp') and 'vehicle-roof' in m.component_names:
    # Deliberate ambient shadow inside actual roofed load passage; no decal door.
    spec=next(q for q in r.get('assembly',ASSEMBLIES.get(r['id'],[])) if q[0]=='vehicle-roof')
    inner_width=r['B']*r.get('passage_halfwidth',.19 if 'vehicle' in r['id'] else .10)
    inside=mask&(loc[...,0]>L*spec[1]+.4)&(loc[...,0]<L*spec[2]-.4)&(abs(loc[...,1])<inner_width)
    p[inside]=paint[kind][0]
  else:
   pilot=name in ('pilot','pilot-port','pilot-starboard');roof=mask&(ln[...,2]>.66);wall=mask&~roof
   apply(wall,'pylon' if name=='aft-machine-house' else 'wall',np.clip(light*.85+.07,0,1));apply(roof,'pilot-roof' if pilot else 'roof',np.clip(light*.76+.1,0,1))
   if name=='aft-machine-house':
    verts=m.vertices[m.component_ids==i].reshape(-1,3)*S;lo=verts.min(axis=0);hi=verts.max(axis=0)
    u=(loc[...,0]-lo[0])*scale;span=(hi[0]-lo[0])*scale
    sel=wall&(abs(ln[...,1])>.88)&(u>2)&(u<span-2)&(loc[...,2]>lo[2]+1.4)&(loc[...,2]<lo[2]+3.8)&((u-2)%7<4.5)
    vents[sel]=np.where(light[sel]>.48,26,24)
    continue
   if name in ('vehicle-roof','freight-shed','machine-house') or (surface_data and name.startswith('machine-house-')):continue
   verts=m.vertices[m.component_ids==i].reshape(-1,3)*S;lo=verts.min(axis=0);hi=verts.max(axis=0);top=hi[2];height=top-lo[2]
   side=abs(ln[...,1])>.88;fore=ln[...,0]<-.42 if pilot else ln[...,0]<-.88;back=ln[...,0]>.88;vertical=abs(ln[...,2])<.20
   zlo=top-min(height-.55,3.65 if pilot else 2.55);zhi=top-(.80 if pilot else .72)
   if zhi-zlo<.65:continue
   u=(loc[...,0]-lo[0])*scale;span=(hi[0]-lo[0])*scale;uy=loc[...,1]-lo[1];width=hi[1]-lo[1];pitch=3.6 if pilot else (5.2 if name=='cabin-tail' else 4.5)
   sidewin=side&(u>.85)&(u<span-.85)&((u-.85)%pitch<pitch-1.35)
   if pilot:sidewin=side&(u>.6)&(u<span-.65)&((u<span*.50)|((u-.6)%4.0<2.6))
   endwin=(fore|(back&(pilot or (name=='cabin' and r['id']=='44A-single'))))&(uy>.8)&(uy<width-.8)&((uy-.8)%4.2<3.05)
   if pilot:endwin=fore&(uy>.55)&(uy<width-.55)&((abs(uy-width/2)>.55)|(width<8)) | (back&(uy>.9)&(uy<width-.9)&((uy-.9)%4.2<2.5))
   if name.startswith('vehicle-'):endwin &= False;sidewin &= (loc[...,2]>top-1.8)&(u<span*.58)
   if name=='cabin-tail' and 'utility' in r['id']:sidewin &= (u<span*.60)
   
   style=r.get('window_style','wraparound')
   if style=='small-panes':
    zlo=max(zlo,top-2.15);sidewin=side&(u>1)&(u<span-1)&((u-1)%4.4<2.0);endwin=(fore|back)&(uy>1)&(uy<width-1)&((uy-1)%4<1.9)
   elif style=='divided':
    sidewin=side&(u>.9)&(u<span-.9)&((u-.9)%3.8<2.4);endwin=(fore|back)&(uy>.8)&(uy<width-.8)&((uy-.8)%3.7<2.4)
   elif style=='ribbon':
    sidewin=side&(u>1.1)&(u<span-1.1)&((u-1.1)%7<5.5)
   sel=wall&vertical&(loc[...,2]>zlo)&(loc[...,2]<zhi)&(sidewin|endwin);paint_glazing(windows,sel,ln,heading=heading)
 assert np.array_equal(p!=0,vis)
 if surface_data:return p,ids,vents,windows,loc,ln,light
 return p,np.where(windows!=0,windows,np.where(vents!=0,vents,p)).astype(np.uint8),ids,vents,windows

