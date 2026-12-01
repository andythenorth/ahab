"""Offline authoring: explicit naval form profiles, not inferred from pixels."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib,copy
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from src.ahab import ship_faces,SCALE
from src.ahab_core import compile_faces
from src.experiment import render_candidates
from ui.sheets import write_sheet
ROOT=Path(__file__).resolve().parent; HULLROOT=ROOT/'vocabulary/hulls'
SIZES=(44,64,80,96,112,128)
# x; keel, bilge, upper side, deck breadth fractions; sheer and keel rise in draft fractions.
RORO=[(0,.015,.035,.08,.13,.18,.30),(.025,.17,.31,.48,.59,.12,.21),(.06,.33,.54,.72,.84,.06,.12),(.12,.52,.76,.94,.99,0,.03),(.20,.65,.88,1,1,0,0),(.72,.65,.88,1,1,0,0),(.82,.55,.81,1,1,0,.05),(.90,.43,.71,.98,1,0,.13),(.96,.32,.55,.94,.98,0,.24),(1,.24,.44,.83,.88,0,.34)]
BIHALF=[(0,.13,.27,.66,.69,0,.38),(.025,.24,.43,.81,.83,0,.28),(.065,.40,.63,.95,.97,0,.13),(.12,.60,.83,1,1,0,.03),(.20,.68,.90,1,1,0,0),(.5,.68,.90,1,1,0,0)]
BIDI=BIHALF+[(1-x,*r) for x,*r in BIHALF[-2::-1]]
BARGE2=[(0,.035,.09,.22,.30,.24,.37),(.025,.30,.51,.66,.74,.14,.26),(.06,.54,.76,.89,.92,.05,.13),(.12,.83,.96,.99,1,0,.02),(.20,.91,.99,1,1,0,0),(.78,.91,.99,1,1,0,0),(.86,.71,.88,.99,1,0,.10),(.93,.44,.65,.91,.95,.02,.27),(.98,.19,.35,.65,.76,.04,.44),(1,.055,.14,.36,.45,.04,.52)]
BARGE3=[(0,.14,.26,.47,.54,.12,.48),(.025,.42,.65,.80,.86,.08,.31),(.065,.70,.88,.97,.98,.02,.12),(.13,.91,.99,1,1,0,0),(.78,.91,.99,1,1,0,0),(.88,.65,.87,1,1,0,.13),(.95,.38,.62,.97,.99,0,.34),(1,.23,.44,.86,.91,0,.48)]
TRAWLER=[(0,.01,.025,.05,.09,.55,.38),(.018,.10,.20,.36,.46,.53,.30),(.042,.23,.39,.60,.71,.50,.22),(.08,.40,.62,.82,.91,.50,.11),(.14,.55,.79,.97,1,.50,.03),(.16,.57,.81,.98,1,.50,.02),(.18,.60,.84,1,1,.04,0),(.22,.62,.86,1,1,0,0),(.62,.62,.86,1,1,0,0),(.73,.55,.80,.98,1,0,.05),(.83,.42,.69,.96,.99,.04,.15),(.91,.29,.55,.87,.94,.08,.27),(.96,.17,.37,.68,.78,.11,.39),(.99,.05,.15,.35,.45,.12,.48),(1,.012,.045,.14,.19,.12,.52)]
def authored(kind,g,n,base):
 i=SIZES.index(n);s=copy.deepcopy(base)
 if kind=='roro':
  beam=[15,17,19,21,23,24][i];draft=[3,3.3,3.7,4,4.3,4.6][i];free=[4.5,5,5.5,6,6.5,7][i];st=RORO;rake=.008;over=.006;profile='loading-stern';desc='Single-direction ro-ro: conventional bow, full loading transom'
 elif kind=='bidi':
  beam=[15,17,19,21,23,24][i];draft=[2.8,3.2,3.6,4,4.2,4.4][i];free=[3.8,4,4.5,5,5.5,6][i];st=BIDI;rake=over=0;profile='double-ended';desc='Bi-directional ro-ro: symmetrical wide landing ends'
 elif kind=='barge':
  beam=([13,15,16,18,19,21] if g==2 else [14,16,18,19,21,23])[i];draft=[2.7,3,3.4,3.7,4,4.2][i];free=[2.7,3,3.2,3.5,3.8,4][i];st=BARGE2 if g==2 else BARGE3;rake=.006;over=.006;profile='inland';desc='Early rounded-ended motor barge' if g==2 else 'Motor barge: parallel body and full stern'
 else:
  beam=[15,18,21,23][i];draft=[3.7,4.2,4.6,5][i];free=[4.5,5.1,5.8,6.3][i];st=[list(r) for r in TRAWLER];rake=.007;over=.009;profile='trawler';desc='Squat steam fishing hull' if g==2 else 'Squat motor fishing hull'
  if g==3:
   for r in st:
    if r[0]>.73:
     f=(r[0]-.73)/.27
     for k in (2,3,4):r[k]=min(1,r[k]+.14*f)
     r[5]*=.55
 sections=[[0,0],[.45,.025],[.78,.14],[.96,.43],[.995,.82],[1,1]] if kind=='barge' else [[0,0],[.32,.035],[.60,.18],[.83,.52],[.97,.86],[1,1]]
 hid=f'{kind}-g{g}-{n}-v1'
 s.update(name=hid,type=desc,era='1900–1930' if g==2 else '1950–1970',generation=g,length_px=n,beam=beam/SCALE,draft=draft/SCALE,deck_z=(draft+free)/SCALE,bow_rake_ratio=rake,stern_overhang_ratio=over,stations=[list(r) for r in st],section_profile=sections,deck_profile=profile,reference='0.3 agent-authored trial naval grammar; no inverse fitting of Sam pixels')
 return s,desc,profile
def build(job):
 kind,g,n,parent=job;base=HULLROOT/parent['id'];s,desc,profile=authored(kind,g,n,json.loads((base/'spec.json').read_text()));hid=s['name'];dest=HULLROOT/hid;dest.mkdir(exist_ok=True)
 (dest/'spec.json').write_text(json.dumps(s,indent=2)+'\n');mesh=compile_faces(ship_faces(s));np.savez_compressed(dest/'mesh.npz',vertices=mesh.vertices,normals=mesh.normals,materials=mesh.materials,component_ids=mesh.component_ids)
 idx=json.loads((base/'headings.json').read_text());paths={}
 if kind=='bidi':
  rows={r['heading']:r for r in idx['sprites']};avg=(rows['SE']['scale']+rows['NW']['scale'])/2;rows['SE']['scale']=rows['NW']['scale']=avg
 for r in idx['sprites']:
  d=r['heading'];im=render_candidates(s,d,r['scale'])['H-bulwark-lip'];p=dest/(d+'.png');im.save(p,transparency=0);bb=im.getbbox();r.update(bounds=list(bb),width=bb[2]-bb[0],height=bb[3]-bb[1],file=hid+'/'+p.name);paths[d]=p
 (dest/'headings.json').write_text(json.dumps(idx,indent=2)+'\n');write_sheet(paths,ROOT/'review/v03/hulls'/(hid+'.png'))
 result=dict(id=hid,generation=g,length_px=n,status='trial — approval pending',description=desc,deck_profile=profile,auto_eligible=True,families=[kind],sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()})
 print(hid,flush=True);return result
def main():
 cat=HULLROOT/'catalog.json';old=json.loads(cat.read_text());assert not any(h['id'].startswith(('roro-','bidi-','barge-','trawler-')) for h in old)
 jobs=[]
 for kind,gens,sizes in [('roro',[3],SIZES),('bidi',[3],SIZES),('barge',[2,3],SIZES),('trawler',[2,3],SIZES[:4])]:
  for g in gens:
   for n in sizes:
    p=next(h for h in old if h['id']==f'coastal-g{g}-{n}-v1');jobs.append((kind,g,n,p))
 with ProcessPoolExecutor(max_workers=5) as pool:new=list(pool.map(build,jobs))
 for h in old:
  h['families']=[f for f in h['families'] if f!='roro']
  if h.get('profile_version')==2 and 'packet' not in h['families']:h['families'].append('packet')
 cat.write_text(json.dumps(old+new,indent=2)+'\n');print('frozen',len(new),'new meshes')
if __name__=='__main__':main()
