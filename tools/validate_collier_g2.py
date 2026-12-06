"""Native collier seed and compositor validation. Run with PYTHONPATH=."""
import copy,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
import numpy as np
from src.composer import HULLS,hull_input,generate
from src.house_design.collier_g2 import check,holds
from src import deck_gear
from src.render_variants import task,DIRS
OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-collier/validation';SIZES=(44,64,80,96,112,128)
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);rows=[];rs=[]
 for seed in range(16):
  for ordinal in (0,1):
   r=generate(2,'bulker',n,'auto',seed,ordinal);check(s,r);assert r==generate(2,'bulker',n,'auto',seed,ordinal);a=deck_gear.make(s,r,r['preview_parts']);assert a['hatches'] and a['mast_lines'] and not a['gear_lines']
   for layer in ('hatches','masts','gear'):
    q=copy.deepcopy(r);q['overlays'][layer]=False;b=deck_gear.make(s,q,q['preview_parts']);keys={'hatches':['hatches'],'masts':['mast_lines'],'gear':['gear_lines','gear_solids']}[layer]
    for k in ('hatches','mast_lines','gear_lines','gear_solids'):assert b[k]==([] if k in keys else a[k])
   for name,keys in [('mast_seed',('hatches','gear_solids')),('hatch_seed',('mast_lines','gear_solids')),('gear_seed',('hatches','mast_lines'))]:
    q=copy.deepcopy(r);q[name]=7;b=deck_gear.make(s,q,q['preview_parts']);assert all(a[k]==b[k] for k in keys)
   rows.append(dict(seed=seed,ordinal=ordinal,branch=r['collier_layout']['branch'],plant=r['collier_layout']['plant'],retries=r['collier_retries'],bridge_depth=next(p['box'][1]-p['box'][0] for p in r['preview_parts'] if p['name']=='wheelhouse'),holds=len(holds(s,r))))
 for seed in (11,42,67):
  r=generate(2,'bulker',n,'auto',seed,0);r['id']=f'collier-{seed}';r['house_graph']['candidate']=r['id'];rs.append(r)
 d=OUT/str(n);d.mkdir(parents=True,exist_ok=True);(d/'recipes.json').write_text(json.dumps(rs,indent=2));(d/'seed-validation.json').write_text(json.dumps(rows,indent=2));print(n,'seed sweep',len(rows),'max retries',max(r['retries'] for r in rows),flush=True)
 result=task((s,idx,rs,DIRS,d/'native'));print(n,'renders',len(result['records']),flush=True)
 toggles=[]
 for layer in ('hatches','masts','gear'):
  r=copy.deepcopy(rs[1]);r['id']+='-no-'+layer;r['house_graph']['candidate']=r['id'];r['overlays'][layer]=False;toggles.append(r)
 (d/'toggle-recipes.json').write_text(json.dumps(toggles,indent=2));extra=task((s,idx,toggles,['SW','S'],d/'toggle-native'))
 for heading in ('SW','S'):
  for r in toggles:
   p=d/'toggle-native/layers/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}';base=d/'native/layers/g2/P-adaptive'/f'collier-42-{n}-{heading}';read=lambda path:np.array(Image.open(path));a=read(p/'hull.png')
   for layer in ('hull','house','funnel'):assert np.array_equal(read(p/(layer+'.png')),read(base/(layer+'.png')))
   assert not np.any(read(p/(r['id'].split('-no-')[-1]+'.png')))
   for layer in ('house','funnel','hatches','gear','masts'):
    b=read(p/(layer+'.png'));a=np.where(b!=0,b,a)
   final=read(d/'toggle-native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}.png');assert np.array_equal(a,final)
 for heading in DIRS:
  layers=d/'native/layers/g2/P-adaptive';base=layers/f'collier-42-{n}-{heading}';read=lambda path:np.array(Image.open(path))
  for r in rs:
   p=layers/f'{r["id"]}-{n}-{heading}';a=read(p/'hull.png');assert np.array_equal(a,read(base/'hull.png'))
   for fn in ('house','funnel','hatches','gear','masts'):
    b=read(p/(fn+'.png'));a=np.where(b!=0,b,a)
   final=read(d/'native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}.png');assert np.array_equal(a,final)
 return dict(size=n,recipes=len(rows),renders=len(result['records'])+len(extra['records']),max_retries=max(r['retries'] for r in rows))
def sheets():
 for heading in ('SW','S','NE'):
  ids=['collier-11','collier-42','collier-67'];w,hh,left,top=148,65,60,25;im=Image.new('RGB',(left+w*len(ids),top+hh*6),(213,220,224));dr=ImageDraw.Draw(im)
  for i,label in enumerate(('Seed 11','Seed 42','Seed 67')):dr.text((left+i*w+10,6),label,fill='black')
  for i,n in enumerate(SIZES):
   dr.text((6,top+i*hh+22),f'{n}px',fill='black')
   for j,r in enumerate(ids):
    p=OUT/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{r}-{n}-{heading}.png';a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());assert a.width<=w and a.height<=hh;im.paste(a,(left+j*w+(w-a.width)//2,top+i*hh+(hh-a.height)//2),a)
  im.save(OUT/f'massing-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'massing-{heading}-2x.png')
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=6) as ex:rows=list(ex.map(run,SIZES))
 (OUT/'results.json').write_text(json.dumps(rows,indent=2));sheets();print(rows,flush=True)
