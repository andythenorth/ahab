"""Disposable Gen 2 passenger/mail massing grammar, native pixel units."""
import numpy as np
from shapely.geometry import Polygon, Point, box
from .operations import rng, footprint, top, bottom
from ..composition.funnel_meshes import cylinder_part
from ..component_geometry import shell
from .resolved import graph_from_parts
from ..hull import hull_rings, SCALE, native_deck_profile
from ..render_variants import rect, mesh
from ..composer import hull_input, generate


def compose_study(h,f,seed,index,mode):
    s,_=hull_input(h); n=s['length_px']; B=s['beam']*SCALE; cy=B/2
    xs,zs,width=native_deck_profile(s);hw=width/2
    def z(x): return float(np.interp(x,xs,zs))
    def w(x): return float(np.interp(x,xs,hw))
    def choose(k,vals): return rng(seed,f,n,k).choice(vals)
    parts=[]; support=[]; reservations=[]
    def add(p,parent='hull'):
        parts.append(p); support.append([parent,p['name']]); return p
    def shape(name,a,b,width,z0,z1,corner,parent,decals):
        # Four stations, modest plan chamfers; horizontal roof and vertical walls.
        width=float(width); c=min(corner,(b-a)*.2,width*.28)
        p=shell(name,[a,a+c,b-c,b],np.array([width/2-c*.65,width/2,width/2,width/2-c*.65]),cy,z0,z1)
        p['house_decals']=decals; return add(p,parent)
    def funnel(parent,x,rad,height,name):
        return add(cylinder_part(name,(x,cy,top(parent)-.1),rad,height,steam_funnel=True),parent['name'])
    if f=='pax':
        # Two layout topologies. The first deck is enclosed almost to the ends,
        # the upper deck provides a stepped, narrower silhouette and terraces.
        if mode=='A': a,b=n*.12,n*.89; cov=.64; upper_start=.10
        elif mode=='B': a,b=n*.16,n*.92; cov=.46; upper_start=.18
        else: a,b=n*.13,n*.92; cov=.66; upper_start=.10
        a+=choose('envelope-start',[-.4,0,.4]);b+=choose('envelope-end',[-.4,0,.4])
        xk=np.unique(np.r_[a,a+1.2,a+2.5,xs[(xs>a+2.5)&(xs<b-2.5)],b-2.5,b-1.2,b]); widths=np.maximum(.5,np.interp(xk,xs,hw)-.65)
        widths[0]*=.83;widths[-1]*=.83
        h1=(3.4 if n<=64 else 4.3)+choose('lower-height',[-.2,.0,.25]);low=max(z(a),z(b),float(np.max(np.interp(xk,xs,zs))))+h1
        p=shell('lower-house',xk,widths,cy,min(np.interp(xk,xs,zs))-.45,low)
        p.update(house_decals=dict(facade='lower-pax',roof='warm',steam_refined=mode=='C'),hull_side_run=[a+2.5,b-2.5]);base=add(p)
        span=b-a;u=a+span*upper_start;v=min(b-2,u+span*cov);v=max(v,u+10)
        uw=2*min(np.interp([u,v],xk,widths))*choose('upper-width',[.76,.83,.89]);high=low+(2.5 if n<=64 else 3.35)+choose('upper-height',[-.15,.2])
        upper=shape('upper-saloon',u,v,uw,low-.08,high,2.2 if mode=='C' else 1.6 if mode=='A' else 1.0,'lower-house',dict(facade='saloon',roof='steam-roof' if mode=='C' else 'warm',steam_refined=mode=='C'))
        bl=min(8.2 if n>=96 else 6.2,(v-u)*.42); br=shape('wheelhouse',u+.6,u+.6+bl,uw*.90,high-.08,high+(2.6 if n<=64 else 3.1),.8,'upper-saloon',dict(facade='wheelhouse',lights=False,roof='steam-roof' if mode=='C' else 'bridge-marker'))
        rad=(1.35 if n<=64 else 1.65 if n<=96 else 1.95)*choose('funnel-width',[.95,1.05]);fh=(6.4 if n<=64 else 8.0 if n<=96 else 9.4)*choose('funnel-height',[.96,1.04]);s0=br['box'][1]+rad+.65
        if mode=='C':
            sx=max(s0, min(v-rad-1,n*.50));
            if n>=112 and sx+rad*3+3.5<v-1:
                funnel(upper,sx,rad*1.05,fh,'funnel-1');funnel(upper,sx+rad*2.1+3.5,rad*1.05,fh,'funnel-2')
            elif sx+rad+.65<=v:funnel(upper,sx,rad*1.05,fh,'funnel-1')
            else:funnel(base,min(b-rad-1,v+rad+.8),rad,fh,'funnel-1')
        elif mode=='A' and n>=96 and v-s0>=3*rad+3:
            funnel(upper,s0,rad,fh,'funnel-1');funnel(upper,min(v-rad-1,s0+rad*2+3),rad,fh,'funnel-2')
        else:
            # Compact 44 px craft sometimes need the stack on the lower aft terrace.
            if s0+rad+.65<=v:funnel(upper,s0,rad,fh,'funnel-1')
            else:funnel(base,min(b-rad-1,v+rad+.8),rad,fh,'funnel-1')
    else:
        # Mail packets: reserve loading bays before sizing the central house.
        two=(mode in ('B','C') and n>=80)
        a=n*(.29 if two else .43);b=n*(.70 if two else .85)
        a+=choose('envelope-start',[-.4,.4]);b+=choose('envelope-end',[-.4,.4]);
        width=min(w(a),w(b))*2*choose('lower-width',[.80,.86,.90]);low=max(z(a),z(b))+ (3.9 if n<=64 else 4.6)
        base=shape('lower-house',a,b,width,min(z(a),z(b),z((a+b)/2))-.45,low,.7,'hull',dict(facade='lower-mail',roof='warm',steam_refined=mode=='C'))
        u=a+1.15;v=b-2.0 if mode=='A' else b-(b-a)*.20
        uw=width*.83;high=low+(2.6 if n<=64 else 3.25)
        upper=shape('upper-saloon',u,v,uw,low-.08,high,.65,'lower-house',dict(facade='saloon',roof='steam-roof' if mode=='C' else 'warm',steam_refined=mode=='C'))
        bl=min(7.8 if n>=80 else 5.5,(v-u)*.40);br=shape('wheelhouse',u+.55,u+.55+bl,uw*.92,high-.08,high+ (2.55 if n<=64 else 3.05),.5,'upper-saloon',dict(facade='wheelhouse',lights=False,roof='steam-roof' if mode=='C' else 'bridge-marker'))
        rad=1.45 if n<=64 else 1.8;fh=7.4 if n<=64 else 9.0
        sx=min(v-rad-.7,max(br['box'][1]+rad+1.1,(u+v)*.5) if mode=='C' else br['box'][1]+rad+1.1)
        if sx-rad<br['box'][1]+.3: raise ValueError('stack clearance')
        funnel(upper,sx,rad,fh,'funnel-1')
        # Compact forehold(s); never fill the entire cargo deck like a GCV.
        zones=[(max(n*.10,4),a-1.4)]
        if two: zones.append((b+1.4,n*.91))
        for l,r in zones:
            if r-l<6:raise ValueError('mail bay')
            crane=l+1.0; hl=l+2.5; hr=min(r-.4,hl+min(14 if mode=='C' else 11,n*.13));
            if hr-hl<3:raise ValueError('hold span')
            ww=min(B*.54, min(w(hl),w(hr))*2-.9)
            reservations.append(dict(span=[hl,hr],width=ww,crane=crane,reach=min(hr-.3,crane+8)))
    # Continuous thin vertical bulwark shell, following the existing hull's plan and sheer.
    # Longitudinal sweep with planar transverse sections; no raked architectural solids.
    edge_x=xs[(hw>.95)&(xs>.3)&(xs<n-.3)]
    if len(edge_x)<2: raise ValueError('rail path')
    railh=1.45 if n<=64 else 1.75
    for sign in (-1,1):
        sections=[]; coords=[]
        for xx in edge_x:
            outer=cy+sign*(w(xx)-.11);inner=outer-sign*.58;zz=z(xx)
            sections.append([[float(xx),outer,zz-.18],[float(xx),inner,zz-.18],[float(xx),inner,zz+railh],[float(xx),outer,zz+railh]])
            coords.append((float(xx),outer))
        poly=coords+[(float(xx),cy+sign*(w(xx)-.69)) for xx in edge_x[::-1]]
        q=dict(name=f'bulwark-{sign}',box=[float(edge_x[0]),float(edge_x[-1]),min(y for x,y in poly),max(y for x,y in poly),min(z(xx) for xx in edge_x)-.18,max(z(xx) for xx in edge_x)+railh],poly=poly,ch=0,window=False,sweep=sections,rail_colour='white' if f=='pax' else 'hull')
        add(q)
    # close at first and last station, within available deck width
    for tag,xx,aa,bb in [('bow',edge_x[0],edge_x[0],edge_x[0]+.48),('stern',edge_x[-1],edge_x[-1]-.48,edge_x[-1])]:
        half=min(w(aa),w(bb))-.12
        p=rect('bulwark-'+tag,aa,bb,cy-half,cy+half,min(z(aa),z(bb))-.18,max(z(aa),z(bb))+railh,0)
        p['rail_colour']='white' if f=='pax' else 'hull';add(p)
    # Check roof support and actual mesh triangulation, plus reserved mail geometry.
    by={p['name']:p for p in parts};deck=Polygon([(x,cy-v) for x,v in zip(xs,hw)]+[(x,cy+v) for x,v in zip(xs[::-1],hw[::-1])]);
    for parent,name in support:
        p=by[name]
        if name.startswith('bulwark'):continue
        fp=footprint(p)
        assert fp.is_valid and fp.area>0
        if parent=='hull':assert deck.buffer(.05).covers(fp),(n,f,name,'deck')
        else:
            q=by[parent];assert abs(bottom(p)-top(q))<=.15 and footprint(q).buffer(.08).covers(fp),(n,f,name,'support')
    for j,p in enumerate(parts):
        if p['name'].startswith('bulwark'):continue
        for q in parts[:j]:
            if q['name'].startswith('bulwark'):continue
            if min(top(p),top(q))-max(bottom(p),bottom(q))>.15: assert footprint(p).intersection(footprint(q)).area<1e-5,(p['name'],q['name'])
    for hold in reservations:
        l,r=hold['span'];fp=box(l,cy-hold['width']/2,r,cy+hold['width']/2);assert deck.covers(fp) and all(fp.intersection(footprint(p)).area<.001 for p in parts if not p['name'].startswith('bulwark'))
    layout=dict(topology=('excursion' if mode in ('A','C') else 'scheduled-passenger') if f=='pax' else ('single-hold' if not two else 'two-hold'),support=support,hold_reservations=reservations)
    cid=f'{f}-{n}-{mode}';graph=graph_from_parts(dict(hull_id=h['id'],family=f,id=cid),parts,layout)
    r=dict(id=cid,generation=2,family=f,length_px=n,hull_id=h['id'],seed=seed,ordinal=index,architecture=layout['topology'],architecture_family=f,grammar_version=2,preview_parts=parts,house_graph=graph,steam_study=True,mail_holds=reservations,overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays')
    mesh(parts,1)
    return r
