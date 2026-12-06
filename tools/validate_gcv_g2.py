from src.composer import generate,HULLS,hull_input
from src.house_design.gcv_g2 import check
from src import deck_gear
from src.render_variants import task,DIRS
from pathlib import Path
import json,copy,concurrent.futures
OUT=Path(__file__).resolve().parents[1]/'design-review/cases/gen2-gcv/release-validation';OUT.mkdir(parents=True,exist_ok=True)
def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);rows=[];rs=[]
 for seed in (0,1,2,3,7,11,19,23,42,67,1024):
  for ordinal in (0,1):
   r=generate(2,'gcv',n,'auto',seed,ordinal);check(n,r);assert r==generate(2,'gcv',n,'auto',seed,ordinal);a=deck_gear.make(s,r,r['preview_parts']);q=copy.deepcopy(r);q['gear_seed']=19;b=deck_gear.make(s,q,q['preview_parts']);assert a['hatches']==b['hatches'];q=copy.deepcopy(r);q['overlays']['hatches']=False;c=deck_gear.make(s,q,q['preview_parts']);assert not c['hatches'] and a['gear_lines']==c['gear_lines'] and a['mast_lines']==c['mast_lines'];q=copy.deepcopy(r);q['hatch_seed']=7;d=deck_gear.make(s,q,q['preview_parts']);assert d['hatches'];rows.append(dict(seed=seed,ordinal=ordinal,retries=r['gcv_retries'],style=r['decal_study']))
   if seed==42 and ordinal==0:
    r['pixel_hints']='semantic';rs.append(r);no=copy.deepcopy(r);no['id']+='-no-hatch';no['house_graph']['candidate']=no['id'];no['overlays']['hatches']=False;rs.append(no)
 dest=OUT/str(n);dest.mkdir(exist_ok=True);(dest/'recipes.json').write_text(json.dumps(rs,indent=2));(dest/'checks.json').write_text(json.dumps(rows,indent=2));print(n,'recipes',len(rows),'max retries',max(r['retries'] for r in rows),flush=True);result=task((s,idx,rs,DIRS,dest/'native'));print(n,'renders',len(result['records']),flush=True);return n,len(result['records'])
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=6) as ex:print(list(ex.map(run,(44,64,80,96,112,128))),flush=True)
