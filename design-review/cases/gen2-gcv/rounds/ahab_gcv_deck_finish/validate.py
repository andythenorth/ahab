from pathlib import Path
import json, numpy as np
from PIL import Image
root=Path(__file__).resolve().parent;src=root/'inputs';results=[]
for n in (44,64,80,96,112,128):
 for seed,branch in ((42,'truncate'),):
  for h in ('SW','S'):
   ld=root/str(n)/'native/layers/g2/P-adaptive';sp=root/str(n)/'native/sprites/g2/P-adaptive';stem=f'gcv-decal-{seed}-control-{n}-{h}';ctrl=ld/stem
   old=src/str(n)/f'control-{h}.png'
   def pix(p):return np.array(Image.open(p))
   assert np.array_equal(pix(old),pix(sp/'pixel-hints'/(stem+'.png'))),(n,seed,h,'control')
   for style in (('control','doors-warm','doors-deck','bays-warm','bays-deck','gallery-warm','gallery-deck') if n>=112 else ('control','doors-warm','doors-deck','bays-warm','bays-deck')):
    stem=f'gcv-decal-{seed}-{style}-{n}-{h}';d=ld/stem
    base=pix(d/'base.png');cmp=base.copy()
    for layer in ('hatches','gear','masts'):
     a=pix(d/(layer+'.png'));assert (a!=0).any();assert np.array_equal(a,pix(ctrl/(layer+'.png')));cmp=np.where(a!=0,a,cmp)
    assert np.array_equal(cmp,pix(sp/(stem+'.png')))
    hints=pix(d/'pixel-hints'/(h+'.png'));assert np.array_equal(np.where(hints!=0,hints,cmp),pix(sp/'pixel-hints'/(stem+'.png')))
    for layer in ('hull.png','structure-mask.png','components.png','mesh-only.png','funnel.png'):assert np.array_equal(pix(d/layer),pix(ctrl/layer)),(n,seed,h,style,layer)
    delta=base!=pix(ctrl/'base.png');assert np.all(~delta|(pix(ctrl/'structure-mask.png')!=0))
    results.append(dict(n=n,seed=seed,heading=h,style=style,changed_surface_pixels=int(delta.sum())))
(root/'validation.json').write_text(json.dumps(results,indent=2));print(len(results),'passed')
