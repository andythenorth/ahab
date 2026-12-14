"""F/G/I/J passenger-mail cargo references, without changing reviewed rhythm."""
from copy import deepcopy
from math import isfinite
from shapely.geometry import box
import numpy as np
from ..hull import native_deck_profile,SCALE
from ..component_geometry import span_stations
from .cargo_space import edge_reference,resolve_edge
from .operations import footprint


def author(recipe):
    parts={p['name']:p for p in recipe['preview_parts']}
    lower=parts['lower-house'];a,b=lower['box'][:2]
    rows=[]
    for hold in recipe['mail_holds']:
        lo,hi=hold['span'];x=hold['crane']
        if hi<=a:
            anchor=None
        elif lo>=b:
            anchor=edge_reference(lower,1,x)
        else:
            raise ValueError('Passenger-mail hold intersects accommodation')
        rows.append(dict(hold=deepcopy(hold),anchor=anchor))
    return rows


def resolve(rows,parts,spec):
    length=spec['length_px'];centre=spec['beam']*SCALE/2
    xs,_,widths=native_deck_profile(spec)
    result=[];solids=[footprint(p) for p in parts if not p['name'].startswith('bulwark')]
    for row in rows:
        h=deepcopy(row['hold']);a,b=h['span'];x=h['crane'];reach=h['reach'];w=h['width']
        dx=0 if row['anchor'] is None else resolve_edge(row['anchor'],parts)-x
        if not all(isfinite(t) for t in (a,b,x,reach,w,dx)) or not (0<=x+dx<a+dx<b+dx<=length and a<=reach<=b and w>0):
            raise ValueError('Invalid passenger-mail hold or crane span')
        if dx:
            h['span']=[a+dx,b+dx];h['crane']=x+dx;h['reach']=reach+dx
        if w>min(np.interp(span_stations(xs,a+dx,b+dx),xs,widths))+.025:
            raise ValueError('Passenger-mail hold exceeds deck width')
        plan=box(a+dx,centre-w/2,b+dx,centre+w/2)
        if any(plan.intersection(p).area>.001 for p in solids):
            raise ValueError('Passenger-mail cargo overlaps accommodation')
        result.append(h)
    if any(a['span'][1]>b['span'][0]+1e-7 for a,b in zip(result,result[1:])):
        raise ValueError('Passenger-mail holds overlap')
    return result
