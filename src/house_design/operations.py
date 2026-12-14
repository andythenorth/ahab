"""Shared resolved-graph footprint, level and seeded selection operations."""
import hashlib,random,copy
from shapely.geometry import Polygon, Point, box as clip_box
from shapely.geometry.polygon import orient
from ..component_geometry import box_plan, translate_vertical
from math import isfinite
from .semantics import validate_semantics
from .support_graph import attached_subtree, attached_forest
def rng(seed, family, n, role):
    return random.Random(int.from_bytes(hashlib.sha256(f'{seed}:{family}:{n}:{role}'.encode()).digest()[:8],'big'))

def footprint(p):
    if 'cylinder' in p:
        x,y,_,r,_=p['cylinder']; return Point(x,y).buffer(r,quad_segs=12)
    return Polygon(box_plan(p))

def top(p):return p['box'][5] if 'box' in p else p['cylinder'][2]+p['cylinder'][4]
def bottom(p):return p['box'][4] if 'box' in p else p['cylinder'][2]
def supported_on(parent, child, *, plan_tolerance, vertical_tolerance):
    """Plan containment and vertical contact for conventional resolved parts.

    Callers retain their tolerances and explicit exceptions. This is a footprint
    check, not a load-bearing or swept-roof analysis.
    """
    return (footprint(parent).buffer(plan_tolerance).covers(footprint(child))
            and abs(top(parent)-bottom(child)) < vertical_tolerance)

def from_polygon(p,polygon,z0,z1,name):
    q=copy.deepcopy(p);polygon=orient(polygon,sign=1);a,l,b,r=polygon.bounds
    q.update(name=name,box=[a,b,l,r,z0,z1],poly=[list(v) for v in list(polygon.exterior.coords)[:-1]],ch=0)
    return q

def descendants(nodes,key):
 return attached_subtree(nodes,key)

def transform(nodes,key,old,new,sz=1):
 # Whole supported subtree receives same plan transform; only selected parent gets a new storey height.
 a,b,l,r,z0,z1=old;aa,bb,ll,rr,zz0,zz1=new;sx=(bb-aa)/(b-a);sy=(rr-ll)/(r-l)
 fx=lambda x:aa+(x-a)*sx;fy=lambda y:ll+(y-l)*sy
 selected=descendants(nodes,key)
 if any('storeys' in q for q in selected):
  raise ValueError('Authored storeys require an explicit storey-aware transform')
 if any('sweep' in q['part'] for q in selected):
  raise ValueError('Swept geometry requires an explicit sweep-aware transform')
 for q in selected:
  p=q['part']
  if 'box' in p:
   x1,x2,y1,y2,h1,h2=p['box'];p['box']=[fx(x1),fx(x2),fy(y1),fy(y2),zz0 if q['id']==key else h1+zz1-z1,zz1 if q['id']==key else h2+zz1-z1]
   if 'poly' in p:p['poly']=[[fx(x),fy(y)] for x,y in p['poly']]
   p['ch']*=min(sx,sy)
  else:
   x,y,h,radius,height=p['cylinder'];p['cylinder']=[fx(x),fy(y),h+zz1-z1,radius*min(1,sx,sy),height]



def translate_assembly(nodes, roots, *, dz):
    """Rigid native vertical motion of complete attachment forests, atomically.

    Caller owns external layout/equipment metadata and hull/parent clearance.
    Known absolute-coordinate decal metadata is rejected rather than left stale.
    No implicit movement of unselected supports; no affine sweep deformation.
    Preserves part dictionary identity for callers with existing part indexes.
    """
    if not isfinite(dz):
        raise ValueError('Nonfinite assembly translation')
    from .resolved import build_resolved_parts
    build_resolved_parts(dict(version=1,kind='resolved-house',nodes=nodes))
    selected=attached_forest(nodes,roots)
    staged=[]
    for node in selected:
        q=copy.deepcopy(node)
        validate_semantics(q)
        part=q['part']
        # These existing painter fields encode absolute coordinates. Until they
        # have a typed transform contract, refuse rather than detach decals.
        decals=part.get('house_decals',{})
        if dz and any(k in decals for k in ('centred_storey','saloon_span_top','side_outline')):
            raise ValueError(f"{q['id']}: absolute decal metadata requires a dedicated transform")
        if ('box' in part and 'cylinder' in part) or not any(k in part for k in ('box','cylinder','sweep')):
            raise ValueError(f"{q['id']}: ambiguous or missing geometry")
        import numpy as np
        envelope=part.get('box',part.get('cylinder',part.get('sweep')))
        if not np.isfinite(envelope).all():
            raise ValueError(f"{q['id']}: nonfinite geometry")
        if 'sweep' in part:
            from ..component_geometry import sweep_bounds
            rings=np.asarray(part['sweep'],dtype=float)
            if rings.ndim!=3 or rings.shape[-1]!=3 or rings.shape[0]<2 or rings.shape[1]<3 or not np.isfinite(rings).all():
                raise ValueError(f"{q['id']}: malformed swept geometry")
            if 'cylinder' in part or ('box' in part and not np.allclose(sweep_bounds(rings),part['box'],rtol=0,atol=1e-7)):
                raise ValueError(f"{q['id']}: inconsistent sweep envelope")
        translate_vertical(part,dz)
        if 'storeys' in q:
            for storey in q['storeys']:
                storey['z']=[v+dz for v in storey['z']]
        validate_semantics(q)
        if not np.isfinite(part.get('box',part.get('cylinder',part.get('sweep')))).all():
            raise ValueError(f"{q['id']}: translation overflow")
        staged.append((node,q))
    for node,q in staged:
        node['part'].update(q['part'])
        if 'storeys' in q:node['storeys']=q['storeys']
    return tuple(node['id'] for node in selected)
