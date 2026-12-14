"""Longitudinal cargo reservations relative to an authoritative house edge.

The forward limit is hull-fixed; the aft limit follows the forward face of
an authored accommodation component, subject to a hull-fixed ceiling.
Reference coordinates are retained exactly on unchanged geometry.
"""
from copy import deepcopy
from math import isfinite

import numpy as np


def box_edge(parts, owner, edge):
    """Resolve a named longitudinal physical edge from authoritative parts."""
    matches = [p for p in parts if p['name'] == owner and 'box' in p]
    if len(matches) != 1 or edge not in (0, 1):
        raise ValueError(f'Invalid cargo reserve owner or edge: {owner}')
    value = matches[0]['box'][edge]
    if not isfinite(value):
        raise ValueError(f'Invalid cargo reserve edge: {owner}')
    return value


def edge_reference(part, edge, position):
    """Attach a reviewed longitudinal boundary to a named physical edge."""
    return dict(owner=part['name'], edge=edge, reference=part['box'][edge], position=position)


def resolve_edge(declaration, parts):
    current = box_edge(parts, declaration['owner'], declaration['edge'])
    reference, position = declaration['reference'], declaration['position']
    if not all(isfinite(v) for v in (reference, position)):
        raise ValueError('Invalid cargo edge reference')
    delta = current-reference
    return position if delta == 0 else position+delta


def forward_reservation(owner, part, start, end, *, end_limit):
    """Author the reviewed reserve and its physical reference attachment."""
    return dict(owner=owner, reference_x=part['box'][0], start=start,
                end=end, end_limit=end_limit)


def resolve_forward(declaration, parts, length):
    """Return a native span; refuse infeasible edits rather than clip cargo."""
    owner = declaration['owner']
    start, end, reference, limit = (declaration[k] for k in
                                    ('start', 'end', 'reference_x', 'end_limit'))
    current = box_edge(parts, owner, 0)
    if not all(isfinite(v) for v in (start, end, reference, limit, current, length)) or not (
            0 <= start < end <= min(reference, limit) + 1e-7 and limit <= length
            and 0 <= current <= length):
        raise ValueError('Invalid cargo reserve declaration')
    delta = current - reference
    resolved_end = end if delta == 0 else min(end + delta, limit)
    if not start < resolved_end <= min(current, length) + 1e-7:
        raise ValueError('Insufficient longitudinal cargo space')
    return start, resolved_end


def remap_held_cargo(equipment, span):
    """Resize reviewed holds proportionally, retaining working gaps and gear.

    Map the mast and boom endpoints through the same piecewise longitudinal
    mapping as the holds. No new random choices. Existing exact equipment is
    retained when its reference span is unchanged. Not a general reach solver.
    """
    lo, hi = equipment['spans'][0]
    start, end = span
    if start == lo and end == hi:
        return equipment
    result = deepcopy(equipment)
    holds = equipment['holds']
    if not holds or len(equipment['spans']) != 1:
        raise ValueError('Expected one cargo span with reviewed holds')
    lengths = np.asarray([b-a for a,b in holds])
    gaps = [holds[i+1][0]-holds[i][1] for i in range(len(holds)-1)]
    left, right = holds[0][0]-lo, hi-holds[-1][1]
    available = end-start-left-right-sum(gaps)
    if min(lengths) <= 0 or min([left,right]+gaps) < -1e-7:
        raise ValueError('Invalid reviewed cargo division')
    weights = lengths/lengths.sum()
    if available*min(weights) <= 3:
        raise ValueError('Cargo reserve cannot retain reviewed hold rhythm')
    new=[]; pos=start+left
    for i,w in enumerate(weights):
        new.append([pos,pos+w*available]);pos=new[-1][1]+(gaps[i] if i<len(gaps) else 0)
    old_knots=[lo]+[v for h in holds for v in h]+[hi]
    new_knots=[start]+[v for h in new for v in h]+[end]
    for mast in result['masts']:
        mast['x']=float(np.interp(mast['x'],old_knots,new_knots))
        mast['booms']=[[float(np.interp(x,old_knots,new_knots)),h] for x,h in mast['booms']]
        if any(a-.5 < mast['x'] < b+.5 for a,b in new):
            raise ValueError('Cargo reserve would violate mast clearance')
    result.update(spans=[[start,end]],holds=new)
    return result


def equal_hold_capacity(spans, gap_rows, counts, *, min_length=4.2):
    """Shared bottleneck calculation for linked banks of equal-length holds.

    A bank span includes its internal working gaps, not external clearances.
    No family-specific positioning or equipment assumptions enter this solver.
    """
    if not spans or not len(spans)==len(gap_rows)==len(counts):
        raise ValueError('Expected matching cargo banks, gaps and counts')
    capacities=[]
    for (lo,hi),gaps,count in zip(spans,gap_rows,counts):
        if type(count) is not int or count<1 or len(gaps)!=count-1 or not all(isfinite(v) for v in (lo,hi,*gaps)) or lo<0 or hi<=lo or any(g<0 for g in gaps):
            raise ValueError('Invalid cargo bank dimensions')
        capacities.append((hi-lo-sum(gaps))/count)
    length=min(capacities)
    if not isfinite(min_length) or min_length<=0 or length<min_length:
        raise ValueError('Cargo banks cannot retain minimum equal hold length')
    return length


def plan_linked_run(start, end, counts, gap_rows, separators, *, min_length=4.2):
    """Solve a contiguous longitudinal run of linked banks and fixed separators.

    Separators are (fore clearance, structure length, aft clearance). The
    result gives both bank spans and physical structure spans. A caller can
    constrain the result against hull, support and equipment geometry.
    """
    if not counts or len(counts)!=len(gap_rows) or len(separators)!=len(counts)-1 or any(type(n) is not int or n<1 for n in counts):
        raise ValueError('Invalid linked run topology')
    if not all(isfinite(v) for v in (start,end)) or not 0<=start<end:
        raise ValueError('Invalid linked run limits')
    if any(len(g)!=n-1 or any(not isfinite(v) or v<0 for v in g) for n,g in zip(counts,gap_rows)) or any(len(s)!=3 or any(not isfinite(v) or v<0 for v in s) or s[1]<=0 for s in separators):
        raise ValueError('Invalid linked run gaps or separators')
    net=end-start-sum(sum(g) for g in gap_rows)-sum(sum(s) for s in separators)
    length=net/sum(counts)
    if not isfinite(min_length) or min_length<=0 or length<min_length:
        raise ValueError('Linked run cannot retain minimum equal hold length')
    banks=[]; structures=[]; pos=start
    for i,(count,gaps) in enumerate(zip(counts,gap_rows)):
        bank=[]
        for j in range(count):
            bank.append([pos,pos+length]);pos=bank[-1][1]+(gaps[j] if j<len(gaps) else 0)
        banks.append(bank)
        if i<len(separators):
            fore,width,aft=separators[i];a=pos+fore;b=a+width
            structures.append([a,b]);pos=b+aft
    if abs(pos-end)>1e-7:
        raise ValueError('Linked cargo run does not close')
    return dict(length=length,banks=banks,structures=structures)


def partition_hold_banks(holds, a, b):
    """Classify ordered authored holds around a structural separator."""
    fore = [list(h) for h in holds if h[1] <= a]
    aft = [list(h) for h in holds if h[0] >= b]
    if not fore or not aft or fore+aft != list(map(list,holds)):
        raise ValueError('Expected two ordered hold banks around island')
    return fore, aft


def equal_bank_reservation(parts, holds, *, island, machinery):
    """Capture equal reviewed hold banks on either side of a bridge island.

    The fore limit is hull-fixed; the other limits retain their reviewed
    offsets from the island and machinery. Width, height and gaps are fixed.
    """
    by = {p['name']: p for p in parts}
    a,b = by[island]['box'][:2]
    fore, aft = partition_hold_banks(holds, a, b)
    return dict(banks=[dict(holds=fore, start=fore[0][0],
                            end=edge_reference(by[island],0,fore[-1][1])),
                       dict(holds=aft, start=edge_reference(by[island],1,aft[0][0]),
                            end=edge_reference(by[machinery],0,aft[-1][1]))])


def resolve_equal_banks(declaration, parts, *, min_length=4.2):
    """Preserve equal hold lengths across banks, gaps and fixed cross sections.

    On edited geometry, the shortest available length per hold governs both
    banks. Surplus space remains at the aft end of each bank. Not a general
    two-dimensional collision or gear reach solver.
    """
    banks=declaration['banks']; rows=[]; spans=[]; unchanged=True
    if len(banks)!=2:raise ValueError('Expected two cargo banks')
    for bank in banks:
        hs=bank['holds']; a=bank['start']; b=bank['end']
        lo=resolve_edge(a,parts) if isinstance(a,dict) else a
        hi=resolve_edge(b,parts)
        if not hs or not all(len(h)==4 and all(isfinite(v) for v in h) and h[1]>h[0] and min(h[2:])>0 for h in hs):
            raise ValueError('Invalid reviewed holds')
        gaps=[v[0]-u[1] for u,v in zip(hs,hs[1:])]
        if not all(isfinite(v) for v in (lo,hi)) or lo<0 or any(g<0 for g in gaps):raise ValueError('Invalid cargo bank')
        spans.append((lo,hi))
        unchanged &= lo==hs[0][0] and hi==hs[-1][1]
        rows.append((hs,lo,gaps))
    reference=[h for hs,_,_ in rows for h in hs]
    if max(h[1]-h[0] for h in reference)-min(h[1]-h[0] for h in reference)>1e-7:
        raise ValueError('Reference holds are not equal')
    if any(a[1]>b[0] for a,b in zip(reference,reference[1:])):
        raise ValueError('Reference holds overlap')
    if unchanged:return deepcopy(reference)
    length=equal_hold_capacity(spans,[g for _,_,g in rows],[len(h) for h,_,_ in rows],min_length=min_length)
    result=[]
    for hs,pos,gaps in rows:
        for i,h in enumerate(hs):
            result.append([pos,pos+length,*h[2:]])
            pos=result[-1][1]+(gaps[i] if i<len(gaps) else 0)
    if any(a[1]>b[0] for a,b in zip(result,result[1:])):raise ValueError('Cargo banks overlap')
    return result
