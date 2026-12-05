"""Explicit one-time geometry E asset revision. Run on a disposable 0.6.27 copy.
Regenerates the twelve pax-only hulls, preserving their heading scales and authoring foundations.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import json,hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
from src.paths import APP_ROOT as ROOT
from src.hull import SCALE,ship_faces
from src.mesh import compile_faces,mesh_save
from src.experiment import render_candidates
from src.sheets import write_sheet

def freeze(h):
 p=ROOT/'vocabulary/hulls'/h['id'];spec=json.loads((p/'spec.json').read_text());n=spec['length_px'];idx=json.loads((p/'headings.json').read_text())
 assert not h.get('steam_beam_ratio'),'Already narrowed'
 beam=spec['beam']*SCALE;ratio=(beam-2)/beam;spec['beam']*=ratio;spec['bow_rake_ratio']=.5/n
 (p/'spec.json').write_text(json.dumps(spec,indent=2));mesh_save(compile_faces(ship_faces(spec)),p/'mesh.npz')
 paths={}
 for rec in idx['sprites']:
  d=rec['heading'];im=render_candidates(spec,d,rec['scale'])['H-bulwark-lip'];dest=p/f'{d}.png';im.save(dest,transparency=0);paths[d]=dest
  box=im.getbbox();rec.update(bounds=list(box),width=box[2]-box[0],height=box[3]-box[1])
 (p/'headings.json').write_text(json.dumps(idx,indent=2));write_sheet(paths,ROOT/'review/v03/hulls'/f"{h['id']}.png")
 h.update(steam_beam_ratio=ratio,steam_geometry='E',status='reviewed — 0.6.28',description=h['description']+' / narrow beam, upright stem')
 h['sha256']={name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in h['sha256']}
 return h
if __name__=='__main__':
 cat=ROOT/'vocabulary/hulls/catalog.json';hs=json.loads(cat.read_text())
 with ProcessPoolExecutor(max_workers=6) as pool:
  updated={h['id']:h for h in pool.map(freeze,[h for h in hs if h.get('steam_pax')])}
 cat.write_text(json.dumps([updated.get(h['id'],h) for h in hs],indent=2));print('Revised hulls:',len(updated),flush=True)
