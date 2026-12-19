"""Gen 2 passenger G/H foundation grammar, from reviewed recovery study."""
import copy,random,json
import numpy as np
from shapely.geometry import Point
from ..composition.funnel_meshes import cylinder_part
from ..paths import APP_ROOT as ROOT
from .resolved import graph_from_parts
from .operations import footprint,top,bottom,rng, supported_on
from ..render_variants import mesh
from .resolved import build_resolved_parts
FORMS={'I':((.10,.76),None,.94,0,0,.17),'J':((.075,.49),(.52,.90),.94,.90,.68,.20),'K':((.10,.43),(.49,.91),.86,.95,.96,.23),'L':((.14,.85),None,.98,0,0,.18)}
def generate_parts(base,n,mode,seed,count):
 r=copy.deepcopy(base);low=next(p for p in r['preview_parts'] if p['name']=='lower-house');a,b,l,u,_,z=low['box'];span=b-a;cy=(l+u)/2;W=u-l;parts=[p for p in r['preview_parts'] if p['name']=='lower-house' or p['name'].startswith(('bulwark','weather-deck-'))];edges=[['hull',p['name']] for p in parts]
 def pick(k,vs):return random.Random(f'{seed}:{k}').choice(vs)
 def shape(name,parent,x1,x2,w,h,corner,facade):
  assert x2-x1>2.5
  fp=footprint(parent);zt=top(parent);width=min(w,parent['box'][3]-parent['box'][2]-.25)
  while width>=2.5:
   c=min(corner,(x2-x1)*.18,width*.23);y0,y1=cy-width/2,cy+width/2;pts=[(x1,y0+c),(x1+c,y0),(x2-c,y0),(x2,y0+c),(x2,y1-c),(x2-c,y1),(x1+c,y1),(x1,y1-c)];p=dict(name=name,box=[x1,x2,y0,y1,zt-.08,zt+h],poly=pts,ch=0,window=False,house_decals=dict(facade=facade,roof='steam-roof',steam_refined=True,steam_iterated=True))
   if fp.buffer(.025).covers(footprint(p)):parts.append(p);edges.append([parent['name'],name]);return p
   width-=.18
  raise ValueError(('support',name))
 f,t,fw,tw,th,bl=FORMS[mode];fa=a+span*(f[0]+pick('start',[-.01,0,.01]));fb=a+span*(f[1]+pick('end',[-.015,0,.015]));h=(2.8 if n<=64 else 3.6)*pick('height',[.92,1,1.1]);fore=shape('upper-saloon',low,fa,fb,W*fw*pick('width',[.94,1,1.04]),h,pick('chamfer',[.9,1.4,2]),'saloon');aft=None
 if t:aft=shape('aft-saloon',low,max(fb+.5,a+span*t[0]),a+span*(t[1]+pick('aft-span',[-.02,0,.02])),W*tw,h*th,1.4,'saloon')
 ba=fa+.65;bb=ba+min((fb-fa)*.47,max(3.2,span*bl*pick('bridge-length',[.88,1,1.13])));bridge=shape('wheelhouse',fore,ba,bb,(fore['box'][3]-fore['box'][2])*pick('bridge-width',[.86,.94,.97]),(2.5 if n<=64 else 3.6)*pick('bridge-height',[.88,1,1.12]),.8,'wheelhouse');bridge['house_decals']['lights']=False
 rad=(1.4 if n<=64 else 1.75 if n<=96 else 2.03)*pick('diameter',[.95,1,1.1])*(1.12 if count==1 else 1);height=(7 if n<=64 else 8.8 if n<=96 else 9.5)*pick('funnel-height',[.93,1,1.1]);slots=[]
 for parent in [fore]+([aft] if aft else [])+[low]:
  fp=footprint(parent); blockers=[footprint(q) for q in parts if q is not parent and not q['name'].startswith('bulwark') and top(q)>top(parent)+.2]
  for x in np.arange(max(bb+rad+.7,parent['box'][0]+rad+.3),parent['box'][1]-rad-.25,.5):
   disk=Point(x,cy).buffer(rad,quad_segs=12)
   if fp.buffer(.025).covers(disk) and all(q.distance(disk)>=.8 for q in blockers):slots.append((float(x),parent))
 if not slots:raise ValueError('no funnel slot')
 def cost(v,target):return abs(v[0]-target)+(4 if v[1] is low else 0)
 if count==1:chosen=[min(slots,key=lambda v:cost(v,n*pick('single-centre',[.49,.54,.59])))]
 else:
  c=n*pick('pair-centre',[.53,.56,.59]);sep=n*pick('spacing',[.13,.18,.24]);pairs=((v,w) for v in slots for w in slots if w[0]-v[0]>=2*rad+2.2);chosen=min(pairs,key=lambda p:cost(p[0],c-sep/2)+cost(p[1],c+sep/2))
 ref=max(top(p) for x,p in chosen)+height
 for i,(x,p) in enumerate(chosen,1):
  q=cylinder_part(f'funnel-{i}',(x,cy,top(p)-.08),rad,ref-top(p),steam_funnel=True);parts.append(q);edges.append([p['name'],q['name']])
 r.update(id=f'pax-{n}-{mode}-{seed}-{count}F',architecture=f'{mode} / {count} funnel',seed=seed,preview_parts=parts,steam_study=True,steam_iteration=True,mail_holds=[],overlays=dict(hatches=False,gear=False,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays');r['house_graph']=graph_from_parts(r,parts,dict(topology=mode,support=edges,hold_reservations=[],funnel_count=count));validate(r);return r

def validate(r):
 by={p['name']:p for p in r['preview_parts']};solid=[p for p in by.values() if not p['name'].startswith('bulwark')]
 for parent,child in r['house_graph']['layout']['support']:
  if parent=='hull':continue
  p,q=by[parent],by[child];assert supported_on(p,q,plan_tolerance=.035,vertical_tolerance=.15),(parent,child)
 for i,p in enumerate(solid):
  assert footprint(p).is_valid and footprint(p).area>0
  for q in solid[:i]:
   if min(top(p),top(q))-max(bottom(p),bottom(q))>.15:assert footprint(p).intersection(footprint(q)).area<.001,(p['name'],q['name'])
 mesh(list(by.values()),1)

def compose(h,seed,index,strength,selection):
    n=h['length_px'];tag=h['foundation']
    base=json.loads((ROOT/'vocabulary/hulls'/h['id']/'foundation.json').read_text())
    from .steam_weather import revise_foundation
    base=revise_foundation(base,n)
    stream=rng(f'{seed}:{index if strength else 0}','pax',n,'steam-upper')
    modes=list('IJ' if tag=='G' else 'KL')
    if strength:stream.shuffle(modes)
    for mode in modes:
        count=1 if n<=64 or mode in 'IK' else 2
        for attempt in range(12):
            component_seed=stream.randrange(2**31) if strength else 42+attempt
            try:
                r=generate_parts(base,n,mode,component_seed,count)
                from .steam_beam import fit_recipe
                from .steam_glazing import set_recipe_style, PRODUCTION_STYLES
                if h.get('steam_beam_ratio'):
                    fit_recipe(r,h['steam_beam_ratio']);validate(r)
                    style=rng(f'{seed}:{index if strength else 0}','pax',n,'steam-glazing').choice(PRODUCTION_STYLES) if strength else ('period-grouped' if n<=64 else 'period-regular')
                    set_recipe_style(r,style)
                build_resolved_parts(r['house_graph'])
                break
            except (AssertionError,ValueError):continue
        else:continue
        break
    else:
        raise ValueError(f'No supported Gen 2 passenger arrangement for {h["id"]}')
    label=f'Gen 2 passenger {tag}/{mode} / {count} funnel'+('s' if count>1 else '')
    r.update(id=f'g2-pax-{n}-{index:04d}',seed=seed,ordinal=index,strength=strength,hull_id=h['id'],hull_selection=selection,architecture=label,label=label,variant='generated',steam_pax=True,component_seed=component_seed,grammar_version=3,primitive_ids=dict(foundation=tag,form=mode,funnels=count))
    for key in ('component_choices','massing_diagnostics'):
        r.pop(key,None)
    r['house_graph'].update(candidate=r['id'],hull_id=h['id'])
    r['geometry_source']='house_graph'
    from .steam_roles import passenger
    passenger(r['house_graph'])
    return r
