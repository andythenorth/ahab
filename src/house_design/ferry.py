"""Seeded Gen 3 ferry assemblies from the reviewed rounds 4–5.
Geometry operations live in house_design.operations; access policies are ferry-specific.
"""
import copy
import numpy as np
from ..component_geometry import span_stations
from . import ferry_anchors as A, ferry_roles as P
from .operations import transform, footprint, top, bottom, rng
from .resolved import build_resolved_parts
from .support_geometry import plan_contact
from ..hull import SCALE,hull_rings, native_deck_profile
from ..render_variants import rect
def build(n,f,seed,label=None,hull=None):
 s,idx,r,g=A.make(n,f,False,hull=hull);orig=copy.deepcopy(g['nodes']);nodes=copy.deepcopy(orig);by={q['id']:q['part'] for q in nodes};old=copy.deepcopy(by);lane=g['layout']['vehicle_lane'];cy=s['beam']*SCALE/2
 choices={role:rng(seed,f,n,role).choice(options) for role,options in {'envelope':['compact','standard','extended'],'breadth':['narrow','standard','wide'],'lower_height':['low','standard','high'],'plan':['square','taper','rounded'],'upper_coverage':['compact','standard','extended'],'upper_height':['low','standard','high'],'division':['single','split'],'annex':['none','saloon','service'],'glazing':['regular','paired','wide']}.items()}
 root=next(k for k in ['main-saloon','forward-saloon','side-saloon','passenger-saloon'] if k in by);p=by[root];a,b,l,rr,z0,z1=p['box'];span=b-a;w=(rr-l)/2;ym=(l+rr)/2
 fac={'compact':.84,'standard':1,'extended':1.13}[choices['envelope']];sf={'narrow':.86,'standard':1,'wide':1.06}[choices['breadth']];dh={'low':-.45,'standard':0,'high':.6}[choices['lower_height']]
 # Fixed access and roof margins govern all root footprints.
 if f=='roro' and n<=64:aa=b-span*fac;bb=b;aa=max(n*.10,aa)
 elif f=='bidi' and n<=80:aa=max(a,(a+b)/2-span*fac/2);bb=n-aa
 elif f=='roro':aa=max(by['vehicle-roof']['box'][0]+1,a);bb=min(by['vehicle-roof']['box'][1]-1,aa+span*fac)
 else:aa=(a+b)/2-span*fac/2;bb=(a+b)/2+span*fac/2
 xs,zs,width=native_deck_profile(s);half=width/2
 if by[root] is None:raise AssertionError()
 if next(q for q in nodes if q['id']==root)['on']=='hull':
  xx=span_stations(xs,aa,bb);deck=np.interp(xx,xs,zs);lo=deck.min()-.15;hi=deck.max()+A.D[n][0]+dh
  if root=='side-saloon':ww=min(w*sf,w);ll=rr-2*ww;rrr=rr
  else:ww=min(w*sf,float(np.interp(xx,xs,half).min())-.28);ll=ym-ww;rrr=ym+ww
 else:
  roof=by['vehicle-roof']['box'];aa=max(roof[0]+.65,aa);bb=min(roof[1]-.65,bb);ww=min(w*sf,(roof[3]-roof[2])/2-.65);ll=ym-ww;rrr=ym+ww;lo=z0;hi=z1+dh
 transform(nodes,root,(a,b,l,rr,z0,z1),(aa,bb,ll,rrr,lo,hi))
 # Three end profiles. Preserve the central full-width area and support footprint.
 p=by[root];a,b,l,rr,z0,z1=p['box'];ym=(l+rr)/2;w=(rr-l)/2;c=min(1.7,(b-a)*.12)
 if choices['plan']=='square':p.pop('poly',None);p['ch']=min(.25,w*.16)
 elif choices['plan']=='taper':p.update(poly=A.shell(root,[a,a+c,b-c,b],[w*.80,w,w,w*.80],ym,z0,z1)['poly'],ch=0)
 else:p.update(poly=A.shell(root,[a,a+c*.45,a+c,b-c,b-c*.45,b],[w*.63,w*.88,w,w,w*.88,w*.63],ym,z0,z1)['poly'],ch=0)
 # Independent upper-storey coverage on larger passenger vessels.
 if 'upper-saloon' in by:
  p=by['upper-saloon'];a,b,l,rr,z0,z1=p['box'];pa,pb,pl,pr,_,_=by[root]['box'];width=(rr-l)/2;center=(l+rr)/2
  ua=max(pa+1,a);ub=min(pb-1,ua+(b-a)*{'compact':.80,'standard':1,'extended':1.18}[choices['upper_coverage']]);uw=min(width*({'compact':.92,'standard':1,'extended':1.07}[choices['upper_coverage']]),(pr-pl)/2-.55)
  transform(nodes,'upper-saloon',(a,b,l,rr,z0,z1),(ua,ub,center-uw,center+uw,z0,z1+{'low':-.35,'standard':0,'high':.65}[choices['upper_height']]))
 # Split selected primary upperworks, but never split the structural vehicle deck.
 target=next(k for k in ('upper-saloon','passenger-saloon','side-saloon','forward-saloon','main-saloon') if k in by)
 split='single'
 if choices['division']=='split':nodes,split=P.split(nodes,target,n,f,seed)
 nodes,bridge=P.vary_bridge(nodes,n,f,seed);nodes,exhaust=P.vary_exhaust(nodes,n,f,seed);by={q['id']:q['part'] for q in nodes}
 # Separate aft annex can be placed on free lower roof space, without changing the parent or helms.
 annex='none';kind=choices['annex']
 if kind!='none' and n>=80 and f!='bidi':
  home='main-saloon' if f=='pax' and 'main-saloon' in by else 'vehicle-roof' if f=='roro' else None
  if home:
   par=by[home];a,b,l,rr,_,roof_level=par['box'];ym=(l+rr)/2;w=(rr-l)/2;fp=footprint(par);obstacles=[footprint(q['part']) for q in nodes if q['on']==home]
   length=min(13,max(5.0,n*(.10 if kind=='saloon' else .07)));hw=w*(.62 if kind=='saloon' else .42);height=A.D[n][1]*(.78 if kind=='saloon' else .48)
   for end in np.linspace(b-.8,a+length+1,30):
    if end-length<a+.6:continue
    pp=rect('aft-annex-'+kind,end-length,end,ym-hw,ym+hw,roof_level-.08,roof_level+height,.45);foot=footprint(pp)
    if fp.covers(foot) and not any(foot.buffer(.8).intersects(o) for o in obstacles):
     pp.update(ferry_decal=dict(role='saloon' if kind=='saloon' else 'service',roof='warm' if kind=='saloon' else 'grey'),house_decals=dict(study=True,roof='study'));nodes.append(dict(id=pp['name'],on=home,part=pp,semantic_role='saloon' if kind=='saloon' else 'service'));annex=kind;break
 choices.update(split=split,bridge=bridge,exhaust=exhaust,annex_resolved=annex)
 for q in nodes:
  if q['part'].get('ferry_decal',{}).get('role') in ('saloon','bridge'):q['part']['ferry_decal']['glazing']=choices['glazing']
 g.update(candidate=label or f'{f.upper()}-{n}-{seed}',nodes=nodes);g['layout'].update(seed=seed,components=choices);parts=build_resolved_parts(g);by={q['id']:q['part'] for q in nodes}
 for q in nodes:
  p=q['part'];fp=footprint(p);assert fp.is_valid and fp.area>0,(q['id'],'polygon')
  if 'cylinder' in p:assert p['cylinder'][3]>=.62
  if q['on']=='hull' or q['id']=='vehicle-roof':continue
  parent=by[q['on']];contact=plan_contact(footprint(parent),top(parent),fp,bottom(p));coverage=contact.coverage
  assert abs(contact.offset)<.2,(q['id'],'height')
  assert coverage>=(.53 if q['id'].startswith('wheelhouse') else .90),(q['id'],'coverage',coverage)
 for key in old:
  if key.startswith('vehicle-') or key=='opposite-rail':assert old[key]==by[key],key
 if lane and 'covered_span' in lane:assert all(bottom(p)>=top(by['vehicle-roof'])-.15 for p in parts if not p['name'].startswith('vehicle-'))
 if f=='roro' and n<=64:assert all(footprint(p).bounds[2]<=old['forward-saloon']['box'][1]+.001 for p in parts)
 if f=='bidi' and n<=80:assert all(footprint(p).bounds[1]>=old['side-saloon']['box'][2]-.25 for p in parts if p['name']!='opposite-rail')
 for i,q in enumerate(nodes):
  for other in nodes[:i]:
   if q['on']!=other['on'] or q['id'].startswith('vehicle-') or other['id'].startswith('vehicle-'):continue
   p,t=q['part'],other['part']
   if min(top(p),top(t))-max(bottom(p),bottom(t))>.18:assert footprint(p).intersection(footprint(t)).area<.05,(q['id'],other['id'],'intersection')
 r.update(id=g['candidate'],preview_parts=parts,seed=seed,grammar_version=2);return s,idx,r,g


def compose(h,f,seed,index,strength,selection):
    n=h['length_px'];label=f'g3-{f}-{n}-{index:04d}'
    if not strength:
        _,_,r,g=A.make(n,f,False,hull=h)
        arrangement='reviewed anchor'
    else:
        for attempt in range(64):
            try:
                _,_,r,g=build(n,f,seed if index==0 and attempt==0 else f'{seed}:{index}:{attempt}',label,hull=h)
                break
            except (AssertionError,ValueError):
                continue
        else:
            raise ValueError(f'No valid ferry arrangement: {h["id"]}')
        arrangement='seeded ferry / '+g['layout']['components']['envelope']
    g['candidate']=label
    # These authored cabin/saloon components are one occupied level by design.
    # Do not infer levels in casings, vehicle walls, roofs or equipment.
    for node in g['nodes']:
        if node['semantic_role'] in ('saloon','wheelhouse'):
            node['storeys']=[dict(id='occupied-level',z=list(node['part']['box'][4:6]))]
    r['preview_parts']=build_resolved_parts(g)  # compatibility projection only
    r['geometry_source']='house_graph'
    r.pop('pixel_hints',None)
    r.update(id=label,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,architecture=arrangement,label=arrangement,architecture_family=f,house_graph=g,ferry_house=True,primitive_ids=g['layout'].get('components',{}))
    return r


def reroll_glazing(recipe, seed):
    """Edit the authored graph, and refresh its compatibility projection."""
    graph=recipe['house_graph']
    nodes=graph['nodes']
    current=next((q['part']['ferry_decal'].get('glazing','regular') for q in nodes
                  if q['part'].get('ferry_decal',{}).get('role') in ('bridge','saloon')),'regular')
    style=rng(seed,recipe['family'],recipe['length_px'],'glazing').choice(
        [x for x in ('regular','paired','wide') if x!=current])
    for node in nodes:
        spec=node['part'].get('ferry_decal',{})
        if spec.get('role') in ('bridge','saloon'):
            spec['glazing']=style
    graph['layout'].setdefault('components',{})['glazing']=style
    recipe['preview_parts']=build_resolved_parts(graph)
    recipe['window_style']=style
    return recipe
