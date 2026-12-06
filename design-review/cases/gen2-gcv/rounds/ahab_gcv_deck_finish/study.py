import sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/"inputs"
sys.path.insert(0,str(SRC))
from seeded import *
OUT=Path(__file__).resolve().parent
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/"inputs"
from src.house_design import steam_glazing as sg
STYLES=('control','doors-warm','doors-deck','bays-warm','bays-deck','gallery-warm','gallery-deck')
LENGTHS=(44,64,80,96,112,128)
HEADS=('SW','S')
def paint_faces(pixels,hits,normals,world,parts,landing,**kw):
 windows=hybrid_paint(pixels,hits,normals,world,parts,landing,**kw)
 x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  style=p.get('cargo_decals')
  finish=p.get('weather_finish','warm')
  if not style or style=='control' or p['name'] not in ('accommodation','aft-casing'):continue
  a,b,l,r,z0,z1=p['box'];span=b-a;v=hits==i
  wall=v&(abs(normals[...,2])<.2);side=wall&(abs(normals[...,1])>.76);front=wall&(normals[...,0]<-.76)
  roof=v&(normals[...,2]>.9);outline=np.array(p['gcv_paint']['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y)
  interior=roof&(edge>.72)&(x>a+.6)&(x<b-.6)
  pixels[interior]=np.array([71,72] if finish=='deck' else [109,110],np.uint8)[(xx[interior]+yy[interior])%2];pixels[roof&~interior]=13
  profile=np.array(p['decal_deck_profile']);floor=np.interp(x,profile[:,0],profile[:,1]);h=z1-floor;dz=z-floor
  shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
  pixels[wall]=np.array([9,11,13] if style in ('bays','gallery') else [7,9,11],np.uint8)[shade[wall]];windows[wall]=False;pixels[wall&(z>z1-.65)]=13
  avail=wall&(h>2.4)&(dz>.05)&(z<z1-.55)
  door=side&avail&(abs(x-(a+min(2.1,span*.25)))<1.15)&(dz<np.minimum(4.0,h-.55))
  if span>11:door|=side&avail&(abs(x-(b-1.7))<1.05)&(dz<np.minimum(4.0,h-.55))
  if p['name']=='accommodation':door|=front&avail&(abs(y-(l+r)/2)<1.10)&(dz<np.minimum(4.0,h-.55))
  gallery=np.zeros_like(v);aft=a+max(4.5,span*.36);end=b-3.0
  has_gallery=style in ('bays','gallery','grey') and p['name']=='accommodation' and end-aft>=3.4
  if has_gallery:
   length=end-aft;count=max(1,min(3,int(length/3.6)));pitch=length/count
   half=min(1.35,pitch*.31) if style=='bays' else pitch/2-.52
   bay=(x>=aft)&(x<=end)&(abs((x-aft)%pitch-pitch/2)<half)
   gallery=side&avail&bay&(dz>.12)&(dz<np.minimum(4.45,h-.55))&~door
  pixels[gallery]=2;pixels[gallery&(dz<.70)]=7;pixels[door]=3;pixels[door&(dz>np.minimum(4.0,h-.55)-.6)]=5
  upper=aft-.5 if has_gallery else b-2.5
  if upper>a+4.1:
   light=side&avail&sg.row(x,a+3.3,upper,5.4,1.15,.7)&(abs(dz-np.minimum(h*.65,2.65))<.65)&~door&~gallery
   pixels[light]=16;windows|=light
  windows|=gallery|door
 return windows

def run(n):
 root=OUT/str(n);root.mkdir(exist_ok=True);source=SRC/str(n)
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h)
 rings=np.asarray(hull_rings(s))*SCALE;profile=rings[:,0,[0,2]].tolist()
 old=json.loads((source/'recipes.json').read_text());rs=[]
 for seed,branch in [(42,'truncate')]:
  orig=next(r for r in old if r['id']==(f'gcv-seed-{seed}' if n<=80 else f'gcv-aft-{seed}-{branch}'))
  for style in (STYLES if n>=112 else STYLES[:5]):
   r=copy.deepcopy(orig);r['id']=f'gcv-decal-{seed}-{style}';r['decal_study']=style
   for p in r['preview_parts']:
    if p['name'] in ('accommodation','aft-casing'):p.update(cargo_decals=style.split('-')[0],weather_finish=style.split('-')[-1],decal_deck_profile=profile)
   r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout']);build_resolved_parts(r['house_graph']);rs.append(r)
 (root/'recipes.json').write_text(json.dumps(rs,indent=2))
 deck_gear.make=eq;render_variants.paint_faces=paint_faces
 task((s,idx,rs,list(HEADS),root/'native'));print(n,'rendered',flush=True)

def load(n,seed,style,h):
 return Image.open(OUT/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'gcv-decal-{seed}-{style}-{n}-{h}.png').convert('RGBA')
def sheets():
 for heading in HEADS:
  for detail in (False,True):
   cw,rh,lw=(54,44,38) if detail else (150,66,80);im=Image.new('RGB',(lw+7*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im)
   for j,l in enumerate(['Control','D warm','D deck','B warm','B deck','L warm','L deck']):d.text((lw+j*cw+4,5),l,fill='black')
   for i,(n,seed) in enumerate((n,seed) for n in LENGTHS for seed in (42,)):
    d.text((3,24+i*rh+12),f'{n}/{seed}' if not detail else str(n),fill='black')
    ld=OUT/str(n)/'native/layers/g2/P-adaptive'/f'gcv-decal-{seed}-control-{n}-{heading}';a,b,c,e=Image.open(ld/'structure-mask.png').convert('RGBA').getbbox();crop=(max(0,a-4),max(0,b-4),min(128,c+4),min(128,e+4))
    for j,style in enumerate(STYLES if n>=112 else STYLES[:5]):
     sp=load(n,seed,style,heading);sp=sp.crop(crop if detail else sp.getbbox());assert sp.width<=cw-4 and sp.height<=rh-4
     im.paste(sp,(lw+j*cw+(cw-sp.width)//2,24+i*rh+(rh-sp.height)//2),sp)
   scale=4 if detail else 2;name='house' if detail else 'decals';im.save(OUT/f'{name}-{heading}-1x.png');im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST).save(OUT/f'{name}-{heading}-{scale}x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,LENGTHS))
 sheets()
