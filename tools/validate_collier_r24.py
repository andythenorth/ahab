"""Native R24 reference regeneration and exhaustive 112-E mast/casing review."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import hashlib,json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from src.composer import HULLS,generate,hull_input
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.collier_r23 import FROZEN_MODES
from src.house_design.collier_g2 import check
from src.house_design.operations import footprint
from src.house_design.resolved import build_resolved_parts
from src.render_variants import task,DIRS
from src import deck_gear
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('runs/collier-r24')
def job(h):
 n=h['length_px'];lab=h['collier_layout_variant'];s,idx=hull_input(h);d=OUT/f'{n}-{lab}';d.mkdir(parents=True,exist_ok=True)
 base=generate(2,'bulker',n,h['id'],0,0,0);base['id']='reference';base['house_graph']['candidate']='reference';seen={};total=len(r20_arrangements(n,lab))*len(FROZEN_MODES[n])
 for i in range(1000):
  r=generate(2,'bulker',n,h['id'],i//40,i%40,1);key=(r['reviewed_arrangement'],r['r23_mode'])
  if key in seen:continue
  assert check(s,r);assert build_resolved_parts(r['house_graph'])==r['preview_parts'];deck_gear.make(s,r,r['preview_parts']);seen[key]=r
  if n==112 and lab=='E':
   by={p['name']:p for p in r['preview_parts']};c=by['boiler-casing'];assert abs(c['box'][0]-by['aft-machinery']['box'][0]-1.1)<1e-8
   assert all(footprint(c).intersection(footprint(by[k])).area<1e-8 for k in ('aft-rail-port-0','aft-rail-starboard-0'))
  if len(seen)==total:break
 assert len(seen)==total,(n,lab,len(seen),total)
 rs=[base];labels={}
 if n==112 and lab=='E':
  for i,(key,r) in enumerate(sorted(seen.items())):
   r['id']=f'case-{i:02d}';r['house_graph']['candidate']=r['id'];labels[r['id']]=' / '.join(key);rs.append(r)
 res=task((s,idx,rs,DIRS,d));refs=[];rows=[]
 for rec in res['records']:
  p=d/rec['pixel_hint_applied'];im=Image.open(p)
  if rec['cls']=='reference':refs.append(dict(hull=h['id'],heading=rec['heading'],sha256=hashlib.sha256(im.tobytes()).hexdigest()))
  else:rows.append((labels[rec['cls']],rec['heading'],str(p)))
 print(n,lab,len(seen),len(res['records']),flush=True)
 return refs,rows,len(seen)
def main():
 with ProcessPoolExecutor(max_workers=4) as ex: results=list(ex.map(job,[h for h in HULLS if h.get('collier_layout_variant')]))
 refs=[r for rr,_,_ in results for r in rr];rows=[r for _,rr,_ in results for r in rr];print('TOTAL',sum(c for _,_,c in results),len(refs)+len(rows),flush=True)
 (OUT/'reference.json').write_text(json.dumps(refs,indent=2)+'\n');labels=sorted(set(r[0] for r in rows));heads=['SW','E','NE','N'];cells={}
 for name,head,p in rows:
  a=Image.open(p).convert('RGBA');cells[name,head]=a.crop(a.getbbox())
 cw=max(a.width for a in cells.values())+8;ch=max(cells[k,h].height for k in labels for h in heads)+5;left=225;im=Image.new('RGB',(left+cw*len(heads),20+ch*len(labels)),(205,211,214));d=ImageDraw.Draw(im)
 for j,head in enumerate(heads):d.text((left+j*cw,4),head,fill='black')
 for i,k in enumerate(labels):
  y=20+i*ch;d.text((4,y+3),k,fill='black')
  for j,head in enumerate(heads):
   a=cells[k,head];im.paste(a,(left+j*cw+(cw-a.width)//2,y+ch-a.height-2),a)
 im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST).save(OUT/'R24-112-E-all-3x.png')
if __name__=='__main__':main()
