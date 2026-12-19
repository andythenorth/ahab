"""Render conventional vessel variants with the native Ahab ray tracer."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from .component_geometry import box_rings, coaming_walls, span_stations
import numpy as np
from .house_design.structure_shader import legacy_or_view_tones, legacy_stack_tones
from .house_design.material_profiles import LEGACY_FUNNEL_RED, LEGACY_FUNNEL_OCHRE, LEGACY_FUNNEL_GENERIC, LEGACY_FUNNEL_CAP, funnel_ramp, funnel_render_policy, canonical_funnel_enabled
from PIL import Image
from .hull import hull_rings, ship_faces, HEADING_DEGREES,W,H,SCALE
from .mesh import compile_faces,sweep_rings,trace,mesh_save
from .palette import load_palette
from .experiment import render_candidates
from . import deck_gear, inland_windows, pixel_hints, hull_surface_cache
from .house_design.structure_shader import funnel as shade_funnel, rounded_funnel, vessel_funnel_material
from .house_design import barge_reviewed, paint_faces
from . import barge_hull_paint
from .paths import APP_ROOT as ROOT

BASE=ROOT/'baseline'; OUT=ROOT/'renders'
CLASSES=['gcv','bulker','packet','tanker']; DIRS=['NE','N','SE','E','SW','S','NW','W']
VARIANTS=['A-box','B-stepped','C-faceted','D-band','E-panes','F-octagon','G-compressed','H-circle','I-slim','J-placement','K-refined','L-tall-bridge','M-muted','N-pixel-centred','O-flatiron','P-adaptive','Q-small-stack']
HOUSE=np.array([5,8,11,13],np.uint8); FUNNEL=np.array(LEGACY_FUNNEL_GENERIC,np.uint8); CAP=np.array(LEGACY_FUNNEL_CAP,np.uint8)
def rect(name,a,b,c,d,e,f,ch=0,window=False):return dict(name=name,box=[a,b,c,d,e,f],ch=ch,window=window)
def vehicle_parts(a,b,yc,width,z,height,plan):
 """Simple mesh aperture, not painted door: two walls and a roof, plus
 a forward bulkhead for a single-direction ship. Longitudinal openings
 remain physically open; no tiny ramp/hinge details."""
 wall=1.5; roof=1.5; y0,y1=yc-width/2,yc+width/2
 if width<6 or height<4 or b-a<8:raise ValueError('Vehicle passage too small')
 ps=[rect('vehicle-deck-port',a,b,y0,y0+wall,z,z+height-roof),rect('vehicle-deck-starboard',a,b,y1-wall,y1,z,z+height-roof),rect('vehicle-deck-roof',a,b,y0,y1,z+height-roof,z+height)]
 if plan=='roro':ps.append(rect('vehicle-deck-bulkhead',a,a+1.5,y0+wall,y1-wall,z,z+height-roof))
 return ps
def coaming_parts(a,b,yc,width,z,h,wall=1.5):
 y0,y1=yc-width/2,yc+width/2
 if width<=2*wall+1:raise ValueError('Cargo coaming too narrow')
 return [rect('cargo-coaming-'+role,*bounds) for role,bounds in coaming_walls(a,b,y0,y1,z,z+h,wall)]
def design(s,r):
 if r.get('barge_reviewed'):return barge_reviewed.parts(r)
 if r.get('geometry_source')=='house_graph':
  from .house_design.resolved import recipe_graph_parts
  return recipe_graph_parts(r)
 if 'preview_parts' in r:return r['preview_parts']
 n=s['length_px']; B=s['beam']*SCALE; yc=B/2; rs=np.asarray(hull_rings(s))*SCALE;xs=rs[:,0,0];zs=rs[:,0,2]; widths=abs(rs[:,-1,1]-rs[:,0,1]);parts=[];ch=r['chamfer_px']
 def box(name,a,b,w,z,h,window=False,facet=None,tapered=False):
  a*=n;b*=n;xx=span_stations(xs,a,b);deck=np.interp(xx,xs,zs);ww=np.interp(xx,xs,widths);width=min(B*w,min(ww)*.94)
  if z is None:z=float(min(deck))-.25;h=float(max(deck))+h-z
  if b-a<1 or h<=0:raise ValueError((r['id'],name,width,b-a,h))
  if tapered:
   # Inset the actual piecewise-linear deck outline. For each x, the
   # minimum width over a small circular neighbourhood gives an inward
   # offset, rather than a scaled rectangle or a generic stern taper.
   margin=.65 if n<=64 else .85
   knots=np.unique(np.r_[a,np.arange(a,b,.65),xs[(xs>a)&(xs<b)],b])
   offsets=np.linspace(-margin,margin,21)
   half=np.minimum(B*w/2,np.min(np.interp(knots[:,None]+offsets[None,:],xs,widths)*.5-np.sqrt(np.maximum(0,margin**2-offsets**2))[None,:],axis=1))
   half=np.maximum(.12,half-.09)
   # Remove redundant vertices while keeping curved quarters within
   # a tenth of a pixel of the inset outline. No fine decorative geometry.
   def simplify(i,j):
    if j-i<2:return [i,j]
    ids=np.arange(i+1,j);line=np.interp(knots[ids],knots[[i,j]],half[[i,j]])
    errors=np.abs(line-half[ids]);k=int(ids[np.argmax(errors)])
    if np.max(errors)<=.10:return [i,j]
    return simplify(i,k)[:-1]+simplify(k,j)
   ids=simplify(0,len(knots)-1);knots=knots[ids];half=half[ids]
   # At the forward face, retain modest chamfers where space permits.
   cut=min(.7, (b-a)*.06,half[0]*.18)
   if cut>.15 and knots[1]-a>cut:
    first=half[0];knots=np.r_[a,a+cut,knots[1:]];half=np.r_[first-cut,first,half[1:]]
   width=2*float(max(half));poly=[(float(k),float(yc-v)) for k,v in zip(knots,half)]+[(float(k),float(yc+v)) for k,v in zip(knots[::-1],half[::-1])]
   p=rect(name,a,b,yc-width/2,yc+width/2,z,z+h,0,window);p['poly']=poly;parts.append(p)
  elif width<1:raise ValueError((r['id'],name,width,b-a,h))
  else:parts.append(rect(name,a,b,yc-width/2,yc+width/2,z,z+h,min(ch if facet is None else facet,width*.12,(b-a)*.14),window))
  return z+h
 a,b,w,h=r['main']
 if r.get('vehicle_plan'):
  xx=span_stations(xs,a*n,b*n);deck=np.interp(xx,xs,zs);width=min(B*w,min(np.interp(xx,xs,widths))*.94);z=float(min(deck))-.12;main=float(max(deck))+h
  parts.extend(vehicle_parts(a*n,b*n,yc,width,z,main-z,r['vehicle_plan']))
 else:main=box('vehicle-deck' if r['vehicle'] else 'main-saloon',a,b,w,None,h,'vehicle' if r['vehicle'] else r.get('main_windows','saloon'),tapered=r.get('stern_reach',False))
 upper=main; upper_span=None
 if r['upper']:
  ua,ub,uw,uh=r['upper'];upper=box('upper-saloon',ua,ub,uw,main-.12,uh,'saloon',r.get('upper_chamfer'),tapered=r.get('stern_reach',False) and ub>=.88);upper_span=(ua,ub)
 if r.get('vehicle_top'):
  ta,tb,tw,th=r['vehicle_top'];box('central-upper-deckhouse',ta,tb,tw,upper-.12,th,'saloon',.6)
 if r.get('coaming') and 'overlays' not in r:
  ca,cb,cw,chh,cwall=r['coaming'];xx=span_stations(xs,ca*n,cb*n);deck=np.interp(xx,xs,zs);width=min(B*cw,min(np.interp(xx,xs,widths))*.92);z=float(min(deck))-.12
  parts.extend(coaming_parts(ca*n,cb*n,yc,width,z,float(max(deck))+chh-z,cwall))
 base=upper if upper_span else main;bridge_roof=None
 for j,(ba,bb,bh) in enumerate(r.get('bridges',[r['bridge']])):
  if r.get('direct_helm'):
   bridge_roof=box('wheelhouse',ba,bb,r['bridge_width'],base-.12,bh,'barge-helm',0)
  else:
   wing=box('bridge-wing' if j==0 else 'bridge-wing'+str(j),ba,bb,r.get('wing_width',.94),base-.12,r.get('wing_height',.95),False,r.get('bridge_chamfer'))
   inset=min(.018,(bb-ba)*.13);bridge_roof=box('wheelhouse' if j==0 else 'wheelhouse'+str(j),ba+inset,bb-inset,r.get('bridge_width',.66),wing-.12,bh,'bridge',r.get('bridge_chamfer'))
 extra=None
 if r['extra']:
  ea,eb,ew,eh=r['extra'];extra=box('aft-casing',ea,eb,ew,None,eh,False,r.get('casing_chamfer'))
 if r['vehicle'] and not r.get('vehicle_plan') and b<.9:box('vehicle-landing',b-.006,.94,.82,None,.55,False)
 for x,t,d,h in r['stacks']:
  z=bridge_roof if t=='bridge' else extra if t=='extra' else upper if t==1 else main
  if upper_span and upper_span[0]<x<upper_span[1]:z=max(z,upper)
  from .composition.funnel_meshes import cylinder_part
  parts.append(cylinder_part(f'funnel-{len(parts)}',(x*n,yc,z-.1),d/2,h,fixed=True))
 return parts
def mesh(parts,scale):
 faces=[]
 for p in parts:
  if 'sweep' in p:
   rings=np.asarray(p['sweep'])/SCALE
  elif 'box' in p:
   rings=box_rings(p,SCALE)
  else:
   from .composition.funnel_meshes import cylinder_rings, resolve_cylinder
   rings=cylinder_rings(resolve_cylinder(p) if p["name"].startswith("funnel") or p["name"]=="exhaust" else p,scale)
  faces.extend(sweep_rings(rings,'metal',p['name']))
 return compile_faces(faces)
def task(pair):
 """Render recipes sharing a frozen hull, including independent raised-end choices."""
 s,idx,recipes,headings,out=pair
 if any('hull_profile' in r.get('house_graph',{}) for r in recipes):
  return _profile_task(pair)
 if s.get("_frozen_freight_hull") or not any('raised_ends' in r for r in recipes):
  return _task(pair)
 from .raised_ends import with_raised_ends, normalize_ends
 groups={}
 for r in recipes:
  ends=normalize_ends(r.get('raised_ends',s.get('raised_ends',())))
  groups.setdefault(ends,[]).append(r)
 if len(groups)==1:
  ends,rs=next(iter(groups.items()))
  return _task((with_raised_ends(s,ends),idx,rs,headings,out))
 # Files are keyed by unique recipe IDs, so all groups may share the output root.
 if len({r['id'] for r in recipes})!=len(recipes):
  raise ValueError('Mixed raised-end render requires unique recipe IDs')
 merged=None;hulls={}
 for ends,rs in groups.items():
  result=_task((with_raised_ends(s,ends),idx,rs,headings,out))
  for r in rs:hulls[r['id']]=result['hull']
  if merged is None:merged=result
  else:
   merged['records'].extend(result['records'])
   merged['geometry'].update(result['geometry'])
   merged['deck_equipment'].update(result['deck_equipment'])
 merged['hull']={k:v for k,v in s.items() if not k.startswith('_') and k not in ('raised_ends','new_hull')}
 merged['hulls_by_recipe']=hulls
 (Path(out)/f'g{s["generation"]}-{s["length_px"]}.json').write_text(json.dumps(merged,indent=2))
 return merged

def _profile_task(pair):
 """Group explicit graph-owned derived hulls without changing ordinary recipes."""
 import hashlib
 from .hull_profile import resolve_profile_attachment,materialise_profile
 s,idx,recipes,headings,out=pair
 if not s.get('_collier_reviewed_hull') or any(r.get('raised_ends') for r in recipes):
  raise ValueError('Derived hull batches require reviewed collier hulls without raised-end overrides')
 if len({r['id'] for r in recipes})!=len(recipes):
  raise ValueError('Derived hull render requires unique recipe IDs')
 base=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());groups={}
 for r in recipes:
  profile,q=resolve_profile_attachment(s,r,base)
  key=json.dumps(profile,sort_keys=True)
  groups.setdefault(key,[]).append(q)
 merged=None;hulls={}
 for key,rs in groups.items():
  profile=json.loads(key);ss=s;relative=None
  if profile is not None:
   token=hashlib.sha256(key.encode()).hexdigest()[:24];relative=Path('derived-hulls')/token
   ss=materialise_profile(s,idx,profile,Path(out)/relative)
  from .house_design.collier_reviewed import validate_derived_profile
  for r in rs:
   if r.get('house_graph',{}).get('hull_profile') is not None:
    validate_derived_profile(ss,r,design(ss,r))
  result=_task((ss,idx,rs,headings,out))
  for r in rs:
   hulls[r['id']]=dict(spec=result['hull'],profile=profile,derived_asset_dir=relative.as_posix() if relative else None)
  if merged is None:merged=result
  else:
   merged['records'].extend(result['records']);merged['geometry'].update(result['geometry']);merged['deck_equipment'].update(result['deck_equipment'])
 merged['hull']={k:v for k,v in s.items() if not k.startswith('_')};merged['hulls_by_recipe']=hulls
 (Path(out)/f'g{s["generation"]}-{s["length_px"]}.json').write_text(json.dumps(merged,indent=2))
 return merged

def _task(pair):
 s,idx,recipes,headings,out=pair;
 if s.get("raised_ends") and not (s.get("_frozen_freight_hull") or s.get("_mail_packet_hull")):
  from .raised_ends import with_raised_ends
  s=with_raised_ends(s,s["raised_ends"])
 if s.get("ropax_hull"):
  from . import ropax_render
  return ropax_render.task(pair)
 global OUT
 OUT=Path(out);n=s['length_px'];pal=load_palette();hull=SimpleNamespace(**dict(np.load(s['_mesh'],allow_pickle=False))) if '_mesh' in s else compile_faces(ship_faces(s));centre=np.array([n/(2*SCALE),s['beam']/2,0.]);cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5]);right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right);sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/SCALE,(H/2-np.arange(H)-.5)/SCALE);origins=np.array([centre[0],centre[1],.43])+sx[...,None]*right+sy[...,None]*up+cam*3
 hint_requested=any(pixel_hints.requested(r) or r.get("foundation_join") for r in recipes)
 hint_mesh=None
 freight_hull=bool(s.get('_frozen_freight_hull') or s.get('_collier_reviewed_hull'))
 cache_key=hull_surface_cache.frozen_key(s['_hull_dir'],'conventional',{'spec':{k:v for k,v in s.items() if not k.startswith('_')},'headings':idx}) if '_hull_dir' in s and not s.get('new_hull') else None
 def semantic_mesh():
  nonlocal hint_mesh
  if hint_mesh is None and s.get('_collier_reviewed_hull'):
   hint_mesh=SimpleNamespace(vertices=hull.vertices,normals=hull.normals,materials=hull.materials,component_ids=np.load(Path(s['_hull_dir'])/'surface_ids.npy',allow_pickle=False))
  if hint_mesh is None:
   hint_faces=ship_faces(s);hint_compiled=compile_faces(hint_faces)
   surface_ids=pixel_hints.classify_hull_faces(s,hint_faces,hull_rings)
   if freight_hull:surface_ids[np.asarray([f.part=='loft-deck' for f in hint_faces])]=6
   # Preserve authored face order; frozen mesh order may differ.
   hint_mesh=SimpleNamespace(vertices=hint_compiled.vertices,normals=hint_compiled.normals,materials=hint_compiled.materials,component_ids=surface_ids)
  return hint_mesh
 jobs=[(r['id'],'P-adaptive') for r in recipes];defs={(r['id'],'P-adaptive'):design(s,r) for r in recipes};records=[]; recipe_map={r['id']:r for r in recipes};gear_defs={(c,v):deck_gear.make(s,recipe_map[c],defs[c,v]) for c,v in jobs if 'overlays' in recipe_map[c] and not recipe_map[c].get('barge_reviewed')}
 for c,v in jobs:
  r=recipe_map[c]
  if r.get('tanker_g2') and r.get('house_graph',{}).get('tank_deck_reservation'):
   from .house_design.tanker_g2 import station_coordinates
   # Render-local projection: the recipe's reviewed reference is immutable.
   recipe_map[c]=dict(r,tanker_stations=station_coordinates(s,r,defs[c,v]))
 for c,v in jobs:
  if recipe_map[c].get('structure_shader',{}).get('funnel_contact')=='plinth':
   from .house_design.structure_shader import study_stack_foundations
   defs[c,v]=study_stack_foundations(defs[c,v])
 # Export canonical, unpainted house mesh and the graph alongside each recipe.
 for c,v in jobs:
  if recipe_map[c].get('house_graph'):
   folder=OUT/'house-geometry'/c;folder.mkdir(parents=True,exist_ok=True)
   mesh_save(mesh(defs[c,v],1),folder/'house-mesh.npz')
   (folder/'graph.json').write_text(json.dumps(recipe_map[c]['house_graph'],indent=2))
 def projection(rec):
  heading=rec['heading']
  scale=rec['scale'];a=math.radians(HEADING_DEGREES[heading]);co,si=math.cos(a),math.sin(a);rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
  def trans(m,ps=None,k=0):
   vv=m.vertices.copy();vv[:,:,0]=centre[0]+(vv[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True);vv=(vv-centre)@rot.T+centre
   if k in (13,15,16) and ps:
    # Align projected top centre on the half-pixel grid. Translation only, <=0.5px.
    for ii,p in enumerate(ps):
     if 'cylinder' not in p:continue
     x,y,z,r,h=p['cylinder'];pt=np.array([x/SCALE,y/SCALE,(z+h)/SCALE]);pt[0]=centre[0]+(pt[0]-centre[0])*scale;pt=(pt-centre)@rot.T+centre
     q=(pt-origins[0,0])@right*SCALE;phase=.5 if k==13 or round(2*r)%2==0 else 0.;delta=(round(q-phase)+phase-q)/SCALE*right
     vv[m.component_ids==ii+1]+=delta
   return SimpleNamespace(vertices=vv,normals=nn@rot.T,materials=m.materials,component_ids=m.component_ids)
  return scale,rot,trans
 from .house_design import conventional_navigation as nav_policy, merchant_navigation as merchant_nav
 nav_plans={};nav_traces={};nav_gear={};nav_hulls={};rail_contacts={}
 for c,v in jobs:
  recipe=recipe_map[c];ps=defs[c,v]
  if not (nav_policy.applies(recipe) or merchant_nav.applies(recipe)) or recipe.get('_navigation_study_plan'):continue
  faces={};unoccluded={};landings={};mast_faces={};k=VARIANTS.index(v)
  # The parts and gear definitions are immutable for this planning pass.
  # Reuse triangle compilation for headings with the same physical scale;
  # only fixed-diameter cylinders depend on that scale. Keep source lists
  # alive and scope the cache to one recipe (no cross-recipe state).
  compiled={}
  def planning_mesh(parts,scale):
   key=(id(parts),scale if any('cylinder' in p and p['fixed'] for p in parts if 'sweep' not in p and 'box' not in p) else 1.)
   if key not in compiled:compiled[key]=(parts,mesh(parts,scale))
   return compiled[key][1]
  for rec in idx['sprites']:
   heading=rec['heading'];scale,rot,trans=projection(rec)
   def base_maps():
    hd,hn,_,_=trace(trans(hull),origins,-cam,affine_grid=True)
    return hd,hn
   if heading not in nav_hulls:nav_hulls[heading]=hull_surface_cache.maps(cache_key,heading+'-base',base_maps)
   hd,hn=nav_hulls[heading]
   bd,bn,_,ids=trace(trans(planning_mesh(ps,scale),ps,k),origins,-cam,affine_grid=True)
   visible=np.isfinite(bd) if recipe.get('isolated_preview') else bd<hd-1e-8
   loc=(origins-np.where(visible,bd,0)[...,None]*cam-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*SCALE
   faces[heading]=(ids,bn@rot,loc,visible)
   landings[heading]=np.isfinite(hd)&(hn[...,2]>.85)&~visible
   unoccluded[heading]=visible
   if (c,v) in gear_defs:
    layers=deck_gear.draw(gear_defs[c,v],np.zeros_like(ids,dtype=np.uint8),np.minimum(hd,bd),trans,lambda m:trace(m,origins,-cam,affine_grid=True),planning_mesh,scale,origins,cam,right,up,centre,rot,**({'mast_evidence':mast_faces.setdefault(heading,{})} if merchant_nav.applies(recipe) else {}))
    unoccluded[heading]=visible&~np.logical_or.reduce([q!=0 for q in layers])
    if heading in headings:nav_gear[c,v,heading]=layers
   if heading in headings:nav_traces[c,v,heading]=(bd,bn,ids)
  nav_plans[c,v]=merchant_nav.plan(recipe,ps,faces,unoccluded,landings,mast_faces) if merchant_nav.applies(recipe) else nav_policy.plan(recipe,ps,faces,unoccluded,landings)
 for rec in idx['sprites']:
  heading=rec['heading']
  if heading not in headings:continue
  scale,rot,trans=projection(rec)
  orig=np.asarray(render_candidates(s,heading,scale)['H-bulwark-lip']).copy() if s.get('new_hull') else np.asarray(Image.open(Path(s['_hull_dir'])/Path(rec['file']).name if '_hull_dir' in s else BASE/rec['file'])).copy()
  def base_maps():
   hd,hn,_,_=trace(trans(hull),origins,-cam,affine_grid=True)
   return hd,hn
  hd,hn=nav_hulls[heading] if heading in nav_hulls else hull_surface_cache.maps(cache_key,heading+'-base',base_maps)
  assert np.array_equal(np.isfinite(hd),orig!=0)
  from .composition.hull_shader import migrate_frozen_paint
  orig=migrate_frozen_paint(orig,hn)
  if hint_requested:
   def semantic_maps():
    hint_depth,hint_normals,_,hint_surface_ids=trace(trans(semantic_mesh()),origins,-cam,affine_grid=True)
    hit=origins-np.where(hint_surface_ids!=0,hint_depth,0)[...,None]*cam
    hint_loc=(hit-centre)@rot
    hint_loc[...,0]/=scale
    hint_loc=(hint_loc+centre)*SCALE
    return hint_surface_ids,hint_normals,hint_loc
   hint_surface_ids,hint_normals,hint_loc=hull_surface_cache.maps(cache_key,heading+'-semantic',semantic_maps)
   raw_hull_surface_ids=hint_surface_ids
   if freight_hull:hint_surface_ids=np.where(raw_hull_surface_ids==6,2,raw_hull_surface_ids)
   if not np.array_equal(hint_surface_ids!=0,orig!=0):raise ValueError(f'{heading}: semantic surface map differs from hull silhouette')
  for c,v in jobs:
   k=VARIANTS.index(v);recipe=recipe_map[c];ps=defs[c,v];navigation=nav_plans.get((c,v))
   if (c,v,heading) in nav_traces:bd,bn,ids=nav_traces.pop((c,v,heading))
   else:bd,bn,_,ids=trace(trans(mesh(ps,scale),ps,k),origins,-cam,affine_grid=True)
   base_pixels=np.zeros_like(orig) if recipe.get('isolated_preview') else orig.copy();
   if recipe.get('deck_colour')=='warm':
    for old,new in deck_gear.DECK.items():base_pixels[(orig==old)&(hn[...,2]>.65)]=new
   def shade_structure(bd,bn,ids,ps,audit=None):
    with funnel_render_policy(recipe):
     return shade_structure_owned(bd,bn,ids,ps,audit)
   def shade_structure_owned(bd,bn,ids,ps,audit=None):
    visible=np.isfinite(bd) if recipe.get('isolated_preview') else bd<hd-1e-8;safe=np.where(visible,bd,0);loc=(origins-safe[...,None]*cam-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*SCALE
    pixels=base_pixels.copy();shade=np.where(bn[...,2]>.9,3,legacy_or_view_tones(bn)).astype(int);pixels[visible]=(np.array([5,8,11,13],np.uint8) if k>=12 else HOUSE)[shade[visible]];wc=fc=fw=tc=0;funnel_widths=[];windows=np.zeros_like(visible);funnel_mask=np.zeros_like(visible)
    for i,p in enumerate(ps):
     mask=visible&(ids==i+1)
     if not mask.any():continue
     if p.get('rail_colour'):
      pixels[mask]=np.array([8,11,13,14] if p['rail_colour']=='white' else [137,138,140,142],np.uint8)[shade[mask]]
     if p.get('roof_style')=='inland':pixels[mask]=np.array([5,7,9,12],np.uint8)[shade[mask]]
     if p['name']=='vehicle-landing':pixels[mask]=np.where(bn[...,2][mask]>.9,6,4)
     if p['name'].startswith('vehicle-deck'):
      pixels[mask]=np.array([5,8,10,9],np.uint8)[shade[mask]]
      if p['name'] in ('vehicle-deck-port','vehicle-deck-starboard'):
       a,b,y0,y1,z0,z1=p['box'];ln=bn@rot;u=(loc[...,0]-a)*scale;z=loc[...,2];outside=(ln[...,1]<-.95) if p['name'].endswith('port') and not p['name'].endswith('starboard') else (ln[...,1]>.95)
       outer=mask&outside&(np.abs(ln[...,2])<.1);span=(b-a)*scale
       # Restrained, long narrow ventilation openings and continuous upper edge.
       vents=outer&(z>z0+1.2)&(z<z0+2.65)&(u>2)&(u<span-2)&((u-2)%12<7.5)
       trim=outer&(z>=z1-.9);pixels[vents]=4;pixels[trim]=11
     if p['name'].startswith('cargo-coaming'):pixels[mask]=np.array([4,6,8,10],np.uint8)[shade[mask]]
     if 'box' in p and p['window']:
      a,b,y0,y1,z0,z1=p['box'];ln=bn@rot;front=ln[...,0]<-.7;back=ln[...,0]>.7;sides=np.abs(ln[...,1])>.7;z=loc[...,2];kind=p['window'];u=np.where(front|back,loc[...,1]-y0,(loc[...,0]-a)*scale);span=np.where(front|back,y1-y0,(b-a)*scale);band=(z>=z1-(1.9 if n<96 else 2.4))&(z<=z1-.65) if recipe.get('grammar_version')==2 else (z>=z1-2.7)&(z<=z1-.65);sel=mask&(np.abs(ln[...,2])<.2)&(front|back|sides)&band&(u>.75)&(u<span-.75)
      if recipe.get('grammar_version')==2:sel&=(np.maximum(abs(ln[...,0]),abs(ln[...,1]))>.94)
      if kind=='glazed-helm':
       sel=mask&(np.abs(ln[...,2])<.2)&(front|back|sides)&(np.maximum(abs(ln[...,0]),abs(ln[...,1]))>.94)&(z>=z0+.65)&(z<=z1-.35)&(u>.75)&(u<span-.75)
       if recipe.get('helm_window_style'):
        sel=mask&(np.abs(ln[...,2])<.2)&(front|back|sides)&(np.maximum(abs(ln[...,0]),abs(ln[...,1]))>.94)&inland_windows.layout_mask(recipe['helm_window_style'],u,span,z,z0,z1)
       elif p.get('pane_mode')=='divided':sel &= ~((abs(u-span*.5)<.48)&(span>=7))
      elif kind=='domestic-cabin':
       sel=mask&sides&(abs(ln[...,1])>.94)&(abs(ln[...,2])<.2)&(z>=z0+.65)&(z<=z1-.55)&(u>1.1)&(u<span-1.1)&((u-1.1)%5.1<2.6)
      elif kind in ('barge-cabin','barge-helm'):
       sel &= (z>=z1-1.65)&(z<=z1-.55)
       if kind=='barge-cabin':sel &= ((u-.75)%recipe['window_pitch']<1.65)
      elif kind=='saloon':
       pitch=recipe['window_pitch'];sel&=((u-.75)%pitch<pitch*.65)
      elif kind=='bridge' and n>=96:sel&=((u-.75)%3.6<2.8)
      elif kind=='vehicle':
       door=mask&back&(z>z0+.55)&(z<z1-1)&(loc[...,1]>y0+1.2)&(loc[...,1]<y1-1.2);pixels[door]=4;sel&=False
       vents=mask&sides&(z>z0+1.4)&(z<z1-1.5)&(u>1.4)&(u<span-1.4)&((u-1.4)%9<5.8);pixels[vents]=5
      from .composition.decals import paint_glazing
      paint_glazing(pixels,sel,ln,heading=heading,highlight=shade>=2);wc+=int(sel.sum());windows|=sel
     if 'cylinder' in p:
      x,y,z,r,h=p['cylinder'];roof=bn[...,2]>.9;norm=bn.copy()
      if k in (13,15,16):
       pt=np.array([x/SCALE,y/SCALE,(z+h)/SCALE]);pt[0]=centre[0]+(pt[0]-centre[0])*scale;pt=(pt-centre)@rot.T+centre;q=(pt-origins[0,0])@right*SCALE;phase=.5 if k==13 or round(2*r)%2==0 else 0.;delta=((round(q-phase)+phase-q)*right)@rot;delta[0]/=scale;x+=delta[0];y+=delta[1]
      if p['smooth']:
       xx=(loc[...,0]-x)*scale;yy=loc[...,1]-y;rx=r*(1 if p['fixed'] else scale);rad=np.stack((xx/(rx*rx),yy/(r*r),np.zeros_like(xx)),axis=-1)@rot.T;rad/=np.maximum(np.linalg.norm(rad,axis=-1,keepdims=True),1e-12);norm=np.where(roof[...,None],bn,rad)
      fs=legacy_stack_tones(norm);ramp=LEGACY_FUNNEL_RED if recipe.get("ferry_house") else LEGACY_FUNNEL_OCHRE if p.get("steam_funnel") else LEGACY_FUNNEL_GENERIC;pixels[mask]=np.asarray(funnel_ramp(ramp) if p.get("name", "").startswith("funnel") else ramp,np.uint8)[fs[mask]];cap=mask&((loc[...,2]>z+h-min(1.8,h*.23))|roof);pixels[cap]=CAP[np.where(roof[cap],0,np.clip(fs[cap]//2,0,1)+1)];funnel_mask|=mask;fc=int(mask.sum());tc=int((mask&roof).sum());fw=int(np.ptp(np.where(mask)[1])+1);funnel_widths.append(fw)
      if audit is not None and p['name'].startswith('funnel'):
       audit['funnel_roles'][mask&~cap]=1;audit['funnel_roles'][cap]=2
    unpainted=None
    if any(p.get('house_decals') for p in ps):
     unpainted=pixels.copy()
     landing = (orig != 0) & (hn[...,2] > .85) & ~visible
     painter=paint_faces
     if recipe.get("frozen_freight"):
      from .freight_finish import paint_faces as painter
     elif recipe.get("tanker_g2"):
      from .house_design.tanker_g2_decals import paint_faces as painter
     elif recipe.get("collier_reviewed"):
      from .house_design.collier_reviewed_decals import paint_faces as painter
     elif recipe.get("collier_g2"):
      from .house_design.collier_g2_decals import paint_faces as painter
     elif recipe.get("gcv_g2"):
      from .house_design.gcv_g2_decals import paint_faces as painter
     visible_ids = np.where(visible, ids, 0)
     if audit is not None:
      # Custom paint can replace the legacy regions. Do not infer regions
      # from colours or from unchanged pixels; the final shared shader can
      # establish its own evidence below.
      if painter is not paint_faces or recipe.get('barge_reviewed'):
       audit['funnel_roles'][:]=0
      else:
       audit['funnel_roles'][np.isin(ids,[i for i,p in enumerate(ps,1) if p.get('house_decals') and 'cylinder' in p])]=0
     if recipe.get('barge_reviewed'):
      fore_roof = None
      fore = next((part for part in ps if part['name']=='fore-crew-cabin'), None)
      if fore is not None and any(part['name'].startswith('hold-') for part in ps):
       # Keep the roof perimeter tied to its mesh when the hold intersects it.
       roof_depth, roof_normal, _, _ = trace(trans(mesh([fore],scale)),origins,-cam,affine_grid=True)
       fore_roof = (roof_depth<hd-1e-8) & (roof_normal[...,2]>.9)
      if recipe['generation']==2:
       from .house_design.barge_gen2_decals import paint as barge_painter
      else:
       barge_painter=barge_reviewed.paint
      painted = barge_painter(pixels,visible_ids,bn@rot,loc,ps,fore_roof=fore_roof,heading=heading)
     else:
      shader=recipe.get('structure_shader',{})
      shader_kw={"decal_heading":heading}
      if (painter is paint_faces or merchant_nav.applies(recipe)) and navigation is not None:shader_kw['navigation']=navigation
      if audit is not None and painter is paint_faces and not any(p.get('ferry_decal') or p.get('window')=='vehicle' for p in ps):
       audit['generic_facades']=True;shader_kw['audit']=audit
      if recipe.get('ferry_house') and recipe.get('geometry_source')=='house_graph':
       from .house_design.resolved import authored_storey_intervals
       shader_kw['storeys_by_part']=authored_storey_intervals(recipe)
      if shader.get('walls') and any(recipe.get(k) for k in ('collier_g2','tanker_g2','gcv_g2')):shader_kw['lighting_heading']=heading
      if shader.get('roof_edges') and recipe.get('tanker_g2'):shader_kw['physical_roof_edges']=True
      if shader.get('funnel_rail_clearance') and not recipe.get('frozen_freight'):shader_kw['funnel_rail_clearance']=shader['funnel_rail_clearance']
      if painter is paint_faces and shader.get('physical_funnel_rails'):shader_kw['physical_funnel_rails']=True
      if painter is paint_faces and shader.get('physical_roof_perimeters'):shader_kw['physical_roof_perimeters']=True
      painted = painter(pixels, visible_ids, bn@rot, loc, ps, landing,
                        grouped_family=recipe['family'] if recipe.get('decal_style')=='grouped-bays' else None,
                        deck_colour=recipe.get('deck_colour','warm'),**shader_kw)
     if painter is paint_faces and not recipe.get('barge_reviewed'):
      from .house_design.rail_ownership import generic_roofs,roof_contacts,MODES,paint_coplanar_joins
      # Geometry stays immutable across headings; bare layer lists may differ.
      key=id(ps)
      if key not in rail_contacts:
       roofs=generic_roofs(ps);pairs,_=roof_contacts(roofs,*MODES['coplanar']);rail_contacts[key]=(ps,roofs,pairs)
      _,roofs,pairs=rail_contacts[key]
      if pairs:paint_coplanar_joins(pixels,visible_ids,bn@rot,ps,painted,roofs,pairs)
     windows |= painted
     wc += int(painted.sum())
     if (recipe.get('collier_g2') or recipe.get('tanker_g2')) and recipe.get('foundation_join') and not recipe.get('isolated_preview'):
      from .house_design.foundation_join import join
      source=pixel_hints.paint(hint_surface_ids,hint_normals,hint_loc,s['draft']*SCALE,s['deck_z']*SCALE,ps,grey=recipe.get('deck_colour')=='grey',blocked=visible,generation=s['generation'],heading=heading,breaks=pixel_hints.deck_breaks(s)) if pixel_hints.requested(recipe) else base_pixels
      join(pixels,visible,ids,bd,hd,loc,bn@rot,ps,source,hint_surface_ids,hint_loc)
    funnel_mode=recipe.get('structure_shader',{}).get('funnel')
    if canonical_funnel_enabled() or (funnel_mode and not recipe.get('freight_layout')):
     for i,p in enumerate(ps,1):
      if p['name'].startswith('funnel') and 'cylinder' in p:
       if audit is not None:audit['funnel_roles'][ids==i]=0
       roles=audit['funnel_roles'] if audit is not None else None
       if canonical_funnel_enabled():
        from .composition.materials import get
        from .house_design.structure_shader import vessel_funnel_band
        # Translate existing marking intent, not the old body colour. The
        # legacy GCV/collier painters applied bands even without an opt-in shader.
        gcv_band=bool(p.get('stack_finish') and (recipe.get('gcv_g2') or recipe.get('tanker_g2')))
        collier_band=bool(p.get('collier_stack') and (recipe.get('collier_g2') or recipe.get('tanker_g2')) and not recipe.get('collier_reviewed'))
        banded=(funnel_mode=='banded') if funnel_mode else (gcv_band or collier_band)
        stripe,limits=vessel_funnel_band(p,banded and p.get('funnel_finish')!='r21-h')
        get('funnel.painted-steel').apply(pixels,visible&(ids==i),normals=bn@rot,height=loc[...,2],cylinder=p['cylinder'],heading=heading,stripe=stripe,stripe_limits=limits,roles=roles)
       else:
        painter_funnel=rounded_funnel if p.get('funnel_finish')=='r21-h' else shade_funnel
        profile=vessel_funnel_material(p,funnel_mode=='banded', 'red' if recipe.get('ferry_house') else 'ochre' if p.get('steam_funnel') else 'generic')
        painter_funnel(pixels,visible&(ids==i),bn@rot,loc[...,2],p['cylinder'],heading,profile,roles=roles)
    if recipe['family']!='barge':
     from .composition.materials import get as material
     for i,p in enumerate(ps,1):
      if p['name'].startswith(('wheelhouse','crown-bridge')) and 'box' in p:
       roof=visible&(ids==i)&(bn[...,2]>.88)&~windows
       material('roof.wheelhouse-tonal').apply(pixels,roof,world=loc,bounds=p['box'])
    if merchant_nav.applies(recipe) and navigation is not None:
     placed=merchant_nav.paint(pixels,(ids,bn@rot,loc,visible),navigation,heading,ps)
     for row,col,index,backs in placed:
      windows[row,col]=True
      for back in backs:windows[row,back]=True
    elif navigation or recipe.get('_navigation_study_plan'):
     from .house_design.navigation_lights import paint_pair
     plan=navigation or recipe['_navigation_study_plan'];owner=next((i for i,p in enumerate(ps,1) if p['name']==plan['component']),None)
     if owner is not None:
      placed=paint_pair(pixels,(ids,bn@rot,loc,visible),dict(plan,component_id=owner),heading)
      if audit is not None:audit['lights']=[(*q,plan['component']) for q in placed]
    assert np.array_equal(pixels[~visible],base_pixels[~visible]);assert np.all(pixels[visible]!=0)
    return pixels,visible,windows,funnel_mask,wc,fc,fw,tc,funnel_widths,unpainted
   design_audit=dict(funnel_roles=np.zeros_like(ids,dtype=np.uint8),doors=np.zeros_like(ids,dtype=bool),lights=[],generic_facades=False) if recipe.get('_audit_design') else None
   if design_audit is not None:design_audit['suppress_generic_lights']=bool(recipe.get('_navigation_study_plan'))
   pixels,visible,windows,funnel_mask,wc,fc,fw,tc,funnel_widths,unpainted=shade_structure(bd,bn,ids,ps,design_audit)
   assert visible.any()
   aperture_evidence=None
   if recipe.get('_audit_design') and recipe.get('generation')==2:
    from .house_design.aperture_evidence import inspect_aperture_mask
    safe=np.where(visible,bd,0);local=(origins-safe[...,None]*cam-centre)@rot;local[...,0]/=scale;local=(local+centre)*SCALE
    aperture_evidence=inspect_aperture_mask(recipe,ps,np.where(visible,ids,0),bn@rot,local,windows)
   dest=OUT/'sprites'/f'g{s["generation"]}'/v;dest.mkdir(parents=True,exist_ok=True);name=f'{c}-{n}-{heading}.png';im=Image.fromarray(pixels,mode='P');im.putpalette(pal);im.save(dest/name,transparency=0);records.append(dict(size=n,cls=c,variant=v,heading=heading,file=f'sprites/g{s["generation"]}/{v}/{name}',window_pixels=wc,funnel_pixels=fc,funnel_top_pixels=tc,funnel_screen_width=fw,funnel_widths=funnel_widths,structure_pixels=int(visible.sum())))
   if aperture_evidence is not None:records[-1]['design_apertures']=aperture_evidence
   if merchant_nav.applies(recipe) and navigation is not None:
    records[-1]['navigation_plan']=navigation
    if navigation['status']=='unplaced':records[-1]['design_warnings']=['P017: '+navigation['reason']]
   layerdir=OUT/'layers'/f'g{s["generation"]}'/v/name.removesuffix('.png');layerdir.mkdir(parents=True,exist_ok=True)
   def save_layer(name,mask,source):
    data=np.where(mask,source,0).astype(np.uint8);im=Image.fromarray(data,mode='P');im.putpalette(pal);im.save(layerdir/name,transparency=0);return data
   if unpainted is not None:
    decal=save_layer('house-decals.png',visible & (unpainted!=pixels),pixels)
    save_layer('mesh-only.png',unpainted!=0,unpainted)
    assert np.array_equal(np.where(decal!=0,decal,unpainted),pixels)
   # Hull retains all pixels, including those occluded by the superstructure.
   save_layer('hull.png',base_pixels!=0,base_pixels);house=save_layer('house.png',visible&~funnel_mask,pixels);funnel=save_layer('funnel.png',funnel_mask,pixels);save_layer('windows-mask.png',windows,np.full_like(pixels,15));save_layer('structure-mask.png',visible,np.full_like(pixels,15))
   # A component ID map for downstream editing, not a display sprite.
   Image.fromarray(np.where(visible,ids,0).astype(np.uint8),mode='L').save(layerdir/'components.png');assert np.array_equal(np.where(funnel!=0,funnel,np.where(house!=0,house,base_pixels)),pixels)
   final_pixels=pixels
   if (c,v) in gear_defs:
    def tr(m):return trace(m,origins,-cam,affine_grid=True)
    draw_gear=deck_gear.draw
    if recipe.get('frozen_freight'):
     from .freight_finish import draw as draw_gear
    ha,ge,ma=nav_gear.pop((c,v,heading)) if (c,v,heading) in nav_gear else draw_gear(gear_defs[c,v],pixels,np.minimum(hd,bd),trans,tr,mesh,scale,origins,cam,right,up,centre,rot)
    if merchant_nav.applies(recipe) and navigation and navigation.get('mount')=='mast':merchant_nav.paint_mast(ma,navigation,heading)
    bare=base_pixels.copy()
    houselist=[p for p in ps if 'cylinder' not in p]
    if houselist:
     if funnel_mask.any():
      nd,nn,_,ni=trace(trans(mesh(houselist,scale),houselist,k),origins,-cam,affine_grid=True)
      bare_audit=dict(funnel_roles=np.zeros_like(ni,dtype=np.uint8),doors=np.zeros_like(ni,dtype=bool),lights=[],generic_facades=False,suppress_generic_lights=True) if recipe.get('_navigation_study_plan') else None
      bare,*_=shade_structure(nd,nn,ni,houselist,bare_audit)
     else:bare=pixels.copy()
    if unpainted is not None:
     bare=np.where(funnel_mask,bare,pixels)
    assert np.array_equal(np.where(funnel!=0,funnel,bare),pixels)
    save_layer('base-no-funnel.png',bare!=0,bare)
    save_layer('base.png',pixels!=0,pixels);save_layer('hatches.png',ha!=0,ha);save_layer('gear.png',ge!=0,ge);save_layer('masts.png',ma!=0,ma)
    composite=np.where(ma!=0,ma,np.where(ge!=0,ge,np.where(ha!=0,ha,pixels))).astype(np.uint8)
    im=Image.fromarray(composite,'P');im.putpalette(pal);im.save(dest/name,transparency=0)
    final_pixels=composite
    records[-1].update(hatch_pixels=int(np.count_nonzero(ha)),gear_pixels=int(np.count_nonzero(ge)),mast_pixels=int(np.count_nonzero(ma)),layer_dir=str(layerdir.relative_to(OUT)))
   if pixel_hints.requested(recipe):
    blockers=visible.copy()
    if (c,v) in gear_defs:blockers|=(ha!=0)|(ge!=0)|(ma!=0)
    deck_z=s['deck_z']*SCALE
    grey=recipe.get('deck_colour')=='grey'
    if recipe.get('barge_reviewed'):
     paint=barge_hull_paint.paint(s,hint_surface_ids,hint_normals,hint_loc,s['draft']*SCALE,deck_z,heading,grey)
     if recipe['generation']==2:
      paint=barge_hull_paint.gen2_colours(paint)
    else:
     paint=pixel_hints.paint(hint_surface_ids,hint_normals,hint_loc,s['draft']*SCALE,deck_z,ps,
                            grey=grey,blocked=blockers,generation=s['generation'],heading=heading,
                            breaks=pixel_hints.deck_breaks(s))
    if recipe.get('mail_bulwark_paint'):
     from .mail_study_paint import bulwarks
     paint=bulwarks(paint,hint_surface_ids,hint_normals,recipe['mail_bulwark_paint'])
    equipment=(ha!=0)|(ge!=0)|(ma!=0) if (c,v) in gear_defs else np.zeros_like(visible)
    roof_ids=[i for i,p in enumerate(ps,1) if p['name'].startswith('helm') and not p.get('house_decals', {}).get('roof')]
    roof=visible&np.isin(ids,roof_ids)&(bn[...,2]>.85)&~windows&~equipment
    cap=funnel_mask&np.isin(pixels,CAP)&~equipment
    with funnel_render_policy(recipe):canonical_stack=canonical_funnel_enabled()
    if canonical_stack or (recipe.get('structure_shader',{}).get('funnel') and not recipe.get('freight_layout')):
     owned=[i for i,p in enumerate(ps,1) if p['name'].startswith('funnel') and 'cylinder' in p]
     cap &= ~np.isin(ids,owned)
    fittings=np.zeros_like(paint) if recipe.get('barge_reviewed') else pixel_hints.fitting_paint(recipe,paint,hint_surface_ids,hint_loc,hint_normals@rot,
                                      ~blockers,s['beam']*SCALE/2,deck_z)
    if recipe.get('frozen_freight'):
     from . import freight_finish as FF
     fittings=FF.fittings(recipe,paint,hint_surface_ids,hint_loc,hint_normals@rot,~blockers,s['beam']*SCALE/2,deck_z)
     fittings,far_mask,_,_,_=FF.EDGE.apply(fittings,paint,raw_hull_surface_ids,~blockers)
    terrace=None
    if recipe['family']=='mail' or (recipe['family']=='pax' and s['generation']==2):
     terrace_ids=[i for i,p in enumerate(ps,1)
                  if p['name'] in ('lower-house','upper-saloon','aft-return')
                  and not p.get('house_decals',{}).get('roof')]
     terrace=pixel_hints.terrace_paint(ids,visible&(bn[...,2]>.9)&~equipment&~windows,terrace_ids)
     if recipe.get('structure_shader',{}).get('funnel_rail_clearance')=='strict':
      from .house_design.structure_shader import funnel_rail_exclusion
      hw=(origins-np.where(visible,bd,0)[...,None]*cam-centre)@rot
      hw[...,0]/=scale;hw=(hw+centre)*SCALE
      clear=funnel_rail_exclusion(np.where(visible,ids,0),bn@rot,hw,ps,casing=True,strict=True)&np.isin(ids,terrace_ids)&~equipment&~windows
      terrace[clear]=71+np.indices(ids.shape).sum(0)[clear]%2
    texture,details=pixel_hints.finish(final_pixels,paint,blockers,roof,cap,fittings,terrace=terrace)
    hinted=pixel_hints.apply_overlay(final_pixels,texture)
    if recipe.get('frozen_freight'):
     from .freight_semantic_finish import finish as freight_finish
     hit_world=(origins-np.where(visible,bd,0)[...,None]*cam-centre)@rot
     hit_world[...,0]/=scale;hit_world=(hit_world+centre)*SCALE
     prior=hinted.copy()
     hit_ids=np.where(visible,ids,0)
     hinted=FF.surface_rails(hinted,recipe,ps,hit_ids,hit_world,heading,hint_surface_ids,~blockers,ha,(ge!=0)|(ma!=0),far_mask)
     m=dict(hinted=hinted,prior=prior,hits=hit_ids,world=hit_world,hids=raw_hull_surface_ids,loc=hint_loc,eligible=~blockers,fittings=fittings,equipment=equipment,pal=np.asarray(pal),normals=bn@rot,hnormals=hint_normals@rot)
     with funnel_render_policy(recipe):
      hinted=freight_finish(m,recipe,ps,heading)
     if recipe.get("freight_layout"):
      from .freight_layout.finish import finish as layout_finish
      with funnel_render_policy(recipe):
       hinted=layout_finish(m,recipe,ps,heading,hinted)
     # Late freight finishing owns its output. Reapply only the reserved
     # wheelhouse roof material on genuine, unoccluded roof hits.
     from .composition.materials import get as material
     for i,p in enumerate(ps,1):
      if p['name'].startswith(('wheelhouse','crown-bridge')) and 'box' in p:
       roof=(hit_ids==i)&(bn[...,2]>.88)&~equipment&~windows
       material('roof.wheelhouse-tonal').apply(hinted,roof,world=hit_world,bounds=p['box'])
     details['freight-finish']=np.where(hinted!=prior,hinted,0).astype(np.uint8)
     texture=np.where(hinted!=final_pixels,hinted,0).astype(np.uint8)
     assert np.array_equal(pixel_hints.apply_overlay(final_pixels,texture),hinted)
    contact_mode=recipe.get('structure_shader',{}).get('funnel_contact')
    if recipe.get('structure_shader',{}).get('funnel_rail_clearance'):
     from .house_design.structure_shader import funnel_rail_exclusion
     hw=(origins-np.where(visible,bd,0)[...,None]*cam-centre)@rot
     hw[...,0]/=scale;hw=(hw+centre)*SCALE
     audit=funnel_rail_exclusion(np.where(visible,ids,0),bn@rot,hw,ps,casing=False,strict=True)&~equipment&~windows&~funnel_mask
     records[-1]['contact_pale_pixels']=int(np.count_nonzero(audit & np.isin(hinted,[12,13,14,15])))
     details['contact-audit']=np.where(audit,15,0).astype(np.uint8)
    if contact_mode:
     from .house_design.structure_shader import funnel_contact_finish
     hit_world=(origins-np.where(visible,bd,0)[...,None]*cam-centre)@rot
     hit_world[...,0]/=scale;hit_world=(hit_world+centre)*SCALE
     centres={}
     if k in (13,15,16):
      for ii,p in enumerate(ps,1):
       if 'cylinder' not in p:continue
       x,y,z,r,h=p['cylinder'];pt=np.array([x/SCALE,y/SCALE,(z+h)/SCALE]);pt[0]=centre[0]+(pt[0]-centre[0])*scale;pt=(pt-centre)@rot.T+centre
       q=(pt-origins[0,0])@right*SCALE;phase=.5 if k==13 or round(2*r)%2==0 else 0.;delta=((round(q-phase)+phase-q)*right)@rot;delta[0]/=scale
       centres[ii]=(x+delta[0],y+delta[1])
     audit_contact=recipe.get('_audit_design') and contact_mode!='plinth'
     if audit_contact:contact_before=hinted.copy()
     contact_hits=np.where(visible,ids,0);contact_normals=bn@rot;contact_protected=windows|equipment|funnel_mask
     mask=funnel_contact_finish(hinted,contact_hits,contact_normals,hit_world,ps,recipe,pal,contact_protected,scale=scale,centres=centres,mode=contact_mode)
     if audit_contact:
      from .design_quality import contact_evidence
      records[-1]['design_contact']=contact_evidence(contact_before,hinted,contact_hits,contact_normals,contact_protected,pal)
     details['funnel-contact']=np.where(mask,hinted,0).astype(np.uint8)
     texture=np.where(hinted!=final_pixels,hinted,0).astype(np.uint8)
     assert np.array_equal(pixel_hints.apply_overlay(final_pixels,texture),hinted)
    hint_dir=layerdir/'pixel-hints';hint_dir.mkdir(parents=True,exist_ok=True)
    overlay_path=hint_dir/(heading+'.png');overlay_im=Image.fromarray(texture,'P');overlay_im.putpalette(pal);overlay_im.save(overlay_path,transparency=0)
    detail_paths={}
    for role,layer in details.items():
     filename=f'hint-{role}.png'
     save_layer(filename,layer!=0,layer)
     detail_paths[role]=str((layerdir/filename).relative_to(OUT))
    hinted_path=dest/'pixel-hints'/name;hinted_path.parent.mkdir(parents=True,exist_ok=True);hinted_im=Image.fromarray(hinted,'P');hinted_im.putpalette(pal);hinted_im.save(hinted_path,transparency=0)
    records[-1].update(pixel_hint_overlay=str(overlay_path.relative_to(OUT)),pixel_hint_applied=str(hinted_path.relative_to(OUT)),pixel_hint_details=detail_paths,pixel_hint_pixels=int(np.count_nonzero(texture)),pixel_hints_included=recipe.get('pixel_hints')=='semantic')
   if merchant_nav.applies(recipe) and navigation is not None and navigation['status']=='placed':
    final=hinted if pixel_hints.requested(recipe) else final_pixels
    locations=navigation['locations'].get(heading,[])
    missing=sum(final[row,col]!=index or any(final[row,back]!=1 for back in backs) for row,col,index,backs in locations)
    if missing:records[-1].setdefault('design_warnings',[]).append('P017: Planned navigation light or backing lost during final rendering')
    records[-1]['navigation_visible']=not bool(missing)
   if design_audit is not None:
    from .house_design.palette_ownership import role_evidence
    from .design_quality import navigation_evidence
    final=hinted if pixel_hints.requested(recipe) else final_pixels
    unoccluded=visible&~((ha!=0)|(ge!=0)|(ma!=0)) if (c,v) in gear_defs else visible
    owned=unoccluded&np.isin(ids,[i for i,p in enumerate(ps,1) if p['name'].startswith('funnel') and 'cylinder' in p])
    roles=design_audit['funnel_roles']
    if recipe.get('frozen_freight'):roles[:]=0 # later specialist finish owns the result
    records[-1]['design_funnel_roles']=role_evidence(final,owned,roles)
    if design_audit['generic_facades']:
     apertures=(windows|design_audit['doors'])&unoccluded
     local_normals=bn@rot
     records[-1]['design_facades']=dict(window_pixels=int((windows&unoccluded).sum()),door_frame_pixels=int((design_audit['doors']&unoccluded).sum()),nonwall_apertures=int((apertures&(abs(local_normals[...,2])>=.25)).sum()),door_window_overlap=int((windows&design_audit['doors']&unoccluded).sum()))
     lights=design_audit['lights']
     nav=navigation_evidence(final,unoccluded,apertures,[q[:4] for q in lights])
     for item,q in zip(nav,lights):item['component']=q[4]
     records[-1]['design_generic_navigation']=nav
     if navigation is not None:records[-1]['design_navigation_plan']=navigation
     if recipe.get('_audit_nav_study'):
      safe=np.where(visible,bd,0);local=(origins-safe[...,None]*cam-centre)@rot;local[...,0]/=scale;local=(local+centre)*SCALE
      np.savez_compressed(layerdir/'navigation-study.npz',hits=ids,normals=local_normals,world=local,visible=unoccluded,blocked=apertures)


 result=dict(deck_equipment={f'{c}/{v}':p for (c,v),p in gear_defs.items()},generation=s['generation'],hull={k:v for k,v in s.items() if not k.startswith('_')},length=n,geometry={f'{c}/{v}':p for (c,v),p in defs.items()},records=records);(OUT/f'g{s["generation"]}-{n}.json').write_text(json.dumps(result,indent=2));print(n,'complete',len(records),flush=True);return result

def main():
 import argparse
 from .composer import HULLS,hull_input
 p=argparse.ArgumentParser();p.add_argument('--recipes',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--headings',nargs='+',default=DIRS,choices=DIRS);p.add_argument('--workers',type=int,default=4);args=p.parse_args()
 recipes=json.loads(args.recipes.read_text());out=args.output.resolve();out.mkdir(parents=True,exist_ok=True);jobs=[]
 for h in HULLS:
  rs=[r for r in recipes if r['hull_id']==h['id']]
  if rs:
   s,i=hull_input(h);dest=out/h['id'];dest.mkdir(exist_ok=True);jobs.append((s,i,rs,args.headings,str(dest)))
 with ProcessPoolExecutor(max_workers=args.workers) as pool:list(pool.map(task,jobs))
if __name__=='__main__':main()
