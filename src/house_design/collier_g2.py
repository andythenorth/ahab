"""Seeded Gen 2 collier grammar on the six frozen coastal hulls.
Geometry domains and equipment rerolls are independent. No cargo derricks.
"""
from ..component_geometry import hold_sections, span_stations
import numpy as np
import json
from functools import lru_cache
from ..component_geometry import shell
from .resolved import graph_from_parts, build_resolved_parts
from ..hull import hull_rings,SCALE, native_deck_profile
from .. import deck_gear
from ..composer import hull_input
from .graph import build_parts
from .operations import rng,footprint,top,bottom, supported_on

SIZES=(44,64,80,96,112,128)
# Position is the centre of the forward island, from the bow.
RULES={44:([5,1,0],.35,1),64:([2,2,5],.44,1),80:([5,3,1],.33,2),96:([1,7,1],.36,2),112:([1,3,6],.43,2),128:([1,7,2],.36,2)}
BRANCHES=('forward','dyna','flatiron')

@lru_cache(maxsize=32)
def _profile(serialized):
    return native_deck_profile(json.loads(serialized))

def profile(s):
    if s.get('_collier_reviewed_hull'):
        from pathlib import Path
        meta=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
        xs,zs,width=_profile(json.dumps({k:v for k,v in s.items() if not k.startswith('_')},sort_keys=True))
        xx=np.unique(np.r_[xs,meta['profile_x']])
        return xx,np.interp(xx,meta['profile_x'],meta['profile_z']),np.interp(xx,xs,width)
    return _profile(json.dumps({k:v for k,v in s.items() if not k.startswith('_')},sort_keys=True))

def compose(h,seed,index,strength,selection):
    s,_=hull_input(h);n=s['length_px'];trial=f'{seed}:{index if strength else 0}'
    for attempt in range(16):
        try:
            r=candidate(s,h,trial if attempt==0 else f'{trial}:{attempt}')
            check(s,r);break
        except (ValueError,AssertionError) as exc:
            last=exc
    else:raise ValueError(f'No feasible collier {n}/{seed}/{index}: {last}')
    rid=f'g2-bulker-{n}-{index:04d}';r.update(id=rid,seed=seed,ordinal=index,strength=strength,hull_selection=selection,variant='generated',grammar_version=4,collier_g2=True,freight_house=True,architecture_family='bulker',architecture=r['collier_layout']['branch'],label='steam collier / '+r['collier_layout']['branch'],collier_retries=attempt,primitive_ids={'plan':r['collier_layout']['branch'],'casing':r['collier_layout']['plant']});r['house_graph']['candidate']=rid
    authored=r['house_graph'];names={'bridge':'wheelhouse','stack':'funnel-stack'}
    edges=[[names.get(v['on'],v['on']),names.get(v['id'],v['id'])] for v in authored['nodes']]
    r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(support=edges,**r['collier_layout']))
    assert build_resolved_parts(r['house_graph'])==r['preview_parts']
    r['geometry_source']='house_graph'
    from .steam_roles import collier
    collier(r['house_graph'], reviewed=False)
    return r

COL={44: (0, 0, 0, 0, 0, 0), 64: (0.15, 0.15, 0.2, 0.2, 0.15, 0.2), 80: (0.45, 0.35, 0.35, 0.6, 0.35, 0.4), 96: (0.75, 0.55, 0.55, 1.1, 0.55, 0.65), 112: (0.95, 0.7, 0.8, 1.4, 0.75, 0.85), 128: (1.0, 0.75, 0.85, 1.6, 0.8, 0.95)}

def candidate(s,h,trial):
    n=s['length_px'];B=s['beam']*SCALE;cy=B/2;xs,zs,width=profile(s);low=np.flatnonzero(abs(zs-s['deck_z']*SCALE)<.015);fore,aft=map(float,xs[low[[0,-1]]]);weights,centre,count=RULES[n]
    ar,ir,br,pr,dr=[rng(trial,'collier',n,k) for k in ('branch','island','bridge','plant','decals')];branch=ar.choices(BRANCHES,weights)[0];flat=branch=='flatiron';forward=branch=='forward';size=(n-44)/84
    dd,di,dh,dl,dp,phplus=COL[n]; depth=br.uniform(4.6,5.5)+1.4*size+dd  # enforce roof and side-wall readability
    length=depth+ir.uniform(1.1,2.6)+(0.65 if flat else 0)
    centre=(centre if branch!='forward' else min(centre,.33))+(0.055 if flat and n>=80 else 0)+ir.uniform(-.025,.025)
    # Keep at least one meaningful aft cargo well, and put the small bridge near the forward break.
    a=float(np.clip(centre*n-length/2,fore+.12,aft-length-6.0));a=min(aft-length-6.0,a+dd/2) if n>=96 and a-fore<5.5<=a-fore+dd/2 else a;b=a+length
    iw=B*ir.uniform(.72,.87) if not flat else B*ir.uniform(.84,.94)
    ih=ir.uniform(2.9,3.75)+size*.7 if not flat else ir.uniform(1.9,2.65)+size*.7
    iw=min(B*.96,iw+di); ih+=dh+(0.9 if n==96 else 1.3 if n>=112 else 0)*(0.80 if flat else 1); w=min(iw*.92,iw*br.uniform(.68,.87)+di*.5);bh=br.uniform(3.0,3.65)+size*.4+dh*.45+(0.35 if n>=96 else 0)
    ba=a+br.uniform(.45,min(1.3,length-depth-.35));bb=ba+depth
    end=n-pr.uniform(2.6,4.5);mode=pr.choices(['compact','stepped','long'],[4,3,1] if n<80 else [2,4,4])[0]
    # Use the available quarterdeck rather than an isolated funnel hut.
    length=dl+(9.8+size*11.2)*{'compact':.86,'stepped':1.,'long':1.12}[mode]*pr.uniform(.94,1.06)
    start=max(aft+.25,end-length);pw=min(B*.94,B*pr.uniform(.72,.90)+dp);ph=pr.uniform(2.65,3.3)+size*.75+phplus
    fw=pr.uniform(2.9,3.4)+size*.95;fh=pr.uniform(7.5,9.0)+size*3.5 if not flat else pr.uniform(5.9,7.0)+size*2.2
    cabin={'glazing':'cabin','door':'side','roof':'deck'};wh={'facade':'wheelhouse','roof':'bridge-marker','lights':False}
    nodes=[dict(id='bridge-island',on='hull',role='base',span=[a,b],width=iw,height=ih,decals=cabin),dict(id='bridge',on='bridge-island',role='bridge',span=[ba,bb],width=w,height=bh,decals=wh),dict(id='aft-machinery',on='hull',role='service',span=[start,end],width=pw,height=ph,fit_stern=True,decals=cabin)]
    sa,sb=start,end;parent='aft-machinery'
    if mode=='stepped' and end-start>8:
        sa=start+.75;sb=start+(end-start)*.68;parent='boiler-casing';nodes.append(dict(id=parent,on='aft-machinery',role='service',span=[sa,sb],width=pw*.60,height=1.35+size*.55,decals=cabin))
    fx=sa+(sb-sa)*pr.uniform(.43,.57);fx=float(np.clip(fx,sa+fw/2+.12,sb-fw/2-.12));nodes.append(dict(id='stack',on=parent,role='funnel',span=[fx-fw/2-.04,fx+fw/2+.04],width=fw,height=fh))
    graph=dict(version=1,archetype='collier-'+branch,family='bulker',hull_id=h['id'],nodes=nodes)
    parts=build_parts(s,graph);style=dr.choices(['doors','bays'],[4,1] if n<=64 else [3,4])[0];finish=dr.choices(['deck','warm'],[8,1])[0]
    for p in parts:
        if 'cylinder' in p:p.update(steam_funnel=True,collier_stack=dr.choice(['black','ochre','red']));continue
        p.update(collier_finish=finish,collier_style=style if p['name']=='aft-machinery' else 'doors',collier_profile=np.c_[xs,zs].tolist())
        if p['name']=='wheelhouse':p['collier_roof']=dr.choice(['deck','grey'])
    # The zones and their end clearances do not change when equipment is hidden.
    zones=[]
    if a-fore>=5.5:zones.append([fore+.5,a-.75,1])
    zones.append([b+.75,aft-.5,count])
    # A raised quarterdeck hold only if the free level deck is long enough.
    high=np.flatnonzero((xs>aft)&(abs(zs-zs.max())<.035))
    if n>=112 and len(high) and start-xs[high[0]]>=7.5:zones.append([float(xs[high[0]])+.5,start-.85,1])
    r=dict(hull_id=h['id'],family='bulker',generation=2,length_px=n,preview_parts=parts,house_graph=graph,collier_trial=trial,collier_layout=dict(branch=branch,plant=mode,zones=zones,bridge_fraction=(a+b)/2/n,fore=fore,aft=aft),overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm',pixel_hints='semantic')
    integrate_foundation(s,r)
    return r

def integrate_foundation(s,r):
    n=s['length_px']; ps=r['preview_parts']; island=next(p for p in ps if p['name']=='bridge-island'); wh=next(p for p in ps if p['name']=='wheelhouse'); a,b,l,rr,z0,z1=island['box']; xs,zs,width=profile(s); cy=(l+rr)/2
    # Smaller ships retain the rudimentary house. Extend the base aft, reserving existing hold count.
    extra={44:.35,64:.55,80:.8,96:1.,112:1.,128:1.}[n]
    raised=n>=80; shoulder=.35 if raised else 0.
    zones=r['collier_layout']['zones']; aftzone=next(q for q in zones if abs(q[0]-(b+.75))<.01)
    limit=max(0.,aftzone[1]-aftzone[0]-(aftzone[2]*5+(aftzone[2]-1)*1.8)); extra=min(extra,max(0.,limit-shoulder))
    if limit<shoulder: raised=False; shoulder=0.
    newb=b+extra; sample=span_stations(xs,a,newb); mh=float(np.min(np.interp(sample,xs,width)))/2-.15
    island['box'][1]=newb; island['box'][2:4]=[max(l,cy-mh),min(rr,cy+mh)]
    if raised:
        fb=newb+shoulder; knots=np.unique(span_stations(xs,a,fb,1e-6)); ww=np.interp(knots,xs,width)/2-.08
        height={80:1.,96:1.2,112:1.3,128:1.4}[n]; delta={80:0.,96:1.15,112:1.85,128:1.15}[n]
        base=float(np.min(np.interp(knots,xs,zs)))-.17; zt=float(np.max(np.interp(knots,xs,zs)))+height
        lift=height*.65+delta; f=shell('island-foundation',knots,ww,cy,base,zt+delta); f.update(rail_colour='hull',island_foundation=True,house_decals={'roof':'deck'})
        island['box'][4]=zt+delta-.08; island['box'][5]+=lift
        # Preserve a meaningful wall height on shorter/flatiron supports.
        correction=max(0.,2.4-(island['box'][5]-island['box'][4])); island['box'][5]+=correction
        wh['box'][4]+=lift+correction; wh['box'][5]+=lift+correction
        ps.insert(0,f); nodes=r['house_graph']['nodes']; nodes.insert(0,dict(id='island-foundation',on='hull')); next(q for q in nodes if q['id']=='bridge-island')['on']='island-foundation'
        assert footprint(f).buffer(.05).covers(footprint(island))
        r['foundation_join']=True
    wh['box'][1]+=max(0,min(.65 if n>=96 else 0.,island['box'][1]-wh['box'][1]-.75))
    # Independent stair choice, separate from all geometry and cargo seed streams.
    rng_stair=rng(r['collier_trial'],'collier',n,'bridge-access'); island['stair_dir']=rng_stair.choices([0,1,-1],[2,5,3])[0] if n>=80 else 0
    for p in ps: p['study_finish']='projected2'
    aftzone[0]=newb+shoulder+.75; r['collier_layout']['bridge_fraction']=(a+newb)/2/n

def holds(s,r):
    if r.get('collier_reviewed'):return [tuple(q) for q in r['study_equal_holds']]
    n=s['length_px'];xs,zs,width=profile(s);B=s['beam']*SCALE;er=rng(f"{r['collier_trial']}:{r.get('hatch_seed',0)}",'collier',n,'holds');out=[]
    for a,b,c in r['collier_layout']['zones']:
        if b-a<4.2:continue
        if c==2 and n>=112 and b-a>=33 and er.random()<.18:c=3
        gap=er.uniform(1.3,1.8)
        if (b-a-(c-1)*gap)/c<5:c=1
        avail=b-a-(c-1)*gap
        ws=[1.] if c==1 else er.choice([[.38,.62],[.5,.5],[.62,.38]]) if c==2 else er.choice([[.28,.36,.36],[.33,.34,.33],[.38,.34,.28]])
        if avail*min(ws)<4.2:ws=[1/c]*c
        for f in ws:
            e=a+avail*f;sample=span_stations(xs,a,e);w=min(B*er.uniform(.83,.90),float(np.min(np.interp(sample,xs,width)))-.8)
            if w>=4.2:out.append((float(a),float(e),float(w),er.uniform(1.35,1.95)))
            a=e+gap
    return out

def equipment(s,r,parts):
    if r.get('collier_reviewed'):
        from .collier_reviewed import equipment as reviewed_equipment
        return reviewed_equipment(s,r,parts)
    n=s['length_px'];xs,zs,width=profile(s);cy=s['beam']*SCALE/2;deck=lambda x:float(np.interp(x,xs,zs));opt=r['overlays'];h=[];gear=[];masts=[];R=deck_gear.rect
    if opt.get('hatches'):
        for i,(a,b,w,height) in enumerate(holds(s,r)):
            t=.85;ds=np.interp(span_stations(xs,a,b),xs,zs);bottom=float(ds.min())-.12;floor=float(ds.max())+.10;top=floor+height;y0,y1=cy-w/2,cy+w/2
            h.extend(R(f'hold-{i}' if role=='floor' else f'coaming-{i}-{role}',*bounds) for role,bounds in hold_sections(a,b,y0,y1,bottom,floor,top,t))
    mr=rng(f"{r['collier_trial']}:{r.get('mast_seed',0)}",'collier',n,'masts');gr=rng(f"{r['collier_trial']}:{r.get('gear_seed',0)}",'collier',n,'gear');by={p['name']:p for p in parts};fore=r['collier_layout']['fore'];flat=r['collier_layout']['branch']=='flatiron';H=(7+n*.065)*(.65 if flat else 1)*mr.uniform(.90,1.12)
    x=float(fore*mr.uniform(.50,.66));z=deck(x)
    if opt.get('masts'):
        if flat and mr.random()<.4:
            p=by['wheelhouse'];q=p['box'];mx=(q[0]+q[1])/2;masts.append(([mx,cy,q[5]-.1],[mx,cy,q[5]+H*.55],1,65))
        else:masts.append(([x,cy,z-.08],[x,cy,z+H],1,65))
        end=by['aft-machinery']['box'][1]
        if n>=80 and n-end>2.2 and mr.random()<(.40 if flat else .75):
            mx=end+(n-end)*.45;mz=deck(mx);masts.append(([mx,cy,mz-.08],[mx,cy,mz+H*.40],1,65))
    if opt.get('gear'):
        wx=fore*.35;wz=deck(wx);gear.append(R('anchor-winch',wx-.58,wx+.58,cy-.9,cy+.9,wz-.1,wz+gr.uniform(.65,1.05)))
    return dict(hatches=h,gear_solids=gear,gear_lines=[],mast_lines=masts,styles=['open'],coaming_ramp=[42,43,44,45],hold_ramp=[2,3,4,5])

def check(s,r):
    xs,zs,width=profile(s);cy=s['beam']*SCALE/2;parts=r['preview_parts'];by={p['name']:p for p in parts};q=by['wheelhouse']['box'];assert q[1]-q[0]>=4.59 and q[5]-q[4]>=3
    for p in parts:
        assert footprint(p).is_valid
        for x,y in footprint(p).exterior.coords:assert abs(y-cy)<=np.interp(x,xs,width)/2+.04
    names={'bridge':'wheelhouse','stack':'funnel-stack'}
    for node in r['house_graph']['nodes']:
        if node['on']!='hull':
            pa=by[names.get(node['on'],node['on'])];ch=by[names.get(node['id'],node['id'])];assert supported_on(pa,ch,plan_tolerance=.05,vertical_tolerance=.15)
    hs=holds(s,r);assert hs
    for a,b,w,height in hs:
        assert b-a>=4.2 and w>=4.2 and all(b<=p['box'][0] or a>=p['box'][1] for p in parts if 'box' in p)
    assert all(a[1]<=b[0] for a,b in zip(hs,hs[1:]));return True
