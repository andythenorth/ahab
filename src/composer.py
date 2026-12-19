"""Seeded grammar sampling; never edits the frozen hull vocabulary."""
import json, random, hashlib
from . import inland_windows
from .paths import APP_ROOT as ROOT
from .vessels import deck_cargo, fishing, hovercraft, gen4_cargo
SIZES=(44,64,80,96,112,128)
FAMILIES={'gcv':'Freighter (GCV)','bulker':'Mini bulker','packet':'Packet cargo','mail':'Mail','pax':'Passenger','roro':'Vehicle ferry — single-direction','bidi':'Vehicle ferry — bi-di','barge':'Inland motor barge','trawler':'Fishing vessel','tanker':'General tanker'}
FAMILIES.update(hovercraft.FAMILIES)
FAMILIES["deck-cargo"]="Deck cargo vessel"
FAMILIES["ropax"]="RoPax ferry"
FAMILIES["reefer"]="Refrigerated ship"
HULLS=json.loads((ROOT/'vocabulary/hulls/catalog.json').read_text())
def compatible(g,f,n):return [h for h in HULLS if h['generation']==g and h['length_px']==n and f in h['families']]
def hull_input(h):
 p=ROOT/'vocabulary/hulls'/h['id'];
 for name,digest in h['sha256'].items():
  if hashlib.sha256((p/name).read_bytes()).hexdigest()!=digest:raise ValueError('Frozen hull checksum mismatch: '+h['id']+'/'+name)
 s=json.loads((p/'spec.json').read_text());s.update(_mesh=str(p/'mesh.npz'),_hull_dir=str(p))
 if h.get('frozen_freight'):s.update(_frozen_freight_hull=True,new_hull=True)
 if h.get('mail_packet'):s['_mail_packet_hull']=True
 if h.get('collier_reviewed'):s['_collier_reviewed_hull']=True
 return s,json.loads((p/'headings.json').read_text())
PRIMITIVES=json.loads((ROOT/'vocabulary/primitives.json').read_text())
GRAMMARS=json.loads((ROOT/'vocabulary/grammars.json').read_text())

def compose(g,f,n,rng,layout,index,mode):
 if f in ('roro','bidi'):return compose_vehicle(g,f,n,rng,layout)
 if f=='barge':return compose_barge(g,n,rng,layout)
 # Mesh dimensions are drawn from discrete primitives; only beam and deck support
 # are fitted by the renderer. No continuous perturbation of the recipe.
 chosen={}
 # Special primitives are exclusive to their declared families. Existing grammar
 # uses the original components; special families prefer their own authored sizes.
 def eligible(p):return f in p.get('families',[]) if 'families' in p else True
 def pool(role):
  options=[p for p in PRIMITIVES if p['role']==role and eligible(p)]
  own=[p for p in options if f in p.get('families',[])]
  return own or options
 def pick(role,lo,hi,preferred=None,**constraints):
  candidates=[p for p in pool(role) if all(p.get(k)==v for k,v in constraints.items()) and lo<=p.get('length',0)<=hi]
  if not candidates:raise ValueError(f'No {role} primitive for {lo:.1f}–{hi:.1f}')
  if preferred:
   subset=[p for p in candidates if p['style']==preferred]
   if subset:candidates=subset
  p=rng.choice(candidates);chosen[role]=p['id'];return p
 lo,hi=layout['coverage'];center=layout['center'];stern=layout.get('stern_reach',False);end=(n-1)/n if stern else .94;maxlen=min(hi*n,(end-.12)*n if stern else 2*n*min(center-.10,.94-center))
 main=pick('main',max(8,lo*n-1),max(maxlen,lo*n+1),layout.get('main_style','low' if 'low' in layout['name'] else None))
 # Fit by translating, not stretching. Position choices are quantised to pixels.
 ml=main['length'];a=round(end*n)-ml if stern else max(round(.10*n),min(round(.94*n)-ml,round(center*n-ml/2)));b=a+ml
 if layout['casing']: # reserve cargo gap and aft machinery footprint
  a=min(a,round(.65*n)-ml);a=max(round(.10*n),a);b=a+ml
 # Gen 2 coastal accommodation should leave a visible side passage and read
 # as a deckhouse instead of a full-beam block. Keep the older coastal house
 # a little narrower; the common bridge primitives still provide the wings.
 integrated_coastal_house=g==2 and f in ('gcv','packet')
 main_width=min(main['width'],.78) if integrated_coastal_house else main['width']
 tiers=layout['tiers'];tier=tiers[rng.randrange(len(tiers))];upper=None;up=None
 if tier:
  # upper fits inside main with overpaint-friendly 1px margins
  uf=layout.get('upper_fraction',[.33 if stern else .48,.74 if stern else 1.]);opts=[p for p in pool('upper') if max(8,ml*uf[0])<=p['length']<=min(ml-2,ml*uf[1])]
  if not opts and layout.get('upper_fraction'):
   opts=[p for p in pool('upper') if 8<=p['length']<=ml-2]
  if opts:
   up=rng.choice(opts);chosen['upper']=up['id'];ul=up['length'];ua=a+1 if layout['bridge']=='front' else b-ul-1;ub=ua+ul;upper=[ua/n,ub/n,min(up['width'],main_width-.06),up['height']]
 sa,sb=(ua,ub) if up else (a,b)
 # Reserve sufficient roof space for a funnel on the same roof; can use exposed lower deck.
 is_aft=layout['stack']=='aft';available=sb-sa
 bridges=[p for p in pool('bridge') if p['length']<=available-1 and (n>=80 or p['length']<=7)]
 if not is_aft:
  fitting=[p for p in bridges if p['length']<=available-5]
  if fitting:bridges=fitting
 if not bridges:raise ValueError('Bridge does not fit')
 br=rng.choice(bridges);chosen['bridge']=br['id'];bl=br['length'];ba=sa if layout['bridge']=='front' else sb-bl;bb=ba+bl
 extra=None;extra_p=None
 if layout['casing']:
  ca=max(b+max(3,round(n*.10)),round(.70*n));max_c=round(.92*n)-ca
  options=[p for p in pool('casing') if p['length']<=max_c]
  if not options:raise ValueError('No aft casing fits')
  extra_p=rng.choice(options);chosen['casing']=extra_p['id'];cl=extra_p['length'];ca=max(ca,round(.80*n-cl/2));cb=ca+cl;extra=[ca/n,cb/n,extra_p['width'],extra_p['height']]
 # Select stacks on unoccupied roof segments; leave one native px clearance.
 roofs=[(a,b,0,main['width'])] if not up else [(ua,ub,1,upper[2]),(a,ua,0,main['width']),(ub,b,0,main['width'])]
 if is_aft:roofs=[(ca,cb,'extra',extra_p['width'])]
 seg=[]
 for l,h,t,w in roofs:
  if t==('extra' if is_aft else (1 if up else 0)) and not is_aft:
   for L,H in [(l,min(h,ba)),(max(l,bb),h)]:
    if H>L:seg.append((L,H,t,w))
  else:seg.append((l,h,t,w))
 fs=[p for p in pool('funnel') if p['generation']==g and p['diameter']<=(3 if n<=44 else 4 if n<=96 else 5) and p['height']<=(10 if n<=64 and g==2 else 6 if n<=64 else 13)]
 if 'low-profile' in layout['name']:fs=[p for p in fs if p['height']==7]
 fits=[(p,L,H,t,w) for L,H,t,w in seg for p in fs if H-L>=p['diameter']+1 and (t!='extra' or is_aft)]
 if not fits:raise ValueError('No funnel roof space')
 if layout.get('ferry_stack'):
  dmin=3 if n<=64 else 4 if n<=96 else 5
  hmin=(6 if n<=64 else 8) if g==3 else (7 if n<=64 else 10)
  preferred=[v for v in fits if v[0]['diameter']>=dmin and v[0]['height']>=hmin]
  if preferred:fits=preferred
 if layout.get('stack_target') is not None:
  target=layout['stack_target']*n
  # Prefer the roof with sufficient space nearest the machinery position.
  def stack_score(v):
   p,L,H,t,w=v;d=p['diameter'];x=max(L+d/2+.5,min(H-d/2-.5,target));return abs(x-target) + (0.4 if t==1 else 0)
  best=min(map(stack_score,fits));fits=[v for v in fits if stack_score(v)<=best+1.5]
 fp,L,H,t,w=rng.choice(fits);d=fp['diameter'];h=fp['height'];twins=layout['stack']=='either' and n>=96 and H-L>=2*d+4 and rng.choice([False,True]);centers=[round(L+(H-L)*.33),round(L+(H-L)*.67)] if twins else [round((L+H)/2)]
 if twins and (centers[1]-centers[0]<d+1 or centers[0]-L<d/2 or H-centers[-1]<d/2):centers=[round((L+H)/2)]
 if layout.get('stack_target') is not None:centers=[max(L+d/2+.5,min(H-d/2-.5,round(layout['stack_target']*n)))]
 stacks=[[max(L+d/2,min(H-d/2,x))/n,t,d,h] for x in centers];chosen['funnels']=[fp['id']]*len(stacks)
 coaming=None
 vehicle=bool(layout['vehicle']);return dict(coaming=coaming,motor_exhaust=f=='barge',stern_reach=stern,label=layout['name']+' / '+br['style'],main=[a/n,b/n,main_width,main['height']+(1 if vehicle else 0)],upper=upper,bridge=[ba/n,bb/n,br['height']],stacks=stacks,extra=extra,vehicle=vehicle,open_vehicle=layout['vehicle']=='open',window_pitch=rng.choice([3,4,5]),window_style='panes',chamfer_px=main['chamfer'],main_windows='saloon' if f in ('mail','pax','barge','trawler') or integrated_coastal_house else False,primitive_ids=chosen,bridge_width=br['width'],wing_width=br['wing_width'],wing_height=br['wing_height'],bridge_chamfer=br['chamfer'],upper_chamfer=up['chamfer'] if up else 0,casing_chamfer=extra_p['chamfer'] if extra_p else 0,architecture=layout['name'])

def compose_barge(g,n,rng,layout):
 """Low inland architecture, not a miniature coastal bridge assembly.
 Discrete cabin and wheelhouse lengths grow slowly with hull size. No wings,
 upper saloons or stacked bridge platforms. A short motor exhaust sits on
 the exposed cabin roof, and cargo remains on the forward working deck.
 """
 def pool(role):
  return [p for p in PRIMITIVES if p['role']==role and 'barge' in p.get('families',[]) and p.get('generation',g)==g]
 maximum={44:12,64:14,80:16,96:18,112:20,128:20}[n]
 main=rng.choice([p for p in pool('main') if maximum-2<=p['length']<=maximum]);ml=main['length']
 b=round(.93*n);a=b-ml
 br=rng.choice([p for p in pool('bridge') if p['length']<=min(ml-5,5 if n==44 else 6 if n<=64 else 7)])
 bl=br['length'];front=layout['bridge']=='front';ba=a+1 if front else b-bl-1;bb=ba+bl
 L,H=(bb,b) if front else (a,ba)
 fp=rng.choice([p for p in pool('funnel') if H-L>=p['diameter']+1]);d=fp['diameter'];h=fp['height'];x=round((L+H)/2)
 chosen={'main':main['id'],'bridge':br['id'],'funnels':[fp['id']]};coaming=None
 if layout.get('coaming'):
  start=round(.14*n);limit=a-3
  opts=[p for p in pool('coaming') if max(18,(limit-start)*.68)<=p['length']<=limit-start]
  if opts:
   cp=rng.choice(opts);chosen['coaming']=cp['id'];coaming=[start/n,(start+cp['length'])/n,cp['width'],cp['height'],cp['wall']]
 return dict(coaming=coaming,motor_exhaust=True,stern_reach=False,label=layout['name']+' / direct helm',main=[a/n,b/n,main['width'],main['height']],upper=None,bridge=[ba/n,bb/n,br['height']],stacks=[[x/n,0,d,h]],extra=None,vehicle=False,open_vehicle=False,window_pitch=rng.choice([4,5]),window_style='panes',chamfer_px=0,main_windows='barge-cabin',primitive_ids=chosen,bridge_width=br['width'],wing_width=br['width'],wing_height=0,bridge_chamfer=0,upper_chamfer=0,casing_chamfer=0,architecture=layout['name'],direct_helm=True)

def small_ferry_limit(r,n,f):
 # Limit entire stack, preserving physical vehicle clearance and bridge wings.
 # At 44/64 the upper saloon is optional only if clearance/height permits.
 if f not in ('pax','roro','bidi') or n>64:return r
 vehicle=bool(r.get('vehicle_plan'));cap=8.5 if n==44 else 11.5
 r['main'][3]=min(r['main'][3],4.4 if vehicle else (3.6 if n==44 else 4.4))
 if vehicle:r['main'][3]=max(4.0,r['main'][3])
 if r.get('upper'):
  r['upper'][3]=min(r['upper'][3],1.5 if n==44 else 2.3)
 if r.get('vehicle_top'):r['vehicle_top'][3]=min(r['vehicle_top'][3],1.5)
 r['wing_height']=min(r.get('wing_height',1.5),1.0 if n==44 else 1.5)
 available=max(2.2,cap-r['main'][3]-(r['upper'][3] if r.get('upper') else 0)-r['wing_height'])
 for b in r.get('bridges',[r['bridge']]):b[2]=min(b[2],available,2.6 if n==44 else 3.5)
 for stack in r['stacks']:stack[3]=min(stack[3],3 if n==44 else 4.5)
 r['height_limit_px']=cap
 return r

def _generate(g,f,n,hull_choice,seed,index,strength=1, *, wing_policy="reviewed"):
 options=compatible(g,f,n)
 if hull_choice=='auto':options=[h for h in options if h.get('auto_eligible',True)]
 elif hull_choice.startswith('archetype:'):options=[h for h in options if h.get('archetype')==hull_choice.split(':',1)[1] and not h.get('superseded_by') and not h['id'].endswith('-notch')]
 elif hull_choice=='passenger-mail':options=[h for h in options if g==2 and f=='mail' and h.get('steam_pax')]
 elif hull_choice=='continuous':options=[h for h in options if h.get('deck_profile')=='continuous' and h.get('profile_version')==2]
 else:options=[h for h in options if h['id']==hull_choice]
 if not options:raise ValueError('No compatible frozen hull for selection')
 if g==2 and f in ('pax','mail') and hull_choice in ('auto','continuous'):
  if f=='mail' and any(h.get('mail_packet') for h in options):
   # Three packet forms per four mixed candidates; one-arrangement uses the packet reference.
   packet=not strength or index%4!=3
   options=[h for h in options if h.get('mail_packet' if packet else 'steam_pax')]
  else:options=[h for h in options if h.get('steam_pax')] or options
 if g==2 and f=='bulker' and hull_choice=='auto':
  options=[h for h in options if h.get('collier_reviewed')] or options
 # The reviewed passenger hull is the default for the new Gen 3 grammar.
 if f=='barge' and hull_choice=='auto':
  options=[h for h in options if h.get('barge_reviewed')] or options
 if g==3 and f=='pax' and hull_choice=='auto':
  options=[h for h in compatible(g,f,n) if h['id']==f'coastal-g3-{n}-continuous-v2'] or options
 if g==3 and f=='hover-freight' and hull_choice=='auto':
  options=[h for h in options if h['id'].endswith('-platform')] or options
 if g==3 and f=='hover-pax' and hull_choice=='auto':
  options=[h for h in options if '80b-vehicle' not in h['id']] or options
 rng=random.Random(f'{seed}:{g}:{f}:{n}:{index}');h=rng.choice(options)
 # Cycle supported deck profiles, independently of architecture. A 4-up
 # mixed preview contains both approved layouts, with a seeded phase.
 arrangement_index=None
 if g==2 and f=='bulker' and hull_choice in ('auto','archetype:steam collier') and all(q.get('collier_layout_variant') for q in options):
  phase=random.Random(f'{seed}:collier-r20:{n}:layout').randrange(len(options)) if strength else 0
  h=options[((index if strength else 0)+phase)%len(options)]
  arrangement_index=index//len(options) if strength else 0
 if h.get('collier_reviewed'):
  if h.get('collier_layout_variant'):
   from .house_design.collier_reviewed import compose as compose_collier
   return compose_collier(h,seed,index,strength,hull_choice,arrangement_index,wing_policy=wing_policy)
  else:
   from .house_design.collier_donors import compose as compose_collier
  return compose_collier(h,seed,index,strength,hull_choice,arrangement_index)
 if h.get('frozen_freight'):
  from .freight_layout.arrangements import select
  _,_,r=select(n,'reefer' if f=='reefer' else 'liner',seed,index if strength else 0,mixed=bool(strength))
  r.update(id=f'g{g}-{f}-{n}-{index:04d}',family=f,hull_id=h['id'],hull_selection=hull_choice,seed=seed,ordinal=index,strength=strength,variant='generated',architecture_family=f,label='R124 / '+str(r['freight_layout']['slot'])+' / '+r['freight_layout']['stern']+' / '+r['freight_layout']['profile'])
  r['house_graph'].update(candidate=r['id'],hull_id=h['id'],family=f)
  r['geometry_source']='house_graph'
  if g==2 and f in ('packet','reefer'):
   r.setdefault('structure_shader', {})['funnel_contact'] = 'deep-monotone'
  return r
 if g==3 and f=="ropax":
  from .house_design import ropax
  return ropax.compose(h,seed,index,strength,hull_choice)
 if g==3 and f in ('pax','roro','bidi'):
  from .house_design import ferry
  return ferry.compose(h,f,seed,index,strength,hull_choice)
 if f in hovercraft.FAMILIES:
  return hovercraft.compose(h,f,seed,index,strength,hull_choice)
 if g==2 and f=='mail' and h.get('mail_packet'):
  from .house_design import mail_packet
  return mail_packet.compose(h,seed,index,strength,hull_choice)
 if g==2 and f=='mail' and h.get('steam_pax'):
  from .house_design import steam_mail
  return steam_mail.compose(h,seed,index,strength,hull_choice)
 if g==2 and f=='pax' and h.get('steam_pax'):
  from .house_design import steam_pax
  return steam_pax.compose(h,seed,index,strength,hull_choice)
 if (g==2 and f=='pax') or (g in (2,3) and f=='mail'):
  from .house_design.passenger import compose_passenger
  return compose_passenger(h,f,seed,index,strength,hull_choice)
 if g in (2,3) and f=='tanker':
  from .house_design import tanker
  return tanker.compose(h,seed,index,strength,hull_choice)
 if g==2 and f=='gcv' and h['id']==f'coastal-g2-{n}-v1':
  from .house_design import gcv_g2
  return gcv_g2.compose(h,seed,index,strength,hull_choice)
 if g==2 and f=='bulker' and h['id']==f'coastal-g2-{n}-v1':
  from .house_design import collier_g2
  return collier_g2.compose(h,seed,index,strength,hull_choice)
 if g in (2,3) and f in ('gcv','bulker','packet'):
  from .house_design import freight
  return freight.compose(h,f,seed,index,strength,hull_choice,study=(g==3 and f=='packet'))
 if h.get("gen4_cargo"):
  return gen4_cargo.compose(h,seed,index,strength,hull_choice)
 if g==2 and h.get('study_family')=='T136-frozen' and f in ('trawler','deck-cargo'):
  from .vessels import steam_working
  return steam_working.compose(h,f,seed,index,strength,hull_choice)
 if h.get("deck_cargo"):
  return deck_cargo.compose(h,seed,index,strength,hull_choice)
 if h.get("fishing"):
  return fishing.compose(h,seed,index,strength,hull_choice)
 if f=='barge' and h.get('barge_reviewed'):
  from .house_design import barge_reviewed
  return barge_reviewed.compose(h,seed,index,strength,hull_choice)
 if f=='barge' and h.get('house_library'):
  # Curated inland assemblies, fitted offline and stored with the frozen hull.
  houses=json.loads((ROOT/'vocabulary/hulls'/h['id']/h['house_library']).read_text())
  styles=list(houses);offset=random.Random(f'{seed}:{g}:{n}:inland-house').randrange(len(styles));style=styles[(offset+(index if strength else 0))%len(styles)]
  return dict(hull_selection=hull_choice,id=f'g{g}-{f}-{n}-{index:04d}',generation=g,family=f,length_px=n,hull_id=h['id'],seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,architecture_family='barge',architecture=style,label=h['archetype']+' / '+style,preview_parts=houses[style],window_pitch=3.8,helm_window_style=inland_windows.choose(h['archetype'],n,seed,index),primitive_ids={'inland_assembly':style})
 band='44-64' if n<=64 else '80-128'
 sources=GRAMMARS[f'{g}-{f}'].get('inherits',[f])
 layouts=[(source,l) for source in sources for l in GRAMMARS[f'{g}-{source}'][band] if l.get('min_size',44)<=n<=l.get('max_size',128) and (not l.get('continuous_only') or h.get('deck_profile')=='continuous')]
 if f=='mail' and n<=64:
  # Interleave compact packet and passenger layouts instead of exhausting one group first.
  layouts=sorted(layouts,key=lambda sl:GRAMMARS[f'{g}-{sl[0]}'][band].index(sl[1]))
 if not layouts:raise ValueError('No compatible architecture')
 # Cycle architecture by ordinal, with size and seed offset. Within each
 # architecture select independent primitives. Retry only infeasible assemblies.
 offset=random.Random(f'{seed}:{g}:{f}:{n}:layout').randrange(len(layouts))
 for attempt in range(120):
  source,layout=layouts[((index if strength else 0)+offset+attempt//20)%len(layouts)]
  try:r=compose(g,source,n,rng,layout,index,strength);r['architecture_family']=source;break
  except ValueError:continue
 else:raise ValueError(f'No feasible assembly: {g}/{f}/{n}/{index}')
 small_ferry_limit(r,n,source if source=='pax' else f);r.update(hull_selection=hull_choice,id=f'g{g}-{f}-{n}-{index:04d}',generation=g,family=f,length_px=n,hull_id=h['id'],seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2);return r

def compose_vehicle(g,f,n,rng,layout):
 """Discrete vehicle decks, saloons and bridges. Symmetry is an explicit rule."""
 def pick(role,pred=lambda p:True):
  ps=[p for p in PRIMITIVES if p['role']==role and f in p.get('families',[]) and pred(p)]
  if not ps:raise ValueError(f'No vehicle {role} fits')
  return rng.choice(ps)
 lo,hi=layout['coverage'];main=pick('main',lambda p:max(12,n*lo-5)<=p['length']<=min(n*.84,n*hi+4));ml=main['length']
 a=(n-ml)/2 if f=='bidi' else max(round(n*.12),min(round(n*.91)-ml,round(layout['center']*n-ml/2)));b=a+ml
 # For a double-ended ferry the vehicle deck and all upper architecture are mirror-symmetric.
 paired=layout.get('bridge_plan')=='paired';tier=rng.choice(layout['tiers']);up=None;upper=None;sa,sb=a,b
 if tier:
  up=pick('upper',lambda p:max(12,ml*(.73 if layout.get('third_tier') else .43))<=p['length']<=ml-3)
  ul=up['length'];ua=(a+b-ul)/2 if f=='bidi' else a+1;ub=ua+ul;upper=[ua/n,ub/n,up['width'],up['height']];sa,sb=ua,ub
 blist=[p for p in PRIMITIVES if p['role']=='bridge' and 'families' not in p and p['length']<=min(9 if n>=80 else 7,(sb-sa-7)/2 if paired else sb-sa-4)]
 if not blist:raise ValueError('No bridge fits vehicle roof')
 br=rng.choice(blist);bl=br['length'];ba=sa if f=='roro' or paired else (sa+sb-bl)/2;bb=ba+bl
 bridges=[[ba/n,bb/n,br['height']]]
 if paired:bridges.append([(sb-bl)/n,sb/n,br['height']])
 top=None;tp=None
 if layout.get('third_tier'):
  tp=pick('upper',lambda p:12<=p['length']<=min((sb-sa)*.42,(sb-sa)-2*bl-14))
  ta=(n-tp['length'])/2;tb=ta+tp['length'];top=[ta/n,tb/n,min(tp['width']-.12,.68),tp['height']]
 # Stacks in unoccupied roof: paired longitudinal exhausts around central tower, or one central stack between twin bridges.
 occupied=[(v[0]*n,v[1]*n) for v in bridges]+([(ta,tb)] if top else []);fs=[p for p in PRIMITIVES if p['role']=='funnel' and 'families' not in p and p['generation']==g and p['diameter']<=(3 if n<=64 else 4 if n<=96 else 5) and p['height']<=(4 if n<=64 else 6)]
 stack_options=[]
 for fp in fs:
  d=fp['diameter'];gap=d/2+.6
  def clear(x):return sa+gap<=x<=sb-gap and all(x+gap<=l or x-gap>=h for l,h in occupied)
  if f=='bidi':
   if paired:
    if top:
     for dist in (tp['length']/2+gap,tp['length']/2+gap+1):
      if clear(n/2-dist) and clear(n/2+dist):stack_options.append((fp,[n/2-dist,n/2+dist]))
    elif clear(n/2):stack_options.append((fp,[n/2]))
   else:
    for dist in (bl/2+gap,bl/2+gap+1):
     if clear(n/2-dist) and clear(n/2+dist):stack_options.append((fp,[n/2-dist,n/2+dist]))
  else:
   for x in (round((bb+sb)/2),round(sb-gap)):
    if clear(x):stack_options.append((fp,[x]))
 if not stack_options:
  # Compact bi-di vessels can exhaust through the roof of the central bridge.
  # The renderer mounts this on the wheelhouse; a single centrally located stack preserves symmetry.
  if f=='bidi' and not paired:
   fp=min(fs,key=lambda p:(p['height'],p['diameter']));xs=[n/2];st='bridge'
  else:raise ValueError('No vehicle ferry funnel fits')
 else:fp,xs=rng.choice(stack_options);st=1 if up else 0
 chosen={'main':main['id'],'bridge':br['id'],'funnels':[fp['id']]*len(xs)}
 if up:chosen['upper']=up['id']
 if tp:chosen['top']=tp['id']
 return dict(vehicle_top=top,label=layout['name']+' / '+br['style'],architecture=layout['name'],main=[a/n,b/n,main['width'],main['height']],upper=upper,bridge=bridges[0],bridges=bridges,stacks=[[x/n,st,fp['diameter'],fp['height']] for x in xs],extra=None,vehicle=True,vehicle_plan=f,open_vehicle=False,stern_reach=False,window_pitch=rng.choice([3,4,5]),window_style='panes',chamfer_px=0,main_windows=False,primitive_ids=chosen,bridge_width=br['width'],wing_width=br['wing_width'],wing_height=br['wing_height'],bridge_chamfer=br['chamfer'],upper_chamfer=up['chamfer'] if up else 0,casing_chamfer=0)


def generate(g,f,n,hull_choice,seed,index,strength=1, *, wing_policy="reviewed"):
    """Normal generation includes the former optional family rules."""
    recipe=_generate(g,f,n,hull_choice,seed,index,strength,wing_policy=wing_policy)
    from .house_design.family_study import apply_family_grammar
    # Gen 3 packet already uses its final reviewed grammar in _generate.
    # Other families still need their existing post-composition policy.
    if g==3 and f=='packet':
        recipe['family_grammar']=True
    else:
        apply_family_grammar(recipe)
    # Author after the family massing rule has selected the final native dimensions.
    if recipe.get('steam_working'):
        from .house_design.native_house import attach
        from .vessels import steam_working, fishing
        spec=json.loads((ROOT/'vocabulary/hulls'/recipe['hull_id']/'spec.json').read_text())
        fitted=fishing.fit_frozen(recipe,spec)
        attach(recipe,lambda _: (steam_working.author_utility_house if f=='deck-cargo' else steam_working.author_trawler_house)(fitted))
    elif recipe.get('deck_cargo') or (recipe.get('fishing') and g==3):
        from .house_design.native_house import attach
        from .vessels import deck_cargo_geometry, fishing_geometry
        attach(recipe,deck_cargo_geometry.author_house if recipe.get('deck_cargo') else fishing_geometry.author_house)
    recipe["funnel_material"] = "funnel.painted-steel"
    return recipe
