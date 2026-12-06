"""Ahab 0.6.29 native study. Run from checkout: PYTHONPATH=. python study.py OUTPUT."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,hull_input,SIZES
from src.hull import hull_rings,SCALE,ship_faces
from src.mesh import compile_faces,mesh_save
from src.house_design.graph import build_parts
from src.house_design.passenger import shell,graph_from_parts
from src.house_design import freight,tanker
from src.render_variants import task,DIRS
from src import deck_gear

def common(base,n):
 s={k:copy.deepcopy(v) for k,v in base.items() if not k.startswith('_')};s.update(name=f'study-g2-common-{n}',new_hull=True,bow_rake_ratio=(.55+.4*(n-44)/84)/n)
 for row in s['stations']:row[5]=0.
 return s

def geometry(s,n,f,branch):
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2;B=s['beam']*SCALE;yc=B/2;z=s['deck_z']*SCALE;parts=[]
 def raised(a,b,h,name):
  xx=np.unique(np.r_[a,xs[(xs>a+1e-7)&(xs<b-1e-7)],b]);ww=np.maximum(np.interp(xx,xs,hw)-.025,.04)
  p=shell(name,xx,ww,yc,z-.12,z+h);p.update(rail_colour='hull',hull_side_run=[a,b]);parts.append(p)
 def node(id,role,a,b,w,h,on='hull',decals=None,fit=False):
  return dict(id=id,role=role,on=on,span=[a,b],width=w,height=h,decals=decals or {},fit_stern=fit)
 cabin=dict(glazing='cabin',door='side',roof='deck');bridge=dict(glazing='bridge',running_light=True,roof='deck')
 fore=n*{'gcv':.20,'bulker':.15,'tanker':.13}[f]*(.78 if branch=='B' else 1)
 raised(.02,fore,1.4 if n<=64 else 2.05,'forecastle')
 end=n*.96
 if f=='gcv':
  start=n*{44:.54,64:.60,80:.64,96:.64,112:.66,128:.67}[n]-(n*.045 if branch=='B' else 0);ph=1.35 if n<=64 else 2.2;raised(start,end,ph,'poop')
  a=start+.4;b=a+min(7.5 if n<=64 else 10.2 if n<=96 else 12,(end-a)*.55);ce=end-.7;fw=2.4 if n<=64 else 3.1 if n<=96 else 3.5;x=(b+ce)/2
  nodes=[node('accommodation','base',a,b,B*.78,3.1 if n<=64 else 3.6,decals=cabin,fit=True),node('bridge','bridge',a+.3,b-.35,B*.56,3.15 if n<=64 else 3.55,'accommodation',bridge),node('machinery','service',b-.04,ce,B*.72,1.75 if n<=64 else 2.2,decals={'roof':'deck'},fit=True),node('stack','funnel',x-fw/2-.04,x+fw/2+.04,fw,7.2 if n<=64 else 9.3,'machinery')]
  spans=[(fore+1.4,start-1.2)];pipes=[]
 else:
  start=n*(.77 if n<=64 else .80);ph=.85 if f=='tanker' else 1.3;raised(start,end,ph,'poop');anchor=n*({44:.38,64:.32,80:.31,96:.39,112:.31,128:.36}[n]+(.06 if branch=='B' else 0));il=min(11.4,max(6.8,n*.105));a=anchor-il/2;b=anchor+il/2;fw=2.25 if n<=64 else 3.;x=(start+end)/2
  nodes=[node('island','base',a,b,B*(.88 if f=='bulker' else .70),2.35 if f=='bulker' else (4.1 if branch=='B' else 3.45),decals={'roof':'deck'},fit=True),node('bridge','bridge',a+.35,b-.4,B*.56,3.2 if n<=64 else 3.7,'island',bridge),node('machinery','service',start+.3,end-.45,B*.76,2.25 if n<=64 else 3.,decals=cabin,fit=True),node('stack','funnel',x-fw/2-.04,x+fw/2+.04,fw,7.4 if n<=64 else 9.4,'machinery')]
  spans=[(fore+1,a-1),(b+1,start-1.1)];pipes=[(fore+.8,start-.8)] if f=='tanker' else []
 g=dict(version=1,archetype='study-steam',family=f,nodes=nodes);houses=build_parts(s,g)
 for p in houses:
  if 'cylinder' in p:p['cylinder'][2]+=ph;p['steam_funnel']=True
  elif f=='gcv' or p['name']=='machinery':p['box'][4]+=ph;p['box'][5]+=ph
 parts+=houses;return parts,spans,pipes,g

native_make=deck_gear.make
def equipment(s,r,parts):
 if 'study_equipment' not in r:return native_make(s,r,parts)
 B=s['beam']*SCALE;yc=B/2;z=s['deck_z']*SCALE;n=s['length_px'];f=r['family'];e=r['study_equipment'];hs=[];ls=[];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];ww=rings[:,-1,1]-rings[:,0,1]
 def width(a,b,frac):return min(B*frac,min(np.interp(np.linspace(a,b,20),xs,ww))-.6)
 R=deck_gear.rect
 if f=='tanker':
  for a,b in e['pipes']:
   w=width(a,b,.57);top=z+1.0;hs.append(R('tank-trunk',a,b,yc-w/2,yc+w/2,z-.10,top,.3))
   for y in (yc-w*.33,yc+w*.33):ls.append(([a+.8,y,top+.4],[b-.8,y,top+.4],1,17))
   for x in np.linspace(a+2,b-2,max(2,round((b-a)/11))):hs.append(R('tank-access',x-.65,x+.65,yc-.8,yc+.8,top-.05,top+.55,.15))
 else:
  for a,b in e['spans']:
   if b-a<4:continue
   count=max(1,round((b-a)/26));gap=1.8;length=(b-a-gap*(count-1))/count
   for j in range(count):
    l=a+j*(length+gap);rr=l+length;w=width(l,rr,.68 if f=='gcv' else .76);y0=yc-w/2;y1=yc+w/2
    if w<3:continue
    if f=='gcv':hs.append(R('cover',l,rr,y0,y1,z-.08,z+1.15,.3))
    else:
     t=.8;hs.extend([R('hold',l+t,rr-t,y0+t,y1-t,z-.08,z+.12),R('coaming-port',l,rr,y0,y0+t,z-.08,z+1.35),R('coaming-starboard',l,rr,y1-t,y1,z-.08,z+1.35),R('coaming-fore',l,l+t,y0+t,y1-t,z-.08,z+1.35),R('coaming-aft',rr-t,rr,y0+t,y1-t,z-.08,z+1.35)])
   if f=='gcv':
    x=a-.75;h=9 if n<=64 else 12 if n<=96 else 15;ls.extend([([x,yc,z],[x,yc,z+h],1 if n<=64 else 2,66),([x,yc,z+2],[min(b-1,x+(b-a)*.45),yc,z+h*.83],1,65)])
    if n>=96:
     x=b+.45;ls.extend([([x,yc,z],[x,yc,z+h*.85],1,66),([x,yc,z+2],[max(a+1,x-(b-a)*.32),yc,z+h*.65],1,65)])
 return dict(hatches=hs,gear_solids=[],gear_lines=ls,mast_lines=[],styles=['study'])

def run(n,out):
 deck_gear.make=equipment;root=Path(out)/str(n);root.mkdir(parents=True,exist_ok=True);h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');base,idx=hull_input(h);s=common(base,n);rs=[]
 for f in ('gcv','bulker','tanker'):
  for branch in ('A','B') if n in (64,96,128) else ('A',):
   p,spans,pipes,g=geometry(s,n,f,branch);r=dict(id=f'{f}-{branch}',hull_id=s['name'],family=f,generation=2,length_px=n,seed=42,ordinal=0,grammar_version=2,preview_parts=p,overlays=dict(hatches=True,gear=f!='bulker',masts=False),study_equipment=dict(spans=spans,pipes=pipes),deck_colour='warm',pixel_hints='semantic');r['house_graph']=graph_from_parts(r,p,dict(source_graph=g));rs.append(r)
 for name,data in [('spec',s),('headings',idx),('recipes',rs)]: (root/(name+'.json')).write_text(json.dumps(data,indent=2))
 mesh_save(compile_faces(ship_faces(s)),root/'common-hull.npz');result=task((s,idx,rs,['SW','S','NE','N'],root/'revised'));print(n,'revised',len(result['records']),flush=True)
 controls=[]
 for f in ('gcv','bulker','tanker'):
  r=tanker.compose(h,42,0,0,'explicit') if f=='tanker' else freight.compose(h,f,42,0,0,'explicit');r.update(id=f'{f}-control',overlays=dict(hatches=True,gear=f!='bulker',masts=False),deck_colour='warm',pixel_hints='semantic');controls.append(r)
 (root/'controls.json').write_text(json.dumps(controls,indent=2));task((base,idx,controls,['SW','S'],root/'control'));print(n,'controls',flush=True)

def sheet(out,rows,columns,name):
 out=Path(out);w=144;h=64;left=82;top=23;im=Image.new('RGB',(left+w*len(columns),top+h*len(rows)),(213,220,224));d=ImageDraw.Draw(im)
 for j,(label,_,_,_) in enumerate(columns):d.text((left+j*w+4,4),label,fill='black')
 for i,(n,heading) in enumerate(rows):
  yy=top+i*h;d.text((4,yy+15),f'{n}px {heading}',fill='black')
  for j,(_,kind,f,branch) in enumerate(columns):
   path=out/str(n)/kind/'sprites/g2/P-adaptive/pixel-hints'/f'{f}-{branch}-{n}-{heading}.png'
   if not path.exists():continue
   a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(left+j*w+(w-a.width)//2,yy+(h-a.height)//2),a)
 im.save(out/(name+'-1x.png'));im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/(name+'-2x.png'))

def review(out):
 for heading in ('SW','S','NE','N'):sheet(out,[(n,heading) for n in SIZES],[(f,'revised',f,'A') for f in ('gcv','bulker','tanker')],f'families-{heading}')
 sheet(out,[(n,'SW') for n in SIZES],[(f'{f} old','control',f,'control') if b=='control' else (f'{f} new','revised',f,'A') for f in ('gcv','bulker','tanker') for b in ('control','A')],'control-comparison')
 sheet(out,[(n,'SW') for n in (64,96,128)],[(f'{f} {b}','revised',f,b) for f in ('gcv','bulker','tanker') for b in ('A','B')],'branches')
if __name__=='__main__':
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
 if len(sys.argv)<3:
  with ProcessPoolExecutor(max_workers=5) as ex:list(ex.map(run,SIZES,[str(out)]*6))
 review(out)
