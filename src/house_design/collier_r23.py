"""Reviewed R23 collier roof and mast grammar, with retained study modes."""
import numpy as np
from shapely.geometry import box
from .operations import footprint,top,bottom
from ..deck_gear import rect
MODES={'control':(None,False,False,None),'R-roof':('rich',False,False,None),'G-roof':('grey',False,False,None),'B-bridge':('rich',True,True,None),'C-cargo':('rich',False,True,'forward'),'D-combined':('rich',True,True,'forward'),'E-aft':('grey',False,True,'aft'),'F-combined-grey':('grey',True,True,'aft'),'J-charcoal':('tonal-grey',False,True,'aft'),'K-tall-bridge':('tonal-rich',True,True,None),'L-combined':('tonal-rich',True,True,'aft'),'M-bridge-grey':('tonal-grey',True,True,None),'P-roof-mast':('tonal-rich',True,True,None),'Q-combined':('tonal-rich',True,True,'aft'),'T-charcoal':('tonal-grey',True,True,'aft')}
FROZEN_MODES={80:("P-roof-mast",),96:("P-roof-mast","Q-combined","T-charcoal"),112:("Q-combined","T-charcoal"),128:("Q-combined","T-charcoal")}

def prepare(r,mode,n):
 colour,bridge,greeble,cargo=MODES[mode];r.update(r23_mode=mode,r23_size=n)
 roof=max((p for p in r['preview_parts'] if p['name'] in ('wheelhouse','crown-bridge')),key=top)
 if colour:
  roof['r23_roof']=colour;next(q for q in r['house_graph']['nodes'] if q['id']==roof['name'])['part']['r23_roof']=colour
 if cargo:
  holds=r['study_equal_holds'];clearance=3.4 if n>=112 else 3.0
  end=max(p['box'][1] for p in r['preview_parts'] if p['name'] in ('bridge-island','wheelhouse','crown-bridge','bridge-wing-port','bridge-wing-starboard'))
  plant=next(p['box'][0] for p in r['preview_parts'] if p['name']=='aft-machinery')
  if len(holds)==3:
   delta=max(0,(clearance-(holds[2][0]-holds[1][1]))/2);holds[0][1]-=delta;holds[1][1]-=delta;holds[2][0]+=delta;x=(holds[1][1]+holds[2][0])/2
  elif cargo=='forward':
   delta=max(0,clearance-(holds[1][0]-end));holds[0][1]-=delta;holds[1][0]+=delta;x=(end+holds[1][0])/2
  else:
   delta=max(0,clearance-(plant-holds[1][1]));holds[0][1]-=delta;holds[1][1]-=delta;x=(plant+holds[1][1])/2
  r.update(r23_cargo_x=float(x),r23_trim=float(delta));assert np.ptp([b-a for a,b,_,_ in holds])<1e-7
 return r

def add_equipment(r,parts,deck,cy,spec):
 colour,bridge,greeble,cargo=MODES[r['r23_mode']];n=r['r23_size'];roof=max((p for p in parts if p['name'] in ('wheelhouse','crown-bridge')),key=top);a,b,l,u,_,z=roof['box'];x=a+(b-a)*.55;y=(l+u)/2;poly=footprint(roof)
 def solid(target,name,x,y,z,dx,dy,h,role):
  p=rect(name,x-dx/2,x+dx/2,y-dy/2,y+dy/2,z-.035,z+h);p['r23_role']=role;target.append(p)
 def mast(prefix,x,y,z,h,roof_mount=False):
  if roof_mount:assert poly.buffer(-.18).covers(box(x-.85,y-.85,x+.85,y+.85))
  if r['overlays'].get('gear'):solid(spec['gear_solids'],prefix+'-foot',x,y,z,1.7,1.7,.58,'foot')
  if roof_mount and r['r23_mode'] in ('P-roof-mast','Q-combined','T-charcoal'):
   # Direct Gen 3-style solid mast assembly, no projected strokes.
   solid(spec['mast_solids'],prefix+'-shaft',x,y,z+.54,1.26,1.26,h-.54,'solid-shaft')
   solid(spec['mast_solids'],prefix+'-crossbar',x,y,z+h-1.65,1.32,3.6,1.02,'crossbar')
   solid(spec['mast_solids'],prefix+'-head',x,y,z+h-.48,1.34,1.34,.75,'head')
   return
  solid(spec['mast_solids'],prefix+'-shaft',x,y,z+.54,1.18,1.18,h*.55,'shaft')
  cross=1.4 if roof_mount else .7
  spec['mast_lines'].extend([([x,y,z+h*.54],[x,y,z+h],1,65),([x,y-cross,z+h*.78],[x,y+cross,z+h*.78],1,5),([x,y,z+h-.65],[x,y,z+h],1,67)])
 if bridge and r['overlays'].get('masts'):
  h=({80:7.5,96:9.5,112:11.8,128:13.0} if r['r23_mode'] in ('K-tall-bridge','L-combined','M-bridge-grey','Q-combined','T-charcoal') else {80:5.4,96:6.7,112:8.2,128:9.5})[n];mast('r23-bridge-mast',x,y,z,h,True)
 if greeble and r['overlays'].get('gear'):
  for name,xx,yy,dx,dy,h,role in [('compass',a+(b-a)*.23,y,1.25,1.25,1.45,'head'),('vent-port',a+(b-a)*.79,y-(u-l)*.23,1.3,1.3,1.0,'vent'),('vent-starboard',a+(b-a)*.79,y+(u-l)*.23,1.3,1.3,1.0,'vent')]:
   if poly.buffer(-.2).covers(box(xx-dx/2,yy-dy/2,xx+dx/2,yy+dy/2)):solid(spec['gear_solids'],'r23-'+name,xx,yy,z,dx,dy,h,role)
 if cargo and r['overlays'].get('masts'):
  xx=r['r23_cargo_x'];zz=deck(xx);h=r['r18']['mast_height']*.89
  for aa,bb,_,_ in r['study_equal_holds']:assert xx+.85<aa or xx-.85>bb
  for p in parts:
   if bottom(p)<zz+h and top(p)>zz:assert footprint(p).intersection(box(xx-.85,cy-.85,xx+.85,cy+.85)).area<1e-7,(n,p['name'])
  mast('r23-cargo-mast',xx,cy,zz,h)
 return spec

def roof_paint(pix,hits,norm,world,parts):
 from ..pixel_hints import _shift
 for i,p in enumerate(parts,1):
  mode=p.get('r23_roof')
  if not mode:continue
  roof=(hits==i)&(norm[...,2]>.88);yy,xx=np.indices(hits.shape);par=(xx+yy)%2
  far=roof&~_shift(roof,-1,0);near=roof&~_shift(roof,1,0)&~far;middle=roof&~(far|near)
  grey=mode=='grey' or 'grey' in p.get('r15_id','') or p.get('r9_roof')=='grey';dark,mid,lit=(5,7,9) if grey else (40,42,44)
  if mode.startswith('tonal-'):
   grey=mode=='tonal-grey' or 'grey' in p.get('r15_id','');dark,mid,lit=(4,6,8) if grey else (40,42,44)
   # Restrained highlights and shadowed perimeter. No continuous checkerboard.
   x,y,z=world.transpose(2,0,1);a,b,l,u,_,_=p['box'];edge=np.minimum.reduce([x-a,b-x,y-l,u-y]);tone=np.where((xx+2*yy)%5==0,1,0);pix[roof]=mid+tone[roof];pix[far]=dark+1;pix[near]=lit;pix[roof&(edge<.50)]=dark+1
  else:
   pix[far]=dark+par[far];pix[middle]=mid+par[middle];pix[near]=lit+par[near]
