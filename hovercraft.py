"""Frozen hovercraft bases and discrete, seeded civilian composition grammar.
All dimensions are in native sprite-space units. No hull deformation at composition.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,random,math
import numpy as np
from PIL import Image
import hover_baseline as hb
import hover_shader as hs
ROOT=Path(__file__).resolve().parent
FAMILIES={'hover-pax':'Hoverzellepin — passenger','hover-utility':'Hoverzellepin — utility','hover-freight':'Hoverzellepin — freight'}
# Fixed architecture parts, dimensions selected discretely within size constraints.
COCKPITS=[('compact',8,.48,4.6,2.1,0.8,0),('faceted',10,.62,5.6,3.0,1.2,0),('wide',12,.72,5.2,3.8,1.4,.65),('raised',10,.52,3.7,2.8,1.0,0),('work-cab',8,.38,4.8,1.4,1.2,0),('long-pilot',14,.66,5.8,3.8,1.6,.65),('low-pilot',11,.62,4.3,2.5,1.2,0),('large-pilot',16,.65,6.2,4,1.8,.65),('industrial-cab',18,.43,5.8,2,1.4,0)]
SALOONS=[('short',12,.68,3.8,1.1,2,0),('compact',18,.72,4.4,1.6,2.5,0),('island',24,.75,4.8,2.2,3,.65),('long',34,.77,5.0,2.8,3.5,.65),('coastal',44,.75,5.4,2.8,4,.65),('express',54,.76,4.7,3.3,3.5,0),('large',66,.77,5.7,3.5,4.2,.65),('full',80,.75,6,3.4,4.5,.65),('narrow',22,.60,4.2,1.4,2.8,0),('low',30,.70,3.8,1.6,3.3,0)]
FAN_TYPES=[('single-small',1,8,6.4,5.6),('single-large',1,11,8.3,7.4),('twin-compact',2,7.5,6.4,5.8),('twin-medium',2,10,8.2,7.0),('twin-deep',2,12,9.3,8.5),('quad',4,11,10.5,7.8),('twin-heavy',2,14,10.4,9.2),('quad-heavy',4,13,11.8,9.0),('twin-wide',2,16,11.6,10.5)]
WINDOWS=('small-panes','divided','wraparound','ribbon')
LAYOUTS={'hover-pax':['integrated saloon','raised cockpit','split saloon','vehicle ferry'],'hover-utility':['forward working deck','aft working deck','central cabin'],'hover-freight':['flatdeck carrier','side machinery platform','covered freight','side wheelhouses','elevated aft bridge']}

def mesh_load(path):
 with np.load(path,allow_pickle=False) as a:return SimpleNamespace(vertices=a['vertices'],normals=a['normals'],materials=a['materials'],component_ids=a['component_ids'],component_names=tuple(str(x) for x in a['component_names']))
def mesh_save(m,path):np.savez_compressed(path,vertices=m.vertices,normals=m.normals,materials=m.materials,component_ids=m.component_ids,component_names=np.array(m.component_names))
def combine(a,faces):
 if not faces:return a
 b=hb.compile_faces(faces)
 return SimpleNamespace(vertices=np.concatenate((a.vertices,b.vertices)),normals=np.concatenate((a.normals,b.normals)),materials=np.concatenate((a.materials,b.materials)),component_ids=np.concatenate((a.component_ids,b.component_ids+len(a.component_names))),component_names=a.component_names+b.component_names)
def scale(d):return 1 if d in ('NE','SW','NW','SE') else .78

def compose(h, family, seed, index, strength, selection):
 spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text());r=dict(spec['hover_base']);L,B=r['L'],r['B'];rng=random.Random(f'{seed}:{family}:{L}:{index}:{h["id"]}');
 # Passenger quad selection is unchanged. Working craft can use four fans
 # on broad 96–128 px bases, with a protected central working lane.
 fans=[p for p in FAN_TYPES if (7.5 if L==44 else 8 if L==64 else 10 if L<=96 else 12)<=p[2]<=min(B*.40 if p[1]>1 else B*.56,L*.25) and (L<96 or p[1]>=2) and (p[1]!=4 or (L>=96 and B>=(40 if family=='hover-pax' else 37)))]
 layouts=[x for x in LAYOUTS[family] if (x!='vehicle ferry' or (L>=80 and B>=30)) and (x!='side machinery platform' or (B>=30 and L>=80)) and (x!='raised cockpit' or L>=64) and (x!='side wheelhouses' or (L>=96 and B>=37)) and (x!='elevated aft bridge' or (L>=80 and B>=28))]
 offset=random.Random(f'{seed}:{family}:{L}:layout').randrange(len(layouts));layout=layouts[(offset+(index if strength else 0))%len(layouts)]
 if family=='hover-pax' and layout!='vehicle ferry':fans=[p for p in fans if p[1]!=4]
 if layout=='side machinery platform':fans=[p for p in fans if p[1]>=2]
 if layout=='vehicle ferry':fans=[p for p in fans if p[1]>=2]
 if layout=='side wheelhouses':fans=[p for p in fans if p[1]==4]
 if layout=='elevated aft bridge':fans=[p for p in fans if p[1]==2]
 if not fans:raise ValueError('No feasible fan assembly')
 fp=rng.choice(fans);fid,count,D,fh,depth=fp;x=round(L*.84,1);fy=B*(.36 if count==4 else .25);coords=[(x,0)] if count==1 else [(x,-fy),(x,fy)]
 if count==4:coords += [(round(L*.42,1),-fy),(round(L*.42,1),fy)]
 working_quad=count==4 and family!='hover-pax'
 # Protect the entire longitudinal lane against the outer duct radius,
 # which exceeds the lateral extent of the pylons and nacelles.
 lane_width=2*(fy-D/2-.8)/B if working_quad else 1.0
 # rounded deck support check, using the actual base plan. Conservative aft margin.
 # Propulsion is allowed over the skirt, but cabin and cargo are kept within deck.
 end=math.floor(x-.87*D-1.0);start=max(4,round(L*.12));available=end-start
 if available<10:raise ValueError('No cabin space')
 cp=[p for p in COCKPITS if (8 if L<=64 else 10 if L<=96 else 12)<=p[1]<=min(available-2,L*.32) and p[0]!='raised']
 if layout=='side wheelhouses':cp=[p for p in cp if p[2]<=.43 and p[1]<= (12 if L<112 else 14)]
 elif layout=='elevated aft bridge':cp=[p for p in cp if p[2]<=.48 and p[1]<= (14 if L<112 else 16)]
 elif layout=='side machinery platform':cp=[p for p in cp if p[2]<=.48]
 else:cp=[p for p in cp if p[2]>=.38]
 if not cp:cp=[p for p in COCKPITS if p[1]<=min(available-2,L*.32) and p[2]<=.48]
 c=rng.choice(cp);cid,cl,cw,ch,cf,cr,cs=c;parts=[];chosen={'cockpit':cid,'propulsion':fid};cargo=None
 def add(name,a,b,y,w,z,h,fr=1.5,rr=1.5,sh=0):
  if b-a<2 or w*B<2:raise ValueError('Undersized part')
  if working_quad and y==0:w=min(w,lane_width)
  parts.append([name,a/L,b/L,y,w,z,h,fr,rr,sh])
 def pilot(a,y=0,w=None,z=.25):add('pilot',a,a+cl,y,cw if w is None else w,z,ch,cf,cr,cs)
 def saloon(a,b,kind='cabin',z=.25, maxwidth=.80):
  opts=[p for p in SALOONS if p[1]<=b-a and p[1]>=max(8,(b-a)*(.83 if family=='hover-pax' else .60))]
  if not opts:opts=sorted([p for p in SALOONS if p[1]<=b-a],key=lambda p:p[1],reverse=True)[:2]
  if not opts:return a,0
  p=rng.choice(opts);name,l,w,h,fr,rr,sh=p;chosen[kind]=name;add(kind,a,a+l,0,min(w,maxwidth),z,h,fr,rr,sh);return a+l,h
 if family=='hover-pax':
  if layout=='vehicle ferry':
   a=start;b=end if count==2 else round(L*.76);w=.43 if count==4 else .78;side=.11 if count==4 else .18;cy=(w-side)/2
   for nm,y in [('vehicle-port',-cy),('vehicle-starboard',cy)]:add(nm,a,b,y,side,.25,5.7,1.0,1.0)
   add('vehicle-roof',a,b,0,w,5.95,1.3,1.8,1.8);pilot(a+2,w=min(cw,w-.10),z=7.25);r['passage_halfwidth']=cy-side/2
   # Raised cockpit on actual roof; no false painted doorway.
  elif layout=='raised cockpit' and L>=64:
   b,hgt=saloon(start,end);pilot(start+1,w=min(cw,.58),z=.25+hgt) if hgt and b-start>=cl+1 else pilot(start)
   if L>=96 and hgt and b-start>=40:
    ua=start+cl+3;ub=min(b-3,ua+(30 if L>=112 else 22));add('cabin-tail',ua,ub,0,.55,.25+hgt,2.8,1.7,2.6)
  else:
   pilot(start);b,hgt=saloon(start+cl-1,end-(9 if L<=64 else 12) if layout=='split saloon' and L>=64 else end, maxwidth=.76)
   if layout=='split saloon' and end-b>=8:add('cabin-tail',b+1,end,0,.53,.25,3.4,1.1,2.0)
 elif family=='hover-utility':
  if layout=='forward working deck':
   a=end-cl;pilot(a);cargo=[start,a-1,0,.64]
   if L>=96 and a-start>30:
    add('cabin-tail',a-12,a-1,0,.61,.25,3.4,1.2,1.8);cargo=[start,a-13,0,.64]
  elif layout=='aft working deck':
   pilot(start);b=start+cl
   if end-b>=20 and (L>=96 or rng.choice([True,False])):
    k=16 if L>=112 else 12 if L>=80 else 8;add('cabin-tail',b,b+k,0,.59,.25,3.5);b+=k
   cargo=[b+1,end,0,.64]
  elif layout=='central cabin':
   a=round((start+end-cl)/2);pilot(a);cargo=[start,a-1,0,.60]
 else:
  if layout=='flatdeck carrier':
   a=end-cl;pilot(a);cargo=[start,a-1,0,.70]
  elif layout=='side machinery platform':
   # Centred aft cockpit with equal machinery pods on both sides.
   # Forward cargo lane stays open, with no unilateral cabin or machinery.
   a=end-cl;pilot(a,w=min(cw,.36))
   pod_start=max(start+2,end-(26 if L>=112 else 18))
   pod_end=end;pod_width=.24
   if working_quad:
    # Paired housings between the longitudinal fan pairs, not beneath ducts.
    pod_start=coords[2][0]+(max(depth/2,.47*D)+.8)/.78
    pod_end=x-(max(depth/2,.87*D)+.8)/.78
    pod_width=.18
   if pod_end-pod_start>=4:
    for y in (-.33,.33):add('machine-house',pod_start,pod_end,y,pod_width,.25,3.8,1.2,1.2)
   cargo=[start,a-1,0,.36]
  elif layout=='side wheelhouses':
   # Controls entirely ahead of the forward fan pair, including nacelles.
   fore_limit=coords[2][0]-(max(depth/2,.87*D)+1.1)/.78
   profiles=[p for p in COCKPITS if p[0] in ('work-cab','compact','faceted','low-pilot','wide') and p[1]<=fore_limit-start-.5]
   cid,cl,cw,ch,cf,cr,cs=rng.choice(profiles);chosen['cockpit']=cid
   a=fore_limit-cl-.5;house_y=.28;house_w=.22 if B>=40 else .20
   for name,y in (('pilot-port',-house_y),('pilot-starboard',house_y)):
    add(name,a,a+cl,y,house_w,.25,ch,cf,cr,cs)
   # Optional matching machinery rooms in the old inter-fan wheelhouse bay.
   bay_start=coords[2][0]+(max(depth/2,.47*D)+.9)/.78
   bay_end=x-(max(depth/2,.87*D)+1.0)/.78
   if rng.choice((True,False)) and bay_end-bay_start>=6:
    ml=min(18 if L>=112 else 12,bay_end-bay_start)
    for y in (-.32,.32):add('machine-house',bay_end-ml,bay_end,y,.22,.25,4.5,1.4,1.4)
    chosen['side_machinery']='paired inter-fan rooms'
   # Cargo lane remains open through the paired houses and forward fan pair.
   cargo=[start,bay_end,0,min(.30,lane_width)]
  elif layout=='elevated aft bridge':
   # Twin rear fans only. Tall bridge supported by a substantial machinery deck.
   rear=x-(max(depth/2,.87*D)+1.1)/.78
   base_len=20 if L<=80 else 24 if L<=112 else 28
   base_a=rear-base_len
   base_h=rng.choice((7.0,8.5)) if L>=96 else rng.choice((6.0,7.0))
   base_w=.68 if B>=36 else .70
   add('aft-machine-house',base_a,rear,0,base_w,.25,base_h,1.4,1.4)
   profiles=[p for p in COCKPITS if p[0] in ('faceted','wide','long-pilot','large-pilot','industrial-cab') and p[1]<=base_len-4]
   cid,cl,cw,ch,cf,cr,cs=rng.choice(profiles);chosen['cockpit']=cid
   bridge_a=rear-cl-2
   add('pilot',bridge_a,bridge_a+cl,0,.46 if B>=36 else .49,.25+base_h,max(6.4,ch),cf,cr,cs)
   chosen['machinery_deck']=f'{base_len}px / {base_h}px raised'
   cargo=[start,base_a-1,0,.66]
  else:
   pilot(start);b=end
   if b-start-cl>=6:add('freight-shed',start+cl-1,b,0,.70,.25,4.4,1.2,2.2);cargo=None
   else:cargo=[start+cl+1,b,0,.60]
 if working_quad and cargo:cargo[3]=min(cargo[3],lane_width)
 if cargo and cargo[1]-cargo[0]<4:cargo=None
 # Align platform proxy with actual working deck, not the skirt. One simple cover.
 r.update(id=f'g3-{family}-{L}-{index:04d}',generation=3,family=family,length_px=L,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=6 if layout in ('side wheelhouses','elevated aft bridge') else 5,architecture=layout,label=layout+' / '+cid+' / '+fid,assembly=parts,fan_positions=coords,fans=count,D=D,fh=fh,fan_depth=depth,window_style=rng.choice(WINDOWS if family=='hover-pax' else WINDOWS[:3]),cargo_zone=cargo,primitive_ids=chosen,hover=True)
 validate_symmetry(r)
 validate_working_quad(r)
 validate_freight_revision(r)
 return r

def validate_symmetry(r):
 """Reject unpaired lateral parts, propulsion or cargo in live hover recipes."""
 from collections import Counter
 def key(p,mirror=False):
  name,a,b,y,w,z,h,fr,rr,sh=p
  name=name.replace("vehicle-port","vehicle-side").replace("vehicle-starboard","vehicle-side").replace("pilot-port","pilot-side").replace("pilot-starboard","pilot-side")
  return (name,)+tuple(round(float(v),8) for v in (a,b,-y if mirror else y,w,z,h,fr,rr,sh))
 if Counter(key(p) for p in r["assembly"])!=Counter(key(p,True) for p in r["assembly"]):
  raise ValueError("Asymmetric hovercraft accommodation; reroll vessel")
 f=Counter((round(x,8),round(y,8)) for x,y in r["fan_positions"])
 if f!=Counter((x,-y) for (x,y) in f.elements()):raise ValueError("Asymmetric hovercraft propulsion; reroll vessel")
 if r.get("cargo_zone") and abs(r["cargo_zone"][2])>1e-8:raise ValueError("Asymmetric hovercraft cargo; reroll vessel")

def validate_working_quad(r):
 """Conservative plan-view clearance for new utility/freight quad recipes."""
 if r['fans']!=4 or r['family']=='hover-pax':return
 L,B,D,depth=r['L'],r['B'],r['D'],r['fan_depth']
 if len(r['fan_positions'])!=4 or L<96 or B<37:raise ValueError('Invalid working quad platform')
 def clear(a,b,y,w):
  for x,fy in r['fan_positions']:
   # Fan axial dimensions are deliberately not compressed by the shader.
   # Check both canonical and .78 compressed heading-space envelopes.
   for sc in (1.,.78):
    if a*sc < x*sc+max(depth/2,.47*D)+.25 and b*sc > x*sc-max(depth/2,.87*D)-.25 and abs(y-fy)<w/2+D/2+.25:
     raise ValueError('Working quad component intersects propulsion envelope')
 for name,a,b,y,w,*_ in r['assembly']:clear(a*L,b*L,y*B,w*B)
 if r.get('cargo_zone'):
  a,b,y,w=r['cargo_zone'];clear(a,b,y*B,w*B)

def validate_freight_revision(r):
 """Validate revised freight arrangements in canonical and compressed views."""
 if r.get('grammar_version',0)<6:return # historical recipes stay inspectable
 layout=r['architecture'];L,B,D,depth=r['L'],r['B'],r['D'],r['fan_depth']
 if layout not in ('side wheelhouses','elevated aft bridge'):return
 if r['family']!='hover-freight':raise ValueError('Freight-only architecture')
 pilots=[p for p in r['assembly'] if p[0].startswith('pilot')]
 fore=min(x for x,y in r['fan_positions'])-(max(depth/2,.87*D)+.25)/.78
 if layout=='side wheelhouses':
  if r['fans']!=4 or len(pilots)!=2 or any(p[2]*L>fore or p[3]==0 for p in pilots):raise ValueError('Paired wheelhouses must precede all four fans')
 else:
  bases=[p for p in r['assembly'] if p[0]=='aft-machine-house']
  if r['fans']!=2 or len(r['fan_positions'])!=2 or any(x<L*.75 for x,y in r['fan_positions']) or len(pilots)!=1 or len(bases)!=1:raise ValueError('Raised aft bridge requires twin rear propulsion and machinery deck')
  p,b=pilots[0],bases[0]
  if p[3]!=0 or b[3]!=0 or p[1]<b[1] or p[2]>b[2] or p[4]>b[4] or abs(p[5]-b[5]-b[6])>1e-6 or p[5]<6 or b[2]*L>fore:raise ValueError('Bridge must sit on raised aft machinery deck')
 for p in r['assembly']:
  if p[0].startswith('pilot') or p[0]=='aft-machine-house':
   if p[2]*L>fore:raise ValueError('House crosses propulsion envelope')
 if r.get('cargo_zone'):
  a,b,y,w=r['cargo_zone']
  for name,pa,pb,py,pw,*_ in r['assembly']:
   if a<pb*L and b>pa*L and abs(y-py)<(w+pw)/2:raise ValueError('Cargo overlaps house')


def build_parts(r):
 validate_symmetry(r)
 validate_working_quad(r)
 validate_freight_revision(r)
 L,B=r['L'],r['B'];z=(4.5 if L<64 else 5.2 if L<96 else 6)+2.5;body=[];fans=[];cargo=[]
 for name,a,b,y,w,dz,h,fr,rr,sh in r['assembly']:hs.cabin_shape(body,name,L*a,L*b,B*y,B*w,z+dz,h,fr,rr,sh)
 if any(p[0]=='vehicle-roof' for p in r['assembly']):
  p=next(p for p in r['assembly'] if p[0]=='vehicle-roof');hb.block(body,'ramp',max(3,L*p[1]-3),L*p[1]+3,0,B*r['passage_halfwidth']*1.7,z+.42,.55,.45)
 D=r['D'];radius=D/2;top=z+r['fh']
 for i,(x,y) in enumerate(r['fan_positions']):
  name=f'fan{i}';hb.loft(fans,name+'-pylon',[(D*1.08,D*.56,1.15,z+.16),(D*.79,D*.48,.9,top-radius+.8)],x-D*.17,y);hs.nacelle(fans,name,x,y,top-radius*.58,D);hb.duct(fans,name,x,y,top,radius,1.25 if D<10 else 1.6,r['fan_depth'],blade_phase=math.pi/2)
 if r.get('cargo_zone') and r.get('overlays',{}).get('hatches'):
  a,b,y,w=r['cargo_zone'];hb.block(cargo,'cargo',a,b,B*y,B*w,z+.44,.9,.6)
 return body,fans,cargo

def row_layout(r,headings):
 # Frozen layout determined by beam, never by whichever view happens to be rendered.
 # Expanded width only for wide craft; don't silently clip or shrink.
 wide=r['B']>28;ew=28 if not wide else int(math.ceil(r['B']/4)*4+4)
 bh,dh=(56,78) if wide else (48,66)
 if len(headings)==2:return [('SW',10,128,bh),('S',150,113,dh)],(273,dh+20)
 widths=[ew,113,128,113,ew,113,128,113];heights=[89,dh,bh,dh,89,dh,bh,dh];xs=[20,60,190,330,460,500,630,770] if not wide else list(np.cumsum([20]+[w+12 for w in widths[:-1]]));return list(zip(hb.HEAD,xs,widths,heights)),(900 if not wide else int(xs[-1]+widths[-1]+17),109)

def render(r,headings,dest):
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);root=ROOT/'vocabulary/hulls'/r['hull_id'];base=mesh_load(root/'mesh.npz');body,fans,cargo=build_parts(r);bm=combine(base,body);fm=combine(bm,fans);cm=combine(fm,cargo)
 names=('base','cabin','propulsion','cargo','vents','windows','no-decals','no-windows','composite');layers={k:{} for k in names};records=[]
 for d in headings:
  a=np.asarray(Image.open(root/(d+'.png'))).copy();b,*_=hs.shade(r,bm,d,scale(d));c,*_=hs.shade(r,fm,d,scale(d));e,f,ids,ve,wi=hs.shade(r,cm,d,scale(d));ca=np.where(b!=a,b,0).astype(np.uint8);pr=np.where(c!=b,c,0).astype(np.uint8);cg=np.where(e!=c,e,0).astype(np.uint8);nd=np.where(ve!=0,ve,e).astype(np.uint8)
  rebuilt=a.copy()
  for v in (ca,pr,cg,ve,wi):rebuilt=np.where(v!=0,v,rebuilt)
  assert np.array_equal(rebuilt,f),'Layer reconstruction'
  for k,v in zip(names,(a,ca,pr,cg,ve,wi,e,nd,f)):
   layers[k][d]=v;hb.save(v,dest/f'{d}-{k}.png')
  bb=hb.bounds(f);assert all(x not in (0,128) for x in bb) or (r['L']==128 and d in ('NE','SW') and bb[0]==0 and bb[2]==128),('canvas',r['id'],d,bb)
  records.append(dict(heading=d,bounds=bb,windows=int(np.count_nonzero(wi)),cargo=int(np.count_nonzero(cg))))
 slots,size=row_layout(r,headings); canv={k:Image.new('P',size,255 if k in ('base','composite','no-windows','no-decals') else 0) for k in names}
 for im in canv.values():im.putpalette(hb.PAL)
 for d,x,w,h in slots:
  l,t,rr,b=hb.bounds(layers['composite'][d]);assert rr-l<=w and b-t<=h,(r['id'],d,rr-l,b-t,w,h);cx=max(rr-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,78:37,66:41,56:44,48:46}[h]))
  for k,im in canv.items():im.paste(Image.fromarray(layers[k][d],'P').crop((cx,cy,cx+w,cy+h)),(int(x),10))
 out={}
 for k,im in canv.items():p=dest/(k+'-row.png');im.save(p,**({'transparency':0} if k not in ('base','composite','no-windows','no-decals') else {}));out[k]=str(p)
 aa={k:np.asarray(im) for k,im in canv.items()};rec=aa['base'].copy()
 for k in ('cabin','propulsion','cargo','vents','windows'):rec=np.where(aa[k]!=0,aa[k],rec)
 assert np.array_equal(rec,aa['composite'])
 mesh_save(cm,dest/'mesh.npz');(dest/'recipe.json').write_text(json.dumps(r,indent=2));(dest/'verification.json').write_text(json.dumps(records,indent=2));return dict(rows=out,size=size,records=records,geometry={'assembly':r['assembly'],'fans':r['fan_positions'],'cargo_zone':r['cargo_zone'],'window_style':r['window_style']})

def task(job):
 rs,headings,folder=job;return [(r,render(r,headings,Path(folder)/r['id'])) for r in rs]
