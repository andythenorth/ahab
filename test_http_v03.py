"""Run against a locally launched 0.3 server; no GUI browser needed."""
import urllib.request,json,time,io,zipfile,sys
from PIL import Image
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8769'
def get(path):return urllib.request.urlopen(BASE+path,timeout=30).read()
def api(path,data=None):
 req=urllib.request.Request(BASE+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'});return json.load(urllib.request.urlopen(req,timeout=30))
def wait(j):
 for _ in range(450):
  r=api('/api/job/'+j['job']);
  if r['status']=='complete':return r
  if r['status']=='error':raise RuntimeError(r['error'])
  time.sleep(.3)
 raise TimeoutError(j)
cat=api('/api/catalog');assert len(cat['families'])==10 and len(cat['hulls'])==68;assert b'0.3' in get('/');assert b'Hull vocabulary' in get('/hulls');assert b'special-barge-coaming-72' in get('/primitives')
last=None
for g,f,expected,hull in [(3,'roro',6,'auto'),(3,'bidi',6,'auto'),(2,'barge',6,'auto'),(3,'barge',6,'auto'),(2,'trawler',4,'auto'),(3,'trawler',4,'auto'),(2,'mail',6,'continuous'),(3,'packet',6,'continuous')]:
 s=wait(api('/api/generate',dict(generation=g,family=f,size='all',count=1,seed=1999,strength=1,hull=hull,all_headings=False)));assert s['done']==expected;assert len(s['items'])==expected
 for it in s['items']:
  im=Image.open(io.BytesIO(get(it['sheet'])));assert im.size==(273,86) and im.mode=='P';assert set(it['images'])=={'SW','S'}
 print('full range',g,f,expected,flush=True)
 if f=='bidi':last=s
item=last['items'][0];r=item['recipe'];ref=dict(run=last['id'],id=r['id']);full=wait(api('/api/inspect',ref));assert len(full['items'][0]['images'])==8;assert Image.open(io.BytesIO(get(full['items'][0]['sheet']))).size==(900,109)
roll=wait(api('/api/reroll',{**ref,'seed':98214,'keep_hull':True,'all_headings':False}));assert roll['items'][0]['recipe']['hull_id']==r['hull_id'];assert roll['items'][0]['recipe']['seed']==98214
exp=wait(api('/api/export',{'items':[ref]}));z=zipfile.ZipFile(io.BytesIO(get(exp['download'])));assert z.testzip() is None;assert 'vocabulary/grammars.json' in z.namelist();assert any(k.endswith('components.png') for k in z.namelist());assert any(k.endswith('mesh.npz') for k in z.namelist());print('inspect, fixed-hull reroll, export passed; export',len(z.namelist()),'files',flush=True)
