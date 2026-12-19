"""Render native sprites and audit the reserved funnel livery. Run from repository root.
Usage: python -m tools.verify_funnel_livery OUT [sample|barge|catalog]
"""
import sys,json,tempfile,traceback,hashlib,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from ui.__main__ import overlay_options
from src.house_design.material_profiles import FUNNEL_RESERVED,historical_funnel_livery
from src.house_design.palette_ownership import rendered_ownership
from src.vessels import fishing,deck_cargo,hovercraft,fishing_geometry,deck_cargo_geometry,steam_working
from src.palette import load_palette
from contextlib import nullcontext
RANGE=FUNNEL_RESERVED;PAL=load_palette()
def arr(p):
 with Image.open(p) as im:
  assert im.mode=='P' and im.getpalette()[:768]==PAL and im.info.get('transparency',0)==0, str(p)
  return np.array(im)
def go(r,root,legacy):
 capt={};replacements=[]
 for mod in (fishing_geometry,deck_cargo_geometry,steam_working):
  old=mod.paint
  def wrapper(*args,_old=old,**kwargs):
   ans=_old(*args,**kwargs)
   if kwargs.get('with_surface_data') and not kwargs.get('surface_data'):
    ids,n,loc,names=ans[2];capt[args[2]]=np.isin(ids,[i for i,x in enumerate(names,1) if x=='stack'])
   return ans
  replacements.append((mod,old));mod.paint=wrapper
 result={}
 try:
  with historical_funnel_livery() if legacy else nullcontext():
   if r.get('hover') or r.get('fishing') or r.get('deck_cargo'):
    mod=hovercraft if r.get('hover') else fishing if r.get('fishing') else deck_cargo
    mod.render(r,DIRS,root)
    for hd in DIRS:
     b=arr(root/f'{hd}-composite.png');path=root/f'{hd}-pixel-hinted.png';a=arr(path) if path.exists() else b
     mask=np.zeros_like(a,bool) if r.get('hover') else capt[hd]
     result[hd]=(b,a,mask)
   else:
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));res=task((s,idx,[r],DIRS,root))
    for rec in res['records']:
     b=arr(root/rec['file']);a=arr(root/rec.get('pixel_hint_applied',rec['file']));parts=res['geometry'][f"{rec['cls']}/{rec['variant']}"];own=rendered_ownership(root,rec,parts)
     if any((p.get('name','').startswith('funnel') and 'cylinder' in p) or p.get('house_decals',{}).get('role')=='stack' for p in parts):
      assert own is not None, 'Missing conventional funnel ownership evidence'
     mask=np.zeros_like(a,bool) if own is None else own[1]
     result[rec['heading']]=(b,a,mask)
 finally:
  for mod,old in replacements:mod.paint=old
 assert set(result)==set(DIRS)
 return result
def case(args, output=None):
 g,f,n,seed,i,deck,pair=args;key=f'{g}-{f}-{n}-{seed}-{i}-{deck}';row={'case':key}
 try:
  r=overlay_options(generate(g,f,n,'auto',seed,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':deck});row.update(hull=r['hull_id'],architecture=r.get('architecture'),recipe=r,headings={})
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);after=go(r,root/'new',False);before=go(r,root/'old',True) if pair else None
   for hd,(b,a,m) in after.items():
    red=np.isin(a,RANGE);bred=np.isin(b,RANGE)
    rr=dict(owned=int(m.sum()),red=int(red.sum()),reserved_outside=int((red&~m).sum()),base_reserved_outside=int((bred&~m).sum()),other_chromatic=sorted(set(int(x) for x in np.unique(a[m]) if x not in RANGE and len(set(PAL[int(x)*3:int(x)*3+3]))>1)),sha256=hashlib.sha256(a.tobytes()).hexdigest())
    if before:
     ob,oa,om=before[hd];changed=a!=oa;bc=b!=ob
     rr.update(changed=int(changed.sum()),changed_outside=int((changed&~m).sum()),base_changed_outside=int((bc&~m).sum()),silhouette=int(((a!=0)!=(oa!=0)).sum()),base_silhouette=int(((b!=0)!=(ob!=0)).sum()),ownership_changed=int((m!=om).sum()),old_reserved_outside=int((np.isin(oa,RANGE)&~om).sum()),old_sha256=hashlib.sha256(oa.tobytes()).hexdigest())
     if output is not None and hd in ('SW','E'):
      dest=Path(output)/'samples'/key;dest.mkdir(parents=True,exist_ok=True)
      for label,px in [('baseline',oa),('red',a),('diff',np.where(changed,184,0).astype(np.uint8))]:
       im=Image.fromarray(px,'P');im.putpalette(PAL);im.save(dest/f'{hd}-{label}.png',transparency=0)
    row['headings'][hd]=rr
  row['status']='ok'
 except Exception as e:row.update(status='error',error=repr(e),traceback=traceback.format_exc())
 return row
if __name__=='__main__':
 OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
 cases=sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families']})
 if len(sys.argv)>2 and sys.argv[2]=='sample':
  samples=[('2', 'bulker', '128', '23', '1'), ('2', 'bulker', '96', '19', '0'), ('2', 'gcv', '128', '23', '1'), ('2', 'gcv', '80', '19', '0'), ('2', 'packet', '128', '19', '0'), ('2', 'reefer', '80', '19', '0'), ('2', 'tanker', '128', '23', '1'), ('2', 'tanker', '80', '19', '0'), ('3', 'gcv', '128', '19', '0'), ('3', 'roro', '96', '19', '0'), ('3', 'ropax', '80', '19', '0'), ('2', 'gcv', '44', '19', '0'), ('2', 'packet', '96', '23', '1'), ('2', 'reefer', '128', '23', '1')];cases=[(int(g),f,int(n),int(s),int(i),'warm',True) for g,f,n,s,i in samples];cases += [(2,'trawler',96,19,0,'warm',True),(2,'deck-cargo',64,19,0,'warm',True),(3,'trawler',80,19,0,'warm',True),(3,'deck-cargo',96,19,0,'warm',True),(4,'deck-cargo',128,19,0,'grey',True),(4,'gcv',128,19,0,'grey',True),(3,'ropax',128,19,0,'grey',True)]
 elif len(sys.argv)>2 and sys.argv[2]=='barge':cases=[(*c,19,0,'warm',True) for c in cases if c[1]=='barge']
 else:cases=[(*c,19,0,'warm',False) for c in cases]
 with ProcessPoolExecutor(max_workers=int(os.environ.get("AHAB_AUDIT_WORKERS", "4"))) as p:
  futures={p.submit(case,c,OUT):c for c in cases}
  failed=False
  for future in as_completed(futures):
   r=future.result();(OUT/(r['case']+'.json')).write_text(json.dumps(r,indent=1));print(r['case'],r['status'],sum(x['reserved_outside']+x['base_reserved_outside'] for x in r.get('headings',{}).values()),r.get('error',''),flush=True)
   failed |= r['status']!='ok' or any(x['reserved_outside'] or x['base_reserved_outside'] or x['other_chromatic'] or x.get('changed_outside',0) or x.get('base_changed_outside',0) or x.get('silhouette',0) or x.get('base_silhouette',0) or x.get('ownership_changed',0) for x in r.get('headings',{}).values())
  sys.exit(int(failed))
