"""Deterministic native placement of a single fixed stencil on owned hits.

The caller supplies one eligible logical face and real supporting deck hits.
These are local projected placement rules, not an all-heading graph solver.
"""
import numpy as np


def stamp_mask(decal,face,row,col):
    face=np.asarray(face,dtype=bool)
    if face.ndim!=2 or not isinstance(row,(int,np.integer)) or not isinstance(col,(int,np.integer)):
        raise ValueError('Native face mask and integer raster anchor required')
    h,w=decal.height,decal.width
    if min(row,col)<0 or row+h>face.shape[0] or col+w>face.shape[1]:
        raise ValueError('Decal outside native raster')
    sl=np.s_[row:row+h,col:col+w]
    occupied=np.asarray(decal.pattern)!=0
    if not face[sl][occupied].all():raise ValueError('Decal outside owned face')
    mask=np.zeros_like(face);mask[sl]=occupied
    return mask,sl


def _edge_distances(face,row,col,h,w):
    # Distance along the bounding-box edges on the actual raster face,
    # not its global bbox (which can encompass another face or a hole).
    distances=[]
    for edge in ([(row,c,-1,0) for c in range(col,col+w)],
                 [(r,col+w-1,0,1) for r in range(row,row+h)],
                 [(row+h-1,c,1,0) for c in range(col,col+w)],
                 [(r,col,0,-1) for r in range(row,row+h)]):
        ds=[]
        for y,x,dy,dx in edge:
            d=0
            while 0<=y+dy<face.shape[0] and 0<=x+dx<face.shape[1] and face[y+dy,x+dx]:
                y+=dy;x+=dx;d+=1
            ds.append(d)
        distances.append(min(ds))
    return distances


def _clearance(mask,distance):
    if not distance:return mask.copy()
    padded=np.pad(mask,distance)
    out=np.zeros_like(mask)
    for dy in range(2*distance+1):
        for dx in range(2*distance+1):
            out|=padded[dy:dy+mask.shape[0],dx:dx+mask.shape[1]]
    return out


def fits(decal,face,row,col,*,blocked=None,landing=None):
    face=np.asarray(face,dtype=bool)
    try:mask,sl=stamp_mask(decal,face,row,col)
    except ValueError:return False
    rules=decal.constraints
    # The transparent holes do not occupy pixels, but the full decal bbox is
    # still required to lie on its parent face for edge measurements.
    if not face[sl].all():return False
    distances=_edge_distances(face,row,col,decal.height,decal.width)
    if any(d<lo or (hi is not None and d>hi) for d,lo,hi in zip(distances,rules.edge_min,rules.edge_max)):return False
    if blocked is not None:
        if blocked.shape!=face.shape:raise ValueError('Invalid blocked mask')
        if np.any(mask&_clearance(blocked.astype(bool),rules.separation)):return False
    if rules.landing:
        bottom=row+decal.height
        if landing is None or landing.shape!=face.shape or bottom>=face.shape[0]:return False
        if not landing[bottom,col:col+decal.width].all():return False
    return True


def place(decal,pixels,row,col,*,face,normals=None,heading=None,blocked=None,landing=None):
    from .decals import paint_fitted
    if pixels.shape!=face.shape:raise ValueError('Ownership mask must match raster')
    if not fits(decal,face,row,col,blocked=blocked,landing=landing):
        raise ValueError('Decal fails placement constraints')
    if normals is not None:
        if normals.shape!=face.shape+(3,) or np.any(abs(normals[...,2][face])>=.25):
            raise ValueError('Placement requires owned vertical-face hits')
    return paint_fitted(decal,pixels,row,col,face=face,normals=normals,heading=heading)


def nearest(decal,face,target_row,target_col,*,blocked=None,landing=None,max_distance=None):
    """Best valid integer anchor, with stable row/column tie-breaking."""
    if max_distance is not None and (not np.isfinite(max_distance) or max_distance<0):
        raise ValueError('Invalid snap distance')
    candidates=[]
    for row,col in zip(*np.where(face)):
        score=(row+(decal.height-1)/2-target_row)**2+(col+(decal.width-1)/2-target_col)**2
        if max_distance is None or score<=max_distance**2:
            candidates.append((score,int(row),int(col)))
    for _,row,col in sorted(candidates):
        if fits(decal,face,row,col,blocked=blocked,landing=landing):return row,col
    return None


def repeat(decal,face,targets,*,blocked=None,landing=None,max_distance=None):
    """Place requested targets in order and reserve each accepted stencil."""
    occupancy=np.zeros_like(face,bool) if blocked is None else blocked.copy().astype(bool)
    result=[]
    for row,col in targets:
        pos=nearest(decal,face,row,col,blocked=occupancy,landing=landing,max_distance=max_distance)
        if pos is None:continue
        mask,_=stamp_mask(decal,face,*pos);occupancy|=mask
        result.append(pos)
    return tuple(result)
