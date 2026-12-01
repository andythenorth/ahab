"""Targeted native-resolution regression and visual review, 0.4."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,random,hashlib,copy
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
import numpy as np
from composer import ROOT,HULLS,FAMILIES,SIZES,generate,compatible,hull_input
from render_variants import task,DIRS,design
from ui.sheets import write_layer_sheets,write_sheet
OUT=ROOT/'review/v04';OUT.mkdir(exist_ok=True)
BASE=OUT/'v03-hull-manifest.json'

def run(job):
 result=task(job);dest=Path(job[-1]);by=defaultdict(list)
 for rec in result['records']:by[rec['cls']].append(rec)
 for rid,recs in by.items():
  if 'layer_dir' in recs[0]:
   write_layer_sheets(recs,dest,dest/'rows'/rid)
   for rec in recs:
    a={k:np.asarray(Image.open(dest/rec['layer_dir']/(k+'.png'))) for k in ('base','hatches','gear','masts','hull','house','funnel')};b=a['hull'].copy()
    for k in ('house','funnel'):b=np.where(a[k]!=0,a[k],b)
    assert np.array_equal(b,a['base'])
    for k in ('hatches','gear','masts'):b=np.where(a[k]!=0,a[k],b)
    assert np.array_equal(b,np.asarray(Image.open(dest/rec['file'])))
  else:write_sheet({r['heading']:dest/r['file'] for r in recs},dest/'rows'/rid/'composite.png')
 return result

def main():
 groups=defaultdict(list);reviews=defaultdict(list);raw=OUT/'raw';raw.mkdir(exist_ok=True)
 def add(g,f,n,section,i=0,choice='auto',warm=True,**kw):
  r=generate(g,f,n,choice,4104,i);r.update(id=f'{r["id"]}-{section}-{len(reviews[section])}',deck_colour='warm' if warm else 'grey',overlays=dict(hatches=True,gear=True,masts=False,rigging=False));r.update(kw);groups[r['hull_id']].append(r);reviews[section].append(r);return r
 for g in (2,3):
  for n in SIZES:add(g,'barge',n,'barge-g'+str(g),0)
 for g,f in [(2,'pax'),(3,'pax'),(3,'roro'),(3,'bidi')]:
  for n in (44,64):
   for i in range(3):add(g,f,n,'small-ferries',i,overlays=dict(hatches=False,gear=False,masts=False,rigging=False))
 for g,f,n in [(2,'gcv',44),(2,'packet',64),(2,'bulker',96),(2,'packet',112),(3,'packet',80),(3,'packet',112),(3,'gcv',128),(3,'barge',96),(2,'trawler',64),(3,'trawler',80),(3,'trawler',96),(3,'pax',96),(2,'mail',80)]:
  add(g,f,n,'equipment',0,overlays=dict(hatches=True,gear=True,masts=True,rigging=n>=80))
 for g,f,n,kind in [(2,'packet',112,'derrick'),(3,'packet',112,'posts'),(3,'packet',112,'pallet-boom'),(3,'gcv',112,'crane'),(3,'trawler',80,'trawl-boom'),(2,'trawler',96,'gallows')]:add(g,f,n,'equipment-primitives',0,gear_style_override=kind)
 for warm in (False,True):add(3,'packet',112,'deck-colour',0,warm=warm,gear_style_override='posts')
 jobs=[]
 for hid,rs in groups.items():
  s,idx=hull_input(next(h for h in HULLS if h['id']==hid));dest=raw/hid;dest.mkdir(exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
 (OUT/'recipes.json').write_text(json.dumps([r for rs in reviews.values() for r in rs],indent=2))
 with ProcessPoolExecutor(max_workers=6) as pool:results=list(pool.map(run,jobs))
 records=[r for v in results for r in v['records']];metrics={k:sum(r.get(k,0) for r in records) for k in ('hatch_pixels','gear_pixels','mast_pixels')}
 for label,rs in reviews.items():
  layers=('base','hatches','gear','masts','composite') if label=='equipment-primitives' else ('composite',)
  im=Image.new('RGB',(1085,24+109*len(rs)*len(layers)),'white');d=ImageDraw.Draw(im);d.text((4,4),label+' / native 1x',fill='black')
  for i,r in enumerate(rs):
   for j,k in enumerate(layers):
    y=24+(i*len(layers)+j)*109;d.text((5,y+5),f'G{r["generation"]} {r["family"]} {r["length_px"]}px',fill='black');d.text((5,y+20),r.get('gear_style_override',r['architecture'])[:24],fill='black');d.text((5,y+34),k+' / '+r['deck_colour'],fill='black');p=raw/r['hull_id']/'rows'/r['id']/(k+'.png');src=Image.open(p).convert('RGBA');im.paste(src,(185,y),src)
  im.save(OUT/(label+'-1x.png'))
 print('Rendered',len(records),'headings across',sum(map(len,reviews.values())),'vessels',metrics,flush=True)
 # All prior mesh files and assets remain byte-identical.
 old=json.loads(BASE.read_text());checks=0
 for h in old:
  for name,sha in h['sha256'].items():assert hashlib.sha256((ROOT/'vocabulary/hulls'/h['id']/name).read_bytes()).hexdigest()==sha;checks+=1
 # Determinism over complete eligible matrix. No need to trace all these.
 count=0;heights=[]
 for g in (2,3):
  for f in FAMILIES:
   for n in SIZES:
    if not compatible(g,f,n):continue
    for i in range(12):
     r=generate(g,f,n,'auto',4104,i);assert r==generate(g,f,n,'auto',4104,i);count+=1
     if n<=64 and (f in ('pax','roro','bidi') or r['architecture_family']=='pax'):
      s=json.loads((ROOT/'vocabulary/hulls'/r['hull_id']/'spec.json').read_text());ps=design(s,r);roof=max(p['box'][-1] for p in ps if 'box' in p);heights.append([g,f,n,i,round(roof-s['deck_z']*64,2)])
 report=dict(heading_renders=len(records),vessels=sum(map(len,reviews.values())),deterministic_checks=count,unchanged_asset_files=checks,overlay_pixels=metrics,small_ferry_heights=heights);(OUT/'verification.json').write_text(json.dumps(report,indent=2));print('Verified',count,'deterministic recipes,',checks,'asset files',flush=True)
if __name__=='__main__':main()
