"""Deck cargo family, derived from the reviewed v2 study. Frozen base, native layers."""
import copy,json,random
from pathlib import Path
import numpy as np
from PIL import Image
from .. import pixel_hints, sprites, hull_surface_cache
from ..mesh import combine, mesh_load, mesh_save
from ..paths import APP_ROOT as ROOT
from ..sheets import ROW
from . import deck_cargo_geometry as dg
WINDOWS=('original','divided','wide')
LABELS={'g3-44-gulf': 'Gulf supply boat', 'g3-64-supply': 'Coastal supply vessel', 'g3-80-northsea': 'North Sea supply vessel', 'g3-96-offshore': 'Offshore deck cargo vessel', 'g3-112-project': 'Project cargo vessel', 'g4-64-compact': 'Compact supply vessel', 'g4-80-psv': 'Platform supply vessel', 'g4-96-multipurpose': 'Multipurpose service vessel', 'g4-112-offshore-service': 'Heavy offshore service vessel', 'g4-128-heavy': 'Heavy-lift deck carrier', 'g3-128-project': 'Traditional heavy project carrier', 'g4-44-workboat': 'Compact modern workboat'}
# Two discrete house treatments per anchor. The anchor is exactly study v2;
# the alternate uses a shorter/narrower wheelhouse and stepped or setback profile.
def alternate(r):
    a,b,w,h=r['helm']; r['helm']=[a+1,b-1,w-1.5,h];r['form']={'traditional':'stepped','stepped':'traditional','setback':'traditional','integrated':'stepped'}[r['form']]
    return r

def compose(h,seed,index,strength,selection):
    spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text())
    r=copy.deepcopy(spec['deck_cargo_base']);anchor=r['id'];g,L=r['gen'],r['L']
    seed_hull=spec.get('derived_from',h['id'])
    rng=random.Random(f'{seed}:{seed_hull}:{index}')
    alt = bool(
        (random.Random(f'{seed}:{seed_hull}:house').randrange(2) + (index if strength else 0)) % 2
    )
    if alt:alternate(r)
    r.update(anchor=anchor,deck_cargo=True,id=f'g{g}-deck-cargo-{L}-{index:04d}',generation=g,family='deck-cargo',length_px=L,hull_id=h['id'],hull_selection=selection,seed=seed,ordinal=index,strength=strength,variant='generated',grammar_version=1,architecture=LABELS[anchor],label=LABELS[anchor]+' / '+r['form'],window_style=rng.choice(WINDOWS),cargo_style='modules' if r['profile'] in ('carrier','rounded-carrier') else 'pipes',primitive_ids={'house':anchor+('-alternate' if alt else '-anchor'),'gear':r['gear']})
    return r

def gear_options(r):
    # Restrict heavier handling gear to the longer clear deck lengths.
    return ['none','winch']+(['crane','knuckle'] if r['L']>=96 else [])+(['heavy-crane'] if r['L']>=112 else [])

def reroll(r,layer,seed):
    rng=random.Random(seed)
    if layer=='windows':r['window_style']=rng.choice([w for w in WINDOWS if w!=r['window_style']])
    elif layer=='hatches':r['cargo_style']='pipes' if r['cargo_style']=='modules' else 'modules';r['overlays']['hatches']=True;r['hatch_seed']=seed
    elif layer=='gear':
        r['gear']=rng.choice([g for g in gear_options(r) if g!=r['gear']]);r['primitive_ids']['gear']=r['gear'];r['overlays']['gear']=True;r['gear_seed']=seed
    else:raise ValueError('Deck cargo: only cargo, gear and glazing can be rerolled')
    return r

def parts(r):
    _,body,gear,cargo=dg.build(r,skip_base=True)
    # Permanent paired protective coamings and stern fittings remain even when gear disabled.
    fixed=[f for f in gear if f.part in ('coaming','deck-fixture')];moving=[f for f in gear if f.part not in ('coaming','deck-fixture')]
    opts=r.get('overlays',{});return body+fixed,moving if opts.get('gear') else [],cargo if opts.get('hatches') else []

def render(r,headings,dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);root=ROOT/'vocabulary/hulls'/r['hull_id'];base=mesh_load(root/'mesh.npz');body,gear,cargo=parts(r)
    meshes=[base]
    for fs in (body,gear,cargo):meshes.append(combine(meshes[-1],fs))
    for m in meshes:dg.mirror(m)
    names=('base','house','gear','cargo','windows','no-windows','composite','empty');layers={k:{} for k in names};records=[]
    lut=np.arange(256,dtype=np.uint8)
    if r.get('deck_colour')=='grey':lut[[105,107,109,110]]=[5,7,9,11]
    hints=pixel_hints.requested(r)
    cache_key=hull_surface_cache.frozen_key(root,'deck_cargo',r['L']) if hints else None
    for d in headings:
        a=lut[np.asarray(Image.open(root/(d+'.png')))];prior=a;diffs=[];empty=None
        for j,m in enumerate(meshes[1:]):
            rendered=dg.paint(r,m,d,with_surface_data=hints and m is meshes[-1]);p,w=rendered[:2];p=lut[p];diffs.append(np.where(p!=prior,p,0).astype(np.uint8));prior=p
            if j==1:empty=np.where(w!=0,w,p).astype(np.uint8)
        v=np.where(w!=0,w,p).astype(np.uint8);re=a.copy()
        for q in (*diffs,w):re=np.where(q!=0,q,re)
        assert np.array_equal(re,v)
        for k,q in zip(names,(a,*diffs,w,p,v,empty)):layers[k][d]=q;sprites.save(q,dest/f'{d}-{k}.png')
        if hints:
            hull_data=(*hull_surface_cache.maps(cache_key,d,lambda: dg.paint(r,base,d,surface_data=True)[:3]),base.component_names)
            full_data=rendered[2]
            overlay,details=pixel_hints.special_layers(r,hull_data,full_data,v,w,r['deck'],1.0,d)
            sprites.save(overlay,dest/f'{d}-pixel-hints.png')
            sprites.save(pixel_hints.apply_overlay(v,overlay),dest/f'{d}-pixel-hinted.png')
            for role,layer in details.items():
                sprites.save(layer,dest/f'{d}-hint-{role}.png')
        bb=sprites.bounds(v);assert bb[1]>0 and bb[3]<128 and (r['L']==128 or (bb[0]>0 and bb[2]<128));records.append(dict(heading=d,bounds=bb,window_pixels=int(np.count_nonzero(w))))
    full=len(headings)==8;slots=ROW if full else (('SW',10,128,48),('S',150,113,66));size=(900,109) if full else (273,86)
    opaque=('base','no-windows','composite','empty');rows={k:Image.new('P',size,255 if k in opaque else 0) for k in names}
    for im in rows.values():im.putpalette(sprites.PAL)
    for d,x,w,h in slots:
        l,t,rr,b=sprites.bounds(layers['composite'][d]);assert rr-l<=w and b-t<=h,(r['id'],d,rr-l,b-t,w,h);cx=max(rr-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,66:41,48:46}[h]))
        for k,im in rows.items():im.paste(sprites.img(layers[k][d]).crop((cx,cy,cx+w,cy+h)),(x,10))
    re=np.asarray(rows['base']).copy()
    for k in ('house','gear','cargo','windows'):q=np.asarray(rows[k]);re=np.where(q!=0,q,re)
    assert np.array_equal(re,np.asarray(rows['composite']))
    out={}
    for k,im in rows.items():p=dest/(k+'-row.png');im.save(p,**({'transparency':0} if k not in opaque else {}));out[k]=str(p)
    mesh_save(meshes[-1],dest/'mesh.npz');mesh_save(meshes[2],dest/'empty-mesh.npz');(dest/'recipe.json').write_text(json.dumps(r,indent=2));(dest/'verification.json').write_text(json.dumps(records,indent=2))
    return dict(rows=out,size=size,records=records,geometry={k:r[k] for k in ('house','upper','helm','stack','gear','form','cargo_style','window_style')})

def task(job):
    rs,headings,folder=job;return [(r,render(r,headings,Path(folder)/r['id'])) for r in rs]
