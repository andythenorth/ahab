import copy,json,sys,importlib.util
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.render_variants import task,DIRS
P=Path(__file__).resolve().parent;OLD=P.parent/'collier_improvements'
sp=importlib.util.spec_from_file_location('previous_round',OLD/'round4.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
HEADINGS=['SW','S']
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);d=P/str(n);d.mkdir(exist_ok=True)
 orig=json.loads((OLD/'round4'/f'{n}-42'/'recipes.json').read_text())[0];q=copy.deepcopy(orig);q['id']='joined';q['foundation_join_study']=True;q['house_graph']['candidate']='joined';(d/'recipes.json').write_text(json.dumps([q],indent=2));task((s,idx,[q],HEADINGS,d/'native'))
 checks=[]
 for hd in HEADINGS:
  old=OLD/'round4'/f'{n}-42'/'native/layers/g2/P-adaptive'/f'adaptive-{n}-{hd}';new=d/'native/layers/g2/P-adaptive'/f'joined-{n}-{hd}';load=lambda p:np.asarray(Image.open(p));a=load(new/'hull.png');assert np.array_equal(a,load(old/'hull.png'))
  for k in ['house','funnel','hatches','gear','masts']:
   b=load(new/(k+'.png'));a=np.where(b,b,a)
  assert np.array_equal(a,load(d/'native/sprites/g2/P-adaptive'/f'joined-{n}-{hd}.png'))
  hint=load(new/'pixel-hints'/f'{hd}.png');assert np.array_equal(np.where(hint,hint,a),load(d/'native/sprites/g2/P-adaptive/pixel-hints'/f'joined-{n}-{hd}.png'))
  c0=load(old/'components.png');c1=load(new/'components.png');j=(c0==0)&(c1==1);checks.append(dict(size=n,heading=hd,contact_pixels=int(j.sum()),changed_house_pixels=int(np.sum(load(old/'house.png')!=load(new/'house.png')))))
 (d/'checks.json').write_text(json.dumps(checks,indent=2));print(n,checks,flush=True);return checks

def sheet(hd,detail):
 scale=6 if detail else 3;w=35 if detail else 142;hh=34 if detail else 50;left=25;top=10
 im=Image.new('RGB',((left+2*w)*scale,(top+3*hh)*scale),(211,218,222));dr=ImageDraw.Draw(im)
 for j,t in enumerate(('Round 4 control','Hull-matched join')):dr.text(((left+j*w)*scale+5,8),t,fill='black')
 for i,n in enumerate((96,112,128)):
  old=OLD/'round4'/f'{n}-42'/'native';new=P/str(n)/'native';comp=np.array(Image.open(old/'layers/g2/P-adaptive'/f'adaptive-{n}-{hd}'/'components.png'));yy,xx=np.where(np.isin(comp,[1,2,3]));cx=(xx.min()+xx.max())//2;cy=(yy.min()+yy.max())//2;dr.text((4,(top+i*hh+hh//2)*scale),f'{n}px',fill='black')
  for j,(root,tag) in enumerate(((old,'adaptive'),(new,'joined'))):
   a=Image.open(root/'sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA');a=a.crop((cx-w//2,cy-hh//2,cx-w//2+w,cy-hh//2+hh)) if detail else a.crop(a.getbbox());a=a.resize((a.width*scale,a.height*scale),Image.Resampling.NEAREST);im.paste(a,((left+j*w)*scale+(w*scale-a.width)//2,(top+i*hh)*scale+(hh*scale-a.height)//2),a)
 im.save(P/(f'{hd}-'+('detail-6x.png' if detail else '3x.png')))
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as ex: results=list(ex.map(run,(96,112,128)))
 (P/'checks.json').write_text(json.dumps(results,indent=2))
 for hd in HEADINGS:
  for detail in (False,True):sheet(hd,detail)
