"""Replay extracted wheelhouse parts in their original production graphs."""
import copy,json,hashlib,tempfile
from pathlib import Path
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.house_design.resolved import recipe_graph_parts
from src.composition import components
from src.render_variants import task,DIRS
from ui.__main__ import overlay_options
rows=[]
for name in ('wheelhouse.gcv-white-112','wheelhouse.mail-timber-80'):
 d=components.get(name);ref=d.metadata()['definition']['reference'];r=overlay_options(generate(2,ref['family'],ref['length'],'auto',ref['seed'],ref['ordinal'],1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'});q=copy.deepcopy(r);node=next(n for n in q['house_graph']['nodes'] if n['id']=='wheelhouse');node['part']=d.instantiate(origin=ref['origin']);q['preview_parts']=recipe_graph_parts(q);s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));hashes=[]
 for rec in (r,q):
  with tempfile.TemporaryDirectory() as t:
   result=task((s,idx,[rec],DIRS,t));out={}
   for rr in result['records']:
    with Image.open(Path(t)/rr.get('pixel_hint_applied',rr['file'])) as im:out[rr['heading']]=hashlib.sha256(im.tobytes()+bytes(im.getpalette())).hexdigest()
   hashes.append(out)
 diff=[h for h in hashes[0] if hashes[0][h]!=hashes[1][h]];print(name,'differences',diff,flush=True);rows.append(dict(component=name,reference=ref,matching_headings=[h for h in hashes[0] if h not in diff],different_headings=diff,before=hashes[0],after=hashes[1]))
Path('runs').mkdir(exist_ok=True)
Path('runs/recovery-component-replay.json').write_text(json.dumps(rows,indent=2)+'\n')

if any(row['different_headings'] for row in rows):
 raise SystemExit(1)
