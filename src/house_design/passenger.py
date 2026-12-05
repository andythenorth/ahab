"""Opt-in, hull-aware mail, passenger and vehicle-ferry house grammar."""

from copy import deepcopy
from itertools import product

import numpy as np

from ..composer import generate
from ..hull import SCALE, hull_rings
from ..render_variants import design, rect

def shell(name, stations, widths, centre, z0, z1):
    left=centre-np.asarray(widths)
    right=centre+np.asarray(widths)
    polygon=np.vstack((np.c_[stations,left],np.c_[stations[::-1],right[::-1]]))
    return dict(name=name,box=[float(stations[0]),float(stations[-1]),float(left.min()),
        float(right.max()),float(z0),float(z1)],poly=polygon.tolist(),ch=0,window=False)


def ferry_variants(original,n,f):
    roof=next(p for p in original if p['name']=='vehicle-deck-roof')
    a,b,y0,y1,e,top=roof['box']
    mid=(a+b)/2
    for mode in range(1,3):
        parts=deepcopy(original)
        rise=(0,.65,1.10)[mode-1] * min(1,n/72)
        upper_scale=(1.,.87,1.07)[mode-1]
        anchor=a+1 if f=='roro' else mid
        base_z=top-.35
        for p in parts:
            name=p['name']
            if 'box' in p:
                box=p['box']
                if name.startswith('vehicle-deck-'):
                    if name=='vehicle-deck-roof':
                        box[4]+=rise
                    box[5]+=rise
                else:
                    box[4]+=rise
                    box[5]+=rise
                    box[:2]=[min(b-.05,max(a+.05,anchor+(x-anchor)*upper_scale)) for x in box[:2]]
                    if name.startswith('wheelhouse'):
                        p.update(window=False,house_decals=dict(facade='wheelhouse',lights=f=='roro'))
                        box[5]+=(.30,.75,.45)[mode-1]
                    elif name=='upper-saloon':
                        p.update(window=False,house_decals=dict(facade='saloon'))
            else:
                p['cylinder'][0]=anchor+(p['cylinder'][0]-anchor)*upper_scale
                p['cylinder'][2]+=rise
                if p['cylinder'][2]-rise>base_z+2 and p['cylinder'][4]>=5:
                    p['cylinder'][4]-=.3
        # No other body parts may enter the lane below the deck roof.
        new_roof=next(p for p in parts if p['name']=='vehicle-deck-roof')
        assert new_roof['box'][:4]==roof['box'][:4]
        for p in parts:
            if not p['name'].startswith('vehicle-deck-'):
                if 'box' in p:
                    assert a<=p['box'][0]<p['box'][1]<=b and p['box'][4]>=top+rise-.2
                else:
                    x,_,z,rad,_=p['cylinder']
                    if x-rad < a or x+rad > b or z < top+rise-.2:
                        break
        else:
            yield parts,dict(lower='vehicle opening with original clear width',clear_height=new_roof['box'][4]-next(p for p in parts if p['name']=='vehicle-deck-port')['box'][4],upper_scale=upper_scale,paired=(f=='bidi'))
            continue
        # Retain the authored longitudinal support when a stack is too close
        # to a roof edge after scaling.
        parts=deepcopy(original)
        for p in parts:
            if p['name'].startswith('wheelhouse'):
                p.update(window=False,house_decals=dict(facade='wheelhouse',lights=f=='roro'))
        yield parts,dict(lower='original vehicle deck',upper='glazing control',paired=(f=='bidi'))

def passenger_variants(spec,f,g,n,combinations):
    rings=np.asarray(hull_rings(spec))*SCALE
    x=rings[:,0,0]
    deck=rings[:,0,2]
    half=(rings[:,-1,1]-rings[:,0,1])*.5
    cy=spec['beam']*SCALE*.5
    lowers={'mail':[(.29,.83),(.36,.85),(.23,.79)],'pax':[(.16,.85),(.24,.83),(.19,.89)]}
    compact=n<=64
    for lower_choice,i in combinations:
        left,right=lowers[f][lower_choice]
        a,b=n*left,n*right
        span=b-a
        stations=np.array([a,a+.7,a+1.7,a+2.9,b-3.1,b-1.7,b-.7,b])
        widths=np.interp(stations,x,half)*[.66,.87,.968,.998,.998,.973,.87,.66]
        z=np.interp(np.linspace(a,b,17),x,deck)
        low=float(z.max())+(3.5 if compact else 4.8)
        base=shell('lower-house',stations,widths,cy,float(z.min())-.47,low)
        base.update(hull_side_run=[float(stations[3]),float(stations[-4])],
                    house_decals=dict(facade='lower-pax' if f=='pax' else 'lower-mail'))
        u=a+span*(.16 if i==1 else .10)
        coverage=(.79,.60,.59)[i] if f=='pax' else (.66,.52,.53)[i]
        v=min(b-2.8,u+span*coverage)
        # Retain enough length for a bridge and a supported stack.
        v=max(v,u+9.5)
        uw=float(np.interp([u,v],stations,widths).min())*(.83 if i!=1 else .73)
        high=low+(2.25 if compact else 3.45)+(.8 if i==1 else 0)
        upper=shell('upper-saloon',[u,u+1.05,v-1.4,v],uw*np.array([.81,1,1,.75]),cy,low-.11,high)
        upper['house_decals']=dict(facade='saloon')
        be=u+min(8.7,(v-u)*.43)
        bh=high+(2.2 if compact else 3.12)
        bw=uw*.81
        bridge=rect('wheelhouse',u+.18,be,cy-bw,cy+bw,high-.12,bh,.38)
        bridge['house_decals']=dict(facade='wheelhouse')
        visor=rect('bridge-visor',u-.20,be+.27,cy-bw-.25,cy+bw+.25,bh-.09,bh+.44,.32)
        visor['house_decals']=dict(roof='bridge-marker')
        parts=[base,upper,bridge,visor]
        support=[['hull','lower-house'],['lower-house','upper-saloon'],['upper-saloon','wheelhouse'],['wheelhouse','bridge-visor']]
        home='upper-saloon'
        radius=1.05 if compact else 1.45
        sx=v-radius-.43
        sz=high
        if i==2 and b-v>4:
            start=v-1.15
            stop=b-1.45
            tw=uw*.77
            sz=low+(1.40 if compact else 2.25)
            aft=shell('aft-return',[start,start+.75,stop-.70,stop],tw*np.array([.85,1,1,.74]),cy,low-.11,sz)
            sx=(start+stop)*.5
            home='aft-return'
            parts.append(aft)
            support.append(['lower-house','aft-return'])
        stack=dict(name='funnel',cylinder=[sx,cy,sz-.12,radius,(3.6 if compact else 4.8)+(g==2)*.6],
                   fixed=False,segments=24,smooth=True)
        assert u<be<sx+radius and u<v<=b-.5
        parts.append(stack)
        support.append([home,'funnel'])
        yield parts,dict(lower_choice=lower_choice+1,upper_choice=i+1,lower_span=[a,b],upper_span=[u,v],side_join=base['hull_side_run'],support=support)

def alternate_ferry(base,spec):
    g,f,n=(base[k] for k in ('generation','family','length_px'))
    choices=[generate(g,f,n,base['hull_id'],1289708077,i) for i in range(1,10)]
    choices=[r for r in choices if r['architecture']!=base['architecture']]
    def difference(r):
        a,b,*_=r['main']
        lo,hi,*_=base['main']
        paired=1 if len(r.get('bridges',[]))!=len(base.get('bridges',[])) else 0
        return paired,abs(a-lo)+abs(b-hi)
    candidate=max(choices,key=difference)
    parts=design(spec,candidate)
    for p in parts:
        if p['name'].startswith('wheelhouse'):
            p.update(window=False,house_decals=dict(facade='wheelhouse',lights=f=='roro'))
        elif p['name']=='upper-saloon':
            p.update(window=False,house_decals=dict(facade='saloon'))
    roof=next(p for p in parts if p['name']=='vehicle-deck-roof')
    lane=[p for p in parts if p['name'] in ('vehicle-deck-port','vehicle-deck-starboard')]
    assert len(lane)==2 and lane[1]['box'][2]>lane[0]['box'][3]
    assert (f=='roro')==any(p['name']=='vehicle-deck-bulkhead' for p in parts)
    if f=='bidi':
        assert abs(sum(roof['box'][:2])-n)<1e-6
    return dict(candidate,id='D',pixel_hints='semantic',deck_colour='warm',preview_parts=parts),dict(
        architecture=candidate['architecture'],vehicle_openings='both ends' if f=='bidi' else 'stern',
        clear_width=lane[1]['box'][2]-lane[0]['box'][3],clear_height=roof['box'][4]-lane[0]['box'][4])


def graph_from_parts(recipe, parts, layout):
    """Write resolved meshes and their support edges as an editable graph."""
    edges = {child: parent for parent, child in layout.get('support', [])}
    nodes = []
    for part in parts:
        name = part['name']
        parent = edges.get(name)
        if parent is None:
            parent = _vehicle_support(part, parts)
        nodes.append(dict(id=name, on=parent, part=deepcopy(part)))
    return dict(version=1, kind='resolved-house', hull_id=recipe['hull_id'],
                family=recipe['family'], candidate=recipe['id'],
                layout=layout, nodes=nodes)


def _vehicle_support(part, parts):
    name = part['name']
    if name.startswith('vehicle-deck-'):
        return 'hull'
    if 'box' in part:
        a, b, _, _, z, _ = part['box']
        x = (a+b)/2
    else:
        x, _, z, _, _ = part['cylinder']
    roofs = [
        p for p in parts
        if p is not part and 'box' in p and not p['name'].startswith(('wheelhouse', 'vehicle-deck-port', 'vehicle-deck-starboard', 'vehicle-deck-bulkhead'))
        and p['box'][0] <= x <= p['box'][1] and abs(p['box'][5]-z) <= .24
    ]
    if roofs:
        return min(roofs, key=lambda p: abs(p['box'][5]-z))['name']
    bridges = [
        p for p in parts if p['name'].startswith('wheelhouse') and p is not part
        and p['box'][0] <= x <= p['box'][1] and abs(p['box'][5]-z) <= .24
    ]
    return bridges[0]['name'] if bridges else 'hull'


def candidate_graphs(spec, recipe, *, matrix=False):
    """Return three candidates, or cross all passenger lower and upper choices."""
    family = recipe['family']
    if family in ('mail', 'pax'):
        combinations = list(product(range(3), repeat=2)) if matrix else [(i, i) for i in range(3)]
        variants = passenger_variants(spec, family, spec['generation'], spec['length_px'], combinations)
        keys = [f'L{i+1}U{j+1}' for i, j in combinations] if matrix else 'BCD'
    elif family in ('roro', 'bidi'):
        if matrix:
            raise ValueError('Storey matrices are available for mail and passenger ships')
        variants = ferry_variants(design(spec, recipe), spec['length_px'], family)
        keys = 'BC'
    else:
        raise ValueError(f'Unsupported family: {family}')
    graphs = [
        graph_from_parts(dict(recipe, id=key), parts, layout)
        for key, (parts, layout) in zip(keys, variants, strict=True)
    ]
    if family in ('roro', 'bidi'):
        alternate, layout = alternate_ferry(recipe, spec)
        graphs.append(graph_from_parts(alternate, alternate['preview_parts'], layout))
    return graphs


def compose_passenger(h, f, seed, index, strength, selection):
    """Expose the earlier passenger storey matrix via the normal composer."""
    from ..composer import hull_input
    from .operations import rng, footprint, top, bottom
    from .resolved import build_resolved_parts
    n=h['length_px'];g=h['generation'];spec,_=hull_input(h)
    gen=rng(f'{seed}:{index if strength else 0}',f,n,'passenger-layout')
    combinations=[(i,j) for i in range(3) for j in range(3)]
    if strength:gen.shuffle(combinations)
    label=f'g{g}-{f}-{n}-{index:04d}'
    for lower,upper in combinations:
        try:
            parts,layout=next(passenger_variants(spec,f,g,n,[(lower,upper)]))
            graph=graph_from_parts(dict(hull_id=h['id'],family=f,id=label),parts,layout)
            parts=build_resolved_parts(graph)
            by={p['name']:p for p in parts}
            for q in graph['nodes']:
                if q['on']=='hull':continue
                p=q['part'];parent=by[q['on']];fp=footprint(p)
                if abs(bottom(p)-top(parent))>.25 or footprint(parent).intersection(fp).area/fp.area<(.65 if q['id']=='bridge-visor' else .85):
                    raise ValueError('Unsupported upperworks')
            break
        except (AssertionError,ValueError,StopIteration):continue
    else:raise ValueError(f'No supported passenger arrangement for {h["id"]}')
    architecture=f'passenger storeys L{lower+1} U{upper+1}'
    return dict(id=label,generation=g,family=f,length_px=n,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,architecture=architecture,label=architecture,architecture_family=f,house_graph=graph,preview_parts=parts,passenger_house=True,primitive_ids=dict(lower=lower,upper=upper))
