"""Shared resolved-graph footprint, level and seeded selection operations."""
import hashlib,random,copy
from shapely.geometry import Polygon, Point, box as clip_box
from shapely.geometry.polygon import orient
from ..component_geometry import box_plan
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
 ids={key}
 for q in nodes:
  if q['on'] in ids:ids.add(q['id'])
 return [q for q in nodes if q['id'] in ids]

def transform(nodes,key,old,new,sz=1):
 # Whole supported subtree receives same plan transform; only selected parent gets a new storey height.
 a,b,l,r,z0,z1=old;aa,bb,ll,rr,zz0,zz1=new;sx=(bb-aa)/(b-a);sy=(rr-ll)/(r-l)
 fx=lambda x:aa+(x-a)*sx;fy=lambda y:ll+(y-l)*sy
 for q in descendants(nodes,key):
  p=q['part']
  if 'box' in p:
   x1,x2,y1,y2,h1,h2=p['box'];p['box']=[fx(x1),fx(x2),fy(y1),fy(y2),zz0 if q['id']==key else h1+zz1-z1,zz1 if q['id']==key else h2+zz1-z1]
   if 'poly' in p:p['poly']=[[fx(x),fy(y)] for x,y in p['poly']]
   p['ch']*=min(sx,sy)
  else:
   x,y,h,radius,height=p['cylinder'];p['cylinder']=[fx(x),fy(y),h+zz1-z1,radius*min(1,sx,sy),height]

