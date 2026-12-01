"""Render and validate v2 continuous-deck ferry families, all headings."""
from composer import *
from render_variants import task,design,DIRS,SCALE,hull_rings
from ui.sheets import write_sheet
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
import numpy as np, textwrap

def run(job):
 s,idx,rs,dirs,dest=job
 for r in rs:
  ps=design(s,r);rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];width=np.abs(rings[:,-1,1]-rings[:,0,1]);yc=s['beam']*SCALE/2
  for p in ps:
   if 'poly' not in p:continue
   poly=np.asarray(p['poly']);
   for a,b in zip(poly,np.roll(poly,-1,axis=0)):
    points=a+(b-a)*np.linspace(0,1,31)[:,None];assert np.all(np.abs(points[:,1]-yc)<=np.interp(points[:,0],xs,width)/2+.04),(r['id'],p['name'])
 result=task(job);by={}
 for rec in result['records']:by.setdefault(rec['cls'],{})[rec['heading']]=Path(dest)/rec['file']
 for rid,paths in by.items():write_sheet(paths,Path(dest)/'sheets'/(rid+'.png'))
 return len(result['records'])

def main():
 out=ROOT/'review'/'v022';out.mkdir(parents=True,exist_ok=True);jobs=[];allrs=[]
 for g in (2,3):
  for n in SIZES:
   h=next(x for x in HULLS if x['id']==f'coastal-g{g}-{n}-continuous-v2');s,idx=hull_input(h);rs=[]
   band='44-64' if n<=64 else '80-128';layouts=[l for l in GRAMMARS[f'{g}-pax'][band] if l.get('continuous_only') and l.get('min_size',44)<=n<=l.get('max_size',128)]
   for i,l in enumerate(layouts):
    rng=random.Random(f'review:{g}:{n}:{l["name"]}')
    for j in range(120):
     try:r=compose(g,'pax',n,rng,l,i,1);break
     except ValueError:continue
    else:raise ValueError((g,n,l['name']))
    r.update(id=f'g{g}-pax-{n}-v2-{i}',generation=g,family='pax',length_px=n,hull_id=h['id'],grammar_version=2);rs.append(r)
   rs.append(generate(g,'mail',n,'continuous',1024,0))
   allrs.extend(rs)
   dest=out/'raw'/h['id'];dest.mkdir(parents=True,exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
 with ProcessPoolExecutor(max_workers=6) as p:counts=list(p.map(run,jobs))
 (out/'recipes.json').write_text(json.dumps(allrs,indent=2));print('rendered',sum(counts), 'candidates',len(allrs),flush=True)
 for g in (2,3):
  im=Image.new('RGB',(750,6*80+25),'white');d=ImageDraw.Draw(im);d.text((4,4),'Gen %s: continuous v1 (left) / v2 (right)'%g,fill='black')
  for j,n in enumerate(SIZES):
   y=25+j*80;d.text((4,y+10),str(n)+' px',fill='black')
   for i,v in enumerate((1,2)):
    hid=f'coastal-g{g}-{n}-continuous-v{v}';root=ROOT/'vocabulary/hulls'/hid;fn=out/(hid+'.png');write_sheet({d:root/(d+'.png') for d in DIRS},fn);src=Image.open(fn).convert('RGB');x=90+i*325;im.paste(src.crop((630,10,758,58)),(x,y+8));im.paste(src.crop((500,10,613,76)),(x+140,y))
  im.save(out/f'gen{g}-hulls-1x.png')
  rows=[r for r in allrs if r['generation']==g];im=Image.new('RGB',(1190,109*len(rows)+24),'white');d=ImageDraw.Draw(im);d.text((5,5),f'Gen {g} — all eight headings, native resolution',fill='black')
  for j,r in enumerate(rows):
   y=24+j*109;d.text((5,y+5),str(r['length_px'])+' px',fill='black');d.multiline_text((5,y+22),'\n'.join(textwrap.wrap(r['architecture'].replace('—','-'),29)),fill='black');im.paste(Image.open(out/'raw'/r['hull_id']/'sheets'/(r['id']+'.png')).convert('RGB'),(285,y))
  im.save(out/f'gen{g}-vessels-1x.png')
if __name__=='__main__':main()
