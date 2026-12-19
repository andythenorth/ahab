"""Native resolution deck equipment proxies. Coordinates in canonical sprite-px space.
Solids use the existing ray tracer; thin members are depth-tested projected strokes.
"""
import random
from .component_geometry import hold_sections, span_stations
import numpy as np
from .house_design.structure_shader import legacy_or_view_tones
from .hull import SCALE,hull_rings
# Reserved, non-overlapping indexed ramps, avoiding special/animated colours.
DECK={1:105,2:106,3:107,4:108,5:109,6:109,7:110,8:111,9:111}
HATCH=[97,99,101,103]; COAMING=[96,97,98,100]; HOLD=[40,41,42,43]; GEAR=[61,63,65,66]

def rect(name,a,b,c,d,e,f,ch=0):return dict(name=name,box=[float(x) for x in (a,b,c,d,e,f)],ch=ch,window=False)
def make(s,r,parts):
 if r.get("mail_packet"):
  from .house_design.mail_packet import equipment
  return equipment(r,parts,spec=s)
 if r.get("frozen_freight"):
  from .frozen_freight import equipment
  return equipment(r,parts,spec=s)
 if r.get("tanker_g2"):
  from .house_design.tanker_g2 import equipment
  return equipment(s,r,parts)
 if r.get("collier_reviewed"):
  from .house_design.collier_reviewed import equipment
  return equipment(s,r,parts)
 if r.get("collier_g2"):
  from .house_design.collier_g2 import equipment
  return equipment(s,r,parts)
 if r.get("gcv_g2"):
  from .house_design.gcv_g2 import equipment
  return equipment(s,r,parts)
 if r.get('steam_study'):
  return steam_study_equipment(s,r,parts)
 if r.get("gen4_cargo"):
  from .vessels import gen4_cargo
  return gen4_cargo.equipment(s,r,parts)
 n=s['length_px'];B=s['beam']*SCALE;yc=B/2;g=r['generation'];f=r['family'];source=r.get('architecture_family',f);opt=r.get('overlays',{});rng=random.Random(f'{r.get("seed",0)}:{r.get("ordinal",0)}:{r.get("hatch_seed",0)}:hatch');gr=random.Random(f'{r.get("seed",0)}:{r.get("ordinal",0)}:{r.get("gear_seed",0)}:gear');mr=random.Random(f'{r.get("seed",0)}:{r.get("ordinal",0)}:{r.get("mast_seed",0)}:mast')
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];widths=abs(rings[:,-1,1]-rings[:,0,1]);
 def deck(x):return float(np.interp(x,xs,zs))
 def beam(a,b):return float(min(np.interp(span_stations(xs,a,b),xs,widths)))
 # Reserve every house footprint, including bridge wings and funnels.
 busy=[]
 for p in parts:
  if 'box' in p:busy.append(tuple(p['box'][:2]))
  else:
   x,y,z,rad,h=p['cylinder'];busy.append((x-rad,x+rad))
 free=[];start=max(round(n*.09),s.get('fore_bulwark',{}).get('end_x',0)+1.5);end=round(n*.93)
 for a,b in sorted(busy)+[(end,n)]:
  if min(a-1.5,end)-start>=6:free.append((start,min(a-1.5,end)))
  start=max(start,b+1.5)
 cargo=f!='tanker' and (source in ('gcv','bulker','packet','barge') or f=='trawler' or (f in ('pax','mail') and 'island' in r.get('architecture','').lower()))
 hatch=[];solids=[];lines=[];masts=[];descriptions=[]
 if f=='tanker' and 'tank_deck' in r:
  from .house_design.tanker import tank_equipment
  tank_equipment(free,deck,beam,yc,opt,r['tank_deck'],hatch,lines)
 elif f=='tanker' and (r.get('family_grammar') or r.get('family_study')):
  for i,(a,b) in enumerate(free):
   if b-a<10:continue
   start,stop=a+3,b-2
   if opt.get('hatches'):
    count=max(1,int((stop-start)/9))
    for j,x in enumerate(np.linspace(start,stop,count+2)[1:-1]):
     z=deck(x)
     hatch.append(rect(f'tank-access-{i}-{j}',x-1.35,x+1.35,yc-1.45,yc+1.45,z-.18,z+.62,.28))
   if opt.get('gear'):
    y=yc-min(2.65,beam(start,stop)*.25)
    lines.append(([start,y,deck(start)+.72],[stop,y,deck(stop)+.72],1,65))
    for j,x in enumerate((start,stop)):
     z=deck(x)
     solids.append(rect(f'tank-vent-{i}-{j}',x-.58,x+.58,y-.55,y+.55,z-.12,z+1.72,.12))
 if f=='mail' and (r.get('family_grammar') or r.get('family_study')):
  # The cargo role belongs to the largest clear space, not every gap.
  free=sorted(free,key=lambda span:span[1]-span[0],reverse=True)[:1]
  cargo=True

 # Reserve a 3px working strip ahead of each hold, irrespective of layer toggles;
 # rerolling equipment cannot shift or intersect the hatch footprint.
 for i,(a,b) in enumerate(free):
  if b-a<9 or not cargo:continue
  x=a+1.4;z=deck(x);span=b-a;h=(8 if n<=44 else 11 if n<=64 else 14 if n<=96 else 16);h+=gr.choice([-1,0,1]);l=a+4;rgt=b-.8
  count=1 if f=='barge' or (f=='mail' and (r.get('family_grammar') or r.get('family_study'))) or rgt-l<21 else rng.choice([1,2]) if rgt-l<36 else rng.choice([2,3]);gap=2.4;step=(rgt-l-(count-1)*gap)/count
  if opt.get('hatches'):
   style=rng.choice(['open','covered']) if f=='barge' and s.get('fore_bulwark') else 'open' if f in ('barge','bulker') else 'platform' if source=='packet' and g==3 else 'covered'
   for j in range(count):
    L=l+j*(step+gap);R=L+step;w=min(beam(L,R)*((.79 if f=='barge' else .68)+rng.choice([-.04,0,.04])),B*.81);bottom=min(deck(L),deck(R))-.18;top=max(deck(L),deck(R))+(1.8 if f=='barge' else 1.35)
    if w<3.7 or R-L<3.5:continue
    y0,y1=yc-w/2,yc+w/2
    if style=='open' and R-L>4 and w>4:
     t=1.;floor=max(deck(L),deck(R))+.08
     hatch.extend(rect(f'hold-{i}-{j}' if role=='floor' else f'coaming-{i}-{j}-{role}',*bounds) for role,bounds in hold_sections(L,R,y0,y1,bottom,floor,top,t))
    else:
     ht=top if style=='covered' else max(deck(L),deck(R))+.8
     hatch.append(rect(f'cover-{i}-{j}',L,R,y0,y1,bottom,ht,.35))
     if style=='covered' and R-L>=12:
      # A single raised seam, wide enough to render; optional split covers.
      mid=(L+R)/2;hatch.append(rect(f'coaming-{i}-{j}-seam',mid-.5,mid+.5,y0,y1,ht-.05,ht+.45))
   descriptions.append(style)
  if opt.get('gear'):
   if f=='barge':style=gr.choice(['crane','none']) if n>=64 else 'none'
   elif f=='trawler':style=gr.choice(['trawl-boom','gallows']) if g==3 else 'gallows'
   elif g==2:style='derrick'
   elif source=='packet':style=gr.choice(['posts','pallet-boom','crane'])
   else:style=gr.choice(['derrick','posts','crane']) if n>=64 else 'derrick'
   style=r.get('gear_style_override',style)
   def line(A,C,width=1,col=65):lines.append((list(A),list(C),width,col))
   reach=min(b-1,x+max(4,min(14,span*.67)))
   if style=='crane':
    solids.extend([dict(name=f'pedestal-{i}',cylinder=[x,yc,z-.2,1.2,2.7],segments=16,fixed=True,smooth=True),rect(f'crane-cab-{i}',x-1.5,x+1.5,yc-1.5,yc+1.5,z+2.4,z+4.9,.25)])
    line([x,yc,z+4.5],[reach,yc,z+h*.8],2,65)
   elif style in ('posts','pallet-boom','gallows','trawl-boom'):
    sep=min(beam(x-.5,x+.5)*.25,3.5);ys=[yc-sep,yc+sep];hh=h*.73 if style in ('gallows','pallet-boom') else h
    for y in ys:line([x,y,z],[x,y,z+hh],1,66)
    line([x,ys[0],z+hh],[x,ys[1],z+hh],1,64)
    if style!='gallows':
     for j,y in enumerate(ys):
      ey=yc if style!='trawl-boom' else yc+(-1 if j==0 else 1)*min(B*.46,sep+2.2)
      line([x,y,z+hh*.48],[reach,ey,z+hh*.92],1,65)
   elif style=='derrick':
    line([x,yc,z],[x,yc,z+h],1 if n<=64 else 2,66);line([x,yc,z+2],[reach,yc,z+h*.78],1,65)
   descriptions.append(style)
 # A navigation mast on the forward exposed deck or wheelhouse roof; vertical shaft and horizontal crossbar only.
 if opt.get('masts') and f not in ('barge','bidi','roro'):
  if r.get('geometry_source')=='house_graph':
   from .house_design.resolved import parts_for_role
   roofs=[p for p in parts_for_role(r,parts,'wheelhouse') if 'box' in p]
  else:roofs=[p for p in parts if p['name'].startswith('wheelhouse') and 'box' in p]
  if roofs:
   a,b,c,d,e,z=roofs[0]['box'];x=(a+b)/2;y=yc;h=mr.choice([4,5]) if n<=64 else mr.choice([6,8,9]);masts.append(([x,y,z-.1],[x,y,z+h],1,66))
   if n>=80:masts.append(([x,y-1.5,z+h*.73],[x,y+1.5,z+h*.73],1,65))
 return dict(hatches=hatch,gear_solids=solids,gear_lines=lines,mast_lines=masts,styles=descriptions)

def draw(spec,base,depth,trans,tr,mesh,scale,origins,cam,right,up,centre,rot,*,mast_evidence=None):
 """Return transparent, already-occluded overlays in compositing order."""
 depth=depth.copy()
 def solids(parts,ramps,evidence=None):
  out=np.zeros_like(base)
  if not parts:return out
  dd,nn,_,ids=tr(trans(mesh(parts,scale)));vis=dd<depth-1e-8
  shade=np.where(nn[...,2]>.9,3,legacy_or_view_tones(nn)).astype(int)
  floor_boxes={tuple(p["hold_span"]):p["box"] for p in parts if p.get("hold_style")=="floor"}
  hold_tops={tuple(p["hold_span"]):p["box"][5] for p in parts if p.get("hold_style")=="port"}
  for j,p in enumerate(parts):
   mask=vis&(ids==j+1)
   ramp=tuple(v+30 if 40<=v<=47 else v for v in ramps(p))
   out[mask]=np.asarray(ramp)[shade[mask]]
   if spec.get('r18') and 'hold_style' in p:
    world=(origins-np.where(mask,dd,0)[...,None]*cam-centre)@rot+centre
    world[...,0]=centre[0]+(world[...,0]-centre[0])/scale
    x,y,z=(world*SCALE).transpose(2,0,1)
    normal=nn@rot; a,b,l,u,z0,z1=p['box'];role=p['hold_style'];top=mask&(normal[...,2]>.85);wall=mask&(abs(normal[...,2])<.3)
    finish=spec.get('hold_finish')
    if role=='floor':
     out[mask]=2 if finish in ('r22','r22-soft','r22-depth','r22-depth-soft') else 3
     if finish=='r22-unified':
      from .house_design.hold_shader import paint_interior
      paint_interior(out,mask,x,y,z,p['box'],hold_tops[tuple(p['hold_span'])],(up@rot)*np.array([scale,1,1]),abs(right@rot[:,0])*scale)
     elif finish in ('r22-depth','r22-depth-soft'):
      from .house_design.hold_shader import paint_floor
      paint_floor(out,mask,x,y,p,cam@rot,soft=finish=='r22-depth-soft')
    else:
     inner=wall&(((normal[...,1]>.8)&(role=='port'))|((normal[...,1]<-.8)&(role=='starboard'))|((normal[...,0]>.8)&(role=='fore'))|((normal[...,0]<-.8)&(role=='aft')))
     outer=wall&~inner;out[outer]=np.asarray([145,146,147,148])[shade[outer]];out[top]=150
     t=np.clip((z-z0)/(z1-z0),0,1);out[inner]=np.select([t[inner]<.28,t[inner]<.58,t[inner]<.82],[2,4,6],default=7)
     if role in ('port','starboard'):
      start,end=p['hold_span'];pitch=(end-start)/max(2,round((end-start)/4.2));phase=np.mod(x-start,pitch)
      out[inner&(abs(phase-pitch/2)<.37)]=3
      q=(end-start)/max(3,round((end-start)/2.05));out[outer&(np.mod(x-start,q)<.72)&(t<.76)]=144
     if finish in ('r22','r22-soft','r22-depth','r22-depth-soft','r22-unified'):
      from .house_design.hold_shader import paint_coaming
      paint_coaming(out,inner,outer,shade,x,z,p,floor_boxes[tuple(p['hold_span'])][5],abs(right@rot[:,0])*scale,soft=finish in ('r22-soft','r22-depth-soft'))
     if finish=='r22-unified':
      from .house_design.hold_shader import paint_interior
      paint_interior(out,inner,x,y,z,floor_boxes[tuple(p['hold_span'])],z1,(up@rot)*np.array([scale,1,1]),abs(right@rot[:,0])*scale,stiffeners=role in ('port','starboard'))
     if spec.get('r19'):
      mode=spec['r19'];lip=wall&(z>z1-mode['lip']);out[top|lip]=mode['colour']+30 if 40<=mode['colour']<=47 else mode['colour']
  if evidence is not None:
   world=(origins-np.where(vis,dd,0)[...,None]*cam-centre)@rot
   world[...,0]/=scale;world=(world+centre)*SCALE
   evidence.update(ids=ids,world=world,visible=vis.copy(),parts=parts)
  depth[:]=np.minimum(depth,dd);return out
 def strokes(lines,out,evidence=None):
  for A,B,width,col in lines:
   v=np.array([A,B],float)/SCALE;v[:,0]=centre[0]+(v[:,0]-centre[0])*scale;v=(v-centre)@rot.T+centre;q=v-origins[0,0]
   uv=np.column_stack([q@right*SCALE,-q@up*SCALE]);dd=-(q@cam);steps=max(1,int(np.ceil(np.max(np.abs(uv[1]-uv[0]))*3)))
   for t in np.linspace(0,1,steps+1):
    x,y=np.rint(uv[0]*(1-t)+uv[1]*t).astype(int);z=dd[0]*(1-t)+dd[1]*t
    for dx in range(width):
     xx=x+dx
     if 0<=xx<base.shape[1] and 0<=y<base.shape[0] and z<depth[y,xx]+.0005:
      out[y,xx]=(col+30 if 40<=col<=47 else col) if dx==0 else 64;depth[y,xx]=z
      if evidence is not None and "visible" in evidence:evidence["visible"][y,xx]=False
  return out
 ha=solids(spec['hatches'],lambda p:spec.get('hold_ramp',HOLD) if p['name'].startswith('hold') else spec.get('coaming_ramp',COAMING) if p['name'].startswith('coaming') else spec.get('hatch_ramp',HATCH))
 def gear_ramp(p):
  if p.get('r23_role'):return {'foot':[5,7,9,10],'head':[3,4,5,7],'vent':[7,9,11,12]}[p['r23_role']]
  if not spec.get('role_ramps'):return GEAR
  name=p['name']
  if name.startswith(('winch','paired-foot','mast-step')):return [3,5,7,8]
  if name.startswith(('paired-post','crosshead')):return [61,63,64,65]
  return GEAR
 ge=strokes(spec['gear_lines'],solids(spec['gear_solids'],gear_ramp));ma=strokes(spec['mast_lines'],solids(spec.get('mast_solids',[]),lambda p: {'solid-shaft':[64,65,66,67],'shaft':[63,64,65,66],'crossbar':[3,4,5,7],'head':[2,3,4,5]}.get(p.get('r23_role'),[61,63,65,66]),mast_evidence),mast_evidence)
 # If a nearer later layer occludes prior layers, painting in order is exact.
 return ha,ge,ma


def steam_study_equipment(s,r,parts):
 n=s['length_px'];B=s['beam']*SCALE;yc=B/2;opt=r['overlays'];rings=np.asarray(hull_rings(s))*SCALE
 def deck(x):return float(np.interp(x,rings[:,0,0],rings[:,0,2]))
 hatch=[];lines=[];masts=[]
 rows=r.get('house_graph',{}).get('passenger_mail_cargo') if r.get('geometry_source')=='house_graph' else None
 if rows is None:holds=r['mail_holds']
 else:
  from .house_design.passenger_mail_cargo import resolve
  holds=resolve(rows,parts,s)
 for i,q in enumerate(holds):
  a,b=q['span'];w=q['width'];z=min(deck(a),deck(b))-.15;zt=max(deck(a),deck(b))+1.55
  if opt.get('hatches'):hatch.append(rect('cover-'+str(i),a,b,yc-w/2,yc+w/2,z,zt,.3))
  if opt.get('gear'):
   x=q['crane'];z=deck(x);h=7 if n<=64 else 10
   lines.extend([([x,yc,z],[x,yc,z+h],2 if r.get('steam_iteration') and n>=96 else 1,63),([x,yc,z+1.8],[q['reach'],yc,z+h*.72],1,64)])
 # One restrained navigation mast; mail uses the derrick posts in addition.
 if opt.get('masts'):
  p=next(p for p in parts if p['name']=='wheelhouse');x=(p['box'][0]+p['box'][1])/2;z=p['box'][5];h=4.5 if n<=64 else 6.5
  if r.get('steam_iteration') and r['family']=='pax':
   base=next(p for p in parts if p['name']=='lower-house');x=max(3,base['box'][0]-2.5);z=deck(x);h=9 if n<=64 else 13 if n<=96 else 16
  for cap in parts:
   if cap['name'].startswith('weather-deck-') and cap['box'][0]<=x<=cap['box'][1]:z=max(z,cap['box'][5])
  masts.append(([x,yc,z-.1],[x,yc,z+h],1,63))
 return dict(hatches=hatch,gear_solids=[],gear_lines=lines,mast_lines=masts,styles=['mail derricks'] if lines else [],hatch_ramp=[6,8,10,11])
