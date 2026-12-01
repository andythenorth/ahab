"""Render standalone primitive vocabulary through the exact vessel shader and kernel.
Reference hull supplies projection, nominal length and beam, but is not visible.
"""
from composer import PRIMITIVES,HULLS,hull_input,ROOT
from render_variants import task,DIRS,rect,SCALE,vehicle_parts,coaming_parts
from ui.sheets import write_sheet
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,html
from PIL import Image

def make(p,h,s):
 n=h['length_px']; B=s['beam']*SCALE; x=n/2;y=B/2;z=s['deck_z']*SCALE;role=p['role'];ch=p.get('chamfer',0);ps=[]
 def box(name,l,w,z,h,window=False):
  ps.append(rect(name,x-l/2,x+l/2,y-B*w/2,y+B*w/2,z,z+h,min(ch,B*w*.12,l*.14),window))
 if role=='funnel':ps.append(dict(name='funnel-0',cylinder=[x,y,z,p['diameter']/2,p['height']],segments=24,fixed=True,smooth=True))
 elif role=='coaming':ps.extend(coaming_parts(x-p['length']/2,x+p['length']/2,y,B*p['width'],z,p['height'],p['wall']))
 elif p.get('construction')=='vehicle-passage':ps.extend(vehicle_parts(x-p['length']/2,x+p['length']/2,y,B*p['width'],z,p['height'],'bidi'))
 elif role=='bridge':
  if p.get('construction')=='direct-helm':box('wheelhouse',p['length'],p['width'],z,p['height'],'barge-helm')
  else:box('bridge-wing',p['length'],p['wing_width'],z,p['wing_height']);box('wheelhouse',p['length']*.78,p['width'],z+p['wing_height']-.12,p['height'],'bridge')
 else:box(role,p['length'],p['width'],z,p['height'],'barge-cabin' if 'barge' in p.get('families',[]) and role=='main' else 'saloon' if role in ('main','upper') else False)
 return dict(id=p['id'],preview_parts=ps,isolated_preview=True,grammar_version=2,window_pitch=4,length_px=n,hull_id=h['id'])

def main():
 out=ROOT/'primitive-previews';out.mkdir(exist_ok=True);groups={};rows=[]
 for p in PRIMITIVES:
  g=p.get('generation',3 if 'roro' in p.get('families',[]) else 2);l=p.get('length',p.get('diameter',3));n=next(x for x in (44,64,80,96,112,128) if l<=x*.84);h=next((h for h in HULLS if h['generation']==g and h['length_px']==n and any(f in h['families'] for f in p.get('families',[]))),None) or next(h for h in HULLS if h['generation']==g and h['length_px']==n);s,idx=hull_input(h);r=make(p,h,s);groups.setdefault(h['id'],(s,idx,[]))[2].append(r);rows.append((p,n))
 jobs=[]
 for hid,(s,idx,rs) in groups.items():dest=out/'raw'/hid;dest.mkdir(parents=True,exist_ok=True);jobs.append((s,idx,rs,DIRS,str(dest)))
 with ProcessPoolExecutor(max_workers=6) as pool:results=list(pool.map(task,jobs))
 for job,res in zip(jobs,results):
  dest=Path(job[-1]);by={}
  for rec in res['records']:by.setdefault(rec['cls'],{})[rec['heading']]=dest/rec['file']
  for pid,paths in by.items():write_sheet(paths,out/(pid+'.png'))
 htmlrows=''.join(f'<tr><td>{html.escape(p["id"])}</td><td>{n} px</td><td><img src="/primitive-previews/{p["id"]}.png" width="900" height="109" alt="{p["id"]}"></td></tr>' for p,n in rows)
 (ROOT/'ui/primitives.html').write_text('<!doctype html><html><meta charset="utf-8"><title>Primitive vocabulary</title><h1>Primitive vocabulary</h1><p><a href="/">Back to generator</a></p><p>Experimental components at native resolution in all eight headings. Reference hull sets beam and projection; hull itself is hidden. Fitted dimensions may differ on another hull.</p><table border="1"><tr><th>Primitive</th><th>Reference hull size</th><th>Sheet</th></tr>'+htmlrows+'</table></html>')
 print(len(rows),'primitive sheets')
if __name__=='__main__':main()
