import numpy as np
from ..hull import hull_rings,SCALE
def parts(r):return {p['name']:p for p in r['preview_parts']}
def proportions(r):
 n=r['length_px'];p=parts(r);wh=p['wheelhouse']['box'];wing=p['bridge-wing']['box'];ac=p['accommodation']['box']
 if n<=112:
  wh[5]=wh[4]+{80:3.35,96:3.65,112:3.9}[n];wh[1]=min(wh[1],wh[0]+{80:5.9,96:6.5,112:7.1}[n]);wing[1]=wh[1]+.22
  dz={80:-.55,96:-.30,112:0}[n];ac[5]+=dz
  for b in (wh,wing):b[4]+=dz;b[5]+=dz
  p['funnel-1']['cylinder'][2]+=dz
 return r

def station(r,s):
 n=r['length_px'];p=parts(r);a,b=p['island']['box'][:2];cab=p['aft-promenade-house'];wh=p.get('crown-bridge',p['wheelhouse'])['box'];oldc=sum(wh[:2])/2
 v=r['frozen_freight'].split('/')[1];target=r.get('study_target',{80:.515,96:.385,112:.465,128:.36}[n]+{'A':0,'B':-.006,'C':.006}[v]);delta=target*n-oldc
 fore=s['raised_end_cuts']['bow']+.8;aft=cab['box'][0]-.4
 xs=np.array([0,fore,a,b,aft,n]);ys=xs.copy();ys[2:4]+=delta;assert (np.diff(ys)>0).all()
 X=lambda x:float(np.interp(x,xs,ys))
 rings=np.asarray(hull_rings(s))*SCALE;rx=rings[:,0,0];rz=rings[:,0,2];hw=(rings[:,-1,1]-rings[:,0,1])/2;cy=s['beam']*SCALE/2
 deck=lambda x:float(np.interp(x,rx,rz));half=lambda x:float(np.interp(x,rx,hw))
 def shift(q,ground=False,dz=0):
  if 'cylinder' in q:q['cylinder'][0]=X(q['cylinder'][0]);return
  bb=q['box'];lo,hi=bb[:2];newlo,newhi=X(lo),X(hi);bb[0:2]=[newlo,newhi];bb[4]+=dz;bb[5]+=dz
  Y=lambda x,y:float(cy+np.clip(y-cy,-max(.1,half(x)-.05),max(.1,half(x)-.05))) if ground else y
  if 'poly' in q:q['poly']=[[X(x),Y(X(x),y)] for x,y in q['poly']]
  if 'sweep' in q:
   ar=np.array(q['sweep'],float);old=ar.copy();ar[...,0]=np.interp(ar[...,0],xs,ys)
   if ground:
    for i,rr in enumerate(ar):
     for pt in rr:pt[1]=Y(pt[0],pt[1])
     if q.get('loft_profile') and len(rr)==4:
      d=deck(rr[0,0])-deck(old[i,0,0]);rr[:2,2]+=d
      if q['name']=='island' and i in (0,len(ar)-1):rr[2:,2]+=d
   ar[...,2]+=dz;q['sweep']=ar.tolist();bb[:]=[float(ar[...,0].min()),float(ar[...,0].max()),float(ar[...,1].min()),float(ar[...,1].max()),float(ar[...,2].min()),float(ar[...,2].max())]
  elif ground:
   cap=min(half(x)-.1 for x in np.linspace(newlo,newhi,9));bb[2]=max(bb[2],cy-cap);bb[3]=min(bb[3],cy+cap)
  if 'loft_profile' in q:
   pr=q['loft_profile'];q['loft_profile']=[[X(x),z+(deck(X(x))-deck(x) if q['name']=='island' and i in (0,len(pr)-1) else dz)] for i,(x,z) in enumerate(pr)]
  for k in ('r67_mast_x','forward_fillet'):
   if k in q:q[k]=X(q[k])
  q['ch']=min(q['ch'],(bb[1]-bb[0])*.2,(bb[3]-bb[2])*.2)
 ground={q['name'] for q in r['preview_parts'] if q['name']=='island' or ('box' in q and (q['box'][1]<=a or q['box'][0]>=b))}
 for q in r['preview_parts']:
  if 'box' in q and (q['box'][1]<=fore or q['box'][0]>=aft):continue
  isground=q['name'] in ground;dz=0
  if isground and 'sweep' not in q and 'box' in q:
   mid=sum(q['box'][:2])/2;dz=deck(X(mid))-deck(mid)
  shift(q,isground,dz)
 g=r['frozen_freight_gear'];groups={}
 for q in g['hatches']:groups.setdefault(q['name'].split('-')[1],[]).append(q)
 for qs in groups.values():
  mid=(min(q['box'][0] for q in qs)+max(q['box'][1] for q in qs))/2;dz=deck(X(mid))-deck(mid)
  for q in qs:shift(q,False,dz)
 for q in g['gear_solids']:shift(q)
 for line in g['mast_lines']+g['gear_lines']:
  for pt in line[:2]:pt[0]=X(pt[0])
 bb=cab['box'];lo,hi=bb[:2];cap=min(half(x)-.18 for x in np.linspace(lo,hi,12));w=min(cap,{80:3.0,96:cap,112:cap*.64,128:cap*.87}[n]);bb[2:4]=[cy-w,cy+w];bb[5]=bb[4]+{80:1.9,96:2.55,112:2.7,128:3.0}[n];cab.pop('poly',None);cab.pop('sweep',None);cab['ch']=.1
 r['r65_island_end']=X(r['r65_island_end'])
 for k in ('toe_x','shoulder_x','foremast_x'):
  if k in r['fillet_study']:r['fillet_study'][k]=X(r['fillet_study'][k])
 r['study_station']={'target':target,'delta':delta,'old_bridge':oldc/n,'new_bridge':target,'x_knots':xs.tolist(),'mapped_knots':ys.tolist()}
 eq=r.get('study_equipment',{})
 for k in ('holds','spans'):
  if k in eq:eq[k]=[[X(u),X(v)] for u,v in eq[k]]
 for mast in eq.get('masts',[]):
  mast['x']=X(mast['x']);mast['booms']=[[X(t),h] for t,h in mast['booms']]
 if 'r67_choices' in r:r['r67_choices'].update(a=X(a),b=X(b))
 return r

def wing_variant(r,stage):
 p=parts(r);w=p['bridge-wing'];b=w['box'];q=p['wheelhouse']['box'];n=r['length_px'];lo,hi,l,rr,z0,z1=b
 if stage=='R117':
  shoulder=min(hi-.4,lo+2.7);nl=q[2]-.15;nr=q[3]+.15;w['poly']=[[lo,l],[shoulder,l],[shoulder,nl],[hi,nl],[hi,nr],[shoulder,nr],[shoulder,rr],[lo,rr]];w['ch']=0
 else:
  margin=1.15 if n>=112 else .85;b[2]=max(l,q[2]-margin);b[3]=min(rr,q[3]+margin);w.pop('poly',None);w['ch']=.1;dz=.95-(z1-z0);b[5]+=dz;q[4]+=dz;q[5]+=dz
  if 'crown-bridge' in p:p['crown-bridge']['box'][4]+=dz;p['crown-bridge']['box'][5]+=dz
 return r

