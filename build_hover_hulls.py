"""Offline authoring only; freezes hovercraft bases. Never called by UI."""
from pathlib import Path
import json,hashlib,copy,argparse
import hovercraft as hc
from PIL import Image
parser=argparse.ArgumentParser();parser.add_argument('--prior',type=Path,help='Optional v3 study results for pixel comparison');args=parser.parse_args()
ROOT=hc.ROOT;catalog=ROOT/'vocabulary/hulls/catalog.json';existing=json.loads(catalog.read_text());assert not any(h.get('hover') for h in existing)
# Existing eight study hulls, plus four larger conventional and six independent industrial platforms.
original=hc.hb.RECIPES
extra=[]
for L,B,corner,tag in [(112,36,.30,'coastal'),(112,44,.19,'channel'),(128,40,.30,'coastal'),(128,48,.19,'channel'),(44,24,.13,'platform'),(64,30,.12,'platform'),(80,34,.13,'platform'),(96,38,.12,'platform'),(112,44,.12,'platform'),(128,48,.12,'platform')]:
 r=copy.deepcopy(original[1]);r.update(id=f'{L}-{tag}',L=L,B=B,corner=corner);extra.append(r)
for r in original+extra:
 L,B=r['L'],r['B'];archetype='platform' if r['id'].endswith('platform') else 'rounded' if r['corner']>.25 else 'broad';hid='hover-g3-'+r['id'].lower();p=ROOT/'vocabulary/hulls'/hid;p.mkdir(exist_ok=False)
 spec={'hover_base':r,'length_px':L,'beam_px':B,'geometry':'horizontal contours, frozen skirt/rigid hull/deck','generation':3};(p/'spec.json').write_text(json.dumps(spec,indent=2));(p/'headings.json').write_text(json.dumps({d:hc.scale(d) for d in hc.hb.HEAD},indent=2))
 base=hc.hb.compile_faces(hc.hb.build(r)[0]);hc.mesh_save(base,p/'mesh.npz');a={}
 for d in hc.hb.HEAD:
  im,*_=hc.hs.shade(r,base,d,hc.scale(d));hc.hb.save(im,p/(d+'.png'));a[d]=im
 # Verify original base pixels against previous study (same shader).
 if r in original and args.prior:
  import numpy as np
  for d in hc.hb.HEAD:
   prior=np.asarray(Image.open(args.prior/r['id']/(d+'-base.png')))
   assert np.array_equal(a[d],prior),(r['id'],d)
 families=list(hc.FAMILIES) if archetype!='platform' else ['hover-utility','hover-freight']
 h={'id':hid,'generation':3,'length_px':L,'status':'study anchor — provisional' if r in original else 'trial — new platform' if archetype=='platform' else 'trial — large derivative','description':f'{archetype} hovercraft, {B}px beam'+(' — widened review cells' if B>28 else ''),'families':families,'archetype':'hover-'+archetype,'hover':True,'beam_px':B,'wide_review':B>28,'sha256':{q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in p.iterdir() if q.is_file()}}
 existing.append(h)
 slots,size=hc.row_layout(r,list(hc.hb.HEAD));canvas=Image.new('P',size,255);canvas.putpalette(hc.hb.PAL)
 for d,x,w,hh in slots:
  l,t,rr,b=hc.hb.bounds(a[d]);assert rr-l<=w and b-t<=hh;cx=max(rr-w,min(l,(128-w)//2));cy=max(b-hh,min(t,{89:33,78:37,66:41,56:44,48:46}[hh]));canvas.paste(Image.fromarray(a[d],'P').crop((cx,cy,cx+w,cy+hh)),(int(x),10))
 out=ROOT/'review/v03/hulls'/f'{hid}.png';out.parent.mkdir(parents=True,exist_ok=True);canvas.save(out)
 print(hid,flush=True)
catalog.write_text(json.dumps(existing,indent=2));(ROOT/'vocabulary/hovercraft.json').write_text(json.dumps(dict(cockpits=hc.COCKPITS,saloons=hc.SALOONS,propulsion=hc.FAN_TYPES,windows=hc.WINDOWS,layouts=hc.LAYOUTS,material_ramps=hc.hs.PAINT),indent=2))
