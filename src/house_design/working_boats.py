"""Opt-in massing variation for inland houses and native fishing workboats."""

from copy import deepcopy

import numpy as np

from ..hull import SCALE, hull_rings
from ..vessels.fishing_geometry import PLANS
from .operations import rng


def vary_barge(parts, hull, variant):
    """Fit the accommodation to the stern and place the helm as a separate mass."""
    parts = deepcopy(parts)
    cabin = next(p for p in parts if p['name'] == 'aft-living-cabin')
    helm = next(p for p in parts if p['name'] == 'wheelhouse')
    roof = next(p for p in parts if p['name'] == 'wheelhouse-roof')
    a,b,l,r,z0,z1 = cabin['box']
    helm_start,helm_end,_,_,_,_ = helm['box']
    mid = (l+r)/2
    length, width, height, helm_length, helm_width, helm_rise = (
        (.80,.95,.91,.91,.93,.82),
        (1.14,1.0,.83,1.04,.98,.93),
        (.96,.87,1.04,1.13,.88,1.02),
    )[variant]
    start = b-(b-a)*length
    rings = np.asarray(hull_rings(hull))*SCALE
    xs = rings[:,0,0]
    near = rings[:,0,1]
    far = rings[:,-1,1]

    def place_x(x):
        return b+(x-b)*length

    def fit_y(x,y):
        return float(np.clip(mid+(y-mid)*width,np.interp(x,xs,near)+.32,np.interp(x,xs,far)-.32))

    outline = [(place_x(x), fit_y(place_x(x),y)) for x,y in cabin['poly']]
    top = z0+(z1-z0)*height
    cabin['poly'] = outline
    cabin['box'] = [start,b,min(y for _,y in outline),max(y for _,y in outline),z0,top]
    gap = a-helm_end
    helm_target = min(start-gap, helm_end+1.65)
    helm_target = max(helm_end-2.5, helm_target)
    for part in (helm,roof):
        x0,x1,y0,y1,pz0,pz1 = part['box']
        part['box'] = [
            helm_target+(x0-helm_end)*helm_length, helm_target+(x1-helm_end)*helm_length,
            mid+(y0-mid)*helm_width, mid+(y1-mid)*helm_width,
            z0+(pz0-z0)*helm_rise,z0+(pz1-z0)*helm_rise,
        ]
    for part in parts:
        if part['name']=='exhaust-casing':
            x0,x1,y0,y1,pz0,pz1=part['box']
            part['box']=[place_x(x0),place_x(x1),mid+(y0-mid)*width,mid+(y1-mid)*width,
                         pz0+top-z1,pz1+top-z1]
        elif part['name']=='exhaust':
            x,y,z,rad,h=part['cylinder']
            part['cylinder']=[place_x(x),y,z+top-z1,rad,h]
    return parts


def vary_trawler(recipe, variant):
    """Vary massing within a native fishing layout's existing house envelope."""
    a,b,w,h = recipe['house']
    u,v,hw,hh = recipe['helm']
    sx,sd,sh = recipe['stack']
    work_aft = b <= recipe['work'][0]
    house_length,house_width,house_height,helm_length,helm_height,stack_height = (
        (.84,.91,.92,.87,.88,.94),
        (.96,.97,.85,1.04,1.12,1.02),
        (.91,.94,1.12,.95,.89,.86),
    )[variant]
    # Open extra working room on the equipment-facing side, keeping the house
    # and its attached fittings in the original supported envelope.
    root = a if work_aft else b
    def x_at(x):
        return root+(x-root)*house_length
    left,right=x_at(a),x_at(b)
    plan=np.asarray(PLANS[recipe['profile']])
    samples=np.r_[left,plan[(plan[:,0]*recipe['L']>left)&(plan[:,0]*recipe['L']<right),0]*recipe['L'],right]
    fitted=float(np.min(np.interp(samples/recipe['L'],plan[:,0],plan[:,1]))*recipe['B']-1.30)
    width=min(w*house_width,fitted)
    start=x_at(u)
    end=min(right-.4,start+(v-u)*house_length*helm_length)
    stack_x=float(np.clip(x_at(sx),left+sd/2+.4,right-sd/2-.4))
    if width < 5 or end-start < 3 or stack_x-sd/2 < end-.15:
        return False
    recipe.update(house=[left,right,width,h*house_height],
                  helm=[start,end,min(hw*house_width,width-.55),hh*helm_height],
                  stack=[stack_x,sd,sh*stack_height])
    return True


def apply_massing(recipe, hull_spec):
    """Apply a repeatable layout choice to a fresh eligible recipe in Studio."""
    if recipe.get('steam_working'):return
    variant = (rng(recipe['seed'],recipe['family'],recipe['length_px'],'working-boat-massing').randrange(3)
               + recipe['ordinal']) % 3 if recipe['strength'] else 1
    family = recipe['family']
    if family == 'barge':
        recipe['preview_parts'] = vary_barge(recipe['preview_parts'], hull_spec, variant)
        description=('short cabin, low helm','long low cabin, broad helm','narrow cabin, longer helm')[variant]
    elif vary_trawler(recipe, variant):
        description=('compact working house','raised helm','deeper house, lower helm')[variant]
    else:
        return
    if recipe.get('fishing') and recipe.get('geometry_source')=='house_graph':
        from .native_house import attach
        from ..vessels.fishing_geometry import author_house
        attach(recipe,author_house)
    recipe['massing_variant'] = variant
    recipe['label'] += ' / '+description
