"""Reviewed passenger and freight hoverzellepin grammars (0.6.21).
Dimensions in native sprite-space; assembly fractions match legacy hover recipes.
Freight reservation and payload coordinates are explicit sprite-space pixels.
Reviewed studies: passenger R2, freight R7/R8/R10. No frozen hull mutation.
"""
from src.composition.decals import paint_glazing, paint_access
import json, math, random
from pathlib import Path
from src.house_design.material_profiles import checkerboard
import numpy as np
from PIL import Image
from shapely.geometry import Polygon, box
from shapely.affinity import scale as reflect_poly
from .. import sprites, pixel_hints
from ..mesh import combine, mesh_load, mesh_save, sweep_rings, compile_faces
from ..paths import APP_ROOT as ROOT
from . import hover_geometry as hg, hover_shader as hs, hovercraft as hc

REVIEW_PAINT=dict(hs.PAINT,roof=[8,9,10,11],wall=[6,8,11,13],duct=[8,10,12,14],inner=[2,3,4,5],pylon=[6,8,10,12],nacelle=[5,7,9,11],blade=[2,3,5,7],hub=[5,7,9,11],glass=[17,19],**{'pilot-roof':[10,11,12,13],'side-platform-port':[6,8,9,10],'side-platform-starboard':[6,8,9,10]})

def rng(s,k): return random.Random(f'{s}:{k}')

def freight_recipe(hid,arch,seed):
    refined=True; round_no=10
    r=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())['hover_base'].copy()
    L,B=r['L'],r['B']
    deck=Polygon(hg.outline(L-5,B-4,max(.2,B*r['corner']-.7))+[L/2,0])
    parts=[]; nodes=[]; fans=[]
    def add(n,a,b,y,w,z,h,fr=1,rr=1,parent='deck'):
        assert b-a>=3 and w>=2.5,(n,'size')
        half=w/2; f=min(fr,(b-a)*.32,half*.83); g=min(rr,(b-a)*.28,half*.78)
        p=Polygon([(b,y+half-g),(b-g,y+half),(a+f,y+half),(a,y+half-f),(a,y-half+f),(a+f,y-half),(b-g,y-half),(b,y-half+g)])
        if parent=='deck': assert deck.buffer(.025).covers(p),('deck fit',n)
        else:
            q=next(v for v in nodes if v['name']==parent)
            assert q['poly'].buffer(.025).covers(p) and abs(q['top']-z)<1e-6,('support',n)
        nodes.append(dict(name=n,parent=parent,poly=p,bottom=z,top=z+h))
        parts.append([n,a/L,b/L,y/B,w/B,z,h,fr,rr,0])
    def fan(x,y,D): fans.append(dict(x=x,y=y,D=D,mode='duct',mount=.2))

    aft=round(L*(.75 if L==44 and B<=20 else .855),1); start=max(5,round(L*.12)); z=.25
    if arch=='aft':
        D=round(min(L*.18,B*.30)*rng(seed,'fan').choice([.92,1]),1); fy=B*(.265 if L==44 and B<=20 else .31)
        for y in [-fy,fy]: fan(aft,y,D)
        w=min(2*(fy-D/2-.6),B*rng(seed,'width').choice([.30,.34,.38]))
        b=min(L-5,aft+L*.02)
        length=max(7,round(L*rng(seed,'length').choice([.12,.15,.18])))
        a=b-length
        h=rng(seed,'height').choice([2.8,3.4,4.0])
        pl=min(length-1.8,max(4.5,round(length*rng(seed,'pilot-coverage').choice([.54,.70,.84]),1)))
        cargo=[start,min(a-.9,aft-(.87*D+.4)/.78),0,min(B-7,B*.70)]
        add('aft-machine-house',a,b,0,w,z,h,.65,.7)
        add('pilot',a+.8,a+.8+pl,0,w-.8,z+h,rng(seed,'pilot').choice([3.8,4.5,5.2]),rng(seed,'pilot-chamfer').choice([.5,1.5]),.55,parent='aft-machine-house')
    else:
        D=round(min(B*.34,L*.15)*rng(seed,'fan').choice([.93,1]),1)
        for y in [-B*.30,B*.30]: fan(aft,y,D)
        end=round(aft-(.87*D+1.1)/.78,1)
        lane=round(B*rng(seed,'lane').choice([.44,.48,.52]),1)
        outer=B/2-2.35; inner=lane/2+.65; w=outer-inner; cy=(inner+outer)/2
        assert w>=3.5,('narrow side',w)
        cargo=[start,end-.2,0,lane]
        a=start+1.2; b=end-.6
        split=round(a+(b-a)*rng(seed,'split').choice([.28,.36,.43]),1)
        h=rng(seed,'machine').choice([3.2,3.8,4.6])
        fh=rng(seed,'fore').choice([4.0,4.8,5.3])
        form=rng(seed,'machine-form').choice(['continuous','stepped'])
        pl=min(split-a-2.2,rng(seed,'bridge-length').choice([8,11,15]))
        ph=rng(seed,'bridge-height').choice([4.8,5.9,6.9])
        bevel=rng(seed,'bridge-corner').choice([.55,1.5,2.2])
        bw=w-rng(seed,'bridge-width').choice([.5,1.0])
        assert bw>=2.5
        for side,y in [('port',-cy),('starboard',cy)]:
            parent='machine-house-'+side
            if form=='continuous':
                add(parent,a,b,y,w,z,fh,1.3,1.1); rp=parent; roofend=b; roofz=z+fh
            else:
                add(parent,a,split,y,w,z,fh,1.3,.05)
                add(parent+'-aft',split,b,y,w,z,h,.05,1.1); rp=parent+'-aft'; roofend=b; roofz=z+h
            add('pilot-'+side,a+1.4,a+1.4+pl,y,bw,z+fh,ph,bevel,.6,parent=parent)
            # mirrored roof service annex for some seeds
            if rng(seed,'annex').choice([True,False]) and w>=5.2:
                aa=split+1.2; bb=min(roofend-1.2,aa+max(4,min(11,(roofend-split)*.50)))
                if bb-aa>=3:
                    add(parent+'-roof',aa,bb,y,w-1.2,roofz,1.7,.6,.5,parent=rp)
        # symmetry checks
        for p in nodes:
            reflected=reflect_poly(p['poly'],xfact=1,yfact=-1,origin=(0,0))
            partner=p['name'].replace('port','starboard') if 'port' in p['name'] else p['name'].replace('starboard','port') if 'starboard' in p['name'] else p['name']
            q=next(q for q in nodes if q['name']==partner)
            assert reflected.symmetric_difference(q['poly']).area<1e-7 and p['bottom']==q['bottom'] and p['top']==q['top'],('symmetry',p['name'])
    for f in fans:
        assert any(f['x']==g['x'] and f['y']==-g['y'] and f['D']==g['D'] for g in fans)
    a,b,y,w=cargo; cp=box(a,-w/2,b,w/2)
    assert b-a>=L*.45 and deck.buffer(.05).covers(cp),('cargo envelope',L,a,b,w)
    ramp=[max(3,start-2),start+.8,0,min(w-.8,B*.5)]
    # Rounder coastal bow footprints may require a narrower ramp. Keep the
    # reviewed platform dimensions unchanged when they already fit.
    while ramp[3]>3 and not deck.buffer(.05).covers(box(ramp[0],-ramp[3]/2,ramp[1],ramp[3]/2)):
        ramp[3]-=.5
    assert deck.buffer(.05).covers(box(ramp[0],-ramp[3]/2,ramp[1],ramp[3]/2)),('ramp fit',L)
    for i,p in enumerate(nodes):
        assert cp.intersection(p['poly']).area<1e-7,('cargo overlap',p['name'])
        for q in nodes[:i]:
            if min(p['top'],q['top'])-max(p['bottom'],q['bottom'])>1e-7:
                assert p['poly'].intersection(q['poly']).area<1e-7,('collision',p['name'],q['name'])
    for f in fans:
        x,y,D=f['x'],f['y'],f['D']; pylon=box(x-.69*D,y-.275*D,x+.35*D,y+.275*D)
        assert deck.buffer(.1).covers(pylon),('pylon',L,y)
        for sc in (1,.78):
            fb=box(x-.87*D/sc-.2,y-D/2-.25,x+.47*D/sc+.2,y+D/2+.25)
            for p in nodes: assert p['poly'].intersection(fb).area<1e-7,('fan overlap',p['name'])
            assert cp.intersection(fb).area<1e-7,('cargo fan overlap',L)
    payload=[]; width=min(7,w-1.8); length=10 if L<=64 else 13
    for py in ([0] if w<2*width+2.2 else [-(width+1.2)/2,(width+1.2)/2]):
        x=a+2
        while x+length<=b-1:
            payload.append([x,x+length,py,width,3.5 if L<=64 else 4.5]); x+=length+1.4
    assert payload,('no payload',L)
    r.update(symmetry='longitudinal-centreline',round=round_no,id=f'freight-{L}-{seed}',refined=refined,hull_id=hid,family='hover-freight',architecture=arch,assembly=parts,fan_specs=fans,fan_positions=[(f['x'],f['y']) for f in fans],fans=len(fans),D=fans[0]['D'],fan_depth=5.8,cargo_zone=cargo,ramp=ramp,window_style=rng(seed,'windows').choice(['divided','wraparound','small-panes']),payload=payload,seed=seed,support_graph=[{k:(list(v.exterior.coords) if k=='poly' else v) for k,v in p.items()} for p in nodes])
    return r

def open_rotor(f,name,x,y,z,D):
    S=sprites.S
    ang=np.arange(12)*2*np.pi/12
    rr=max(1.0,D*.11)
    pts=np.c_[y+rr*np.cos(ang),z+rr*np.sin(ang)]
    f.extend(sweep_rings([np.c_[np.full(12,xx),pts]/S for xx in [x-1.25,x+1.25]],'metal',name+'-hub'))
    for theta in np.arange(4)*np.pi/2+math.pi/8:
        rad=np.array([np.cos(theta),np.sin(theta)])
        per=np.array([-rad[1],rad[0]])
        points=np.array([rad*rr-per*.90,rad*(D*.48)-per*.65,rad*(D*.48)+per*.59,rad*(D*.20)+per*1.03])+[y,z]
        f.extend(sweep_rings([np.c_[np.full(4,xx),points]/S for xx in [x-.64,x+.64]],'metal',name+'-blade'))


def build_parts(r):
    L,B=r['L'],r['B']
    z=(4.5 if L<64 else 5.2 if L<96 else 6)+2.5
    body=[]; fans=[]; cargo=[]
    for n,a,b,y,w,dz,h,fr,rr,sh in r['assembly']:
        hs.cabin_shape(body,n,L*a,L*b,B*y,B*w,z+dz,h,fr,rr,sh)
    if r.get('ramp'):
        a,b,y,w=r['ramp']
        hg.block(body,'ramp',a,b,y,w,z+.44,.5,.5)
    for q in r.get('ramps',[]):
        a,b,y,w=q['box'];hg.block(body,q['name'],a,b,y,w,z+.42,.48,.3)
    for i,f in enumerate(r['fan_specs']):
        x,y,D=f['x'],f['y'],f['D']; name=f'fan{i}'; rad=D/2
        if f['mode']=='open':
            bottom=z+f['mount']; top=bottom+rad+2.3
            hg.loft(fans,name+'-pylon',[(D*.59,D*.29,.65,bottom-.05),(D*.40,D*.25,.55,top-.35)],x-.4,y)
            hg.block(fans,name+'-nacelle',x-2.1,x+.6,y,D*.23,top-1,1.9,.55)
            open_rotor(fans,name,x+1,y,top,D)
        else:
            top=z+D*.78
            hg.loft(fans,name+'-pylon',[(D*1.04,D*.55,1,z+.16),(D*.74,D*.45,.75,top-rad+.8)],x-D*.17,y)
            hs.nacelle(fans,name,x,y,top-rad*.58,D)
            hg.duct(fans,name,x,y,top,rad,1.05 if D<10 else 1.35,4.4 if D<10 else 5.8,blade_phase=math.pi/2)
    if r.get('overlays',{}).get('hatches') and r.get('payload'):
        for a,b,y,w,h in r['payload']:
            hg.block(cargo,'cargo',a,b,y,w,z+.46,h,.35)
    return body,fans,cargo


def paint_freight(r,m,direction,*,audit=None):
    p,ids,vents,windows,loc,ln,light=hs.shade(r,m,direction,hc.scale(direction),paint=REVIEW_PAINT,surface_data=True)
    dec=np.where(windows!=0,windows,vents).astype(np.uint8)
    hint=np.zeros_like(p)
    parity=checkerboard(p.shape)
    sc=hc.scale(direction)
    x,y,z=loc.transpose(2,0,1)
    cargo_zone=r.get('cargo_zone')
    ramp=r.get('ramp')

    for i,n in enumerate(m.component_names,1):
        mask=ids==i
        if not mask.any():
            continue
        k=n.split('-')[-1] if n.startswith('fan') else n
        vv=m.vertices[m.component_ids==i].reshape(-1,3)*sprites.S
        lo=vv.min(axis=0); hi=vv.max(axis=0); h=hi[2]-lo[2]
        u=(x-lo[0])*sc; span=(hi[0]-lo[0])*sc; uy=y-lo[1]; width=max(hi[1]-lo[1],1e-6)
        edge=np.minimum.reduce([x-lo[0],hi[0]-x,y-lo[1],hi[1]-y])

        if k=='duct':
            hint[mask&(ln[...,2]>.55)]=14
            hint[mask&(ln[...,2]<-.35)]=7
            ring=mask&(abs(ln[...,1])>.75)&(z>lo[2]+h*.25)&(z<hi[2]-.55)
            dec[ring]=np.where(light[ring]>.58,8,6)
        if k=='inner':
            hint[mask&(ln[...,2]<.15)]=2
        if k=='blade':
            hint[mask]=np.where(light[mask]>.78,6,2)
        if k=='pylon':
            sel=mask&(abs(ln[...,1])>.75)&(z>lo[2]+h*.13)&(z<lo[2]+h*.34)&(dec==0)
            dec[sel]=np.where(light[sel]>.55,184,182)

        if k=='deck' and r['family']=='hover-freight':
            top=mask&(ln[...,2]>.9)
            if cargo_zone:
                a,b,cy,cw=cargo_zone
                cargo_top=top&(x>=a)&(x<=b)&(np.abs(y-cy)<=cw/2)
                # Segmented cargo working area on larger craft.
                if r['L']>=96:
                    hint[cargo_top]=np.where(parity[cargo_top],8,9)
                    # longitud. panel breaks in cargo lane
                    seam=cargo_top&(((x-a)%9)<.6)
                    dec[seam]=np.where(light[seam]>.58,184,182)
                    # non-cargo deck shoulders / service areas get calmer different texture
                    shoulder=top & ~cargo_top
                    hint[shoulder]=10
                    service=shoulder & ((parity==0)&(((x-lo[0])%11)<4))
                    hint[service]=11
                else:
                    hint[cargo_top]=np.where(parity[cargo_top],8,9)
                    hint[top & ~cargo_top]=10
            else:
                hint[top]=np.where(parity[top],8,9)
            if ramp:
                ra,rb,ry,rw=ramp
                ramp_top=top&(x>=ra)&(x<=rb)&(np.abs(y-ry)<=rw/2)
                dec[ramp_top & ((((x-ra)+(y-ry))%5)<1.0)] = 52
                hint[ramp_top]=0

        if k=='cargo' and r.get('refined'):
            top=mask&(ln[...,2]>.92)
            hint[top]=np.where(parity[top],8,9)
            side=mask&(abs(ln[...,1])>.85)&(z>lo[2]+.6)&(z<hi[2]-.6)
            sel=side&((u%3)<.6)
            dec[sel]=98
        if k=='ramp':
            top=mask&(ln[...,2]>.85)
            dec[top & ((((x-lo[0])+(y-lo[1]))%5)<1.0)] = 52
            side=mask&(abs(ln[...,1])>.75)&(z<hi[2]-.1)
            dec[side]=np.where(light[side]>.55,184,182)

        if n.startswith(('cabin','pilot')) or 'machine-house' in n:
            roof=mask&(ln[...,2]>.66)
            flat=roof&(ln[...,2]>.94)
            pilot=n.startswith('pilot')
            machine=('machine-house' in n) or n.startswith('aft-machine-house')
            hint[flat]=11 if pilot else 10
            side_strip=flat&((uy<width*.18)|(uy>width*.82))
            hint[side_strip]=11
            sel=roof&(edge<1.1)
            hint[sel]=np.where(light[sel]>.65,12,8)
            # larger roof panels on longer machinery houses
            if machine and span>=11:
                panel=flat&(edge>1.4)&(u>2.5)&(u<span-2.5)&(((u-2.2)%10)<4.2)
                dec[panel]=np.where(light[panel]>.6,8,6)
            elif (not pilot) and span>=13 and width>=6:
                panel=flat&(edge>1.5)&(u>3)&(u<span-3)&(((u-3)%13)<3.4)&(abs(y-(lo[1]+hi[1])/2)<1.45)
                dec[panel]=8
            side=mask&(abs(ln[...,1])>.88)&(abs(ln[...,2])<.2)
            front=mask&(ln[...,0]<-.45)&(abs(ln[...,2])<.3)
            if machine:
                # Fewer, broader ventilation groups with service doors separated.
                grille=side&(u>1.8)&(u<span-2.0)&(z>lo[2]+.85)&(z<hi[2]-.9)&(((u-1.6)%13)<7.5)
                dec[grille]=np.where(light[grille]>.55,6,3)
                lowband=side&(z>lo[2]+.25)&(z<lo[2]+min(h*.24,1.1))
                dec[lowband]=np.where(light[lowband]>.55,184,182)
                door=side&(u>span-3.4)&(u<span-1.7)&(z>lo[2]+.35)&(z<hi[2]-.75)
                paint_access(dec,door,legacy_low=8)
            elif pilot:
                win=(windows!=0)&mask
                face=mask&(abs(ln[...,2])<.2)
                # stronger grouped bridge glazing; front and partial side wrap.
                glazing=face&((front&(u>0.8)&(u<span-.8)) | (side&(u<span*.62)))&(z>hi[2]-min(3.4,h-.45))&(z<hi[2]-.6)
                win|=glazing
                paint_glazing(dec,win,ln,heading=direction)
                # visor brow / framing on bigger bridges
                brow=front&(z>hi[2]-min(4.0,h*.8))&(z<hi[2]-min(3.2,h*.6))&(u>1)&(u<span-1)
                dec[brow]=184
                door=side&(u>span-2.3)&(u<span-.7)&(z>lo[2]+.35)&(z<hi[2]-.7)
                paint_access(dec,door,legacy_low=8)
            else:
                win=(windows!=0)&mask
                paint_glazing(dec,win,ln,heading=direction)
                band=side&(z>lo[2]+.25)&(z<lo[2]+min(h*.28,1.3))
                dec[band]=np.where(light[band]>.55,184,182)
                door=side&(u>span-4)&(u<span-2.2)&(z>lo[2]+.4)&(z<hi[2]-.55)
                paint_access(dec,door,legacy_low=7)
    hint[dec!=0]=0
    comp=np.where(dec!=0,dec,p).astype(np.uint8)
    final=pixel_hints.apply_overlay(comp,hint)
    if audit is not None:audit.update(ids=ids,names=m.component_names)
    return p,dec,comp,hint,final

def paint_passenger(r,m,direction,*,audit=None):
 p,ids,vents,windows,loc,ln,light=hs.shade(r,m,direction,hc.scale(direction),paint=REVIEW_PAINT,surface_data=True);dec=np.where(windows!=0,windows,vents).astype(np.uint8);hint=np.zeros_like(p);parity=checkerboard(p.shape);sc=hc.scale(direction);x,y,z=loc.transpose(2,0,1)
 # Face-space, role-specific graphics: separate glazing, trim, vents, roof features.
 for i,n in enumerate(m.component_names,1):
  mask=ids==i
  if not mask.any():continue
  k=n.split('-')[-1] if n.startswith('fan') else n
  if k=='duct':hint[mask&(ln[...,2]>.55)]=14;hint[mask&(ln[...,2]<-.35)]=7
  if k=='inner':hint[mask&(ln[...,2]<.15)]=2
  if k=='blade':hint[mask]=np.where(light[mask]>.78,6,2)
  vv=m.vertices[m.component_ids==i].reshape(-1,3)*sprites.S;lo=vv.min(axis=0);hi=vv.max(axis=0);h=hi[2]-lo[2];u=(x-lo[0])*sc;span=(hi[0]-lo[0])*sc;uy=y-lo[1];width=hi[1]-lo[1]
  if k=='pylon':
   sel=mask&(abs(ln[...,1])>.75)&(z>lo[2]+h*.13)&(z<lo[2]+h*.34)&(dec==0);dec[sel]=np.where(light[sel]>.55,184,182)
  if k=='deck' and r['family']=='hover-freight':
   sel=mask&(ln[...,2]>.9);hint[sel]=np.where(parity[sel],8,9)
  if k=='ramp':
   sel=mask&(ln[...,2]>.85)&((uy<.8)|(width-uy<.8));dec[sel]=52
  if n.startswith(('cabin','pilot')) or 'machine-house' in n:
   roof=mask&(ln[...,2]>.66);flat=roof&(ln[...,2]>.94);edge=np.minimum.reduce([x-lo[0],hi[0]-x,y-lo[1],hi[1]-y]);pilot=n.startswith('pilot');machine='machine-house' in n
   hint[flat]=11 if pilot else 10
   side_strip=flat&((uy<width*.18)|(uy>width*.82));hint[side_strip]=11
   sel=roof&(edge<1.1);hint[sel]=np.where(light[sel]>.65,12,8)
   if not pilot and span>=13 and width>=6:
    sel=flat&(edge>1.5)&(u>3)&(u<span-3)&((u-3)%13<3.4)&(abs(y-(lo[1]+hi[1])/2)<1.45);dec[sel]=8
   side=mask&(abs(ln[...,1])>.88)&(abs(ln[...,2])<.2)
   if machine:
    sel=side&(u>1.3)&(u<span-1)&(z>lo[2]+.8)&(z<hi[2]-.65)&((u-1.3)%6<3.7);dec[sel]=np.where(light[sel]>.55,6,4)
   elif pilot:
    win=(windows!=0)&mask;paint_glazing(dec,win,ln,heading=direction)
    door=side&(u>span-2.2)&(u<span-.65)&(z>lo[2]+.35)&(z<hi[2]-.7);paint_access(dec,door,legacy_low=8)
   else:
    win=(windows!=0)&mask;paint_glazing(dec,win,ln,heading=direction)
    band=side&(z>lo[2]+.25)&(z<lo[2]+min(h*.28,1.3));dec[band]=np.where(light[band]>.55,184,182)
    door=side&(u>span-4)&(u<span-2.2)&(z>lo[2]+.4)&(z<hi[2]-.55);paint_access(dec,door,legacy_low=7)
 hint[dec!=0]=0;comp=np.where(dec!=0,dec,p).astype(np.uint8);final=pixel_hints.apply_overlay(comp,hint);assert np.array_equal(final,np.where(hint!=0,hint,np.where(dec!=0,dec,p)))
 if audit is not None:audit.update(ids=ids,names=m.component_names)
 return p,dec,comp,hint,final


def passenger_recipe(hid,seed=None):
    """Compose a compact, coastal or channel craft from its actual platform.
    None reproduces the reviewed dimensional choices. Other seeds select bounded
    component dimensions independently, without changing the support topology.
    """
    r=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())['hover_base'].copy()
    L,B=r['L'],r['B'];parts=[];fans=[]
    arch='channel' if L>=112 and B>=44 else 'compact' if L==44 and B<=20 else 'coastal'
    def pick(k,default,options):return default if seed is None else rng(seed,k).choice(options)
    def add(n,a,b,y,w,z,h,fr,rr,sh=0):
        if b-a<3 or w<3:raise ValueError('Passenger component too small')
        parts.append([n,a/L,b/L,y/B,w/B,z,h,fr,rr,sh])
    def fan(x,y,D,mode='duct',mount=.2):fans.append(dict(x=x,y=y,D=D,mode=mode,mount=mount))
    start=max(4,round(L*.12));aft=L*.83
    if arch!='channel':
        d0={44:9,64:9.5,80:10,96:11,112:13,128:13}[L]
        if arch!='compact':d0=min(d0,B*.40)
        D=pick('fan',d0,[d0,round(d0*.93,2)])
        for y in ([0] if arch=='compact' else [-B*.25,B*.25]):fan(aft,y,D)
        end=math.floor(aft-(.87*D+.7)/.78)
        wf=.66 if L==44 else .72;w=B*pick('saloon-width',wf,[wf-.04,wf,wf+.025]);h0=4.2 if L<=64 else 5.1
        height=pick('saloon-height',h0,[h0-.4,h0,h0+.5])
        add('cabin',start,end,0,w,.25,height,2.1,1.7)
        pl=min(pick('bridge-length',10 if L<=64 else 14,[9,10,11] if L<=64 else [11,14,16]),end-start-3)
        add('pilot',start+2,start+2+pl,0,w*.76,.25+height,pick('bridge-height',2.8 if L<=64 else 3.5,[2.8,3.3] if L<=64 else [3.2,3.5,4.1]),1.4,1.1)
        if L>=80 and end-13>start+2+pl:add('machine-house',end-13,end-2,0,w*.60,.25+height,pick('annex-height',1.6,[1.2,1.6,2]),1.2,1.2)
    else:
        h0=5.4 if L==112 else 5.9;h=pick('saloon-height',h0,[h0-.4,h0,h0+.4]);end=L*.90;w=B*pick('saloon-width',.80,[.76,.80])
        add('cabin',start,end,0,w,.25,h,3,3)
        pl=pick('bridge-length',14 if L==112 else 16,[12,14,16] if L==112 else [14,16,18]);add('pilot',start+3,start+3+pl,0,B*pick('bridge-width',.33,[.30,.33,.36]),.25+h,pick('bridge-height',3.6,[3.2,3.6,4.0]),2,1.4)
        D=11.5 if L==112 else 13;D=pick('fan',D,[D,D-.6])
        for x in [L*.41,L*.77]:
            for y in [-B*.30,B*.30]:fan(x,y,D,'open',.25+h)
        add('machine-house',L*.48,L*.64,0,B*.20,.25+h,pick('annex-height',1.4,[1.1,1.4,1.8]),1.2,1.2)
    # Check support footprints using the same native polygon generator as freight.
    def footprint(p):
        n,a,b,y,w,z,h,fr,rr,sh=p;a*=L;b*=L;y*=B;half=w*B/2
        f=min(fr,(b-a)*.32,half*.83);g=min(rr,(b-a)*.28,half*.78)
        return Polygon([(b,y+half-g),(b-g,y+half),(a+f,y+half),(a,y+half-f),(a,y-half+f),(a+f,y-half),(b-g,y-half),(b,y-half+g)])
    deck=Polygon(hg.outline(L-5,B-4,max(.2,B*r['corner']-.7))+[L/2,0])
    for i,p in enumerate(parts):
        poly=footprint(p)
        parent=next((q for q in parts[:i] if abs(q[5]+q[6]-p[5])<1e-6 and footprint(q).buffer(.03).covers(poly)),None)
        if p[5]==.25:
            if not deck.buffer(.05).covers(poly):raise ValueError('Passenger saloon outside deck')
        elif parent is None:raise ValueError('Passenger upperworks lack support')
    r.update(hull_id=hid,family='hover-pax',architecture=arch,assembly=parts,fan_specs=fans,fan_positions=[(f['x'],f['y']) for f in fans],fans=len(fans),D=fans[0]['D'],fan_depth=5.8,cargo_zone=None,ramp=None,window_style=pick('windows','divided',['divided','wraparound','small-panes','ribbon']))
    return r


def compose(h,family,seed,index,strength,selection):
    hid=h['id']; L=h['length_px']; last=None
    # Passenger vehicle platform remains the previously supported covered ferry.
    if family=='hover-pax' and '80b-vehicle' in hid:
        return None
    for attempt in range(64):
        key=f'{seed}:{hid}:{index if strength else 0}:{attempt}'
        try:
            if family=='hover-freight':
                spec=json.loads((ROOT/'vocabulary/hulls'/hid/'spec.json').read_text())['hover_base'];B=spec['B']
                arch='well' if L>=96 and B>=36 else 'aft'
                r=freight_recipe(hid,arch,key)
            else:r=passenger_recipe(hid,key)
            r.update(id=f'g3-{family}-{L}-{index:04d}',generation=3,family=family,length_px=L,hull_id=hid,hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=7,reviewed_hover=True,hover=True,recipe_seed=key,label=('Rear-house freight' if r['architecture']=='aft' else 'Central cargo well' if r['architecture']=='well' else r['architecture']+' passenger')+' / '+str(r['fans'])+' propellers',primitive_ids={'architecture':r['architecture'],'propulsion':r['fans']},cargo_zone_units='px')
            return r
        except (ValueError,AssertionError) as e:last=e
    raise ValueError(f'No feasible reviewed hovercraft assembly for {hid}: {last}')


def render(r,headings,dest):
    """Production indexed layers, with the same projection as the approved study."""
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    base=mesh_load(ROOT/'vocabulary/hulls'/r['hull_id']/'mesh.npz');body,fans,cargo=build_parts(r)
    bm=combine(base,body);fm=combine(bm,fans);cm=combine(fm,cargo)
    if r['family']=='hover-utility':
        from .hover_utility import paint
    else:paint=paint_freight if r['family']=='hover-freight' else paint_passenger
    names=('base','cabin','propulsion','cargo','vents','windows','no-decals','no-windows','composite','face-decals','pixel-hints','pixel-hinted','unloaded-composite','unloaded-hinted','cargo-overlay-base','cargo-overlay');layers={k:{} for k in names};records=[]
    for d in headings:
        a=np.asarray(Image.open(ROOT/'vocabulary/hulls'/r['hull_id']/(d+'.png'))).copy()
        b=hs.shade(r,bm,d,hc.scale(d),paint=REVIEW_PAINT,surface_data=True)[0]
        c=hs.shade(r,fm,d,hc.scale(d),paint=REVIEW_PAINT,surface_data=True)[0]
        observed={} if r.get('_audit_design') else None
        e,dec,comp,hint,final=paint(r,cm,d,audit=observed)
        if cargo:
            _,_,empty,_,empty_hinted=paint(r,fm,d)
        else:empty,empty_hinted=comp,final
        cargo_base=np.where(comp!=empty,comp,0).astype(np.uint8)
        cargo_hint=np.where(final!=empty_hinted,final,0).astype(np.uint8)
        assert np.array_equal(np.where(cargo_base!=0,cargo_base,empty),comp),'Removable cargo composite'
        assert np.array_equal(np.where(cargo_hint!=0,cargo_hint,empty_hinted),final),'Removable cargo hinted composite'
        ca=np.where(b!=a,b,0).astype(np.uint8);pr=np.where(c!=b,c,0).astype(np.uint8);cg=np.where(e!=c,e,0).astype(np.uint8)
        wi=np.where(np.isin(dec,[16,17,18,19]),dec,0).astype(np.uint8);ve=np.where(wi==0,dec,0).astype(np.uint8);nd=np.where(ve!=0,ve,e).astype(np.uint8)
        rebuilt=a.copy()
        for v in (ca,pr,cg,ve,wi):rebuilt=np.where(v!=0,v,rebuilt)
        assert np.array_equal(rebuilt,comp),'Reviewed hover layer reconstruction'
        assert np.array_equal(pixel_hints.apply_overlay(comp,hint),final),'Reviewed hover hint reconstruction'
        for k,v in zip(names,(a,ca,pr,cg,ve,wi,e,nd,comp,dec,hint,final,empty,empty_hinted,cargo_base,cargo_hint)):
            layers[k][d]=v;sprites.save(v,dest/f'{d}-{k}.png')
        diagnostic={}
        if observed is not None:
            from ..house_design.specialist_evidence import observe
            diagnostic=observe(final,observed['ids'],observed['names'])
        bb=sprites.bounds(final);records.append(dict(heading=d,bounds=list(bb),windows=int(np.count_nonzero(wi)),cargo=int(np.count_nonzero(cg)),**diagnostic))
    slots,size=hc.row_layout(r,headings)
    full={'base','no-decals','no-windows','composite','pixel-hinted','unloaded-composite','unloaded-hinted'}
    canv={k:Image.new('P',size,255 if k in full else 0) for k in names}
    for im in canv.values():im.putpalette(sprites.PAL)
    for d,x,w,h in slots:
        l,t,rr,b=sprites.bounds(layers['pixel-hinted'][d]);assert rr-l<=w and b-t<=h,(r['id'],d,rr-l,b-t,w,h)
        cx=max(rr-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,78:37,66:41,56:44,48:46}[h]))
        for k,im in canv.items():im.paste(Image.fromarray(layers[k][d],'P').crop((cx,cy,cx+w,cy+h)),(int(x),10))
    rows={}
    for k,im in canv.items():
        path=dest/(k+'-row.png');im.save(path,**({'transparency':0} if k not in full else {}));rows[k]=str(path)
    a={k:np.asarray(v) for k,v in canv.items()};rebuilt=a['base'].copy()
    for k in ('cabin','propulsion','cargo','vents','windows'):rebuilt=np.where(a[k]!=0,a[k],rebuilt)
    assert np.array_equal(rebuilt,a['composite'])
    assert np.array_equal(np.where(a['pixel-hints']!=0,a['pixel-hints'],a['composite']),a['pixel-hinted'])
    assert np.array_equal(np.where(a['cargo-overlay']!=0,a['cargo-overlay'],a['unloaded-hinted']),a['pixel-hinted'])
    assert np.array_equal(np.where(a['cargo-overlay-base']!=0,a['cargo-overlay-base'],a['unloaded-composite']),a['composite'])
    mesh_save(fm,dest/'permanent-mesh.npz');mesh_save(cm,dest/'mesh.npz')
    if cargo:mesh_save(compile_faces(cargo),dest/'cargo-mesh.npz')
    (dest/'recipe.json').write_text(json.dumps(r,indent=2));(dest/'verification.json').write_text(json.dumps(records,indent=2))
    return dict(rows=rows,size=size,records=records,geometry={'assembly':r['assembly'],'fans':r['fan_specs'],'cargo_zone':r['cargo_zone'],'cargo_zone_units':'px','support_graph':r.get('support_graph',[]),'window_style':r['window_style'],'work_zones':r.get('work_zones',[]),'ramps':r.get('ramps',[]),'doors':r.get('doors',[])})
