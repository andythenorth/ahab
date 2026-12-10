"""Experimental full-length hull rim: physical surface map, not layout stations.
IDs 1/2: base side/deck. 3/4/5: raised bulwark outer/inner/cap.
ID 6: raised loft deck (separate from base deck). Screen row increases down.
The rim is derived before equipment clipping, never from cargo footprints.
"""
import numpy as np
from .pixel_hints import _shift

def masks(ids):
    deck=ids==2
    above=_shift(ids,-1,0); below=_shift(ids,1,0)
    far=deck & np.isin(above,[0,1])
    near_source=deck & (below==1)
    near=_shift(near_source,-1,0)&(ids==1)
    end=deck & ((_shift(ids,0,-1)==0)|(_shift(ids,0,1)==0))
    far|=end
    near|=deck & (below==0) & ~far
    far &= ~near
    return far,near

def apply(fittings,paint,ids,eligible):
    out=fittings.copy();far,near=masks(ids)
    protected=(out!=0)&~np.isin(out,[139,140,141,142])
    far_ok=far&eligible&~protected; near_ok=near&eligible&~protected
    out[far_ok]=139;out[near_ok]=142
    assert np.all(eligible[out!=0])
    assert not np.any((far_ok|near_ok)&np.isin(ids,[3,4,5,6]))
    return out,far,near,far_ok,near_ok
