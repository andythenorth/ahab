from gcv_study import *
from src.house_design.freight import MOTOR,D,compose_motor
from src.house_design.resolved import build_resolved_parts
import inspect
# Adapt the validated previous study. Keep forecastle and poop separate from enclosed house.
src=inspect.getsource(recipe).replace('def recipe(', 'def compact_recipe(')
src=src.replace("a=n*({'A':.57,'B':.64,'C':.60}[mode]-(.055 if n==44 else .025 if n==64 else 0));b=n*.975", "ml=MOTOR[n][0];end0=D[n][0];a=end0-ml-{'A':1,'B':2,'C':3}[mode]-.55;b=min(n*.975,end0+max(1.6,n*.035))")
src=src.replace("end=b-max(1.,n*.018);span=end-start", "end=end0;span=end-start")
src=src.replace("bh=2.95 if n==44 else 3.3 if small else 3.75 if mid else 4.1", "bh=MOTOR[n][3]*{'A':.80,'B':.83,'C':.77}[mode]")
src=src.replace("{'A':.78,'B':.68,'C':.72}[mode]", "{'A':1.0,'B':.76,'C':1.0}[mode]")
src=src.replace("{'A':3.0 if n==44 else 3.6 if small else 4.25 if mid else 4.7,'B':3.75 if n==44 else 4.3 if small else 5.25 if mid else 5.75,'C':2.3 if n==44 else 2.7 if small else 3.1 if mid else 3.5}[mode]", "{'A':3.1 if small else 4.0,'B':3.5 if small else 4.5,'C':2.8 if small else 3.45}[mode]")
src=src.replace("min(4.5 if n==44 else 6.0 if small else 8.0 if mid else 9.0,(be-start)*.46)", "min(MOTOR[n][4]*.75,(be-start)*.46)")
src=src.replace("B*{'A':.61,'B':.65,'C':.70}[mode]", "B*{'A':.49,'B':.53,'C':.57}[mode]")
src=src.replace("if mode!='A' and end-be>2.6", "if mode=='B' and end-be>2.6")
src=src.replace("fh=max(bh+2,6.4 if n==44 else 7.3 if small else 8.4 if mid else 9.6)", "fh=bh+(2.3 if small else 3.2)")
src=src.replace("'gcv-{mode}{sty}'", "'gcv-{mode}{sty}'")
src=src.replace("cargo_reserve=cargo,bridge_floor", "cargo_reserve=cargo,house_length=span,gen3_house_length=ml,bridge_length=bb-ba,gen3_bridge_length=MOTOR[n][4],bridge_floor")
exec(src)

def compact_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=paint(pixels,hits,normals,world,parts,landing,**kw)
 yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  d=p.get('gcv_paint');v=hits==i
  if not d:continue
  roof=v&(normals[...,2]>.9);outline=np.asarray(d['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y)
  deck=roof&(edge>=d['inset']);pixels[deck]=np.asarray([109,110])[(xx[deck]+yy[deck])%2]
  if d.get('dark'):
   side=v&~roof&~windows;shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int);pixels[side]=np.asarray([6,8,10])[shade[side]]
 return windows

def neutral(s,r,p):
 q=equipment(s,r,p)
 if 'study_equipment' in r:q.update(hatch_ramp=[6,8,10,11],coaming_ramp=[5,6,8,10])
 return q

def run(n,out,shared):
 deck_gear.make=neutral;render_variants.paint_faces=compact_paint;root=Path(out)/str(n);root.mkdir(parents=True,exist_ok=True)
 s=json.loads((Path(shared)/str(n)/'spec.json').read_text());idx=json.loads((Path(shared)/str(n)/'headings.json').read_text());rs=[]
 for mode in 'ABC':
  r=compact_recipe(s,n,mode,'W');r['id']='gcv-'+dict(A='F',B='H',C='G')[mode];r['deck_colour']='warm'
  for p in r['preview_parts']:
   if mode=='B' and p.get('gcv_paint',{}).get('kind') in ('base','casing'):p['gcv_paint']['dark']=True
  r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout']);build_resolved_parts(r['house_graph']);rs.append(r)
 for name,obj in [('spec',s),('headings',idx),('recipes',rs)]: (root/(name+'.json')).write_text(json.dumps(obj,indent=2))
 task((s,idx,rs,['SW','S','NE','N'],root/'native'))
 h=next(h for h in HULLS if h['id']==f'coastal-g3-{n}-v1');gs,gi=hull_input(h);g=compose_motor(h,'gcv',42,0,0,'explicit');g.update(id='gcv-gen3',overlays=dict(hatches=True,gear=True,masts=False),deck_colour='warm',pixel_hints='semantic');(root/'control.json').write_text(json.dumps(g,indent=2));task((gs,gi,[g],['SW','S','NE','N'],root/'control'))
 print(n,'done',flush=True)

def sheets(out):
 out=Path(out);cw=148;rh=65;lw=58
 for h in ['SW','S','NE','N']:
  im=Image.new('RGB',(lw+4*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im)
  for j,(m,lab) in enumerate(zip(('gen3','F','G','H'),('Gen 3 / baseline','F / compact','G / high poop','H / stepped casing'))):
   d.text((lw+j*cw+4,5),lab,fill='black')
   for i,n in enumerate(SIZES):
    d.text((5,24+i*rh+18),f'{n} px',fill='black');p=out/str(n)/('control/sprites/g3' if m=='gen3' else 'native/sprites/g2')/'P-adaptive/pixel-hints'/f'gcv-{m}-{n}-{h}.png'
    if p.exists():
     a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,24+i*rh+(rh-a.height)//2),a)
  im.save(out/f'comparison-{h}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/f'comparison-{h}-2x.png')
if __name__=='__main__':
 out,shared=sys.argv[1:3]
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES,[out]*6,[shared]*6))
 sheets(out)
