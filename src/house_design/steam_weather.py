"""Gen 2 passenger lower-storey refinement in native mesh coordinates.

The frozen G/H hulls and foundation plans are unchanged. Lower the roof datum
before generating its dependent upperworks. Fore/aft weather decks close the
previously deep open ends; the residual wall stands in for fine railing.
"""
from copy import deepcopy
import numpy as np
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

# Conservative compact treatment, stronger reduction on longer hulls.
REDUCTION = {44: 1., 64: 1., 80: 1.5, 96: 2., 112: 1.5, 128: 2.}
INSET = {44: 1., 64: 1., 80: 1., 96: 2., 112: 2., 128: 2.}


def revise_foundation(base, n, *, reduction=None, inset=None):
    r = deepcopy(base)
    drop = REDUCTION[n] if reduction is None else float(reduction)
    inset = INSET[n] if inset is None else float(inset)
    if not 1 <= drop <= 2 or not 1 <= inset <= 2:
        raise ValueError('Weather deck study requires 1–2 px reductions/insets')
    ps = r['preview_parts']
    low = next(p for p in ps if p['name']=='lower-house')
    a,b,_,_,_,old_top = low['box']
    low['box'][5] -= drop
    top = low['box'][5]
    port = next(p for p in ps if p['name']=='bulwark--1')
    star = next(p for p in ps if p['name']=='bulwark-1')
    pr = np.asarray(port['sweep'],float); sr = np.asarray(star['sweep'],float)
    xs = pr[:,0,0]; bottom = pr[:,0,2]
    # Keep the original perimeter exactly; only its height changes.
    railtop = top-.12
    assert np.min(railtop-bottom)>.5
    profile = np.c_[xs,bottom].tolist()
    low['house_decals']['centred_storey'] = profile
    for p in ps:
        if not p['name'].startswith('bulwark'): continue
        p['box'][5] -= drop
        if 'sweep' in p:
            for ring in p['sweep']:
                ring[2][2] -= drop; ring[3][2] -= drop
            p['house_decals'].update(saloon_span_top=[a,b,top],centred_storey=profile)
        assert p['box'][5]>p['box'][4]
    # The outer deck plate seats into the swept wall; the surface finish is
    # inset from the outer hull line. Its actual top lies below the rim.
    outline = Polygon(np.vstack([pr[:,0,:2],sr[::-1,0,:2]])).simplify(.035,preserve_topology=True)
    assert outline.is_valid
    seated = outline.buffer(-.30,join_style=2)
    assert seated.geom_type=='Polygon' and seated.is_valid
    for label,x0,x1 in [('fore',xs[0]-.01,a),('aft',b,xs[-1]+.01)]:
        poly = seated.intersection(box(x0,-1e3,x1,1e3)).simplify(.035,preserve_topology=True)
        if poly.is_empty or poly.area<1: continue
        assert poly.geom_type=='Polygon' and poly.is_valid and not poly.interiors
        poly=orient(poly,sign=1)
        l,y0,h,y1=poly.bounds
        # On compact ends the available height limits the recess; never
        # place the new plate beneath the actual main deck at the bow.
        available=railtop-max(np.interp([l,h],xs,bottom).max(),max((z for x,z in profile if l<=x<=h),default=-1e3))
        recess=min(inset,max(.42,available-.15))
        z=railtop-recess
        ps.append(dict(name='weather-deck-'+label,box=[l,h,y0,y1,z-.32,z],
            poly=[list(v) for v in list(poly.exterior.coords)[:-1]],ch=0,window=False,
            house_decals=dict(roof='weather-deck',edge_inset=inset,
                side_outline=np.c_[xs,pr[:,0,1],sr[:,0,1]].tolist())))
    r['weather_deck_revision']=dict(reduction=drop,inset=inset)
    return r
