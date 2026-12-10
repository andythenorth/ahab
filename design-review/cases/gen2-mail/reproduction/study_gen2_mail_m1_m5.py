"""Disposable mail-packet geometry study, run from Ahab 0.6.41 root.
python -m tools.study_gen2_mail_m1_m5 /tmp/mail-study
"""
import sys, json, copy, math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import Polygon,box,Point
from src.composer import HULLS,hull_input
from src.hull import hull_rings,SCALE
from src.house_design import steam_study
from src.house_design.passenger import shell,graph_from_parts
from src.house_design.operations import footprint,top,bottom
from src.render_variants import task,mesh,rect
from src import deck_gear
SIZES=(44,64,80,96,112,128); HEADS=('SW','E')
ROUNDS=('M1','M2','M3','M4','M5')
NAMES={'M1':'Existing hybrid / joined rails','M2':'Single hold / broad aft saloon','M3':'Two holds / central passenger island','M4':'M3 geometry / alternate hull','M5':'Mixed packet / covered promenade'}

def hull(n,k):
    key={'G':f'pax-g2-{n}-white-g','H':f'pax-g2-{n}-white-h','R99':f'freight-g2-{n}-r99','C':f'coastal-g2-{n}-v1'}[k]
    h=next(h for h in HULLS if h['id']==key);s,i=hull_input(h);return h,s,i

def profile(s):
    r=np.asarray(hull_rings(s))*SCALE; x=r[:,0,0];z=r[:,0,2];w=(r[:,-1,1]-r[:,0,1])/2;cy=s['beam']*SCALE/2
    return x,z,w,cy

def rails(s,kind):
    # Outer edge uses the native deck perimeter, not an offset rectangle. Each
    # side strip and transverse tip closure share the same endpoints. R99's
    # raised bow is not duplicated; the added rail meets its taper inboard.
    x,z,w,cy=profile(s);n=s['length_px'];start=0.;end=float(n)
    if kind=='R99':start=float(s['raised_end_cuts']['bow'])+3.5
    if kind=='C': # the native bow and poop are deck steps, retain both
        start=n*.25;end=n*.70
    knots=np.unique(np.r_[start,x[(x>start+1e-6)&(x<end-1e-6)],end]);ww=np.interp(knots,x,w);zz=np.interp(knots,x,z)
    height=1.15 if n<=64 else 1.35
    # taper rail to the raised-end shoulder (no artificial transverse closure)
    rises=np.full(len(knots),height)
    if kind in ('R99','C'):rises=np.minimum(rises,np.maximum(.08,(knots-start)*.55))
    if kind=='C':rises=np.minimum(rises,np.maximum(.08,(end-knots)*.55))
    parts=[]
    for sign in (-1,1):
        outer=cy+sign*ww; inner=outer-sign*np.minimum(.50,ww*.78)
        sec=np.array([[[t,o,v-.23],[t,i,v-.23],[t,i,v+hh],[t,o,v+hh]] for t,o,i,v,hh in zip(knots,outer,inner,zz,rises)])
        p=dict(name=f'bulwark-{sign}',box=[float(knots[0]),float(knots[-1]),float(sec[:,:,1].min()),float(sec[:,:,1].max()),float(sec[:,:,2].min()),float(sec[:,:,2].max())],poly=[*[ [float(t),float(o)] for t,o in zip(knots,outer)],*[ [float(t),float(i)] for t,i in zip(knots[::-1],inner[::-1])]],sweep=sec.tolist(),ch=0,window=False,rail_colour='hull',hull_side_run=[float(start),float(end)])
        parts.append(p)
    for name,aa,bb in [('bow',start,min(start+.38,end)),('stern',max(start,end-.38),end)]:
        if (name=='bow' and kind in ('R99','C')) or (name=='stern' and kind=='C'):continue
        xx=np.array([aa,bb]);hh=np.interp(xx,x,w);zs=np.interp(xx,x,z)
        # full transverse closure uses native shape, rather than stopping 1px short.
        p=shell('bulwark-'+name,xx,hh,cy,float(zs.min()-.23),float(zs.max()+height));p['rail_colour']='hull';p['hull_side_run']=[float(aa),float(bb)];parts.append(p)
    return parts

def grammar(h,s,k,stage):
    n=s['length_px'];x,z,w,cy=profile(s);B=2*cy
    deck=lambda t:float(np.interp(t,x,z));half=lambda t:float(np.interp(t,x,w))
    knots=lambda a,b:np.unique(np.r_[a,x[(x>a)&(x<b)],b])
    parts=[];edges=[];holds=[]
    def add(p,parent='hull'):
        parts.append(p);edges.append([parent,p['name']]);return p
    def block(name,a,b,breadth,z0,z1,role,roof,style='C1',parent='hull',ch=.45):
        p=rect(name,a,b,cy-breadth/2,cy+breadth/2,z0,z1,min(ch,breadth*.12,(b-a)*.12));p['house_decals']={'facade':role,'roof':roof,'lights':False}
        if role in ('wheelhouse','lower-mail','saloon','companionway'):p['house_decals']['steam_glazing']=style
        return add(p,parent)
    if stage=='M1':
        r=steam_study.compose_study(h,'mail',41721,0,'B' if n>=80 else 'A');parts=[p for p in r['preview_parts'] if not p['name'].startswith('bulwark')];edges=[e for e in r['house_graph']['layout']['support'] if not e[1].startswith('bulwark')];holds=copy.deepcopy(r['mail_holds'])
    else:
        two=stage in ('M3','M4') and n>=80 or stage=='M5' and n in (96,112)
        # Reserve enough deck for a mast step, hatch and clearances; no scaled apertures.
        fore=max(n*.085,3.4); aft=n*.91
        if k=='R99':fore=max(fore,s['raised_end_cuts']['bow']+3.6)
        if k=='C':fore=max(fore,n*.255);aft=n*.695
        pad=2.3 if n<=64 else 3.1;gap=.8;minh=3.4 if n==44 else 5.0 if n<=64 else 6.5
        minzone=pad+gap+minh+.75
        # M2 one large forehold; M3 centered island; M5 Fitzroy-like covered decks
        if two:
            a=max(fore+minzone,n*({80:.31,96:.32,112:.37,128:.29}[n]));b=min(aft-minzone,n*({80:.76,96:.73,112:.77,128:.70}[n]))
        else:
            a=max(fore+minzone,n*({44:.38,64:.39,80:.43,96:.40,112:.46,128:.39}[n]));b=n*(.87 if stage=='M2' else .84)
            if k=='C':b=min(b,n*.94) # rear house can occupy raised poop when no aft hold
        if b-a<12:raise ValueError(('house too short',n,k,stage,a,b))
        xx=knots(a,b);zz=np.interp(xx,x,z);ww=np.interp(xx,x,w)
        # Wide passenger lower block; central slab is deliberately near flush on M5.
        inset=.75 if stage=='M2' else .55 if stage in ('M3','M4') else .20
        widths=np.maximum(1.0,ww-inset); widths[0]-=.20;widths[-1]-=.20
        base_z=float(max(zz));h1=3.15 if n==44 else 3.55 if n==64 else 4.05
        if stage=='M5':h1+=.25
        roof=base_z+h1
        low=shell('lower-house',xx,widths,cy,float(min(zz)-.22),roof);low['sweep']=[[[float(t),cy-v,float(d-.22)],[float(t),cy+v,float(d-.22)],[float(t),cy+v,roof],[float(t),cy-v,roof]] for t,v,d in zip(xx,widths,zz)];low['house_decals']=dict(facade='lower-mail',roof='warm',centred_storey=[[float(t),float(d)] for t,d in zip(xx,zz)],steam_glazing='C1')
        if stage=='M5':low['hull_side_run']=[a,b]
        add(low)
        span=b-a; u=a+.7;v=b-(1.25 if n<=64 else 2.0)
        uw=2*float(min(np.interp(np.r_[u,xx[(xx>u)&(xx<v)],v],xx,widths)))*(.88 if stage!='M5' else .72)
        h2=2.45 if n<=64 else 3.10
        # M2/M3 use distinct lower command deck vs M5 raised promenade deck.
        upper=block('upper-saloon',u,v,uw,roof-.08,roof+h2,'saloon','warm','C2' if stage=='M2' else 'C1','lower-house')
        if stage=='M5' and n>=80:
            # Recessed upper saloon supports a flat roof over exposed side promenades.
            capw=min(2*float(min(widths))-.1,uw+2.0); cap=block('promenade-roof',u+.25,v-.25,capw,top(upper)-.06,top(upper)+.60,None,'warm',parent='upper-saloon',ch=.15)
            # posts at fixed native pitch, on the lower house roof
            for j,t in enumerate(np.arange(u+2.1,v-1.1,5.4)):
                for sign in (-1,1):
                    yy=cy+sign*(capw/2-.35)
                    p=rect(f'promenade-post-{j}-{sign}',t-.22,t+.22,yy-.22,yy+.22,roof-.04,top(cap)-.16,.0);add(p,'lower-house')
            deck_parent=cap
        else:deck_parent=upper
        zt=top(deck_parent); bl=min({44:4.6,64:5.4,80:6.3,96:6.8,112:7.1,128:8.0}[n],(v-u)*.43)
        # Reserve funnel diameter behind bridge first; reduce length rather than overlap.
        rad=1.1 if n==44 else 1.35 if n==64 else 1.55 if n<=96 else 1.8
        ba=u+.65;bb=min(ba+bl,v-2*rad-1.7);assert bb-ba>=3.5,(n,k,stage,'bridge')
        wb=min(uw*.95,2*min(widths)-.25);ww=max(2.5,wb-1.65)
        wing=block('bridge-wing',ba-.15,bb+.18,wb,zt-.06,zt+.92,None,'steam-deck',parent=deck_parent['name'],ch=.10)
        wh=block('wheelhouse',ba,bb,ww,top(wing)-.06,top(wing)+(2.65 if n<=64 else 3.05 if n<=96 else 3.3),'wheelhouse','bridge-marker',parent='bridge-wing',ch=.25)
        sx=bb+rad+.75; assert sx+rad<=v-.1,(n,k,stage,'funnel')
        fh=(6.1 if n==44 else 7.2 if n==64 else 8.7 if n<=96 else 10.2)+(0.6 if stage=='M5' else 0)
        add(dict(name='funnel-1',cylinder=[sx,cy,zt-.08,rad,fh],segments=24,fixed=False,smooth=True,steam_funnel=True),deck_parent['name'])
        zones=[(fore,a-.65)]
        if two:zones.append((b+.65,aft))
        for j,(l,r) in enumerate(zones):
            # Single hatch per bank, gear station before or after hatch. One large or two small holds.
            after=(stage=='M5' and j==0) or j==1
            usable=r-l-pad-gap;assert usable>=minh-.01,(n,k,stage,'hold',usable)
            length=min(usable,(n*.18 if two else n*.25), 15 if two else 26)
            if after:hr=r-pad-gap;hl=hr-length;cr=r-pad*.5
            else:hl=l+pad+gap;hr=hl+length;cr=l+pad*.5
            width=min(B*(.55 if two else .63),2*min(half(t) for t in knots(hl,hr))-1.5)
            assert width>=2.4
            holds.append(dict(span=[float(hl),float(hr)],width=float(width),crane=float(cr),reach=float((hl+hr)/2),pad=pad))
    for p in rails(s,k):add(p)
    r=dict(id=f'{stage}-{k}-{n}',generation=2,family='mail',length_px=n,hull_id=h['id'],seed=41721,ordinal=0,architecture=NAMES[stage],architecture_family='mail',grammar_version=2,preview_parts=parts,steam_study=True,steam_iteration=True,mail_holds=holds,overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays',mail_mesh_study=stage,hull_trial=k)
    r['house_graph']=graph_from_parts(r,parts,dict(topology=NAMES[stage],support=edges,hold_reservations=holds));mesh(parts,1)
    # Exact hatch footprint and solid overlap checks; overhanging promenade roof intentional.
    deckpoly=Polygon([(float(t),cy-float(v)) for t,v in zip(x,w)]+[(float(t),cy+float(v)) for t,v in zip(x[::-1],w[::-1])]); solid=[p for p in parts if not p['name'].startswith('bulwark')]
    for q in holds:
        l,rr=q['span'];fp=box(l,cy-q['width']/2,rr,cy+q['width']/2);assert deckpoly.buffer(.03).covers(fp) and all(fp.intersection(footprint(p)).area<.001 for p in solid),(n,k,stage,'hatch collision')
    return r

_original_make=deck_gear.make

def equipment(s,r,parts):
    if not r.get('mail_mesh_study') or r['mail_mesh_study']=='M1':return _original_make(s,r,parts)
    n=s['length_px'];x,z,w,cy=profile(s);deck=lambda t:float(np.interp(t,x,z));hatches=[];lines=[];masts=[];solids=[]
    for j,q in enumerate(r['mail_holds']):
        a,b=q['span'];w=q['width'];z0=min(deck(a),deck(b))-.16;zt=max(deck(a),deck(b))+1.1
        hatches.append(deck_gear.rect(f'cover-{j}',a,b,cy-w/2,cy+w/2,z0,zt,.22))
        if b-a>=12:hatches.append(deck_gear.rect(f'coaming-seam-{j}',(a+b)/2-.25,(a+b)/2+.25,cy-w/2,cy+w/2,zt-.08,zt+.13))
        t=q['crane'];d=deck(t);hh=(8.3 if n<=64 else 12 if n<=96 else 14.5)+(1.3 if r['mail_mesh_study']=='M5' else 0)
        solids.append(deck_gear.rect(f'winch-{j}',t-.62,t+.62,cy-1.3,cy+1.3,d-.15,d+.85,.10));masts.append(([t,cy,d],[t,cy,d+hh],1 if n<=64 else 2,65));masts.append(([t,cy-1.1,d+hh*.80],[t,cy+1.1,d+hh*.80],1,64));lines.append(([t,cy,d+hh*.24],[q['reach'],cy,d+hh*.73],1,65))
    wh=next(p for p in parts if p['name']=='wheelhouse');t=sum(wh['box'][:2])/2;d=top(wh);masts.append(([t,cy,d-.08],[t,cy,d+(3.5 if n<=64 else 4.8)],1,64))
    return dict(hatches=hatches,gear_solids=solids,gear_lines=lines,mast_lines=masts,styles=['packet derrick'],hatch_ramp=[39,40,41,42],role_ramps=True)

def run_job(args):
    n,k,stages,out=args;h,s,idx=hull(n,k);dest=out/'render'/str(n)/k;dest.mkdir(parents=True,exist_ok=True);rs=[];fail=[]
    for stage in stages:
        try:rs.append(grammar(h,s,k,stage))
        except Exception as e:fail.append(dict(round=stage,error=repr(e)))
    (dest/'recipes.json').write_text(json.dumps(rs,indent=2));(dest/'failures.json').write_text(json.dumps(fail,indent=2))
    deck_gear.make=equipment
    for stage in stages:
        pass
    for head in HEADS:
        missing=[r for r in rs if not (dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{head}.png').exists()]
        if missing:task((s,idx,missing,[head],dest))
    return fail

def path(out,n,k,stage,head):return out/'render'/str(n)/k/'sprites/g2/P-adaptive/pixel-hints'/f'{stage}-{k}-{n}-{n}-{head}.png'
def sheet(out,rows,head,name):
    cells=[]
    for j,(label,options) in enumerate(rows):
        for n,k,stage in options:
            p=path(out,n,k,stage,head)
            if p.exists():
                im=Image.open(p).convert('RGBA');cells.append((j,n,im.crop(im.getbbox())))
    cw=max(im.width for j,n,im in cells)+12;ch=max(im.height for j,n,im in cells)+24;lw=212
    im=Image.new('RGB',(lw+cw*6+6,28+ch*len(rows)),(191,200,204));d=ImageDraw.Draw(im);d.text((6,5),name+' / '+head,fill=(20,28,30))
    for i,n in enumerate(SIZES):d.text((lw+cw*i+cw//2-8,14),str(n),fill=(20,28,30))
    for j,(label,_) in enumerate(rows):d.text((6,30+j*ch),label,fill=(20,28,30))
    for j,n,sp in cells:im.paste(sp,(lw+cw*SIZES.index(n)+(cw-sp.width)//2,27+j*ch+(ch-sp.height)//2),sp)
    for scale in (1,2):im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST).save(out/f'{name}-{head}-{scale}x.png')

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    jobs=[]
    for n in SIZES:
        jobs.append((n,'G',['M1','M2','M3','M5'],out));jobs.append((n,'H',['M4'],out))
        if n>=80:jobs.append((n,'R99',['M4','M5'],out));jobs.append((n,'C',['M4'],out))
    with ProcessPoolExecutor(max_workers=4) as ex:
        for job,fail in zip(jobs,ex.map(run_job,jobs)):print(job[:3],fail,flush=True)
    rows=[(m+' '+NAMES[m],[(n,('R99' if n>=80 else 'H') if m in ('M4','M5') else 'G',m) for n in SIZES]) for m in ROUNDS]
    # M5 small vessels remain G.
    rows[-1]=(rows[-1][0],[(n,'R99' if n>=80 else 'G','M5') for n in SIZES])
    hrows=[('G / M3',[(n,'G','M3') for n in SIZES]),('H / M4',[(n,'H','M4') for n in SIZES]),('R99 / M4',[(n,'R99','M4') for n in SIZES if n>=80]),('Coastal / M4',[(n,'C','M4') for n in SIZES if n>=80])]
    for head in HEADS:sheet(out,rows,head,'mail-rounds');sheet(out,hrows,head,'hull-comparison')
if __name__=='__main__':main()
