"""Shared reviewed roof-contact rail ownership (P023/P027).

Preserves the original RoPax profile exactly. Callers supply roof eligibility
and unoutlined deck paint; no geometry, visibility, or palette policy changes.
The legacy profile parameters are not universal design thresholds.
"""
import math
import numpy as np
from shapely.geometry import Polygon
Q=math.sqrt(.75)
MODES={'independent':None,'coplanar':(.001,.001),'subpixel':(.80,.12)}

def shift(a,dy,dx):
 out=np.zeros_like(a);H,W=a.shape;out[max(0,-dy):min(H,H-dy),max(0,-dx):min(W,W-dx)]=a[max(0,dy):min(H,H+dy),max(0,dx):min(W,W+dx)];return out

def contacts(rec,m,max_step,max_gap):
 """Compatibility adapter for RoPax part/role representation."""
 by={p['name']:p for p in rec['preview_parts']};roofs={}
 for i,name in enumerate(m.component_names,1):
  p=by[name]
  if p['house_decals']['role']=='stack':continue
  top=np.asarray(p['sweep'])[-1];assert np.ptp(top[:,2])<1e-6;roofs[i]=(name,float(top[0,2]),Polygon(top[:,:2]))
 return roof_contacts(roofs,max_step,max_gap)

def roof_contacts(roofs,max_step,max_gap):
 """Determine ownership from explicit ID -> (name, height, polygon) records."""
 pairs={};records=[]
 for i,(name,z,p) in roofs.items():
  for j,(name2,z2,q) in roofs.items():
   if i>=j:continue
   step=abs(z-z2)*Q;gap=p.distance(q)
   if step>max_step+1e-8 or gap>max_gap+1e-8 or p.intersection(q).area>1e-6:continue
   common=p.boundary.intersection(q.boundary.buffer(max_gap+1e-7)).length
   if common<1.2:continue
   owner=i if (z>z2+1e-6 or (abs(z-z2)<=1e-6 and (p.centroid.x,name)<(q.centroid.x,name2))) else j
   pairs[(i,j)]=owner;records.append(dict(a=name,b=name2,owner=roofs[owner][0],step_px=step,gap=gap,contact_length=common))
 return pairs,records

def removal_mask(rid,rail,pairs):
 """Resolve shared boundaries using visible eligible roof IDs and rail mask.
 No palette or family assumptions. Occlusion and physical edge eligibility
 belong to the caller. Keep the reviewed four-neighbour ownership rule.
 """
 roof=rid!=0;allowed=np.ones_like(roof);adjacent=np.zeros_like(roof);owner_neighbor=np.zeros_like(roof);ns=[]
 # Only remove pixels surrounded by their own roof or the owning adjoining roof.
 # Exterior boundaries, corners, visible vertical risers and real gaps are protected.
 for dy,dx in [(0,-1),(0,1),(-1,0),(1,0)]:
  other=shift(rid,dy,dx);orail=shift(rail,dy,dx);same=(other==rid)&roof;owns=np.zeros_like(roof)
  for (i,j),owner in pairs.items():
   loser=j if owner==i else i;owns|=(rid==loser)&(other==owner)&orail
  allowed&=same|owns;adjacent|=owns;ns.append((owns,dy,dx))
 remove=rail&allowed&adjacent
 for owns,dy,dx in ns:owner_neighbor|=shift(remove&owns,-dy,-dx)
 remove&=~owner_neighbor
 for i in np.unique(rid[remove]):
  if (rail&(rid==i)&~remove).sum()<2:remove&=rid!=i
 assert not np.any(remove&~allowed)
 return remove

def shared_rails(pix,flat,ids,norm,vis,m,rec,mode):
 if mode=='independent':return pix.copy(),{},np.zeros_like(vis),[]
 pairs,records=contacts(rec,m,*MODES[mode]);by={p['name']:p for p in rec['preview_parts']};eligible=np.array([0]+[i if by[n]['house_decals']['role']!='stack' else 0 for i,n in enumerate(m.component_names,1)])
 roof=vis&(norm[...,2]>.88)&(eligible[ids]!=0);rid=np.where(roof,ids,0);rail=roof&np.isin(pix,[10,13]);remove=removal_mask(rid,rail,pairs)
 out=pix.copy();out[remove]=flat[remove];assert np.array_equal(out[~remove],pix[~remove]);assert np.all(roof[remove]);assert np.all(np.isin(out[remove],[8,9,71,72,109,110]))
 counts={m.component_names[int(i)-1]:int((remove&(rid==i)).sum()) for i in np.unique(rid[remove])}
 return out,counts,remove,records




def funnel_occlusion_rim(roof, candidates, hits, world, part, parts):
 """Keep real perimeter pixels when a funnel interrupts a visible roof mask.

 Restrict this migration to candidates touching a visible funnel. Use the
 actual projected footprint rather than treating visibility holes as edges.
 If the planar projection cannot be recovered, leave the legacy rim intact.
 """
 from .structure_shader import projected_roof_perimeter
 from .aperture_layout import clearance8
 stack=np.isin(hits,[i for i,p in enumerate(parts,1) if p['name'].startswith('funnel') and 'cylinder' in p])
 near=clearance8(stack)&~stack
 local=roof&candidates&near
 if not local.any():return candidates.copy()
 physical=projected_roof_perimeter(roof,local,world,part)
 if physical is None:return candidates.copy()
 return candidates & (~local | physical)


def physical_perimeter_rim(roof, candidates, world, part):
    """Full projected perimeter policy, with legacy fallback for unsupported roofs."""
    from .structure_shader import projected_roof_perimeter
    physical = projected_roof_perimeter(roof, candidates, world, part)
    return candidates.copy() if physical is None else physical


def generic_roofs(parts):
    """Only roofs with a declared generic checkerboard finish and real plane."""
    from .decals import ROOF
    from .support_geometry import end_surface
    roofs = {}
    for i, part in enumerate(parts, 1):
        if part.get('house_decals', {}).get('roof') not in ROOF:
            continue
        surface = end_surface(part, roof=True)
        if surface is not None:
            roofs[i] = (part['name'], surface.level, surface.plan)
    return roofs


def paint_coplanar_joins(pixels, hits, normals, parts, windows, roofs=None, pairs=None):
    """Approved generic roof contact rule; preserve external rims and apertures."""
    from .decals import ROOF
    if roofs is None:
        roofs = generic_roofs(parts)
    if pairs is None:
        pairs, _ = roof_contacts(roofs, *MODES['coplanar'])
    if not pairs:
        return np.zeros_like(windows)
    rid = np.where((normals[..., 2] > .9) & np.isin(hits, list(roofs)), hits, 0)
    rail = (rid != 0) & (pixels == 13) & ~windows
    removed = removal_mask(rid, rail, pairs)
    for i in roofs:
        rr, cc = np.where(removed & (rid == i))
        pixels[rr, cc] = np.asarray(ROOF[parts[i-1]['house_decals']['roof']])[(rr+cc)%2]
    return removed
