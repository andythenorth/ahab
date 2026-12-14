"""Derive longitudinal above-water hull profiles without mutating base assets.

Promoted from the reviewed R20 mesh study. Native-unit station profiles retain
plan geometry and waterline; only above-water section heights are remapped.
This is not general Boolean CSG or arbitrary painted-hull transfer.
"""
from copy import deepcopy
from types import SimpleNamespace
import math
import numpy as np
from PIL import Image
from .hull import hull_rings, ship_faces, HEADING_DEGREES, W, H
from .mesh import _face, compile_faces, trace
from .pixel_hints import classify_hull_faces, paint
from .palette import load_palette


def move_profile_transition(profile, index, delta):
    """Translate one adjacent station pair, preserving its height and slope.

    Caller supplies the permissible parallel-sided deck bounds. Other
    transitions and end stations remain fixed; reject overlap.
    """
    q=deepcopy(profile);x=q['profile_x'];z=q['profile_z']
    if len(x)!=len(z) or not 0<index<len(x)-2 or not np.isfinite([*x,*z,delta]).all() or not all(a<b for a,b in zip(x,x[1:])):
        raise ValueError('Invalid deck profile transition')
    a,b=x[index]+delta,x[index+1]+delta
    lo,hi=q['rectangular_deck_limits']
    if not (x[index-1]<a<b<x[index+2] and lo<=a<b<=hi):
        raise ValueError('Transition outside available parallel deck')
    old=[x[index],x[index+1]];x[index:index+2]=[a,b]
    if 'breaks' in q:
        q['breaks']=[[a,b] if p==old else p for p in q['breaks']]
    return q

def clip(poly,axis,cut,sign):
    result=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da,db=(a[axis]-cut)*sign,(b[axis]-cut)*sign
        if da>=-1e-12: result.append(a)
        if da*db<0 and abs(da)>1e-12 and abs(db)>1e-12:
            p=a+(b-a)*da/(da-db);p[axis]=cut;result.append(p)
    return np.array(result)
def split(polys,axis,cut):
    result=[]
    for p in polys:
        if p[:,axis].min()<cut-1e-12 and p[:,axis].max()>cut+1e-12:result.extend([clip(p,axis,cut,1),clip(p,axis,cut,-1)])
        else:result.append(p)
    return result

def rebuild_deck_profile(spec,m):
    """Compile the derived hull and preserve semantic surface IDs."""
    px=m['profile_x'];pz=m['profile_z'];water=spec['draft']*64
    if len(px)!=len(pz) or len(px)<2 or not np.isfinite([*px,*pz]).all() or px[0]!=0 or px[-1]!=spec['length_px'] or any(a>=b for a,b in zip(px,px[1:])) or min(pz)<=water:
        raise ValueError('Invalid above-water deck profile')
    base=ship_faces(spec);ids=classify_hull_faces(spec,base,hull_rings);px=m['profile_x'];pz=m['profile_z']
    rings=np.asarray(hull_rings(spec))*64;xs,zs=rings[:,0,0],rings[:,0,2];water=spec['draft']*64;faces=[];surface=[]
    for face,i in zip(base,ids):
        polys=[face.xyz*64]
        for cut in px[1:-1]:polys=split(polys,0,cut)
        polys=split(polys,2,water)
        for poly in polys:
            v=poly.copy();x,z=v[:,0],v[:,2];above=z>water;old=np.interp(x,xs,zs);new=np.interp(x,px,pz);v[above,2]=water+(z[above]-water)*(new[above]-water)/(old[above]-water)
            for k in range(1,len(v)-1):
                tri=_face(v[0]/64,v[k]/64,v[k+1]/64,'metal','deck' if i==2 else 'hull',outward=face.normals[0]);
                if tri is not None:faces.append(tri);surface.append(i)
    dv=np.concatenate([f.xyz*64 for f,i in zip(faces,surface) if i==2]);assert np.max(abs(dv[:,2]-np.interp(dv[:,0],px,pz)))<1e-7
    return compile_faces(faces),np.asarray(surface,dtype=np.uint16)

def render_profile_hull(s,m,ids,head,scale,breaks):
    """Reproduce the reviewed R20 indexed hull paint, not manual paint transfer."""
    n=s['length_px'];centre=np.array([n/128,s['beam']/2,0.]);cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5]);right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right)
    sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/64,(H/2-np.arange(H)-.5)/64);origins=np.array([centre[0],centre[1],.43])+sx[...,None]*right+sy[...,None]*up+cam*3
    a=math.radians(HEADING_DEGREES[head]);co,si=math.cos(a),math.sin(a);rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    vv=m.vertices.copy();vv[:,:,0]=centre[0]+(vv[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    rm=SimpleNamespace(vertices=(vv-centre)@rot.T+centre,normals=nn@rot.T,materials=m.materials,component_ids=ids)
    d,normal,_,hit=trace(rm,origins,-cam,affine_grid=True);loc=(origins-np.where(hit!=0,d,0)[...,None]*cam-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*64
    pix=paint(hit,normal,loc,s['draft']*64,s['deck_z']*64,generation=2,heading=head,breaks=breaks)
    im=Image.fromarray(pix,'P');im.putpalette(load_palette());im.info['transparency']=0;return im


def materialise_profile(spec, headings, profile, folder):
    """Write a reproducible derived asset set to a caller-owned output folder.

    All eight indexed hull rasters are emitted for export/replay. The caller
    groups recipes by profile; the existing hull-surface cache handles ray
    maps. No persistent derived mesh cache or vocabulary mutation.
    """
    import json
    from pathlib import Path
    from .mesh import mesh_save
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    public={k:v for k,v in spec.items() if not k.startswith('_')}
    mesh,ids=rebuild_deck_profile(public,profile)
    mesh_save(mesh,folder/'mesh.npz');np.save(folder/'surface_ids.npy',ids)
    for name,value in (('profile',profile),('spec',public),('headings',headings)):
        (folder/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    for rec in headings['sprites']:
        heading=rec['heading']
        render_profile_hull(public,mesh,ids,heading,rec['scale'],profile['breaks']).save(folder/(heading+'.png'),transparency=0)
    return dict(spec,_mesh=str(folder/'mesh.npz'),_hull_dir=str(folder))


def resolve_profile_attachment(spec, recipe, base):
    """Resolve an explicit graph-owned transition from its current house edge.

    Initially restricted to the proven R20 profile/paint contract. Do not
    derive other manually finished hulls or silently accept unknown policies.
    """
    from .house_design.resolved import recipe_graph_parts
    from .house_design.cargo_space import box_edge
    graph=recipe.get('house_graph',{})
    declaration=graph.get('hull_profile')
    if declaration is None:return None,recipe
    if (not spec.get('_collier_reviewed_hull') or not recipe.get('collier_layout_variant')
            or recipe.get('geometry_source')!='house_graph' or recipe.get('raised_ends')
            or declaration!=dict(kind='deck-transition',index=3,owner='bridge-island',edge=0)):
        raise ValueError('Unsupported derived hull attachment policy')
    parts=recipe_graph_parts(recipe)
    x=box_edge(parts,declaration['owner'],declaration['edge']);i=declaration['index']
    delta=x-base['profile_x'][i]
    derived=None if abs(delta)<1e-10 else move_profile_transition(base,i,delta)
    if derived is not None:
        derived['forward_well_clear_px']=derived['profile_x'][3]-derived['profile_x'][2]
    current=base if derived is None else derived
    q=deepcopy(recipe)
    knots=np.c_[current['profile_x'],current['profile_z']].tolist()
    for node in q['house_graph']['nodes']:
        if 'collier_profile' in node['part']:node['part']['collier_profile']=knots
    q['preview_parts']=recipe_graph_parts(q)
    return derived,q
