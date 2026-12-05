"""Geometry E: narrow the whole resolved architecture in transverse coordinates.
Preserve longitudinal spans, support heights and circular funnel diameters.
Foundation.json remains an authoring reference in its original coordinates.
"""
from copy import deepcopy
from .passenger import graph_from_parts


def fit_parts(parts, ratio):
    if not 0 < ratio <= 1: raise ValueError('Invalid passenger beam ratio')
    parts=deepcopy(parts)
    for p in parts:
        if 'box' in p:
            p['box'][2]*=ratio; p['box'][3]*=ratio
            assert not p['ch'] or 'poly' in p or 'sweep' in p
        if 'poly' in p: p['poly']=[[x,y*ratio] for x,y in p['poly']]
        if 'sweep' in p: p['sweep']=[[[x,y*ratio,z] for x,y,z in ring] for ring in p['sweep']]
        if 'cylinder' in p: p['cylinder'][1]*=ratio
        d=p.get('house_decals',{})
        if 'side_outline' in d: d['side_outline']=[[x,y0*ratio,y1*ratio] for x,y0,y1 in d['side_outline']]
    return parts


def fit_recipe(r,ratio):
    r['preview_parts']=fit_parts(r['preview_parts'],ratio)
    r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout'])
    r['steam_beam_ratio']=ratio
    return r
