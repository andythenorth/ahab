"""R124 cargo bank replay from graph-owned boundaries and crane stations.

Preserve the authored topology, fixed gear footprints and coaming thickness.
The graph owns crane plinths; editing a boundary may resize its adjacent
hatch, but does not silently move a different structural node. A reach or
physical support certification is outside this longitudinal contract.
"""
from copy import deepcopy
from math import isfinite
import numpy as np
from ..house_design.cargo_space import edge_reference, resolve_edge
from ..house_design.equipment_attachments import roof_centre, translate_mast_foot
from ..component_geometry import hold_sections, span_stations
from ..hull import SCALE, native_deck_profile
from ..deck_gear import rect

COAMING = .65


def hatch_parts(spec, j, lo, hi):
    xs, zs, widths = native_deck_profile(spec)
    cy = spec['beam'] * SCALE / 2
    h = float(min(np.interp(span_stations(xs,lo,hi),xs,widths))*.5)-.75
    z = min(float(np.interp(lo,xs,zs)),float(np.interp(hi,xs,zs)))-.12
    if h < 2: raise ValueError('Hatch too narrow')
    l,rr=cy-h,cy+h;co=COAMING
    result=[rect(f'cover-{j}' if role=='floor' else f'coaming-{j}-{role[0]}',*bounds,.08 if role=='floor' else .06) for role,bounds in hold_sections(lo,hi,l,rr,z,z+.85,z+1,co)]
    for k,t in enumerate(np.linspace(lo+co,hi-co,4 if hi-lo>=12 else 3)[1:-1]):
        result.append(rect(f'hold-seam-cover-{j}-{k}',t-.30,t+.30,l+co,rr-co,z+.85,z+.96))
    return result


def author(spec, parts, holds, pads, banks, attachments, gear, minimum):
    """Capture the exact reviewed intervals and explicit hold-to-boom links."""
    by={p['name']:p for p in parts}
    stern=by.get('enclosed-poop') or by['aft-promenade-house']
    bounds=[(edge_reference(by['bow-service-locker'],1,banks[0][0]),edge_reference(by['island'],0,banks[0][1])),
            (edge_reference(by['island'],1,banks[1][0]),edge_reference(stern,0,banks[1][1]))]
    # The bow boundary is a maximum of the hull cut and service locker.
    bounds[0][0].update(position=by['bow-service-locker']['box'][1]+.7, floor=spec['raised_end_cuts']['bow']+1.)
    padgroups=[g for g in attachments if 'crane-plinth' in g['owner']]
    if len(padgroups)!=len(pads):raise ValueError('Unpaired crane stations')
    records=[]
    for j,(a,b) in enumerate(holds):
        bank=next(i for i,(lo,hi) in enumerate(banks) if lo-1e-7<=a<b<=hi+1e-7)
        start,end=bounds[bank]
        for (lo,hi),g in zip(pads,padgroups):
            if abs(a-hi-.45)<1e-7:start=edge_reference(by[g['owner']],1,a)
            if abs(b-lo+.45)<1e-7:end=edge_reference(by[g['owner']],0,b)
        records.append(dict(span=[a,b],bank=bank,start=start,end=end))
    stations=[]
    for g in padgroups:
        p=by[g['owner']]; links=[]
        for i in g['records']['gear_lines']:
            x=gear['gear_lines'][i][1][0]
            match=[j for j,(a,b) in enumerate(holds) if abs((a+b)/2-x)<1e-7]
            if len(match)!=1:raise ValueError('Ambiguous served hold')
            links.append([i,match[0]])
        stations.append(dict(owner=g['owner'],box=deepcopy(p['box']),links=links))
    return dict(min_cover=minimum,holds=records,stations=stations,banks=bounds)


def _edge(d,parts):
    x=resolve_edge(d,parts)
    return max(x,d['floor']) if 'floor' in d else x


def resolve(spec, declaration, parts, gear, attachments):
    """Resolve hatches and boom tips after the existing roof-height pass."""
    rows=declaration['holds']; old=[row['span'] for row in rows]
    new=[[_edge(row['start'],parts),_edge(row['end'],parts)] for row in rows]
    banks=[[_edge(a,parts),_edge(b,parts)] for a,b in declaration['banks']]
    minimum=declaration['min_cover']+2*COAMING
    if not isfinite(minimum) or minimum<=0:raise ValueError('Invalid hatch minimum')
    length=spec['length_px']
    for row,(a,b) in zip(rows,new):
        lo,hi=banks[row['bank']]
        if not (0<=lo<=a+1e-7 and b<=hi+1e-7<=length+1e-7 and b-a>=minimum-1e-7):
            raise ValueError('Cargo edit cannot retain minimum hatch and boundary clearance')
    if any(a[1]>b[0]+1e-7 for a,b in zip(new,new[1:])):raise ValueError('Cargo hatches overlap')
    by={p['name']:p for p in parts};groups={g['owner']:g for g in attachments}
    changed=any(abs(a-b)>1e-7 for h,k in zip(old,new) for a,b in zip(h,k))
    for station in declaration['stations']:
        name=station['owner']; p=by[name];ref=station['box'];current=p['box']
        dx,dy=(a-b for a,b in zip(roof_centre(p),roof_centre({'box':ref})))
        # Cargo gear is not scaled with its foundation. Scope edits to rigid
        # plan translation; a changed footprint requires reauthoring the gear.
        if any(abs((current[i+1]-current[i])-(ref[i+1]-ref[i]))>1e-7 for i in (0,2)):
            raise ValueError('Crane plinth footprint edit requires new gear allocation')
        if not any(lo-1e-7<=current[0]<current[1]<=hi+1e-7 for lo,hi in banks):
            raise ValueError('Crane plinth leaves cargo bank')
        if any(a-.45<current[1]-1e-7 and current[0]<b+.45-1e-7 for a,b in new):
            raise ValueError('Crane plinth conflicts with hatch clearance')
        records=groups[name]['records']
        if dx or dy:
            for i in records.get('gear_solids',[]):translate_mast_foot(gear['gear_solids'][i],dx,dy)
            for i in records.get('mast_lines',[]):
                for pt in gear['mast_lines'][i][:2]:
                    if dx:pt[0]+=dx
                    if dy:pt[1]+=dy
            for i in records['gear_lines']:
                pt=gear['gear_lines'][i][0]
                if dx:pt[0]+=dx
                if dy:pt[1]+=dy
        for i,j in station['links']:
            if changed and any(abs(a-b)>1e-7 for a,b in zip(old[j],new[j])):
                gear['gear_lines'][i][1][0]=sum(new[j])/2
    if changed:
        gear['hatches']=[p for j,(a,b) in enumerate(new) for p in hatch_parts(spec,j,a,b)]
    return gear
