"""Native all-heading diagnostic on normal production variants (no repainting).

The output includes exact indexed sprites, material-role observations, generic
facade and navigation evidence. Missing adapters remain unclassified. Pair
counts are observations across the eight views, not proof of absent lights.
"""
import argparse,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from src.composer import HULLS,generate,hull_input
from src.render_variants import task,DIRS
from src.house_design.palette_ownership import combine_roles
from ui.__main__ import overlay_options


def run(job):
    g,f,n,seed,i,out=job
    r=overlay_options(generate(g,f,n,'auto',seed,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    out=Path(out)/f'{g}-{f}-{n}-{i}';out.mkdir(parents=True,exist_ok=True)
    r['_audit_design']=True
    if any(r.get(k) for k in ('hover','fishing','deck_cargo','steam_working')):
        from src.house_design.specialist_evidence import render
        data=render(r,DIRS,out)
        for row in data['records']:
            heading=row['heading'];row['file']=f'{heading}-composite.png'
            if (out/f'{heading}-pixel-hinted.png').is_file():row['pixel_hint_applied']=f'{heading}-pixel-hinted.png' 
    else:
        s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        data=task((s,idx,[r],DIRS,out))
    rows=data['records']
    typed=[q['design_funnel_roles'] for q in rows if 'design_funnel_roles' in q]
    nav=[dict(heading=q['heading'],**p) for q in rows for p in q.get('design_generic_navigation',[]) if p['visible']]
    pairs={str(i):sorted({p['component'] for p in nav if p['palette']==i}) for i in (183,94)}
    return dict(case=out.name,hull=r['hull_id'],status='observed',palette=combine_roles(typed) if len(typed)==len(DIRS) else None,
                observed_navigation_owners=pairs,nav=nav,
                records=[{k:v for k,v in q.items() if k.startswith('design_') or k in ('heading','file','pixel_hint_applied')} for q in rows])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--case',action='append',required=True);p.add_argument('--seed',type=int,default=19);p.add_argument('--count',type=int,default=1);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    jobs=[(int(g),f,int(n),a.seed,i,str(a.output)) for g,f,n in (s.split(':') for s in a.case) for i in range(a.count)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(run,jobs))
    (a.output/'report.json').write_text(json.dumps(rows,indent=1)+'\n')
    print('Cases',len(rows),'headings',sum(len(q.get('records',[])) for q in rows))
if __name__=='__main__':main()
