"""Fishing vessel composition on frozen squat hulls; native indexed rendering."""
import copy,json,random
from dataclasses import replace
from pathlib import Path
import numpy as np
from .. import pixel_hints, hull_surface_cache
from ..mesh import mesh_load
from ..paths import APP_ROOT as ROOT
from ..native_layers import render_layers
from ..house_design.native_house import geometry_report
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
        if r.get('geometry_source')=='house_graph':
            from ..house_design.resolved import recipe_graph_parts
            by={p['name']:p for p in recipe_graph_parts(r)};a,b=by['wheelhouse']['box'][:2];z=by['wheelhouse-roof']['box'][5]
        else:a,b,w,h=r['helm'];z=2.2+r['free']+r['house'][3]+h+.75
        x=(a+b)/2
        mh=5 if r.get('mast_seed',0)%2==0 else 7
        beam(masts,(x,0,z),(x,0,z+mh),1.0);beam(masts,(x,-2,z+mh-1),(x,2,z+mh-1),.9)
    return body,hold,gear,masts

def fit_frozen(r,spec):
    """Interim support fit, not a new accommodation or fishing grammar."""
    r=copy.deepcopy(r);beam_px=spec['beam']*fg.S
    if r.get('steam_working') and r.get('geometry_source')=='house_graph':
        from .steam_working import utility_dimensions,trawler_dimensions
        # The graph was authored after the frozen-hull fit. Never rescale its
        # geometry or use stale donor dimensions on replay.
        r.update((utility_dimensions if r['family']=='deck-cargo' else trawler_dimensions)(r))
        r['B']=beam_px;r['free']=spec['deck_z']*fg.S-2.2
        return r
    ratio=min(1.,max(.1,(beam_px-2.0)/r['B']))
    for key in ('house','helm'):
        r[key][2]*=ratio
    r['B']=beam_px;r['free']=spec['deck_z']*fg.S-2.2
    return r


from ..house_design.material_profiles import recipe_funnel_policy

@recipe_funnel_policy
def render(r,headings,dest):
    source_recipe=r
    root=ROOT/'vocabulary/hulls'/r['hull_id'];base=mesh_load(root/'mesh.npz')
    spec=json.loads((root/'spec.json').read_text());working=bool(spec.get('hull_serial'))
    if working:r=fit_frozen(r,spec)
    if r.get('steam_working'):
        from . import steam_working
        body,hold,gear,masts=steam_working.build_parts(r);painter=steam_working.paint
    else:body,hold,gear,masts=build_parts(r);painter=fg.paint
    if working:
        centre_y=spec['beam']/2
        scales={rec['heading']:rec['scale'] for rec in json.loads((root/'headings.json').read_text())['sprites']}
        shift=np.array([0.,centre_y,0.])
        body,hold,gear,masts=([replace(f,xyz=f.xyz+shift) for f in fs] for fs in (body,hold,gear,masts))
    lut=np.arange(256,dtype=np.uint8)
    if r.get('deck_colour')=='grey':
        lut[[105,107,109,110]]=[5,7,9,11]
        if working:lut[[33,34,35,36]]=[5,6,7,8]
    hints=pixel_hints.requested(r)
    cache_key=hull_surface_cache.frozen_key(root,'fishing-frozen' if working else 'fishing',r['L']) if hints or working else None
    def context(d,a):
        if not working:return None
        hits=hull_surface_cache.maps(cache_key,d,lambda: fg.frozen_hits(base,d,r['L'],centre_y,scales[d]))
        if not np.array_equal(np.isfinite(hits[0]),a!=0):
            raise ValueError(f'{r["hull_id"]}/{d}: frozen hull raster and ray hits disagree')
        return dict(hits=hits,scale=scales[d],centre_y=centre_y,count=len(base.component_names),pixels=a)
    def paint(m,d,surfaces,ctx):
        data=painter(r,m,d,with_surface_data=surfaces,frozen=ctx)
        return data if working else (lut[data[0]],*data[1:])
    def hint(d,ctx,full_data,v,w):
        if r.get('steam_working'):
            # Preserve reviewed hull and face finishes.
            return np.zeros_like(v),{k:np.zeros_like(v) for k in ('roof-marker','fittings')}
        if working:
            hits=ctx['hits'];hull_data=(hits[2],hits[1],hits[3],base.component_names)
        else:
            hull_data=(*hull_surface_cache.maps(cache_key,d,lambda: fg.paint(r,base,d,surface_data=True)[:3]),base.component_names)
        return pixel_hints.special_layers(r,hull_data,full_data,v,w,2.2+r['free'],spec['draft']*fg.S if working else 2.2,d,preserve_hull=working)
    return render_layers(recipe=source_recipe,root=root,dest=dest,headings=headings,base=base,
        groups=[('house',body),('hatches',hold),('gear',gear),('masts',masts)],
        geometry={**{k:r[k] for k in ('house','helm','stack','gear','work','window_style')}, **geometry_report(r)},
        paint=paint,lut=lut,context=context,hint=hint if hints else None,audit=bool(r.get('_audit_design')))


def task(job):
    rs,headings,folder=job;return [(r,render(r,headings,Path(folder)/r['id'])) for r in rs]
