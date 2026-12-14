"""Reviewed Gen 4 conventional cargo language. Frozen hull, support-graph house,
independent optional equipment. All dimensions are canonical sprite pixels.
"""
import json, random
import numpy as np
from ..component_geometry import span_stations
from ..hull import SCALE,hull_rings
from ..house_design import build_parts
from ..house_design.cargo_space import forward_reservation, resolve_forward
from ..house_design.funnel_placement import plan_aft_clearance, supported_lower_front
from ..paths import APP_ROOT as ROOT
from .. import deck_gear

D={44:(9,2.7,4.4,9,30,32,42,42,5,2.8,0,3.0,2),64:(11,3.4,5.5,12,45,48,61,61,6,3.1,0,3.3,3),80:(13,4.4,6.5,15,57,60,77,72,6.5,3.2,3.1,3.3,4),96:(14.5,5.1,7.6,17.5,71,74,93,87,7,3.3,3.3,3.4,5),112:(16,5.8,8.4,20,83,86,108,101,8,3.4,3.5,3.4,7),128:(18,6.3,9.2,23,96,99,124,116,9,3.5,3.5,3.6,8)}
# P033: owner-approved 0.6.79 study, provisional aesthetic distribution.
# Refine per LOA/family in future design studies; do not treat these offsets
# as universal shipbuilding constraints or prompt for routine refinement.
def helm_mode(seed, f, n, index, strength):
 if not strength:return 'reference'
 # Independent of the three existing height/envelope arrangements. Over
 # nine consecutive ordinals every arrangement sees all three helm choices.
 return ('reference','forward','aft')[(random.Random(f'{seed}:{f}:{n}:helm').randrange(3)+index+index//3)%3]


def plan_helm(n, mode, start, base_start, stop, bridge_end, stack_start, cargo_start, cargo_end, panels):
 if mode not in ('reference','forward','aft'):raise ValueError('Invalid Gen 4 helm mode')
 if mode=='reference':return start
 length=bridge_end-start;setback=start-base_start
 # Keep the approved study's native displacement and minimum cargo reserve.
 d=max(1,round(n*.022,1));desired=start+(-d if mode=='forward' else d)
 lower=cargo_start+max(5,2*panels+2)+(base_start-cargo_end)+setback
 upper=min(stack_start-.4-length,stop-length)
 if lower>upper:raise ValueError('No feasible Gen 4 helm anchor')
 return min(max(desired,lower),upper)


# Owner-approved 0.6.82 study: 3 units for larger funnels with cargo-preserving
# lower-house trim. Diameter threshold and massing remain tunable in later studies.
# Numeric overrides are for historical fixture replay.
FUNNEL_AFT_CLEARANCE = "auto"
LARGE_FUNNEL_DIAMETER = 2.5


def apply_funnel_clearance(graph, target):
 # Preserve the reviewed cylinder, support level, and aft envelope.
 # Accommodate necessary helm movement by extending support fronts.
 if target is None:return
 nodes={node['id']:node for node in graph['nodes']}
 fn=nodes['exhaust'];bridge=nodes['bridge'];support=nodes[fn['on']]
 a,b=fn['span']
 delta,shift=plan_aft_clearance((a,b),fn['width'],support['span'][1],bridge['span'][1],target=target)
 if shift>1e-9:
  for name in ('poop-accommodation','upper-accommodation'):
   if name in nodes:nodes[name]['span'][0]-=shift
  bridge['span']=[x-shift for x in bridge['span']]
 fn['span']=[a-delta,b-delta]


def _massing_graph(s,n,f,arrangement,helm):
 b,d,z,ha,hb,a,end,ue,bl,h1,h2,h3,pan=D[n]; bulk=f=='bulker'; name=f'{"B" if bulk else "G"}{n}'
 if bulk:b+=.7 if n<=64 else 1.3;d+=.2;ha+=.5;hb+=.8;a+=1;h1-=.1;h2=max(0,h2-.15);pan=max(2,pan-1)
 # Hull is frozen. Architecture alone is varied within discrete envelopes.
 b=s['beam']*SCALE
 if arrangement=='extended':
  a-=1;hb-=1
 elif arrangement=='tall':
  h1+=.35;h3+=.35
 w=b*(.8375 if not bulk else .79);upw=b*.7375;ua=a+(1 if n>=80 else 0)
 # Derive the reference dimensions first, then reserve the helm before
 # emitting its support nodes. The aft stack and support limits are fixed.
 start=ua if h2 else a;stop=ue if h2 else end
 be=start+bl;fw=2.0 if n<=64 else 2.5 if n<=112 else 3.0;fe=stop-.25;fa=max(be+.4,fe-fw-0.3)
 if fe-fa<fw:fw=fe-fa-.05
 reference_a=a;chosen=plan_helm(n,helm,start,a,stop,be,fa,ha,hb,pan)
 if chosen!=start:
  a=chosen-(start-reference_a);be=chosen+(be-start);start=chosen
  if h2:ua=chosen
 nodes=[dict(id='poop-accommodation',on='hull',role='base',span=[a,end],width=w,height=h1,decals={'glazing':'cabin','door':'side'})];support='poop-accommodation'
 if h2:
  nodes.append(dict(id='upper-accommodation',on=support,role='upper',span=[ua,ue],width=upw,height=h2,decals={'glazing':'cabin','door':'side'}));support='upper-accommodation'
 nodes.extend([dict(id='bridge',on=support,role='bridge',span=[start,be],width=upw,height=h3,bridge_wing_bounds=[.07,.93] if n>=80 else [.11,.89],decals={'glazing':'bridge','roof':'cargo-grey','running_light':True}),dict(id='exhaust',on=support,role='funnel',span=[fa,fe],width=fw,height=3.0 if n<=64 else 3.8 if n<=96 else 4.0)])
 graph=dict(version=1,kind='parametric-house',archetype='gen4-arklow-language',nodes=nodes)
 target=FUNNEL_AFT_CLEARANCE
 if target=="auto":
  target=3. if fw>=LARGE_FUNNEL_DIAMETER else 2.
  apply_funnel_clearance(graph,target)
  if target==3. and h2:
   lower,upper=nodes[:2]
   lower["span"][0]=supported_lower_front(lower["span"][0],upper["span"][0],a)
 else:
  apply_funnel_clearance(graph,target)
 # Preserve the reference attachment, then project the actual envelope for
 # legacy readers. The graph is authoritative for subsequent edits.
 envelope=dict(start=ha,end=hb,panels=pan,split=bool(bulk and n>=96))
 graph['cargo_reservation']=dict(forward_reservation('poop-accommodation',{'box':[float(reference_a)]},ha,hb,end_limit=n),panels=pan,split=envelope['split'])
 return graph,envelope


def _resolved_massing(s,n,graph,envelope):
 ps=build_parts(s,graph)
 envelope['start'],envelope['end']=resolve_forward(graph['cargo_reservation'],ps,n)
 return graph,ps,envelope


def reference_massing(s,n,f,arrangement,helm='reference'):
 # Original station proposal, also used for the strength-zero anchor.
 return _resolved_massing(s,n,*_massing_graph(s,n,f,arrangement,helm))


def massing(s,n,f,arrangement,helm='reference'):
 # 0.6.94 approved study. Preserve the original proposals where they
 # already distinguish all three final helm stations. Assess the actual
 # post-clearance anchors, not the nominal displacement before the solver.
 # Historical numeric funnel targets retain their existing fixture replay.
 if FUNNEL_AFT_CLEARANCE != 'auto':
  return reference_massing(s,n,f,arrangement,helm)
 proposals={m:_massing_graph(s,n,f,arrangement,m) for m in ('forward','reference','aft')}
 def station(bundle):return next(p['span'][0] for p in bundle[0]['nodes'] if p['id']=='bridge')
 xs=[station(b) for b in proposals.values()]
 if min(abs(x-y) for i,x in enumerate(xs) for y in xs[i+1:])>=.1:
  return _resolved_massing(s,n,*proposals[helm])
 graph,envelope=proposals['reference'];nodes={p['id']:p for p in graph['nodes']}
 br=nodes['bridge'];ex=nodes['exhaust'];support=nodes[br['on']]
 d=max(1,round(n*.022,1))
 aft=max(0.,min(d,ex['span'][0]-.4-br['span'][1],support['span'][1]-br['span'][1]))
 base=nodes['poop-accommodation']['span'][0];reserve=graph['cargo_reservation']
 cargo_end=reserve['end'] if base==reserve['reference_x'] else min(reserve['end']+(base-reserve['reference_x']),reserve['end_limit'])
 minimum=max(5,2*envelope['panels']+2)
 fore=max(aft-2*d,minimum-(cargo_end-reserve['start']))
 if aft-fore<1.5:return _resolved_massing(s,n,*proposals[helm])
 delta={'forward':fore,'reference':(fore+aft)/2,'aft':aft}[helm]
 for name in ('poop-accommodation','upper-accommodation'):
  if name in nodes:nodes[name]['span'][0]+=delta
 br['span']=[x+delta for x in br['span']]
 return _resolved_massing(s,n,graph,envelope)

def equipment(s,recipe,ps):
 n=s['length_px'];bulk=recipe['family']=='bulker';b=s['beam']*SCALE
 envelope=recipe.get('house_graph',{}).get('cargo_reservation') if recipe.get('geometry_source')=='house_graph' else None
 anchored=envelope is not None
 if anchored:
  ha,hb=resolve_forward(envelope,ps,n);pan=envelope['panels']
  if type(pan) is not int or pan<2 or type(envelope['split']) is not bool:
   raise ValueError('Invalid graph cargo panel declaration')
 else:
  envelope=recipe['cargo_envelope'];ha,hb,pan=(envelope[k] for k in ('start','end','panels'))
 if recipe.get('hatch_seed',0):
  pan=max(2,pan+random.Random(recipe['hatch_seed']).choice([-1,1]))
 bridge=next(p for p in ps if p['name']=='wheelhouse');start,be=bridge['box'][:2]
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];yc=b/2
 deck=lambda x:float(np.interp(x,xs,zs))
 width=lambda l,r:float(np.min(np.interp(span_stations(xs,l,r),xs,abs(rings[:,-1,1]-rings[:,0,1]))))
 groups=[(ha,hb,pan)]
 if envelope['split']:
  mid=ha+(hb-ha)*.47;gap=2.0 if n<128 else 2.6;groups=[(ha,mid-gap/2,pan//2),(mid+gap/2,hb,pan-pan//2)]
 hatch=[];ht={44:1.4,64:1.8,80:2.25,96:2.5,112:2.75,128:3.0}[n]+(.4 if bulk else 0);ct=.65 if n<=64 else .95
 for gi,(l,r,k) in enumerate(groups):
  if anchored and (k<1 or (r-l-2*(.20 if n<=64 else .40))/k <= 2*(.28 if n<=64 else .38)):
   raise ValueError('Cargo reserve cannot retain reviewed hatch panels')
  ww=min(b*(.83 if not bulk else .86),width(l,r)-1.1);zz=deck(l);bottom=min(deck(l),deck(r))-.15
  hatch.append(deck_gear.rect(f'coaming-hold-{gi}',l,r,yc-ww/2,yc+ww/2,bottom,zz+ht,.15))
  inset=.20 if n<=64 else .40;seam=.28 if n<=64 else .38
  for j,(ll,rr) in enumerate(zip(np.linspace(l+inset,r-inset,k+1)[:-1],np.linspace(l+inset,r-inset,k+1)[1:])):hatch.append(deck_gear.rect(f'cover-{gi}-{j}',ll+seam,rr-seam,yc-ww/2+.17,yc+ww/2-.17,zz+ht-.10,zz+ht-.10+ct,.08))
 top=bridge['box'][-1];mx=(start+be)/2;fore=n*.089;mh=4 if n<=64 else 6 if n<=96 else 7
 masts=[([fore,yc,deck(fore)],[fore,yc,deck(fore)+(4 if n<=64 else 7 if n<=96 else 8)],1,8),([mx,yc,top],[mx,yc,top+mh],1,8)]
 if n>=80:masts.append(([mx,yc-1.75,top+mh*.65],[mx,yc+1.75,top+mh*.65],1,7))
 opt=recipe.get('overlays',{})
 # Optional crane on the working strip ahead of the cargo envelope. No rigging.
 solids=[];lines=[]
 if opt.get('gear') and n>=80:
  x=ha-2.0;z=deck(x);reach=min(ha+max(5,n*.09),hb-1)
  solids=[dict(name='pedestal',cylinder=[x,yc,z-.15,.9,2.1],segments=16,fixed=True,smooth=True),deck_gear.rect('crane-cab',x-1,x+1,yc-1,yc+1,z+2,z+3.9,.15)]
  tip=z+({80:6,96:7,112:8,128:9}[n])
  if recipe.get('gear_seed',0): tip+=random.Random(recipe['gear_seed']).choice([-.5,.5])
  lines=[([x,yc,z+3.5],[reach,yc,tip],1,65)]
 if recipe.get('mast_seed',0):
  delta=random.Random(recipe['mast_seed']).choice([-1,1]);masts[1][1][2]+=delta
 return dict(hatches=hatch if opt.get('hatches') else [],gear_solids=solids,gear_lines=lines,mast_lines=masts if opt.get('masts') else [],styles=['two covered holds' if len(groups)==2 else 'continuous covered hold'] if opt.get('hatches') else [],hatch_ramp=[5,7,8,10],coaming_ramp=[3,4,5,6])

def weatherdeck_finish(graph):
 # Owner-approved grey weatherdeck study, 0.6.80. Brown remains an
 # available material profile, not a separate painter. Wheelhouse unchanged.
 for node in graph['nodes']:
  if node['role'] in ('base','upper'):node['decals']['roof']='cargo-grey'
 return dict(physical_roof_perimeters=True,funnel_contact='deep-monotone')


def compose(h,seed,index,strength,selection):
 n=h['length_px'];f=h['families'][0]
 spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text())
 # One arrangement is exactly the reviewed anchor. Mixed mode cycles three
 # bounded arrangements in seed-dependent order; never scales the frozen hull.
 variants=('anchor','extended','tall')
 arrangement=variants[(random.Random(f'{seed}:{f}:{n}').randrange(len(variants))+index)%len(variants)] if strength else 'anchor'
 helm=helm_mode(seed,f,n,index,strength)
 graph,parts,envelope=(massing if strength else reference_massing)(spec,n,f,arrangement,helm)
 graph.update(hull_id=h['id'],family=f)
 finish=weatherdeck_finish(graph)
 parts=build_parts(spec,graph)
 return dict(structure_shader=finish,geometry_source='house_graph',id=f'g4-{f}-{n}-{index:04d}',generation=4,family=f,length_px=n,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,gen4_cargo=True,architecture=arrangement,label='Arklow language / '+arrangement,architecture_family=f,house_graph=graph,preview_parts=parts,cargo_envelope=envelope,primitive_ids={'house':arrangement,'helm':helm})
