from shared_study import *
from src import render_variants
from src.house_design import steam_glazing as sg
from src.house_design.operations import footprint,top,bottom
from shapely.geometry import Polygon,Point
native_paint=render_variants.paint_faces

def paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=native_paint(pixels,hits,normals,world,parts,landing,**kw)
 yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  d=p.get('gcv_paint');v=hits==i
  if not d:continue
  a,b,l,r,z0,z1=p['box'];roof=v&(normals[...,2]>.9);side=v&(abs(normals[...,1])>.84)&(abs(normals[...,2])<.2)
  outline=np.asarray(d['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y)
  deck=roof&(edge>=d['inset']);pixels[roof]=141 if d['kind']=='hull' else 13
  ramp=(109,110) if d['style']=='M' and d['kind']!='hull' else (71,72) if d['style']=='M' else (8,9)
  pixels[deck]=np.asarray(ramp)[(xx[deck]+yy[deck])%2]
  if d['kind']=='base':
   panes=side&sg.row(x,a,b,5.4 if d['style']=='M' else 4.6,1.25 if d['style']=='M' else 1.5,1.3)&(abs(z-(z0+z1)/2)<.72);pixels[panes]=17;windows|=panes
 return windows

def recipe(s,n,mode,sty):
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2;B=s['beam']*SCALE;cy=B/2;z=s['deck_z']*SCALE;parts=[];edges=[]
 def add(p,parent='hull'):parts.append(p);edges.append([parent,p['name']]);return p
 def loft(name,a,b,z0,z1,frac=1,inset=.1,kind='base',parent='hull'):
  xx=np.unique(np.r_[a,xs[(xs>a+1e-6)&(xs<b-1e-6)],b]);ww=np.maximum(np.interp(xx,xs,hw)*frac-inset,.015);p=shell(name,xx,ww,cy,z0,z1)
  p['house_decals']={'roof':'steam-deck'};p['gcv_paint']=dict(kind=kind,outline=np.c_[xx,cy-ww,cy+ww].tolist(),inset=.53 if n<=64 else .76,style=sty)
  if kind=='hull':p['rail_colour']='hull'
  return add(p,parent)
 def cabin(parent,a,b,height,w):
  while w>2.5:
   c=min(.6,(b-a)*.17,w*.13);p=shell('wheelhouse',[a,a+c,b-c,b],[w/2-c*.42,w/2,w/2,w/2-c*.42],cy,top(parent)-.07,top(parent)+height)
   p['house_decals']=dict(facade='wheelhouse',roof='steam-roof',lights=sty=='W')
   if sty=='M':p['house_decals']['steam_glazing']='C1'
   if footprint(parent).buffer(.025).covers(footprint(p)):return add(p,parent['name'])
   w-=.15
  raise ValueError(('bridge fit',n,mode))
 f={44:.22,64:.20,80:.19,96:.18,112:.17,128:.16}[n];a=n*({'A':.57,'B':.64,'C':.60}[mode]-(.055 if n==44 else .025 if n==64 else 0));b=n*.975
 small=n<=64;mid=n<=96;ph={'A':1.35 if small else 1.8,'B':.9 if small else 1.25,'C':2.35 if small else 3.35}[mode]
 fore=loft('forecastle',.025,n*f,z-.13,z+(1.65 if small else 2.15)+(.4 if mode=='C' else 0),inset=.025,kind='hull');poop=loft('poop',a,b,z-.13,z+ph,inset=.025,kind='hull');deck=top(poop);start=a+.55;end=b-max(1.,n*.018);span=end-start
 bh=2.95 if n==44 else 3.3 if small else 3.75 if mid else 4.1
 be=start+span*{'A':.78,'B':.68,'C':.72}[mode];h={'A':3.0 if n==44 else 3.6 if small else 4.25 if mid else 4.7,'B':3.75 if n==44 else 4.3 if small else 5.25 if mid else 5.75,'C':2.3 if n==44 else 2.7 if small else 3.1 if mid else 3.5}[mode]
 base=loft('accommodation',start,be,deck-.07,deck+h,{'A':.78,'B':.85,'C':.91}[mode],.15,'base','poop');ba=start+.30;bb=ba+min(4.5 if n==44 else 6.0 if small else 8.0 if mid else 9.0,(be-start)*.46);bridge=cabin(base,ba,bb,bh,B*{'A':.61,'B':.65,'C':.70}[mode])
 if mode!='A' and end-be>2.6:loft('aft-casing',be+.15,end-.2,deck-.07,deck+(1.55 if small else 2.15),.63,.15,'casing','poop')
 rad=1.25 if n==44 else 1.50 if small else 1.7 if mid else 1.95
 for r0 in np.arange(rad,.59,-.1):
  slots=[float(v) for v in np.arange(bb+r0+.20,be-r0-.12,.12) if footprint(base).buffer(.025).covers(Point(v,cy).buffer(r0,quad_segs=12))]
  if slots:rad=float(r0);fx=slots[0];break
 else:raise ValueError(('funnel fit',mode,n,be,bb))
 fh=max(bh+2,6.4 if n==44 else 7.3 if small else 8.4 if mid else 9.6)
 add(dict(name='funnel-1',cylinder=[fx,cy,top(base)-.07,rad,fh],segments=24,fixed=False,smooth=True,steam_funnel=True),base['name'])
 deckfp=Polygon(np.vstack([np.c_[xs,cy-hw],np.c_[xs[::-1],cy+hw[::-1]]])).buffer(0);by={p['name']:p for p in parts}
 for par,child in edges:
  p=by[child];fp=footprint(p);assert fp.is_valid and deckfp.buffer(.08).covers(fp),(n,mode,child,'hull fit')
  if par!='hull':assert footprint(by[par]).buffer(.03).covers(fp) and abs(bottom(p)-top(by[par]))<.15,(n,mode,child,'support')
 cargo=(n*f+1.2,a-1.15);assert cargo[1]-cargo[0]>4
 r=dict(id=f'gcv-{mode}{sty}',hull_id=s['name'],family='gcv',generation=2,length_px=n,seed=42,ordinal=0,grammar_version=3,preview_parts=parts,overlays=dict(hatches=True,gear=True,masts=False),study_equipment=dict(spans=[cargo],pipes=[]),deck_colour='warm' if sty=='M' else 'grey',pixel_hints='semantic');r['house_graph']=graph_from_parts(r,parts,dict(support=edges,cargo_reserve=cargo,bridge_floor=bottom(bridge)-z,bridge_roof=top(bridge)-z,mode=mode,style=sty));return r

def run_one(n,shared,out):
 deck_gear.make=equipment;render_variants.paint_faces=paint;root=Path(out)/str(n);root.mkdir(parents=True,exist_ok=True)
 s=json.loads((Path(shared)/str(n)/'spec.json').read_text());idx=json.loads((Path(shared)/str(n)/'headings.json').read_text());rs=[recipe(s,n,m,'M') for m in 'ABC']
 if n in (64,96,128):rs += [recipe(s,n,m,'W') for m in 'ABC']
 for name,obj in [('spec',s),('headings',idx),('recipes',rs)]: (root/(name+'.json')).write_text(json.dumps(obj,indent=2))
 task((s,idx,rs,['SW','S','NE','N'],root/'native'));print(n,'done',flush=True)

def sheets(out):
 out=Path(out)
 def sheet2(name,rows,cols,layer=False):
  cw=145;rh=66;lw=67;im=Image.new('RGB',(lw+cw*len(cols),22+rh*len(rows)),(211,219,222));d=ImageDraw.Draw(im)
  for j,(lab,case) in enumerate(cols):d.text((lw+j*cw+5,5),lab,fill='black')
  for i,(n,h) in enumerate(rows):
   d.text((5,22+i*rh+19),f'{n} {h}',fill='black')
   for j,(_,case) in enumerate(cols):
    stem=f'gcv-{case}-{n}-{h}';p=out/str(n)/'native'/'sprites/g2/P-adaptive'/('' if layer else 'pixel-hints')/(stem+'.png')
    if layer:p=out/str(n)/'native'/'layers/g2/P-adaptive'/stem/'base.png'
    if not p.exists():continue
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,22+i*rh+(rh-a.height)//2),a)
  im.save(out/(name+'-1x.png'));im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/(name+'-2x.png'))
 for h in ('SW','S','NE','N'):sheet2('massing-'+h,[(n,h) for n in SIZES],[(f'{m} / mail',m+'M') for m in 'ABC'])
 sheet2('decals',[(n,h) for n in (64,96,128) for h in ('SW','S')],[(f'{m} {s}',m+s) for m in 'ABC' for s in 'MW'])
 sheet2('bare-masses',[(n,h) for n in (64,96,128) for h in ('SW','S')],[(m,m+'M') for m in 'ABC'],True)
if __name__=='__main__':
 shared,out=sys.argv[1:3]
 if len(sys.argv)==3:
  with ProcessPoolExecutor(max_workers=5) as ex:list(ex.map(run_one,SIZES,[shared]*6,[out]*6))
 sheets(out)
