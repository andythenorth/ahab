import copy,json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input
from src.house_design import collier_g2 as C,collier_g2_decals as D
from src.house_design.passenger import shell,graph_from_parts
from src.house_design.operations import footprint
from src.house_design.resolved import build_resolved_parts
from src.render_variants import task
OUT=Path(__file__).resolve().parent
INPUT=OUT.parent/'inputs'; SIZES=(80,96,112,128)
original=D.paint_faces
def paint(pixels,hits,normals,world,parts,landing,**kw):
 w=original(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  if p['name']=='wheelhouse' and p.get('inset_glazing'):
   v=hits==i; wall=v&(abs(normals[...,2])<.2);a,b,l,r,z0,z1=p['box'];shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
   pixels[wall]=np.asarray([11,13,14])[shade[wall]];w[wall]=False
   for axis in (0,1):
    for sign in (-1,1):
     face=wall&(normals[...,axis]*sign>.83);pad=np.pad(face,1);inner=face&pad[:-2,1:-1]&pad[2:,1:-1]&pad[1:-1,:-2]&pad[1:-1,2:]
     u=y if axis==0 else x;lo,hi=(l,r) if axis==0 else (a,b)
     # Native face-local bays; enforce a projected one-pixel wall surround.
     panes=inner&D.sg.row(u,lo,hi,3.1,1.6,1.1)&(abs(z-(z0+z1)/2)<1.30)
     pixels[panes]=np.where(z[panes]>(z0+z1)/2,17,16);w|=panes
   continue
  if not p.get('island_foundation'):continue
  v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof;a,b,l,r,z0,z1=p['box'];poly=np.asarray(p['poly']);half=len(poly)//2
  edge=np.minimum(y-np.interp(x,poly[:half,0],poly[:half,1]),np.interp(x,poly[half:,0][::-1],poly[half:,1][::-1])-y)
  shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
  pixels[wall]=np.asarray([138,139,140])[shade[wall]];pixels[wall&(z>z1-.38)]=141;pixels[roof]=141
  inner=roof&(edge>.68)&(x>a+.55)&(x<b-.55);pixels[inner]=np.asarray([71,72])[(xx[inner]+yy[inner])%2];w[v]=False
 return w
D.paint_faces=paint

def variant(s,src,mode):
 r=copy.deepcopy(src);r['id']=src['id'].replace('-revised','-'+mode);ps=r['preview_parts'];island=next(p for p in ps if p['name']=='bridge-island');a,b,l,rr,z0,z1=island['box'];n=s['length_px'];xs,zs,width=C.profile(s);cy=(l+rr)/2
 extra={44:.35,64:.55,80:.8,96:1.,112:1.,128:1.}[n] if mode!='control' else 0.;raised=mode.startswith('raised');shoulder=.35 if raised else 0.
 zones=r['collier_layout']['zones'];aftzone=next(q for q in zones if abs(q[0]-(b+.75))<.01)
 limit=max(0.,aftzone[1]-aftzone[0]-(aftzone[2]*5+(aftzone[2]-1)*1.8));extra=min(extra,max(0.,limit-shoulder));newb=b+extra
 island['box'][1]=newb;sample=np.r_[a,xs[(xs>a)&(xs<newb)],newb];mh=float(np.min(np.interp(sample,xs,width)))/2-.15;island['box'][2:4]=[max(l,cy-mh),min(rr,cy+mh)]
 parents={node['id']:node['on'] for node in r['house_graph']['nodes']}
 if raised:
  fa=a;fb=newb+shoulder;knots=np.unique(np.r_[fa,xs[(xs>fa+1e-6)&(xs<fb-1e-6)],fb]);ww=np.interp(knots,xs,width)/2-.08
  height={80:1.,96:1.2,112:1.3,128:1.4}[n];base=float(np.min(np.interp(knots,xs,zs)))-.17;zt=float(np.max(np.interp(knots,xs,zs)))+height
  assert zt<z1-1.2
  f=shell('island-foundation',knots,ww,cy,base,zt);f.update(rail_colour='hull',island_foundation=True,house_decals={'roof':'deck'});island['box'][4]=zt-.08;lift=(height*.65 if mode=='raised-lift' else 0);island['box'][5]+=lift;wh=next(p for p in ps if p['name']=='wheelhouse');wh['box'][4]+=lift;wh['box'][5]+=lift;ps.insert(0,f);parents['island-foundation']='hull';parents['bridge-island']='island-foundation';assert footprint(f).buffer(.05).covers(footprint(island))
 if mode=='raised-lift':next(p for p in ps if p['name']=='wheelhouse')['inset_glazing']=True
 aftzone[0]=newb+shoulder+.75;r['collier_layout']['bridge_fraction']=(a+newb)/2/n;r['house_graph']=graph_from_parts(r,ps,dict(r['collier_layout'],support=[[parent,child] for child,parent in parents.items()]))
 assert build_resolved_parts(r['house_graph'])==ps;C.check(s,r);assert len(C.holds(s,r))==len(C.holds(s,src));return r

def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);d=OUT/str(n);d.mkdir(exist_ok=True);src=json.loads((INPUT/f'{n}.json').read_text());rs=[];metrics=[]
 for r in src:
  for m in ('raised','raised-lift'):
   if n<80 and m=='raised-high':continue
   try:q=variant(s,r,m)
   except AssertionError as e:print('reject',n,r['id'],m,str(e),flush=True);continue
   rs.append(q);metrics.append(dict(id=q['id'],holds=len(C.holds(s,q)),island=next(p['box'] for p in q['preview_parts'] if p['name']=='bridge-island'),foundation=next((p['box'] for p in q['preview_parts'] if p['name']=='island-foundation'),None)))
 (d/'recipes.json').write_text(json.dumps(rs,indent=2));(d/'metrics.json').write_text(json.dumps(metrics,indent=2));result=task((s,idx,rs,['SW','S'],d/'native'))
 for heading in ('SW','S'):
  def read(path):return np.asarray(Image.open(path))
  for r in rs:
   p=d/'native/layers/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}';a=read(p/'hull.png');assert np.array_equal(a,read(d/'native/layers/g2/P-adaptive'/f'{rs[0]["id"]}-{n}-{heading}'/'hull.png'))
   for fn in ('house','funnel','hatches','gear','masts'):
    b=read(p/(fn+'.png'));a=np.where(b!=0,b,a)
   assert np.array_equal(a,read(d/'native/sprites/g2/P-adaptive'/f'{r["id"]}-{n}-{heading}.png'))
 print(n,'verified',len(result['records']),flush=True);return len(result['records'])
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:print('total',sum(ex.map(run,SIZES)),flush=True)
