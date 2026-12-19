"""Deck cargo family, derived from the reviewed v2 study. Frozen base, native layers."""
import copy,json,random
from pathlib import Path
import numpy as np
from .. import pixel_hints, hull_surface_cache
from ..mesh import mesh_load
from ..paths import APP_ROOT as ROOT
from ..native_layers import render_layers
from ..house_design.native_house import geometry_report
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

from ..house_design.material_profiles import recipe_funnel_policy

@recipe_funnel_policy
def render(r,headings,dest):
    root=ROOT/'vocabulary/hulls'/r['hull_id'];base=mesh_load(root/'mesh.npz');body,gear,cargo=parts(r)
    lut=np.arange(256,dtype=np.uint8)
    if r.get('deck_colour')=='grey':lut[[105,107,109,110]]=[5,7,9,11]
    hints=pixel_hints.requested(r)
    cache_key=hull_surface_cache.frozen_key(root,'deck_cargo',r['L']) if hints else None
    def paint(m,d,surfaces,ctx):
        data=dg.paint(r,m,d,with_surface_data=surfaces)
        return (lut[data[0]],*data[1:])
    def hint(d,ctx,full_data,v,w):
        hull_data=(*hull_surface_cache.maps(cache_key,d,lambda: dg.paint(r,base,d,surface_data=True)[:3]),base.component_names)
        return pixel_hints.special_layers(r,hull_data,full_data,v,w,r['deck'],1.0,d)
    return render_layers(recipe=r,root=root,dest=dest,headings=headings,base=base,
        groups=[('house',body),('gear',gear),('cargo',cargo)],
        geometry={**{k:r[k] for k in ('house','upper','helm','stack','gear','form','cargo_style','window_style')}, **geometry_report(r)},
        paint=paint,lut=lut,context=lambda d,a:None,hint=hint if hints else None,
        audit=bool(r.get('_audit_design')),check_mesh=dg.mirror,empty_after='gear',allow_full_length=r['L']==128)


def task(job):
    rs,headings,folder=job;return [(r,render(r,headings,Path(folder)/r['id'])) for r in rs]
