"""Complete opposite views and study genuine open tanker bridge support. Native Ahab renderer."""
from study import *
import study
from src.render_variants import rect

def extra(n,out):
 deck_gear.make=study.equipment;root=Path(out)/str(n);s=json.loads((root/'spec.json').read_text());idx=json.loads((root/'headings.json').read_text());rs=json.loads((root/'recipes.json').read_text());a=[r for r in rs if r['id'].endswith('-A')]
 task((s,idx,a,['E','SE','W','NW'],root/'revised'));print(n,'opposite headings done',flush=True)
 if n not in (64,96,128):return
 source=next(r for r in rs if r['id']=='tanker-B');variants=[];B=s['beam']*SCALE;yc=B/2;z=s['deck_z']*SCALE
 for style in ('C','D'):
  r=copy.deepcopy(source);r['id']='tanker-'+style;parts=r['preview_parts'];island=next(p for p in parts if p['name']=='island');a,b,lo,hi,z0,z1=island['box'];parts.remove(island)
  # Two side supports, open central longitudinal trunk passage, broad roof plate.
  width=B*(.86 if style=='C' else .91);clear=B*.60;top=z+3.9 if style=='C' else z+4.65
  cap=rect('bridge-platform',a,b,yc-width/2,yc+width/2,top-.85,top,.12)
  cap['house_decals']={'roof':'deck'}
  aa=a+.5;bb=b-.5
  for tag,y0,y1 in [('port',yc-width/2,yc-clear/2),('starboard',yc+clear/2,yc+width/2)]:
   p=rect('bridge-support-'+tag,aa,bb,y0,y1,z-.12,top-.79,.12);p['house_decals']={'glazing':'cabin'} if style=='D' else {};parts.append(p)
  parts.append(cap);wh=next(p for p in parts if p['name']=='wheelhouse');delta=top-z1;wh['box'][4]+=delta;wh['box'][5]+=delta
  r['house_graph']=graph_from_parts(r,parts,dict(support=[['bridge-platform','wheelhouse']],portal_clear_width=clear,portal_clear_height=top-.85-z));variants.append(r)
 (root/'portal-recipes.json').write_text(json.dumps(variants,indent=2));task((s,idx,variants,['SW','S','NE','N'],root/'portal'));print(n,'portal done',flush=True)

def rake(n,out):
 deck_gear.make=study.equipment;root=Path(out)/str(n);idx=json.loads((root/'headings.json').read_text());s=json.loads((root/'spec.json').read_text());r=next(r for r in json.loads((root/'recipes.json').read_text()) if r['id']=='gcv-A')
 for label,rake_px in [('plumb',0.),('slight',s['bow_rake_ratio']*n),('original',.018*n)]:
  sp=copy.deepcopy(s);sp['bow_rake_ratio']=rake_px/n;dst=Path(out)/'rake'/label;dst.mkdir(parents=True,exist_ok=True);(dst/'spec.json').write_text(json.dumps(sp,indent=2));task((sp,idx,[r],['SW','S'],dst))
 print('rake complete',flush=True)

def review2(out):
 sheet(out,[(n,head) for n in (64,96,128) for head in ('SW','S')],[('Solid A','revised','tanker','A'),('Solid B','revised','tanker','B'),('Open C','portal','tanker','C'),('Open D','portal','tanker','D')],'tanker-portal')
 sheet(out,[(n,head) for n in SIZES for head in ('E','SE','W','NW')],[(f,'revised',f,'A') for f in ('gcv','bulker','tanker')],'opposite-headings')
 out=Path(out);im=Image.new('RGB',(480,142),(213,220,224));d=ImageDraw.Draw(im)
 for j,label in enumerate(('plumb','slight','original')):
  d.text((j*160+10,3),label,fill='black')
  for i,head in enumerate(('SW','S')):
   p=out/'rake'/label/'sprites/g2/P-adaptive/pixel-hints'/f'gcv-A-96-{head}.png'
   if p.exists():
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(j*160+(160-a.width)//2,20+i*60+(60-a.height)//2),a)
 im.resize((960,284),Image.Resampling.NEAREST).save(out/'rake-comparison-2x.png')
if __name__=='__main__':
 out=sys.argv[1]
 if len(sys.argv)==2:
  with ProcessPoolExecutor(max_workers=5) as p:
   fs=[p.submit(extra,n,out) for n in SIZES]+[p.submit(rake,96,out)]
   for f in fs:f.result()
 review2(out)
