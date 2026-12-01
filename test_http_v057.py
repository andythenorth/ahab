"""Live deck cargo UI/API smoke test."""
import io,subprocess,sys,time,zipfile,urllib.error
import numpy as np
from test_http_v05 import get,api,wait,layers

def check(i):
 a=layers(i);r=a['base'].copy()
 for k in ('house','gear','cargo','windows'):r=np.where(a[k]!=0,a[k],r)
 assert np.array_equal(r,a['composite']);assert np.array_equal(np.where(a['windows']!=0,a['windows'],a['no-windows']),a['composite']);return a
if __name__=='__main__':
 with open('/tmp/ahab057-server.log','w') as log:
  p=subprocess.Popen([sys.executable,'-m','ui','--port','8850','--no-browser','--workers','4'],stdout=log,stderr=log)
  try:
   for _ in range(100):
    try:c=api('/api/catalog');break
    except OSError:time.sleep(.1)
   assert c['families']['deck-cargo']=='Deck cargo vessel';assert b'0.5.7' in get('/');assert b'Deck cargo vocabulary' in get('/deck-cargo');assert len(get('/deck-cargo-review/gen4-1x.png'))>1000
   q=dict(family='deck-cargo',size='all',count=1,seed=1024,hull='auto',all_headings=False,overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm')
   for g in (3,4):
    s=wait(api('/api/generate',dict(q,generation=g)));assert len(s['items'])==6;assert {i['recipe']['length_px'] for i in s['items']}=={44,64,80,96,112,128}
    for i in s['items']:assert i['recipe']['deck_cargo'] and i['sheet_size']==[273,86] and not i['recipe']['overlays']['masts'];check(i)
    print('PASS full range Gen',g,flush=True)
   i=next(i for i in s['items'] if i['recipe']['length_px']==96);ref=dict(run=s['id'],id=i['recipe']['id']);full=wait(api('/api/inspect',ref))['items'][0];a=check(full);assert full['sheet_size']==[900,109] and len(full['images'])==8
   for layer in ('windows','hatches','gear'):
    v=wait(api('/api/reroll-overlay',dict(ref,layer=layer,seed=23,all_headings=True)))['items'][0];b=check(v);assert v['recipe'][{'windows':'window_style','hatches':'cargo_style','gear':'gear'}[layer]]!=i['recipe'][{'windows':'window_style','hatches':'cargo_style','gear':'gear'}[layer]]
    if layer=='windows':assert np.array_equal(a['no-windows'],b['no-windows'])
   r=wait(api('/api/reroll',dict(ref,seed=19,keep_hull=True)))['items'][0];check(r);assert r['recipe']['hull_id']==i['recipe']['hull_id']
   ex=wait(api('/api/export',dict(items=[ref])));z=zipfile.ZipFile(io.BytesIO(get(ex['download'])));assert z.testzip() is None and 'vocabulary/deck-cargo.json' in z.namelist()
   print('PASS inspect, three overlay rerolls, hull lock, export',flush=True)
   for f,g,n in [('trawler',3,64),('gcv',2,44),('hover-freight',3,96)]:
    s=wait(api('/api/generate',dict(q,family=f,generation=g,size=n)));assert len(s['items'])==1;print('PASS regression',f,flush=True)
  finally:p.terminate();p.wait(timeout=10)
