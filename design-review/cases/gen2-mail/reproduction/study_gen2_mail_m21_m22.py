"""End structures and ungeared mast study. Run in the M11–M15 patched 0.6.41 checkout."""
import copy, json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import Polygon,box,Point,LineString
from shapely.ops import polygonize,unary_union
from tools import study_gen2_mail_m11_m15 as B
from tools import study_gen2_mail_m1_m5 as M
from src.house_design.operations import top,bottom,footprint,rng
from src.house_design.passenger import shell,graph_from_parts
from src.render_variants import task,mesh,rect
from src.raised_ends import build
from src.hull import base_ship_faces
from src import deck_gear
SIZES=B.SIZES[2:]; HEADS=('SW','E'); ROUNDS=('M21','M22')
LABELS={'M12':'M12 control','M16':'Forecastle house / single hold','M17':'Inset stern cabin / signal mast','M18':'Short enclosed poop / signal mast','M19':'Long enclosed poop / two holds*','M20':'Forecastle house + long poop / mast'}
LABELS.update(M21='Broad forecastle house',M22='Lower foredeck service house / reduced hold')
BASE={'M21':'M13','M22':'M13'}

def outer_cap(s):
    fs,_=build(s,base_ship_faces(s),['bow'])
    def edges(f):
        a=np.round(f.xyz*64,9)
        return {tuple(sorted((tuple(p),tuple(q)))) for p,q in zip(a,np.roll(a,-1,axis=0))}
    outer=set().union(*(edges(f) for f in fs if f.part=='bulwark-outer'))
    cap=set().union(*(edges(f) for f in fs if f.part=='bulwark-cap'))
    shared=outer&cap
    lines=[LineString([p[:2],q[:2]]) for p,q in shared if p[:2]!=q[:2]]
    polys=list(polygonize(unary_union(lines)))
    assert polys,'cap boundary'
    return max(polys,key=lambda p:p.area),np.array([p for e in shared for p in e])

def equipment(s,r,parts):
    eq=M.equipment(s,r,parts)
    if r.get('end_mast'):
        t,y,d,h=r['end_mast'];eq['mast_lines'].append(([t,y,d-.06],[t,y,d+h],1,64))
        if r['length_px']>=80: eq['mast_lines'].append(([t,y-.85,d+h*.73],[t,y+.85,d+h*.73],1,64))
    return eq

def grammar(h,s,k,audit,stage,capinfo=None):
    n=s['length_px'];x,z,w,cy=M.profile(s);Bwidth=2*cy
    deck=lambda t:float(np.interp(t,x,z));half=lambda t:float(np.interp(t,x,w))
    knots=lambda a,b:np.unique(np.r_[a,x[(x>a+1e-5)&(x<b-1e-5)],b])
    hullpoly=Polygon([(float(t),cy-float(v)) for t,v in zip(x,w)]+[(float(t),cy+float(v)) for t,v in zip(x[::-1],w[::-1])])
    # For M19 preserve two holds when feasible; 44/64 use one. Other rounds keep their donor count.
    base=BASE[stage];r=B.grammar(h,s,k,base);parts=r['preview_parts'];lay=r['house_graph']['layout'];edges=lay['support'];holds=r['mail_holds'];orig=copy.deepcopy(holds)
    r['id']=f'{stage}-{n}';r['architecture']=LABELS[stage];r['mail_mesh_study']=stage
    main=next(p for p in parts if p['name']=='lower-house');a,b=main['box'][:2]
    def add(p,parent='hull'):parts.append(p);edges.append([parent,p['name']]);return p
    def housed(name,lo,hi,inset,height,raised=None):
        xx=knots(lo,hi);ww=np.interp(xx,x,w)-inset;assert min(ww)>1.15
        zz=np.interp(xx,x,z) if raised is None else np.full(len(xx),raised)
        roof=float(max(zz)+height);p=shell(name,xx,ww,cy,float(min(zz)-.16),roof)
        p['sweep']=[[[float(t),cy-v,float(d-.16)],[float(t),cy+v,float(d-.16)],[float(t),cy+v,roof],[float(t),cy-v,roof]] for t,v,d in zip(xx,ww,zz)]
        p['house_decals']=dict(facade='mail-end-ports',roof='warm',port_height=height,port_pitch=3.4)
        return add(p)
    fore_limit=max(n*.085,3.4);aft_limit=n*.93
    if n>=80:fore_limit=max(fore_limit,s['raised_end_cuts']['bow']+3.5)
    if stage=='M21':
        landing=audit['decks']['bow'];deckpoly=Polygon(landing['outline']);hi=landing['break_x']-.7;lo=max(2.0,hi-(5.9 if n<=96 else 8.2))
        poly=deckpoly.buffer(-.92,join_style=2).intersection(box(lo,-100,hi,100)).simplify(.08,preserve_topology=True)
        assert poly.geom_type=='Polygon' and poly.area>=15
        a1,y1,b1,y2=poly.bounds;z1=landing['raised_deck_z'];p=dict(name='forecastle-house',box=[a1,b1,y1,y2,z1-.10,z1+3.05],poly=list(map(list,poly.exterior.coords[:-1])),ch=0,window=False,house_decals=dict(facade='mail-end-ports',roof='warm',port_height=3.05,port_pitch=3.4))
        add(p)
    elif stage=='M22':
        # Leave forecastle open. Put a low service block after the shoulder, on the well deck.
        lo=fore_limit;hi=lo+(3.8 if n==80 else 5.5 if n==96 else 7.0 if n==112 else 9.0)
        p=housed('forecastle-house',lo,hi,1.25,3.1);fore_limit=hi+.7
    if stage=='M17':
        hi=n-2.3;lo=max(b+.75,hi-(4.1 if n<=64 else 6.0));p=housed('stern-steering-house',lo,hi,1.35,2.75)
        aft_limit=lo-.65;r['end_mast']=[(lo+hi)/2,cy,top(p),5.5 if n<=64 else 8.5]
    elif stage in ('M18','M19','M20'):
        # Full-width enclosed stern block follows the outer top edge of the tangent bulwark.
        # Keep the original rail and hull mesh: the block lands slightly into the cap, not a Boolean union.
        desired=(.10 if stage=='M18' else .16 if stage=='M19' else .145)*n
        minzone=(2.15 if n<=64 else 3)+.85+(3.4 if n==44 else 5 if n<=64 else 6.5)+1.5
        lo=max(b+.8+(minzone if len(holds)==2 else 0),n-desired)
        if n>=80:
            cap,verts=capinfo;hi=cap.bounds[2];poly=cap.intersection(box(lo,-100,hi+.01,100)).simplify(.055,preserve_topology=True);assert poly.geom_type=='Polygon' and poly.area>8
            # Cross-section the actual outer cap plan, derive base elevations from its nearest vertices.
            # Small overlap avoids visible gaps. Outer sides are vertical above the existing tangent extension.
            xy=np.asarray(poly.exterior.coords[:-1]);basez=float(min(deck(t) for t in xy[:,0])+1.35-.24);roof=float(max(deck(t) for t in xy[:,0])+1.35+(2.55 if stage=='M18' else 3.05))
            p=dict(name='enclosed-poop',box=[float(poly.bounds[0]),float(poly.bounds[2]),float(poly.bounds[1]),float(poly.bounds[3]),basez,roof],poly=xy.tolist(),ch=0,window=False)
        else:
            hi=n;xx=knots(lo,hi);ww=np.interp(xx,x,w);zz=np.interp(xx,x,z);roof=float(max(zz)+1.15+2.35);p=shell('enclosed-poop',xx,ww,cy,float(min(zz)+.85),roof)
        assert hi-lo>=3.5,(n,stage,'poop length',hi-lo)
        p['house_decals']=dict(facade='mail-end-ports',roof='warm',port_height=2.55 if stage=='M18' else 3.05,port_pitch=3.4);add(p);aft_limit=lo-.65
        # low ventilator proxies on exposed weather deck, rather than another gear station.
        fp=footprint(p);vx=lo+min(2.0,(hi-lo)*.35)
        for j,sign in enumerate((-1,1)):
            yy=cy+sign*min(2.0,half(vx)*.37);q=rect('poop-vent-'+str(j),vx-.55,vx+.55,yy-.48,yy+.48,top(p)-.05,top(p)+1.35,.16)
            if fp.buffer(.01).covers(footprint(q)):add(q,'enclosed-poop')
        if stage in ('M18','M20'):
            mx=lo+(hi-lo)*.60;r['end_mast']=[mx,cy,top(p),5.2 if n<=64 else 8.2 if n<=96 else 10.0]
            assert fp.covers(Point(mx,cy))
    # Reallocate within the remaining deck using the donor hatch dimensions as upper bounds.
    # Preserve one/two hold count and minimum aperture; keep a distinct mast station.
    zones=[(fore_limit,a-.75)]+([(b+.75,aft_limit)] if len(holds)==2 else [])
    new=[];pad=2.15 if n<=64 else 3.;gap=.85;minimum=3.4 if n==44 else 5 if n<=64 else 6.5
    for j,(l,u) in enumerate(zones):
        q=holds[j];length=min(q['span'][1]-q['span'][0],u-l-pad-gap);assert length>=minimum-.01,(n,stage,'hatch capacity',length)
        # Put the aft gear in front of the aft hatch, not next to the poop.
        after=(q['crane']>q['span'][1] and j==0)
        if after:hr=u-pad-gap;hl=hr-length;cr=u-pad*.5
        else:hl=l+pad+gap;hr=hl+length;cr=l+pad*.5
        width=min(q['width'],2*min(half(t) for t in knots(hl,hr))-1.5);assert width>=2.4
        new.append(dict(span=[hl,hr],width=width,crane=cr,reach=(hl+hr)/2,pad=pad))
    r['mail_holds']=new
    # Stable, independent paint stream. For a controlled white/hull pair, override at render time.
    if n>=80 and rng(41721,'mail-end-study',n,stage+'-paint').choice((True,False)):r['mail_bulwark_paint']='white'
    elif n<=64 and rng(41721,'mail-end-study',n,stage+'-paint').choice((True,False)):
        for p in parts:
            if p.get('rail_colour'):p['rail_colour']='white'
    solids=[p for p in parts if not p['name'].startswith('bulwark')]
    for i,p in enumerate(solids):
        assert footprint(p).is_valid,(p['name'],'invalid footprint')
        for q in solids[:i]:
            if min(top(p),top(q))-max(bottom(p),bottom(q))>.15:assert footprint(p).intersection(footprint(q)).area<.005,(p['name'],q['name'],'overlap')
    for q in new:
        l,u=q['span'];fp=box(l,cy-q['width']/2,u,cy+q['width']/2);assert hullpoly.buffer(.03).covers(fp) and all(fp.intersection(footprint(p)).area<.001 for p in solids),(n,stage,'hatch collision')
    r['house_graph']=graph_from_parts(r,parts,dict(topology=LABELS[stage],support=edges,hold_reservations=new));mesh(parts,1)
    eq=equipment(s,r,parts)
    for A,C,_,_ in eq['gear_lines']+eq['mast_lines']:
        for pt in np.linspace(A,C,91)[1:]:
            for p in solids+eq['hatches']:
                if bottom(p)+.09<pt[2]<top(p)-.09 and footprint(p).contains(Point(*pt[:2])):raise ValueError(('line collision',p['name']))
    r['end_study_metrics']=dict(hold_count=len(new),hatch_length_before=sum(q['span'][1]-q['span'][0] for q in orig),hatch_length_after=sum(q['span'][1]-q['span'][0] for q in new),end_house_length=sum(p['box'][1]-p['box'][0] for p in parts if p['name'] in ('forecastle-house','stern-steering-house','enclosed-poop')),ungeared_mast=bool(r.get('end_mast')))
    return r

def job(arg):
    n,out=arg;h,s,idx,k,audit=B.setup(n);cap=outer_cap(s) if n>=80 else None;dest=out/'render'/str(n);dest.mkdir(parents=True,exist_ok=True);rs=[];fail=[]
    for st in ROUNDS:
        try:rs.append(grammar(h,s,k,audit,st,cap))
        except Exception as e:fail.append([st,repr(e)])
    (dest/'recipes.json').write_text(json.dumps(rs,indent=2));(dest/'failures.json').write_text(json.dumps(fail,indent=2));(dest/'spec.json').write_text(json.dumps(s,indent=2))
    deck_gear.make=equipment
    for head in HEADS:
        missing=[r for r in rs if not (dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{head}.png').exists()]
        if missing:task((s,idx,missing,[head],dest))
    print(n,len(rs),fail,flush=True)

def sheet(out,head):
    cells=[];rows=('M12',)+ROUNDS
    for i,st in enumerate(rows):
        for n in SIZES:
            root=Path(__import__('os').environ.get('MAIL_CONTROL_ROOT','/mnt/data/mail_m11_m15')) if st=='M12' else out
            p=root/'render'/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'{st}-{n}-{n}-{head}.png'
            if p.exists():
                im=Image.open(p).convert('RGBA');cells.append((i,n,im.crop(im.getbbox())))
    cw=max(im.width for _,_,im in cells)+10;ch=max(im.height for _,_,im in cells)+17;lw=265
    sh=Image.new('RGB',(lw+len(SIZES)*cw+6,26+len(rows)*ch),(191,200,204));d=ImageDraw.Draw(sh);d.text((6,3),'Gen 2 mail | end structure study | '+head,fill=(20,28,30))
    for i,n in enumerate(SIZES):d.text((lw+i*cw+cw//2-9,12),str(n),fill=(20,28,30))
    for i,st in enumerate(rows):d.text((6,26+i*ch+4),st+' '+LABELS[st],fill=(20,28,30))
    for i,n,im in cells:sh.paste(im,(lw+SIZES.index(n)*cw+(cw-im.width)//2,26+i*ch+(ch-im.height)//2),im)
    for sc in (1,2):sh.resize((sh.width*sc,sh.height*sc),Image.Resampling.NEAREST).save(out/f'end-structures-{head}-{sc}x.png')
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    if '--check' in sys.argv:
        for n in SIZES:
            h,s,i,k,a=B.setup(n);cap=outer_cap(s) if n>=80 else None
            for st in ROUNDS:
                try:r=grammar(h,s,k,a,st,cap);print(n,st,r['end_study_metrics'],flush=True)
                except Exception as e:print(n,st,repr(e),flush=True)
    else:
        with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(job,[(n,out) for n in SIZES]))
        for head in HEADS:sheet(out,head)
