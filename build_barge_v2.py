"""Offline curated hull vocabulary: horizontal plan contours at native-pixel heights."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from concurrent.futures import ProcessPoolExecutor
import json,hashlib,copy
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from src.ahab import ship_faces,SCALE
from src.ahab_core import compile_faces
from src.experiment import render_candidates
from ui.sheets import write_sheet
ROOT=Path(__file__).resolve().parent; HR=ROOT/'vocabulary/hulls'

def build(old):
 src=HR/old['id'];s=json.loads((src/'spec.json').read_text());n=s['length_px'];g=s['generation'];B=s['beam']*SCALE;h=B/2;d=s['draft']*SCALE;z=s['deck_z']*SCALE
 if g==2:
  fore=[(0,.24),(.08,.48),(.23,.74),(.44,.94),(.65,1)];aft=[(.57,1),(.36,.96),(.17,.83),(.05,.63),(0,.47)]
 else:
  fore=[(0,.43),(.08,.64),(.20,.86),(.39,.98),(.54,1)];aft=[(.40,1),(.24,.99),(.12,.94),(.04,.82),(0,.72)]
 top=[(x*B,w*h) for x,w in fore]+[(n-x*B,w*h) for x,w in aft]
 layers=[]
 for zz,front,back,width in [(0,min(4,B*.24),min(3,B*.18),.84),(.85,min(2.3,B*.15),min(1.8,B*.11),.96),(min(1.8,d*.72),.4,.3,1),(d,0,0,1),(z,0,0,1)]:
  layers.append({'z':round(zz,4),'half_outline':[[round(front+x*(n-front-back)/n,5),round(w*width,5)] for x,w in top]})
 hid=old['id'].replace('-v1','-v2');s.update(name=hid,horizontal_contours=layers,reference='0.4 horizontal plan-contour loft; flat keel, bilge bevel, vertical topsides',bow_rake_ratio=0,stern_overhang_ratio=0)
 dest=HR/hid;dest.mkdir(exist_ok=True);(dest/'spec.json').write_text(json.dumps(s,indent=2)+'\n');m=compile_faces(ship_faces(s));np.savez_compressed(dest/'mesh.npz',vertices=m.vertices,normals=m.normals,materials=m.materials,component_ids=m.component_ids)
 idx=json.loads((src/'headings.json').read_text());paths={}
 for r in idx['sprites']:
  direction=r['heading'];im=render_candidates(s,direction,r['scale'])['H-bulwark-lip'];p=dest/(direction+'.png');im.save(p,transparency=0);bb=im.getbbox();r.update(bounds=list(bb),width=bb[2]-bb[0],height=bb[3]-bb[1],file=hid+'/'+p.name);paths[direction]=p
 (dest/'headings.json').write_text(json.dumps(idx,indent=2)+'\n');write_sheet(paths,ROOT/'review/v03/hulls'/(hid+'.png'))
 res=copy.deepcopy(old);res.update(id=hid,description='Plan-contour loft / '+('rounded early motor barge' if g==2 else 'full transom motor barge'),status='trial — approval pending',auto_eligible=True,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()});print(hid,flush=True);return res

def main():
 cat=HR/'catalog.json';old=json.loads(cat.read_text());old=[h for h in old if not h['id'].startswith('barge-') or h['id'].endswith('v1')];jobs=[h for h in old if h['id'].startswith('barge-')]
 with ProcessPoolExecutor(max_workers=5) as pool:new=list(pool.map(build,jobs))
 for h in jobs:h['auto_eligible']=False
 cat.write_text(json.dumps(old+new,indent=2)+'\n')
 out=ROOT/'review/v04';out.mkdir(exist_ok=True)
 for g in (2,3):
  hs=sorted([h for h in new if h['generation']==g],key=lambda h:h['length_px']);im=Image.new('RGB',(1040,24+218*len(hs)),'white');dr=ImageDraw.Draw(im);dr.text((4,4),f'Gen {g} barge hulls — longitudinal v1 / horizontal v2 (native 1x)',fill='black')
  for j,h in enumerate(hs):
   for k,v in enumerate(('v1','v2')):
    y=24+(j*2+k)*109;dr.text((5,y+10),f'{h["length_px"]}px {v}',fill='black');im.paste(Image.open(ROOT/'review/v03/hulls'/(h['id'][:-2]+v+'.png')).convert('RGB'),(140,y))
  im.save(out/f'barge-g{g}-comparison.png')
if __name__=='__main__':main()
