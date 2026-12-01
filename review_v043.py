"""Native-pixel comparison and decal-only regression."""
from concurrent.futures import ProcessPoolExecutor
import copy,json
import numpy as np
from PIL import Image,ImageDraw
from composer import ROOT,HULLS,generate,hull_input
from render_variants import task,DIRS
from ui.sheets import write_layer_sheets
import inland_windows as iw
OUT=ROOT/'review/v043';OUT.mkdir(exist_ok=True)
def check(h):
 s,i=hull_input(h);n=h['length_px'];a=h['archetype'];r=generate(h['generation'],'barge',n,h['id'],1024,0);r.update(overlays=dict(hatches=True,gear=False,masts=False),deck_colour='warm');rs=[]
 for st in ['legacy',*iw.eligible(a,n)]:
  v=copy.deepcopy(r);v['id']=st
  if st=='legacy':v.pop('helm_window_style')
  else:v['helm_window_style']=st
  rs.append(v)
 d=OUT/h['id'];d.mkdir(exist_ok=True);res=task((s,i,rs,DIRS,str(d)));rows=[];m={}
 for v in rs:
  rec=[x for x in res['records'] if x['cls']==v['id']];assert len(rec)==8
  assert res['geometry'][v['id']+'/P-adaptive']==res['geometry']['legacy/P-adaptive']
  assert res['deck_equipment'][v['id']+'/P-adaptive']==res['deck_equipment']['legacy/P-adaptive']
  paths=write_layer_sheets(rec,d,d/v['id']);rows.append((v['id'],str(paths['composite'])));m[v['id']]={x['heading']:x for x in rec}
 arr=lambda p:np.asarray(Image.open(p))
 for st in m:
  if st=='legacy':continue
  changes=[]
  for heading in DIRS:
   old=m['legacy'][heading];new=m[st][heading];oldl=d/old['layer_dir'];newl=d/new['layer_dir'];x=arr(d/old['file']);y=arr(d/new['file']);assert np.array_equal(x!=0,y!=0)
   ids=arr(oldl/'components.png');assert np.array_equal(ids,arr(newl/'components.png'));part=next(j+1 for j,p in enumerate(res['geometry']['legacy/P-adaptive']) if p['name']=='wheelhouse');changed=x!=y;assert np.all(ids[changed]==part)
   for layer in ['hull','funnel','hatches','gear','masts','structure-mask']:
    assert np.array_equal(arr(oldl/(layer+'.png')),arr(newl/(layer+'.png'))),layer
   base=arr(newl/'base-no-funnel.png')
   for layer in ['funnel','hatches','gear','masts']:
    o=arr(newl/(layer+'.png'));base=np.where(o!=0,o,base)
   assert np.array_equal(base,y);changes.append(int(changed.sum()))
  assert sum(changes)>0,(h['id'],st)
 for j,st in enumerate(m):
  for other in list(m)[:j]:
   assert any(not np.array_equal(arr(d/m[st][heading]['file']),arr(d/m[other][heading]['file'])) for heading in DIRS),(h['id'],st,other)
 return h['id'],rows,len(rs)*8
if __name__=='__main__':
 hs=[h for h in HULLS if h.get('house_library')];assert len(hs)==18
 for h in HULLS:hull_input(h)
 for h in hs:
  for seed in range(12):
   a=h['archetype'];n=h['length_px'];ids=[]
   for k in range(6):
    r=generate(h['generation'],'barge',n,h['id'],seed,k);assert r==generate(h['generation'],'barge',n,h['id'],seed,k);style=r['helm_window_style'];assert style in iw.eligible(a,n);assert iw.reroll(a,n,seed,style)!=style;ids.append(style)
   assert len(set(ids))>=3
 with ProcessPoolExecutor(max_workers=4) as pool:results=list(pool.map(check,hs))
 for a in ('dutch','peniche','rhine','comparison'):
  rows=[(hid,st,p) for hid,rr,_ in results if ('-'+a+'-' in hid if a!='comparison' else ('dutch-g2-64-' in hid or 'rhine-g3-112-' in hid)) for st,p in rr];im=Image.new('RGB',(1060,len(rows)*109+20),'white');draw=ImageDraw.Draw(im)
  for j,(hid,st,p) in enumerate(rows):
   y=20+109*j;draw.text((4,y+16),hid.replace('barge-',''),fill='black');draw.text((4,y+32),st,fill='black');im.paste(Image.open(p).convert('RGB'),(160,y))
  im.save(OUT/(a+'-1x.png'))
 (OUT/'verification.json').write_text(json.dumps(results,indent=2));print('PASS',sum(x[2] for x in results),'heading renders; 1296 deterministic recipes; frozen hull checks',flush=True)
