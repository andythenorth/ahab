"""Coastal freighter house language derived from the steam-coaster reviews.

All dimensions are native pixels; hulls remain frozen. Separate role streams
choose the envelope, bridge and stack. Cargo remains in deck_gear.
"""
from .graph import build_parts
from .operations import rng
from ..hull import SCALE
from ..composer import hull_input

# end, main length, lowered shoulder length, bridge length, bridge height.
# 80/96 preserve the reviewed compact/tall bridge proportions; the remaining
# sizes extrapolate within the same component language, not scaled sprites.
D={44:(41,10,6,6.5,3.8),64:(59,11.5,8,7.5,4.0),80:(73,12.4,7.6,8.4,4.15),96:(90,15.5,9.5,8.8,6.15),112:(101,15.5,9.5,8.0,4.4),128:(117,17,11,9,4.7)}

def compose(h,f,seed,index,strength,selection,*,study=False):
    s,_=hull_input(h); n=h['length_px'];g=h['generation'];B=s['beam']*SCALE
    end,ml,sl,bl,bh=D[n]
    role_seed=f'{seed}:{index if strength else 0}'
    def choose(role,opts,default):return rng(role_seed,f,n,role).choice(opts) if strength else default
    envelope=choose('envelope',('compact','standard','extended'),'standard')
    plan=choose('plan',('aft','midships','forward') if n>=112 and f in ('gcv','packet') else ('aft','forward') if f=='packet' and n>=64 else ('aft',),'aft')
    delta={'compact':-1,'standard':0,'extended':1.5}[envelope]
    ml+=delta;sl+=choose('shoulder',(-.5,0,.8),0)
    if g==3: bh=3.9 if n<=64 else 4.2;sl=max(sl,6.5)
    bridge=choose('bridge',('inset','standard','wide'),'standard');stack=choose('stack',('slender','standard','stout'),'standard')
    bw=B*{'inset':.60,'standard':.65,'wide':.71}[bridge];bh+=choose('bridge-height',(-.25,0,.45),0)
    width=B*(.84 if g==2 else .79);height=4.4 if g==2 else 4.5
    fw=(3.6 if n>=80 else 3.0) if g==2 else (2.1 if n>=80 else 1.7)
    fw*= {'slender':.9,'standard':1,'stout':1.08}[stack];fh=(8.85 if n>=80 else 7.6) if g==2 else (4.1 if n>=80 else 3.5)
    fh+=choose('stack-height',(-.4,0,.45),0)
    if study and f=='tanker':
        plan='aft'
        ml*=.76 if g==2 else .88
        sl*=.82 if g==2 else .93
        bl*=.86
        bw*=.91
        height*=.87 if g==2 else .95
    if g==3 and f=='packet':
        plan='forward'
    if plan=='aft':a=end-ml-sl
    elif plan=='midships':a=n*.43;end=a+ml+sl
    else:a=n*.18;end=a+ml+sl
    b=a+ml
    nodes=[dict(id='main-saloon',on='hull',role='base',span=[a,b],width=width,height=height,fit_stern=True,decals=dict(glazing='cabin',door='side',roof='deck')),
           dict(id='bridge',on='main-saloon',role='bridge',span=[a+.55,a+min(bl+.55,ml-1)],width=bw,height=bh,decals=dict(glazing='bridge',running_light=True,roof='deck')),
           dict(id='aft-saloon-step',on='hull',role='base',span=[b-.06,end],width=B*.86,height=2.9 if g==2 else 2.8,fit_stern=True,decals=dict(glazing='cabin',door='side',roof='deck'))]
    if study and f=='packet' and n>=112:
        service_start=a+min(bl+.55,ml-1)+.12
        if b-service_start>=3:
            nodes.append(dict(id='service-room',on='main-saloon',role='service',
                              span=[service_start,b-.22],width=width*.52,height=2.2,
                              decals=dict(roof='warm',glazing='cabin')))
        nodes[0]['decals']['passage']=dict(span=[a+1,min(b-.8,a+10)],post=True)
    if plan=='forward' and n>=112:
        ca=n*.83;ce=n*.94
        nodes.append(dict(id='aft-casing',on='hull',role='service',span=[ca,ce],width=B*.47,height=3.4,decals=dict(roof='deck')))
        support='aft-casing';x=(ca+ce)/2
    else:support='aft-saloon-step';x=(b+end)/2
    nodes.append(dict(id='stack',on=support,role='funnel',span=[x-fw/2-.05,x+fw/2+.05],width=fw,height=fh))
    graph=dict(version=1,archetype=f'{"steam" if g==2 else "motor"}-coaster-{plan}',hull_id=h['id'],family=f,nodes=nodes)
    parts=build_parts(s,graph)
    label=f'{plan} {"steam" if g==2 else "motor"} house / {envelope} / {bridge}'
    return dict(id=f'g{g}-{f}-{n}-{index:04d}',generation=g,family=f,length_px=n,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,architecture=label,label=label,architecture_family=f,house_graph=graph,preview_parts=parts,freight_house=True,primitive_ids=dict(envelope=envelope,plan=plan,bridge=bridge,stack=stack))
