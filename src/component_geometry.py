"""Shared native-unit plans for conventional components.

These are geometry operations, not vessel arrangement policies. Preserve vertex
order, names and per-caller dimensions: they matter to triangulation, hit IDs
and the reviewed surface painters.
"""

import numpy as np

def chamfered_plan(a, b, l, r, ch=0):
    """Counterclockwise box outline in the reviewed vertex order."""
    if ch == 0:
        return [(a,l),(b,l),(b,r),(a,r)]
    vertices = [(a+ch,l),(b-ch,l),(b,l+ch),(b,r-ch),(b-ch,r),
                (a+ch,r),(a,r-ch),(a,l+ch)]
    return vertices


def box_plan(part):
    """Authored polygon takes precedence; otherwise derive the box outline."""
    if 'poly' in part:
        return part['poly']
    a,b,l,r,_,_=part['box']
    return chamfered_plan(a,b,l,r,part.get('ch',0))


def box_rings(part, scale=1):
    """Planar prism rings; keep scalar division order used by the ray tracer."""
    _,_,_,_,bottom,top=part['box']
    poly=box_plan(part)
    return [[(x/scale,y/scale,z/scale) for x,y in poly] for z in (bottom,top)] if scale != 1 else [[(x,y,z) for x,y in poly] for z in (bottom,top)]


def coaming_walls(a,b,l,r,bottom,top,t):
    """Four non-overlapping wall interiors, in stable port/starboard/fore/aft order."""
    return [('port',(a,b,l,l+t,bottom,top)),
            ('starboard',(a,b,r-t,r,bottom,top)),
            ('fore',(a,a+t,l+t,r-t,bottom,top)),
            ('aft',(b-t,b,l+t,r-t,bottom,top))]


def hold_sections(a,b,l,r,bottom,floor,top,t):
    """A recessed centre (floor or cover) and its coaming walls.

    Callers own clearances, materials, chamfers, naming and selection of floor
    versus cover. No clamping: reviewed dimensions remain authoritative.
    """
    return [('floor',(a+t,b-t,l+t,r-t,bottom,floor)),
            *coaming_walls(a,b,l,r,bottom,top,t)]


def station_plan(stations, left, right):
    """Ordered port-forward-to-aft and starboard-aft-to-forward plan.

    Caller owns station ordering, clearances and degeneracy policy.
    """
    return np.vstack((np.c_[stations,left],np.c_[stations[::-1],right[::-1]]))


def span_stations(xs, a, b, tolerance=0.):
    """Include exact endpoints and interior stations, preserving their order."""
    return np.r_[a,xs[(xs>a+tolerance)&(xs<b-tolerance)],b]


def shell(name, stations, widths, centre, z0, z1):
    left=centre-np.asarray(widths)
    right=centre+np.asarray(widths)
    polygon=station_plan(stations,left,right)
    return dict(name=name,box=[float(stations[0]),float(stations[-1]),float(left.min()),
        float(right.max()),float(z0),float(z1)],poly=polygon.tolist(),ch=0,window=False)


def translate_vertical(part, delta):
    """Translate box/cylinder metadata and explicit sweep vertices together.

    Caller owns attachment and any external equipment or layout references.
    This operation is for rigid translation, not changing storey height.
    """
    if 'box' in part:
        part['box'][4] += delta
        part['box'][5] += delta
    if 'cylinder' in part:
        part['cylinder'][2] += delta
    if 'sweep' in part:
        rings = np.asarray(part['sweep'], dtype=float).copy()
        rings[..., 2] += delta
        part['sweep'] = rings.tolist()


def sweep_bounds(rings):
    """Exact native envelope of authored sweep vertices, in box field order."""
    xyz = np.asarray(rings, dtype=float).reshape(-1, 3)
    return [float(v) for i in range(3) for v in (xyz[:, i].min(), xyz[:, i].max())]
