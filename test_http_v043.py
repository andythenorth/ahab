"""Live API check of decal-only reroll and export."""
import io,json,sys,time,urllib.request,zipfile,subprocess
from PIL import Image
import numpy as np
BASE='http://127.0.0.1:8843'
def get(p):return urllib.request.urlopen(BASE+p,timeout=30).read()
def api(p,d=None):return json.load(urllib.request.urlopen(urllib.request.Request(BASE+p,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'}),timeout=30))
def wait(j):
 for _ in range(600):
  s=api('/api/job/'+j['job'])
  if s['status']=='error':raise RuntimeError(s['error'])
  if s['status']=='complete':return s
  time.sleep(.2)
 raise TimeoutError(j)
def layers(it):return {k:np.asarray(Image.open(io.BytesIO(get(v)))) for k,v in it['layer_sheets'].items()}
if __name__=='__main__':
 with open('/tmp/ahab043-server.log','w') as log:
  p=subprocess.Popen([sys.executable,'-m','ui','--port','8843','--no-browser','--workers','2'],stdout=log,stderr=log)
  try:
   for _ in range(100):
    try:api('/api/catalog');break
    except OSError:time.sleep(.1)
   assert b'0.4.3' in get('/') and b'Reroll windows' in get('/')
   q=dict(generation=3,family='barge',size=112,count=3,seed=1024,hull='archetype:rhine',all_headings=True,overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm')
   s=wait(api('/api/generate',q));assert len(s['items'])==3;assert len({i['recipe']['helm_window_style'] for i in s['items']})==3
   it=s['items'][0];old=it['recipe'];ref=dict(run=s['id'],id=old['id']);orig=layers(it)
   t=wait(api('/api/reroll-overlay',dict(ref,layer='windows',seed=4324,all_headings=True)));v=t['items'][0];new=v['recipe'];assert new['helm_window_style']!=old['helm_window_style'];assert all(new[k]==old[k] for k in old if k!='helm_window_style');assert v['geometry']==it['geometry'];assert v['equipment_geometry']==it['equipment_geometry']
   a=layers(v);assert not np.array_equal(a['composite'],orig['composite']);assert np.array_equal(a['composite']!=0,orig['composite']!=0)
   for k in ('funnel','hatches','gear','masts'):assert np.array_equal(a[k],orig[k])
   rr=dict(run=t['id'],id=new['id']);exp=wait(api('/api/export',{'items':[rr]}));z=zipfile.ZipFile(io.BytesIO(get(exp['download'])));assert z.testzip() is None;assert json.loads(z.read('recipes.json'))[0]['helm_window_style']==new['helm_window_style'];print('PASS: live generation, decal-only reroll and eight-heading export',flush=True)
  finally:p.terminate();p.wait(timeout=10)
