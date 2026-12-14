import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from tools.study_generic_rail_joins import render
from src.composer import generate
from ui.__main__ import overlay_options
from concurrent.futures import ProcessPoolExecutor

def one(row):
 j,q,base_root,prod_root=row;g,f,n,i=q['case'];r=overlay_options(generate(g,f,n,'auto',19,i),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
 paths=render(r,prod_root/f'{j:02d}'/'prod','production');records=[]
 for hd,p in paths.items():
  base=base_root/f'{j:02d}'/'baseline'/p.relative_to(prod_root/f'{j:02d}'/'prod')
  trial=base_root/f'{j:02d}'/'coplanar'/p.relative_to(prod_root/f'{j:02d}'/'prod')
  with Image.open(p) as im, Image.open(trial) as t,Image.open(base) as b:
   a=np.array(im);x=np.array(b);y=np.array(t);assert np.array_equal(a,y);assert im.getpalette()==b.getpalette()==t.getpalette();assert np.array_equal(a!=0,x!=0);assert np.all(x[a!=x]==13)
   records.append(dict(case=q['case'],heading=hd,pixels=int((a!=x).sum()),sha256=hashlib.sha256(a.tobytes()).hexdigest()))
 return records
if __name__=='__main__':
 parser=argparse.ArgumentParser(description='Compare approved offline rail study against production')
 parser.add_argument('baseline',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--workers',type=int,default=3);a=parser.parse_args()
 base_root=a.baseline;prod_root=a.output;prod_root.mkdir(parents=True,exist_ok=True)
 s=json.loads((base_root/'scan.json').read_text());cases=[q for q in s['rows'] if q['contacts']];assert not s['errors'];print('cases',len(cases),flush=True)
 with ProcessPoolExecutor(a.workers) as pool:rows=sum(pool.map(one,[(j,q,base_root,prod_root) for j,q in enumerate(cases)]),[])
 print('matched',len(rows),'changed',sum(q['pixels']>0 for q in rows),'pixels',sum(q['pixels'] for q in rows));(prod_root/'results.json').write_text(json.dumps(rows,indent=2))
