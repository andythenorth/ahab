"""Native face-decal study for raised upper hull parts (no alternate rasteriser)."""
from study import *
import study
from src import render_variants
from src.house_design.decals import _interior
native_paint=render_variants.paint_faces

def paint(pixels,hits,normals,world,parts,landing,**kw):
 result=native_paint(pixels,hits,normals,world,parts,landing,**kw)
 yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  if p['name'] not in ('forecastle','poop'):continue
  roof=(hits==i)&(normals[...,2]>.90)
  # Ahab's semantic deck palette + one-pixel hull lip, using existing native hit masks.
  inside=_interior(roof)
  pixels[roof]=141
  pixels[inside]=71+((xx[inside]+yy[inside])%2)
  # Small decks can have no 4-connected interior; retain a narrow visible deck strip.
  if not inside.any():
   cy=world[...,1];centre=(p['box'][2]+p['box'][3])/2
   core=roof&(np.abs(cy-centre)<max(.4,(p['box'][3]-p['box'][2])*.22))
   pixels[core]=71+((xx[core]+yy[core])%2)
 return result

def run3(n,out):
 deck_gear.make=study.equipment;render_variants.paint_faces=paint;root=Path(out)/str(n);s=json.loads((root/'spec.json').read_text());idx=json.loads((root/'headings.json').read_text());rs=json.loads((root/'recipes.json').read_text());rs=[r for r in rs if r['id'].endswith('-A')]
 for r in rs:
  r['id']=r['family']+'-deck';r['study_deck_paint']=True
  # Move the GCV funnel just behind the bridge, retain a useful clear terrace aft.
  if r['family']=='gcv':
   p=next(p for p in r['preview_parts'] if 'cylinder' in p);c=next(p for p in r['preview_parts'] if p['name']=='machinery');x,y,z,rad,h=p['cylinder'];p['cylinder'][0]=min(c['box'][1]-rad-.2,c['box'][0]+rad+1.1)
  r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(upper_deck_paint='study'))
 (root/'deck-recipes.json').write_text(json.dumps(rs,indent=2));task((s,idx,rs,['SW','S'],root/'deck'));print(n,'deck paint done',flush=True)
if __name__=='__main__':
 out=sys.argv[1]
 if len(sys.argv)==2:
  with ProcessPoolExecutor(max_workers=3) as p:list(p.map(run3,(64,96,128),[out]*3))
 sheet(out,[(n,h) for n in (64,96,128) for h in ('SW','S')],[(f+' '+b,'revised' if b=='A' else 'deck',f,b) for f in ('gcv','bulker','tanker') for b in ('A','deck')],'deck-treatment')
