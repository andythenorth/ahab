import copy,json,importlib.util
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from concurrent.futures import ProcessPoolExecutor
P=Path(__file__).parent
sp=importlib.util.spec_from_file_location('connection',P/'study.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
D=m.D;native=D.paint_faces

def paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=native(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  if not p.get('stairs_study'):continue
  a,b,l,r,z0,z1=p['box'];v=(hits==i)&(abs(normals[...,2])<.2)
  for sign in (-1,1):
   face=v&(normals[...,1]*sign>.83);rr,cc=np.where(face)
   if len(rr)<8:continue
   direction=1 if np.cov(cc,x[face])[0,1]>0 else -1
   direction*=p['stairs_study'];choices=[]
   for k in (3,4):
    for ry in range(rr.min(),rr.max()-k+2):
     for cx in range(cc.min(),cc.max()+1):
      coords=[(ry+j,cx+direction*j) for j in range(k)];treads=[(row,col+direction) for row,col in coords];pts=coords+treads
      if not all(0<=col<face.shape[1] and face[row,col] for row,col in pts):continue
      if not all(z[row,col]<z1-.25 for row,col in pts):continue
      cost=abs(z[coords[0]]-(z1-.8))+abs(z[coords[-1]]-(z0+.55))+.1*abs(x[coords[-1]]-((b-1.3) if p['stairs_study']==1 else (a+1.3)))-k
      choices.append((cost,coords,treads))
   if choices:
    _,coords,treads=min(choices,key=lambda v:v[0]);reserve=np.zeros_like(face)
    for row,col in coords+treads:reserve[row,col]=True
    # Clear any intersecting door/port marking as a whole, not just a pixel.
    # Repaint only the island face; no changes to any other component.
    shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
    old=windows&face;pixels[old]=np.array([9,11,13])[shade[old]];windows[old]=False
    for row,col in treads:pixels[row,col]=9
    for row,col in coords:pixels[row,col]=14
 return windows
D.paint_faces=paint

def run(n):
 h=next(h for h in m.HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=m.hull_input(h);r=next(r for r in json.loads((P/str(n)/'recipes.json').read_text()) if r['id']=='raised');rs=[]
 for tag,direction in [('aft-stair',1),('fore-stair',-1)]:
  q=copy.deepcopy(r);q['id']=tag;next(p for p in q['preview_parts'] if p['name']=='bridge-island')['stairs_study']=direction;q['house_graph']=m.graph_from_parts(q,q['preview_parts'],q['house_graph']['layout']);m.C.check(s,q);rs.append(q)
 d=P/str(n)/'stair-native';m.task((s,idx,rs,['SW','S'],d));(P/str(n)/'stairs-recipes.json').write_text(json.dumps(rs,indent=2))
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as ex:list(ex.map(run,(112,128)))
 for hd in ('SW','S'):
  w,h,left,top=31,30,14,7;im=Image.new('RGB',(left+w*3,top+h*2),(211,218,222))
  for i,n in enumerate((112,128)):
   p=P/str(n)/'native';cs=np.array(Image.open(p/'layers/g2/P-adaptive'/f'raised-{n}-{hd}'/'components.png'));yy,xx=np.where(np.isin(cs,[1,2,3]));cx=(xx.min()+xx.max())//2;cy=(yy.min()+yy.max())//2
   for j,tag in enumerate(('raised','aft-stair','fore-stair')):
    root=p if j==0 else P/str(n)/'stair-native';a=Image.open(root/'sprites/g2/P-adaptive/pixel-hints'/f'{tag}-{n}-{hd}.png').convert('RGBA');a=a.crop((cx-w//2,cy-h//2,cx-w//2+w,cy-h//2+h));im.paste(a,(left+j*w,top+i*h),a)
  im=im.resize((im.width*6,im.height*6),Image.Resampling.NEAREST);dr=ImageDraw.Draw(im)
  for j,label in enumerate(('No stair','Descend aft','Descend forward')):dr.text(((left+j*w)*6+5,8),label,fill='black')
  for i,n in enumerate((112,128)):dr.text((4,(top+i*h)*6+30),f'{n}px',fill='black')
  im.save(P/f'{hd}-stairs-6x.png')
