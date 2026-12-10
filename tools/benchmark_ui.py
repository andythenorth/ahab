"""Full-page generation benchmark; run as python -m tools.benchmark_ui."""
import argparse,json,time,hashlib
from pathlib import Path
from ui import __main__ as ui
from src.composer import SIZES,compatible,generate
from PIL import Image

def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4);p.add_argument('--batch-size',type=int,default=2);p.add_argument('--counts',default='4,8');p.add_argument('--generation',type=int,default=3);p.add_argument('--family',default='gcv');p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=42);p.add_argument('--single',action='store_true');a=p.parse_args();ui.WORKERS=a.workers;ui.BATCH_SIZE=a.batch_size
 results=[]
 for count in map(int,a.counts.split(',')):
  t=time.perf_counter();sizes=[n for n in SIZES if compatible(a.generation,a.family,n)];sizes=sizes[-1:] if a.single else sizes
  rs=[ui.overlay_options(generate(a.generation,a.family,n,'auto',a.seed,i,1),{'pixel_hints':'semantic','overlays':{'hatches':True,'gear':True,'masts':True}}) for n in sizes for i in range(count)]
  composed=time.perf_counter()-t;job=ui.start_job(rs,ui.PREVIEW_HEADINGS);state=ui.JOBS[job];first=None;progress=[];last=0
  while state['status']=='running':
   if state['done']!=last:
    last=state['done'];elapsed=time.perf_counter()-t;progress.append([last,elapsed]);first=elapsed if first is None else first
   time.sleep(.025)
  elapsed=time.perf_counter()-t
  if state['status']!='complete':raise RuntimeError(state['error'])
  digests={}
  for item in state['items']:
   for name in ('images','production_images'):
    for d,url in item[name].items():
     with Image.open(ui.RUNS/url[6:]) as im:digests[item['recipe']['id']+'/'+name+'/'+d]=hashlib.sha256(im.tobytes()+bytes(im.getpalette())).hexdigest()
  row=dict(generation=a.generation,family=a.family,count=count,sizes=sizes,workers=a.workers,seconds=elapsed,compose_seconds=composed,first_seconds=first or elapsed,progress=progress,job=job,hashes=digests);results.append(row);Path(a.out).write_text(json.dumps(results,indent=2));print({k:v for k,v in row.items() if k!='hashes'},flush=True)
if __name__=='__main__':main()
