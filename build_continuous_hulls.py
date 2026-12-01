"""Author and freeze trial flush-deck variants offline, never during composition."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from src.ahab import ship_faces
from src.ahab_core import compile_faces
from src.experiment import render_candidates
from ui.sheets import write_sheet
ROOT=Path(__file__).resolve().parent; HULLROOT=ROOT/'vocabulary/hulls'
def build(h):
 g=h['generation'];n=h['length_px'];base=HULLROOT/h['id'];hid=f'coastal-g{g}-{n}-continuous-v2';dest=HULLROOT/hid;dest.mkdir(exist_ok=True)
 s=json.loads((base/'spec.json').read_text());s.update(name=hid,deck_profile='continuous',derived_from=h['id'],reference='Trial v2 passenger/mail derivative: higher continuous main deck, restrained sheer, rounded afterbody on small sizes; not approved.')
 # Pixel-space profiles: substantial continuous freeboard at small sizes,
 # not merely a smoothing of the freight deck breaks. Keep the same beam,
 # draft, keel rise and projection. Slightly tighten the stem and round the
 # after deck on small hulls without imposing a modern transom.
 from src.ahab import SCALE
 lift={44:2.0,64:1.8,80:1.6,96:1.5,112:1.5,128:1.5}[n]
 s['deck_z']+=lift/SCALE
 draft_px=s['draft']*SCALE
 for row in s['stations']:
  x=row[0];rise=(1.1 if n<=64 else 1.8)*(1-x)**4+(.45 if n<=64 else .8)*x**4
  if g==3:rise*=.82
  row[5]=round(rise/draft_px,6)
  if n<=64:
   if x<.14:
    f=1-.12*(1-x/.14)**2
    for k in range(1,5):row[k]*=f
   if x>.88:
    f=1-.15*((x-.88)/.12)**2
    for k in (3,4):row[k]*=f
 (dest/'spec.json').write_text(json.dumps(s,indent=2)+'\n')
 mesh=compile_faces(ship_faces(s));np.savez_compressed(dest/'mesh.npz',vertices=mesh.vertices,normals=mesh.normals,materials=mesh.materials,component_ids=mesh.component_ids)
 idx=json.loads((base/'headings.json').read_text())
 for r in idx['sprites']:
  d=r['heading'];im=render_candidates(s,d,r['scale'])['H-bulwark-lip'];p=dest/(d+'.png');im.save(p,transparency=0);bb=im.getbbox();r.update(bounds=list(bb),width=bb[2]-bb[0],height=bb[3]-bb[1],file=hid+'/'+p.name)
 (dest/'headings.json').write_text(json.dumps(idx,indent=2)+'\n')
 write_sheet({r['heading']:dest/(r['heading']+'.png') for r in idx['sprites']},ROOT/'review'/'continuous-hulls'/(hid+'.png'))
 result=dict(id=hid,generation=g,length_px=n,status='trial — approval pending',description='Continuous deck v2, raised freeboard and restrained sheer',profile_version=2,deck_profile='continuous',auto_eligible=False,derived_from=h['id'],families=['mail','pax'],sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()})
 print(hid,flush=True);return result
def main():
 cat=HULLROOT/'catalog.json';old=json.loads(cat.read_text());parents=[h for h in old if h.get('deck_profile')!='continuous']
 if any(h['id'].endswith('continuous-v2') for h in old):raise ValueError('v2 assets already frozen')
 with ProcessPoolExecutor(max_workers=6) as pool:new=list(pool.map(build,parents))
 cat.write_text(json.dumps(old+new,indent=2)+'\n')
if __name__=='__main__':main()
