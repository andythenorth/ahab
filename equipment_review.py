"""Render unoccluded equipment primitives with the same projection as vessels."""
import math,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw
from composer import ROOT,HULLS,hull_input
from render_variants import mesh,DIRS
from src.ahab import SCALE,W,H,HEADING_DEGREES
from src.ahab_core import trace
from src.palette import load_palette
from ui.sheets import write_sheet
from deck_gear import draw,rect

def main():
 root=ROOT/'equipment-previews';root.mkdir(exist_ok=True);pal=load_palette();s,idx=hull_input(next(h for h in HULLS if h['id']=='coastal-g3-112-v1'));n=s['length_px'];yc=s['beam']*SCALE/2;x=n/2;z=7
 def ln(a,b,w=1,c=65):return ([x+a[0],yc+a[1],z+a[2]],[x+b[0],yc+b[1],z+b[2]],w,c)
 mast=ln((0,0,0),(0,0,15),1,66);posts=[ln((0,j,0),(0,j,11),1,66) for j in (-3,3)];cross=ln((0,-3,11),(0,3,11),1,64)
 cab=rect('crane-cab',x-1.5,x+1.5,yc-1.5,yc+1.5,z+2.5,z+5,.25)
 pedestal=dict(name='pedestal',cylinder=[x,yc,z,1.3,2.6],segments=16,fixed=True,smooth=True)
 a,b=x-10,x+10;y0,y1=yc-5,yc+5
 hold=[rect('hold',a+1,b-1,y0+1,y1-1,z,z+.1),rect('coaming-port',a,b,y0,y0+1,z,z+2),rect('coaming-starboard',a,b,y1-1,y1,z,z+2),rect('coaming-fore',a,a+1,y0+1,y1-1,z,z+2),rect('coaming-aft',b-1,b,y0+1,y1-1,z,z+2)]
 cases={
 'mast':([],[],[],[mast]),
 'derrick':([],[],[mast,ln((0,0,2),(12,0,12))],[]),
 'samson-posts':([],[],posts+[cross,ln((0,-3,3),(10,0,10)),ln((0,3,3),(10,0,10))],[]),
 'pallet-booms':([],[],posts+[cross,ln((0,-3,4),(8,-1,8)),ln((0,3,4),(8,1,8))],[]),
 'pedestal-crane':([],[pedestal,cab],[ln((0,0,5),(13,0,13),2)],[]),
 'trawl-booms':([],[],posts+[cross,ln((0,-3,5),(9,-7,10)),ln((0,3,5),(9,7,10))],[]),
 'trawl-gallows':([],[],posts+[cross],[]),
 'covered-hatch':([rect('cover',a,b,y0,y1,z,z+1.4,.35),rect('coaming-seam',x-.5,x+.5,y0,y1,z+1.3,z+1.85)],[],[],[]),
 'open-hold-proxy':(hold,[],[],[]),
 'pallet-platform':([rect('cover',a,b,y0,y1,z,z+.8,.35)],[],[],[])}
 centre=np.array([n/(2*SCALE),s['beam']/2,0.]);cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5]);right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right);sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/SCALE,(H/2-np.arange(H)-.5)/SCALE);origins=np.array([centre[0],centre[1],.43])+sx[...,None]*right+sy[...,None]*up+cam*3
 for name,(ha,solid,lines,ms) in cases.items():
  spec=dict(hatches=ha,gear_solids=solid,gear_lines=lines,mast_lines=ms);paths={};dest=root/name;dest.mkdir(exist_ok=True);(dest/'geometry.json').write_text(json.dumps(spec,indent=2))
  for rec in idx['sprites']:
   heading=rec['heading'];scale=rec['scale'];a=math.radians(HEADING_DEGREES[heading]);co,si=math.cos(a),math.sin(a);rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
   def trans(m):
    vv=m.vertices.copy();vv[:,:,0]=centre[0]+(vv[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True);return SimpleNamespace(vertices=(vv-centre)@rot.T+centre,normals=nn@rot.T,materials=m.materials,component_ids=m.component_ids)
   def tr(m):return trace(m,origins,-cam,affine_grid=True)
   base=np.zeros((H,W),np.uint8);a,b,c=draw(spec,base,np.full((H,W),np.inf),trans,tr,mesh,scale,origins,cam,right,up,centre,rot);comp=np.where(c!=0,c,np.where(b!=0,b,a));assert np.count_nonzero(comp)>0
   p=dest/(heading+'.png');im=Image.fromarray(comp,'P');im.putpalette(pal);im.save(p,transparency=0);paths[heading]=p
  write_sheet(paths,root/(name+'.png'))
 im=Image.new('RGB',(1085,24+109*len(cases)),'white');d=ImageDraw.Draw(im);d.text((5,5),'Unoccluded equipment primitives — native 1x',fill='black')
 for i,name in enumerate(cases):y=24+i*109;d.text((5,y+8),name,fill='black');im.paste(Image.open(root/(name+'.png')).convert('RGB'),(185,y))
 (ROOT/'review/v041').mkdir(exist_ok=True);im.save(ROOT/'review/v041/equipment-isolated-1x.png');print('Independent equipment renders:',len(cases)*8)
 page='<!doctype html><html lang="en"><meta charset="utf-8"><title>Equipment vocabulary</title><h1>Equipment vocabulary</h1><p><a href="/">Back to generator</a></p><p>Unoccluded examples at native 1×; actual equipment is fitted to available deck.</p><table border="1"><tr><th>Primitive</th><th>All headings</th></tr>'
 for name in cases:page+=f'<tr><td>{name}</td><td><img src="/equipment-previews/{name}.png" width="900" height="109" alt="{name}"></td></tr>'
 (ROOT/'ui/equipment.html').write_text(page+'</table></html>')
if __name__=='__main__':main()
