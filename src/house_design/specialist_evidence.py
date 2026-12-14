"""Actual specialist depth ownership; untyped decals remain unchecked."""
import numpy as np
from .palette_ownership import evidence, role_evidence


def observe(pixels, ids, names, *, normals=None, windows=None, funnel=False):
    if pixels.shape!=ids.shape:raise ValueError('Mismatched native owner map')
    vis=pixels!=0
    components={str(name):int(np.count_nonzero(vis&(ids==i))) for i,name in enumerate(names,1)}
    result={'design_specialist':dict(components=components,unowned_visible=int(np.count_nonzero(vis&(ids==0))),aperture_status='observed' if windows is not None else 'unchecked',navigation_status='unchecked',support_status='unchecked')}
    if windows is not None:
        win=np.asarray(windows,dtype=bool)
        result['design_specialist']['window_pixels']=int(win.sum())
        result['design_specialist']['windows_by_component']={str(name):int(np.count_nonzero(win&(ids==i))) for i,name in enumerate(names,1) if np.any(win&(ids==i))}
        if normals is not None:result['design_specialist']['nonvertical_window_pixels']=int(np.count_nonzero(win&(abs(normals[...,2])>=.25)))
    if funnel:
        roles=np.zeros(ids.shape,np.uint8)
        for i,name in enumerate(names,1):
            if name in ('stack','cap'):roles[ids==i]=1 if name=='stack' else 2
        owned=roles!=0
        result.update(design_funnel_ownership=evidence(pixels,owned),design_funnel_roles=role_evidence(pixels,owned,roles))
    return result


def render(recipe,headings,output):
    from ..vessels import fishing,deck_cargo,hovercraft
    if recipe.get('hover'):renderer=hovercraft
    elif recipe.get('steam_working') or recipe.get('fishing'):renderer=fishing
    elif recipe.get('deck_cargo'):renderer=deck_cargo
    else:raise ValueError('Not a specialist recipe')
    return renderer.render(recipe,headings,output)
