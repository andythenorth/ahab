"""Disposable M11–M15 massing and white tangent-bulwark trials on Ahab 0.6.41."""
import copy,json,sys,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import Polygon,box,Point,LineString
from tools import study_gen2_mail_m1_m5 as M
from src.house_design.passenger import shell,graph_from_parts
from src.house_design.operations import top,bottom,footprint
from src.render_variants import task,mesh,rect
from src.hull import base_ship_faces
from src.raised_ends import build
from src import deck_gear
SIZES=M.SIZES; HEADS=('SW','E'); ROUNDS=('M11','M12','M13','M14','M15')
NAMES={'M11':'Broad low / bridge on main deck','M12':'Stepped forward upper saloon','M13':'Aft passenger block / single hold','M14':'Forward passenger island / split cargo','M15':'Long covered promenade / boat terrace'}
# Fractions are targets; fixed-size loading stations take precedence.
SPANS={
'M11':[(.38,.88),(.35,.85),(.36,.81),(.35,.80),(.42,.87),(.34,.79)],
'M12':[(.35,.86),(.33,.85),(.35,.83),(.34,.81),(.39,.85),(.32,.81)],
'M13':[(.43,.92),(.44,.92),(.46,.90),(.42,.91),(.48,.92),(.42,.91)],
'M14':[(.35,.83),(.32,.83),(.32,.73),(.31,.70),(.35,.72),(.28,.67)],
'M15':[(.34,.90),(.33,.91),(.34,.90),(.33,.83),(.38,.87),(.32,.85)],
}

def setup(n):
 k='R99' if n>=80 else 'G';h,s,idx=M.hull(n,k)
 if n>=80:
  s.pop('_mesh',None);s.pop('_frozen_freight_hull',None);s['new_hull']=True;s['mail_study_rail_height']=1.35
  _,audit=build(s,base_ship_faces(s),['bow'])
 else:audit=None
 return h,s,idx,k,audit

def grammar(h,s,k,stage):
 n=s['length_px'];x,z,w,cy=M.profile(s);B=2*cy
 deck=lambda t:float(np.interp(t,x,z));half=lambda t:float(np.interp(t,x,w))
 def knots(a,b):return np.r_[a,x[(x>a+1e-5)&(x<b-1e-5)],b]
 parts=[];edges=[];holds=[]
 def add(p,parent='hull'):parts.append(p);edges.append([parent,p['name']]);return p
 def block(name,a,b,width,z0,z1,role=None,roof='warm',parent='hull',ch=.35,style='C1'):
  assert b-a>1 and width>1 and z1-z0>.2,(name,a,b,width,z0,z1)
  p=rect(name,a,b,cy-width/2,cy+width/2,z0,z1,min(ch,width*.12,(b-a)*.12))
  p['house_decals']=dict(facade=role,roof=roof,lights=False)
  if role in ('lower-mail','saloon','wheelhouse','companionway'):p['house_decals']['steam_glazing']=style
  return add(p,parent)
 # Gear first, native minimum apertures and mast-step clearance.
 fore=max(n*.085,3.4);aft=n*.93
 if n>=80:fore=max(fore,s['raised_end_cuts']['bow']+3.5)
 pad=2.15 if n<=64 else 3.0;gap=.85;minh=3.4 if n==44 else 5 if n<=64 else 6.5;minzone=pad+gap+minh+.95
 a0,b0=SPANS[stage][SIZES.index(n)];a=max(fore+minzone,a0*n);b=b0*n
 two=stage=='M14' and n>=80 or stage=='M15' and n>=96
 if two:b=min(b,aft-minzone)
 assert b-a>=14,(n,stage,'main span',a,b)
 xx=knots(a,b);zz=np.interp(xx,x,z);ww=np.interp(xx,x,w)
 inset={'M11':.45,'M12':.55,'M13':.65,'M14':.55,'M15':.2}[stage]
 widths=ww-inset; widths[0]-=.12;widths[-1]-=.12;assert min(widths)>1.6
 h1=(2.95 if n==44 else 3.45 if n<=64 else 3.85)+(.25 if stage=='M15' else 0)
 roof=float(max(zz)+h1)
 low=shell('lower-house',xx,widths,cy,float(min(zz)-.22),roof)
 low['sweep']=[[[float(t),cy-v,float(d-.22)],[float(t),cy+v,float(d-.22)],[float(t),cy+v,roof],[float(t),cy-v,roof]] for t,v,d in zip(xx,widths,zz)]
 low['house_decals']=dict(facade='lower-mail',roof='warm',centred_storey=[[float(t),float(d)] for t,d in zip(xx,zz)],steam_glazing='C1')
 if stage=='M15':low['hull_side_run']=[a,b]
 add(low)
 # Width fitted to the actual parent footprint, no generic scaled box.
 span=b-a;u=a+.8;v=b-1.3
 minw=lambda aa,bb:2*float(min(np.interp(knots(aa,bb),xx,widths)))
 bl={44:4.5,64:5.2,80:6.1,96:6.6,112:7.0,128:7.6}[n]
 rad={44:1.1,64:1.3,80:1.5,96:1.65,112:1.8,128:1.9}[n]
 fh={44:6.6,64:7.8,80:9.4,96:10.1,112:11.0,128:12.0}[n]
 # Broad-low branch: bridge and upper saloon are neighbours on main roof, not a stack.
 if stage=='M11' or n==44 and stage in ('M12','M14'):
  ba=u;bb=min(ba+bl,v-2*rad-5.1);assert bb-ba>=3.2
  wingw=minw(ba-.12,bb+.15)*.94
  wing=block('bridge-wing',ba-.12,bb+.15,wingw,roof-.08,roof+.68,roof='steam-deck',parent='lower-house',ch=.12)
  wh=block('wheelhouse',ba,bb,wingw-1.45,top(wing)-.06,top(wing)+(2.45 if n<=64 else 2.9),'wheelhouse','steam-roof','bridge-wing')
  sx=bb+rad+.8;su=sx+rad+.75
  if v-su>=3.8: block('upper-saloon',su,v,minw(su,v)*.84,roof-.08,roof+(2.35 if n<=64 else 2.8),'saloon','warm','lower-house')
  parent=low;stack_z=roof
 else:
  # Different upper deck lengths, heights and bridge platforms; keep distinct stern terrace.
  frac={'M12':.59,'M13':.82,'M14':.72,'M15':.94}[stage]
  uv=min(v,max(u+bl+2*rad+3.2,u+(v-u)*frac));uw=minw(u,uv)*({'M12':.80,'M13':.87,'M14':.79,'M15':.65}[stage])
  uh=(2.40 if n<=64 else 2.95)+(.38 if stage=='M12' else 0)
  upper=block('upper-saloon',u,uv,uw,roof-.08,roof+uh,'saloon','warm','lower-house',style='C2' if stage=='M13' else 'C1')
  parent=upper
  if stage=='M15' and n>=80:
   capw=min(minw(u,uv)-.15,uw+3.1);cap=block('promenade-roof',u,uv,capw,top(upper)-.08,top(upper)+.65,roof='warm',parent='upper-saloon',ch=.12)
   for j,t in enumerate(np.arange(u+1.4,uv-1,4.8)):
    for sign in (-1,1):
     yy=cy+sign*(capw/2-.39);add(rect(f'promenade-post-{j}-{sign}',t-.24,t+.24,yy-.24,yy+.24,roof-.05,bottom(cap)+.06),'lower-house')
   parent=cap
  ba=u+.65;bb=min(ba+bl,uv-2*rad-1.7);assert bb-ba>=3.2,(n,stage,'bridge length')
  pw=parent['box'][3]-parent['box'][2];wingw=pw-.45
  wing=block('bridge-wing',ba-.14,bb+.14,wingw,top(parent)-.08,top(parent)+.68,roof='steam-deck',parent=parent['name'],ch=.12)
  wh=block('wheelhouse',ba,bb,wingw-1.45,top(wing)-.06,top(wing)+(2.5 if n<=64 else 2.95 if stage!='M12' else 3.25),'wheelhouse','steam-roof','bridge-wing')
  sx=bb+rad+.8;stack_z=top(parent)
  # M12 short raised forward island, separate low aft saloon to break the roofline.
  if stage=='M12' and v-uv>=5.0:
   block('aft-saloon',uv+.05,v,minw(uv+.05,v)*.77,roof-.07,roof+2.05,'saloon','warm','lower-house')
 add(dict(name='funnel-1',cylinder=[sx,cy,stack_z-.08,rad,fh],segments=24,fixed=False,smooth=True,steam_funnel=True),parent['name'])
 # Two actual boat meshes placed on exposed roof aft of funnel; skip if too narrow.
 if stage=='M15' and n>=96:
  aa=sx+rad+.7;bb=parent['box'][1]-.9;pw=parent['box'][3]-parent['box'][2];blen=min(5.5,bb-aa)
  if blen>=3.5 and pw>=6.5:
   for sign in (-1,1):
    yy=cy+sign*(pw/2-.95); p=rect('lifeboat-'+str(sign),aa,aa+blen,yy-.65,yy+.65,top(parent)-.07,top(parent)+1.05,.33);p['house_decals']={'roof':'steam-roof'};add(p,parent['name'])
 zones=[(fore,a-.75)]
 if two:zones.append((b+.75,aft))
 for j,(l,rr) in enumerate(zones):
  after=(stage in ('M14','M15') and j==0) or j==1
  length=min(rr-l-pad-gap,n*(.14 if two else .21),15 if two else 24)
  assert length>=minh-.01,(n,stage,'hatch',length)
  if after:hr=rr-pad-gap;hl=hr-length;cr=rr-pad*.5
  else:hl=l+pad+gap;hr=hl+length;cr=l+pad*.5
  width=min(B*(.53 if two else .61),2*min(half(t) for t in knots(hl,hr))-1.5);assert width>=2.4
  holds.append(dict(span=[hl,hr],width=width,crane=cr,reach=(hl+hr)/2,pad=pad))
 if n<=64:
  for p in M.rails(s,k):add(p)
 # Validate supports and 3D overlap, except intentional roof supported by columns.
 by={p['name']:p for p in parts};deckpoly=Polygon([(float(t),cy-float(v)) for t,v in zip(x,w)]+[(float(t),cy+float(v)) for t,v in zip(x[::-1],w[::-1])]);solid=[p for p in parts if not p['name'].startswith('bulwark')]
 for par,name in edges:
  p=by[name]
  if name.startswith('bulwark'):continue
  fp=footprint(p);assert fp.is_valid and fp.area>0,(name,'footprint')
  if par=='hull':assert deckpoly.buffer(.03).covers(fp),(name,'deck')
  else:
   q=by[par];assert abs(bottom(p)-top(q))<=.15,(name,'level',bottom(p),top(q))
   if name!='promenade-roof':assert footprint(q).buffer(.07).covers(fp),(name,'support',par)
 for i,p in enumerate(solid):
  for q in solid[:i]:
   if min(top(p),top(q))-max(bottom(p),bottom(q))>.15:assert footprint(p).intersection(footprint(q)).area<.005,(p['name'],q['name'],'overlap')
 for hold in holds:
  aa,bb=hold['span'];fp=box(aa,cy-hold['width']/2,bb,cy+hold['width']/2)
  assert deckpoly.buffer(.03).covers(fp) and all(fp.intersection(footprint(p)).area<.001 for p in solid),(n,stage,'hold clearance')
 r=dict(id=f'{stage}-{n}',generation=2,family='mail',length_px=n,hull_id=h['id'],seed=41721,ordinal=0,architecture=NAMES[stage],architecture_family='mail',grammar_version=2,preview_parts=parts,steam_study=True,steam_iteration=True,mail_holds=holds,overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays',mail_mesh_study=stage,hull_trial='T' if n>=80 else 'G')
 r['house_graph']=graph_from_parts(r,parts,dict(topology=NAMES[stage],support=edges,hold_reservations=holds));mesh(parts,1)
 # Gear lines checked against house and hatch prisms, with sampled longitudinal segments.
 gear=M.equipment(s,r,parts)
 for A,C,_,_ in gear['gear_lines']:
  for pt in np.linspace(A,C,121):
   for p in solid+gear['hatches']:
    if bottom(p)+.04<pt[2]<top(p)-.04 and footprint(p).contains(Point(*pt[:2])):raise ValueError(('boom collision',p['name']))
 return r

def render_job(arg):
 n,out=arg;h,s,idx,k,audit=setup(n);dest=out/'render'/str(n);dest.mkdir(parents=True,exist_ok=True)
 rs=[];fail=[]
 for st in ROUNDS:
  try:rs.append(grammar(h,s,k,st))
  except Exception as e:fail.append([st,repr(e)])
 # M5T baseline regenerated from prior validated grammar, M5 for small hulls.
 ref=M.grammar(h,s,k,'M5');ref['id']=f'M5-control-{n}'
 if n>=80:
  ref['preview_parts']=[p for p in ref['preview_parts'] if not p['name'].startswith('bulwark')];l=ref['house_graph']['layout'];l['support']=[e for e in l['support'] if not e[1].startswith('bulwark')];ref['house_graph']=graph_from_parts(ref,ref['preview_parts'],l)
 rs.insert(0,ref)
 if n>=80:
  for st in ('M12','M15'):
   q=next((r for r in rs if r['id']==f'{st}-{n}'),None)
   if q:
    for mode in ('white','cap'):
     w=copy.deepcopy(q);w['id']+=f'-{mode}';w['mail_bulwark_paint']=mode;rs.append(w)
 (dest/'recipes.json').write_text(json.dumps(rs,indent=2));(dest/'failures.json').write_text(json.dumps(fail,indent=2));(dest/'spec.json').write_text(json.dumps(s,indent=2))
 if audit:(dest/'wall-audit.json').write_text(json.dumps(audit,indent=2))
 deck_gear.make=M.equipment
 for head in HEADS:task((s,idx,rs,[head],dest))
 print(n,len(rs),fail,flush=True)

def sheet(out,head,white=False):
 sizes=SIZES[2:] if white else SIZES;rows=[('M5 control','M5-control')]+[(st+' '+NAMES[st],st) for st in ROUNDS] if not white else [(st+' / '+mode,st+('' if mode=='hull' else '-'+mode)) for st in ('M12','M15') for mode in ('hull','cap','white')]
 cells=[]
 for i,(label,key) in enumerate(rows):
  for n in sizes:
   # suffix after size for colour variant
   base,sep,mode=key.partition('-');name=f'{base}-{n}-{mode}' if mode in ('white','cap') else f'{key}-{n}'
   p=out/'render'/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'{name}-{n}-{head}.png'
   if p.exists():
    im=Image.open(p).convert('RGBA');cells.append((i,n,im.crop(im.getbbox())))
 if not cells:return
 cw=max(im.width for _,_,im in cells)+10;ch=max(im.height for _,_,im in cells)+16;lw=245
 sh=Image.new('RGB',(lw+len(sizes)*cw+6,26+len(rows)*ch),(191,200,204));d=ImageDraw.Draw(sh);d.text((6,3),('White bulwark variants' if white else 'M11–M15 mail house massing')+' | '+head,fill=(20,28,30))
 for i,n in enumerate(sizes):d.text((lw+i*cw+cw//2-9,12),str(n),fill=(20,28,30))
 for i,(label,_) in enumerate(rows):d.text((6,26+i*ch+4),label,fill=(20,28,30))
 for i,n,im in cells:sh.paste(im,(lw+sizes.index(n)*cw+(cw-im.width)//2,26+i*ch+(ch-im.height)//2),im)
 for sc in (1,2):sh.resize((sh.width*sc,sh.height*sc),Image.Resampling.NEAREST).save(out/f'{"bulwarks" if white else "massing"}-{head}-{sc}x.png')
if __name__=='__main__':
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
 if '--check' in sys.argv:
  for n in SIZES:
   h,s,idx,k,audit=setup(n)
   for st in ROUNDS:
    try:r=grammar(h,s,k,st);print(n,st,'OK',flush=True)
    except Exception as e:print(n,st,repr(e),flush=True)
 else:
  with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(render_job,[(n,out) for n in SIZES]))
  for head in HEADS:sheet(out,head);sheet(out,head,True)
