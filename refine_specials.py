"""Final review refinements to discrete component vocabulary (after expand_vocabulary)."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;vp=ROOT/'vocabulary';p=json.loads((vp/'primitives.json').read_text());g=json.loads((vp/'grammars.json').read_text())
# Simple removable cargo coaming; not a sculpted hold. Keep cargo deck clear and
# expose it as one component set for overpainting. All dimensions authored.
for l in (18,25,34,46,58,72,84,96):
 p.append(dict(id=f'special-barge-coaming-{l}',role='coaming',families=['barge'],status='experimental',length=l,width=.80,height=1.8 if l<46 else 2.2,chamfer=0,style='open cargo coaming',wall=1.5))
for gen in (2,3):
 for band,layouts in g[f'{gen}-barge'].items():
  l=dict(layouts[0]);l.update(name='aft house — open cargo coaming',coaming=True,min_size=64);layouts.append(l)
# Reference: Valberg-like substantial upperworks, twin bridge houses and a
# short central deckhouse; keep clear loading decks at either end.
l=dict(g['3-bidi']['80-128'][1]);l.update(name='large twin-bridge ferry — central upper deck',coverage=[.68,.80],third_tier=True,min_size=96);g['3-bidi']['80-128'].append(l)
(vp/'primitives.json').write_text(json.dumps(p,indent=2)+'\n');(vp/'grammars.json').write_text(json.dumps(g,indent=2)+'\n')
