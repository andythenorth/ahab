from pathlib import Path
import numpy as np,json
from PIL import Image
root=Path(__file__).parent
out=[]
for n in (44,64,80,96,112,128):
 p=root/str(n);r=json.loads((p/'recipes.json').read_text());assert r[2]['study_equipment']==r[4]['study_equipment'] and r[2]['preview_parts']==r[4]['preview_parts'];
 for h in ('SW','S'):
  def read(dir,name):return np.asarray(Image.open(dir/name))
  hull=None
  for k in ('11','23','42','67','42-no-hatch'):
   stem=f'gcv-seed-{k}-{n}-{h}';ld=p/'native/layers/g2/P-adaptive'/stem;sp=p/'native/sprites/g2/P-adaptive';layers=[read(ld,q+'.png') for q in ('base','hatches','gear','masts')];com=layers[0].copy()
   for l in layers[1:]:com=np.where(l!=0,l,com)
   assert np.array_equal(com,read(sp,stem+'.png'));overlay=read(ld/'pixel-hints',h+'.png');assert np.array_equal(np.where(overlay!=0,overlay,com),read(sp/'pixel-hints',stem+'.png'))
   assert (layers[1]!=0).any()==(k!='42-no-hatch');current=read(ld,'hull.png');assert hull is None or np.array_equal(hull,current);hull=current
   out.append(dict(size=n,heading=h,seed=k,compositor_exact=True,hatch_pixels=int(np.count_nonzero(layers[1])),mast_pixels=int(np.count_nonzero(layers[3])),same_base_hull=True))
(root/'validation.json').write_text(json.dumps(out,indent=2));print(len(out),'checks passed')
