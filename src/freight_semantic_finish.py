"""R99 semantic finishing: native surface hits, no manual sprite edits."""
import numpy as np
from .house_design.material_profiles import funnel_ramp, canonical_funnel_enabled
from .house_design.structure_shader import canonical_funnel
from .hull import HEADING_DEGREES
from .cargo_liner_finish_r84 import apply

def band(m,j,b,depth, invert_forward=False):
    out=b.copy(); part_i,p=next((i,p) for i,p in enumerate(j['parts'],1) if p['name']=='island')
    x,y,z=m['world'].transpose(2,0,1); n=m['normals']; prof=np.asarray(p['loft_profile']); rings=np.asarray(p['sweep']); peak=prof[:,1].max(); flat=prof[np.isclose(prof[:,1],peak),0]; f,a=flat[[0,-1]]
    near=np.interp(x,rings[:,0,0],rings[:,0 if (-np.sin(np.deg2rad(HEADING_DEGREES[j['heading']]))-np.cos(np.deg2rad(HEADING_DEGREES[j['heading']])))<0 else 1,1]); edge=np.abs(y-near); v=(m['hits']==part_i)&~m['equipment']; actual=np.linalg.norm(n,axis=-1)>.5
    wall=v&actual&(abs(n[...,2])<.25)&(edge<1.25); ramp=v&actual&(n[...,2]>.25)&(n[...,2]<.88)&(edge<1.3); join=v&~actual&(edge<1.0)&np.isin(b,np.arange(136,143)); surface=wall|ramp|join
    # A separate cap/contrast treatment stays purple; no tapered tail beyond the toe.
    out[(wall|ramp)&(b==14)]=140
    topmask=wall&(b==14)&(x>=f)&(x<=a)
    cols=np.flatnonzero(topmask.any(axis=0));
    if not len(cols):return b.copy(),dict(columns=[],join=0,white=0)
    tops={int(c):int(np.flatnonzero(topmask[:,c])[0]) for c in cols}; lo,hi=int(cols[0]),int(cols[-1]); fit=np.polyfit(cols,list(tops.values()),1) if len(cols)>1 else [0,next(iter(tops.values()))]
    band=np.zeros_like(v); record=[]
    # Projected direction of the bow, derived from visible world coordinates.
    end_x=[float(x[tops[k],k]) for k in (lo,hi)]
    bow_left=end_x[0]<end_x[1]
    front_col=lo if bow_left else hi
    for c in np.flatnonzero(surface.any(axis=0)):
        rr=np.flatnonzero((wall|ramp)[:,c]);
        if not len(rr):continue
        xx=float(np.median(x[rr,c])); outside=c<lo or c>hi
        if c in tops: row=tops[c]
        elif j['heading']=='SW' and outside:
            boundary=lo if c<lo else hi; row=tops[boundary]+abs(int(c)-boundary)
        else:
            delta=peak-np.interp(xx,prof[:,0],prof[:,1]); row=int(np.rint(np.polyval(fit,c)+np.sqrt(.75)*delta))
        # At the toe the contrast line belongs to the hull, not a white tail.
        if outside and peak-np.interp(xx,prof[:,0],prof[:,1])>peak-prof[0,1]-.75:continue
        for d in range(depth):
            # Forward-inverted edge: each successive lower band row starts
            # one screen column further aft. Leave the aft slope unchanged.
            inward=(int(c)-front_col) if bow_left else (front_col-int(c))
            if invert_forward and inward<d: continue
            r=row+d
            if r<0 or r>=b.shape[0]:break
            # Join only when following the main slope, or the explicitly experimental third row.
            if not (wall[r,c] or ramp[r,c] or (join[r,c] and (outside or depth==3))):break
            band[r,c]=True
        record.append([int(c),int(row),int(band[:,c].sum())])
    out[band]=14
    assert np.array_equal(out!=0,b!=0);assert not ((out!=b)&m['equipment']).any();assert not ((out!=b)&~surface).any()
    return out,dict(heading=j['heading'],depth=depth,white=int(band.sum()),join=int((join&band).sum()),columns=record)

def funnel_finish(m,j,base,depth=2,ports='none',divider=False,funnel='original',house=False):
 out=base.copy();hits=m['hits'];n=m['normals']; x,y,z=m['world'].transpose(2,0,1); hx,hy,hz=m['loc'].transpose(2,0,1);hn=m['hnormals'];eligible=m['eligible']&~m['equipment']; allowed=~m['equipment']; audit={}
 angle=np.deg2rad(HEADING_DEGREES[j['heading']]);sign=np.sign(-np.sin(angle)-np.cos(angle)); r,c=np.indices(base.shape)
 for i,p in enumerate(j['parts'],1):
  v=(hits==i)&allowed; name=p['name']; actual=np.linalg.norm(n,axis=-1)>.5
  if name=='island':
   rings=np.asarray(p['sweep']); prof=np.asarray(p['loft_profile']); peak=prof[:,1].max(); flat=prof[np.isclose(prof[:,1],peak),0]; f,a=flat[0],flat[-1]; height=np.interp(x,prof[:,0],prof[:,1]); left=np.interp(x,rings[:,0,0],rings[:,0,1]); right=np.interp(x,rings[:,0,0],rings[:,1,1]); near=left if sign<0 else right; edge=abs(y-near); floor=prof[0,1]; wall=v&actual&(abs(n[...,2])<.25)&(edge<1.1); ramp=v&actual&(n[...,2]>.25)&(n[...,2]<.88)&(edge<1.3); join=v&~actual&(base>=136)&(base<=142)&(edge<1.0)
   # Remove R84 near-wall whites only, retaining far rail and roof/deck detailing.
   out[wall&(base==14)]=140; out[ramp&(base==14)]=142
   # Choose the highest exposed lateral hit in each screen column. Skip the subpixel toe.
   candidates=(wall|ramp)&(height-floor>=.90); band=np.zeros_like(v); below=np.zeros_like(v); mid=np.zeros_like(v); tops=[]
   for col in np.flatnonzero(candidates.any(axis=0)):
    rows=np.flatnonzero(candidates[:,col]); top=int(rows[0]); tops.append((top,int(col)))
    for d in range(depth):
     row=top+d
     if row>=v.shape[0]:break
     if not (candidates[row,col] or (d==2 and depth==3 and join[row,col] and f<=x[row,col]<=a)):break
     band[row,col]=True
     if d==1:mid[row,col]=True
    row=top+depth
    if row<v.shape[0] and (wall[row,col] or join[row,col]) and f+1<=x[row,col]<=a-1:below[row,col]=True
   out[band]=14
   # Keep cap at the upper shoulder only on exposed slope top, not along white wall edge.
   cap=ramp&~band&(base==142)&((abs(x-f)<1.5)|(abs(x-a)<1.5))
   out[cap]=142
   pool=(mid&band if ports=='in' else below)&(x>=f+2)&(x<=a-2) if ports!='none' else np.zeros_like(v)
   rr,cc=np.where(pool); placed=[]
   for station in np.arange(f+3,a-1.8,4.5):
    if not len(rr):break
    k=np.argmin(abs(x[rr,cc]-station)); row,col=int(rr[k]),int(cc[k]);
    if abs(x[row,col]-station)>.9 or any(abs(col-b)<3 for _,b in placed):continue
    out[row,col]=5 if ports=='in' else 136;placed.append((row,col))
   audit.update(band_pixels=int(band.sum()),portholes=len(placed),third_join_pixels=int((band&join).sum()))
  if name.startswith('funnel') and 'cylinder' in p and funnel!='original':
   if canonical_funnel_enabled():
    mask=canonical_funnel(out,v&actual,n,z,p['cylinder'],j['heading'])
    audit['funnel_pixels']=int(mask.sum());continue
   cx,cy,zz,rad,h=p['cylinder']; side=v&actual&(abs(n[...,2])<.6); roof=v&actual&(n[...,2]>.7)
   # Stable screen-left to right radial lighting. The view horizontal axis is perpendicular to the near vector.
   ux=(np.cos(angle)+np.sin(angle))/np.sqrt(2);uy=(np.cos(angle)-np.sin(angle))/np.sqrt(2)
   t=np.clip((n[...,0]*ux+n[...,1]*uy),-1,1)
   # Recolour only existing cap/body pixels; retain band height and original livery family.
   cap=side&np.isin(base,[2,3,4,5,6,7]);body=side&np.isin(base,tuple(range(60,67))+funnel_ramp(tuple(range(60,67))));
   if funnel=='soft':
    idx=np.digitize(t,[-.72,-.18,.50]);out[body]=np.array(funnel_ramp((61,63,64,62)),np.uint8)[idx[body]];out[cap]=np.array([2,3,4,3],np.uint8)[idx[cap]]
   else:
    idx=np.digitize(t,[-.62,-.05,.55]);out[body]=np.array(funnel_ramp((60,64,65,61)),np.uint8)[idx[body]];out[cap]=np.array([2,4,5,3],np.uint8)[idx[cap]]
   out[roof&np.isin(base,[2,3,4,5,6,7])]=3
   audit['funnel_pixels']=int((body|cap|roof).sum())
  if house and name in {'accommodation','wheelhouse','crown-bridge','after-store','after-store-low','aft-casing','aft-promenade-house'}:
   # Only existing neutral side paint; leave actual window/roof/door decals untouched.
   side=v&actual&(abs(n[...,2])<.25)&np.isin(base,[8,9,10,11,12,13,14]); dot=n[...,0]*.65+n[...,1]*.35
   out[side]=np.where(dot[side]>.35,10,np.where(dot[side]<-.25,13,11));audit['house_wall_pixels']=audit.get('house_wall_pixels',0)+int(side.sum())
 if divider:
  # R78 break is authored at 13.7. Trace the last visible loft-deck column,
  # not an arbitrary image coordinate. The bulkhead itself is subpixel in SW.
  cut=13.7; deck=(m['hids']==6)&eligible&(hn[...,2]>.88)&(hx<=cut+.001)&(hx>=cut-1.02)&np.isin(base,[70,71,72,73,74,75,109,110]);out[deck]=32;audit['divider_pixels']=int(deck.sum())
 assert np.array_equal(out!=0,base!=0);assert not ((out!=base)&m['equipment']).any();audit['changed']=int((out!=base).sum());return out,audit

def finish(m,recipe,parts,heading):
  r=dict(recipe);j=dict(recipe=r,parts=parts,heading=heading)
  r['r83_bow_shoulder']=r.get('r83_bow_shoulder',13.7);kind=r['r89_kind'];parts=j['parts'];x,y,z=m['world'].transpose(2,0,1);hits=m['hits'];equip=m['equipment'];actual=np.linalg.norm(m['normals'],axis=-1)>.5
  b,au=apply(m,r,parts,j['heading'],roof_mode='extended',roof_colour='neutral',short_bow=True,deck_palette='rose')
  # Only take the funnel region from the older combined finish.
  q,fa=funnel_finish(m,j,b,depth=1,funnel='soft');fids=[i for i,v in enumerate(parts,1) if v['name'].startswith('funnel')];sel=np.isin(hits,fids)&~equip;b[sel]=q[sel]
  i,island=next((i,v) for i,v in enumerate(parts,1) if v['name']=='island');pr=np.asarray(island['loft_profile']);fl=pr[np.isclose(pr[:,1],pr[:,1].max()),0];f,a=fl[[0,-1]]
  for depth in ((2,) if r['length_px']<=64 else (3,)):
   o,u=band(m,j,b,depth,False);mask=np.zeros_like(b,dtype=bool);ports=np.zeros_like(mask);placed=[]
   for c,row,n in u['columns']:
    if not n:continue
    rows=[rr for rr in range(row,min(row+depth,b.shape[0])) if o[rr,c]==14 and hits[rr,c]==i and not equip[rr,c]]
    if not rows:continue
    # A single-pixel tail on the ramp is not a continuation of the band.
    # Retain the underlying shoulder contrast rather than feathering white.
    if len(rows)<2 and (x[rows[0],c]<f or x[rows[0],c]>a):
     o[rows,c]=142
     continue
    mask[rows,c]=True;o[rows,c]=10;o[rows[0],c]=12
    rr=rows[1] if len(rows)>1 else rows[0]+1
    if rr<b.shape[0] and hits[rr,c]==i and not equip[rr,c] and f+1.5<=x[rr,c]<=a-1.5 and (depth>1 or (actual[rr,c] and abs(m['normals'][rr,c,2])<.25)):ports[rr,c]=True
   rr,cc=np.where(ports)
   for station in np.arange(f+3,a-2,4.5):
    if not len(rr):break
    k=np.argmin(abs(x[rr,cc]-station));row,col=int(rr[k]),int(cc[k]);
    if abs(x[row,col]-station)>.9 or any(abs(col-c0)<3 for _,c0 in placed):continue
    o[row,col]=7 if depth>1 else 136;placed.append((row,col))
   # Remove residual hull paint from visible service-house walls, without
   # touching window pixels. Define their tops by real roof boundaries.
   from src.house_design.surface_geometry import distpoly
   yy,xx=np.indices(b.shape)
   # Deck plane of the island is distinct from the raised side wall.
   decktop=(hits==i)&actual&(m['normals'][...,2]>.88)&~equip&(x>=f)&(x<=a)&np.isin(o,[40,41,42,43,44,45]);o[decktop]=71+(xx[decktop]+yy[decktop])%2
   has_crown=any(p['name']=='crown-bridge' for p in parts)
   for pi,part in enumerate(parts,1):
    if part['name']=='wheelhouse' and not has_crown:
     aa,bb,ll,rr,z0,zt=part['box'];poly=part.get('poly',[[aa,ll],[bb,ll],[bb,rr],[aa,rr]])
     roof=(hits==pi)&actual&~equip&(m['normals'][...,2]>.88)&(abs(z-zt)<.18)
     d=distpoly(x,y,poly);edge=roof&(d<=.85);interior=roof&~edge
     o[edge]=np.where(y[edge]<(ll+rr)/2,5,7);o[interior]=np.array([7,8,9,8],np.uint8)[(xx[interior]+2*yy[interior])%4]
    if part['name'] not in ('aft-casing','after-store','after-store-low','aft-promenade-access','aft-promenade-house'):continue
    v=(hits==pi)&actual&~equip
    wall=v&(abs(m['normals'][...,2])<.25)
    purple=wall&np.isin(o,np.arange(136,143));o[purple]=np.where(m['normals'][...,1][purple]>.2,8,10)
    if part['name'].startswith('after-store'):
     body=wall&np.isin(o,[7,8,9]);o[body]=o[body]+2
    if 'box' not in part:continue
    aa,bb,ll,rr,z0,zt=part['box'];poly=part.get('poly',[[aa,ll],[bb,ll],[bb,rr],[aa,rr]])
    roof=v&(m['normals'][...,2]>.88)&(abs(z-zt)<.18)
    edge=roof&(distpoly(x,y,poly)<.9)
    # Pale perimeter, darker exposed interior; no extra screen silhouette.
    o[edge]=12
   if kind=='reefer':
    # Reuse R52 white hull ramp. Do not change equipment or dark portholes.
    prev=o.copy(); safe=~equip
    for old,new in zip(range(136,143),[8,9,10,11,12,14,15]):o[safe&(prev==old)]=new
    # Deck and house-roof colours: only exposed roof/deck surfaces, not wall decals.
    deck=((hits==0)&np.isin(m['hids'],[2,6])&m['eligible'])|((hits>0)&actual&(m['normals'][...,2]>.88))
    for old,new in [(40,4),(41,5),(42,6),(43,7),(44,6),(45,7),(70,4),(71,5),(72,6),(73,7),(74,6),(75,7),(106,5),(108,5),(109,6),(110,7)]:o[safe&(deck|(hits==i))&(prev==old)]=new
    for row,col in placed:o[row,col]=5 if depth==1 else 7
   assert np.array_equal(o!=0,m['hinted']!=0);assert not np.any((o!=m['hinted'])&equip)
   return o
