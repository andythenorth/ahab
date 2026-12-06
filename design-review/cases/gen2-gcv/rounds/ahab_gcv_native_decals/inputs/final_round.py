from ideal import *
import hashlib
FINAL={44:'I',64:'J',80:'J',96:'K',112:'J',128:'K'}
def final_recipe(s,old,n):
 r=candidate(s,old,n,FINAL[n],'Ivory');r['id']='gcv-'+FINAL[n]+'-Hybrid';p={v['name']:v for v in r['preview_parts']};f=p['funnel-1'];wh=p['wheelhouse'];base=p['accommodation'];z=s['deck_z']*SCALE
 # Make stack read as steam plant rather than a second cargo mast; broaden only if its footprint still fits.
 for factor in (1.30,1.20,1.10,1.):
  q=copy.deepcopy(f);q['cylinder'][3]*=factor
  if footprint(base).buffer(.025).covers(footprint(q)) and footprint(q).distance(footprint(wh))>.08:f.update(q);break
 f['cylinder'][4]+=1.1 if n<=64 else 1.8
 # Vertical accents stay related to the bridge height, not scaled by the entire ship length.
 e=r['study_equipment'];e['mast_height']=max(e['mast_height'],top(f)-z+1.2);e['mast_height']=min(e['mast_height'],25.5)
 # Alternate funnel liveries by size, independently of massing.
 f['stack_finish']='black' if n in (44,80,112) else 'buff';e['hybrid']=True
 l=r['house_graph']['layout'];l.update(funnel_above_bridge=top(f)-top(wh),mast_height=e['mast_height'],finish='hybrid',enclosed_house_length=max(v['box'][1] for v in p.values() if v['name'] in ('accommodation','aft-casing'))-base['box'][0]);r['house_graph']=graph_from_parts(r,r['preview_parts'],l);build_resolved_parts(r['house_graph']);assert l['enclosed_house_length']<=l['gen3_house_length']+3.1
 return r

def hybrid_gear(s,r,parts):
 q=gear(s,r,parts)
 if not r.get('study_equipment',{}).get('hybrid'):return q
 # Raised perimeter, hatch cover inset. Native depth-tested mesh equipment, not painted post-render.
 new=[]
 for h in q['hatches']:
  a,b,c,d,z,t=h['box'];w=.65
  new.extend([deck_gear.rect('cover',a+w,b-w,c+w,d-w,z,t-.12,.12),deck_gear.rect('coaming-port',a,b,c,c+w,z,t+.04,.08),deck_gear.rect('coaming-starboard',a,b,d-w,d,z,t+.04,.08),deck_gear.rect('coaming-fore',a,a+w,c+w,d-w,z,t+.04,.08),deck_gear.rect('coaming-aft',b-w,b,c+w,d-w,z,t+.04,.08)])
 q.update(hatches=new,hatch_ramp=[105,107,108,109],coaming_ramp=[5,6,8,10]);return q

def hybrid_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=finish_paint(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof
  if p.get('stack_finish'):
   a,b,lo,r,h=p['cylinder'];body=wall&(z<lo+h-min(1.8,h*.23));colors=[3,4,6] if p['stack_finish']=='black' else [107,109,111];pixels[body]=np.asarray(colors)[shade[body]];band=body&(z>lo+h*.58)&(z<lo+h*.71);pixels[band]=np.asarray([10,12,13] if p['stack_finish']=='black' else [40,41,43])[shade[band]]
  elif p['name']=='wheelhouse':
   pixels[roof]=42;pixels[wall&~windows]=np.asarray([11,13,14])[shade[wall&~windows]]
  elif p['name'] in ('accommodation','aft-casing'):
   a,b,c,d,z0,z1=p['box'];door_or_glass=windows|np.isin(pixels,[5,16,17]);fac=wall&~door_or_glass&(z<z1-.62);pixels[fac]=np.asarray([6,8,10])[shade[fac]];pixels[wall&(z>z1-.62)]=13
 return windows

def run(n,out):
 root=Path(out)/str(n);s=json.loads((root/'spec.json').read_text());idx=json.loads((root/'headings.json').read_text());old=json.loads((root/'source-recipes.json').read_text());r=final_recipe(s,old,n);(root/'final-recipe.json').write_text(json.dumps(r,indent=2));deck_gear.make=hybrid_gear;render_variants.paint_faces=hybrid_paint;task((s,idx,[r],DIRS,root/'final'));print(n,'done',flush=True)

def sheet(out,source):
 out=Path(out);cw=151;rh=68;lw=58
 for h in ('SW','S','NE','N'):
  im=Image.new('RGB',(lw+4*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im)
  for j,lab in enumerate(('Gen 3 control','Previous compact','Round 5 massing','Hybrid refinement')):d.text((lw+j*cw+3,5),lab,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,24+i*rh+18),str(n)+' px',fill='black');m=FINAL[n];p=Path(source)/str(n);q=out/str(n);orig={'I':'F','J':'H','K':'G'}[m]
   paths=[p/'control/sprites/g3/P-adaptive/pixel-hints'/f'gcv-gen3-{n}-{h}.png',p/'native/sprites/g2/P-adaptive/pixel-hints'/f'gcv-{orig}-{n}-{h}.png',q/'round1/sprites/g2/P-adaptive/pixel-hints'/f'gcv-{m}-Ivory-{n}-{h}.png',q/'final/sprites/g2/P-adaptive/pixel-hints'/f'gcv-{m}-Hybrid-{n}-{h}.png']
   for j,path in enumerate(paths):
    if not path.exists():continue
    a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,24+i*rh+(rh-a.height)//2),a)
  im.save(out/f'final-{h}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/f'final-{h}-2x.png')
if __name__=='__main__':
 out,source=sys.argv[1:3]
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES,[out]*6))
 sheet(out,source)
