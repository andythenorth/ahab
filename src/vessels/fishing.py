"""Fishing vessel composition on frozen squat hulls; native indexed rendering."""
import copy,json,random
from dataclasses import replace
from pathlib import Path
import numpy as np
from PIL import Image
from .. import pixel_hints, sprites, hull_surface_cache
from ..mesh import combine, mesh_load, mesh_save
from ..paths import APP_ROOT as ROOT
from ..sheets import ROW
from ..primitives import beam
from . import fishing_geometry as fg
# Alternative arrangements authored in native pixel units.
ALT={
 '44A-steam':([11,25,11,3.3],[12,19,10,4.1],[22,3.6,7.2],[27,37],'boom','forward steam fishing boat'),
 '44B-inshore':([21,35,12,3.8],[22,29,11,4.5],[32,3.2,5.0],[8,18],'pots','aft-house inshore potter'),
 '44C-potter':([20,34,12,3.4],[21,28,11,4.3],[31,3,5.2],[7,18],'drum','aft-house inshore fishing boat'),
 '64A-sirius':([21,41,15,4.4],[22,33,13,4.6],[36,4.6,10.2],[43,56],'boom','central steam fishing boat'),
 '64B-aft-crabber':([12,31,15,5.2],[13,24,14,5.5],[28,4,6.5],[34,56],'pots','forward-house crabber'),
 '80A-side-fishing':([21,47,17,5.5],[22,35,15,5],[41,5,11.8],[50,71],'gallows','central steam trawler'),
 '80B-bering-forward':([43,65,19,7.2],[44,57,17,5.8],[61,4.5,8.2],[18,40],'pots','aft-house heavy crabber'),
 '80C-seiner':([17,42,19,6.4],[18,32,17,5.7],[37,4.3,7.8],[45,72],'portal','industrial stern fishing boat'),
 '96A-heavy-steam':([27,57,20,5.2],[28,42,18,5.6],[51,5.5,12.5],[60,85],'gallows','central heavy steam trawler'),
 '96B-stern-trawler':([22,49,21,6.8],[23,38,19,6.0],[44,4.8,9.0],[52,88],'seine','heavy stern seiner'),
 '96C-aft-crabber':([20,48,21,8.1],[21,37,20,6.2],[43,4.8,9.0],[51,87],'pots','forward-house heavy crabber'),
}
LABELS=dict(zip([r['id'] for r in fg.RECIPES],['compact steam fishing boat','inshore motor boat','traditional steam trawler','aft-house crabber','steam side trawler','forward-house heavy crabber','heavy steam trawler','industrial stern trawler','coastal potter','coastal seiner','aft-house heavy crabber']))
WINDOWS=('panes','wide','divided')
def compose(h,seed,index,strength,selection):
    spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text());r=copy.deepcopy(spec['fishing_base']);anchor=r['id'];L=r['L'];g=r['gen'];rng=random.Random(f'{seed}:{h["id"]}:{index}')
    layout=(random.Random(f'{seed}:{h["id"]}:arrangement').randrange(2)+(index if strength else 0))%2
    label=LABELS[anchor]
    if layout:
        house,helm,stack,work,gear,label=ALT[anchor];r.update(house=house,helm=helm,stack=stack,work=work,gear=gear)
    style=rng.choice(('faceted','square-front'))
    r.update(helm_front=2.8 if style=='faceted' else .8,roof_front=2.6 if style=='faceted' else .8,window_style=rng.choice(WINDOWS),enclosed_forecastle=anchor in ('80B-bering-forward','96B-stern-trawler','96C-aft-crabber'),anchor=anchor,id=f'g{g}-trawler-{L}-{index:04d}',generation=g,family='trawler',length_px=L,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=1,architecture=label,label=label+' / '+style,primitive_ids={'house':anchor+('-alternate' if layout else '-anchor'),'helm':style,'gear':r['gear']},fishing=True)
    return r

def build_parts(r):
    _,body,equipment=fg.build(r,skip_base=True)
    opts=r.get('overlays',{});hold=[f for f in equipment if f.part=='hold'] if opts.get('hatches') else []
    gear=[f for f in equipment if f.part!='hold'] if opts.get('gear') else []
    masts=[]
    if opts.get('masts'):
        a,b,w,h=r['helm'];z=2.2+r['free']+r['house'][3]+h+.75;x=(a+b)/2
        mh=5 if r.get('mast_seed',0)%2==0 else 7
        beam(masts,(x,0,z),(x,0,z+mh),1.0);beam(masts,(x,-2,z+mh-1),(x,2,z+mh-1),.9)
    return body,hold,gear,masts

def fit_frozen(r,spec):
    """Interim support fit, not a new accommodation or fishing grammar."""
    r=copy.deepcopy(r);beam_px=spec['beam']*fg.S
    ratio=min(1.,max(.1,(beam_px-2.0)/r['B']))
    for key in ('house','helm'):
        r[key][2]*=ratio
    r['B']=beam_px;r['free']=spec['deck_z']*fg.S-2.2
    return r


def render(r,headings,dest):
    source_recipe=r
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);root=ROOT/'vocabulary/hulls'/r['hull_id'];base=mesh_load(root/'mesh.npz')
    spec=json.loads((root/'spec.json').read_text());working=bool(spec.get('hull_serial'))
    if working:r=fit_frozen(r,spec)
    if r.get('steam_working'):
        from . import steam_working
        body,hold,gear,masts=steam_working.build_parts(r);paint=steam_working.paint
    else:body,hold,gear,masts=build_parts(r);paint=fg.paint
    if working:
        centre_y=spec['beam']/2
        scales={rec['heading']:rec['scale'] for rec in json.loads((root/'headings.json').read_text())['sprites']}
        # Fishing parts are centred at y=0; frozen hulls are centred at beam/2.
        shift=np.array([0.,centre_y,0.])
        body,hold,gear,masts=([replace(f,xyz=f.xyz+shift) for f in fs] for fs in (body,hold,gear,masts))
    meshes=[base]
    for faces in (body,hold,gear,masts):meshes.append(combine(meshes[-1],faces))
    names=('base','house','hatches','gear','masts','windows','no-windows','composite');layers={k:{} for k in names};records=[]
    lut=np.arange(256,dtype=np.uint8)
    if r.get('deck_colour')=='grey':
        lut[[105,107,109,110]]=[5,7,9,11]
        if working:lut[[33,34,35,36]]=[5,6,7,8]
    hints=pixel_hints.requested(r)
    cache_key=hull_surface_cache.frozen_key(root,'fishing-frozen' if working else 'fishing',r['L']) if hints or working else None
    for d in headings:
        a=lut[np.asarray(Image.open(root/(d+'.png')))];prior=a;parts=[]
        frozen=None
        if working:
            hits=hull_surface_cache.maps(cache_key,d,lambda: fg.frozen_hits(base,d,r['L'],centre_y,scales[d]))
            if not np.array_equal(np.isfinite(hits[0]),a!=0):
                raise ValueError(f'{r["hull_id"]}/{d}: frozen hull raster and ray hits disagree')
            frozen=dict(hits=hits,scale=scales[d],centre_y=centre_y,count=len(base.component_names),pixels=a)
        for m in meshes[1:]:
            rendered=paint(r,m,d,with_surface_data=hints and m is meshes[-1],frozen=frozen);p,w=rendered[:2];p=p if working else lut[p];parts.append(np.where(p!=prior,p,0).astype(np.uint8));prior=p
        v=np.where(w!=0,w,p).astype(np.uint8);re=a.copy()
        for q in (*parts,w):re=np.where(q!=0,q,re)
        assert np.array_equal(re,v)
        for k,q in zip(names,(a,*parts,w,p,v)):layers[k][d]=q;sprites.save(q,dest/f'{d}-{k}.png')
        if hints:
            hull_data=(hits[2],hits[1],hits[3],base.component_names) if working else (*hull_surface_cache.maps(cache_key,d,lambda: fg.paint(r,base,d,surface_data=True)[:3]),base.component_names)
            full_data=rendered[2]
            if r.get('steam_working'):
                # The reviewed hull and face shaders already supply the finish.
                # Generic roof markers and deck fittings would overwrite it.
                overlay=np.zeros_like(v);details={k:np.zeros_like(v) for k in ('roof-marker','fittings')}
            else:
                overlay,details=pixel_hints.special_layers(r,hull_data,full_data,v,w,2.2+r['free'],spec['draft']*fg.S if working else 2.2,d,preserve_hull=working)
            sprites.save(overlay,dest/f'{d}-pixel-hints.png')
            sprites.save(pixel_hints.apply_overlay(v,overlay),dest/f'{d}-pixel-hinted.png')
            for role,layer in details.items():
                sprites.save(layer,dest/f'{d}-hint-{role}.png')
        bb=sprites.bounds(v);assert min(bb[:2])>0 and max(bb[2:])<128;records.append(dict(heading=d,bounds=bb,window_pixels=int(np.count_nonzero(w))))
    full=len(headings)==8;slots=ROW if full else (('SW',10,128,48),('S',150,113,66));size=(900,109) if full else (273,86)
    rows={k:Image.new('P',size,255 if k in ('base','no-windows','composite') else 0) for k in names}
    for im in rows.values():im.putpalette(sprites.PAL)
    for d,x,w,h in slots:
        l,t,rr,b=sprites.bounds(layers['composite'][d]);assert rr-l<=w and b-t<=h,(r['id'],d,rr-l,b-t,w,h);cx=max(rr-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,66:41,48:46}[h]))
        for k,im in rows.items():im.paste(sprites.img(layers[k][d]).crop((cx,cy,cx+w,cy+h)),(x,10))
    re=np.asarray(rows['base']).copy()
    for k in ('house','hatches','gear','masts','windows'):q=np.asarray(rows[k]);re=np.where(q!=0,q,re)
    assert np.array_equal(re,np.asarray(rows['composite']))
    out={}
    for k,im in rows.items():p=dest/(k+'-row.png');im.save(p,**({'transparency':0} if k not in ('base','no-windows','composite') else {}));out[k]=str(p)
    mesh_save(meshes[-1],dest/'mesh.npz');(dest/'recipe.json').write_text(json.dumps(source_recipe,indent=2));(dest/'verification.json').write_text(json.dumps(records,indent=2))
    return dict(rows=out,size=size,records=records,geometry={k:r[k] for k in ('house','helm','stack','gear','work','window_style')})

def task(job):
    rs,headings,folder=job;return [(r,render(r,headings,Path(folder)/r['id'])) for r in rs]
