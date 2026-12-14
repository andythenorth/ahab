"""Exact native-raster and recipe regression check using saved catalogue audits.

Run tools.verify_funnel_livery OUT catalog in each release, then:
python -m tools.compare_catalogue_audits BASELINE_DIR CANDIDATE_DIR report.json
This is a hash-based exact gate. Use tests.compare_visual and actual rasters
for any non-identical result; do not infer visual quality from hashes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from src.composer import HULLS
from src.render_variants import DIRS


def expected_cases():
    return {f"{h['generation']}-{f}-{h['length_px']}-19-0-warm.json"
            for h in HULLS for f in h['families']}


def compare(baseline, candidate, expected):
    expected=set(expected);before={p.name for p in baseline.glob('*.json')};after={p.name for p in candidate.glob('*.json')}
    counts=Counter();changes=[];errors=[]
    for role, names in (('baseline',before),('candidate',after)):
        if names!=expected:errors.append(dict(side=role,missing=sorted(expected-names),unexpected=sorted(names-expected)))
    for name in sorted(expected&before&after):
        try:
            a=json.loads((baseline/name).read_text());b=json.loads((candidate/name).read_text())
            for data in (a,b):
                if data.get('status')!='ok' or data.get('case')!=name.removesuffix('.json') or set(data['headings'])!=set(DIRS) or 'recipe' not in data:
                    raise ValueError('Incomplete or invalid catalogue case')
                for row in data['headings'].values():
                    if len(row['sha256'])!=64 or any(c not in '0123456789abcdef' for c in row['sha256']):raise ValueError('Invalid native raster hash')
            counts['cases']+=1
            if a['recipe']!=b['recipe']:changes.append(dict(case=name,kind='recipe'))
            else:counts['identical_recipes']+=1
            for heading in DIRS:
                x,y=a['headings'][heading],b['headings'][heading]
                counts['rasters']+=1
                if x['sha256']==y['sha256']:counts['identical_rasters']+=1
                else:changes.append(dict(case=name,heading=heading,kind='raster'))
                if x!=y:changes.append(dict(case=name,heading=heading,kind='audit_record'))
                else:counts['identical_audit_records']+=1
        except (ValueError,KeyError,TypeError,OSError) as e:
            errors.append(dict(case=name,error=str(e)))
    return dict(expected_cases=len(expected),counts=dict(counts),changes=changes,errors=errors,exact=not changes and not errors and counts['cases']==len(expected))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    result=compare(args.baseline,args.candidate,expected_cases());args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['counts']), 'exact:',result['exact'])
    return int(not result['exact'])

if __name__=='__main__':raise SystemExit(main())
