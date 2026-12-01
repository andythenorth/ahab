"""Deterministic candidate renders across all three families and six lengths."""
import json,hashlib
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from PIL import Image,ImageDraw
from composer import *
import hovercraft as hc
OUT=ROOT/'review/v05';OUT.mkdir(parents=True,exist_ok=True)
def run(r):
 result=hc.render(r,list(hc.hb.HEAD),OUT/r['id']);return r,result
if __name__=='__main__':
 recipes=[]
 for f in hc.FAMILIES:
  for n in SIZES:
   for i in range(3):
    r=generate(3,f,n,'auto',1024,i);r['overlays']={'hatches':True,'gear':False,'masts':False};recipes.append(r)
 with ProcessPoolExecutor(max_workers=6) as pool:
  fs=[pool.submit(run,r) for r in recipes];out=[]
  for fut in as_completed(fs):
   r,result=fut.result();out.append((r,result));print(r['id'],r['label'],flush=True)
 for f in hc.FAMILIES:
  rows=sorted([p for p in out if p[0]['family']==f],key=lambda p:(p[0]['length_px'],p[0]['ordinal']));images=[Image.open(v['rows']['composite']).convert('RGB') for r,v in rows];im=Image.new('RGB',(max(x.width for x in images)+230,len(rows)*114+8),'white');draw=ImageDraw.Draw(im)
  for j,((r,v),img) in enumerate(zip(rows,images)):
   draw.text((5,j*114+18),f"{r['L']} px / {r['ordinal']+1} / {r['B']} beam",fill='black');draw.text((5,j*114+34),r['architecture'],fill='black');draw.text((5,j*114+49),r['primitive_ids']['cockpit']+' / '+r['primitive_ids']['propulsion'],fill='black');draw.text((5,j*114+64),r['window_style'],fill='black');im.paste(img,(230,j*114))
  im.save(OUT/(f+'-1x.png'))
 (OUT/'verification.json').write_text(json.dumps([{'recipe':r,'records':v['records']} for r,v in out],indent=2));print('PASS',len(out),flush=True)
