"""Import reviewed barge assets and freeze length derivatives. Input: extracted house study ZIP."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json,hashlib,shutil,sys
import numpy as np
from src.ahab import ship_faces,SCALE
from src.ahab_core import compile_faces
from src.experiment import render_candidates
from ui.sheets import write_sheet
ROOT=Path(__file__).resolve().parent;CAT=ROOT/'vocabulary/hulls/catalog.json'; SIZES=[44,64,80,96,112,128]
STYLES=['D-independent','E-low-cabin']
def save(p,v):p.write_text(json.dumps(v,indent=2))
def read(p):return json.loads(p.read_text())
def build(job):
 source,name,n=job;source=Path(source);g=2 if name=='dutch' else 3;hid=f'barge-{name}-g{g}-{n}-v3';dest=CAT.parent/hid;dest.mkdir(exist_ok=True)
 anchor=64 if n<=80 else 112;key=f'{name}-{anchor}-v2';base=source/'results'/key;s=read(base/'spec.json');recipes=read(source/'house-results'/key/'recipes.json');parts={r['id']:r['preview_parts'] for r in recipes if r['id'] in STYLES}
 exact=n==anchor
 if exact:
  for p in base.iterdir():
   if p.name in ['spec.json','mesh.npz','headings.json'] or p.stem in ['NE','N','SE','E','SW','S','NW','W'] and p.suffix=='.png':shutil.copyfile(p,dest/p.name)
  idx=read(dest/'headings.json')
 else:
  s64=read(source/'results'/f'{name}-64-v2/spec.json');s112=read(source/'results'/f'{name}-112-v2/spec.json');B0=s['beam']*SCALE;B=float(np.clip(s64['beam']*SCALE+(n-64)*(s112['beam']-s64['beam'])*SCALE/48,13,24));ratio=B/B0;z0=s['horizontal_contours'][-1]['z'];z=float(np.clip(s64['horizontal_contours'][-1]['z']+(n-64)*(s112['horizontal_contours'][-1]['z']-s64['horizontal_contours'][-1]['z'])/48,5.4,9.4));dz=z-z0
  aft_scale=min(ratio,.78) if n==44 else ratio
  def xf(x):
   a=anchor*.30;b=anchor*.56;aa=a*ratio;bb=n-(anchor-b)*aft_scale
   return float(np.interp(x,[0,a,b,anchor],[0,aa,bb,n]))
  def ax(x):return n-(anchor-x)*aft_scale
  def yf(y):return float(y*ratio)
  s['name']=hid;s['length_px']=n;s['beam']=B/SCALE;s['draft']*=z/z0;s['deck_z']=z/SCALE
  for layer in s['horizontal_contours']:
   layer['z']*=z/z0;layer['half_outline']=[[xf(x),w*ratio] for x,w in layer['half_outline']]
  s['fore_bulwark']['end_x']=xf(s['fore_bulwark']['end_x']);s['fore_bulwark']['height']=max(2.1,s['fore_bulwark']['height']*min(1.05,ratio));s['fore_bulwark']['thickness']=max(1.05,s['fore_bulwark']['thickness']*min(1.1,ratio))
  for ps in parts.values():
   for p in ps:
    if 'box' in p:
     a,b,c,d,e,f=p['box'];p['box']=[ax(a),ax(b),yf(c),yf(d),e+dz,f+dz];p['ch']*=min(aft_scale,ratio)
     if 'poly' in p:p['poly']=[[ax(x),yf(y)] for x,y in p['poly']]
    else:
     x,y,zz,r,h=p['cylinder'];p['cylinder']=[ax(x),yf(y),zz+dz,max(1.25,r*min(aft_scale,ratio)),h if n>44 else h*.82]
  s['reference']='Frozen length derivative of reviewed v2 '+key+'; local bow/stern contours retained, cargo body length changed.'
  m=compile_faces(ship_faces(s));np.savez_compressed(dest/'mesh.npz',vertices=m.vertices,normals=m.normals,materials=m.materials,component_ids=m.component_ids)
  idx=read(CAT.parent/f'barge-g{g}-{n}-v2/headings.json')
  for r in idx['sprites']:
   d=r['heading'];im=render_candidates(s,d,r['scale'])['H-bulwark-lip'];p=dest/(d+'.png');im.save(p,transparency=0);bb=im.getbbox();r.update(bounds=list(bb),width=bb[2]-bb[0],height=bb[3]-bb[1],file=hid+'/'+p.name)
  save(dest/'spec.json',s);save(dest/'headings.json',idx)
 # Keep the curated inland houses symmetric on every regenerated derivative.
 for ps in parts.values():
  for part in ps:
   if part['name']=='exhaust' and 'cylinder' in part:part['cylinder'][1]=s['beam']*SCALE/2
 save(dest/'accommodation.json',parts)
 write_sheet({r['heading']:dest/(r['heading']+'.png') for r in idx['sprites']},ROOT/'review/v03/hulls'/f'{hid}.png')
 return dict(id=hid,generation=g,length_px=n,status='reviewed' if exact else 'trial — length derivative',description=f'{name.title()} / level fore bulwark and rounded stern',deck_profile='inland',auto_eligible=True,families=['barge'],archetype=name,house_library='accommodation.json',sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()})
if __name__=='__main__':
 source=Path(sys.argv[1]).resolve();old=read(CAT);old=[h for h in old if not h.get('house_library')]
 for h in old:
  if 'barge' in h['families']:h['auto_eligible']=False
 with ProcessPoolExecutor(max_workers=4) as p:new=list(p.map(build,[(source,name,n) for name in ('dutch','peniche','rhine') for n in SIZES]))
 save(CAT,old+new);print('catalogue',len(old+new),flush=True)
