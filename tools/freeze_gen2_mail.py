"""Import the reviewed M11–M22 recipes and their equipment into mail-only hulls.
Run from the Ahab root with the directory containing the three study outputs.
Existing passenger and freight hulls are not modified.
"""
import sys,json,hashlib,shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from src.composer import HULLS,hull_input,SIZES
from src.hull import ship_faces,base_ship_faces
from src.raised_ends import build
from src.mesh import compile_faces,mesh_save
from src.experiment import render_candidates
from src.sheets import write_sheet
from src.house_design.resolved import build_resolved_parts
from src.paths import APP_ROOT as ROOT

def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def freeze(arg):
 n,study=arg;v=ROOT/'vocabulary/hulls';hid=f'mail-g2-{n}-packet';folder=v/hid;folder.mkdir(exist_ok=True)
 srcid=f'freight-g2-{n}-r99' if n>=80 else f'pax-g2-{n}-white-g'
 donor=next(h for h in HULLS if h['id']==srcid);s,idx=hull_input(donor);s={k:v for k,v in s.items() if not k.startswith('_') and k!='new_hull'}
 if n>=80:
  s['mail_study_rail_height']=1.35
  _,audit=build(s,base_ship_faces(s),['bow']);write(folder/'wall-audit.json',audit)
  mesh_save(compile_faces(ship_faces(s)),folder/'mesh.npz')
  for h in idx['sprites']:
   render_candidates(s,h['heading'],h['scale'])['H-bulwark-lip'].save(folder/(h['heading']+'.png'),transparency=0)
 else:
  for name in ['mesh.npz']+[h['heading']+'.png' for h in idx['sprites']]:shutil.copyfile(v/srcid/name,folder/name)
 write(folder/'spec.json',s);write(folder/'headings.json',idx)
 entries=[]
 for d in ('mail_m11_m15','mail_m16_m20','mail_m21_m22'):
  p=study/d/'render'/str(n)
  if not p.exists():continue
  eq=json.loads((p/f'g2-{n}.json').read_text())['deck_equipment']
  for r in json.loads((p/'recipes.json').read_text()):
   if r['id'] not in [f'M{i}-{n}' for i in range(11,23)]:continue
   r.pop('mail_bulwark_paint',None)
   r['hull_id']=hid;r['house_graph']['hull_id']=hid
   for part in r['preview_parts']:
    if part.get('rail_colour'):part['rail_colour']='hull'
   for node in r['house_graph']['nodes']:
    if node['part'].get('rail_colour'):node['part']['rail_colour']='hull'
   assert build_resolved_parts(r['house_graph'])==r['preview_parts'],r['id']
   e=eq[r['id']+'/P-adaptive']
   entries.append(dict(form=r['id'].split('-')[0],recipe=r,equipment=e))
 assert len(entries)==(10 if n<=64 else 12)
 write(folder/'arrangements.json',entries)
 write_sheet({h['heading']:folder/(h['heading']+'.png') for h in idx['sprites']},ROOT/'review/v03/hulls'/f'{hid}.png')
 files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir()) if p.is_file()}
 return dict(id=hid,generation=2,length_px=n,status='reviewed — M11–M22',description='Geared mail packet / '+('tangent raised forecastle' if n>=80 else 'native G hull'),profile_version=2,deck_profile='continuous',auto_eligible=True,derived_from=srcid,families=['mail'],mail_packet=True,archetype='Geared mail packet',sha256=files)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=4) as ex:entries=list(ex.map(freeze,[(n,Path(sys.argv[1])) for n in SIZES]))
 write(ROOT/'vocabulary/hulls/catalog.json',[h for h in HULLS if not h.get('mail_packet')]+entries)
 print('Frozen',len(entries),'mail packet hulls and 68 arrangements')
