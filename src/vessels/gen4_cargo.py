"""Reviewed Gen 4 conventional cargo language. Frozen hull, support-graph house,
independent optional equipment. All dimensions are canonical sprite pixels.
"""
import json, random
import numpy as np
from ..hull import SCALE,hull_rings
from ..house_design import build_parts
from ..paths import APP_ROOT as ROOT
from .. import deck_gear

D={44:(9,2.7,4.4,9,30,32,42,42,5,2.8,0,3.0,2),64:(11,3.4,5.5,12,45,48,61,61,6,3.1,0,3.3,3),80:(13,4.4,6.5,15,57,60,77,72,6.5,3.2,3.1,3.3,4),96:(14.5,5.1,7.6,17.5,71,74,93,87,7,3.3,3.3,3.4,5),112:(16,5.8,8.4,20,83,86,108,101,8,3.4,3.5,3.4,7),128:(18,6.3,9.2,23,96,99,124,116,9,3.5,3.5,3.6,8)}
def massing(s,n,f,arrangement):
 b,d,z,ha,hb,a,end,ue,bl,h1,h2,h3,pan=D[n]; bulk=f=='bulker'; name=f'{"B" if bulk else "G"}{n}'
 if bulk:b+=.7 if n<=64 else 1.3;d+=.2;ha+=.5;hb+=.8;a+=1;h1-=.1;h2=max(0,h2-.15);pan=max(2,pan-1)
 # Hull is frozen. Architecture alone is varied within discrete envelopes.
 b=s['beam']*SCALE
 if arrangement=='extended':
  a-=1;hb-=1
 elif arrangement=='tall':
  h1+=.35;h3+=.35
 w=b*(.8375 if not bulk else .79);upw=b*.7375;ua=a+(1 if n>=80 else 0)
 nodes=[dict(id='poop-accommodation',on='hull',role='base',span=[a,end],width=w,height=h1,decals={'glazing':'cabin','door':'side'})];support='poop-accommodation';start=a;stop=end
 if h2:
  nodes.append(dict(id='upper-accommodation',on=support,role='upper',span=[ua,ue],width=upw,height=h2,decals={'glazing':'cabin','door':'side'}));support='upper-accommodation';start=ua;stop=ue
 be=start+bl;fw=2.0 if n<=64 else 2.5 if n<=112 else 3.0;fe=stop-.25;fa=max(be+.4,fe-fw-0.3)
 if fe-fa<fw:fw=fe-fa-.05
 nodes.extend([dict(id='bridge',on=support,role='bridge',span=[start,be],width=upw,height=h3,decals={'glazing':'bridge','roof':'cargo-grey','running_light':True}),dict(id='exhaust',on=support,role='funnel',span=[fa,fe],width=fw,height=3.0 if n<=64 else 3.8 if n<=96 else 4.0)])
 graph=dict(version=1,archetype='gen4-arklow-language',nodes=nodes);ps=build_parts(s,graph)
 bridge=next(p for p in ps if p['name']=='wheelhouse');bridge['box'][2:4]=[b*(.07 if n>=80 else .11),b*(.93 if n>=80 else .89)]
 # All cargo belongs to an independent envelope; no coaming or cover in ps.
 envelope=dict(start=ha,end=hb,panels=pan,split=bool(bulk and n>=96))
 return graph,ps,envelope

def equipment(s,recipe,ps):
 n=s['length_px'];bulk=recipe['family']=='bulker';b=s['beam']*SCALE
 envelope=recipe['cargo_envelope'];ha,hb,pan=(envelope[k] for k in ('start','end','panels'))
 if recipe.get('hatch_seed',0):
  pan=max(2,pan+random.Random(recipe['hatch_seed']).choice([-1,1]))
 bridge=next(p for p in ps if p['name']=='wheelhouse');start,be=bridge['box'][:2]
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];yc=b/2
 deck=lambda x:float(np.interp(x,xs,zs))
 width=lambda l,r:float(np.min(np.interp(np.r_[l,xs[(xs>l)&(xs<r)],r],xs,abs(rings[:,-1,1]-rings[:,0,1]))))
 groups=[(ha,hb,pan)]
 if envelope['split']:
  mid=ha+(hb-ha)*.47;gap=2.0 if n<128 else 2.6;groups=[(ha,mid-gap/2,pan//2),(mid+gap/2,hb,pan-pan//2)]
 hatch=[];ht={44:1.4,64:1.8,80:2.25,96:2.5,112:2.75,128:3.0}[n]+(.4 if bulk else 0);ct=.65 if n<=64 else .95
 for gi,(l,r,k) in enumerate(groups):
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

def compose(h,seed,index,strength,selection):
 n=h['length_px'];f=h['families'][0]
 spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text())
 # One arrangement is exactly the reviewed anchor. Mixed mode cycles three
 # bounded arrangements in seed-dependent order; never scales the frozen hull.
 variants=('anchor','extended','tall')
 arrangement=variants[(random.Random(f'{seed}:{f}:{n}').randrange(len(variants))+index)%len(variants)] if strength else 'anchor'
 graph,parts,envelope=massing(spec,n,f,arrangement)
 return dict(id=f'g4-{f}-{n}-{index:04d}',generation=4,family=f,length_px=n,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=2,gen4_cargo=True,architecture=arrangement,label='Arklow language / '+arrangement,architecture_family=f,house_graph=graph,preview_parts=parts,cargo_envelope=envelope,primitive_ids={'house':arrangement})
