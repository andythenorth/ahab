from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ProcessPoolExecutor
import json,traceback
from src.composer import compatible,generate,hull_input
from src.render_variants import task
from src.sheets import write_sheet,write_layer_sheets
HEADS=['SW','NE','S','N','SE','NW','E','W']
import argparse
OUT=None
def check(args):
 n,count,output=args
 OUT=Path(output);OUT.mkdir(parents=True,exist_ok=True)
 h=compatible(3,'ropax',n)[0];s,idx=hull_input(h);results=[]
 for k in range(count):
  try:
   r=generate(3,'ropax',n,'auto',1024+k//8,k%8,1.0);assert r==generate(3,'ropax',n,'auto',1024+k//8,k%8,1.0)
   r['id']=f'check-{n}-{k:02d}';r['house_graph']['candidate']=r['id']
   if k%8==7:r['overlays']['masts']=False
   if k%8==6:r['overlays']['gear']=False
   if k%8==5:r['overlays']['hatches']=False
   if k%8==4:r['deck_colour']='grey'
   with TemporaryDirectory() as tmp:
    root=Path(tmp);a=task((s,idx,[r],HEADS,tmp));rec=a['records'];assert len(rec)==8
    paths={x['heading']:root/x['pixel_hint_applied'] for x in rec};write_sheet(paths,root/'sheet.png');write_layer_sheets(rec,root,root/'rows')
    v=a['validation'][r['id']];assert v['bridge']['side']['count']>=1 and v['bridge']['front']['count']>=1,(n,k,v['bridge'])
    gp=json.loads((root/'house-geometry'/r['id']/'decal-plan.json').read_text());defective=[(name,side,q['windows']) for name,ss in gp['house'].items() for side,q in ss.items() if q['windows'] and q['windows']['defect'] and q['windows']['count']>1]
    results.append(dict(size=n,ordinal=k,branch=r['architecture'],options=r['ropax_options'],bridge=v['bridge'],defective_repeats=defective,hashes=[v['headings'][hd]['sha256'] for hd in HEADS]))
   print(n,k,r['architecture'],'ok','defective repeats',len(defective),flush=True)
  except Exception as e:
   traceback.print_exc();results.append(dict(size=n,ordinal=k,error=str(e)));print(n,k,'FAIL',str(e),flush=True)
  (OUT/f'{n}.json').write_text(json.dumps(results,indent=2))
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Render and validate production RoPax seeds');p.add_argument('output',type=Path);p.add_argument('--per-size',type=int,default=32);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
 with ProcessPoolExecutor(max_workers=a.workers) as ex:results=list(ex.map(check,[(n,a.per_size,str(a.output)) for n in [80,96,112,128]]))
 print('DONE',sum(len(x) for x in results),sum('error' in x for group in results for x in group),flush=True)
 if any('error' in x for group in results for x in group):raise SystemExit(1)
