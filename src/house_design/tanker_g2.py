"""Gen 2 tanker restart: copy collier house parts, fit them to tanker GA.
No physical cargo top or pipework. Native hulls, original collier painter.
"""
from copy import deepcopy
import numpy as np
from shapely.geometry import Point
from . import collier_g2 as C
from .operations import rng,footprint,top,bottom, supported_on
from ..component_geometry import shell
from .resolved import graph_from_parts, build_resolved_parts
from .cargo_space import edge_reference, resolve_edge
from ..composer import hull_input
from ..hull import SCALE


def compose(h,seed,index,strength,selection):
    s,_=hull_input(h);n=s['length_px'];trial=f'{seed}:{index if strength else 0}'
    for i in range(24):
        try:
            r=candidate(s,h,trial if not i else f'{trial}:{i}');check(s,r);break
        except (ValueError,AssertionError) as e:last=e
    else:raise ValueError(f'tanker {n}/{trial}: {last}')
    rid=f'g2-tanker-{n}-{index:04d}';r.update(id=rid,seed=seed,ordinal=index,strength=strength,hull_selection=selection,variant='generated',grammar_version=4,tanker_g2=True,freight_house=True,architecture_family='tanker',tanker_retries=i)
    r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(support=r.pop('_edges'),**r['tanker_layout']))
    assert build_resolved_parts(r['house_graph'])==r['preview_parts']
    r.setdefault('structure_shader', {})['funnel_contact'] = 'deep-monotone'
    r['geometry_source']='house_graph'
    r['house_graph']['tank_deck_reservation']=tank_deck_reservation(r,r['preview_parts'])
    return r


def candidate(s,h,trial,branch=None,stern=None,study=None,shoulder_mode=None):
    n=s['length_px'];xs,zs,width=C.profile(s);cy=s['beam']*SCALE/2;B=2*cy;tip=float(xs[-1]);size=(n-44)/84
    def R(role):return rng(trial,'tanker-restart',n,role)
    if n==44:return small_aft(s,h,trial)
    design=study or R('proportion').choice(['balanced','balanced','long'])
    branch=branch or R('anchor').choice(['N','J','Q'] if n<=96 else ['N','J'])
    stern=stern or R('stern').choice(['A','B','C','D'] if n<=64 else ['A','B','C'])
    # Real donor: call the collier composer candidate, copy its authored parts.
    donor=C.candidate(s,h,f'{trial}:forward-donor');plant=C.candidate(s,h,f'{trial}:aft-donor')
    source={p['name']:p for p in donor['preview_parts']};plant_source={p['name']:p for p in plant['preview_parts']}
    island=deepcopy(source['bridge-island']);wh=deepcopy(source['wheelhouse']);orig_a,orig_b=island['box'][:2];L=orig_b-orig_a
    fore=donor['collier_layout']['fore'];rr=R('anchor-position')
    # N straddles the forecastle shoulder; J and Q sit on the working deck.
    # Shoulder location is tied to the actual deck break, not nominal LOA.
    # Longitudinally bias one terrace instead of two equal slivers.
    if design!='grounded':L=max(L, (wh['box'][1]-wh['box'][0])/(.67 if design=='balanced' else .62)+.8)
    seat=shoulder_mode or R('shoulder-seat').choices(['fore','straddle','aft'],[4,5,2])[0]
    overlap=rr.uniform(.38,.58) if seat=='round30' and branch=='N' else {'fore':.63,'straddle':.48,'aft':.32}.get(seat,.48)+R('seat-jitter').uniform(-.035,.035)
    a=fore-L*overlap if branch=='N' else n*rr.uniform(.25,.33)-L/2 if branch=='J' else n*rr.uniform(.31,.36)-L/2
    a=max(3.5,a);b=a+L;dx=a-orig_a
    def knots(a,b,extra=()):return np.unique(np.round(np.r_[a,xs[(xs>a)&(xs<b)],extra,b],7))
    def deck(x):return np.interp(x,xs,zs)
    def half(x):return np.interp(x,xs,width)/2
    def face(p,kind='doors'):
        p.update(collier_finish=R(p['name']+'-finish').choice(['deck','deck','warm']),collier_style=kind,collier_profile=np.c_[xs,zs].tolist(),study_finish='projected2');return p
    parts=[];edges=[]
    def add(p,parent='hull'):parts.append(p);edges.append([parent,p['name']]);return p
    def body(template,name,a,b,roof,ww,extra=()):
        k=knots(a,b,extra);w=np.minimum(half(k)-.08,ww(k));assert min(w)>.1
        q=deepcopy(template);q.update(shell(name,k,w,cy,float(min(deck(k)))-.15,float(roof)));return q
    def boxfit(p,a,b,w,lo,hi):
        p['box']=[float(a),float(b),float(cy-w),float(cy+w),float(lo),float(hi)];p.pop('poly',None);p['ch']=min(p.get('ch',.2),(b-a)/4,w/2);return p
    k=knots(a,b);ground=float(max(deck(k)));ih=top(island)-bottom(island)
    # N rests on a broad, low hull-colour shoulder; J uses a low solid
    # hull-contoured plinth; Q preserves the inset walkways. Never add the
    # full donor foundation height on top of an already raised forecastle.
    raised=branch in ('N','J');parent='hull';baseground=ground
    if raised:
        original=source.get('island-foundation',island)
        rise=R('foundation-rise').uniform(.35,.95) if branch=='N' else R('foundation-rise').uniform(.8,1.45)
        foundation=body(original,'island-foundation',a,b+.35,ground+rise,lambda k:half(k)-.08)
        foundation.update(rail_colour='hull',island_foundation=True,house_decals={'roof':'deck'})
        foundation.pop('collier_finish',None);foundation.pop('stair_dir',None)
        add(foundation);parent=foundation['name'];baseground=top(foundation)
    iw=(island['box'][3]-island['box'][2])/2
    ih=min(ih,3.7+size*.45) if branch!='Q' else max(3.0,min(ih,3.55+size*.35))
    if design!='grounded':ih=min(ih,3.35+size*.5) if branch!='Q' else ih
    if branch=='Q':iw=min(iw,B*.43)
    # A slightly fuller N/J lower island is supported across the shoulder,
    # with a deliberate visible terrace around the narrower cabin.
    iw=min(max(iw, B*.41 if branch!='Q' else iw),float(min(half(k)))-.38)
    boxfit(island,a,b,iw,baseground-.08 if raised else float(min(deck(k)))-.15,baseground+ih)
    if n<80:island['stair_dir']=0
    add(face(island),parent)
    wa,wb,wl,wr,wz,wt=wh['box'];ww=(wr-wl)/2
    if design=='grounded':wa+=dx;wb+=dx;hh=wt-wz
    else:
        hh=max(3.6,min(wt-wz,4.15+size*.25));depth=min(L-2.0,max(wb-wa,hh*(1.70 if design=='balanced' else 1.98),L*.62))
        # A forward cabin with an aft terrace, or an aft cabin with forward
        # terrace: both keep a real sill/roof boundary at native resolution.
        margin=L-depth; setback=margin*R('bridge-setback').choice([.30,.70]);wa=a+setback;wb=wa+depth
    ww=min(ww,float(min(half(knots(wa,wb))))-.25,iw-(.80 if design=='grounded' else 1.05))
    assert ww>1.6
    boxfit(wh,wa,wb,ww,top(island)-.08,top(island)+hh-.08);wh['collier_roof']=R('bridge-roof').choice(['grey','grey','deck']);add(face(wh),island['name'])
    # Copy the collier aft casing, using GCV's shift/truncate/short-terrace
    # envelope logic and tanker A/B/C/D terminations. Fit at stern stations.
    main=deepcopy(plant_source['aft-machinery']);pa,pb,pl,pr,pz,pt=main['box'];al=pb-pa;ph=pt-pz
    env=R('aft-envelope').choice(['standard','shift','truncate','short-terrace'] if n>=96 else ['standard','truncate']);gap={'A':3.4+size,'B':1.3,'C':2.5+size,'D':.12}[stern]
    if env=='shift' and stern!='D':gap=max(.9,gap-1.)
    if env=='truncate':al*=.85
    if design!='grounded':
        # Golden-section bias, not a fixed ratio: clamp against cargo reserve.
        desired=L*R('mass-ratio').uniform(1.48,1.83)
        al=.42*al+.58*desired
        if design=='long':al*=1.07
        al=min(al,tip-gap-b-max(10,n*.29))
    if env=='short-terrace' and stern!='D':gap=min(gap,2.4)
    end=tip-gap;start=end-al;assert start-b>=max(8,n*.24)
    roof=float(max(deck(knots(start,end))))+max(2.9,min(ph-.25,4.15+size*.45));aw=(pr-pl)/2;low=None
    if stern=='A':
        c1=end-min(2.8,al*.25);c2=end-min(1.15,al*.11)
        main=body(main,'aft-machinery',start,end,roof,lambda k:np.minimum(aw,np.where(k<c1,aw,np.where(k<c2,aw*.78,aw*.54))),[c1-.05,c1,c2-.05,c2])
    elif stern=='C':
        split=end-max(3.,al*R('rear-room').uniform(.27,.37));lowroof=max(float(max(deck(knots(split,end))))+1.8,roof-1.6)
        main=body(main,'aft-machinery',start,split,roof,lambda k:np.full_like(k,aw));low=body(main,'stern-room',split+.035,end,lowroof,lambda k:np.full_like(k,aw*.77))
    else:main=body(main,'aft-machinery',start,end,roof,lambda k:half(k) if stern=='D' else np.full_like(k,aw))
    add(face(main,R('aft-facade').choice(['doors','bays']))); 
    if low:add(face(low))
    # Actual collier stack, independently placed and fitted to main/low roof.
    f=deepcopy(plant_source['funnel-stack']);_,_,_,rad,height=f['cylinder'];rad=min(rad,2.3);height*=.76 if branch=='Q' else .86; height=min(height,max(5.5,(top(wh)-roof)*.65+6.4+size*.8))
    slot=R('funnel-position').choice(['fore','middle','aft']);target=start+(end-start)*{'fore':.24,'middle':.5,'aft':.76}[slot];p=low if low and slot=='aft' else main
    def slots(p,rad):
        a,b=p['box'][:2];return [float(x) for x in np.arange(a+rad+.15,b-rad-.1,.12) if footprint(p).buffer(.001).covers(Point(x,cy).buffer(rad,quad_segs=12))]
    opts=slots(p,rad)
    if not opts:p=main;opts=slots(p,rad)
    while not opts and rad>1.2:rad-=.1;opts=slots(p,rad)
    assert opts;fx=min(opts,key=lambda x:abs(x-target));mount='main'
    if R('funnel-mount').choice([True,False]) and p is main:
        t=deepcopy(plant_source.get('boiler-casing',source['bridge-island']));t['name']='boiler-casing';length=min((p['box'][1]-p['box'][0])*.72,rad*2+3.5);halfwidth=min(aw*.64,rad+1.6);mid=float(np.clip(fx,p['box'][0]+length/2+.15,p['box'][1]-length/2-.15));boxfit(t,mid-length/2,mid+length/2,halfwidth,top(p)-.08,top(p)+1.5+size*.65)
        if footprint(p).buffer(.025).covers(footprint(t)) and footprint(t).buffer(.025).covers(Point(fx,cy).buffer(rad,quad_segs=12)):
            t.pop('stair_dir',None);add(face(t),p['name']);p=t;mount='raised'
    f['cylinder']=[fx,cy,top(p)-.08,rad,height];add(f,p['name'])
    style=R('cargo-class').choice(['standard','parcel']);stations=[]
    for x in [max(2.,a*.55),b+2.,start-2.]+([b+(start-b)*.35,b+(start-b)*.65] if style=='parcel' else [b+(start-b)*.5]):
        if 2<x<tip-2:
            y=min(3.,float(half(x))*.45);stations.extend([[float(x),-y],[float(x),y]])
    layout=dict(proportion=design,shoulder=fore,shoulder_seat=seat if branch=='N' else None,branch=branch,stern=stern,bridge_fraction=(a+b)/2/n,forward_span=[a,b],aft_span=[start,end],envelope=env,funnel_position=slot,funnel_mount=mount,donor_branch=donor['collier_layout']['branch'],donor_plant=plant['collier_layout']['plant'])
    return dict(hull_id=h['id'],family='tanker',generation=2,length_px=n,preview_parts=parts,_edges=edges,tanker_trial=trial,tanker_layout=layout,architecture=f'{branch}/{stern}',label=f'{branch}/{stern} / {style}',tank_deck=style,tanker_stations=stations,overlays=dict(hatches=False,gear=True,masts=True),deck_colour='warm',pixel_hints='semantic',foundation_join=raised)


def small_aft(s,h,trial):
    from . import gcv_g2 as G
    # Exact GCV house graph and face-decal parts, no freight equipment.
    # GCV's seed can be a string; preserve donor identity for reproducibility.
    g=G.compose(h,trial,0,1,'auto');parts=deepcopy(g['preview_parts']);edges=deepcopy(g['house_graph']['layout']['support'])
    a=min(p['box'][0] for p in parts if 'box' in p);b=max(p['box'][1] for p in parts if 'box' in p);w=next(p for p in parts if p['name']=='wheelhouse')
    style=rng(trial,'tanker',44,'cargo-class').choice(['standard','parcel']);xs,zs,width=C.profile(s)
    stations=[[float(x),float(y)] for x in (5.,a*.55,a-2.) for y in (-1.8,1.8)]
    return dict(hull_id=h['id'],family='tanker',generation=2,length_px=44,preview_parts=parts,_edges=edges,tanker_trial=trial,tanker_layout=dict(branch='GCV',stern='GCV',forward_span=[0.,0.],aft_span=[a,b],proportion='GCV-donor',bridge_fraction=(w['box'][0]+w['box'][1])/88),architecture='GCV aft',label=f'GCV aft / {style}',tank_deck=style,tanker_stations=stations,overlays=dict(hatches=False,gear=True,masts=True),deck_colour=g['deck_colour'],pixel_hints='semantic',gcv_donor=True,foundation_join=False)


def check(s,r):
    xs,zs,width=C.profile(s);cy=s['beam']*SCALE/2;by={p['name']:p for p in r['preview_parts']}
    for p in by.values():
        fp=footprint(p);assert fp.is_valid
        for x,y in fp.exterior.coords:assert abs(y-cy)<=np.interp(x,xs,width)/2+.05,(p['name'],x,y)
    for pa,ch in r.get('_edges',r.get('house_graph',{}).get('layout',{}).get('support',[])):
        if pa!='hull':assert supported_on(by[pa],by[ch],plan_tolerance=.06,vertical_tolerance=.15),(pa,ch)
    q=by['wheelhouse']['box'];assert q[1]-q[0]>=(3.5 if r.get('gcv_donor') else 4.59) and q[5]-q[4]>=3
    return True


def tank_deck_reservation(r,parts):
    """Author the existing forward and aft clearance boundaries, not a new GA."""
    a,b=r['tanker_layout']['forward_span'];start,end=r['tanker_layout']['aft_span']
    by={p['name']:p for p in parts}
    if r['length_px']==44:
        aft=min((p for p in parts if 'box' in p),key=lambda p:p['box'][0])
        return dict(fore=None,aft=edge_reference(aft,0,start),stations=deepcopy(r['tanker_stations']))
    return dict(fore=[edge_reference(by['bridge-island'],0,a),edge_reference(by['bridge-island'],1,b)],
                aft=edge_reference(by['aft-machinery'],0,start),stations=deepcopy(r['tanker_stations']))


def tank_deck_bounds(r,parts):
    declaration=r.get('house_graph',{}).get('tank_deck_reservation') if r.get('geometry_source')=='house_graph' else None
    if declaration is None:
        return (*r['tanker_layout']['forward_span'],r['tanker_layout']['aft_span'][0])
    fore=declaration['fore'];a,b=(0.,0.) if fore is None else tuple(resolve_edge(d,parts) for d in fore)
    start=resolve_edge(declaration['aft'],parts)
    if not 0<=a<=b<start<=r['length_px'] or (fore is not None and (a==b or start-b<=4)):
        raise ValueError('Invalid tanker deck reservation')
    return a,b,start


def station_coordinates(s,r,parts):
    """Deck fittings use the same graph-owned gap as the mast planner.

    Preserve exact reviewed values for unchanged geometry and legacy recipes.
    Re-evaluate the original station formula only after a boundary changes.
    No new collision or arbitrary clearance guarantees are implied.
    """
    declaration=r.get('house_graph',{}).get('tank_deck_reservation') if r.get('geometry_source')=='house_graph' else None
    if declaration is None:return r.get('tanker_stations',[])
    a,b,start=tank_deck_bounds(r,parts)
    fore=declaration['fore'];reference=(0.,0.) if fore is None else tuple(d['position'] for d in fore)
    if (a,b,start)==(*reference,declaration['aft']['position']):
        return deepcopy(declaration['stations'])
    if r['length_px']==44:
        return [[float(x),float(y)] for x in (5.,start*.55,start-2.) for y in (-1.8,1.8)]
    xs,_,width=C.profile(s);tip=float(xs[-1]);style=r['tank_deck']
    positions=[max(2.,a*.55),b+2.,start-2.]+([b+(start-b)*.35,b+(start-b)*.65] if style=='parcel' else [b+(start-b)*.5])
    stations=[]
    for x in positions:
        if 2<x<tip-2:
            y=min(3.,float(np.interp(x,xs,width))*.5*.45)
            stations.extend([[float(x),-y],[float(x),y]])
    return stations


def equipment(s,r,parts):
    n=s['length_px'];xs,zs,width=C.profile(s);cy=s['beam']*SCALE/2;mr=rng(f"{r['tanker_trial']}:{r.get('mast_seed',0)}",'tanker',n,'mast');a,b,start=tank_deck_bounds(r,parts);m=[]
    if r['overlays'].get('masts'):
        wh=next(p for p in parts if p['name']=='wheelhouse');q=wh['box'];f=next(p for p in parts if 'cylinder' in p);fz=top(f);deck=lambda x:float(np.interp(x,xs,zs))
        def mast(x,z,h):m.append(([float(x),cy,float(z)-.06],[float(x),cy,float(z)+h],1,65))
        # Modes are constrained by available deck; choose unequal intervals.
        modes=['none','bow','bow'] if n==44 else ['none','bow','deck','bridge'] if n==64 else ['bow','deck','deck','bridge','none','pair']
        mode=r.get('mast_study') or mr.choice(modes)
        fore_end=start if n==44 else a
        bow=max(3.2,fore_end*mr.uniform(.34,.51));bow_ok=bow<fore_end-2 and np.interp(bow,xs,width)>3.5
        clear=start-b
        x=b+clear*mr.choice([.382,.618]);target=min(fz-.6,top(wh)+mr.uniform(-.4,2.0));H=max(4.5,target-deck(x))
        if mode in ('bow','pair') and bow_ok:
            mast(bow,deck(bow),max(4.5,min(top(wh)-deck(bow)+.6,fz-deck(bow)-1.2)))
        if mode in ('deck','pair') and n>44 and clear>13:
            mast(x,deck(x),H*(.83 if mode=='pair' else 1))
        if mode=='bridge':
            mx=q[0]+(q[1]-q[0])*.72;mast(mx,q[5],max(3.0,min(5.5,fz-q[5]+1.1)))
    return dict(hatches=[],gear_solids=[],gear_lines=[],mast_lines=m,styles=[])
