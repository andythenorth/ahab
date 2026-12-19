import sys,json,traceback,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.render_variants import task
from ui.__main__ import overlay_options
import numpy as np
def run(case,out):
 g,f,n,i=case;key=f'{g}-{f}-{n}-{i}';dest=out/key;dest.mkdir(exist_ok=True)
 result=dict(case=key)
 try:
  r=overlay_options(generate(g,f,n,'auto',19,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
  if r.get('hover') or r.get('fishing') or r.get('deck_cargo'):
   from src.vessels import hovercraft,fishing,deck_cargo
   mod=hovercraft if r.get('hover') else fishing if r.get('fishing') else deck_cargo
   mod.render(r,['N','NE','E','SE','S','SW','W','NW'],dest)
   files={hd:dest/(hd+'-pixel-hinted.png') for hd in ('N','NE','E','SE','S','SW','W','NW')}
   files={hd:p if p.exists() else dest/(hd+'-composite.png') for hd,p in files.items()}
  else:
   spec,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
   res=task((spec,idx,[r],['N','NE','E','SE','S','SW','W','NW'],str(dest)))
   files={rec['heading']:dest/rec.get('pixel_hint_applied',rec['file']) for rec in res['records']}
  for hd,p in files.items():
   with Image.open(p) as im:im.save(out/f'{key}-{hd}.png')
  result['ok']=True
 except Exception as e:result['error']=repr(e); result['traceback']=traceback.format_exc()
 return result
if __name__=='__main__':
 out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
 groups={}
 for h in HULLS:
  for f in h['families']:groups.setdefault((h['generation'],f),set()).add(h['length_px'])
 cases=[(*k,min(v,key=lambda n:abs(n-80)),0) for k,v in sorted(groups.items())]
 cases += [(3,'ropax',n,i) for n in (80,96,112,128) for i in (1,2)]
 results=[]
 with ProcessPoolExecutor(max_workers=4) as pool:
  for fut in as_completed([pool.submit(run,c,out) for c in cases]):
   r=fut.result();results.append(r); print(r['case'],r.get('ok',r.get('error')),flush=True);(out/'renders.json').write_text(json.dumps(results,indent=2))
