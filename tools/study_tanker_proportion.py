"""Matched native-render studies for collier-derived tanker houses."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json,csv
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input,generate
from src.house_design import tanker_g2 as T
from src.house_design.passenger import graph_from_parts
from src.house_design.operations import top,bottom
from src.render_variants import task
SIZES=(44,64,80,96,112,128);HEADINGS=['SW','S','NE'];OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-tanker/proportion'
def adopt(s,h,seed,branch,stern,mode,id):
 base=generate(2,'tanker',s['length_px'],'auto',seed,0);r=T.candidate(s,h,f'{seed}:0',branch,stern,mode,'round30');edges=r.pop('_edges');r.update({k:base[k] for k in ('seed','ordinal','strength','hull_selection','variant','grammar_version','tanker_g2','freight_house','architecture_family')});r['id']=id;r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(support=edges,**r['tanker_layout']));T.check(s,r);return r

def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);rs=[];rows=[]
 if n==44:
  for j,seed in enumerate((4,15,42)):
   r=adopt(s,h,seed,None,None,None,f'gcv-{j}');r['mast_study']='bow' if j!=1 else 'none';rs.append(r)
 else:
  combos=[('N','A'),('J','C')] if n>96 else [('N','B'),('Q' if n!=80 else 'J','C')]
  for j,(branch,stern) in enumerate(combos):
   for seed in range(4+j*12,100):
    try:group=[adopt(s,h,seed,branch,stern,mode,f'{j}-{mode}') for mode in ('grounded','balanced','long')];break
    except (ValueError,AssertionError):continue
   else:raise RuntimeError((n,branch,stern))
   for r in group:r['mast_study']='none';rs.append(r)
  r=rs[1 if n in (64,96,128) else 4]
  for mode in ('none','bow','deck','bridge','pair'):
   q=deepcopy(r);q['id']='mast-'+mode;q['house_graph']['candidate']=q['id'];q['mast_study']=mode;rs.append(q)
 for r in rs:
  eq=T.equipment(s,r,r['preview_parts']);w=next(p for p in r['preview_parts'] if p['name']=='wheelhouse');a,b=r['tanker_layout']['forward_span'];c,d=r['tanker_layout']['aft_span'];rows.append(dict(size=n,id=r['id'],architecture=r['architecture'],seed=r['seed'],bridge_center=r['tanker_layout']['bridge_fraction'],wheelhouse_ratio=(w['box'][1]-w['box'][0])/(top(w)-bottom(w)),aft_forward_ratio=(d-c)/(b-a) if b>a else None,clear_deck_pct=(c-b)/n*100,masts=len(eq['mast_lines'])))
 d=OUT/str(n);d.mkdir(parents=True,exist_ok=True);(d/'recipes.json').write_text(json.dumps(rs,indent=2));result=task((s,idx,rs,HEADINGS,d/'native'));return rows,len(result['records'])
def sheets():
 for hd in HEADINGS:
  for mode in ('hinted','mesh'):
   for kind,ids,labels in [('massing',[f'{j}-{m}' for j in range(2) for m in ('grounded','balanced','long')],['Grounded','Balanced','Long']*2),('masts',['mast-'+m for m in ('none','bow','deck','bridge','pair')],['None','Bow','Deck','Bridge','Pair'])]:
    w,hh,left,top=147,62,48,23;im=Image.new('RGB',(left+w*len(ids),top+hh*6),(168,169,164));dr=ImageDraw.Draw(im)
    for i,label in enumerate(labels):dr.text((left+i*w+8,5),label,fill='black')
    for i,n in enumerate(SIZES):
     rs={r['id']:r for r in json.loads((OUT/str(n)/'recipes.json').read_text())};dr.text((4,top+i*hh+18),f'{n}px',fill='black')
     use=list(rs) if n==44 and kind=='massing' else (ids if n!=44 else ['gcv-1','gcv-0','gcv-2'])
     for j,r in enumerate(use):
      dest=OUT/str(n)/'native';p=dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r}-{n}-{hd}.png' if mode=='hinted' else dest/'layers/g2/P-adaptive'/f'{r}-{n}-{hd}'/'mesh-only.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-12-a.height)//2),a);dr.text((left+j*w+8,top+(i+1)*hh-13),f'{rs[r]["architecture"]} / {rs[r]["seed"]}'+(f' / {rs[r].get("mast_study","")}' if n==44 else ''),fill='black')
    im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'{kind}-{mode}-{hd}-2x.png')
def profiles():
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 fig,axes=plt.subplots(6,2,figsize=(13,12),sharex=True)
 for i,n in enumerate(SIZES):
  h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,_=hull_input(h);x,z,_=T.C.profile(s);rs={r['id']:r for r in json.loads((OUT/str(n)/'recipes.json').read_text())}
  for j,ax in enumerate(axes[i]):
   r=rs[f'{j}-balanced'] if n!=44 else rs[f'gcv-{j}'];ax.fill_between(x/n*100,0,z/n*100,color='#b0b3b4');ax.plot(x/n*100,z/n*100,color='#52575b',lw=.9)
   for p in r['preview_parts']:
    if 'box' in p:a,b,_,_,lo,hi=p['box'];col='#7d9caa' if p['name']=='wheelhouse' else '#d4b786' if p['name']=='island-foundation' else '#d7d7d7';ax.add_patch(plt.Rectangle((a/n*100,lo/n*100),(b-a)/n*100,(hi-lo)/n*100,color=col,ec='#555555',lw=.8))
    else:a,_,lo,rad,hh=p['cylinder'];ax.add_patch(plt.Rectangle(((a-rad)/n*100,lo/n*100),2*rad/n*100,hh/n*100,color='#9a6e44',ec='#555555',lw=.8))
   for x0 in (33.333,38.2,61.8,66.667):ax.axvline(x0,color='#bbb',ls=':',lw=.75)
   ax.set_title(f'{n}px  {r["architecture"]} / seed {r["seed"]}',loc='left',fontsize=9);ax.set_ylim(0,max(top(p) for p in r['preview_parts'])/n*100+2);ax.set_xlim(0,100);ax.set_ylabel('% LOA');ax.grid(axis='y',alpha=.2)
 for ax in axes[-1]:ax.set_xlabel('Longitudinal station (% LOA from bow)')
 fig.suptitle('Balanced tanker side elevations — hull deck and house envelopes',fontsize=13);fig.tight_layout();fig.savefig(OUT/'profiles.png',dpi=135);plt.close(fig)
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=6) as ex:results=list(ex.map(run,SIZES))
 rows=[r for a,b in results for r in a];print('native renders',sum(b for a,b in results),flush=True)
 with (OUT/'metrics.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 sheets();profiles()
