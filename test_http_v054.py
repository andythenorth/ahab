"""Live generation, inspect, overlay reroll and export regression for fishing."""
import io,subprocess,sys,time,zipfile
from test_http_v05 import get,api,wait,layers
import numpy as np

def check(i):
 a=layers(i);r=a['base'].copy()
 for k in ('house','hatches','gear','masts','windows'):r=np.where(a[k]!=0,a[k],r)
 assert np.array_equal(r,a['composite']);return a
if __name__=='__main__':
 with open('/tmp/ahab054-server.log','w') as log:
  p=subprocess.Popen([sys.executable,'-m','ui','--port','8850','--no-browser','--workers','4'],stdout=log,stderr=log)
  try:
   for _ in range(100):
    try:c=api('/api/catalog');break
    except OSError:time.sleep(.1)
   assert c['families']['trawler']=='Fishing vessel' and len([h for h in c['hulls'] if h.get('fishing')])==11
   assert b'Fishing vessel vocabulary' in get('/fishing');assert len(get('/fishing-review'))>1000
   q=dict(family='trawler',size='all',count=1,seed=1024,hull='auto',all_headings=False,overlays=dict(hatches=True,gear=True,masts=False),deck_colour='warm')
   for g in (2,3):
    s=wait(api('/api/generate',dict(q,generation=g)));assert len(s['items'])==4
    for i in s['items']:assert i['recipe']['fishing'] and i['sheet_size']==[273,86];check(i)
    print('PASS full range Gen',g,flush=True)
   i=s['items'][0];ref=dict(run=s['id'],id=i['recipe']['id']);full=wait(api('/api/inspect',ref))['items'][0];a=check(full);assert full['sheet_size']==[900,109] and len(full['images'])==8
   v=wait(api('/api/reroll-overlay',dict(ref,layer='windows',seed=23,all_headings=True)))['items'][0];b=check(v);assert v['recipe']['window_style']!=i['recipe']['window_style'];assert np.array_equal(a['no-windows'],b['no-windows'])
   gear=wait(api('/api/reroll-overlay',dict(ref,layer='gear',seed=1,all_headings=True)))['items'][0];check(gear);assert gear['recipe']['gear_seed']==1 and gear['recipe']['house']==i['recipe']['house']
   r=wait(api('/api/reroll',dict(ref,seed=19,keep_hull=True)))['items'][0];check(r);assert r['recipe']['hull_id']==i['recipe']['hull_id']
   ex=wait(api('/api/export',dict(items=[ref])));z=zipfile.ZipFile(io.BytesIO(get(ex['download'])));assert z.testzip() is None and 'vocabulary/fishing.json' in z.namelist()
   print('PASS inspect, overlay rerolls, hull lock, export',flush=True)
   for f,g,n,h in [('trawler',3,64,'trawler-g3-64-v1'),('gcv',2,44,'auto'),('hover-freight',3,96,'auto')]:
    s=wait(api('/api/generate',dict(q,family=f,generation=g,size=n,hull=h)));assert len(s['items'])==1;print('PASS regression',f,h,flush=True)
  finally:p.terminate();p.wait(timeout=10)
