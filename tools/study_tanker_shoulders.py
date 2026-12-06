"""Round 32: controlled N shoulder seating, with independent fore/straddle/aft stations."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv,json
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input,generate
from src.house_design import tanker_g2 as T
from src.house_design.passenger import graph_from_parts
from src.house_design.operations import top,bottom
from src.render_variants import task
OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-tanker/shoulders';SIZES=(64,80,96,112,128);HEADINGS=['SW','S','NE'];MODES=('fore','straddle','aft')
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);base=generate(2,'tanker',n,'auto',4,0)
 for seed in range(4,100):
  try:
   rs=[]
   for mode in MODES:
    r=T.candidate(s,h,f'{seed}:0','N','C','balanced',mode);e=r.pop('_edges');r.update({k:base[k] for k in ('ordinal','strength','hull_selection','variant','grammar_version','tanker_g2','freight_house','architecture_family')});r.update(id=mode,seed=seed,mast_study='bow');r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(support=e,**r['tanker_layout']));T.check(s,r);rs.append(r)
   break
  except (AssertionError,ValueError):continue
 else:raise RuntimeError(n)
 d=OUT/str(n);d.mkdir(parents=True,exist_ok=True);(d/'recipes.json').write_text(json.dumps(rs,indent=2));task((s,idx,rs,HEADINGS,d/'native'));rows=[]
 for r in rs:
  a,b=r['tanker_layout']['forward_span'];p=next(p for p in r['preview_parts'] if p['name']=='island-foundation');w=next(p for p in r['preview_parts'] if p['name']=='wheelhouse');rows.append(dict(length=n,mode=r['id'],seed=seed,bridge_center_pct=(a+b)/2/n*100,forward_overlap=(r['tanker_layout']['shoulder']-a)/(b-a),foundation_height=top(p)-bottom(p),wheelhouse_breadth=w['box'][3]-w['box'][2]))
 return rows
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=5) as ex:rows=[r for group in ex.map(run,SIZES) for r in group]
 with (OUT/'metrics.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 for hd in HEADINGS:
  for variant in ('hinted','mesh'):
   w,hh,left,top=147,62,48,23;im=Image.new('RGB',(left+w*3,top+hh*5),(168,169,164));dr=ImageDraw.Draw(im)
   for j,label in enumerate(('Foredeck-led','Straddled','Working-deck-led')):dr.text((left+j*w+8,5),label,fill='black')
   for i,n in enumerate(SIZES):
    dr.text((4,top+i*hh+18),f'{n}px',fill='black')
    for j,mode in enumerate(MODES):
     d=OUT/str(n)/'native';p=d/'sprites/g2/P-adaptive/pixel-hints'/f'{mode}-{n}-{hd}.png' if variant=='hinted' else d/'layers/g2/P-adaptive'/f'{mode}-{n}-{hd}'/'mesh-only.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-12-a.height)//2),a)
   im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'shoulders-{variant}-{hd}-2x.png')
 print('45 native renders',flush=True)
