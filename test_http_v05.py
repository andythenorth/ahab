"""Live hovercraft UI/API smoke tests, including one conventional vessel."""
import io,json,time,urllib.request,subprocess,sys,zipfile
from PIL import Image
import numpy as np
BASE='http://127.0.0.1:8850'
def get(p):return urllib.request.urlopen(BASE+p,timeout=30).read()
def api(p,d=None):return json.load(urllib.request.urlopen(urllib.request.Request(BASE+p,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'}),timeout=30))
def wait(j):
 for _ in range(900):
  s=api('/api/job/'+j['job'])
  if s['status']=='error':raise RuntimeError(s['error'])
  if s['status']=='complete':return s
  time.sleep(.2)
 raise TimeoutError(j)
def layers(it):return {k:np.asarray(Image.open(io.BytesIO(get(v)))) for k,v in it['layer_sheets'].items()}
def check(it):
 a=layers(it);r=a['base'].copy()
 for k in ('cabin','propulsion','cargo','vents','windows'):r=np.where(a[k]!=0,a[k],r)
 assert np.array_equal(r,a['composite']);assert np.array_equal(np.where(a['windows']!=0,a['windows'],a['no-windows']),a['composite']);return a
if __name__=='__main__':
 with open('/tmp/ahab05-server.log','w') as log:
  p=subprocess.Popen([sys.executable,'-m','ui','--port','8850','--no-browser','--workers','4'],stdout=log,stderr=log)
  try:
   for _ in range(100):
    try:c=api('/api/catalog');break
    except OSError:time.sleep(.1)
   assert b'0.5' in get('/') and b'Hoverzellepin vocabulary' in get('/hovercraft');assert len([h for h in c['hulls'] if h.get('hover')])==18
   qs=dict(generation=3,size='all',count=1,seed=1024,hull='auto',all_headings=False,overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm')
   for f in ('hover-pax','hover-utility','hover-freight'):
    s=wait(api('/api/generate',dict(qs,family=f)));assert len(s['items'])==6;assert {i['recipe']['length_px'] for i in s['items']}=={44,64,80,96,112,128}
    for i in s['items']:check(i);assert i['sheet_size']==([273,98] if i['recipe']['B']>28 else [273,86])
    print('PASS full range',f,flush=True)
   it=next(i for i in s['items'] if i['recipe']['length_px']==128);ref=dict(run=s['id'],id=it['recipe']['id']);t=wait(api('/api/inspect',ref));v=t['items'][0];orig=check(v);assert len(v['images'])==8 and v['sheet_size'][0]>900
   u=wait(api('/api/reroll-overlay',dict(ref,layer='windows',seed=123,all_headings=True)));new=u['items'][0];after=check(new);assert new['recipe']['window_style']!=it['recipe']['window_style'];assert all(new['recipe'][k]==it['recipe'][k] for k in it['recipe'] if k!='window_style');assert all(np.array_equal(orig[k],after[k]) for k in ('base','cabin','propulsion','cargo','vents','no-decals'))
   z=wait(api('/api/reroll',dict(ref,seed=528,keep_hull=True)));assert z['items'][0]['recipe']['hull_id']==it['recipe']['hull_id'];check(z['items'][0]);ex=wait(api('/api/export',{'items':[ref]}));zz=zipfile.ZipFile(io.BytesIO(get(ex['download'])));assert zz.testzip() is None and 'vocabulary/hovercraft.json' in zz.namelist();print('PASS inspect, window reroll, fixed hull reroll, wide export',flush=True)
   old=wait(api('/api/generate',dict(qs,family='gcv',generation=2,size=44)));assert len(old['items'])==1 and 'base' in old['items'][0]['layer_sheets'];print('PASS conventional freight regression',flush=True)
  finally:p.terminate();p.wait(timeout=10)
