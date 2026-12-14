"""Reviewed geared-mail cargo groups and their physical anchor references.

Keep the frozen hold, winch, cargo mast pair and boom as one longitudinal
assembly. A graph edit may move a structure-adjacent assembly, but must not
silently compress a reviewed hatch or change the cargo-mast height. This is
not a general reallocation of the passenger and cargo deck.
"""
from copy import deepcopy
from math import isfinite
import numpy as np
from shapely.geometry import Polygon
from .cargo_space import edge_reference, resolve_edge
from .equipment_attachments import translate_mast_foot
from .operations import footprint
from ..component_geometry import translate_vertical
from ..hull import native_deck_profile,SCALE


def author(recipe):
    parts={p['name']:p for p in recipe['preview_parts']}
    eq=recipe['mail_packet_equipment'];rows=[];n=recipe['length_px']
    low=parts['lower-house'];a,b=low['box'][:2]
    for i,h in enumerate(recipe['mail_holds']):
        lo,hi=h['span'];x=h['crane'];fore=hi<=a;rear=lo>=b
        if not (fore or rear):raise ValueError('Mail cargo bank intersects lower-house envelope')
        # Structure-adjacent crane arrangements from the M11–M22 donors:
        # after a fore hold (before lower-house), before an aft hold, and
        # explicitly forecastle-adjacent M16/M20 (small) or M22 (large).
        # All other stations remain hull-fixed; do not infer attachments
        # from the mere existence of a distant forecastle enclosure.
        anchor=None
        if fore and x>hi:anchor=edge_reference(low,0,x)
        elif rear and x<lo:anchor=edge_reference(low,1,x)
        elif fore and x<lo and (recipe['mail_form']=='M22' or (n<=64 and recipe['mail_form'] in ('M16','M20'))):
            anchor=edge_reference(parts['forecastle-house'],1,x)
        names={f'cover-{i}',f'coaming-seam-{i}'}
        hatch=[j for j,p in enumerate(eq['hatches']) if p['name'] in names]
        solids=[j for j,p in enumerate(eq['gear_solids']) if p['name']==f'winch-{i}']
        lines=[j for j,line in enumerate(eq['gear_lines']) if abs(line[0][0]-x)<1e-7 and abs(line[1][0]-h['reach'])<1e-7]
        masts=[2*i,2*i+1]
        if not hatch or len(solids)!=1 or len(lines)!=1 or not all(abs(pt[0]-x)<1e-7 for j in masts for pt in eq['mast_lines'][j][:2]):
            raise ValueError('Geared-mail cargo records do not match reviewed station')
        rows.append(dict(hold=deepcopy(h),anchor=anchor,records=dict(hatches=hatch,gear_solids=solids,gear_lines=lines,mast_lines=masts)))
    return rows


def resolve(spec,rows,parts,eq):
    # Evaluate physical anchor edits before the layer toggles. Retain reference
    # coordinates exactly on the original arrangement. The renderer also
    # resolves independent signal mast attachments separately.
    xs,zs,widths=native_deck_profile(spec);cy=spec['beam']*SCALE/2
    deck=lambda x:float(np.interp(x,xs,zs))
    bank=[];used=set()
    for row in rows:
        hold=row['hold'];x=hold['crane'];anchor=row['anchor']
        dx=0 if anchor is None else resolve_edge(anchor,parts)-x
        if not isfinite(dx):raise ValueError('Invalid mail cargo anchor')
        a,b=hold['span'];a1,b1=a+dx,b+dx;records=row['records'];bank.append((a1,b1))
        for key in ('hatches','gear_solids','gear_lines','mast_lines'):
            for i in records[key]:
                if type(i) is not int or not 0<=i<len(eq[key]) or (key,i) in used:
                    raise ValueError('Invalid or duplicate mail cargo record')
                used.add((key,i))
        if dx:
            # Use the frozen hull profile at the edited position. Preserve
            # the reference hatch seating, upper envelope and seam thickness.
            dzlo=min(deck(a1),deck(b1))-min(deck(a),deck(b))
            dzhi=max(deck(a1),deck(b1))-max(deck(a),deck(b))
            for i in records['hatches']:
                p=eq['hatches'][i];translate_mast_foot(p,dx,0)
                if p['name'].startswith('cover-'):
                    p['box'][4]+=dzlo;p['box'][5]+=dzhi
                else:translate_vertical(p,dzhi)
            dz=deck(x+dx)-deck(x)
            for i in records['gear_solids']:
                p=eq['gear_solids'][i];translate_mast_foot(p,dx,0);translate_vertical(p,dz)
            for key in ('gear_lines','mast_lines'):
                for i in records[key]:
                    for pt in eq[key][i][:2]:pt[0]+=dx;pt[2]+=dz
        # Validate even hull-fixed groups when architecture is moved toward
        # them. The geometry is never compressed by a clearance fallback.
        if not 0<=a1<b1<=spec['length_px'] or not 0<=x+dx<=spec['length_px']:
            raise ValueError('Geared-mail cargo group leaves hull')
    if any(a[1]>b[0]+1e-7 for a,b in zip(bank,bank[1:])):raise ValueError('Geared-mail holds overlap')
    # The original frozen arrangements have independent regression coverage.
    # On any edited parts, retain actual plan and hull constraints. A positive
    # plan intersection is not accepted as a new structure/hold exception.
    solid=[p for p in parts if not p['name'].startswith('bulwark')]
    deckplan=Polygon([(x,cy-w/2) for x,w in zip(xs,widths)]+[(x,cy+w/2) for x,w in zip(xs[::-1],widths[::-1])])
    deckplan=deckplan.buffer(.025);solid_plans=[footprint(q) for q in solid]
    for p in eq['hatches']+eq['gear_solids']:
        plan=footprint(p)
        if not deckplan.covers(plan):raise ValueError('Geared-mail cargo group exceeds deck profile')
        if any(plan.intersection(q).area>.001 for q in solid_plans):raise ValueError('Geared-mail cargo group intersects architecture')
    return eq
