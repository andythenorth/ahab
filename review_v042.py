"""Full eight-heading check of every new hull and both inland assemblies."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json, hashlib
from PIL import Image,ImageDraw
import numpy as np
from composer import ROOT,HULLS,SIZES,generate,hull_input
from render_variants import task,DIRS
from ui.sheets import write_layer_sheets
OUT=ROOT/'review/v042';OUT.mkdir(exist_ok=True)
def test(h):
 s,i=hull_input(h);rs=[generate(h['generation'],'barge',h['length_px'],h['id'],1024,k) for k in range(2)];assert len(set(r['architecture'] for r in rs))==2
 for r in rs:r.update(overlays=dict(hatches=True,gear=False,masts=False),deck_colour='warm')
 d=OUT/h['id'];d.mkdir(exist_ok=True);result=task((s,i,rs,DIRS,str(d)));out=[]
 for r in rs:
  rec=[v for v in result['records'] if v['cls']==r['id']];assert len(rec)==8;assert min(v['funnel_pixels'] for v in rec)>0;paths=write_layer_sheets(rec,d,d/r['architecture']);out.append((r['architecture'],str(paths['composite']),sum(v['hatch_pixels'] for v in rec)))
 return h['id'],out
if __name__=='__main__':
 hs=[h for h in HULLS if h.get('house_library')];assert len(hs)==18
 for h in HULLS:hull_input(h)
 for g in (2,3):
  for n in SIZES:
   for seed in (0,1,1024,123456):
    for k in range(8):
     r=generate(g,'barge',n,'auto',seed,k);assert r==generate(g,'barge',n,'auto',seed,k);assert r['hull_id'] in [h['id'] for h in hs];assert r['length_px']==n
 with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(test,hs))
 for a in ('dutch','peniche','rhine'):
  rr=[(hid,style,path) for hid,vs in rows if '-'+a+'-' in hid for style,path,_ in sorted(vs)];im=Image.new('RGB',(1060,109*len(rr)+25),'white');draw=ImageDraw.Draw(im);draw.text((5,5),a+' — native 1x / all headings / both houses',fill='black')
  for j,(hid,style,path) in enumerate(rr):
   y=j*109+25;draw.text((5,y+15),hid.replace('barge-',''),fill='black');draw.text((5,y+32),style,fill='black');im.paste(Image.open(path).convert('RGB'),(160,y))
  im.save(OUT/(a+'-1x.png'))
 (OUT/'verification.json').write_text(json.dumps(rows,indent=2));print('PASS: 384 deterministic recipes, 288 heading renders, all frozen hull checksums',flush=True)
