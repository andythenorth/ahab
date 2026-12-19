import sys,json,hashlib
from pathlib import Path
from src.composer import generate,compatible,FAMILIES,HULLS,hull_input
from ui.__main__ import overlay_options
from src.render_variants import task
from PIL import Image
import numpy as np
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
rows={}
for g in (2,3,4):
 for f in FAMILIES:
  if not compatible(g,f,80):continue
  r=generate(g,f,80,'auto',42,0,1)
  key=f'{g}-{f}';rows[key]=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
  if (g,f) not in [(2,'bulker'),(2,'mail'),(3,'ropax'),(3,'trawler'),(4,'deck-cargo'),(3,'gcv')]:continue
  r=overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
  dest=out/key;dest.mkdir(exist_ok=True)
  if r.get('fishing') or r.get('deck_cargo'):
   from src.vessels import fishing,deck_cargo
   (fishing if r.get('fishing') else deck_cargo).render(r,['N','NE','E','SE','S','SW','W','NW'],dest)
   for hd in ('E','SW'):
    p=dest/(hd+'-pixel-hinted.png')
    if not p.exists():p=dest/(hd+'-composite.png')
    with Image.open(p) as im:im.save(out/f'{key}-{hd}.png')
  else:
   spec,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
   res=task((spec,idx,[r],['E','SW'],str(dest)))
   for rec in res['records']:
    with Image.open(dest/rec.get('pixel_hint_applied',rec['file'])) as im:im.save(out/f'{key}-{rec["heading"]}.png')
  print(key,flush=True)
(out/'recipes.json').write_text(json.dumps(rows,indent=2))
