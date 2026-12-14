"""Offline native Gen 3 running-light relocation trial. Not a production policy."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,json
import numpy as np
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from src.house_design.navigation_lights import plan_pair
from ui.__main__ import overlay_options
from PIL import Image

def run(j):
    f,root=j;root=Path(root)/f;root.mkdir(parents=True,exist_ok=True)
    r=overlay_options(generate(3,f,96,'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    r.update(_audit_design=True,_audit_nav_study=True)
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    a=task((s,idx,[r],DIRS,root/'baseline'));parts=next(iter(a['geometry'].values()));faces={};blocked={}
    for q in a['records']:
        with np.load(root/'baseline'/q['layer_dir']/'navigation-study.npz') as z:
            faces[q['heading']]=(z['hits'],z['normals'],z['world'],z['visible']);blocked[q['heading']]=z['blocked']
    candidates=[(i,p) for i,p in enumerate(parts,1) if p['name']=='wheelhouse' and 'box' in p]
    original=next(p for i,p in candidates);plan=plan_pair(candidates,faces,blocked,original['box'][0]+1,tolerance=1.75)
    baseline=[dict(heading=q['heading'],**x) for q in a['records'] for x in q.get('design_generic_navigation',[]) if x['visible']]
    result=dict(family=f,baseline=baseline,plan=plan)
    if not plan:return result
    r['_navigation_study_plan']=plan;r.pop('_audit_nav_study')
    b=task((s,idx,[r],DIRS,root/'candidate'));nav=[dict(heading=q['heading'],**x) for q in b['records'] for x in q.get('design_generic_navigation',[]) if x['visible']]
    result['candidate']=nav;diff=[]
    for q,t in zip(a['records'],b['records']):
        with Image.open(root/'baseline'/q['pixel_hint_applied']) as im,Image.open(root/'candidate'/t['pixel_hint_applied']) as after:
            x,y=np.array(im),np.array(after);changed=np.argwhere(x!=y);diff.append(dict(heading=q['heading'],pixels=len(changed),alpha_changed=int(((x==0)!=(y==0)).sum())))
    result['diff']=diff;return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,[(f,str(a.output)) for f in ('gcv','bulker','tanker','mail')]))
    (a.output/'report.json').write_text(json.dumps(rows,indent=1)+'\n')
    for r in rows:print(r['family'],'old',len(r['baseline']),'candidate',len(r.get('candidate',[])),'conflicts',sum(q['light_conflict'] or q['backing_conflicts'] for q in r.get('candidate',[])),flush=True)
