import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.ahab_core import _face,sweep_rings,compile_faces,trace
from src.palette import load_palette
ROOT=Path(__file__).resolve().parent; OUT=ROOT/'results'; PAL=load_palette(); S=64
HEAD={'NW':-45,'N':-90,'NE':-135,'E':180,'SE':135,'S':90,'SW':45,'W':0}
# id,length,beam,skirt radius ratio,cabin extent,width,height,pilot extent,height,fan count,diameter,fan centre above deck
DATA=[('44A-single',44,20,.32,.12,.70,.68,5.2,.14,.35,2.0,1,9,7),('44B-twin',44,23,.19,.12,.66,.72,4.5,.15,.39,2,2,7.5,6.4),('64A-passenger',64,25,.32,.12,.73,.76,6,.14,.33,2.5,1,12,8.2),('64B-utility',64,28,.19,.14,.46,.76,5.5,.16,.37,2.4,2,10,7.5),('80A-island',80,28,.32,.10,.74,.77,6.2,.12,.30,2.5,2,10,8.6),('80B-vehicle',80,32,.19,.20,.78,.85,6.4,.23,.40,2.7,2,11,9),('96A-channel',96,37,.19,.14,.86,.62,7,.18,.34,3,4,11,12.5),('96B-coastal',96,28,.32,.12,.77,.77,7,.13,.30,3,2,12,9.5)]
KEYS='id L B corner ca cb cw ch pa pb ph fans D fh'.split(); RECIPES=[dict(zip(KEYS,r)) for r in DATA]
RAMPS={'skirt':[1,2,3,4,5],'hull':[198,200,202,204],'deck':[5,7,9,11],'cabin':[5,8,11,13],'pilot':[5,8,11,13],'duct':[97,99,101,103],'inner':[2,3,4,5],'pylon':[5,7,10,12],'nacelle':[5,7,9,12],'blade':[4,6,8,10],'hub':[3,5,7,9],'ramp':[5,7,9,11]}
def outline(L,B,r):
 r=min(r,B/2-.15,L/2-.15);p=[]
 for x,y,a in [(L/2-r,B/2-r,0),(-L/2+r,B/2-r,90),(-L/2+r,-B/2+r,180),(L/2-r,-B/2+r,270)]:
  for t in np.radians(np.linspace(a,a+90,4)):p.append([x+r*np.cos(t),y+r*np.sin(t)])
 return np.array(p)
def loft(f,name,profiles,x,y=0):
 rings=[np.c_[outline(l,b,r)+[x,y],np.full(16,z)]/S for l,b,r,z in profiles];f.extend(sweep_rings(rings,'metal',name))
def block(f,name,a,b,y,w,z,h,r=.7):loft(f,name,[(b-a,w,r,z),(b-a,w,r,z+h)],(a+b)/2,y)
def duct(f,name,x,y,z,r,t,d,blade_phase=0):
 a=np.arange(24)*2*np.pi/24
 def ring(xx,rr):return np.c_[np.full(len(a),xx),y+rr*np.cos(a),z+rr*np.sin(a)]/S
 p,q,u,v=ring(x-d/2,r),ring(x+d/2,r),ring(x+d/2,r-t),ring(x-d/2,r-t)
 for j in range(len(a)):
  k=(j+1)%len(a);rad=[0,np.cos(a[j]+np.pi/24),np.sin(a[j]+np.pi/24)]
  for A,B,kind,n in [(p,q,'duct',rad),(u,v,'inner',-np.array(rad)),(q,u,'duct',[1,0,0]),(v,p,'duct',[-1,0,0])]:
   for tri in [(A[j],A[k],B[k]),(A[j],B[k],B[j])]:
    face=_face(*tri,'metal',name+'-'+kind,outward=n)
    if face is not None:f.append(face)
 for angle in (blade_phase,blade_phase+2*np.pi/3,blade_phase+4*np.pi/3):
  rad=np.array([np.cos(angle),np.sin(angle)]);perp=np.array([-rad[1],rad[0]]);pts=np.array([rad*.6-perp*.6,rad*(r-t-.15)-perp*.55,rad*(r-t-.15)+perp*.55,rad*.6+perp*.6])+[y,z]
  f.extend(sweep_rings([np.c_[np.full(4,xx),pts]/S for xx in (x-.32,x+.32)],'metal',name+'-blade'))
 pts=np.c_[y+np.cos(a[::3]),z+np.sin(a[::3])];f.extend(sweep_rings([np.c_[np.full(len(pts),xx),pts]/S for xx in (x-.7,x+.7)],'metal',name+'-hub'))
def build(r):
 L,B=r['L'],r['B'];h=4.5 if L<64 else 5.2 if L<96 else 6;rr=B*r['corner'];c=L/2;f=[]
 loft(f,'skirt',[(L-2.6,B-2.8,rr,-1.1),(L-.6,B-.4,rr,.0),(L,B,rr,h*.48),(L-1.2,B-1,rr,h*.85),(L-3,B-2.8,rr-.35,h)],c)
 loft(f,'hull',[(L-4.4,B-3.6,rr-.5,h-.25),(L-3.2,B-2.6,rr-.5,h+1.1),(L-4.2,B-3.4,rr-.6,h+2.5)],c);z=h+2.5
 loft(f,'deck',[(L-5,B-4,rr-.7,z-.05),(L-5,B-4,rr-.7,z+.45)],c);base=f.copy()
 block(f,'cabin',L*r['ca'],L*r['cb'],0,B*r['cw'],z+.3,r['ch']-.3,1.3);block(f,'pilot',L*r['pa'],L*r['pb'],0,B*r['cw']*.85,z+r['ch']-.1,r['ph']+.1,1.4)
 if 'vehicle' in r['id'] or 'channel' in r['id']:block(f,'ramp',2.7,L*r['ca']+.2,0,B*.6,z+.35,.95)
 body=f.copy();D=r['D'];count=r['fans'];fy=B*(.35 if count==4 else .25);x=L*(.83 if count==4 else .84);coords=[(x,0)] if count==1 else [(x,-fy),(x,fy)];
 if count==4:coords += [(L*.42,-fy),(L*.42,fy)]
 for i,(x,y) in enumerate(coords):
  top=z+r['fh'];radius=D/2;name=f'fan{i}';block(f,name+'-pylon',x-3.1,x+3.1,y,D*.42,z+.2,top-radius+1.0-z,.7);block(f,name+'-nacelle',x-D*.51,x+D*.14,y,D*.46,top-radius*.7,D*.30,.9);duct(f,name,x,y,top,radius,1.5 if D>=10 else 1.25,5.3 if D>=10 else 4.0)
 return base,body,f
CAM=np.array([np.sqrt(.75/2),-np.sqrt(.75/2),.5]);RIGHT=np.array([1,1,0])/np.sqrt(2);UP=np.cross(CAM,RIGHT);xx,yy=np.meshgrid((np.arange(128)+.5-64)/S,(64-np.arange(128)-.5)/S)
def render(r,m,heading,scale):
 L=r['L'];c=np.array([L/2/S,0,0]);a=np.radians(HEAD[heading]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
 v=m.vertices.copy();n=m.normals.copy();v[:,:,0]=c[0]+(v[:,:,0]-c[0])*scale;n[:,:,0]/=scale
 for i,name in enumerate(m.component_names,1):
  if name.startswith('fan'):
   mask=m.component_ids==i;x=L*(.42 if int(name[3])>=2 else .83 if r['fans']==4 else .84)/S;v[mask,:,0]=c[0]+(x-c[0])*scale+(m.vertices[mask,:,0]-x);n[mask]=m.normals[mask]
 v=(v-c)@rot.T+c;n/=np.linalg.norm(n,axis=2,keepdims=True);n=n@rot.T;orig=np.array([c[0],0,.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
 dep,n,_,ids=trace(SimpleNamespace(vertices=v,normals=n,materials=m.materials,component_ids=m.component_ids),orig,-CAM,affine_grid=True);vis=np.isfinite(dep);loc=(orig-np.where(vis,dep,0)[...,None]*CAM-c)@rot;loc[...,0]/=scale;loc=(loc+c)*S;ln=n@rot
 light=np.clip((n[...,0]*.5+n[...,1]*.25+n[...,2]*.85+.85)/1.85,0,1);p=np.zeros(ids.shape,np.uint8)
 for i,name in enumerate(m.component_names,1):
  mask=ids==i;kind=name.split('-')[-1] if name.startswith('fan') else name;ra=np.array(RAMPS[kind],np.uint8);q=np.minimum(len(ra)-1,np.floor(light*len(ra)).astype(int));p[mask]=ra[q[mask]]
  if kind=='skirt':q=np.clip(np.floor((light*.7+np.clip(loc[...,2]/5,0,1)*.3)*5),0,4).astype(int);p[mask]=ra[q[mask]]
  if kind in ('cabin','pilot'):
   pilot=kind=='pilot';a,b=(r['pa'],r['pb']) if pilot else (r['ca'],r['cb']);w=r['cw']*(.85 if pilot else 1)*r['B'];top=(4.5 if L<64 else 5.2 if L<96 else 6)+2.5+r['ch']+(r['ph'] if pilot else 0);side=abs(ln[...,1])>.9;end=abs(ln[...,0])>.9;u=np.where(side,(loc[...,0]-a*L)*scale,loc[...,1]+w/2);span=np.where(side,(b-a)*L*scale,w);pitch=3.7 if pilot else 4.;sel=mask&(side|end)&(abs(ln[...,2])<.15)&(loc[...,2]>top-(1.8 if pilot else 2.5))&(loc[...,2]<top-.55)&(u>1)&(u<span-1)&((u-1)%pitch<pitch-1.0);p[sel]=np.where(light[sel]>.55,17,16)
 assert np.array_equal(p!=0,vis);return p,ids

def save(a,p):
 im=Image.fromarray(a,'P');im.putpalette(PAL);im.save(p,transparency=0)
def bounds(a):
 y,x=np.where(a);return [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]
def sheet(layers,dest,wide):
 widths=[40 if wide else 28,113,128,113,40 if wide else 28,113,128,113];hs=[89,66,48,66,89,66,48,66];xs=[20,60,190,330,460,500,630,770] if not wide else np.cumsum([20]+[w+12 for w in widths[:-1]]);size=(900,109) if not wide else (int(xs[-1]+widths[-1]+17),109);canv={k:Image.new('P',size,255 if k in ('base','composite') else 0) for k in layers}
 for im in canv.values():im.putpalette(PAL)
 for heading,w,h,x in zip(HEAD,widths,hs,xs):
  l,t,r,b=bounds(layers['composite'][heading]);assert r-l<=w and b-t<=h,(heading,r-l,b-t,w,h);cx=max(r-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,66:41,48:46}[h]));
  for k,im in canv.items():im.paste(Image.fromarray(layers[k][heading],'P').crop((cx,cy,cx+w,cy+h)),(int(x),10))
 for k,im in canv.items():im.save(dest/(k+'-row.png'),**({'transparency':0} if k not in ('base','composite') else {}))
 a={k:np.asarray(im) for k,im in canv.items()};assert np.array_equal(np.where(a['propulsion']!=0,a['propulsion'],np.where(a['cabin']!=0,a['cabin'],a['base'])),a['composite'])
def run(r):
 dest=OUT/r['id'];dest.mkdir(exist_ok=True);base,body,full=map(compile_faces,build(r));layers={k:{} for k in ('base','cabin','propulsion','composite')};records=[]
 for heading in HEAD:
  scale=1 if heading in ('NE','SW','NW','SE') else .78;a,_=render(r,base,heading,scale);b,_=render(r,body,heading,scale);c,ids=render(r,full,heading,scale);ca=np.where(b!=a,b,0).astype(np.uint8);pr=np.where(c!=b,c,0).astype(np.uint8);assert np.array_equal(np.where(pr!=0,pr,np.where(ca!=0,ca,a)),c)
  for k,v in zip(layers,(a,ca,pr,c)):layers[k][heading]=v;save(v,dest/f'{heading}-{k}.png')
  bb=bounds(c);fanpix=[int(np.count_nonzero(np.isin(ids,[i+1 for i,n in enumerate(full.component_names) if n.startswith(f'fan{j}-')]))) for j in range(r['fans'])];records.append(dict(heading=heading,scale=scale,bounds=bb,fan_pixels=fanpix,canvas_edge=any(x in (0,128) for x in bb)))
 wide=any(rec['bounds'][2]-rec['bounds'][0]>28 for rec in records if rec['heading'] in ('NW','SE'));sheet(layers,dest,wide);np.savez_compressed(dest/'mesh.npz',vertices=full.vertices,normals=full.normals,materials=full.materials,component_ids=full.component_ids,component_names=np.array(full.component_names));(dest/'recipe.json').write_text(json.dumps(r,indent=2));return dict(id=r['id'],wide_review=wide,records=records)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=4) as pool:res=list(pool.map(run,RECIPES))
 (OUT/'verification.json').write_text(json.dumps(res,indent=2));(ROOT/'recipes.json').write_text(json.dumps(RECIPES,indent=2));rows=[Image.open(OUT/r['id']/'composite-row.png').convert('RGB') for r in RECIPES];im=Image.new('RGB',(max(i.width for i in rows)+145,len(rows)*114+8),'white');d=ImageDraw.Draw(im)
 for j,(r,row) in enumerate(zip(RECIPES,rows)):d.text((6,j*114+32),r['id'],fill='black');d.text((6,j*114+48),f"{r['L']} x {r['B']} px",fill='black');im.paste(row,(145,j*114))
 im.save(OUT/'comparison-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/'comparison-2x.png')
