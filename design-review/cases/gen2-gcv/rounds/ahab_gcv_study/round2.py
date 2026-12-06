from gcv_study import *
from src.house_design.resolved import build_resolved_parts

def neutral(s,r,p):
 q=equipment(s,r,p);q['hatch_ramp']=[6,8,10,11];q['coaming_ramp']=[5,6,8,10];return q

def revise(s,n,old,mode):
 r=copy.deepcopy(old);r['id']='gcv-'+mode;ps=r['preview_parts'];poop=next(p for p in ps if p['name']=='poop');fore=next(p for p in ps if p['name']=='forecastle');edges=[['hull','forecastle'],['hull','poop']];parts=[fore,poop];cy=s['beam']*SCALE/2;B=cy*2;z=s['deck_z']*SCALE;rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2;small=n<=64
 def add(p,parent):parts.append(p);edges.append([parent['name'],p['name']]);return p
 def block(name,a,b,parent,height,fraction,inset,kind):
  xx=np.unique(np.r_[a,xs[(xs>a+1e-6)&(xs<b-1e-6)],b]);ww=np.interp(xx,xs,hw)*fraction-inset
  # Clamp to the actual parent plan on every station, not the bounding box.
  from shapely.geometry import LineString
  for i,x in enumerate(xx):
   line=footprint(parent).intersection(LineString([(x,cy),(x,cy+B)]));ww[i]=min(ww[i],max(.05,line.length-.16))
  p=shell(name,xx,ww,cy,top(parent)-.07,top(parent)+height);p['house_decals']={'roof':'steam-deck'};p['gcv_paint']=dict(kind=kind,outline=np.c_[xx,cy-ww,cy+ww].tolist(),inset=.55 if small else .78,style='W');return add(p,parent)
 if mode=='B0':r['id']='gcv-B0';return r
 a=poop['box'][0]+.60;b=poop['box'][1]-max(1.0,n*.02);span=b-a
 # D: compact high forward bridge block with continuous low service casing and separate stack.
 # E: two-storey bridge pedestal over low engine casing, broader bridge deck, smaller control cabin.
 base=block('engine-casing',a,b,poop,2.2 if small else 3.0,.75,.13,'casing')
 end=a+span*(.45 if mode=='D' else .54)
 pedestal=block('bridge-foundation',a+.22,end,base,3.05 if small else 3.75 if mode=='D' else 4.2,.72 if mode=='D' else .80,.14,'base')
 if mode=='E':
  pedestal=block('bridge-deck',a+.55,end-.45,pedestal,1.2 if small else 1.6,.69,.14,'casing')
 aa=a+.65;bb=min(end-.75,aa+(4.5 if small else 6.0 if n<=96 else 7.2));w=B*(.55 if mode=='D' else .62)
 while w>2.4:
  c=min(.55,(bb-aa)*.14,w*.12);wh=shell('wheelhouse',[aa,aa+c,bb-c,bb],[w/2-c*.4,w/2,w/2,w/2-c*.4],cy,top(pedestal)-.07,top(pedestal)+(3.2 if small else 3.8));wh['house_decals']=dict(facade='wheelhouse',roof='steam-roof',lights=True)
  if footprint(pedestal).buffer(.025).covers(footprint(wh)):break
  w-=.15
 else:raise ValueError(('bridge',mode,n))
 add(wh,pedestal)
 rad=1.5 if small else 1.9;fp=footprint(base);slots=[float(x) for x in np.arange(end+rad+.35,b-rad-.25,.1) if fp.buffer(.02).covers(Point(x,cy).buffer(rad,quad_segs=12))];assert slots,(mode,n)
 h=top(wh)-top(base)+(3.4 if small else 4.7);add(dict(name='funnel-1',cylinder=[slots[0],cy,top(base)-.07,rad,h],segments=24,fixed=False,smooth=True,steam_funnel=True),base)
 by={p['name']:p for p in parts}
 for parent,child in edges:
  if parent!='hull':assert footprint(by[parent]).buffer(.03).covers(footprint(by[child])) and abs(bottom(by[child])-top(by[parent]))<.15,(mode,n,child)
 r['preview_parts']=parts;r['deck_colour']='grey';r['house_graph']=graph_from_parts(r,parts,dict(support=edges,mode=mode,bridge_floor=bottom(wh)-z,bridge_roof=top(wh)-z,cargo_reserve=r['study_equipment']['spans'][0]));build_resolved_parts(r['house_graph']);return r

def run(n,out):
 deck_gear.make=neutral;render_variants.paint_faces=paint;root=Path(out)/str(n);s=json.loads((root/'spec.json').read_text());idx=json.loads((root/'headings.json').read_text());old=next(r for r in json.loads((root/'recipes.json').read_text()) if r['id']=='gcv-BW');rs=[revise(s,n,old,m) for m in ('B0','D','E')];(root/'round2-recipes.json').write_text(json.dumps(rs,indent=2));task((s,idx,rs,['SW','S'],root/'round2'));print(n,'round2 done',flush=True)

def review(out):
 out=Path(out);cw=150;rh=59;lw=55;im=Image.new('RGB',(lw+3*cw,22+6*rh),(211,219,222));d=ImageDraw.Draw(im)
 for j,(lab,case) in enumerate(zip(('B / control','D / raised tower','E / two-stage'),('B0','D','E'))):
  d.text((lw+j*cw+3,5),lab,fill='black')
  for i,(n,h) in enumerate((n,h) for n in (64,96,128) for h in ('SW','S')):
   d.text((4,22+i*rh+17),f'{n} {h}',fill='black');p=out/str(n)/'round2/sprites/g2/P-adaptive/pixel-hints'/f'gcv-{case}-{n}-{h}.png'
   if p.exists():
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,22+i*rh+(rh-a.height)//2),a)
 im.save(out/'round2-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/'round2-2x.png')
if __name__=='__main__':
 out=sys.argv[1]
 if len(sys.argv)==2:
  with ProcessPoolExecutor(max_workers=3) as p:list(p.map(run,(64,96,128),[out]*3))
 review(out)
