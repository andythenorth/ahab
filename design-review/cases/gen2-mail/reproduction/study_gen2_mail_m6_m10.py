"""Further gen2 mail packet study rounds M6-M10 from 0.6.41 root.
python -m tools.study_gen2_mail_m6_m10 /tmp/mail-m6
"""
import sys, json, copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box
from src.composer import HULLS, hull_input
from src.hull import hull_rings, SCALE
from src.house_design.passenger import shell, graph_from_parts
from src.render_variants import task, mesh, rect
from src import deck_gear
from src.raised_ends import build
from src.hull import base_ship_faces

SIZES=(44,64,80,96,112,128)
HEADS=('SW','E')
ROUNDS=('M6','M7','M8','M9','M10')
NAMES={
    'M6':'Tangent packet / fore hold / aft saloon',
    'M7':'Tangent packet / two holds / central island',
    'M8':'Tangent packet / covered promenade',
    'M9':'Passenger-heavy mail packet / boat deck',
    'M10':'Cargo-biased mail packet / compact house',
}


def get_hull(n, kind):
    key={'G':f'pax-g2-{n}-white-g','H':f'pax-g2-{n}-white-h','R99':f'freight-g2-{n}-r99'}[kind]
    h=next(h for h in HULLS if h['id']==key)
    s,i=hull_input(h)
    return h,s,i


def profile(s):
    r=np.asarray(hull_rings(s))*SCALE
    x=r[:,0,0]; z=r[:,0,2]; w=(r[:,-1,1]-r[:,0,1])/2; cy=s['beam']*SCALE/2
    return x,z,w,cy


def tangentify(spec):
    s=copy.deepcopy(spec)
    s.pop('_mesh',None); s.pop('_frozen_freight_hull',None)
    s['new_hull']=True
    s['mail_study_rail_height']=1.35
    _,stats=build(s, base_ship_faces(s), ['bow'])
    return s,stats


def native_rails(s, kind):
    x,z,w,cy=profile(s);n=s['length_px'];start=0.;end=float(n)
    if kind=='R99': start=float(s['raised_end_cuts']['bow'])+3.5
    knots=np.unique(np.r_[start,x[(x>start+1e-6)&(x<end-1e-6)],end]); ww=np.interp(knots,x,w); zz=np.interp(knots,x,z)
    height=1.15 if n<=64 else 1.35
    rises=np.full(len(knots),height)
    if kind=='R99': rises=np.minimum(rises,np.maximum(.08,(knots-start)*.55))
    parts=[]
    for sign in (-1,1):
        outer=cy+sign*ww; inner=outer-sign*np.minimum(.50,ww*.78)
        sec=np.array([[[t,o,v-.23],[t,i,v-.23],[t,i,v+hh],[t,o,v+hh]] for t,o,i,v,hh in zip(knots,outer,inner,zz,rises)])
        p=dict(name=f'bulwark-{sign}',box=[float(knots[0]),float(knots[-1]),float(sec[:,:,1].min()),float(sec[:,:,1].max()),float(sec[:,:,2].min()),float(sec[:,:,2].max())],poly=[*[ [float(t),float(o)] for t,o in zip(knots,outer)],*[ [float(t),float(i)] for t,i in zip(knots[::-1],inner[::-1])]],sweep=sec.tolist(),ch=0,window=False,rail_colour='hull',hull_side_run=[float(start),float(end)])
        parts.append(p)
    for name,aa,bb in [('stern',max(start,end-.38),end)]:
        xx=np.array([aa,bb]);hh=np.interp(xx,x,w);zs=np.interp(xx,x,z)
        p=shell('bulwark-'+name,xx,hh,cy,float(zs.min()-.23),float(zs.max()+height));p['rail_colour']='hull';p['hull_side_run']=[float(aa),float(bb)];parts.append(p)
    return parts


def grammar(h, s, hull_kind, stage):
    n=s['length_px']; x,z,w,cy=profile(s); B=2*cy
    deck=lambda t:float(np.interp(t,x,z)); half=lambda t:float(np.interp(t,x,w))
    knots=lambda a,b:np.unique(np.r_[a,x[(x>a)&(x<b)],b])
    parts=[]; edges=[]; holds=[]
    def add(p,parent='hull'):
        parts.append(p); edges.append([parent,p['name']]); return p
    def block(name,a,b,breadth,z0,z1,role,roof,style='C1',parent='hull',ch=.45):
        p=rect(name,a,b,cy-breadth/2,cy+breadth/2,z0,z1,min(ch,breadth*.12,(b-a)*.12)); p['house_decals']={'facade':role,'roof':roof,'lights':False}
        if role in ('wheelhouse','lower-mail','saloon','companionway'): p['house_decals']['steam_glazing']=style
        return add(p,parent)
    if hull_kind=='R99':
        for p in native_rails(s,'R99'): add(p)
    # layout presets
    cfg={
      'M6':dict(two=False, cover=False, boat=False, cargo=0.35, stance='aft', roof='warm', upper='broad'),
      'M7':dict(two=True, cover=False, boat=False, cargo=0.42, stance='central', roof='warm', upper='mid'),
      'M8':dict(two=False, cover=True, boat=False, cargo=0.32, stance='aft', roof='warm', upper='broad'),
      'M9':dict(two=False, cover=True, boat=True, cargo=0.25, stance='aft', roof='warm', upper='tall'),
      'M10':dict(two=True, cover=False, boat=False, cargo=0.48, stance='fore', roof='warm', upper='compact'),
    }[stage]
    two=cfg['two'] and n>=80
    fore=max(n*.085,3.4); aft=n*.915
    if hull_kind in ('R99','T'): fore=max(fore,s['raised_end_cuts']['bow']+3.6)
    pad=2.2 if n<=64 else 3.0; gap=.8; minh=3.4 if n==44 else 5.0 if n<=64 else 6.5
    minzone=pad+gap+minh+.75
    if cfg['stance']=='aft':
        a=max(fore+minzone,n*({44:.42,64:.44,80:.46,96:.44,112:.48,128:.42}[n]))
        b=min(aft-minzone,n*({44:.82,64:.83,80:.84,96:.83,112:.84,128:.83}[n]))
    elif cfg['stance']=='central':
        a=max(fore+minzone,n*({80:.33,96:.34,112:.38,128:.31}.get(n,.40)))
        b=min(aft-minzone,n*({80:.74,96:.72,112:.76,128:.70}.get(n,.78)))
    elif cfg['stance']=='fore':
        a=max(fore+minzone,n*({80:.30,96:.31,112:.35,128:.29}.get(n,.39)))
        b=min(aft-minzone,n*({80:.66,96:.65,112:.69,128:.64}.get(n,.75)))
    else:
        raise ValueError(stage)
    if b-a<11: raise ValueError(('house too short',n,stage,a,b))
    xx=knots(a,b); zz=np.interp(xx,x,z); ww=np.interp(xx,x,w)
    inset=.70 if cfg['upper'] in ('broad','compact') else .50 if cfg['upper']=='mid' else .25
    widths=np.maximum(1.0,ww-inset); widths[0]-=.20; widths[-1]-=.20
    base_z=float(max(zz)); h1=3.10 if n==44 else 3.55 if n==64 else 4.00
    if cfg['cover']: h1+=.10
    if cfg['boat']: h1+=.25
    roof=base_z+h1
    low=shell('lower-house',xx,widths,cy,float(min(zz)-.22),roof)
    low['sweep']=[[[float(t),cy-v,float(d-.22)],[float(t),cy+v,float(d-.22)],[float(t),cy+v,roof],[float(t),cy-v,roof]] for t,v,d in zip(xx,widths,zz)]
    low['house_decals']=dict(facade='lower-mail',roof='warm',centred_storey=[[float(t),float(d)] for t,d in zip(xx,zz)],steam_glazing='C1')
    low['hull_side_run']=[a,b]
    add(low)
    span=b-a
    u=a+(.75 if cfg['upper']!='compact' else .55)
    v=b-(1.35 if n<=64 else 2.05 if cfg['upper']!='compact' else 1.55)
    uw=2*float(min(np.interp(np.r_[u,xx[(xx>u)&(xx<v)],v],xx,widths))) * ({'broad':.90,'mid':.84,'tall':.78,'compact':.72}[cfg['upper']])
    h2=2.45 if n<=64 else 3.0 if cfg['upper']!='tall' else 3.45
    upper=block('upper-saloon',u,v,uw,roof-.08,roof+h2,'saloon','warm','C1','lower-house')
    deck_parent=upper
    if cfg['cover'] and n>=80:
        capw=min(2*float(min(widths))-.1,uw+2.1 if cfg['upper']!='compact' else uw+1.4)
        cap=block('promenade-roof',u+.2,v-.2,capw,top(upper)-.06,top(upper)+(.62 if not cfg['boat'] else .54),None,'warm',parent='upper-saloon',ch=.12)
        for j,t in enumerate(np.arange(u+2.0,v-1.0,5.3)):
            for sign in (-1,1):
                yy=cy+sign*(capw/2-.35)
                p=rect(f'promenade-post-{j}-{sign}',t-.22,t+.22,yy-.22,yy+.22,roof-.04,top(cap)-.14,.0); add(p,'lower-house')
        deck_parent=cap
    if cfg['boat']:
        # low boat deck atop upper saloon
        bw=uw*0.78; boat=block('boat-deck',u+1.0,v-1.0,bw,top(deck_parent)-.03,top(deck_parent)+.70,None,'steam-deck',parent=deck_parent['name'],ch=.10)
        for j,tx in enumerate(np.linspace(u+1.4,v-1.4,2)):
            # simple lifeboat solids
            p=rect(f'lifeboat-{j}',tx-.95,tx+.95,cy+(-1 if j%2==0 else 1)*(bw/2-0.45)-.25,cy+(-1 if j%2==0 else 1)*(bw/2-0.45)+.25,top(upper)+.10,top(upper)+.55,.08); add(p,boat['name'])
        deck_parent=boat
    zt=max(p['box'][5] for p in parts if p['name']==deck_parent['name'])
    bl=min({44:4.5,64:5.2,80:6.2,96:6.7,112:7.0,128:7.8}[n],(v-u)*(.38 if cfg['upper']=='compact' else .43))
    rad=1.05 if n==44 else 1.35 if n==64 else 1.55 if n<=96 else 1.8
    ba=u+.65; bb=min(ba+bl,v-2*rad-(2.0 if cfg['boat'] else 1.55)); assert bb-ba>=3.2,(n,stage,'bridge')
    wb=min(uw*.95,2*min(widths)-.25); ww2=max(2.35,wb-(1.25 if cfg['upper']=='compact' else 1.55))
    wing=block('bridge-wing',ba-.15,bb+.18,wb,zt-.06,zt+.92,None,'steam-deck',parent=deck_parent['name'],ch=.10)
    wh=block('wheelhouse',ba,bb,ww2,top(wing)-.06,top(wing)+(2.55 if n<=64 else 2.95 if n<=96 else 3.15),'wheelhouse','bridge-marker',parent='bridge-wing',ch=.25)
    sx=bb+rad+(.9 if cfg['boat'] else .75); assert sx+rad<=v-.1,(n,stage,'funnel')
    fh=(6.4 if n==44 else 7.3 if n==64 else 8.8 if n<=96 else 10.3)+(0.7 if cfg['boat'] else 0.25 if cfg['cover'] else 0)
    add(dict(name='funnel-1',cylinder=[sx,cy,zt-.08,rad,fh],segments=24,fixed=False,smooth=True,steam_funnel=True),deck_parent['name'])
    zones=[(fore,a-.65)]
    if two: zones.append((b+.65,aft))
    for j,(l,r) in enumerate(zones):
        after=(cfg['stance']=='fore' and j==0) or j==1
        usable=r-l-pad-gap; assert usable>=minh-.01,(n,stage,'hold',usable)
        target=(n*0.18 if two else n*(0.17+cfg['cargo']))
        length=min(usable, target, 14 if two else 26)
        if after: hr=r-pad-gap; hl=hr-length; cr=r-pad*.5
        else: hl=l+pad+gap; hr=hl+length; cr=l+pad*.5
        width=min(B*(.54 if two else .63), 2*min(half(t) for t in knots(hl,hr))-1.5)
        holds.append(dict(span=[float(hl),float(hr)],width=float(width),crane=float(cr),reach=float((hl+hr)/2),pad=pad))
    r=dict(id=f'{stage}-{hull_kind}-{n}',generation=2,family='mail',length_px=n,hull_id=h['id'],seed=41801,ordinal=0,architecture=NAMES[stage],architecture_family='mail',grammar_version=2,preview_parts=parts,steam_study=True,steam_iteration=True,mail_holds=holds,overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm',decal_style='grouped-bays',mail_mesh_study=stage,hull_trial=hull_kind)
    r['house_graph']=graph_from_parts(r,parts,dict(topology=NAMES[stage],support=edges,hold_reservations=holds)); mesh(parts,1)
    deckpoly=Polygon([(float(t),cy-float(vv)) for t,vv in zip(x,w)]+[(float(t),cy+float(vv)) for t,vv in zip(x[::-1],w[::-1])])
    solid=[p for p in parts if not p['name'].startswith('bulwark') and ('poly' in p or 'box' in p)]
    for q in holds:
        l,rr=q['span']; fp=box(l,cy-q['width']/2,rr,cy+q['width']/2)
        assert deckpoly.buffer(.03).covers(fp),(n,stage,'deck coverage')
        if stage not in ('M8','M9','M10'):
            assert all(fp.intersection(footprint(p)).area<.001 for p in solid),(n,stage,'hatch collision')
    return r


def top(p): return p['box'][5]
def footprint(p):
    from shapely.geometry import Polygon
    return Polygon(p['poly']) if 'poly' in p else box(*p['box'][:4])

_original_make=deck_gear.make

def equipment(s,r,parts):
    if not r.get('mail_mesh_study'): return _original_make(s,r,parts)
    n=s['length_px']; x,z,w,cy=profile(s); deck=lambda t:float(np.interp(t,x,z))
    hatches=[]; lines=[]; masts=[]; solids=[]
    st=r['mail_mesh_study']
    for j,q in enumerate(r['mail_holds']):
        a,b=q['span']; ww=q['width']; z0=min(deck(a),deck(b))-.16; zt=max(deck(a),deck(b))+1.1
        hatches.append(deck_gear.rect(f'cover-{j}',a,b,cy-ww/2,cy+ww/2,z0,zt,.22))
        if b-a>=11.5:
            hatches.append(deck_gear.rect(f'coaming-seam-{j}',(a+b)/2-.25,(a+b)/2+.25,cy-ww/2,cy+ww/2,zt-.08,zt+.13))
        t=q['crane']; d=deck(t)
        hh=(8.0 if n<=64 else 11.5 if n<=96 else 14.0) + (1.2 if st in ('M8','M9') else 0)
        solids.append(deck_gear.rect(f'winch-{j}',t-.62,t+.62,cy-1.25,cy+1.25,d-.15,d+.85,.10))
        masts.append(([t,cy,d],[t,cy,d+hh],1 if n<=64 else 2,65))
        masts.append(([t,cy-1.05,d+hh*.80],[t,cy+1.05,d+hh*.80],1,64))
        swing=0.68 if st=='M10' else 0.73 if st=='M7' else 0.70
        lines.append(([t,cy,d+hh*.24],[q['reach'],cy,d+hh*swing],1,65))
    wh=next(p for p in parts if p['name']=='wheelhouse'); t=sum(wh['box'][:2])/2; d=top(wh)
    masts.append(([t,cy,d-.08],[t,cy,d+(3.6 if n<=64 else 4.9)],1,64))
    return dict(hatches=hatches,gear_solids=solids,gear_lines=lines,mast_lines=masts,styles=['packet derrick'],hatch_ramp=[39,40,41,42],role_ramps=True)


def run_job(args):
    n, base_kind, tangent, out = args
    h,s,idx=get_hull(n, 'R99' if tangent else base_kind)
    stats=None
    if tangent:
        s,stats=tangentify(s)
        hull_tag='T'
    else:
        hull_tag=base_kind
    dest=out/'render'/str(n)/hull_tag; dest.mkdir(parents=True, exist_ok=True)
    rs=[]; fail=[]
    for stage in ROUNDS:
        # smaller vessels: skip M7/M10 if too cargo-heavy? keep all for comparison.
        try: rs.append(grammar(h,s,hull_tag,stage))
        except Exception as e: fail.append(dict(round=stage, error=repr(e)))
    (dest/'recipes.json').write_text(json.dumps(rs, indent=2)); (dest/'failures.json').write_text(json.dumps(fail, indent=2))
    if stats is not None: (dest/'wall-audit.json').write_text(json.dumps(stats, indent=2))
    deck_gear.make=equipment
    for head in HEADS:
        missing=[r for r in rs if not (dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{head}.png').exists()]
        if missing: task((s,idx,missing,[head],dest))
    return fail


def path(out,n,k,stage,head):
    return out/'render'/str(n)/k/'sprites/g2/P-adaptive/pixel-hints'/f'{stage}-{k}-{n}-{n}-{head}.png'


def sheet(out, rows, head, name):
    cells=[]
    for j,(label,options) in enumerate(rows):
        for n,k,stage in options:
            p=path(out,n,k,stage,head)
            if p.exists():
                im=Image.open(p).convert('RGBA'); bb=im.getbbox(); im=im.crop(bb) if bb else im; cells.append((j,n,im))
    cw=max(im.width for _,_,im in cells)+12; ch=max(im.height for _,_,im in cells)+24; lw=244
    im=Image.new('RGB',(lw+cw*6+6,28+ch*len(rows)),(191,200,204)); d=ImageDraw.Draw(im); d.text((6,5),name+' / '+head,fill=(20,28,30))
    for i,n in enumerate(SIZES): d.text((lw+cw*i+cw//2-8,14),str(n),fill=(20,28,30))
    for j,(label,_) in enumerate(rows): d.text((6,30+j*ch),label,fill=(20,28,30))
    for j,n,sp in cells: im.paste(sp,(lw+cw*SIZES.index(n)+(cw-sp.width)//2,27+j*ch+(ch-sp.height)//2),sp)
    for scale in (1,2): im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST).save(out/f'{name}-{head}-{scale}x.png')


def main():
    out=Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    jobs=[]
    for n in SIZES:
        if n>=80:
            jobs.append((n,'G',True,out))
        else:
            jobs.append((n,'G',False,out))
    with ProcessPoolExecutor(max_workers=4) as ex:
        for job,fail in zip(jobs, ex.map(run_job, jobs)):
            print(job[:3], fail, flush=True)
    rows=[(m+' '+NAMES[m],[(n,'T' if n>=80 else 'G',m) for n in SIZES]) for m in ROUNDS]
    crows=[('G control / M8',[(n,'G','M8') for n in (44,64)]), ('Tangent R99 / M8',[(n,'T','M8') for n in (80,96,112,128)]), ('G control / M9',[(n,'G','M9') for n in (44,64)]), ('Tangent R99 / M9',[(n,'T','M9') for n in (80,96,112,128)])]
    for head in HEADS:
        sheet(out, rows, head, 'mail-rounds-2')
        sheet(out, crows, head, 'tangent-controls')
    (out/'README.md').write_text('Gen 2 mail packet follow-up study M6-M10. 44/64 remain on G hull. 80+ use tangent raised-forecastle freight-derived hull.\n')

if __name__=='__main__':
    main()
