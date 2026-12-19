"""Production Gen 2 colliers: frozen deck profiles and discrete arrangements."""
import json
from pathlib import Path
from ..component_geometry import hold_sections
import numpy as np
from ..hull import SCALE
from .. import deck_gear
from .operations import rng
from .collier_arrangements import load_arrangements, select_arrangement
from .resolved import build_resolved_parts
from .cargo_space import box_edge, resolve_equal_banks
from ..component_geometry import span_stations

def r20_arrangements(n, layout):
    return load_arrangements(f'{n}-r20-{layout.lower()}.json')


def compose(h,seed,index,strength,selection,arrangement_index=None, *, wing_policy="reviewed"):
    n=h['length_px']; layout=h['collier_layout_variant']
    ordinal=index if arrangement_index is None else arrangement_index
    r=select_arrangement(n,r20_arrangements(n,layout),20,seed,index,strength,selection,arrangement_index)
    # R23 frozen architectural modes; independent of the reviewed house slot.
    from .collier_r23 import prepare, FROZEN_MODES
    modes=list(FROZEN_MODES[n])
    if strength:
        rng(seed,'collier-r23',n,ordinal//len(modes)).shuffle(modes)
    mode=modes[ordinal%len(modes)] if strength else modes[0]
    cargo_mast = prepare(r,mode,n)
    # R26: activate the reviewed face-owned glazing in normal recipes.
    from .collier_r26 import prepare as prepare_glazing
    prepare_glazing(r,n)
    if n==112:
        from .collier_r25 import prepare as prepare_poop
        prepare_poop(r, "G-low-cabin" if r["reviewed_arrangement"].endswith("/112-B4") else "H-open-poop")
    assert build_resolved_parts(r['house_graph'])==r['preview_parts']
    from .collier_linked import allocate, frozen_hull_record
    from .collier_topdown import compose_bridge
    profile = frozen_hull_record(h, 'profile.json')
    spec = frozen_hull_record(h, 'spec.json')
    if wing_policy != "reviewed":r["wing_policy"]=wing_policy
    compose_bridge(r,spec,profile)
    # The linked cargo/hull constraints settle the final station of the whole
    # bridge island, not a new independent wheelhouse position.
    allocate(h,r,cargo_mast,meta=profile)
    from .steam_roles import collier
    collier(r['house_graph'], reviewed=True)
    return r


def resolved_cargo(s,r,parts):
    """Project reviewed R20 banks and the associated R23 cargo mast."""
    declaration=r.get('house_graph',{}).get('equal_hold_reservation')
    if r.get('geometry_source')!='house_graph' or declaration is None:return r
    holds=resolve_equal_banks(declaration,parts)
    reference=[h for bank in declaration['banks'] for h in bank['holds']]
    q=dict(r,study_equal_holds=holds)
    mast=declaration.get('cargo_mast')
    if holds!=reference:
        from .collier_g2 import profile
        xs,zs,width=profile(s)
        for a,b,w,_ in holds:
            if b>s['length_px'] or w>float(np.min(np.interp(span_stations(xs,a,b),xs,width)))-.25+1e-7:
                raise ValueError('Edited collier hold exceeds deck width or length')
    if mast is not None:
        # Reviewed R20 production modes use either the inter-hold gap or the
        # aft working strip; do not infer a new mast arrangement.
        if mast['between_holds']:
            q['r23_cargo_x']=mast['reference_x'] if holds==reference else (holds[1][1]+holds[2][0])/2
        else:
            plant=box_edge(parts,mast['owner'],0)
            unchanged=holds==reference and plant==declaration['banks'][1]['end']['reference']
            q['r23_cargo_x']=mast['reference_x'] if unchanged else (plant+holds[-1][1])/2
    return q


def validate_derived_profile(s,r,parts):
    """Refuse infeasible linked cargo/house geometry on a derived R20 deck.

    The family-specific clearance and physical-support constraints stay here,
    rather than inside the common profile transformer or cargo allocator.
    """
    from .collier_g2 import check,profile
    q=resolved_cargo(s,r,parts)
    q=dict(q,preview_parts=parts)
    try:
        check(s,q)
    except AssertionError as exc:
        raise ValueError('Infeasible collier assembly or hold clearance on derived hull') from exc
    xs,zs,width=profile(s)
    for a,b,w,_ in q['study_equal_holds']:
        knots=span_stations(xs,a,b)
        if not (0<=a<b<=s['length_px']) or np.ptp(np.interp(knots,xs,zs))>1e-7 or w>float(np.min(np.interp(knots,xs,width)))-.25+1e-7:
            raise ValueError('Derived collier hold crosses deck transition or exceeds available beam')
    return q


def equipment(s,r,parts):
    r=resolved_cargo(s,r,parts)
    meta=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());cy=s['beam']*SCALE/2
    def deck(x):return float(np.interp(x,meta['profile_x'],meta['profile_z']))
    R=deck_gear.rect;opt=r['overlays'];h=[];masts=[];mast_solids=[];gear=[]
    t=1.20
    if opt.get('hatches'):
        for i,(a,b,w,height) in enumerate(r['study_equal_holds']):
            floor=max(deck(a),deck(b))+.10;bottom=min(deck(a),deck(b))-.12;top=floor+height;l,u=cy-w/2,cy+w/2
            for role,box in hold_sections(a,b,l,u,bottom,floor,top,t):
                p=R(('hold-' if role=='floor' else 'coaming-')+f'{i}-{role}',*box);p.update(hold_style=role,hold_span=[a,b]);h.append(p)
    x=r['collier_layout']['fore']*.60;z=deck(x);H=r['r18']['mast_height']
    if opt.get('masts'):
        masts=[([x,cy,z+H*.54],[x,cy,z+H],1,65),([x,cy,z+H-.9],[x,cy,z+H],1,67)]
        mast_solids=[dict(name='foremast-lower',cylinder=[x,cy,z-.08,.69,H*.55],segments=12,fixed=True,smooth=True)]
    if opt.get('gear'):
        gear=[R('mast-step',x-.65,x+.65,cy-.65,cy+.65,z-.10,z+.65)]
    finish=r.get('hold_finish','r22-unified') if r.get('collier_layout_variant') else None
    spec = dict(hold_finish=finish,hatches=h,gear_solids=gear,gear_lines=[],mast_lines=masts,mast_solids=mast_solids,styles=['open'],role_ramps=True,r18=True,r19=dict(lip=.65,colour=150,thickness=t),coaming_ramp=[145,146,148,150],hold_ramp=[2,3,4,5])

    if r.get("r23_mode"):
        from .collier_r23 import add_equipment
        return add_equipment(r,parts,deck,cy,spec)
    return spec
