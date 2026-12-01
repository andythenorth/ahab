"""Reproducible all-heading review of special families and shared packet/pax/mail assets."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from composer import ROOT,HULLS,FAMILIES,SIZES,generate,compatible,hull_input
from render_variants import task,DIRS
from ui.sheets import write_sheet
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from collections import defaultdict
import json,textwrap

def run(job):
 result=task(job);dest=Path(job[-1]);by=defaultdict(dict)
 for rec in result['records']:by[rec['cls']][rec['heading']]=dest/rec['file']
 for rid,paths in by.items():write_sheet(paths,dest/'sheets'/(rid+'.png'))
 return len(result['records'])

def candidates(g,f,n,choice,count):
 rs=[];seen=set()
 for i in range(40):
  r=generate(g,f,n,choice,1030,i)
  key=r['architecture']
  if key not in seen:
   rs.append(r);seen.add(key)
  if len(rs)>=count:break
 # If only one feasible architecture exists, retain a different component assembly.
 for i in range(40,50):
  if len(rs)>=count:break
  rs.append(generate(g,f,n,choice,1030,i))
 return rs

def main():
 out=ROOT/'review/v03';raw=out/'raw';
 import shutil
 if raw.exists():shutil.rmtree(raw)
 raw.mkdir(exist_ok=True);groups=defaultdict(list);byfamily=defaultdict(list)
 def add(r,review):
  # A recipe may be rendered in separate review cases even if its source ordinal matches.
  r['id']=f'{r["id"]}-{review}';groups[r['hull_id']].append(r);byfamily[review].append(r)
 for g,f in [(3,'roro'),(3,'bidi'),(2,'barge'),(3,'barge'),(2,'trawler'),(3,'trawler')]:
  for n in SIZES:
   if not compatible(g,f,n):continue
   for r in candidates(g,f,n,'auto',4 if f=='bidi' and n>=96 else 3 if f in ('roro','bidi') or (g==3 and f=='trawler') or (f=='barge' and n>=64) else 2):add(r,f'{f}-g{g}')
 for g in (2,3):
  for n in SIZES:
   # Use the same fixed hull for each role: the repainting comparison is meaningful.
   choice=f'coastal-g{g}-{n}-v1'
   for f in ('packet','mail','pax'):
    r=generate(g,f,n,choice,1030,0)
    add(r,f'shared-g{g}')
   for source in ('packet','pax'):
    for i in range(40):
     r=generate(g,'mail',n,'continuous',1030,i)
     if r['architecture_family']==source:break
    assert r['architecture_family']==source
    add(r,f'mail-g{g}')
 jobs=[]
 for hid,rs in groups.items():
  s,idx=hull_input(next(h for h in HULLS if h['id']==hid));dest=raw/hid;dest.mkdir(exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
 (out/'recipes.json').write_text(json.dumps([r for rs in byfamily.values() for r in rs],indent=2)+'\n')
 with ProcessPoolExecutor(max_workers=5) as pool:counts=list(pool.map(run,jobs))
 for fam,rs in byfamily.items():
  # All pixels in original scale. No resizing or post-processing.
  im=Image.new('RGB',(1165,109*len(rs)+24),'white');d=ImageDraw.Draw(im);d.text((4,4),fam+' — all eight headings, native 1x',fill='black')
  for j,r in enumerate(rs):
   y=24+j*109;d.text((5,y+5),f'{r["length_px"]} px / {r["family"]}',fill='black');d.multiline_text((5,y+22),'\n'.join(textwrap.wrap(r['architecture'].replace('—','-'),28)),fill='black');d.text((5,y+83),r['architecture_family']+' grammar',fill='black')
   with Image.open(raw/r['hull_id']/'sheets'/(r['id']+'.png')) as src:im.paste(src.convert('RGB'),(255,y))
  im.save(out/(fam+'-1x.png'))
 # Hull-only sheets per specialist family/generation, all native cells.
 for g,f in [(3,'roro'),(3,'bidi'),(2,'barge'),(3,'barge'),(2,'trawler'),(3,'trawler')]:
  hs=[h for h in HULLS if h['generation']==g and h['id'].startswith(f+'-')];hs.sort(key=lambda h:h['length_px']);im=Image.new('RGB',(1060,109*len(hs)+24),'white');d=ImageDraw.Draw(im);d.text((5,5),f'{f} Gen {g} — trial hulls only',fill='black')
  for j,h in enumerate(hs):
   y=24+j*109;d.text((5,y+5),h['id'],fill='black');im.paste(Image.open(out/'hulls'/(h['id']+'.png')).convert('RGB'),(155,y))
  im.save(out/(f'{f}-g{g}-hulls-1x.png'))
 print('REVIEW',sum(counts),'heading renders',sum(len(rs) for rs in byfamily.values()),'vessels',flush=True)
if __name__=='__main__':main()
