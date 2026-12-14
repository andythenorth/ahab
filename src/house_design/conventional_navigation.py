"""Approved conventional Gen 3 light policy; no saved screen-coordinate fixtures.

Use the same facade painter for planning and final windows. One physical bay
may be withheld on mail's middle saloon, only if the pair actually benefits.
"""
import numpy as np
from .decals import (paint_faces, MAIL_CABIN_FRACTIONS, MAIL_CABIN_PHASE,
                     MAIL_CABIN_PITCH, MAIL_CABIN_OPENING)
from .navigation_lights import plan_pair


def applies(recipe):
    # Owner approved the shared GCV rule for bulkers and tankers in 0.6.94.
    return recipe.get('generation') == 3 and recipe.get('family') in ('gcv', 'mail', 'bulker', 'tanker')


def mail_bays(part):
    a,b,*_=part['box'];start=a+MAIL_CABIN_PHASE;pitch=MAIL_CABIN_PITCH;opening=MAIL_CABIN_OPENING
    first,last=MAIL_CABIN_FRACTIONS
    # Same cadence and clipped cabin interval as the grouped mail painter.
    return [(float(t),float(t+pitch)) for t in np.arange(start-pitch,b,pitch)
            if min(t+opening,a+last*(b-a))-max(t,a+first*(b-a))>.65]


def plan(recipe, parts, faces, unoccluded, landings):
    by={p['name']:(i,p) for i,p in enumerate(parts,1)}
    bridge=by.get('wheelhouse')
    if bridge is None:return {}
    # Candidate search does not change the facade unless a bay is reserved.
    # Reuse the real painter's evidence for identical reservation choices.
    actual={hd:(ids,norm,world,unoccluded[hd]) for hd,(ids,norm,world,visible) in faces.items()}
    evidence={}
    def assess(candidate, reference, reserve=None, bounds=None):
        key=None if reserve is None else tuple(reserve)
        if key not in evidence:
            blocked={}
            for hd,(ids,norm,world,visible) in faces.items():
                audit=dict(doors=np.zeros_like(visible),lights=[])
                mask=paint_faces(np.zeros_like(ids,dtype=np.uint8),np.where(visible,ids,0),norm,world,parts,landings[hd],
                                 grouped_family=recipe['family'] if recipe.get('decal_style')=='grouped-bays' else None,
                                 audit=audit,navigation={'reserved_bay':reserve})
                blocked[hd]=(mask|audit['doors'])&unoccluded[hd]
            evidence[key]=blocked
        result=plan_pair([candidate],actual,evidence[key],reference,anchor_bounds=bounds,require_both=True)
        if result and reserve is not None:result['reserved_bay']=list(reserve)
        return result
    if recipe['family']!='mail':
        reference=bridge[1]['box'][0]+1
        primary=assess(bridge,reference)
        if primary:return primary
        # P017 permits a middle/lower white accommodation wall when the
        # wheelhouse cannot carry a compliant pair. No glazing changes.
        for name in ('upper-accommodation','main-saloon'):
            if name in by:
                fallback=assess(by[name],reference)
                if fallback:return fallback
        return {}
    middle=by.get('upper-saloon')
    if middle is None:return assess(bridge,bridge[1]['box'][0]+1) or {}
    a,b,*_=middle[1]['box'];reference=bridge[1]['box'][1]
    bays=mail_bays(middle[1]);fallback=assess(middle,a+1)
    if len(bays)>=2:
        # Choose the bay nearest the aft wheelhouse edge, not the stern of
        # the vessel. Do not consume a second bay or relocate the service door.
        reserve=min(bays,key=lambda q:(abs((q[0]+q[1])/2-reference),-q[0]))
        lo,hi=reserve
        candidate=assess(middle,(lo+hi)/2,reserve,(max(a+.15,lo+.3),min(b-.15,hi-.3)))
        def coverage(p):return sum(len(v) for v in (p or {}).get('locations',{}).values())
        if candidate and coverage(candidate)>=coverage(fallback):return candidate
    return fallback or assess(bridge,bridge[1]['box'][0]+1) or {}
