"""Alternative native pair on existing middle/lower accommodation."""
from pathlib import Path
import json,sys
import numpy as np
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from src.house_design.navigation_lights import plan_pair
from ui.__main__ import overlay_options
from PIL import Image

root=Path(sys.argv[1]);a=json.loads((root/'baseline/g3-96.json').read_text());parts=next(iter(a['geometry'].values()));faces={};blocked={}
for q in a['records']:
    with np.load(root/'baseline'/q['layer_dir']/'navigation-study.npz') as z:
        faces[q['heading']]=(z['hits'],z['normals'],z['world'],z['visible']);blocked[q['heading']]=z['blocked']
r=overlay_options(generate(3,'mail',96,'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));out=[]
for name in ('upper-saloon','lower-house'):
    p=next((i,p) for i,p in enumerate(parts,1) if p['name']==name)
    plan=plan_pair([p],faces,blocked,p[1]['box'][0]+1,tolerance=1.75)
    row=dict(component=name,plan=plan);out.append(row)
    if not plan:continue
    b=task((s,idx,[dict(r,_audit_design=True,_navigation_study_plan=plan)],DIRS,root/name))
    row['candidate']=[dict(heading=q['heading'],**x) for q in b['records'] for x in q.get('design_generic_navigation',[]) if x['visible']]
    row['diff']=[]
    for q,t in zip(a['records'],b['records']):
        with Image.open(root/'baseline'/q['pixel_hint_applied']) as im, Image.open(root/name/t['pixel_hint_applied']) as after:
            x,y=np.array(im),np.array(after);row['diff'].append(dict(heading=q['heading'],pixels=int((x!=y).sum()),alpha_changed=int(((x==0)!=(y==0)).sum())))
(root/'alternatives.json').write_text(json.dumps(out,indent=1)+'\n')
