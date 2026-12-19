"""Fishing hull, accommodation and working gear geometry."""
from src.composition.decals import paint_glazing, paint_access, paint_recess
from types import SimpleNamespace
import math

import numpy as np
from ..house_design.material_profiles import funnel_ramp
from ..house_design.structure_shader import working_craft_light, paint_indexed_ramp

from ..mesh import trace
from ..primitives import beam, box, cyl, quad, sweep
from ..house_design import native_house
from ..sprites import CAM, HEAD, RIGHT, S, UP, xx, yy

DATA=[('44A-steam',2,44,17,7,'round',.22,2.5,[20,34,12,4],[20,28,11,4.8],[31,3.8,7],'boom',[7,17]),('44B-inshore',3,44,18,7,'full',.18,2.8,[10,24,13,4.2],[11,20,12,4.6],[22,3.1,4.7],'drum',[27,39]),('64A-sirius',2,64,20,8.4,'round',.21,3.1,[32,51,14,4.5],[32,42,13,5.2],[47,4.5,9],'boom',[15,29]),('64B-aft-crabber',3,64,22,9.3,'full',.22,3.4,[38,54,16,5.8],[38,49,15,5.4],[51,4,6.2],'pots',[15,35]),('80A-side-fishing',2,80,23,9.4,'round',.20,3.6,[40,61,17,5.2],[40,52,15,5.5],[57,5,10.3],'gallows',[17,37]),('80B-bering-forward',3,80,25,10.5,'full',.22,3.6,[17,40,19,6.6],[18,31,18,6],[35,4.4,7.3],'pots',[43,71]),('96A-heavy-steam',2,96,26,10,'round',.19,3.8,[48,73,19,6],[48,61,18,6],[67,5.6,11],'gallows',[20,44]),('96B-stern-trawler',3,96,27,11.5,'transom',.20,4.2,[20,46,20,7.2],[21,36,19,6.5],[41,4.7,8.2],'portal',[49,88])]
DATA += [('44C-potter',3,44,19,6.6,'full',.16,2.4,[9,22,13,3.6],[10,18,12,4.2],[20,2.8,4.2],'pots',[24,39]),('80C-seiner',3,80,25,9.8,'full',.20,3.1,[15,38,18,5.7],[16,29,17,5.4],[34,4.0,6.5],'seine',[40,72]),('96C-aft-crabber',3,96,27,11.0,'full',.23,4.0,[59,81,20,6.8],[60,74,19,6.4],[78,4.7,8],'pots',[24,55])]
RECIPES=[dict(zip('id gen L B free profile fore fore_h house helm stack gear work'.split(),x)) for x in DATA]
UPDATES={
 '44A-steam':dict(house=[21,35,12,4],helm=[21,27,10.5,4.5],stack=[31,4.3,8.4]),
 '44B-inshore':dict(house=[9,23,13,3.1],helm=[10,20,12,4.7],stack=[22,3.2,5.5]),
 '64A-sirius':dict(house=[32,54,15,5],helm=[32,43,13,5.4],stack=[48,5.1,11.6],fore_h=3.8),
 '64B-aft-crabber':dict(house=[38,56,17,6.3],helm=[38,51,16,6.0],stack=[53,4.2,7.2]),
 '80A-side-fishing':dict(house=[40,66,17,5.0],helm=[41,52,15.5,5.4],stack=[59,5.5,13],fore_h=4.2),
 '80B-bering-forward':dict(house=[16,40,20,8.5],helm=[17,32,19,6.5],stack=[36,4.7,9.5],fore_h=4.4),
 '96A-heavy-steam':dict(house=[47,79,21,5.9],helm=[48,62,18,6],stack=[71,6.0,14.2],fore_h=4.5),
 '96B-stern-trawler':dict(house=[19,46,21,8.6],helm=[21,37,20,6.7],stack=[42,5.1,10.2],fore_h=4.7),
 '44C-potter':dict(house=[9,22,13,2.7],helm=[10,18,12,4.9],stack=[20,2.8,4.9]),
 '80C-seiner':dict(house=[15,38,19,5.1],helm=[16,28,16,5.4],stack=[34,4.5,7.8]),
 '96C-aft-crabber':dict(house=[58,83,21,8.8],helm=[59,76,20,6.6],stack=[79,5.0,10.0],fore_h=4.4)
}
for r in RECIPES:r.update(UPDATES[r['id']])
PLANS={'round':[(0,.015),(.018,.20),(.055,.51),(.11,.81),(.19,.97),(.29,1),(.60,1),(.75,.98),(.85,.89),(.92,.79),(.97,.56),(1,.22)],'full':[(0,.025),(.022,.27),(.06,.61),(.12,.90),(.21,1),(.33,1),(.65,1),(.78,.99),(.87,.95),(.94,.84),(.98,.66),(1,.37)],'transom':[(0,.02),(.024,.25),(.065,.58),(.13,.88),(.22,1),(.35,1),(.68,1),(.82,1),(.90,.99),(.95,.97),(.98,.94),(1,.91)]}
RAMPS={'hull':[198,199,200,201,202,203,204,205],'bottom':[40,41,42,43],'lip':[2,3,4,5],'deck':[105,107,109,110],'inner':[196,197,198,199],'house':[6,8,10,12,14],'helm':[6,8,10,12,14],'roof':[18,20,22,23],'stack':[155,157,159,160],'cap':[2,4,7],'gear':[61,63,65,66],'drum':[97,99,101,103],'hold':[88,89,90,91],'pots':[70,72,74,75], 'forecastle':[6,8,10,12], 'engine':[155,157,159,160]}
def author_house(r):
    L,B,F=r['L'],r['B'],r['free'];z=2.2+F;a,b,w,h=r['house'];p,q,pw,ph=r['helm'];sx,sd,sh=r['stack']
    house=native_house.NativeHouse(r,archetype='fishing-working-house')
    base=house.box('accommodation','house','hull','accommodation',a,b,w,z,h,front=2,rear=2.5)
    house.box('wheelhouse','helm','accommodation','wheelhouse',p,q,pw,z+h,ph,front=r.get('helm_front',2.8),rear=1.5)
    house.box('wheelhouse-roof','roof','wheelhouse','wheelhouse-roof',p-.5,q+.5,pw+1.5,z+h+ph,.75,front=r.get('roof_front',2.6),rear=1.7)
    if L>=64:
        house.box('engine-casing','engine','accommodation','casing',sx-sd*.68,sx+sd*.68,min(w*.62,sd*1.65),z+h,1.8,front=.8,rear=.8)
    house.cyl('funnel','stack','accommodation','funnel',(sx,0,z+h),sd/2,sh)
    house.cyl('funnel-cap','cap','funnel','exhaust',(sx,0,z+h+sh-.9),sd/2+.18,1.15)
    if r.get('enclosed_forecastle',r['id'] in ('80B-bering-forward','96B-stern-trawler','96C-aft-crabber')):
        fa=L*.095;fb=min(a-.6,L*r['fore']-1);fw=min(B*.54,2*np.interp(fa/L,np.array(PLANS[r['profile']])[:,0],np.array(PLANS[r['profile']])[:,1])*B/2-2.4)
        if fb-fa>=3:house.box('forecastle','forecastle','hull','foundation',fa,fb,fw,z,r['fore_h']-.6,front=2.0,rear=.7)
    st,en=r['work'];native_house.work_reservation(house.graph,base,st,en,direction='aft' if st>=b else 'fore')
    return house.graph

def build(r,base_only=False,skip_base=False,*,deck_caps=None):
    L,B,F=r['L'],r['B'],r['free'];z=2.2+F;f=[]
    if not skip_base:
        p=np.array(PLANS[r['profile']]);p*=np.array([L,B/2]);p=np.r_[p*[1,-1],p[::-1]];f=[];rs=[]
        for zz,ext,bre in [(0,.90,.73),(1.1,.97,.88),(2.2,.99,.96),(min(z-1,3.8),1,1),(z,1,1)]:
            q=p.copy();q[:,0]=L/2+(q[:,0]-L/2)*ext;q[:,1]*=bre;rs.append(np.c_[q,np.full(len(q),zz)])
        sweep(f,'hull',rs,deck_caps=deck_caps)
        t=np.diff(np.r_[p,p[:1]],axis=0);t/=np.linalg.norm(t,axis=1)[:,None];n=np.c_[-t[:,1],t[:,0]];m=np.array([(n[i-1]+n[i])/max(.2,1+n[i-1]@n[i]) for i in range(len(p))]);m=np.clip(m,-2.5,2.5);o=p+m*.18;inn=p+m*1.25;stop=L*r['fore']
        for i in range(len(p)):
            j=(i+1)%len(p);a,b=o[i],o[j];c,d=inn[i],inn[j];spl=[0,1]
            if (a[0]-stop)*(b[0]-stop)<0:spl.insert(1,(stop-a[0])/(b[0]-a[0]))
            for l,h in zip(spl,spl[1:]):
                aa=a+(b-a)*l;bb=a+(b-a)*h;cc=c+(d-c)*l;dd=c+(d-c)*h;mid=(aa[0]+bb[0])/2;H=r['fore_h'] if mid<stop else 1.55 if r['gen']==2 else 2
                if r['profile']=='transom' and mid>L*.985:H=.55
                v=lambda x,k:[*x,z+k]
                quad(f,'bulwark',v(aa,0),v(bb,0),v(bb,H),v(aa,H),[*-n[i],0]);quad(f,'inner',v(cc,0),v(dd,0),v(dd,H),v(cc,H),[*n[i],0]);quad(f,'lip',v(aa,H),v(bb,H),v(dd,H),v(cc,H),[0,0,1]);quad(f,'bulwark',v(aa,0),v(cc,0),v(cc,H),v(aa,H),[*-t[i],0]);quad(f,'bulwark',v(bb,0),v(dd,0),v(dd,H),v(bb,H),[*t[i],0])
    if base_only:return f
    graph,parts=native_house.resolve(r,author_house);body=native_house.faces(parts);gear=[]
    b=next(p['box'][1] for p in parts if p['name']=='accommodation')
    st,en=native_house.resolve_work(graph,parts,L);span=en-st;mid=(st+en)/2;hx=st+span*(.58 if r.get('hatch_seed',0)%2 else .66);hw=1.5 if r.get('hatch_seed',0)%2 else 2;box(gear,'hold',hx-hw,hx+hw,min(B*.36,7.5),z,.8,front=.4,rear=.4);wx=st+span*.18;dr=min(2.1,1.1+L/96)+(.25 if r.get('gear_seed',0)%2 else 0);box(gear,'gear',wx-2,wx+2,B*.47,z,.9,front=.4,rear=.4);cyl(gear,'drum',(wx,-B*.20,z+dr+.7),dr,B*.4,1)
    for y in (-B*.20,B*.20-.8):cyl(gear,'gear',(wx,y,z+dr+.7),dr+.5,.8,1)
    k=r['gear']
    if k=='boom':
        x=st+span*.35;top=z+(8 if L<64 else 11);beam(gear,(x,0,z),(x,0,top),1.5);beam(gear,(x,0,top-1),(min(en-1,x+span*.45),0,z+4),1.6)
    elif k in ('gallows','portal'):
        x=en-3 if k=='portal' else st+span*.37;yy=B*.34;top=z+12;th=2.1 if k=='portal' else 1.7
        for y in (-yy,yy):beam(gear,(x,y,z),(x,y,top),th)
        beam(gear,(x,-yy,top),(x,yy,top),th)
        if k=='portal':cyl(gear,'drum',(en-1,-B*.27,z+2),1.7,B*.54,1)
    elif k=='seine':
        x=en-6;rr=3.8;box(gear,'gear',x-4,x+4,B*.58,z,.8,front=.4,rear=.4);cyl(gear,'drum',(x,-B*.25,z+rr+.8),rr,B*.5,1)
        for y in (-B*.25,B*.25-.8):cyl(gear,'gear',(x,y,z+rr+.8),rr+.6,.8,1)
        x=st+5;top=z+13;beam(gear,(x,0,z),(x,0,top),2.2);beam(gear,(x,0,top),(mid+4,0,z+7),2.0)
    elif k=='pots':
        for y in (-B*.20,B*.20):
            for x in (st+span*.46,st+span*.76):
                half=min(4.0,span*.13);box(gear,'pots',x-half,x+half,B*.28,z,(4.8 if L>=64 else 3.5)-(.8 if r.get('gear_seed',0)%2 else 0),y,front=.3,rear=.3)
        x=en-2 if st>b else st+2;top=z+10;beam(gear,(x,0,z),(x,0,top),2);beam(gear,(x,0,top),(mid,0,z+5),1.8)
    return f,body,gear
def frozen_hits(m,d,L,centre_y,scale):
    """Trace in the frozen conventional hull's original coordinate frame."""
    a=math.radians(HEAD[d]);co,si=math.cos(a),math.sin(a)
    rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    c=np.array([L/(2*S),centre_y,0.]);v=m.vertices.copy()
    v[:,:,0]=c[0]+(v[:,:,0]-c[0])*scale
    n=m.normals.copy();n[:,:,0]/=scale;n/=np.linalg.norm(n,axis=2,keepdims=True)
    v=(v-c)@rot.T+c
    origins=np.array([c[0],c[1],.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
    depth,n,_,ids=trace(SimpleNamespace(vertices=v,normals=n@rot.T,materials=m.materials,component_ids=m.component_ids),origins,-CAM,affine_grid=True)
    loc=(origins-np.where(ids!=0,depth,0)[...,None]*CAM-c)@rot
    loc[...,0]/=scale;loc=(loc+c)*S;loc[...,1]-=centre_y*S
    return depth,n,ids,loc


def working_hits(r,m,d,frozen):
    """Only trace new fittings; use immutable hull ray hits as occluders."""
    depth,n,ids,loc=frozen['hits'];added=m.component_ids>frozen['count']
    if added.any():
        extra=SimpleNamespace(**{k:getattr(m,k)[added] for k in ('vertices','normals','materials','component_ids')})
        ed,en,ei,el=frozen_hits(extra,d,r['L'],frozen['centre_y'],frozen['scale'])
        front=ed<depth-1e-8
        depth=np.where(front,ed,depth);ids=np.where(front,ei,ids)
        n=np.where(front[...,None],en,n);loc=np.where(front[...,None],el,loc)
    a=math.radians(HEAD[d]);co,si=math.cos(a),math.sin(a)
    rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    return depth,n,ids,loc,n@rot

def paint(r,m,d,*,surface_data=False,with_surface_data=False,frozen=None,extra_ramps=None):
    if frozen is not None:
        sc=frozen["scale"]; depth,n,ids,loc,ln=working_hits(r,m,d,frozen)
        vis=np.isfinite(depth)
    else:
        L=r['L'];sc=1 if d in ('NE','SW','NW','SE') else .7675
        a=np.radians(HEAD[d]);rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
        c=np.array([L/(2*S),0,0]);v=m.vertices.copy();v[:,:,0]=c[0]+(v[:,:,0]-c[0])*sc;n=m.normals.copy();n[:,:,0]/=sc;n/=np.linalg.norm(n,axis=2,keepdims=True);n=n@rot.T;v=(v-c)@rot.T+c
        origins=np.array([c[0],0,.43])+xx[...,None]*RIGHT+yy[...,None]*UP+CAM*3
        depth,n,_,ids=trace(SimpleNamespace(vertices=v,normals=n,materials=m.materials,component_ids=m.component_ids),origins,-CAM,affine_grid=True)
        vis=np.isfinite(depth);loc=(origins-np.where(vis,depth,0)[...,None]*CAM-c)@rot;loc[...,0]/=sc;loc=(loc+c)*S;ln=n@rot
    if surface_data:
        return ids,n,loc,m.component_names
    light=working_craft_light(n);pix=np.zeros(ids.shape,np.uint8);win=pix.copy()
    def fill(mask,role,tone=light):
        ramp=extra_ramps[role] if extra_ramps and role in extra_ramps else RAMPS[role]
        paint_indexed_ramp(pix,mask,tone,funnel_ramp(ramp) if role=='stack' else ramp)
    z=2.2+r['free']
    for i,name in enumerate(m.component_names,1):
        mask=ids==i
        if frozen is not None and i<=frozen["count"]:
            pix[mask]=frozen["pixels"][mask]
            continue
        if name in ('hull','bulwark'):
            fill(mask,'hull',np.clip(light*.83+np.clip((loc[...,2]-2.2)/r['free'],0,1)*.17,0,.999));fill(mask&(loc[...,2]<2.15),'bottom');fill(mask&(ln[...,2]>.8)&(loc[...,2]>z-.1),'deck')
        else:fill(mask,name)
        if name=='pots':
            # Broad dark horizontal seam: a proxy for stacked traps, not literal mesh wire.
            sel=mask&(abs(ln[...,2])<.2)&(abs(loc[...,2]-z-2.3)<.42);pix[sel]=72
        if name=='helm':
            if r.get('geometry_source')=='house_graph' and not (r.get('steam_working') and r['family']=='trawler'):
                a,b,lo,hi,z0,zh=next(q['part']['box'] for q in r['house_graph']['nodes'] if q['id']=='wheelhouse');w=hi-lo;h=zh-z0
                if r.get('steam_working'):h-=.06  # reviewed overlap beneath the occupied bridge
            else:a,b,w,h=r['helm'];zh=z+r['house'][3]+h
            front=ln[...,0]<-.5;back=ln[...,0]>.8;side=abs(ln[...,1])>.7;u=np.where(front|back,loc[...,1]+w/2,(loc[...,0]-a)*sc);span=np.where(front|back,w,(b-a)*sc)
            sel=mask&(abs(ln[...,2])<.15)&(loc[...,2]>zh-min(3.5,h-.6))&(loc[...,2]<zh-.6)&(u>.65)&(u<span-.65)&((u-.65)%({'panes':3.6,'wide':5.2,'divided':2.8}.get(r.get('window_style'),3.6))<({'panes':2.75,'wide':4.2,'divided':1.9}.get(r.get('window_style'),2.75)))&(front|back|side);paint_glazing(win,sel,ln,heading=d)
    assert np.array_equal(pix!=0,vis)
    return (pix,win,(ids,n,loc,m.component_names)) if with_surface_data else (pix,win)

