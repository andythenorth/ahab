"""Special-family discrete components and layout choices for 0.3."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent; vp=ROOT/'vocabulary';p=json.loads((vp/'primitives.json').read_text());g=json.loads((vp/'grammars.json').read_text())
assert not any(x['id'].startswith('special-') for x in p)
def add(id,role,families,**kw):p.append(dict(id='special-'+id,role=role,status='experimental',families=families,**kw))
# Low inland house and wheelhouse; discrete native-pixel dimensions.
for L in (9,12,16,20,25,30):
 add(f'barge-house-{L}','main',['barge'],length=L,width=.84,height=3.2 if L<16 else 3.8,chamfer=.5,style='low inland cabin')
for L in (5,7,9):
 add(f'barge-bridge-{L}','bridge',['barge'],length=L,width=.76,wing_width=.83,height=3.2,wing_height=1.1,chamfer=.4,style='low wheelhouse')
for gen in (2,3):
 for d,h in ((2,3),(3,4)):
  add(f'barge-exhaust-g{gen}-{d}x{h}','funnel',['barge'],generation=gen,diameter=d,height=h,style='short motor exhaust')
# Trawler cabins taller than inland barges, but deliberately compact.
for L in (9,12,16,20,25,30):
 add(f'trawler-house-{L}','main',['trawler'],length=L,width=.83,height=4.5 if L<=16 else 5.0,chamfer=.55,style='fishing deckhouse')
for L in (5,7,9):
 add(f'trawler-bridge-{L}','bridge',['trawler'],length=L,width=.76,wing_width=.88,height=3.5 if L==5 else 4.0,wing_height=1.5,chamfer=.55,style='fishing wheelhouse')
# Vehicle deck is a physical roof plus side walls, open loading end(s).
for L in (18,25,34,46,58,72,84,96):
 add(f'vehicle-deck-{L}','main',['roro','bidi'],length=L,width=.92,height=6 if L<34 else 7 if L<72 else 8,chamfer=0,style='vehicle deck',construction='vehicle-passage')
# Symmetric passenger tiers may be placed under paired wheelhouses.
for L in (12,18,25,34,46,58,72):
 add(f'vehicle-saloon-{L}','upper',['roro','bidi'],length=L,width=.82,height=3.6 if L<25 else 4.3,chamfer=.65,style='passenger saloon')
# Trawler and barge primitives are not available to unrelated families.
def lay(name,center,coverage,tiers=(0,),bridge='front',stack='main',casing=False,vehicle=False,**kw):return dict(name=name,center=center,coverage=coverage,tiers=list(tiers),bridge=bridge,stack=stack,casing=casing,vehicle=vehicle,**kw)
# Gen 2 packet grammar: Amethyste's integrated central/semi-forward house, not a generic split tanker.
g['2-packet']['44-64'] += [lay('compact central cargo packet',.46,[.26,.38],(0,))]
g['2-packet']['80-128'] += [lay('Amethyste-style cargo liner',.40,[.22,.32],(0,1),stack_target=.45)]
# Gen 3 cargo liner: bridge forward, open cargo deck, separate aft machinery when room permits.
g['3-packet']['44-64'] += [lay('forward cargo house and aft machinery',.30,[.22,.29],(0,),stack='aft',casing=True,min_size=64)]
g['3-packet']['80-128'] += [lay('forward cargo liner, machinery aft',.29,[.16,.27],(0,1),stack='aft',casing=True),lay('extended forward cargo saloon, aft machinery',.33,[.24,.33],(0,1),stack='aft',casing=True)]
for gen in (2,3):
 g[f'{gen}-mail']={'inherits':['packet','pax'],'description':'Mail is a gameplay class; reuse cargo-packet and passenger architectures.'}
 g[f'{gen}-barge']={band:[lay('aft low inland wheelhouse',.79,[.20,.31] if band=='44-64' else [.13,.23],(0,)),lay('aft accommodation and helm',.82,[.19,.28] if band=='44-64' else [.14,.22],(0,),bridge='back')] for band in ('44-64','80-128')}
 g[f'{gen}-trawler']={band:[lay('steam side trawler — working deck forward' if gen==2 else 'motor side trawler — working deck forward',.66,[.25,.38] if band=='44-64' else [.21,.32],(0,)),lay('steam side trawler — central house' if gen==2 else 'compact central trawler',.49,[.28,.4] if band=='44-64' else [.22,.33],(0,1))] for band in ('44-64','80-128')}
 if gen==3:
  for band in ('44-64','80-128'):g[f'{gen}-trawler'][band]+=[lay('forward house — stern working trawler',.32,[.26,.37] if band=='44-64' else [.20,.31],(0,1))]
g['3-roro']={band:[lay('enclosed stern loader',.49,[.63,.79],(1,),vehicle='closed',vehicle_plan='single'),lay('shorter enclosed deck with aft loading area',.46,[.57,.72],(0,1),vehicle='closed',vehicle_plan='single'),lay('long vehicle ferry with forward bridge',.49,[.68,.84],(1,),vehicle='closed',vehicle_plan='single')] for band in ('44-64','80-128')}
g['3-bidi']={band:[lay('central bridge — through vehicle deck',.5,[.54,.73],(0,1),vehicle='closed',vehicle_plan='bidi',bridge_plan='central'),lay('paired end bridges — continuous saloon',.5,[.62,.80],(1,),vehicle='closed',vehicle_plan='bidi',bridge_plan='paired'),lay('central tower — open loading ends',.5,[.44,.63],(0,),vehicle='closed',vehicle_plan='bidi',bridge_plan='central')] for band in ('44-64','80-128')}
(vp/'primitives.json').write_text(json.dumps(p,indent=2)+'\n');(vp/'grammars.json').write_text(json.dumps(g,indent=2)+'\n');print(len(p),'primitives',len(g),'family/gen entries')
