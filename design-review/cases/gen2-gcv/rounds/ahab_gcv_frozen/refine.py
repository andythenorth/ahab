from compact import *

def refined_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=compact_paint(pixels,hits,normals,world,parts,landing,**kw)
 yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.9);d=p.get('gcv_paint',{})
  if p['name']=='wheelhouse':
   side=v&~roof&~windows&~np.isin(pixels,[1,94,183]);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int);pixels[side]=np.asarray([11,13,14])[shade[side]]
  elif d and d['kind'] in ('base','casing'):
   outline=np.asarray(d['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y);inside=roof&(edge>=d['inset']);pixels[inside]=np.asarray([8,9])[(xx[inside]+yy[inside])%2]
 return windows

def run_refine(n,out):
 root=Path(out)/str(n);s=json.loads((root/'spec.json').read_text());idx=json.loads((root/'headings.json').read_text());rs=[]
 for r in json.loads((root/'recipes.json').read_text()):
  if r['id'] not in ('gcv-G','gcv-H'):continue
  r['id']+='2';parts=r['preview_parts'];by={p['name']:p for p in parts};base=by['accommodation'];wh=by['wheelhouse'];f=by['funnel-1'];rise=.45 if n==64 else 1.15
  base['box'][5]+=rise;wh['box'][4]+=rise;wh['box'][5]+=rise;f['cylinder'][2]+=rise;f['cylinder'][4]+=2.1 if n<=64 else 3.2
  # The H funnel is still on the main accommodation deck, not on the lower step.
  layout=r['house_graph']['layout'];layout['bridge_floor']+=rise;layout['bridge_roof']+=rise;r['house_graph']=graph_from_parts(r,parts,layout);build_resolved_parts(r['house_graph']);rs.append(r)
 (root/'refine-recipes.json').write_text(json.dumps(rs,indent=2));deck_gear.make=neutral;render_variants.paint_faces=refined_paint;task((s,idx,rs,['SW','S'],root/'refine'));print(n,'refine done',flush=True)

def sheet(out):
 out=Path(out);cw=148;rh=65;lw=58
 im=Image.new('RGB',(lw+5*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im)
 for j,(m,lab) in enumerate(zip(('gen3','G','G2','H','H2'),('Gen 3 / baseline','G / original','G2 / raised bridge','H / original','H2 / raised bridge'))):
  d.text((lw+j*cw+4,5),lab,fill='black')
  for i,(n,h) in enumerate((n,h) for n in (64,96,128) for h in ('SW','S')):
   d.text((5,24+i*rh+18),f'{n} {h}',fill='black');kind='control/sprites/g3' if m=='gen3' else 'refine/sprites/g2' if m.endswith('2') else 'native/sprites/g2';p=out/str(n)/kind/'P-adaptive/pixel-hints'/f'gcv-{m}-{n}-{h}.png'
   if p.exists():
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,24+i*rh+(rh-a.height)//2),a)
 im.save(out/'refinement-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/'refinement-2x.png')
if __name__=='__main__':
 out=sys.argv[1]
 with ProcessPoolExecutor(max_workers=3) as ex:list(ex.map(run_refine,(64,96,128),[out]*3))
 sheet(out)
