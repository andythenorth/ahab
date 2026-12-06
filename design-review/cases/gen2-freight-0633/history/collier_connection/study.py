import copy,json,importlib.util
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.house_design import collier_g2 as C,collier_g2_decals as D
from src.house_design.passenger import graph_from_parts
from src.house_design.resolved import build_resolved_parts
from src.render_variants import task
P=Path(__file__).parent;F=P.parent/'ahab_collier_foundation/refinement'
spec=importlib.util.spec_from_file_location('foundation_ref',F/'study.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);d=P/str(n);d.mkdir(exist_ok=True);rs=[]
 r=next(r for r in json.loads((F/str(n)/'recipes.json').read_text()) if r['id']=='bulker-42-raised-lift')
 for tag,delta in [('prior',0),('joined',1.15),('raised',1.85)]:
  q=copy.deepcopy(r);ps=q['preview_parts'];f=next(p for p in ps if p['name']=='island-foundation');assert 'sweep' not in f;f['box'][5]+=delta
  for p in ps:
   if p['name'] in ('bridge-island','wheelhouse'):p['box'][4]+=delta;p['box'][5]+=delta
  q['id']=tag;q['house_graph']=graph_from_parts(q,ps,q['house_graph']['layout']);assert build_resolved_parts(q['house_graph'])==ps;C.check(s,q);assert len(C.holds(s,q))==len(C.holds(s,r));rs.append(q)
 (d/'recipes.json').write_text(json.dumps(rs,indent=2));task((s,idx,rs,['SW','S'],d/'native'));checks=[]
 for q in rs:
  for hd in ('SW','S'):
   path=d/'native/layers/g2/P-adaptive'/f'{q["id"]}-{n}-{hd}';load=lambda f:np.array(Image.open(path/f));a=load('hull.png');control=d/'native/layers/g2/P-adaptive'/f'prior-{n}-{hd}'
   for fn in ('hull','hatches','masts','gear','funnel'):assert np.array_equal(load(fn+'.png'),np.array(Image.open(control/(fn+'.png'))))
   for fn in ('house','funnel','hatches','gear','masts'):
    b=load(fn+'.png');a=np.where(b,b,a)
   assert np.array_equal(a,np.array(Image.open(d/'native/sprites/g2/P-adaptive'/f'{q["id"]}-{n}-{hd}.png')))
   yy,xx=np.where(load('components.png')==1);checks.append(dict(id=q['id'],heading=hd,foundation_pixels=len(yy),foundation_rows=len(set(yy))))
 (d/'checks.json').write_text(json.dumps(checks,indent=2));print('verified',n,checks,flush=True)
def sheets():
 for hd in ('SW','S'):
  rows=(96,112,128);tags=['prior','joined','raised'];labs=['Prior foundation','+1.15 rise','+1.85 rise'];w,h,left,top=145,52,50,20
  im=Image.new('RGB',(left+3*w,top+len(rows)*h),(211,218,222));dr=ImageDraw.Draw(im)
  for j,label in enumerate(labs):dr.text((left+j*w+5,5),label,fill='black')
  for i,n in enumerate(rows):
   dr.text((4,top+i*h+20),f'{n}px',fill='black')
   for j,tag in enumerate(tags):
    a=Image.open(P/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+j*w+(w-a.width)//2,top+i*h+(h-a.height)//2),a)
  im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST).save(P/f'{hd}-3x.png')
  w,h,left,top=32,32,15,6;im=Image.new('RGB',(left+3*w,top+len(rows)*h),(211,218,222))
  for i,n in enumerate(rows):
   p=P/str(n)/'native';cs=np.array(Image.open(p/'layers/g2/P-adaptive'/f'raised-{n}-{hd}'/'components.png'));yy,xx=np.where(np.isin(cs,[1,2,3]));cx=(xx.min()+xx.max())//2;cy=(yy.min()+yy.max())//2
   for j,tag in enumerate(tags):
    a=Image.open(p/'sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA');a=a.crop((cx-w//2,cy-h//2,cx-w//2+w,cy-h//2+h));im.paste(a,(left+j*w,top+i*h),a)
  im=im.resize((im.width*6,im.height*6),Image.Resampling.NEAREST);dr=ImageDraw.Draw(im)
  for j,label in enumerate(labs):dr.text(((left+j*w)*6+5,8),label,fill='black')
  for i,n in enumerate(rows):dr.text((4,(top+i*h)*6+30),f'{n}px',fill='black')
  im.save(P/f'{hd}-detail-6x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as ex:list(ex.map(run,(96,112,128)))
 sheets()
