"""Independent quality audit on ordinary generated recipes and optional RoPax renders.

python -m tools.check_design --case 2:gcv:80 --case 3:ropax:80 --render --output runs/quality.json
"""
import argparse,json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import HULLS,generate,hull_input
from src.design_quality import geometry_findings,bridge_fit_findings,navigation_findings,navigation_detail_findings,contact_findings,funnel_palette_findings,report
from src.render_variants import design,task,DIRS
from src.house_design.palette_ownership import rendered_ownership,evidence,combine,combine_roles
from src.palette import load_palette


def audit(recipe, render=False):
    h=next(h for h in HULLS if h['id']==recipe['hull_id']);s,idx=hull_input(h)
    if recipe.get('steam_working'):
        from src.vessels import fishing,steam_working
        body,*_=steam_working.build_parts(fishing.fit_frozen(recipe,s))
        findings=geometry_findings(recipe,steam_faces=body)
    elif recipe.get('hover') or recipe.get('fishing') or recipe.get('deck_cargo'):
        findings=geometry_findings(recipe)
    else:
        findings=geometry_findings(recipe,parts=design(s,recipe))
    specialised=any(recipe.get(key) for key in ('hover','fishing','deck_cargo','steam_working'))
    if render and not specialised:
        with TemporaryDirectory() as d:
            r=deepcopy(recipe);r.update(_audit_design=True,pixel_hints='semantic')
            r.setdefault('overlays',dict(hatches=True,gear=True,masts=True))
            data=task((s,idx,[r],DIRS,d))
            if r.get('ropax'):
                findings.extend(bridge_fit_findings(data['validation'][r['id']]['bridge']))
                for rec in data['records']:findings.extend(navigation_detail_findings(rec.get('design_navigation'),rec['heading']))
            else:
                findings.extend(bridge_fit_findings(None))
                # Backing is a Gen 3 requirement. Other generic paths expose
                # raw observations in audit_native_roles without imposing it.
                if r.get('generation')==3 and any('design_generic_navigation' in q for q in data['records']):
                    for rec in data['records']:findings.extend(navigation_detail_findings(rec.get('design_generic_navigation'),rec['heading']))
                else:findings.extend(navigation_detail_findings())
            if r.get('structure_shader',{}).get('funnel_contact') and not r.get('ropax'):
                for rec in data['records']:findings.extend(contact_findings(rec.get('design_contact'),rec['heading']))
            else:findings.extend(contact_findings())
            rows=[]
            for rec in data['records']:
                parts=data['geometry'].get(f"{rec['cls']}/{rec['variant']}",[])
                owned=rendered_ownership(d,rec,parts)
                if owned is not None:rows.append(evidence(*owned))
            typed=[q['design_funnel_roles'] for q in data['records'] if 'design_funnel_roles' in q]
            findings.extend(funnel_palette_findings(combine(rows,load_palette()) if len(rows)==len(DIRS) else None,
                                                   combine_roles(typed) if len(typed)==len(DIRS) else None))
    elif render and specialised:
        from src.house_design.specialist_evidence import render as specialist_render
        with TemporaryDirectory() as d:
            r=deepcopy(recipe);r.update(_audit_design=True,pixel_hints='semantic')
            r.setdefault('overlays',dict(hatches=True,gear=True,masts=True))
            data=specialist_render(r,DIRS,d)
            rows=[q['design_funnel_ownership'] for q in data['records'] if 'design_funnel_ownership' in q]
            typed=[q['design_funnel_roles'] for q in data['records'] if 'design_funnel_roles' in q]
            findings.extend(bridge_fit_findings(None));findings.extend(navigation_detail_findings());findings.extend(contact_findings())
            findings.extend(funnel_palette_findings(combine(rows,load_palette()) if len(rows)==len(DIRS) else None,
                                                   combine_roles(typed) if len(typed)==len(DIRS) else None))
    else:
        findings.extend(bridge_fit_findings(None));findings.extend(navigation_detail_findings())
        findings.extend(contact_findings());findings.extend(funnel_palette_findings())
    return findings


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',action='append',required=True,help='generation:family:length');p.add_argument('--seed',type=int,default=19);p.add_argument('--count',type=int,default=1);p.add_argument('--hull',default='auto');p.add_argument('--render',action='store_true');p.add_argument('--validation',choices=('strict','warn','off'),default='warn');p.add_argument('--suppress',type=Path,help='JSON list with check, reason, authorization, reference');p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if not 1<=args.count<=24:p.error('count must be 1–24')
    suppress=json.loads(args.suppress.read_text()) if args.suppress else []
    if suppress and (len(args.case)!=1 or args.count!=1):p.error('Suppressions must target one case and one ordinal')
    report([],validation=args.validation,suppress=suppress) # validate options before work
    results=[]
    for case in args.case:
        g,f,n=case.split(':')
        for i in range(args.count):
            r=generate(int(g),f,int(n),args.hull,args.seed,i)
            result=report(audit(r,args.render) if args.validation!='off' else [],validation=args.validation,suppress=suppress)
            results.append(dict(case=case,seed=args.seed,ordinal=i,hull=r['hull_id'],**result))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(results,indent=2)+'\n')
    return 2 if any(x['blocked'] for x in results) else 0

if __name__=='__main__':raise SystemExit(main())
