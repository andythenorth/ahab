"""Native 1x barge and funnel regression."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw
from composer import ROOT,HULLS,FAMILIES,SIZES,compatible,generate,hull_input
from render_variants import task,design,DIRS,FUNNEL,CAP
from deck_gear import make
from ui.sheets import write_layer_sheets
OUT=ROOT/'review/v041';RAW=OUT/'raw';RAW.mkdir(parents=True,exist_ok=True)
def render_group(job):
 result=task(job);dest=Path(job[-1]);by=defaultdict(list)
 for rec in result['records']:by[rec['cls']].append(rec)
 for rid,recs in by.items():
  write_layer_sheets(recs,dest,dest/'rows'/rid)
  for rec in recs:
   a={k:np.asarray(Image.open(dest/rec['layer_dir']/(k+'.png'))) for k in ('base-no-funnel','funnel','base','hatches','gear','masts')}
   assert set(np.unique(a['funnel']))<=set([0,*FUNNEL.tolist(),*CAP.tolist()]);b=a['base-no-funnel'].copy()
   for k in ('funnel','hatches','gear','masts'):b=np.where(a[k]!=0,a[k],b)
   assert np.array_equal(b,np.asarray(Image.open(dest/rec['file'])))
 return len(result['records'])
def main():
 groups=defaultdict(list);reviews=defaultdict(list)
 def add(g,f,n,i,section):
  r=generate(g,f,n,'auto',4104,i);r.update(deck_colour='warm',overlays=dict(hatches=True,gear=True,masts=True,rigging=True));groups[r['hull_id']].append(r);reviews[section].append(r)
 for g in (2,3):
  for n in SIZES:
   for i in range(2):add(g,'barge',n,i,f'barge-g{g}')
 for g,f,n in [(2,'gcv',64),(2,'packet',112),(2,'trawler',80),(3,'gcv',128),(3,'packet',112),(3,'pax',112),(3,'bidi',96),(3,'roro',64),(3,'trawler',96),(3,'tanker',96)]:add(g,f,n,0,'funnel-and-mast')
 jobs=[]
 for hid,rs in groups.items():
  s,idx=hull_input(next(h for h in HULLS if h['id']==hid));dest=RAW/hid;dest.mkdir(exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
 with ProcessPoolExecutor(max_workers=6) as pool:counts=list(pool.map(render_group,jobs))
 for key,rs in reviews.items():
  im=Image.new('RGB',(1060,25+109*len(rs)),'white');d=ImageDraw.Draw(im);d.text((4,4),key+' / native 1x',fill='black')
  for i,r in enumerate(rs):
   y=25+i*109;d.text((4,y+12),f'G{r["generation"]} {r["family"]} {r["length_px"]} px',fill='black');d.text((4,y+28),f'Variant {r["ordinal"]+1}',fill='black');im.paste(Image.open(RAW/r['hull_id']/'rows'/r['id']/'composite.png').convert('RGB'),(160,y))
  im.save(OUT/(key+'-1x.png'))
 r=reviews['funnel-and-mast'][4];labels=('base-no-funnel','funnel','base','hatches','gear','masts','composite');im=Image.new('RGB',(1060,25+109*len(labels)),'white');d=ImageDraw.Draw(im);d.text((4,4),'Indexed overlay registration / native 1x',fill='black')
 for i,k in enumerate(labels):
  y=25+i*109;d.text((4,y+12),k,fill='black');src=Image.open(RAW/r['hull_id']/'rows'/r['id']/(k+'.png')).convert('RGBA');im.paste(src,(160,y),src)
 im.save(OUT/'layers-1x.png')
 count=checks=0
 for h in HULLS:
  for name,digest in h['sha256'].items():assert hashlib.sha256((ROOT/'vocabulary/hulls'/h['id']/name).read_bytes()).hexdigest()==digest;checks+=1
 for g in (2,3):
  for f in FAMILIES:
   for n in SIZES:
    if not compatible(g,f,n):continue
    for i in range(12):
     r=generate(g,f,n,'auto',4104,i);assert r==generate(g,f,n,'auto',4104,i);count+=1
     s=json.loads((ROOT/'vocabulary/hulls'/r['hull_id']/'spec.json').read_text());r['overlays']=dict(hatches=True,gear=True,masts=True,rigging=True);ps=design(s,r);spec=make(s,r,ps)
     for A,B,w,c in spec['mast_lines']:assert sum(abs(x-y)>1e-8 for x,y in zip(A,B))==1
     if f=='barge':
      assert r['direct_helm'] and r['upper'] is None and r['wing_height']==0
      assert {p['name'] for p in ps}=={'main-saloon','wheelhouse','funnel-2'}
      assert r['main'][3]<=2.7 and r['bridge'][2]<=3.1 and r['stacks'][0][3]<=3.5
 report=dict(vessels=sum(map(len,reviews.values())),heading_renders=sum(counts),deterministic_checks=count,unchanged_asset_files=checks,all_mast_members_axis_aligned=True,layer_reconstruction='exact');(OUT/'verification.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
if __name__=='__main__':main()
