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
from src.design_quality import geometry_findings,bridge_fit_findings,navigation_findings,navigation_detail_findings,contact_findings,report
from src.render_variants import design,task,DIRS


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
    # Only the RoPax adapter currently has fit and per-heading component/window
    # evidence. Do not pretend other production paths use the same contract.
    if render and recipe.get('ropax'):
        with TemporaryDirectory() as d:
            audited=deepcopy(recipe);audited['_audit_design']=True
            data=task((s,idx,[audited],DIRS,d))
            findings.extend(bridge_fit_findings(data['validation'][recipe['id']]['bridge']))
            for rec in data['records']:
                findings.extend(navigation_detail_findings(rec.get('design_navigation'),rec['heading']))
    else:
        findings.extend(bridge_fit_findings(None));findings.extend(navigation_detail_findings())
    if (render and recipe.get('structure_shader',{}).get('funnel_contact')
            and not any(recipe.get(key) for key in ('ropax','hover','fishing','deck_cargo','steam_working'))):
        # Opt-in evidence from the actual final pass; do not turn an inactive
        # contact shader on just to make validation succeed.
        r=deepcopy(recipe)
        r.update(_audit_design=True,pixel_hints='semantic')
        r.setdefault('overlays',dict(hatches=True,gear=True,masts=True))
        with TemporaryDirectory() as d:
            data=task((s,idx,[r],DIRS,d))
            for rec in data['records']:
                findings.extend(contact_findings(rec.get('design_contact'),rec['heading']))
    else:
        findings.extend(contact_findings())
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
