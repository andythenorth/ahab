import json,sys,hashlib,traceback
from pathlib import Path
from src.composer import generate,HULLS,hull_input
from src.render_variants import design,mesh
from src.composition import mesh_instances
from collections import Counter
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
cases=sorted({(h['generation'],f,h['length_px'],'auto') for h in HULLS for f in h['families']})
if '--explicit' in sys.argv:cases=sorted({(h['generation'],f,h['length_px'],h['id']) for h in HULLS for f in h['families']})
rows=[]
for g,f,n,hull in cases:
 for ordinal in ((0,) if '--explicit' in sys.argv else (0,1,2,3)):
  rec=dict(case=f'{g}:{f}:{n}:{ordinal}:{hull}')
  try:
   calls=[];old=mesh_instances.resolve
   def watch(record):
    calls.append(record.get('component',record.get('mesh')));return old(record)
   mesh_instances.resolve=watch
   recipe=generate(g,f,n,hull,19,ordinal,1)
   rec['hull']=recipe['hull_id'];rec['architecture']=recipe.get('architecture')
   rec['recipe']=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()
   if not recipe.get('hover'):
    spec,_=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
    parts=design(spec,recipe); rec['parts']=hashlib.sha256(json.dumps(parts,sort_keys=True).encode()).hexdigest()
    m=mesh(parts,1);rec['vertices']=hashlib.sha256(m.vertices.tobytes()).hexdigest()
    rec['funnels']=[p['name'] for p in parts if p['name'].startswith('funnel') and ('cylinder' in p or p.get('paint_component') in ('stack','cap') or p.get('house_decals',{}).get('role')=='stack') or p['name']=='exhaust' and 'cylinder' in p]
   rec['calls']=dict(Counter(calls))
  except Exception as e:rec['error']=repr(e)
  finally:mesh_instances.resolve=old
  rows.append(rec)
 (out/'geometry.json').write_text(json.dumps(rows,indent=2))
 print(g,f,n,flush=True)
