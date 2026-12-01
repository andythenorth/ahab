"""Live server regression: generate, reroll layers independently, inspect, export."""
import io,json,sys,time,urllib.request,zipfile
from PIL import Image
import numpy as np
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8742'
def get(p):return urllib.request.urlopen(BASE+p,timeout=30).read()
def api(p,d=None):return json.load(urllib.request.urlopen(urllib.request.Request(BASE+p,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'}),timeout=30))
def wait(j):
 for _ in range(600):
  s=api('/api/job/'+j['job'])
  if s['status']=='error':raise RuntimeError(s['error'])
  if s['status']=='complete':return s
  time.sleep(.2)
 raise TimeoutError(j)
def check(it,size):
 layers={k:np.asarray(Image.open(io.BytesIO(get(v)))) for k,v in it['layer_sheets'].items()};comp=layers['base'].copy()
 assert np.array_equal(np.where(layers['funnel']!=0,layers['funnel'],layers['base-no-funnel']),comp)
 for A,B,w,c in it['equipment_geometry']['mast_lines']:assert sum(abs(x-y)>1e-8 for x,y in zip(A,B))==1
 assert 'rigging' not in it['recipe']['overlays']
 for k in ('hatches','gear','masts'):comp=np.where(layers[k]!=0,layers[k],comp)
 assert np.array_equal(comp,layers['composite']);assert layers['composite'].shape==size
 return layers
cat=api('/api/catalog');assert len(cat['hulls'])==98;assert b'0.4.2' in get('/') and b'id="rigging"' not in get('/');assert b'Equipment vocabulary' in get('/equipment') and b'mast-and-stay' not in get('/equipment');assert b'barge-g3-128-v2' in get('/hulls')
settings=dict(count=1,seed=4104,strength=1,hull='auto',all_headings=False,overlays=dict(hatches=True,gear=True,masts=True,rigging=True),deck_colour='warm')
for g,f,count in [(2,'barge',6),(3,'barge',6),(3,'bidi',6),(3,'roro',6),(3,'trawler',4)]:
 s=wait(api('/api/generate',dict(settings,generation=g,family=f,size='all')));assert len(s['items'])==count
 for it in s['items']:
  check(it,(86,273))
  if f=='barge':assert it['recipe']['hull_id'].endswith('-v3')
 print('full range',g,f,count,flush=True)
s=wait(api('/api/generate',dict(settings,generation=3,family='packet',size=112)));it=s['items'][0];orig=check(it,(86,273));ref=dict(run=s['id'],id=it['recipe']['id']);
for layer,key in [('hatches','hatch_seed'),('gear','gear_seed'),('masts','mast_seed')]:
 rr=wait(api('/api/reroll-overlay',dict(ref,layer=layer,seed=29381)));r=rr['items'][0];a=check(r,(86,273));assert r['geometry']==it['geometry'];assert r['recipe']['hull_id']==it['recipe']['hull_id'];assert r['recipe'][key]==29381;assert np.array_equal(orig['base'],a['base']);
 for other in ('hatches','gear_lines','mast_lines','gear_solids'):
  if (layer=='hatches' and other=='hatches') or (layer=='gear' and other.startswith('gear')) or (layer=='masts' and other=='mast_lines'):continue
  assert r['equipment_geometry'][other]==it['equipment_geometry'][other],other
 print('independent reroll',layer,flush=True)
full=wait(api('/api/inspect',ref));check(full['items'][0],(109,900));assert len(full['items'][0]['images'])==8
exp=wait(api('/api/export',{'items':[ref]}));z=zipfile.ZipFile(io.BytesIO(get(exp['download'])));assert z.testzip() is None
for k in ('base','base-no-funnel','funnel','hatches','gear','masts','composite'):assert any(n.endswith('/overlay-rows/'+n.split('/overlay-rows/')[-1]) and n.endswith('/'+k+'.png') for n in z.namelist() if '/overlay-rows/' in n)
print('inspect + aligned indexed export',len(z.namelist()),'files',flush=True)
# Check full-range archetype and fixed-hull/overlay reroll.
s=wait(api('/api/generate',dict(settings,generation=3,family='barge',size='all',hull='archetype:peniche',count=1)));assert len(s['items'])==6
for it in s['items']:assert '-peniche-' in it['recipe']['hull_id'];check(it,(86,273))
it=next(i for i in s['items'] if i['recipe']['length_px']==64);ref=dict(run=s['id'],id=it['recipe']['id']);new=wait(api('/api/reroll',dict(ref,seed=442,keep_hull=True)))['items'][0];assert new['recipe']['hull_id']==it['recipe']['hull_id'];check(new,(86,273))
new=wait(api('/api/reroll-overlay',dict(ref,layer='hatches',seed=123)))['items'][0];assert new['geometry']==it['geometry'];check(new,(86,273))
full=wait(api('/api/inspect',ref));check(full['items'][0],(109,900));assert len(full['items'][0]['images'])==8
print('archetype selection, fixed hull reroll, hatch reroll and full inspection passed',flush=True)
