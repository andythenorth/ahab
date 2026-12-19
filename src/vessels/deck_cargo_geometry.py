"""Deck cargo hull, accommodation, gear and cargo geometry."""
from src.composition.decals import paint_glazing, paint_access, paint_recess
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from ..house_design.material_profiles import funnel_ramp
from ..house_design.structure_shader import working_craft_light, paint_indexed_ramp
from types import SimpleNamespace
from .. import primitives
from ..house_design import native_house
from ..mesh import trace
from ..sprites import CAM, HEAD, RIGHT, S, UP, xx, yy
# Explicit native dimensions. x=0 bow. Main deck elevation above datum.
# Hull length, beam, deck z, plan type, raised forecastle end and height,
# accommodation footprint/width/height, optional second tier, helm, stacks,
# work-deck side wall height, cargo handling arrangement.
DATA=[
 ('g3-44-gulf',3,44,16,5.2,'work',0,0,(8,22,10.5,3.5),None,(9,17,11.5,4.1),(19,2.8,4.2,1),1.2,'none'),
 ('g3-64-supply',3,64,20,6.2,'work',19,2.2,(10,27,14,4.0),None,(11,21,15.5,4.6),(24,3.5,5.8,1),1.6,'winch'),
 ('g3-80-northsea',3,80,24,7.5,'offshore',28,3.7,(13,34,17,5.2),(14,30,15.2,3.0),(15,28,19,4.8),(31,4,7,1),2.1,'winch'),
 ('g3-112-project',3,112,27,7.0,'carrier',30,2.5,(16,37,18,5.0),(17,32,16,2.7),(18,30,20,4.8),(34,4.5,7.0,1),1.2,'crane'),
 ('g4-64-compact',4,64,22,6.0,'work',23,2.5,(10,29,16,4.4),None,(11,23,17.5,5.0),(25,3,5.7,2),1.6,'none'),
 ('g4-80-psv',4,80,25,7.0,'offshore',30,3.2,(13,35,19,5.3),(14,31,17,3.0),(15,29,21,4.9),(32,3.3,6.8,2),2.3,'winch'),
 ('g4-96-multipurpose',4,96,26,7.3,'offshore',32,3.2,(14,37,20,5.0),(15,33,18,3.5),(16,31,22,5.0),(34,3.7,7.2,2),1.9,'crane'),
 ('g4-128-heavy',4,128,28,7.4,'carrier',36,2.5,(16,42,20,5.5),(17,37,18,3.2),(19,35,22,5),(38,4,7.5,2),1.0,'heavy-crane'),
]
RECIPES=[dict(zip('id gen L B deck profile fore_end fore_h house upper helm stack rail gear'.split(),x)) for x in DATA]
# Second pass: individual architectural changes, not continuous perturbations.
UPDATES={
 'g3-44-gulf':dict(house=(8,23,10.5,2.5),helm=(9,16,10.5,3.6),stack=(20,3.1,6.0,1)),
 'g3-64-supply':dict(house=(10,29,14,3.4),helm=(10,20,14.5,4.1),stack=(25,4.1,7.3,1)),
 'g3-80-northsea':dict(fore_end=31,fore_h=4.1,house=(14,37,17,4.2),upper=(15,30,15.2,2.8),helm=(14,27,20,4.4),stack=(33,4.6,8.2,1)),
 'g3-112-project':dict(house=(16,39,18,3.9),upper=None,helm=(17,31,20,5.0),stack=(35,5,8,1)),
 'g4-64-compact':dict(house=(10,30,15.5,3.6),helm=(12,26,18,4.8),stack=(27,3,6.7,2)),
 'g4-80-psv':dict(house=(13,36,19,4.1),upper=(16,31,16,4.3),helm=(15,29,21.5,5.1),stack=(32,3.7,8.4,2)),
 'g4-96-multipurpose':dict(house=(13,41,20,4.5),upper=(17,35,17.5,3.4),helm=(18,33,22,5.3),stack=(37,4.2,8.4,2)),
 'g4-128-heavy':dict(house=(17,45,21,5),upper=(20,39,17.5,3.4),helm=(19,35,23,5.3),stack=(40,4.2,9.0,2)),
}
for r in RECIPES:r.update(UPDATES[r['id']])
# Third pass: discrete architecture, rather than another scale adjustment.
REFINEMENTS={
 'g3-44-gulf':dict(B=18,deck=5.4,house=(8,24,12,3.2),helm=(8,16,11.5,4.1),stack=(20,3.5,6.0,1),rail=1.5,form='traditional'),
 'g3-64-supply':dict(B=22,fore_end=22,fore_h=2.5,house=(10,29,16,4.4),helm=(10,21,16.5,4.5),stack=(25,4.1,7.5,1),rail=2.3,form='traditional'),
 'g3-80-northsea':dict(B=26,fore_end=34,fore_h=4.8,house=(13,39,19,5.0),upper=(15,33,16,3.0),helm=(15,29,21.5,4.6),stack=(34,4.8,9.7,1),rail=3.3,form='stepped'),
 'g3-112-project':dict(B=28,deck=7.8,fore_end=34,fore_h=3.0,house=(15,43,21,5.0),upper=(17,34,17,2.6),helm=(17,31,21.5,4.8),stack=(38,5.4,9.2,1),rail=1.7,form='stepped',gear='crane'),
 'g4-64-compact':dict(B=24,fore_end=24,fore_h=3.0,house=(10,30,18,4.0),helm=(11,25,20,4.9),stack=(27,3.6,6.5,2),rail=2.4,form='integrated'),
 'g4-80-psv':dict(B=27,fore_end=33,fore_h=4.5,house=(12,38,21,5.0),upper=(15,33,17,4.1),helm=(15,30,23,5.0),stack=(34,4.3,9.5,2),rail=3.4,form='integrated'),
 'g4-96-multipurpose':dict(B=28,fore_end=34,fore_h=4.0,house=(14,43,22,4.8),upper=(17,36,19,3.6),helm=(19,34,23,5.4),stack=(38,4.6,9.2,2),rail=3.0,form='stepped',gear='knuckle'),
 'g4-128-heavy':dict(B=28,deck=8.2,fore_end=40,fore_h=3.2,house=(16,49,23,5.5),upper=(20,43,20,3.6),helm=(22,39,24,5.0),stack=(44,4.7,10,2),rail=1.8,form='integrated',gear='heavy-crane'),
}
for r in RECIPES:r.update(REFINEMENTS[r['id']])
# Same-size architectural alternatives, not new mechanical classes.
RECIPES += [
 dict(id='g4-112-offshore-service',gen=4,L=112,B=28,deck=8.0,profile='offshore',fore_end=41,fore_h=4.9,house=(13,48,23,5.1),upper=(15,42,21,4.3),helm=(15,32,24,5.2),stack=(43,5,11,2),rail=3.6,gear='knuckle',form='integrated'),
]
RECIPES.sort(key=lambda r:(r['gen'],r['L'],r['id']))
STUDY_RECIPES=tuple(RECIPES)
# Explicit new size anchors; no scaling of the previous frozen meshes.
RECIPES += [
 dict(id='g3-128-project',gen=3,L=128,B=28,deck=8.0,profile='rounded-carrier',fore_end=38,fore_h=3.3,house=(16,47,22,5.2),upper=(18,37,18,3.0),helm=(18,33,22,4.8),stack=(42,5.6,10.0,1),rail=1.8,gear='heavy-crane',form='stepped'),
 dict(id='g4-44-workboat',gen=4,L=44,B=20,deck=5.4,profile='work',fore_end=15,fore_h=1.6,house=(7,21,13.5,3.5),upper=None,helm=(8,16,15,4.2),stack=(19,2.7,5.3,2),rail=1.8,gear='none',form='integrated'),
]

RECIPES.append({'id': 'g3-96-offshore', 'gen': 3, 'L': 96, 'B': 27, 'deck': 7.7, 'profile': 'offshore', 'fore_end': 34, 'fore_h': 3.9, 'house': [14, 41, 20, 5.0], 'upper': [16, 34, 16.5, 2.8], 'helm': [16, 30, 21.5, 4.7], 'stack': [36, 5.1, 9.5, 1], 'rail': 2.5, 'gear': 'crane', 'form': 'stepped', 'rectangular_deck': True})
RECIPES.sort(key=lambda r:(r["gen"],r["L"],r["id"]))

PLANS={
 'work':[(0,.035),(.025,.27),(.06,.57),(.12,.87),(.20,.98),(.32,1),(.60,1),(.82,.98),(.91,.92),(.96,.79),(.985,.56),(1,.30)],
 'offshore':[(0,.025),(.021,.21),(.055,.52),(.11,.83),(.19,.98),(.29,1),(.65,1),(.82,1),(.92,.98),(.97,.94),(1,.87)],
 'rounded-carrier':[(0,.035),(.025,.29),(.06,.64),(.12,.92),(.20,1),(.35,1),(.70,1),(.85,.99),(.94,.94),(.98,.78),(1,.56)],
 'carrier':[(0,.04),(.024,.26),(.06,.60),(.12,.91),(.19,1),(.32,1),(.64,1),(.85,1),(.93,.99),(.98,.96),(1,.91)]}
RAMPS={'hull':[198,199,200,201,202,203,204,205],'waterline':[40,41,42,43],'deck':[105,107,109,110], 'lip':[2,3,4,5], 'inner':[196,197,198,199], 'house':[6,8,10,12,14], 'upper':[6,8,10,12,14], 'helm':[6,8,10,12,14], 'roof':[18,19,20,21], 'modern-roof':[124,125,126,127], 'stack':[155,157,159,160],'cap':[2,4,7],'gear':[61,63,65,66], 'winch':[96,98,100,102], 'cargo':[70,72,74,75], 'cargo2':[97,99,101,103], 'casing':[155,157,159,160], 'coaming':[196,197,198,199], 'deck-fixture':[88,89,90,91]}

def contour(r,end=None):
    p=np.array(PLANS[r['profile']])*[r['L'],r['B']/2]
    if r.get('rectangular_deck') and r['fore_end']:
        start = min(r['L'] * .20, r['fore_end'] - 1.)
        finish = max(r['L'] * .76, r['fore_end'] + 1.)
        xs = np.unique(np.r_[p[:, 0], start, r['fore_end'], finish])
        widths = np.interp(xs, p[:, 0], p[:, 1])
        widths[(xs >= start) & (xs <= finish)] = r['B'] / 2
        p = np.column_stack((xs, widths))
    if end:
        width=np.interp(end,p[:,0],p[:,1]);p=np.r_[p[p[:,0]<end],[[end,width]]]
    return np.r_[p*[1,-1],p[::-1]]

def hull(r,*,deck_caps=None):
    L,z=r['L'],r['deck'];p=contour(r);f=[];rs=[]
    # Moderately full waterline, upright topsides; no long rakes or swept forecastle.
    for zz,ex,bre in [(0,.985,.87),(1.1,.994,.95),(min(2.4,z-.3),1,1),(z,1,1)]:
        q=p.copy();q[:,0]=L/2+(q[:,0]-L/2)*ex;q[:,1]*=bre;rs.append(np.c_[q,np.full(len(q),zz)])
    primitives.sweep(f,'hull',rs,deck_caps=deck_caps)
    stop=r['fore_end'];height=r['fore_h']
    if stop:
        q=contour(r,stop);primitives.sweep(f,'hull',[np.c_[q,np.full(len(q),zz)] for zz in (z-.02,z+height)],deck_caps=deck_caps)
    # Segmented upright bulwarks, separate lip and inner faces. Aft transom low.
    t=np.diff(np.r_[p,p[:1]],axis=0);t/=np.linalg.norm(t,axis=1)[:,None];n=np.c_[-t[:,1],t[:,0]]
    m=np.array([(n[i-1]+n[i])/max(.2,1+n[i-1]@n[i]) for i in range(len(p))]);m=np.clip(m,-2.5,2.5)
    o=p+m*.10;inn=p+m*.95
    for i in range(len(p)):
        j=(i+1)%len(p);a,b=o[i],o[j];c,d=inn[i],inn[j];spl=[0,1]
        if (a[0]-stop)*(b[0]-stop)<0:spl.insert(1,(stop-a[0])/(b[0]-a[0]))
        for l,h in zip(spl,spl[1:]):
            aa=a+(b-a)*l;bb=a+(b-a)*h;cc=c+(d-c)*l;dd=c+(d-c)*h;mid=(aa[0]+bb[0])/2
            fore=stop and mid<stop;floor=z+height if fore else z;H=1.25 if fore else r['rail']
            if mid>L*.975:H=min(H,.7)
            v=lambda x,k:[*x,floor+k]
            primitives.quad(f,'hull',v(aa,0),v(bb,0),v(bb,H),v(aa,H),[*-n[i],0]);primitives.quad(f,'inner',v(cc,0),v(dd,0),v(dd,H),v(cc,H),[*n[i],0]);primitives.quad(f,'lip',v(aa,H),v(bb,H),v(dd,H),v(cc,H),[0,0,1]);primitives.quad(f,'hull',v(aa,0),v(cc,0),v(cc,H),v(aa,H),[*-t[i],0]);primitives.quad(f,'hull',v(bb,0),v(dd,0),v(dd,H),v(bb,H),[*t[i],0])
    return f

def author_house(r):
    L,B,z=r['L'],r['B'],r['deck'];a,b,w,h=r['house'];p,q,pw,ph=r['helm'];floor=z+r['fore_h'];top=floor+h
    house=native_house.NativeHouse(r,archetype='deck-cargo-working-house')
    base=house.box('accommodation','house','hull','accommodation',a,b,w,z if r['fore_end'] and b>r['fore_end'] else floor,h+(r['fore_h'] if r['fore_end'] and b>r['fore_end'] else 0),front=3.0 if r['form'] in ('integrated','stepped') else 1.3,rear=2.0 if r['form']=='setback' else 1.0)
    support='accommodation'
    if r['upper']:
        u,v,uw,uh=r['upper'];house.box('upper-accommodation','upper',support,'accommodation',u,v,uw,top,uh,front=2.5 if r['gen']==4 else 1.2,rear=1.1);top+=uh;support='upper-accommodation'
    house.box('wheelhouse','helm',support,'wheelhouse',p,q,pw,top,ph,front=3.5 if r['form']=='integrated' else 1.0 if r['form']=='traditional' else 2.0,rear=2.2 if r['form']=='setback' else 1.0)
    house.box('wheelhouse-roof','roof','wheelhouse','wheelhouse-roof',p-.45,q+.45,pw+.8,top+ph,.65,front=3.0 if r['form']=='integrated' else 1.0,rear=1.1)
    if r['form']=='integrated':
        for side,y in zip(('port','starboard'),(-w*.32,w*.32)):
            house.box('casing-'+side,'casing','accommodation','casing',b-7,b+.4,4.1,floor+h-0.15,3.3,y,front=.7,rear=.6)
    elif r['form']=='setback':
        house.box('weatherdeck-roof','roof','accommodation','weather-deck',a+1,p-1,w-3,floor+h,.7,front=1,rear=1)
    sx,sd,sh,count=r['stack'];sy=w*.30 if count==2 else 0
    for i,y in enumerate([-sy,sy] if count==2 else [0]):
        fz=floor+h;sh_eff=sh+r['upper'][3] if r['upper'] and sx-sd/2<r['upper'][1] else sh
        stack=f'funnel-{i}';cap=f'funnel-cap-{i}'
        if r['gen']==4:
            house.box(stack,'stack','accommodation','funnel',sx-sd*.55,sx+sd*.55,sd,fz,sh_eff,y,front=.55,rear=.55)
            house.box(cap,'cap',stack,'exhaust',sx-sd*.55,sx+sd*.55,sd+.1,fz+sh_eff-.8,.9,y,front=.5,rear=.5)
        else:
            house.cyl(stack,'stack','accommodation','funnel',(sx,y,fz),sd/2,sh_eff)
            house.cyl(cap,'cap',stack,'exhaust',(sx,y,fz+sh_eff-.8),sd/2+.12,.95)
    native_house.work_reservation(house.graph,base,b+3,L-4,direction='aft')
    return house.graph


def build(r,skip_base=False):
    L,B,z=r['L'],r['B'],r['deck'];graph,parts=native_house.resolve(r,author_house)
    body=native_house.faces(parts);gear=[];cargo=[]
    start,end=native_house.resolve_work(graph,parts,L)
    if r['profile']=='offshore':
        for y in (-B*.39,B*.39):
            primitives.box(gear,'coaming',start+1,end-3,1.25,z,1.8,y,front=.25,rear=.25)
    for y in (-B*.27,B*.27):
        primitives.box(gear,'deck-fixture',end-2,end,1.7,z,1.4,y,front=.25,rear=.25)
    if r['gear']=='winch':
        x=start+3;rr=1.6 if L<80 else 2.1
        primitives.box(gear,'gear',x-rr-1,x+rr+1,B*.47,z,1.1,front=.5,rear=.5)
        primitives.cyl(gear,'winch',(x,-B*.22,z+rr+1),rr,B*.44,axis=1)
        for y in [-B*.22,B*.22-.75]:primitives.cyl(gear,'gear',(x,y,z+rr+1),rr+.45,.75,axis=1)
        start=x+rr+2
    if r['gear'] in ('crane','heavy-crane','knuckle'):
        heavy=r['gear']=='heavy-crane';knuckle=r['gear']=='knuckle'
        x=start+5;rad=4.1 if heavy else 3.2;rise=12.5 if heavy else 10.5
        primitives.box(gear,'gear',x-rad-1,x+rad+1,rad*2+2,z,2.7,front=.8,rear=.8)
        primitives.cyl(gear,'gear',(x,0,z+2.7),rad,5.2 if heavy else 4.2)
        primitives.box(gear,'gear',x-rad,x+rad,rad*1.9,z+6.0,4.4 if heavy else 3.8,front=.8,rear=.8)
        tip=x+min(25 if heavy else 20,(end-x)*.43);pivot=(x+1,0,z+9); elbow=(x+(tip-x)*.53,0,z+9+rise)
        if knuckle:
            primitives.beam(gear,pivot,elbow,3.2);primitives.beam(gear,elbow,(tip,0,z+13),2.6)
        else:
            primitives.beam(gear,pivot,(tip,0,z+9+rise),3.7 if heavy else 3.0)
        start=tip+2
    # Loaded study only: simple industrial masses for overpainting; not shipped as hull geometry.
    span=end-start
    if span>8:
        if r.get('cargo_style', 'modules' if r['profile'] in ('carrier','rounded-carrier') else 'pipes')=='modules':
            l=min(span-3,24 if L<112 else 32);x=start+1
            primitives.box(cargo,'cargo2',x,x+l,B*.62,z,3.5,front=.4,rear=.4)
            primitives.box(cargo,'cargo',x+1,x+l-1,B*.44,z+3.5,5.0 if L>=96 else 3.5,front=1,rear=1)
            if span-l>13:primitives.box(cargo,'cargo2',x+l+2,end-1,B*.60,z,4.0,front=.6,rear=.6)
        else:
            # Symmetric longitudinal pipe bundles, and low deck crates.
            l=min(span-2,16 if L<80 else 25);x=start+1;rad=1.35 if L<80 else 2.0
            for foot_x in (x+1,x+l-1):
                primitives.box(cargo,'cargo',foot_x-.5,foot_x+.5,B*.40+2*rad,z,.60,front=.12,rear=.12)
            for y in [-B*.20,0,B*.20]:
                primitives.cyl(cargo,'cargo2',(x,y,z+rad+.55),rad,l,axis=0)
            if span-l>9:primitives.box(cargo,'cargo',x+l+2,end-1,B*.65,z,3.2,front=.4,rear=.4)
    return ([] if skip_base else hull(r)),body,gear,cargo

def paint(r,m,d,*,surface_data=False,with_surface_data=False):
    L,z=r['L'],r['deck'];sc=1 if d in ('NE','SW','NW','SE') else .7675
    a=np.radians(HEAD[d]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
    c=np.array([L/(2*S),0,0]);v=m.vertices.copy();v[:,:,0]=c[0]+(v[:,:,0]-c[0])*sc;n=m.normals.copy();n[:,:,0]/=sc;n/=np.linalg.norm(n,axis=2,keepdims=True);n=n@rot.T;v=(v-c)@rot.T+c
    origins=np.array([c[0],0,.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
    depth,n,_,ids=trace(SimpleNamespace(vertices=v,normals=n,materials=m.materials,component_ids=m.component_ids),origins,-CAM,affine_grid=True)
    vis=np.isfinite(depth);loc=(origins-np.where(vis,depth,0)[...,None]*CAM-c)@rot;loc[...,0]/=sc;loc=(loc+c)*S;ln=n@rot
    if surface_data:
        return ids,n,loc,m.component_names
    light=working_craft_light(n);pix=np.zeros(ids.shape,np.uint8);win=pix.copy()
    def fill(mask,role,tone=light):
        paint_indexed_ramp(pix,mask,tone,funnel_ramp(RAMPS[role]) if role=='stack' else RAMPS[role])
    for i,name in enumerate(m.component_names,1):
        mask=ids==i
        if name=='hull':
            fill(mask,'hull',np.clip(light*.73+np.clip(loc[...,2]/z,0,1)*.27,0,.999));fill(mask&(loc[...,2]<1.0),'waterline');fill(mask&(ln[...,2]>.8)&(loc[...,2]>z-.1),'deck')
        else:fill(mask,'modern-roof' if name=='roof' and r['gen']==4 else name)
        if name in ('helm','house','upper'):
            vv=m.vertices[m.component_ids==i].reshape(-1,3)*S;lo=vv.min(0);hi=vv.max(0);front=ln[...,0]<-.5;back=ln[...,0]>.85;side=abs(ln[...,1])>.75
            u=np.where(front|back,loc[...,1]-lo[1],(loc[...,0]-lo[0])*sc);span=np.where(front|back,hi[1]-lo[1],(hi[0]-lo[0])*sc)
            pilot=name=='helm';pitch=({'traditional':3.7,'stepped':4.5,'setback':4.0,'integrated':6.0}[r['form']]) if pilot else 5.5;width=(pitch-(.7 if r['form']=='integrated' else 1.2)) if pilot else 1.7
            if pilot and r.get('window_style')=='divided':pitch=3.4;width=1.8
            if pilot and r.get('window_style')=='wide':pitch=6.0;width=5.0
            sel=mask&(abs(ln[...,2])<.15)&(loc[...,2]>hi[2]-(3.4 if pilot else 2.4))&(loc[...,2]<hi[2]-.65)&(u>.7)&(u<span-.7)&((u-.7)%pitch<width)&(front|back|side)
            if not pilot:sel&=side
            paint_glazing(win,sel,ln,heading=d)
            if r.get('study_service_marks') and name=='house' and hi[0]-lo[0]>9:
                wall=mask&side&(abs(ln[...,2])<.14)&(loc[...,2]>lo[2]+.35)
                door=wall&(abs(loc[...,0]-hi[0]+2.45)<.72)&(loc[...,2]<lo[2]+2.75)
                jamb=wall&(abs(loc[...,0]-hi[0]+2.45)<1.65)&(loc[...,2]<lo[2]+3)
                win[jamb]=0
                paint_access(win,door,legacy_high=loc[...,2]>lo[2]+1.2)
                grille=wall&(abs(loc[...,0]-hi[0]+6.0)<1.16)&(loc[...,2]>lo[2]+1.5)&(loc[...,2]<lo[2]+2.5)
                paint_recess(win,grille,legacy_index=8)

    assert np.array_equal(pix!=0,vis)
    return (pix,win,(ids,n,loc,m.component_names)) if with_surface_data else (pix,win)

def mirror(m):
    pts={tuple(v) for v in np.round(m.vertices.reshape(-1,3)*S,5)}
    assert pts=={(x,-y,z) for x,y,z in pts}
